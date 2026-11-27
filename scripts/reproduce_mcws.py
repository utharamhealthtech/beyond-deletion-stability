#!/usr/bin/env python3
"""Replay the archived exploratory MCWS study in an isolated working copy.

Default: regenerate original numerical outputs from the prepared inputs, compare
all archived CSV/NPZ numerical results, and run the original mathematical verifier.
--verify-only: recompute primary flags, selected certificates and internal checks
against a copied set of archived results; this is a narrower verification mode.
Neither mode fits a new model, tunes settings, or modifies the archived package.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

import mne
import numpy as np
import pandas as pd
import scipy


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_source(source: Path) -> dict:
    hashes = {}
    for line in (source / "MANIFEST_SHA256.txt").read_text().splitlines():
        if not line.strip():
            continue
        expected, rel = line.split(maxsplit=1)
        rel = rel.lstrip("*")
        path = source / rel
        if digest(path) != expected:
            raise AssertionError(f"Historical MCWS manifest mismatch: {rel}")
        hashes[rel] = expected
    return {"files_checked": len(hashes), "all_sha256_match": True}


def compare_results(actual: Path, expected: Path) -> dict:
    checks = {}
    for path in sorted(expected.glob("*.csv")):
        got, want = pd.read_csv(actual / path.name), pd.read_csv(path)
        pd.testing.assert_frame_equal(got, want, check_dtype=False, check_exact=False,
                                      rtol=1e-10, atol=1e-11)
        checks[path.name] = {"rows": len(got), "pass": True}
    for path in sorted(expected.glob("*.npz")):
        with np.load(actual / path.name, allow_pickle=False) as got:
            with np.load(path, allow_pickle=False) as want:
                assert set(got.files) == set(want.files), path.name
                for key in got.files:
                    np.testing.assert_array_equal(got[key], want[key])
                checks[path.name] = {"arrays": len(got.files), "exact_match": True}
    actual_summary = json.loads((actual / "run_summary.json").read_text())
    expected_summary = json.loads((expected / "run_summary.json").read_text())
    assert actual_summary == expected_summary, "run_summary.json differs"
    checks["run_summary.json"] = {"exact_match": True}
    return checks


def supplement_checks(results: Path) -> dict:
    df = pd.read_csv(results / "primary_summary.csv")
    targets = ["reference", "alpha_diffuse", "alpha_sparse", "exponent_diffuse"]
    expected = {
        "DORTMUND": {"global_max": [1.46, 59.15, 44.96, 77.50],
                     "mcws_morph_floor075": [0.66, 69.62, 83.32, 1.10]},
        "LEMON": {"global_max": [0.00, 4.79, 0.59, 14.87],
                  "mcws_morph_floor075": [1.69, 65.04, 84.58, 3.69]},
    }
    values = {}
    for cohort, methods in expected.items():
        values[cohort] = {}
        for method, want in methods.items():
            selected = df[(df.cohort == cohort) & (df.method == method)].set_index("target")
            got = [round(float(selected.loc[target, "rate_pct"]), 2) for target in targets]
            np.testing.assert_allclose(got, want, rtol=0, atol=1e-8)
            values[cohort][method] = got
    floor_change = {}
    for cohort, expected_floor in [("DORTMUND", 72.39), ("LEMON", 47.46)]:
        row = df[(df.cohort == cohort) & (df.method == "mcws_morph_floor100") & (df.target == "alpha_sparse")].iloc[0]
        got = round(float(row.rate_pct), 2)
        assert abs(got - expected_floor) < 1e-8
        floor_change[cohort] = got
    frontier = pd.read_csv(results / "joint_decision_frontier.csv")
    sparse = {}
    for cohort, expected_rate in [("DORTMUND", 100 * 3 / 182), ("LEMON", 100 * 1 / 59)]:
        row = frontier[(frontier.cohort == cohort) & (frontier.method == "mcws_morph_floor075")
                       & (frontier.target == "alpha_sparse_plus")
                       & (frontier.additional_adversarial_losses == 3)].iloc[0]
        np.testing.assert_allclose(float(row.worst_case_detection_pct), expected_rate, atol=1e-10, rtol=0)
        sparse[cohort] = float(row.worst_case_detection_pct)
    return {"supplement_table3_rate_checks": 16, "table3_percent": values,
            "sparse_floor100_percent": floor_change, "sparse_three_deletion_percent": sparse}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    source, out = args.source_root.resolve(), args.out.resolve()
    if source == out or source in out.parents:
        raise SystemExit("Output must be outside the historical source directory")
    if out.exists() and any(out.iterdir()):
        raise SystemExit("Use a new empty output directory for each run")
    out.mkdir(parents=True, exist_ok=True)
    started = time.time()
    report = {"status": "RUNNING", "mode": "verify_only" if args.verify_only else "full_numerical_replay",
              "integrity_before": check_source(source), "stages": [],
              "runtime": {"python": platform.python_version(), "numpy": np.__version__,
                          "pandas": pd.__version__, "scipy": scipy.__version__, "mne": mne.__version__}}
    report_path = out / "replay_verification.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    work = out / "work"
    shutil.copytree(source / "code", work / "code")
    shutil.copytree(source / "data", work / "data")
    if args.verify_only:
        shutil.copytree(source / "results", work / "results")
        stages = ["verify_study.py"]
    else:
        (work / "results").mkdir()
        stages = ["run_study.py", "run_joint_decisions.py", "summarize_study.py", "verify_study.py"]
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
    try:
        for stage in stages:
            begin = time.time()
            with (out / (stage + ".log")).open("w") as log:
                result = subprocess.run([sys.executable, str(work / "code" / stage)], cwd=work,
                                        env=env, stdout=log, stderr=subprocess.STDOUT, check=False)
            if result.returncode:
                raise RuntimeError(f"{stage} failed with exit code {result.returncode}; see its log")
            report["stages"].append({"script": stage, "pass": True, "seconds": time.time() - begin})
            report_path.write_text(json.dumps(report, indent=2) + "\n")
            print(f"MCWS {stage}: PASS", flush=True)
        if not args.verify_only:
            report["archived_result_comparison"] = compare_results(work / "results", source / "results")
        report["supplement_claims"] = supplement_checks(work / "results")
        report["original_verifier"] = json.loads((work / "results" / "verification.json").read_text())
        report["integrity_after"] = check_source(source)
        report.update(status="PASS", runtime_seconds=time.time() - started)
        report_path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    except Exception as exc:
        report.update(status="FAIL", error=f"{type(exc).__name__}: {exc}", runtime_seconds=time.time() - started)
        report_path.write_text(json.dumps(report, indent=2) + "\n")
        raise
    print(json.dumps({"status": "PASS", "mode": report["mode"], "runtime_seconds": report["runtime_seconds"],
                      "supplement_table3_rate_checks": 16}, indent=2))


if __name__ == "__main__":
    main()
