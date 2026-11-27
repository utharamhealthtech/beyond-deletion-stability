#!/usr/bin/env python3
"""Replay frozen HBN R8/R9 policies and decompose alert omissions.

Usage: python analyze_omissions.py --source source --output results

This is a retrospective descriptive extension, not a new held-out experiment.
No extractor, estimator, model, threshold, feature selection, or mask is fitted.
Only six hash-guarded function definitions are loaded from the original source;
the original module's top-level cross-fitting code is never executed.
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import hashlib
import json
import platform
import sys
import traceback
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import scipy
from scipy.special import expit


S1 = "f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a"
S2 = "788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af"
EXT = "d4d01fe3c56ba2670d5b88ef592871d066c35d1203766489a3c370ad1791c83f"
R8_RESULT = "69d1b44537f5ab4195c109283ff57759ba177d61e767ee51b02709589e873c0f"
R8_SUMMARY = "8ad1295e9abdc7c9a93e51dd5b08635c8ef8a339f79e17bf004de24a1bfba516"
FUNCTIONS = {"masks", "load_rows", "xcols", "add_risk", "action", "metrics"}
POLICIES = {"R8": ("frozen_spatial_hybrid", "nonspatial_risk"),
            "R9": ("frozen_spatial_hybrid",)}
CONDITION = ["cohort", "state", "mechanism", "deletion_rate", "policy"]
COUNT_COLUMNS = [
    "all_state_mask_cases", "native_reference_invalid_cases",
    "reference_eligible_cases", "reference_positive_cases", "reference_negative_cases",
    "masked_eligible_cases", "masked_ineligible_cases", "positive_eligible_cases",
    "retained_positive", "eligible_omissions", "silent_omissions", "qualify_omissions",
    "risk_abstain_omissions", "intercepted_omissions", "unavailable_positive",
    "total_positive_assessment_loss", "report_cases", "qualify_cases", "abstain_cases",
    "withheld_eligible_cases", "report_negative_cases", "qualify_negative_cases",
    "risk_abstain_negative_cases", "unavailable_positive_with_suprathreshold_evidence",
    "unavailable_positive_without_suprathreshold_evidence",
]
# All estimands are ratios of summed case counts. No participant-wise conditional
# ratio averaging is used. Ratios with denominator zero remain undefined.
METRICS = [
    ("eligible_omission_burden", "eligible_omissions", "reference_positive_cases", "fraction"),
    ("silent_omission_burden", "silent_omissions", "reference_positive_cases", "fraction"),
    ("gate_interception_fraction", "intercepted_omissions", "eligible_omissions", "fraction"),
    ("qualify_interception_fraction", "qualify_omissions", "eligible_omissions", "fraction"),
    ("risk_abstain_interception_fraction", "risk_abstain_omissions", "eligible_omissions", "fraction"),
    ("unavailable_positive_share", "unavailable_positive", "reference_positive_cases", "fraction"),
    ("total_positive_assessment_loss", "total_positive_assessment_loss", "reference_positive_cases", "fraction"),
    ("omission_among_eligible_positives", "eligible_omissions", "positive_eligible_cases", "fraction"),
    ("retained_positive_share", "retained_positive", "reference_positive_cases", "fraction"),
    ("report_coverage", "report_cases", "reference_eligible_cases", "fraction"),
    ("eligibility_coverage", "masked_eligible_cases", "reference_eligible_cases", "fraction"),
    ("mechanical_ineligibility_cost", "masked_ineligible_cases", "reference_eligible_cases", "fraction"),
    ("additional_gate_coverage_cost", "withheld_eligible_cases", "reference_eligible_cases", "fraction"),
    ("interception_yield", "intercepted_omissions", "withheld_eligible_cases", "fraction"),
    ("withheld_per_intercepted_omission", "withheld_eligible_cases", "intercepted_omissions", "cases_per_intercept"),
    ("omission_among_reported_negatives", "silent_omissions", "report_negative_cases", "fraction"),
    ("historical_selective_disagreement", "silent_omissions", "report_cases", "fraction"),
    ("baseline_eligible_disagreement", "eligible_omissions", "masked_eligible_cases", "fraction"),
    ("silent_omissions_per_reference_case", "silent_omissions", "reference_eligible_cases", "fraction"),
    ("intercepted_omissions_per_reference_case", "intercepted_omissions", "reference_eligible_cases", "fraction"),
    ("qualify_disagreement", "qualify_omissions", "qualify_cases", "fraction"),
    ("unavailable_with_evidence_share", "unavailable_positive_with_suprathreshold_evidence", "reference_positive_cases", "fraction"),
    ("unavailable_without_evidence_share", "unavailable_positive_without_suprathreshold_evidence", "reference_positive_cases", "fraction"),
]
RECORDING_EVENTS = {
    "any_eligible_omission": "eligible_omissions",
    "any_silent_omission": "silent_omissions",
    "any_interception": "intercepted_omissions",
    "any_ineligible_mask": "unavailable_positive",
    "any_positive_assessment_loss": "total_positive_assessment_loss",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def clean_json(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): clean_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean_json(v) for v in value]
    if isinstance(value, np.ndarray):
        return clean_json(value.tolist())
    if isinstance(value, np.generic):
        return clean_json(value.item())
    if isinstance(value, float) and not np.isfinite(value):
        return None
    if isinstance(value, Path):
        return str(value)
    return value


def write_json(path: Path, obj: Any) -> None:
    path.write_text(json.dumps(clean_json(obj), indent=2, allow_nan=False) + "\n", encoding="utf-8")


def require(condition: Any, message: str) -> None:
    if not bool(condition):
        raise AssertionError(message)


def guard(path: Path, expected: str) -> str:
    actual = sha(path)
    require(actual == expected, f"Source hash mismatch: {path.name}: {actual} != {expected}")
    return actual


def validate_manifest(source: Path) -> dict:
    manifest_path = source / "source_manifest.json"
    manifest = read_json(manifest_path)
    records = manifest["files"]
    seen = set()
    for rec in records:
        rel = rec["path"]
        require(rel not in seen, f"Duplicate source-manifest entry: {rel}")
        seen.add(rel)
        path = (source / rel).resolve()
        require(path.is_relative_to(source.resolve()), f"Invalid source path: {rel}")
        require(path.is_file(), f"Missing exported source: {rel}")
        require(path.stat().st_size == int(rec["size"]), f"Source size mismatch: {rel}")
        guard(path, rec["sha256"])
    existing = {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()}
    require(existing == seen | {"source_manifest.json"}, "Unmanifested or missing source files")
    return {"manifest_sha256": sha(manifest_path), "n_files": len(records),
            "export_run_id": manifest.get("export_run_id"), "files": records}


class FrozenRisk:
    def __init__(self, coef: Any, intercept: float):
        self.coef = np.asarray(coef, float)
        self.intercept = float(intercept)

    def predict_proba(self, x: np.ndarray) -> np.ndarray:
        r = expit(np.asarray(x, float) @ self.coef + self.intercept)
        return np.column_stack((1 - r, r))


def setup_sources(source: Path, audit: dict) -> tuple:
    manifest = validate_manifest(source)
    audit["source_manifest"] = manifest
    p = source / "hbn_study2"
    guard(source / "hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json", S1)
    guard(p / "STUDY2_FROZEN_BEFORE_R9.json", S2)
    guard(p / "EXTENSION_B_FROZEN_BEFORE_R8.json", EXT)
    guard(p / "EXTENSION_B_R8_INDEPENDENT_RESULTS.json", R8_RESULT)
    guard(p / "EXTENSION_B_R8_VERIFIED_SUMMARY.json", R8_SUMMARY)
    f = read_json(p / "STUDY2_FROZEN_BEFORE_R9.json")
    ext = read_json(p / "EXTENSION_B_FROZEN_BEFORE_R8.json")
    original = read_json(source / "hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json")
    require(f["original_Study1_R10_SHA256"] == S1, "Study 2 lineage mismatch")
    require(ext["study1_sha256"] == S1 and ext["study2_sha256"] == S2, "Extension lineage mismatch")
    require(f["qualify_tau"] == .8 and f["report_hybrid_tau"] == .3, "Unexpected original thresholds")
    require(int(f["test_mask_seed"]) == 261501 and int(ext["test_mask_seed"]) == 261801,
            "Unexpected frozen mask seeds")
    require(int(f["test_mask_repeats"]) == int(ext["test_repeats"]) == 100,
            "Unexpected frozen mask repetitions")
    guard(p / "extension_b_evaluate_r8.py", ext["evaluation_source_sha256"])
    guard(p / "r8_holdout_manifest.json", ext["r8_manifest_file_sha256"])
    # Guard further archived components if they are present in this export.
    for name, key in [("extension_b_extract_r8.py", "extractor_source_sha256"),
                      ("extension_b_r10_comparator_development_v2.py", "development_source_sha256"),
                      ("EXTENSION_B_PROTOCOL_V2_PRE_FREEZE.md", "protocol_sha256")]:
        if (p / name).exists():
            guard(p / name, ext[key])
    atlas = read_json(source / "hbn_r10_stream/atlas.json")
    pairs = np.asarray(atlas["pair_indices"], int)
    require(pairs.shape == (64, 2), "Unexpected atlas shape")
    require(set(pairs.ravel()) == set(range(128)), "Atlas not a disjoint full pairing")
    require(np.array_equal(pairs, np.asarray(original["atlas"]["pair_indices"], int)),
            "Atlas differs from original Study 1 freeze")
    geometry = read_json(source / "runtime_and_geometry.json")
    coords = np.asarray(geometry["normalized_E1_E128_coordinates"], float)
    require(coords.shape == (128, 3) and np.isfinite(coords).all(), "Invalid exported geometry")
    require(np.allclose(np.linalg.norm(coords, axis=1), 1, rtol=0, atol=2e-14),
            "Exported coordinates must already be unit-normalized")
    # Do not renormalize the geometry snapshot. Its provenance (including any
    # local regeneration and unpinned historical MNE version) is retained below;
    # exact historical metric reconciliation is required before acceptance.
    coordinate_hash = hashlib.sha256(coords.tobytes()).hexdigest()
    if "coordinate_bytes_sha256" in geometry:
        require(coordinate_hash == geometry["coordinate_bytes_sha256"], "Geometry coordinate hash mismatch")
    mid = coords[pairs].mean(axis=1)
    mid /= np.linalg.norm(mid, axis=1, keepdims=True)
    source_path = p / "study2_crossfit_v02.py"
    guard(source_path, f["study2_source_sha256"])
    code = source_path.read_text(encoding="utf-8")
    tree = ast.parse(code)
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS]
    require(len(nodes) == 6 and {node.name for node in nodes} == FUNCTIONS,
            "Expected exactly six frozen function definitions")
    scope = {"np": np, "coords": coords, "pairs": pairs, "mid": mid}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source_path), "exec"), scope, scope)
    audit["frozen_function_extraction"] = {
        "source_sha256": f["study2_source_sha256"], "only_function_definitions_executed": True,
        "functions": {node.name: hashlib.sha256(ast.get_source_segment(code, node).encode()).hexdigest()
                      for node in nodes},
        "original_top_level_fit_executed": False,
    }
    audit["geometry_runtime_provenance"] = {k: v for k, v in geometry.items()
                                              if k != "normalized_E1_E128_coordinates"}
    return f, ext, original, pairs, coords, scope


def load_cohort(source: Path, cohort: str, f: dict, ext: dict) -> tuple:
    p = source / "hbn_study2"
    prefix = cohort.lower()
    manifest = read_json(p / f"{prefix}_holdout_manifest.json")
    paths = sorted((p / f"{prefix}_participants").glob("sub-*.json"))
    failures = sorted((p / f"{prefix}_failures").glob("sub-*.json"))
    subjects = manifest["subjects"]
    expected_n = 223 if cohort == "R8" else 269
    require(len(subjects) == expected_n, f"Wrong {cohort} manifest length")
    names = [x.stem for x in paths + failures]
    require(len(names) == len(set(names)) == expected_n and set(names) == set(subjects),
            f"Incomplete or duplicate {cohort} extraction accounting")
    if cohort == "R8":
        require(manifest["index_sha256"] == ext["r8_index_sha256"] and
                manifest["manifest_sha256"] == ext["r8_manifest_sha256"], "R8 manifest lineage mismatch")
    else:
        status = manifest["study2_status"]
        require(status["subject_manifest_sha256"] == f["R9_holdout_manifest_sha256"] and
                status["index_sha256"] == f["R9_holdout_metadata_index_sha256"], "R9 manifest lineage mismatch")
    ids, eo, ec, native_insufficient, ledger = [], [], [], [], []
    dataset = "on005512 v1.0.0" if cohort == "R8" else "on005514 v1.0.0"
    for path in paths:
        row = read_json(path)
        require(row["subject"] == path.stem and row["source_dataset"] == dataset,
                f"Participant identity/dataset mismatch: {path.name}")
        require(row["source_path"] == subjects[path.stem], f"Participant source path mismatch: {path.name}")
        if cohort == "R8":
            require(row["extension_b_frozen_sha256"] == EXT and row["study1_sha256"] == S1 and
                    row["study2_sha256"] == S2, "R8 participant freeze lineage mismatch")
        else:
            require(row["study2_frozen_sha256"] == S2 and row["study1_original_r10_frozen_sha256"] == S1,
                    "R9 participant freeze lineage mismatch")
        accepted = int(row["n_valid_both"]) >= 4
        ledger.append({"cohort": cohort, "subject_id": path.stem,
                       "status": "included_original_participant_filter" if accepted else "excluded_native_feature_filter",
                       "n_valid_both": int(row["n_valid_both"])})
        if not accepted:
            native_insufficient.append(path.stem)
            continue
        ids.append(path.stem)
        eo.append([np.nan if x is None else float(x) for x in row["feature"]["open"]])
        ec.append([np.nan if x is None else float(x) for x in row["feature"]["closed"]])
    for path in failures:
        ledger.append({"cohort": cohort, "subject_id": path.stem, "status": "extraction_failure",
                       "n_valid_both": None})
    historical = read_json(p / ("EXTENSION_B_R8_INDEPENDENT_RESULTS.json" if cohort == "R8"
                                else "R9_INDEPENDENT_EVALUATION_RESULTS.json"))
    if cohort == "R8":
        require(len(ids) == historical["n_analyzed_subjects"] == 221 and
                len(paths) == historical["n_saved_records"] and len(failures) == historical["n_recorded_exclusions"],
                "R8 original sample size mismatch")
    else:
        require(len(ids) == historical["n_eligible_feature_subjects"] == 265 and
                len(paths) == historical["n_extracted"] and len(failures) == historical["n_explicit_failure_records"],
                "R9 original sample size mismatch")
    require(len(native_insufficient) == historical["n_native_insufficient"], "Original native filter mismatch")
    require(len(ids) == len(set(ids)), "Duplicate analyzed subject")
    eo, ec = np.asarray(eo, float), np.asarray(ec, float)
    require(eo.shape == ec.shape == (len(ids), 64), "Unexpected feature matrix shape")
    with np.errstate(divide="ignore", invalid="ignore"):
        zo = (eo - np.asarray(f["mu"], float)) / np.asarray(f["sd"], float)
        zc = (ec - np.asarray(f["mu"], float)) / np.asarray(f["sd"], float)
    accounting = {"cohort": cohort, "manifest_participants": len(subjects), "extracted": len(paths),
                  "extraction_failures": len(failures), "native_feature_filter_exclusions": native_insufficient,
                  "analyzed_participants": len(ids), "reference": {}}
    return ids, zo, zc, historical, accounting, ledger, set(subjects)


def replay_cohort(cohort: str, ids: list, zo: np.ndarray, zc: np.ndarray, f: dict,
                  ext: dict, pairs: np.ndarray, coords: np.ndarray, scope: dict) -> tuple:
    sel = np.asarray(f["selected_pair_ids"], int)
    require(len(sel) == len(set(sel)) == 12, "Selected pair count changed")
    q = float(f["EO_threshold"])
    seed = int(f["test_mask_seed"] if cohort == "R9" else ext["test_mask_seed"])
    repeats = 100
    original_masks = list(scope["masks"](seed, repeats))
    require(len(original_masks) == 601, "Original mask enumeration changed")
    data = scope["add_risk"](
        scope["load_rows"](np.arange(len(ids), dtype=int), zo, zc, sel, q, seed, repeats),
        FrozenRisk(f["risk_coefficients"], f["risk_intercept"]))
    require(len(data) == 2 * len(ids) * 601, "Frozen row count mismatch")
    data["subject_id"] = np.asarray(ids, object)[data["subject_idx"].to_numpy(int)]
    data["cohort"] = cohort
    data["deletion_rate"] = data["rate"]
    data["mask_ordinal"] = np.arange(len(data), dtype=int) // (2 * len(ids))
    selected_z = np.vstack((zo[:, sel], zc[:, sel]))
    native_valid = np.isfinite(selected_z)
    native_supra = native_valid & (selected_z > q)
    native_count = native_valid.sum(axis=1)
    native_sup_count = native_supra.sum(axis=1)
    data["native_valid_selected_pairs"] = np.tile(native_count, 601)
    data["native_suprathreshold_pairs"] = np.tile(native_sup_count, 601)
    mask_metadata, surviving_sup, counters = [], [], {}
    for ordinal, (mechanism, rate, erased) in enumerate(original_masks):
        require(len(erased) == round(128 * rate) and len(set(erased)) == len(erased), "Invalid mask cardinality")
        survive = ~np.isin(pairs[sel, 0], erased) & ~np.isin(pairs[sel, 1], erased)
        a = native_valid & survive[None, :]
        part = data.iloc[ordinal * 2 * len(ids):(ordinal + 1) * 2 * len(ids)]
        require((part["mechanism"] == mechanism).all() and (part["rate"] == rate).all(), "Frozen mask row order mismatch")
        require(np.array_equal(part["subject_idx"].to_numpy(), np.tile(np.arange(len(ids)), 2)), "Frozen participant row order mismatch")
        require(part["state"].tolist() == ["EO"] * len(ids) + ["EC"] * len(ids), "Frozen state row order mismatch")
        require(np.array_equal(a.sum(axis=1), part["n_present"].to_numpy()), "Pair survival replay mismatch")
        surviving_sup.append((native_supra & survive[None, :]).sum(axis=1))
        centroid = coords[erased].mean(axis=0) if len(erased) else np.zeros(3)
        key = (mechanism, rate)
        repeat_index = counters.get(key, 0)
        counters[key] = repeat_index + 1
        mask_metadata.append({"cohort": cohort, "mask_ordinal": ordinal, "mechanism": mechanism,
                              "deletion_rate": rate, "repeat_index": repeat_index,
                              "n_erased_electrodes": len(erased), "n_erased_selected_pairs": int((~survive).sum()),
                              "erased_electrodes_zero_based": erased.tolist(),
                              "erased_electrode_names": [f"E{x + 1}" for x in erased],
                              "erased_coordinate_centroid_x": centroid[0],
                              "erased_coordinate_centroid_y": centroid[1],
                              "erased_coordinate_centroid_z": centroid[2],
                              "erased_electrode_spatial_concentration": float(np.linalg.norm(centroid))})
    data["surviving_suprathreshold_pairs"] = np.concatenate(surviving_sup)
    data["latent_suprathreshold_evidence"] = data["surviving_suprathreshold_pairs"] > 0
    data["reference_decision"] = np.where(data["reference_ok"], np.where(data["reference_alert"], "positive", "negative"), "unavailable")
    data["masked_decision"] = np.where(data["available"], np.where(data["alarm"], "positive", "negative"), "unavailable")
    good = np.asarray(data["reference_ok"] & data["available"])
    mandatory = good & (np.asarray(data["alarm"]) | (data["lost_erased_pairs"].to_numpy() == 0))
    actions = {"frozen_spatial_hybrid": scope["action"](data, float(f["report_hybrid_tau"]))}
    if cohort == "R8":
        x = scope["xcols"](data)
        score = expit(x[:, [0, 1, 2, 4]] @ np.asarray(ext["nonspatial_coefficients"], float)
                      + float(ext["nonspatial_intercept"]))
        cutoff = np.full(len(data), np.nan)
        for mechanism in ("random", "spatial_cap"):
            cutoff[data["mechanism"].to_numpy() == mechanism] = ext["comparator_thresholds_at_R10_calibration"][mechanism]["nonspatial_risk"]
        report = mandatory | (good & ~mandatory & (score <= cutoff))
        # This is the original R8 comparator action rule. It has no risk-ABSTAIN band.
        actions["nonspatial_risk"] = np.where(report, "REPORT", np.where(good, "QUALIFY", "ABSTAIN"))
        data["nonspatial_risk_value"] = score
        data["nonspatial_report_cutoff"] = cutoff
    exact = np.where(mandatory, "REPORT", np.where(good, "QUALIFY", "ABSTAIN"))
    return data, actions, exact, mask_metadata


def compare_metrics(actual: dict, expected: dict, label: str, checks: list) -> None:
    require(set(actual) == set(expected), f"Historical metric keys differ: {label}")
    for key, value in expected.items():
        observed = actual[key]
        if value is None:
            ok = observed is None
        elif isinstance(value, (int, bool)):
            ok = observed == value
        else:
            ok = observed is not None and abs(float(observed) - float(value)) <= 1e-12
        require(ok, f"Historical replay mismatch: {label}/{key}: {observed} != {value}")
    checks.append({"label": label, "fields_checked": len(expected), "passed": True})


def reconcile(cohort: str, data: pd.DataFrame, actions: dict, exact: np.ndarray,
              historical: dict, scope: dict) -> list:
    checks = []
    rows = historical["by_rate_and_pattern"] if cohort == "R9" else historical["by_rate_mechanism"]
    for row in rows:
        rate, mechanism = float(row["deletion_rate"]), row["mechanism"]
        group = data[(data["rate"] == rate) & (data["mechanism"] == mechanism)]
        ix = group.index.to_numpy(int)
        if cohort == "R9":
            variants = [("hybrid", actions["frozen_spatial_hybrid"], row["hybrid"]),
                        ("exact", exact, row["exact"])]
        else:
            variants = [(name, actions[name], row["strategies"][name]) for name in POLICIES[cohort]]
        for name, aa, expected in variants:
            actual = scope["metrics"](group, aa[ix])
            compare_metrics(actual, expected, f"{cohort}/{mechanism}/{rate}/{name}", checks)
    require(len(checks) == 14, "Missing historical conditions")
    return checks


def risk_reachability(data: pd.DataFrame, f: dict) -> dict:
    """Bound the frozen spatial risk on every eligible masked negative.

    For 12 selected pairs and >=4 present, a in [0,2/3]. A negative
    implies b=clip(q-max, -5,5)>=0. Unit pair midpoints imply c<=1.
    The b and ab coefficients are negative, and a, a^2, c coefficients
    positive, so dropping b terms and setting a=2/3,c=1 is an upper bound.
    This is a bound on this frozen model's *predicted* risk, not its true risk.
    """
    coef = np.asarray(f["risk_coefficients"], float)
    require(coef.shape == (5,), "Unexpected risk feature dimension")
    require(np.all(coef[[0, 3, 4]] > 0) and np.all(coef[[1, 2]] < 0),
            "Risk coefficient signs do not support the analytic bound")
    a_max = (12 - 4) / 12
    logit_bound = float(f["risk_intercept"]) + coef[0] * a_max + coef[4] * a_max ** 2 + coef[3]
    prob_bound = float(expit(logit_bound))
    valid = data["reference_ok"] & data["available"] & ~data["alarm"]
    negative = data.loc[valid]
    require((negative["frac_lost"] >= 0).all() and
            (negative["frac_lost"] <= a_max + 1e-14).all(), "Lost-fraction domain violation")
    require((negative["margin"] >= 0).all(), "Negative-call margin domain violation")
    require((negative["spatial_concentration"] <= 1 + 1e-12).all(), "Spatial concentration domain violation")
    require((negative["miss_risk"] <= prob_bound + 1e-12).all(), "Observed risk exceeds analytic bound")
    require(prob_bound < float(f["qualify_tau"]), "Frozen eligible-risk abstention is not proved unreachable")
    maxima = []
    for (state, mechanism, rate), group in negative.groupby(["state", "mechanism", "rate"], sort=True):
        maxima.append({"state": state, "mechanism": mechanism, "deletion_rate": rate,
                       "n_eligible_negatives": len(group),
                       "maximum_predicted_risk": float(group["miss_risk"].max())})
    return {"cohort": str(data["cohort"].iloc[0]), "policy": "frozen_spatial_hybrid",
            "analytic_logit_upper_bound": float(logit_bound), "analytic_predicted_risk_upper_bound": prob_bound,
            "qualify_threshold": float(f["qualify_tau"]), "eligible_risk_abstention_unreachable": True,
            "maximum_observed_eligible_negative_predicted_risk": float(negative["miss_risk"].max()),
            "domain": {"lost_fraction_min": 0, "lost_fraction_max": a_max, "negative_margin_min": 0,
                       "spatial_concentration_max": 1, "minimum_present_pairs": 4, "selected_pairs": 12},
            "bound_expression": "expit(intercept + coef_a*(2/3) + coef_a2*(4/9) + coef_c)",
            "interpretation": "Only the frozen model's prediction is bounded. This does not bound actual omission probability. All ABSTAIN among reference-eligible states is therefore mechanical ineligibility; eligible gate interceptions use QUALIFY.",
            "observed_maxima_by_condition": maxima}


def add_categories(data: pd.DataFrame, action: np.ndarray, policy: str) -> pd.DataFrame:
    d = data.copy()
    d["policy"] = policy
    d["action"] = action
    ref = d["reference_ok"].to_numpy(bool)
    pos = ref & d["reference_alert"].to_numpy(bool)
    eligible = d["available"].to_numpy(bool)
    alarm = d["alarm"].to_numpy(bool)
    report, qualify, abstain = action == "REPORT", action == "QUALIFY", action == "ABSTAIN"
    omission = pos & eligible & ~alarm
    silent, qual, risk_abs = omission & report, omission & qualify, omission & abstain
    unavailable = pos & ~eligible
    evidence = d["latent_suprathreshold_evidence"].to_numpy(bool)
    flags = {
        "all_state_mask_cases": np.ones(len(d), bool),
        "native_reference_invalid_cases": ~ref,
        "reference_eligible_cases": ref, "reference_positive_cases": pos,
        "reference_negative_cases": ref & ~pos,
        "masked_eligible_cases": ref & eligible, "masked_ineligible_cases": ref & ~eligible,
        "positive_eligible_cases": pos & eligible, "retained_positive": pos & eligible & alarm,
        "eligible_omissions": omission, "silent_omissions": silent, "qualify_omissions": qual,
        "risk_abstain_omissions": risk_abs, "intercepted_omissions": qual | risk_abs,
        "unavailable_positive": unavailable, "total_positive_assessment_loss": omission | unavailable,
        "report_cases": ref & report, "qualify_cases": ref & qualify, "abstain_cases": ref & abstain,
        "withheld_eligible_cases": ref & eligible & ~report,
        "report_negative_cases": ref & eligible & ~alarm & report,
        "qualify_negative_cases": ref & eligible & ~alarm & qualify,
        "risk_abstain_negative_cases": ref & eligible & ~alarm & abstain,
        "unavailable_positive_with_suprathreshold_evidence": unavailable & evidence,
        "unavailable_positive_without_suprathreshold_evidence": unavailable & ~evidence,
    }
    require(set(flags) == set(COUNT_COLUMNS), "Count column specification mismatch")
    for name, values in flags.items():
        d[name] = values
    d["positive_outcome"] = np.select(
        [flags["retained_positive"], silent, qual, risk_abs, unavailable],
        ["retained_positive", "silent_report_omission", "qualified_omission", "eligible_risk_abstention", "unavailable_assessment"],
        default="not_reference_positive")
    return d


def invariants(data: pd.DataFrame, policy: str) -> dict:
    ref, eligible = data["reference_ok"].to_numpy(bool), data["available"].to_numpy(bool)
    pred, full = data["alarm"].to_numpy(bool), data["reference_alert"].to_numpy(bool)
    act = data["action"].to_numpy()
    checks = {
        "no_eligible_new_positive": int((ref & eligible & pred & ~full).sum()),
        "all_ineligible_abstain": int(((~eligible | ~ref) & (act != "ABSTAIN")).sum()),
        "eligible_positive_report": int((ref & eligible & pred & (act != "REPORT")).sum()),
        "reports_are_eligible": int(((act == "REPORT") & ~(ref & eligible)).sum()),
        "masked_alert_matches_latent_evidence_when_eligible": int((pred != (eligible & data["latent_suprathreshold_evidence"].to_numpy(bool))).sum()),
    }
    partition = data[["retained_positive", "silent_omissions", "qualify_omissions", "risk_abstain_omissions", "unavailable_positive"]].sum(axis=1).to_numpy()
    checks["five_way_partition"] = int((partition != data["reference_positive_cases"].to_numpy(int)).sum())
    checks["common_denominator_interception_identity"] = int((data["eligible_omissions"].to_numpy(int) - data["silent_omissions"].to_numpy(int) != data["intercepted_omissions"].to_numpy(int)).sum())
    checks["gate_coverage_identity"] = int((data["masked_eligible_cases"].to_numpy(int) - data["report_cases"].to_numpy(int) != data["withheld_eligible_cases"].to_numpy(int)).sum())
    checks["omission_matches_historical_mismatch"] = int((data["eligible_omissions"].to_numpy(bool) != data["mismatch"].to_numpy(bool)).sum())
    no = data[data["rate"] == 0]
    checks["zero_loss_omissions"] = int(no["eligible_omissions"].sum())
    checks["zero_loss_extra_gate_withholding"] = int(no["withheld_eligible_cases"].sum())
    checks["zero_loss_positive_ineligibility"] = int(no["unavailable_positive"].sum())
    if policy == "nonspatial_risk":
        checks["original_nonspatial_no_eligible_risk_abstention"] = int(data["risk_abstain_negative_cases"].sum())
    require(all(value == 0 for value in checks.values()), f"Invariant failure for {policy}: {checks}")
    return {"violation_counts": checks, "passed": True}


def bootstrap_weights(n: int, seed: int, repeats: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, n, size=(repeats, n))
    # Same participant multiplicities are reused across every state, mask,
    # mechanism and policy. All arithmetic remains exact at these count sizes.
    return np.asarray([np.bincount(row, minlength=n) for row in draws], dtype=float)


def ratio(num: Any, den: Any) -> np.ndarray:
    a, b = np.broadcast_arrays(np.asarray(num, float), np.asarray(den, float))
    out = np.full(a.shape, np.nan)
    np.divide(a, b, out=out, where=b > 0)
    return out


def summary_interval(samples: np.ndarray) -> dict:
    good = np.isfinite(samples)
    bounds = np.quantile(samples[good], [.025, .975]) if good.any() else [np.nan, np.nan]
    return {"ci95_low": float(bounds[0]), "ci95_high": float(bounds[1]),
            "bootstrap_defined_replicates": int(good.sum()),
            "bootstrap_undefined_replicates": int((~good).sum())}


def metric_record(context: dict, name: str, num: float, den: float, samples: np.ndarray,
                  unit: str, level: str, numerator_name: str, denominator_name: str) -> dict:
    return {**context, "analysis_level": level, "metric": name, "numerator_name": numerator_name,
            "denominator_name": denominator_name, "numerator": int(num), "denominator": int(den),
            "estimate": float(ratio(num, den)), "unit": unit,
            "point_estimate_defined": bool(den > 0), **summary_interval(samples)}


def group_counts(d: pd.DataFrame, context: dict, n: int) -> tuple:
    sub = d["subject_idx"].to_numpy(int)
    per = np.zeros((n, len(COUNT_COLUMNS)), dtype=float)
    np.add.at(per, sub, d[COUNT_COLUMNS].to_numpy(dtype=float))
    total = per.sum(axis=0)
    record = {**context, "n_participants": n,
              "n_reference_eligible_participants": int((per[:, COUNT_COLUMNS.index("reference_eligible_cases")] > 0).sum()),
              "n_reference_positive_participants": int((per[:, COUNT_COLUMNS.index("reference_positive_cases")] > 0).sum()),
              "n_masks": int(d["mask_ordinal"].nunique()),
              **{name: int(total[j]) for j, name in enumerate(COUNT_COLUMNS)}}
    return per, total, record


def descriptive_patterns(d: pd.DataFrame) -> tuple:
    keys = CONDITION + ["native_suprathreshold_pairs"]
    redundancy = d.groupby(keys, sort=True, dropna=False)[COUNT_COLUMNS].sum().reset_index()
    key2 = CONDITION + ["mask_ordinal", "lost_erased_pairs"]
    masks = d.groupby(key2, sort=True, dropna=False)[COUNT_COLUMNS].sum().reset_index()
    for frame in (redundancy, masks):
        for name, a, b, _ in METRICS:
            frame[name + "_estimate"] = ratio(frame[a].to_numpy(), frame[b].to_numpy())
    return redundancy, masks


def analyze_policy(d: pd.DataFrame, ids: list, weights: np.ndarray, output_lists: dict,
                   paired_cache: dict) -> None:
    n = len(ids)
    ci = {name: j for j, name in enumerate(COUNT_COLUMNS)}
    for keys, group in d.groupby(CONDITION, sort=True, dropna=False):
        context = dict(zip(CONDITION, keys))
        per, total, counts = group_counts(group, context, n)
        output_lists["counts"].append(counts)
        bs = weights @ per
        sample_cache = {}
        for name, numerator, denominator, unit in METRICS:
            samples = ratio(bs[:, ci[numerator]], bs[:, ci[denominator]])
            row = metric_record(context, name, total[ci[numerator]], total[ci[denominator]],
                                samples, unit, "state_mask", numerator, denominator)
            output_lists["metrics"].append(row)
            sample_cache[("state_mask", name)] = (row, samples)
        positive = per[:, ci["reference_positive_cases"]] > 0
        positive_bs = weights @ positive.astype(float)
        for name, count in RECORDING_EVENTS.items():
            event = positive & (per[:, ci[count]] > 0)
            samples = ratio(weights @ event.astype(float), positive_bs)
            row = metric_record(context, name, int(event.sum()), int(positive.sum()), samples,
                                "fraction", "recording_fixed_mask_set", name + "_participants",
                                "reference_positive_participants")
            row["n_masks_in_fixed_stress_set"] = counts["n_masks"]
            output_lists["recording"].append(row)
            sample_cache[("recording_fixed_mask_set", name)] = (row, samples)
        if context["cohort"] == "R8":
            paired_cache[(context["state"], context["mechanism"], context["deletion_rate"], context["policy"])] = sample_cache
        native = group.groupby("subject_idx", sort=True)[["native_valid_selected_pairs", "native_suprathreshold_pairs"]].first()
        for i in np.flatnonzero(positive):
            participant = {**context, "subject_id": ids[i], "n_masks": counts["n_masks"],
                           "native_valid_selected_pairs": int(native.loc[i, "native_valid_selected_pairs"]),
                           "native_suprathreshold_pairs": int(native.loc[i, "native_suprathreshold_pairs"]),
                           **{name: int(per[i, j]) for j, name in enumerate(COUNT_COLUMNS)}}
            for name, count in RECORDING_EVENTS.items():
                participant[name] = bool(per[i, ci[count]] > 0)
                participant[count + "_fraction_of_masks"] = float(ratio(per[i, ci[count]], per[i, ci["reference_positive_cases"]]))
            output_lists["burdens"].append(participant)
    redundancy, masks = descriptive_patterns(d)
    output_lists["redundancy"].append(redundancy)
    output_lists["mask_patterns"].append(masks)


def paired_differences(cache: dict) -> list:
    result = []
    for state, mechanism, rate, policy in sorted(cache):
        if policy != "frozen_spatial_hybrid":
            continue
        left = cache[(state, mechanism, rate, policy)]
        right = cache[(state, mechanism, rate, "nonspatial_risk")]
        require(set(left) == set(right), "Paired metric specification mismatch")
        for (level, name), (lr, ls) in left.items():
            rr, rs = right[(level, name)]
            samples = ls - rs
            result.append({"cohort": "R8", "state": state, "mechanism": mechanism, "deletion_rate": rate,
                           "contrast": "frozen_spatial_hybrid_minus_nonspatial_risk", "analysis_level": level,
                           "metric": name, "spatial_numerator": lr["numerator"], "spatial_denominator": lr["denominator"],
                           "nonspatial_numerator": rr["numerator"], "nonspatial_denominator": rr["denominator"],
                           "spatial_estimate": lr["estimate"], "nonspatial_estimate": rr["estimate"],
                           "estimate_difference": lr["estimate"] - rr["estimate"],
                           "unit": "fraction_difference" if lr["unit"] == "fraction" else "cases_per_intercept_difference",
                           **summary_interval(samples)})
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, default=Path("source"))
    ap.add_argument("--output", type=Path, default=Path("results"))
    ap.add_argument("--plan", type=Path, default=Path(__file__).resolve().parent / "analysis_plan.json")
    ap.add_argument("--overwrite", action="store_true", help="Explicitly replace generated files in an existing output directory")
    args = ap.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    require(not output.is_relative_to(source), "Output must not be written inside immutable source")
    output.mkdir(parents=True, exist_ok=True)
    require(args.overwrite or not any(output.iterdir()), "Output directory is not empty; use a fresh directory or --overwrite")
    plan = read_json(args.plan)
    require(plan["bootstrap"]["replicates"] == 10000, "Expected 10,000 planned bootstrap replicates")
    audit = {"analysis_id": plan["analysis_id"], "status": "started", "started_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
             "analysis_plan_sha256": sha(args.plan), "engine_sha256": sha(Path(__file__)),
             "post_hoc": True, "no_fit_no_recalibration_no_new_masks": True,
             "local_runtime": {"python": sys.version, "numpy": np.__version__, "pandas": pd.__version__,
                               "scipy": scipy.__version__, "platform": platform.platform()}}
    try:
        f, ext, original, pairs, coords, scope = setup_sources(source, audit)
        out = {key: [] for key in ("counts", "metrics", "recording", "burdens", "redundancy", "mask_patterns")}
        paired_cache, all_records, all_masks, accounting, ledger = {}, [], [], [], []
        all_subject_sets, reconciliation, invariant_checks = {}, [], []
        bootstrap_audit, risk_bounds = {}, []
        for cohort in ("R8", "R9"):
            print(f"Replaying {cohort} frozen policies", flush=True)
            ids, zo, zc, historic, account, rows, subjects = load_cohort(source, cohort, f, ext)
            all_subject_sets[cohort] = subjects
            ledger.extend(rows)
            data, actions, exact, masks = replay_cohort(cohort, ids, zo, zc, f, ext, pairs, coords, scope)
            reconciliation.extend(reconcile(cohort, data, actions, exact, historic, scope))
            risk_bounds.append(risk_reachability(data, f))
            for state in ("EO", "EC"):
                no = data[(data["rate"] == 0) & (data["state"] == state)]
                account["reference"][state] = {
                    "eligible": int(no["reference_ok"].sum()), "ineligible": int((~no["reference_ok"]).sum()),
                    "positive": int((no["reference_ok"] & no["reference_alert"]).sum()),
                    "negative": int((no["reference_ok"] & ~no["reference_alert"]).sum()),
                }
            accounting.append(account)
            all_masks.extend(masks)
            seed = int(plan["bootstrap"]["seed_" + cohort])
            weights = bootstrap_weights(len(ids), seed, 10000)
            require(np.all(weights.sum(axis=1) == len(ids)), "Invalid participant-bootstrap multiplicities")
            bootstrap_audit[cohort] = {"seed": seed, "replicates": 10000, "participants": len(ids),
                                     "weights_sha256": hashlib.sha256(weights.astype("<u2").tobytes()).hexdigest(),
                                     "weights_shared_across_all_conditions_and_policies": True,
                                     "ordered_subject_ids": ids}
            for policy in POLICIES[cohort]:
                print(f"Decomposing {cohort}/{policy} and participant-bootstrap intervals", flush=True)
                d = add_categories(data, actions[policy], policy)
                invariant_checks.append({"cohort": cohort, "policy": policy, **invariants(d, policy)})
                analyze_policy(d, ids, weights, out, paired_cache)
                all_records.append(d)
        require(not all_subject_sets["R8"] & all_subject_sets["R9"], "R8/R9 manifest participant overlap")
        r10 = set(original["train_ids"]) | set(original["cal_ids"])
        for cohort, subjects in all_subject_sets.items():
            require(not subjects & r10, f"{cohort}/R10 participant overlap")
        audit["participant_nonoverlap"] = {"R8_R9": 0, "R8_R10": 0, "R9_R10": 0,
                                          "R11": "Not independently rechecked unless R11 IDs are exported; no new claim made."}
        # Preserve original row order within each cohort/policy, including native-invalid states.
        print("Writing complete row-level and aggregate outputs", flush=True)
        records = pd.concat(all_records, ignore_index=True, sort=False)
        records.to_csv(output / "state_mask_records.csv.gz", index=False,
                       compression={"method": "gzip", "compresslevel": 6, "mtime": 0})
        pd.DataFrame(out["counts"]).to_csv(output / "counts_by_condition.csv", index=False)
        pd.DataFrame(out["metrics"]).to_csv(output / "metrics_by_condition.csv", index=False)
        pd.DataFrame(out["recording"]).to_csv(output / "recording_level_metrics.csv", index=False)
        pd.DataFrame(out["burdens"]).to_csv(output / "participant_burden.csv", index=False)
        pd.DataFrame(paired_differences(paired_cache)).to_csv(output / "R8_paired_policy_differences.csv", index=False)
        pd.concat(out["redundancy"], ignore_index=True).to_csv(output / "failure_patterns_by_native_redundancy.csv", index=False)
        mask_frame = pd.DataFrame(all_masks)
        join_cols = ["cohort", "mask_ordinal", "erased_coordinate_centroid_x", "erased_coordinate_centroid_y",
                     "erased_coordinate_centroid_z", "erased_electrode_spatial_concentration", "n_erased_electrodes"]
        mask_patterns = pd.concat(out["mask_patterns"], ignore_index=True).merge(mask_frame[join_cols], on=["cohort", "mask_ordinal"], validate="many_to_one")
        mask_patterns.to_csv(output / "failure_patterns_by_mask.csv", index=False)
        pd.DataFrame(ledger).to_csv(output / "participant_accounting.csv", index=False)
        write_json(output / "cohort_accounting.json", accounting)
        write_json(output / "masks.json", all_masks)
        write_json(output / "historical_reconciliation.json", reconciliation)
        write_json(output / "analysis_metadata.json", {
            "analysis_plan": plan, "fraction_units": "Multiply fraction estimates and CI endpoints by 100 to obtain percentages; paired fraction differences by 100 give percentage points.",
            "unbounded_ratio": "withheld_per_intercepted_omission is cases per intercepted eligible omission, not a percentage.",
            "metrics": [{"metric": name, "numerator": num, "denominator": den, "unit": unit} for name, num, den, unit in METRICS],
            "recording_level": "Any-event measures refer to the fixed 100-mask stress set (one mask at zero loss), not encounter probabilities.",
            "reference": "The same frozen model's native-QC-valid decision, not clinical ground truth.",
            "ineligible": "Ineligible assessments remain unavailable, not genuine negatives. Surviving suprathreshold evidence in ineligible cases is recorded separately.",
            "inference": "Pointwise descriptive participant-cluster percentile 95% intervals conditional on fixed masks and models; no multiplicity-adjusted confirmatory claim.",
            "zero_event_ci": "A degenerate empirical-bootstrap interval at zero is not a general population upper bound or a clinical safety certificate.",
            "undefined": "Zero denominators yield missing estimates; bootstrap undefined-replicate counts are explicit.",
            "policy_semantics": {"frozen_spatial_hybrid": "Original REPORT/QUALIFY/eligible risk-ABSTAIN rule, plus mechanical ABSTAIN.",
                                 "nonspatial_risk": "Original R8 mechanism-specific report cutoff; all eligible withheld calls are QUALIFY, not risk-ABSTAIN."},
            "source_rows": "All rows retained by the original participant filter are included, including state-specific native-reference-invalid rows; those rows do not enter inferential denominators.",
        })
        # A second hash-only check verifies that neither this engine nor concurrent
        # processes changed any source bytes during the calculation.
        after = validate_manifest(source)
        require(after["manifest_sha256"] == audit["source_manifest"]["manifest_sha256"], "Source manifest changed during analysis")
        require(sha(args.plan) == audit["analysis_plan_sha256"], "Analysis plan changed during calculation")
        audit.update({"status": "passed", "historical_reconciliation_groups": len(reconciliation),
                      "historical_reconciliation_fields": sum(x["fields_checked"] for x in reconciliation),
                      "invariants": invariant_checks, "bootstrap": bootstrap_audit,
                      "frozen_risk_reachability": risk_bounds,
                      "same_binary_predictions_across_R8_policies": True,
                      "native_reference_invalid_rows_preserved": int(records["native_reference_invalid_cases"].sum()),
                      "condition_rows": len(out["counts"]), "state_mask_rows": len(records),
                      "finished_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                      "independent_review_status": "Pending separate independent replay; this file reports engine self-checks only."})
        audit["output_sha256"] = {p.name: sha(p) for p in output.iterdir() if p.is_file() and p.name != "audit.json"}
        write_json(output / "audit.json", audit)
        print(json.dumps({"status": "passed", "conditions": len(out["counts"]),
                          "state_mask_rows": len(records), "historical_groups": len(reconciliation)}), flush=True)
    except Exception as exc:
        audit.update({"status": "failed", "error_type": type(exc).__name__, "error": str(exc),
                      "traceback": traceback.format_exc()})
        write_json(output / "audit.json", audit)
        raise


if __name__ == "__main__":
    main()
