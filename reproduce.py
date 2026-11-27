#!/usr/bin/env python3
"""Run offline numerical reproduction from the repository's prepared inputs.

All new output is written below reproduced/. Original scientific files are
preserved. No raw EEG download, model tuning, or paid service is invoked.
"""
from __future__ import annotations
import argparse
import datetime as dt
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
from verify_integrity import verify


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--suite", choices=["main", "omission", "mcws", "all"], default="main",
                    help="main = paper's spectral/HBN results; omission and mcws are explicitly separate analyses")
    ap.add_argument("--output", type=Path, help="new output directory; defaults to a timestamped folder below reproduced/")
    args = ap.parse_args()
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output = (args.output or ROOT / "reproduced" / (stamp + "_" + args.suite)).resolve()
    protected = [ROOT / x for x in ("historical", "paper", "extensions", "validation", "provenance", "scripts", "docs")]
    if output == ROOT or any(output == p or p in output.parents for p in protected):
        raise SystemExit("Choose a separate output folder; archived inputs must not be overwritten.")
    output.mkdir(parents=True, exist_ok=False)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "OPENBLAS_NUM_THREADS": "1",
           "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "MPLBACKEND": "Agg"}
    packages = {}
    for name in ("numpy", "pandas", "scipy", "scikit-learn", "mne", "matplotlib"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = "not installed"
    report = {"status": "RUNNING", "suite": args.suite, "started_utc": stamp,
              "python": sys.version, "packages": packages, "steps": [],
              "scope": "evaluation from preserved prepared data and frozen models; no new independent holdout"}
    start = time.monotonic()

    def save() -> None:
        (output / "REPRODUCTION_REPORT.json").write_text(json.dumps(report, indent=2) + "\n")

    def run(label: str, command: list[str]) -> None:
        print(f"Running {label}...", flush=True)
        started = time.monotonic()
        log_path = output / (label + ".log")
        with log_path.open("w") as log:
            process = subprocess.run(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        step = {"step": label, "status": "PASS" if process.returncode == 0 else "FAIL",
                "returncode": process.returncode, "seconds": time.monotonic() - started,
                "command": command, "log": log_path.name}
        report["steps"].append(step)
        save()
        if process.returncode:
            raise RuntimeError(f"{label} failed. Inspect {log_path}")
        print(f"  PASS ({step['seconds']:.1f} s)", flush=True)

    try:
        report["integrity_before"] = verify(ROOT)
        save()
        py = sys.executable
        if args.suite in ("main", "all"):
            run("spectral", [py, str(ROOT / "scripts/reproduce_spectral.py"),
                "--source-root", str(ROOT / "historical/spectral"), "--out", str(output / "spectral")])
            run("hbn_r8_r9", [py, str(ROOT / "scripts/replay_hbn.py"),
                "--source", str(ROOT / "historical/hbn"), "--output", str(output / "hbn")])
            run("hbn_r11", [py, str(ROOT / "scripts/reproduce_r11.py"),
                "--source", str(ROOT / "historical/hbn"), "--output", str(output / "r11")])
            run("paper_arithmetic", [py, str(ROOT / "historical/submission/checks/verify_submission.py")])
        if args.suite in ("omission", "all"):
            run("omission", [py, str(ROOT / "scripts/reproduce_omission.py"),
                "--source", str(ROOT / "historical/hbn"), "--output", str(output / "omission"),
                "--extension", str(ROOT / "extensions/alert_omission")])
        if args.suite in ("mcws", "all"):
            run("mcws", [py, str(ROOT / "scripts/reproduce_mcws.py"),
                "--source-root", str(ROOT / "historical/mcws"), "--out", str(output / "mcws")])
        report["integrity_after"] = verify(ROOT)
        report["status"] = "PASS"
    except Exception as error:
        report["status"] = "FAIL"
        report["error"] = str(error)
        raise
    finally:
        report["elapsed_seconds"] = time.monotonic() - start
        save()
        print(f"Report: {output / 'REPRODUCTION_REPORT.json'}", flush=True)


if __name__ == "__main__":
    main()
