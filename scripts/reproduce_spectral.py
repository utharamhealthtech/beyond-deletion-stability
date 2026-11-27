#!/usr/bin/env python3
"""Replay frozen Dortmund/LEMON analyses from prepared fitted references.

Runs the archived evaluator unchanged in separate processes. It never fits models,
changes thresholds or changes the archived source tree. The original evaluator
recomputes its specified calibration order statistics from frozen calibration
records, including the planned matched-mechanism thresholds.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

import numpy as np
import pandas as pd
import scipy


COHORTS = {
    "dortmund": {
        "engine": "aimh_missing_channels/analysis/run_repair.py",
        "fit": "aimh_missing_channels/inputs/dortmund_reference.npz",
        "config": "aimh_missing_channels/protocol/config_v1.json",
        "expected": "aimh_missing_channels/results/dortmund",
        "removed": 19,
        "original": "aimh_complete",
    },
    "lemon": {
        "engine": "aimh_external/analysis/run_repair.py",
        "fit": "aimh_external/data/lemon_fitted_reference.npz",
        "config": "aimh_external/protocol/engine_config_v1_1.json",
        "expected": "aimh_external/results/lemon",
        "removed": 18,
    },
}

# Published main Table 2, independently recorded in the submission verifier.
# Each list is reference / diffuse / sparse, frozen then matched, in percent.
PUBLISHED_TABLE = {
    "dortmund": {
        "maximum": [1.46, 59.15, 44.96, 2.64, 63.54, 48.27],
        "zero_fill": [47.91, 95.01, 84.89, 2.58, 71.07, 6.18],
        "marginal": [0.00, 0.12, 65.08, 0.96, 3.10, 83.50],
    },
    "lemon": {
        "maximum": [0.00, 4.79, 0.59, 0.00, 7.16, 0.64],
        "zero_fill": [3.64, 82.12, 10.47, 0.00, 9.66, 0.00],
        "marginal": [2.80, 4.36, 34.62, 3.64, 27.16, 75.34],
    },
}

CSV_FILES = (
    "summary.csv", "repair_contrasts.csv", "thresholds.csv",
    "mechanistic_summary.csv", "scenario_index.csv",
    "sparse_target_retention.csv", "participant_outcomes.csv.gz",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_manifest(source: Path) -> dict:
    manifest = json.loads((source / "SPECTRAL_SOURCE_MANIFEST.json").read_text())
    for row in manifest["files"]:
        path = source / row["path"]
        if path.stat().st_size != row["size_bytes"] or sha256(path) != row["sha256"]:
            raise AssertionError(f"Frozen source integrity failure: {row['path']}")
    return {"files_checked": len(manifest["files"]), "all_sha256_match": True}


def compare_outputs(actual: Path, expected: Path) -> dict:
    tables = {}
    for name in CSV_FILES:
        got, want = pd.read_csv(actual / name), pd.read_csv(expected / name)
        pd.testing.assert_frame_equal(
            got, want, check_dtype=False, check_exact=False, rtol=1e-11, atol=1e-12
        )
        tables[name] = {"rows": len(got), "columns": len(got.columns), "pass": True}
    arrays = {}
    with np.load(actual / "raw_scores_masks_and_flags.npz", allow_pickle=False) as got:
        with np.load(expected / "raw_scores_masks_and_flags.npz", allow_pickle=False) as want:
            if set(got.files) != set(want.files):
                raise AssertionError("Frozen output array schema changed")
            for name in got.files:
                a, b = got[name], want[name]
                if a.dtype.kind in "fc":
                    np.testing.assert_allclose(a, b, rtol=1e-10, atol=1e-9, equal_nan=True)
                    finite = np.isfinite(a) & np.isfinite(b)
                    max_error = float(np.max(np.abs(a[finite] - b[finite]))) if finite.any() else 0.0
                else:
                    np.testing.assert_array_equal(a, b)
                    max_error = 0.0
                arrays[name] = {"shape": list(a.shape), "pass": True, "max_abs_error": max_error}
    return {"tables": tables, "arrays": arrays}


def check_published(cohort: str, out: Path) -> dict:
    df = pd.read_csv(out / "summary.csv")
    rows = df[(df.mechanism == "random") & (df.removed_channels == COHORTS[cohort]["removed"])
              & (df.subset == "all") & (df.rule == "tolerance")]
    values = {}
    for method, expected in PUBLISHED_TABLE[cohort].items():
        observed = []
        for regime in ("frozen_natural", "matched_mechanism"):
            selected = rows[(rows.method == method) & (rows.regime == regime)]
            if len(selected) != 1:
                raise AssertionError("Expected one published table row")
            row = selected.iloc[0]
            observed += [round(float(row[k]) * 100, 2)
                         for k in ("reference", "diffuse_detection", "sparse_detection")]
        np.testing.assert_allclose(observed, expected, rtol=0, atol=1e-8)
        values[method] = observed
    headline = {}
    for method in ("zero_fill", "marginal"):
        row = rows[(rows.method == method) & (rows.regime == "frozen_natural")].iloc[0]
        headline[method] = {
            "reference_percent": float(row.reference) * 100,
            "reference_ci95_percent": [float(row.reference_ci95_low) * 100,
                                       float(row.reference_ci95_high) * 100],
            "interval_kind": str(row.reference_interval),
        }
    contrasts = pd.read_csv(out / "repair_contrasts.csv")
    row = contrasts[(contrasts.mechanism == "random")
                    & (contrasts.removed_channels == COHORTS[cohort]["removed"])
                    & (contrasts.subset == "all") & (contrasts.rule == "tolerance")
                    & (contrasts.regime == "frozen_natural")
                    & (contrasts.repair == "marginal")].iloc[0]
    headline["zero_fill_minus_marginal_pp"] = float(row.reference_reduction) * 100
    headline["reduction_ci95_pp"] = [float(row.reference_reduction_ci95_low) * 100,
                                    float(row.reference_reduction_ci95_high) * 100]
    return {"published_rate_checks": 18, "table2_percent": values, "headline": headline}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cohort", choices=["all", *COHORTS], default="all")
    args = parser.parse_args()
    source, out = args.source_root.resolve(), args.out.resolve()
    if out == source or source in out.parents:
        raise SystemExit("Output must be outside the frozen source directory")
    if out.exists() and any(out.iterdir()):
        raise SystemExit("Output directory must be empty; use a new path for each replay")
    out.mkdir(parents=True, exist_ok=True)
    started = time.time()
    report = {"status": "RUNNING", "scope": "offline evaluation from prepared fitted references; no refitting",
              "runtime": {"python": platform.python_version(), "numpy": np.__version__,
                          "pandas": pd.__version__, "scipy": scipy.__version__},
              "integrity_before": check_manifest(source), "cohorts": {}}
    (out / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "OPENBLAS_NUM_THREADS": "2", "OMP_NUM_THREADS": "2"}
    selected = list(COHORTS) if args.cohort == "all" else [args.cohort]
    for cohort in selected:
        spec = COHORTS[cohort]
        command = [sys.executable, str(source / spec["engine"]), "--fit", str(source / spec["fit"]),
                   "--config", str(source / spec["config"]), "--out", str(out / cohort)]
        if "original" in spec:
            command += ["--original-study", str(source / spec["original"])]
        with (out / f"{cohort}.log").open("w") as log:
            completed = subprocess.run(command, cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT, check=False)
        if completed.returncode:
            report.update(status="FAIL", failed_cohort=cohort, returncode=completed.returncode)
            (out / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
            raise SystemExit(f"{cohort} replay failed; inspect {out / (cohort + '.log')}")
        try:
            result = compare_outputs(out / cohort, source / spec["expected"])
            result.update(check_published(cohort, out / cohort))
        except Exception as exc:
            report.update(status="FAIL", failed_cohort=cohort,
                          error=f"{type(exc).__name__}: {exc}")
            (out / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
            raise
        result["command"] = command
        report["cohorts"][cohort] = result
        print(f"{cohort}: archived tables, participant results, score arrays, masks and all 18 published rates match.", flush=True)
    report["integrity_after"] = check_manifest(source)
    report.update(status="PASS", runtime_seconds=time.time() - started,
                  published_rate_checks=sum(x["published_rate_checks"] for x in report["cohorts"].values()))
    (out / "verification.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps({"status": "PASS", "published_rate_checks": report["published_rate_checks"],
                      "runtime_seconds": report["runtime_seconds"]}, indent=2))


if __name__ == "__main__":
    main()
