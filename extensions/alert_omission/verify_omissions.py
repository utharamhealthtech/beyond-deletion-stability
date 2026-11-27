#!/usr/bin/env python3
"""Independent read-only replay of frozen R8/R9 alert-omission counts.

This verifier does not import the main omission engine, execute archived scripts,
fit any model, or write to source/. It evaluates masks directly using arrays,
classifies risk gates in log-odds space, checks the historical published
aggregates, and compares all integer counts with the new main analysis CSV.
No new EEG extraction or experimental policy selection occurs here.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from decimal import Decimal, localcontext
from pathlib import Path

import numpy as np
from scipy.special import expit


S1 = "f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a"
S2 = "788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af"
EXT = "d4d01fe3c56ba2670d5b88ef592871d066c35d1203766489a3c370ad1791c83f"
ANCHORS = {
    "hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json": S1,
    "hbn_r10_stream/atlas.json": "b855ac90da3a470e44bfdbafd9c9e02e089d8f16108a1bbd6ae0252e54dc5068",
    "hbn_study2/STUDY2_FROZEN_BEFORE_R9.json": S2,
    "hbn_study2/EXTENSION_B_FROZEN_BEFORE_R8.json": EXT,
    "hbn_study2/study2_crossfit_v02.py": "8aad53a7168649de641e4593189b456f1450e8d69ae10f9aee3a3b6e2219e3e0",
    "hbn_study2/evaluate_frozen_r9.py": "c9a98637e93932a637577750586991a6b7d5d22ef9146038bc2b25cc80fb18a0",
    "hbn_study2/extension_b_evaluate_r8.py": "b3e15c8ae5813cfe102ef1f736c82d7cca5448acbf49b0d9128f5eae793f1c5a",
    "hbn_study2/R9_INDEPENDENT_EVALUATION_RESULTS.json": "6b51b7a85c12438cad2694d61a2fa9e379136290bd096f784cc90d477728d382",
    "hbn_study2/EXTENSION_B_R8_INDEPENDENT_RESULTS.json": "69d1b44537f5ab4195c109283ff57759ba177d61e767ee51b02709589e873c0f",
    "hbn_study2/EXTENSION_B_R8_VERIFIED_SUMMARY.json": "8ad1295e9abdc7c9a93e51dd5b08635c8ef8a339f79e17bf004de24a1bfba516",
    "hbn_study2/EXTENSION_B_PROTOCOL_V2_PRE_FREEZE.md": "71779262d30538d5a5de6bb675d3bf41654e75e85f4acf2628bd40adc2690e08",
}
COUNT_FIELDS = [
    "n_participants", "n_reference_eligible_participants",
    "n_reference_positive_participants", "n_masks", "all_state_mask_cases",
    "reference_eligible_cases", "reference_positive_cases", "masked_eligible_cases",
    "positive_eligible_cases", "retained_positive", "eligible_omissions",
    "silent_omissions", "qualify_omissions", "risk_abstain_omissions",
    "intercepted_omissions", "unavailable_positive", "total_positive_assessment_loss",
    "report_cases", "qualify_cases", "abstain_cases", "withheld_eligible_cases",
    "report_negative_cases", "unavailable_positive_with_suprathreshold_evidence",
    "unavailable_positive_without_suprathreshold_evidence",
]
PARTITION = [
    "retained_positive", "silent_omissions", "qualify_omissions",
    "risk_abstain_omissions", "unavailable_positive",
]
KEY_FIELDS = ["cohort", "state", "mechanism", "deletion_rate", "policy"]
BOOTSTRAP_FIELDS = [
    "reference_positive_cases", "reference_eligible_cases", "silent_omissions",
    "eligible_omissions", "intercepted_omissions", "withheld_eligible_cases",
]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def masks(coords: np.ndarray, seed: int):
    """Replay the frozen full generator order, preserving duplicate cap masks."""
    rng = np.random.default_rng(seed)
    yield 0.0, "none", np.zeros(128, dtype=bool)
    for rate in (0.15, 0.30, 0.45):
        k = round(128 * rate)
        for mechanism in ("random", "spatial_cap"):
            for _ in range(100):
                if mechanism == "random":
                    erased = rng.choice(128, size=k, replace=False)
                else:
                    centre = rng.integers(128)
                    erased = np.argsort(-coords @ coords[centre])[:k]
                unavailable = np.zeros(128, dtype=bool)
                unavailable[erased] = True
                require(int(unavailable.sum()) == k, "Incorrect physical deletion count")
                yield rate, mechanism, unavailable


def load_cohort(source: Path, cohort: str, freeze: dict):
    label, count, excluded, dataset = {
        "R9": ("r9", 265, 4, "on005514 v1.0.0"),
        "R8": ("r8", 221, 2, "on005512 v1.0.0"),
    }[cohort]
    folder = source / "hbn_study2"
    paths = sorted((folder / f"{label}_participants").glob("sub-*.json"))
    failures = sorted((folder / f"{label}_failures").glob("sub-*.json"))
    require(len(paths) == count, f"{cohort}: incomplete participant export ({len(paths)}/{count})")
    require(len(failures) == excluded, f"{cohort}: incomplete failure export")
    manifest = read_json(folder / f"{label}_holdout_manifest.json")["subjects"]
    path_ids = {p.stem for p in paths}
    failure_ids = {p.stem for p in failures}
    require(not path_ids & failure_ids, f"{cohort}: overlapping success/failure records")
    require(path_ids | failure_ids == set(manifest), f"{cohort}: manifest accounting mismatch")
    ids, open_rows, closed_rows = [], [], []
    participant_hashes = {}
    for path in paths:
        d = read_json(path)
        require(d["subject"] == path.stem, f"{path}: ID mismatch")
        require(d["source_dataset"] == dataset, f"{path}: wrong release")
        require(d["source_path"] == manifest[path.stem], f"{path}: source path mismatch")
        require(d["n_valid_both"] >= 4, f"{path}: changes original native eligibility count")
        if cohort == "R9":
            require(d["study2_frozen_sha256"] == S2, f"{path}: Study 2 lineage mismatch")
            require(d["study1_original_r10_frozen_sha256"] == S1, f"{path}: Study 1 lineage mismatch")
        else:
            require(d["extension_b_frozen_sha256"] == EXT, f"{path}: extension lineage mismatch")
            require(d["study1_sha256"] == S1 and d["study2_sha256"] == S2, f"{path}: study lineage mismatch")
        for state in ("open", "closed"):
            require(len(d["feature"][state]) == 64, f"{path}: wrong pair vector length")
        ids.append(path.stem)
        open_rows.append(d["feature"]["open"])
        closed_rows.append(d["feature"]["closed"])
        participant_hashes[path.stem] = digest(path)
    selected = np.asarray(freeze["selected_pair_ids"], dtype=int)
    mu = np.asarray(freeze["mu"], dtype=float)[selected]
    sd = np.asarray(freeze["sd"], dtype=float)[selected]
    require(np.isfinite(mu).all() and np.isfinite(sd).all() and (sd > 0).all(), "Invalid selected normalizers")
    # Independently transform only selected coordinates; no frozen-script import.
    z = {}
    for state, rows in (("EO", open_rows), ("EC", closed_rows)):
        values = np.asarray(rows, dtype=float)[:, selected]
        z[state] = (values - mu[None, :]) / sd[None, :]
    return ids, z, participant_hashes


def direct_replay(source: Path, freeze: dict, extension: dict, coords: np.ndarray, pair_indices: np.ndarray):
    all_counts = []
    cohort_info = {}
    geometry_checks = {}
    spatial_mask_checks = {}
    source_rows = {}
    bootstrap_participants = {}
    normalized_midpoints = (coords[pair_indices[:, 0]] + coords[pair_indices[:, 1]]) / 2
    normalized_midpoints /= np.linalg.norm(normalized_midpoints, axis=1)[:, None]
    selected = np.asarray(freeze["selected_pair_ids"], dtype=int)
    support = pair_indices[selected]
    directions = normalized_midpoints[selected]
    q = float(freeze["EO_threshold"])
    threshold_logits = {t: math.log(t / (1 - t)) for t in (0.30, 0.80)}
    coefficient = np.asarray(freeze["risk_coefficients"], dtype=float)
    nonspatial_coefficient = np.asarray(extension["nonspatial_coefficients"], dtype=float)
    numerical = {
        "hybrid_logit_expit_action_disagreements": 0,
        "nonspatial_logit_expit_action_disagreements": 0,
        "minimum_hybrid_tau_probability_distance": math.inf,
        "minimum_hybrid_qualify_probability_distance": math.inf,
        "minimum_nonspatial_cutoff_probability_distance": math.inf,
    }
    for cohort, seed in (("R9", int(freeze["test_mask_seed"])), ("R8", int(extension["test_mask_seed"]))):
        ids, zstates, hashes = load_cohort(source, cohort, freeze)
        source_rows[cohort] = ids
        policies = ["frozen_spatial_hybrid"] + (["nonspatial_risk"] if cohort == "R8" else [])
        native = {}
        for state, values in zstates.items():
            finite = np.isfinite(values)
            eligible = finite.sum(axis=1) >= 4
            maxval = np.max(np.where(finite, values, -np.inf), axis=1)
            native[state] = (finite, eligible, eligible & (maxval > q))
        cohort_info[cohort] = {
            "n_participants": len(ids),
            "subject_ids": ids,
            "participant_sha256": hashes,
            "states": {state: {"reference_eligible": int(n[1].sum()), "reference_positive": int(n[2].sum())} for state, n in native.items()},
            "n_reference_eligible_subjects_either_state": int((native["EO"][1] | native["EC"][1]).sum()),
        }
        aggregates = {}
        mask_digest = hashlib.sha256()
        for mask_ordinal, (rate, mechanism, erased) in enumerate(masks(coords, seed)):
            mask_digest.update(erased.astype(np.uint8).tobytes())
            survive = ~(erased[support[:, 0]] | erased[support[:, 1]])
            no_selected_erasure = bool(survive.all())
            for state in ("EO", "EC"):
                finite, reference_ok, reference_positive = native[state]
                present = finite & survive[None, :]
                n_present = present.sum(axis=1)
                available = n_present >= 4
                score = np.max(np.where(present, zstates[state], -np.inf), axis=1)
                raw_suprathreshold = score > q
                alarm = available & raw_suprathreshold
                good = reference_ok & available
                require(not np.any(good & alarm & ~reference_positive), "Deletion introduced an eligible alert")
                lost = ~present
                fraction = lost.sum(axis=1) / 12.0
                margin = np.clip(q - score, -5, 5)
                # Summation over absent supports is independent of the archived
                # DataFrame/einsum implementation used by the original evaluator.
                resultant = np.zeros((len(ids), 3), dtype=float)
                for pair in range(12):
                    resultant += lost[:, pair, None] * directions[pair]
                concentration = np.sqrt((resultant * resultant).sum(axis=1)) / np.maximum(lost.sum(axis=1), 1)
                x = np.column_stack((fraction, margin, fraction * margin, concentration, fraction ** 2))
                logit = sum(x[:, j] * coefficient[j] for j in range(5)) + float(freeze["risk_intercept"])
                probability = expit(logit)
                mandatory = good & (alarm | no_selected_erasure)
                route = good & ~mandatory
                below_report = logit <= threshold_logits[0.30]
                below_qualify = logit <= threshold_logits[0.80]
                numerical["hybrid_logit_expit_action_disagreements"] += int(np.sum(route & (below_report != (probability <= 0.30))))
                numerical["hybrid_logit_expit_action_disagreements"] += int(np.sum(route & (below_qualify != (probability <= 0.80))))
                if route.any():
                    numerical["minimum_hybrid_tau_probability_distance"] = min(numerical["minimum_hybrid_tau_probability_distance"], float(np.min(abs(probability[route] - 0.30))))
                    numerical["minimum_hybrid_qualify_probability_distance"] = min(numerical["minimum_hybrid_qualify_probability_distance"], float(np.min(abs(probability[route] - 0.80))))
                hybrid_report = mandatory | (route & below_report)
                hybrid_qualify = route & ~hybrid_report & below_qualify
                decisions = {"frozen_spatial_hybrid": (hybrid_report, hybrid_qualify)}
                if cohort == "R8":
                    if mechanism == "none":
                        comparator_report = mandatory.copy()
                    else:
                        cutoff = float(extension["comparator_thresholds_at_R10_calibration"][mechanism]["nonspatial_risk"])
                        comparator_logit = sum(x[:, j] * nonspatial_coefficient[k] for k, j in enumerate((0, 1, 2, 4))) + float(extension["nonspatial_intercept"])
                        comparator_probability = expit(comparator_logit)
                        below_cutoff = comparator_logit <= math.log(cutoff / (1 - cutoff))
                        numerical["nonspatial_logit_expit_action_disagreements"] += int(np.sum(route & (below_cutoff != (comparator_probability <= cutoff))))
                        if route.any():
                            numerical["minimum_nonspatial_cutoff_probability_distance"] = min(numerical["minimum_nonspatial_cutoff_probability_distance"], float(np.min(abs(comparator_probability[route] - cutoff))))
                        comparator_report = mandatory | (route & below_cutoff)
                    decisions["nonspatial_risk"] = (comparator_report, good & ~comparator_report)
                per_policy_retention = []
                for policy in policies:
                    report, qualify = decisions[policy]
                    abstain = reference_ok & ~report & ~qualify
                    omitted = reference_positive & available & ~alarm
                    lost_positive = reference_positive & ~available
                    flags = {
                        "reference_eligible_cases": reference_ok,
                        "reference_positive_cases": reference_positive,
                        "masked_eligible_cases": good,
                        "positive_eligible_cases": reference_positive & available,
                        "retained_positive": reference_positive & alarm & report,
                        "eligible_omissions": omitted,
                        "silent_omissions": omitted & report,
                        "qualify_omissions": omitted & qualify,
                        "risk_abstain_omissions": omitted & abstain,
                        "intercepted_omissions": omitted & ~report,
                        "unavailable_positive": lost_positive,
                        "total_positive_assessment_loss": reference_positive & ~alarm,
                        "report_cases": report & reference_ok,
                        "qualify_cases": qualify & reference_ok,
                        "abstain_cases": abstain,
                        "withheld_eligible_cases": good & ~report,
                        "report_negative_cases": report & reference_ok & ~alarm,
                        "unavailable_positive_with_suprathreshold_evidence": lost_positive & raw_suprathreshold,
                        "unavailable_positive_without_suprathreshold_evidence": lost_positive & ~raw_suprathreshold,
                    }
                    require(np.array_equal(sum(flags[k].astype(int) for k in PARTITION), reference_positive.astype(int)), "Five-way partition failed per record")
                    require(not np.any(report & ~good), "Ineligible reference was reported")
                    require(not np.any(good & alarm & ~report), "Mandatory positive report was dropped")
                    require(np.array_equal(flags["eligible_omissions"], flags["silent_omissions"] | flags["intercepted_omissions"]), "Interception identity failed")
                    if rate == 0:
                        require(not omitted.any() and not lost_positive.any(), "Zero-loss control failed")
                        require(np.array_equal(report, reference_ok), "Zero-loss eligible states not all REPORT")
                    per_policy_retention.append(flags["retained_positive"])
                    key = (cohort, state, mechanism, rate, policy)
                    if key not in aggregates:
                        aggregates[key] = {
                            **dict(zip(KEY_FIELDS, key)),
                            **{field: 0 for field in COUNT_FIELDS},
                            "n_participants": len(ids),
                            "n_reference_eligible_participants": int(reference_ok.sum()),
                            "n_reference_positive_participants": int(reference_positive.sum()),
                        }
                    row = aggregates[key]
                    row["n_masks"] += 1
                    row["all_state_mask_cases"] += len(ids)
                    for field, flag in flags.items():
                        row[field] += int(flag.sum())
                    if rate == 0 or (rate == .30 and (mechanism == "random" or cohort == "R8")):
                        if key not in bootstrap_participants:
                            bootstrap_participants[key] = {field: np.zeros(len(ids), dtype=np.int64) for field in BOOTSTRAP_FIELDS}
                        for field in BOOTSTRAP_FIELDS:
                            bootstrap_participants[key][field] += flags[field]
                    if cohort == "R8" and policy == "frozen_spatial_hybrid" and mechanism == "spatial_cap" and rate in (0.30, 0.45):
                        mask_key = (rate, mask_ordinal)
                        if mask_key not in spatial_mask_checks:
                            spatial_mask_checks[mask_key] = {
                                "mask_ordinal": mask_ordinal,
                                "n_lost_selected_pairs": int((~survive).sum()),
                                "reference_eligible_cases": 0,
                                "report_n": 0,
                                "silent_omissions": 0,
                            }
                        mask_row = spatial_mask_checks[mask_key]
                        mask_row["reference_eligible_cases"] += int(reference_ok.sum())
                        mask_row["report_n"] += int(flags["report_cases"].sum())
                        mask_row["silent_omissions"] += int(flags["silent_omissions"].sum())
                require(all(np.array_equal(per_policy_retention[0], r) for r in per_policy_retention[1:]), "Gate changed alert retention")
        geometry_checks[cohort] = {"mask_seed": seed, "n_masks_including_zero": 601, "erased_boolean_matrix_sha256": mask_digest.hexdigest()}
        all_counts.extend(aggregates.values())
    require(not set(source_rows["R8"]) & set(source_rows["R9"]), "Release participant IDs overlap")
    require(numerical["hybrid_logit_expit_action_disagreements"] == 0, "Hybrid floating-boundary ambiguity")
    require(numerical["nonspatial_logit_expit_action_disagreements"] == 0, "Nonspatial floating-boundary ambiguity")
    require(len(all_counts) == 42, f"Expected 42 cohort/state/policy groups, got {len(all_counts)}")
    for row in all_counts:
        require(sum(row[c] for c in PARTITION) == row["reference_positive_cases"], "Aggregate five-way partition failed")
        require(row["eligible_omissions"] == row["silent_omissions"] + row["intercepted_omissions"], "Aggregate omission partition failed")
        require(row["reference_positive_cases"] == row["n_reference_positive_participants"] * row["n_masks"], "Positive denominator changed over masks")
    return all_counts, cohort_info, geometry_checks, numerical, spatial_mask_checks, bootstrap_participants


def safe_ratio(numerator: int, denominator: int):
    return float(numerator / denominator) if denominator else None


def historical_check(rows: list[dict], source: Path, cohort_info: dict):
    """Cross-check independent counts against original result JSONs, not new outputs."""
    original_r9 = read_json(source / "hbn_study2/R9_INDEPENDENT_EVALUATION_RESULTS.json")
    original_r8 = read_json(source / "hbn_study2/EXTENSION_B_R8_INDEPENDENT_RESULTS.json")
    tests = []
    for cohort in ("R9", "R8"):
        historical = original_r9["by_rate_and_pattern"] if cohort == "R9" else original_r8["by_rate_mechanism"]
        policies = ("frozen_spatial_hybrid",) if cohort == "R9" else ("frozen_spatial_hybrid", "nonspatial_risk")
        for group in historical:
            rate, mechanism = float(group["deletion_rate"]), group["mechanism"]
            for policy in policies:
                old = group["hybrid"] if cohort == "R9" else group["strategies"][policy]
                r = {state: next(v for v in rows if v["cohort"] == cohort and v["state"] == state and v["mechanism"] == mechanism and v["deletion_rate"] == rate and v["policy"] == policy) for state in ("EO", "EC")}
                total = {key: r["EO"][key] + r["EC"][key] for key in COUNT_FIELDS}
                recomputed = {
                    "n_rows": total["reference_eligible_cases"],
                    "n_unique_subjects": cohort_info[cohort]["n_reference_eligible_subjects_either_state"],
                    "report_coverage": safe_ratio(total["report_cases"], total["reference_eligible_cases"]),
                    "qualify_coverage": safe_ratio(total["qualify_cases"], total["reference_eligible_cases"]),
                    "abstain_rate": safe_ratio(total["abstain_cases"], total["reference_eligible_cases"]),
                    "eligible_baseline_coverage": safe_ratio(total["masked_eligible_cases"], total["reference_eligible_cases"]),
                    "selective_reference_discordance": safe_ratio(total["silent_omissions"], total["report_cases"]),
                    "baseline_reference_discordance": safe_ratio(total["eligible_omissions"], total["masked_eligible_cases"]),
                    "qualified_reference_discordance": safe_ratio(total["qualify_omissions"], total["qualify_cases"]),
                    "report_reference_discordance_numerator": total["silent_omissions"],
                    "report_n": total["report_cases"],
                    "EO_false_alert_unconditional": safe_ratio(r["EO"]["retained_positive"], r["EO"]["reference_eligible_cases"]),
                    "EC_detection_unconditional": safe_ratio(r["EC"]["retained_positive"], r["EC"]["reference_eligible_cases"]),
                    "EO_alert_report_fraction": safe_ratio(r["EO"]["retained_positive"], r["EO"]["reference_eligible_cases"]),
                    "EC_alert_report_fraction": safe_ratio(r["EC"]["retained_positive"], r["EC"]["reference_eligible_cases"]),
                }
                for name, value in recomputed.items():
                    target = old[name]
                    if target is None or value is None:
                        okay = target is None and value is None
                    elif isinstance(value, int):
                        okay = value == target
                    else:
                        okay = math.isclose(value, float(target), rel_tol=1e-12, abs_tol=1e-14)
                    require(okay, f"Historical mismatch {cohort}/{policy}/{mechanism}/{rate}/{name}: {value} != {target}")
                tests.append({"cohort": cohort, "policy": policy, "mechanism": mechanism, "deletion_rate": rate, "metrics_checked": len(recomputed), "all_match": True})
    require(cohort_info["R9"]["states"]["EO"] == {"reference_eligible": 265, "reference_positive": 16}, "R9 EO native count differs")
    require(cohort_info["R9"]["states"]["EC"] == {"reference_eligible": 265, "reference_positive": 100}, "R9 EC native count differs")
    require(cohort_info["R8"]["states"]["EO"] == {"reference_eligible": 220, "reference_positive": 24}, "R8 EO native count differs")
    return tests


def historical_spatial_mask_check(source: Path, replay: dict):
    """Check retained per-mask results, addressing the unpinned MNE geometry risk."""
    original = read_json(source / "hbn_study2/EXTENSION_B_R8_INDEPENDENT_RESULTS.json")
    checked = 0
    for rate_string, original_group in original["spatial_mask_heterogeneity"].items():
        rate = float(rate_string)
        for old in original_group["by_mask"]:
            key = (rate, old["mask_ordinal"])
            require(key in replay, f"Missing frozen spatial mask {key}")
            row = replay[key]
            expected = {
                "mask_ordinal": row["mask_ordinal"],
                "n_lost_selected_pairs": row["n_lost_selected_pairs"],
                "report_n": row["report_n"],
                "report_coverage": safe_ratio(row["report_n"], row["reference_eligible_cases"]),
                "report_discordance": safe_ratio(row["silent_omissions"], row["report_n"]),
            }
            for field, value in expected.items():
                target = old[field]
                if value is None or target is None:
                    okay = value is None and target is None
                elif isinstance(value, int):
                    okay = value == target
                else:
                    okay = math.isclose(value, target, rel_tol=1e-12, abs_tol=1e-14)
                require(okay, f"Historical spatial mask mismatch {key}/{field}: {value} != {target}")
                checked += 1
    require(checked == 1000, f"Expected 200 spatial masks and 1000 fields, got {checked}")
    return {"original_fixed_spatial_masks_checked": 200, "fields_checked": checked, "all_match": True}


def risk_abstention_bound(freeze: dict, rows: list[dict]):
    """A feature-domain bound, independent of the observed sample distribution.

    An eligible negative has f <= 2/3, b >= 0, and c <= 1. The two
    margin coefficients are negative; f, f^2, and c coefficients positive.
    Therefore its maximum possible logit is bounded by the expression below.
    This is a conservative bound, not an assertion that c=1 is attainable
    by eight distinct missing pair directions in this particular montage.
    """
    beta = [Decimal(str(v)) for v in freeze["risk_coefficients"]]
    intercept = Decimal(str(freeze["risk_intercept"]))
    threshold = Decimal(str(freeze["qualify_tau"]))
    require(beta[0] > 0 and beta[4] > 0 and beta[3] > 0, "Bound requires positive f/f²/c coefficients")
    require(beta[1] < 0 and beta[2] < 0, "Bound requires negative b/fb coefficients")
    with localcontext() as context:
        context.prec = 70
        fmax = Decimal(2) / 3
        logit_upper = intercept + beta[0] * fmax + beta[4] * fmax * fmax + beta[3]
        risk_upper = 1 / (1 + (-logit_upper).exp())
        require(risk_upper < threshold, "Frozen eligible risk can reach ABSTAIN threshold")
        bound = {
            "eligible_pair_count_at_least": 4,
            "selected_pair_count": 12,
            "feature_domain": "0 <= f <= 2/3; 0 <= clipped negative margin b <= 5; 0 <= concentration c <= 1",
            "logit_upper_bound": str(logit_upper),
            "risk_upper_bound": str(risk_upper),
            "qualify_cutoff": str(threshold),
            "gap_below_eligible_risk_abstain_boundary": str(threshold - risk_upper),
            "risk_driven_eligible_abstain_unreachable": True,
            "proof_scope": "Frozen original hybrid over the admissible feature domain; not a general property of logistic risk gates",
        }
    hybrid = [row for row in rows if row["policy"] == "frozen_spatial_hybrid"]
    for row in hybrid:
        require(row["risk_abstain_omissions"] == 0, "Impossible risk ABSTAIN omission observed")
        require(row["abstain_cases"] == row["reference_eligible_cases"] - row["masked_eligible_cases"], "Hybrid ABSTAIN differs from mechanical unavailability")
    bound["independent_hybrid_groups_confirming_abstain_equals_ineligibility"] = len(hybrid)
    return bound


def row_key(row: dict):
    return (row["cohort"], row["state"], row["mechanism"], float(row["deletion_rate"]), row["policy"])


def compare_main(rows: list[dict], main_csv: Path):
    with main_csv.open(newline="", encoding="utf-8") as fh:
        main_rows = list(csv.DictReader(fh))
    main = {row_key(row): row for row in main_rows}
    require(len(main) == len(main_rows), "Duplicate keys in main count output")
    expected = {row_key(row): row for row in rows}
    require(set(main) == set(expected), f"Main condition keys differ: missing={set(expected)-set(main)}, extra={set(main)-set(expected)}")
    checked = 0
    for key, replay in expected.items():
        for field in COUNT_FIELDS:
            require(field in main[key], f"Main count output missing {field}")
            actual = float(main[key][field])
            require(actual.is_integer(), f"Noninteger count {key}/{field}")
            require(int(actual) == replay[field], f"Independent replay mismatch {key}/{field}: main={actual}, independent={replay[field]}")
            checked += 1
    return {"path": str(main_csv), "sha256": digest(main_csv), "groups": len(expected), "integer_cells_checked": checked, "all_match": True}


def targeted_bootstrap_check(participants: dict, cohorts: dict, result_dir: Path):
    """Independently resample participant indices, without multiplicity weights.

    Only requested substantive intervals at 30% loss, paired R8 silent-omission
    contrasts, and zero-loss undefined-denominator controls are checked. Counts
    were accumulated directly inside this independent frozen-mask replay; no
    participant totals, state-mask records or functions from the main engine are
    used. Percentile interpolation is implemented directly on sorted samples.
    """
    metrics_path = result_dir / "metrics_by_condition.csv"
    pairs_path = result_dir / "R8_paired_policy_differences.csv"
    with metrics_path.open(newline="", encoding="utf-8") as fh:
        metrics = {(row_key(r), r["metric"]): r for r in csv.DictReader(fh)}
    with pairs_path.open(newline="", encoding="utf-8") as fh:
        pairs = {(r["state"], r["mechanism"], float(r["deletion_rate"]), r["analysis_level"], r["metric"]): r for r in csv.DictReader(fh)}
    definitions = {
        "silent_omission_burden": ("silent_omissions", "reference_positive_cases"),
        "gate_interception_fraction": ("intercepted_omissions", "eligible_omissions"),
        "additional_gate_coverage_cost": ("withheld_eligible_cases", "reference_eligible_cases"),
    }
    seeds = {"R8": 20261118, "R9": 20261119}
    sample_ratios = {}
    records = []
    zero_controls = []

    def direct_ratio(a, b):
        result = np.full(np.shape(a), np.nan, dtype=float)
        defined = np.asarray(b) > 0
        result[defined] = np.asarray(a)[defined] / np.asarray(b)[defined]
        return result

    def interval(samples):
        values = sorted(float(x) for x in samples if math.isfinite(x))
        result = {"bootstrap_defined_replicates": len(values), "bootstrap_undefined_replicates": len(samples) - len(values)}
        for name, probability in (("ci95_low", .025), ("ci95_high", .975)):
            if not values:
                result[name] = None
            else:
                h = (len(values) - 1) * probability
                lo = math.floor(h)
                hi = math.ceil(h)
                result[name] = values[lo] + (h - lo) * (values[hi] - values[lo])
        return result

    def same_number(computed, recorded, label):
        expected = None if recorded in (None, "", "nan", "NaN") else float(recorded)
        okay = expected is None if computed is None else expected is not None and math.isclose(computed, expected, rel_tol=1e-12, abs_tol=1e-14)
        require(okay, f"Bootstrap mismatch {label}: independent={computed}, main={expected}")

    def check_interval(samples, main, label):
        checked = interval(samples)
        for field, value in checked.items():
            same_number(value, main[field], f"{label}/{field}")
        return checked

    for cohort in ("R8", "R9"):
        n = cohorts[cohort]["n_participants"]
        require(n == (221 if cohort == "R8" else 265), "Bootstrap participant denominator changed")
        # A different aggregation algorithm from the main matrix of participant
        # multiplicities: gather actual resampled participant indices and sum.
        draws = np.random.default_rng(seeds[cohort]).integers(0, n, size=(10000, n))
        for key, per in participants.items():
            if key[0] != cohort:
                continue
            rate, mechanism = key[3], key[2]
            if rate == 0:
                names = ["gate_interception_fraction"]
            elif mechanism == "random":
                names = list(definitions)
            else:
                names = ["silent_omission_burden"]
            for name in names:
                numerator, denominator = definitions[name]
                a, b = per[numerator], per[denominator]
                sample = direct_ratio(a[draws].sum(axis=1), b[draws].sum(axis=1))
                main = metrics[(key, name)]
                total_a, total_b = int(a.sum()), int(b.sum())
                point = total_a / total_b if total_b else None
                same_number(total_a, main["numerator"], f"{key}/{name}/numerator")
                same_number(total_b, main["denominator"], f"{key}/{name}/denominator")
                same_number(point, main["estimate"], f"{key}/{name}/estimate")
                require((main["point_estimate_defined"] == "True") == (total_b > 0), "Undefined point-estimate flag mismatch")
                result = {**dict(zip(KEY_FIELDS, key)), "metric": name, "numerator": total_a,
                          "denominator": total_b, "estimate": point,
                          **check_interval(sample, main, f"{key}/{name}"), "all_match": True}
                records.append(result)
                sample_ratios[(key, name)] = sample
                if rate == 0:
                    require(total_a == 0 and total_b == 0 and result["bootstrap_defined_replicates"] == 0,
                            "Zero-loss 0/0 interception was not retained as undefined")
                    zero_controls.append(result)
    paired = []
    for state in ("EO", "EC"):
        for mechanism in ("random", "spatial_cap"):
            left_key = ("R8", state, mechanism, .30, "frozen_spatial_hybrid")
            right_key = ("R8", state, mechanism, .30, "nonspatial_risk")
            name = "silent_omission_burden"
            left = sample_ratios[(left_key, name)]
            right = sample_ratios[(right_key, name)]
            main = pairs[(state, mechanism, .30, "state_mask", name)]
            a, b = participants[left_key], participants[right_key]
            point = a["silent_omissions"].sum() / a["reference_positive_cases"].sum() - b["silent_omissions"].sum() / b["reference_positive_cases"].sum()
            same_number(point, main["estimate_difference"], f"{state}/{mechanism}/paired estimate")
            paired.append({"cohort": "R8", "state": state, "mechanism": mechanism, "deletion_rate": .30,
                           "metric": name, "contrast": "frozen_spatial_hybrid_minus_nonspatial_risk",
                           "estimate_difference": float(point),
                           **check_interval(left - right, main, f"{state}/{mechanism}/paired"), "all_match": True})
    require(len(records) == 28 and len(zero_controls) == 6 and len(paired) == 4, "Targeted bootstrap check scope changed")
    return {
        "status": "PASS", "repeats": 10000, "seeds": seeds,
        "participant_sample_sizes": {c: cohorts[c]["n_participants"] for c in seeds},
        "aggregation": "Direct index resampling and summation of independently replayed participant counts; no main multiplicity matrix or participant-output import",
        "intervals": "Pointwise 2.5th/97.5th percentiles, direct linear interpolation of sorted defined replicate ratios",
        "metric_intervals_checked": len(records), "paired_intervals_checked": len(paired),
        "undefined_zero_loss_control_conditions": len(zero_controls),
        "undefined_control_replicates_confirmed": sum(r["bootstrap_undefined_replicates"] for r in zero_controls),
        "main_metrics_sha256": digest(metrics_path), "main_paired_contrasts_sha256": digest(pairs_path),
        "metric_checks": records, "paired_checks": paired,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    home = Path(__file__).resolve().parent
    ap.add_argument("--source", type=Path, default=home / "source")
    ap.add_argument("--main-counts", type=Path, default=home / "results/counts_by_condition.csv")
    ap.add_argument("--output", type=Path, default=home / "audit")
    ap.add_argument("--replay-only", action="store_true", help="Verify old results and save independent counts before new main counts exist")
    args = ap.parse_args()
    checked_hashes = {}
    for name, expected in ANCHORS.items():
        observed = digest(args.source / name)
        require(observed == expected, f"Frozen source hash mismatch: {name}")
        checked_hashes[name] = observed
    old = read_json(args.source / "hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json")
    atlas = read_json(args.source / "hbn_r10_stream/atlas.json")
    require(old["atlas"] == atlas, "Working atlas differs from immutable Study 1")
    pair_indices = np.asarray(atlas["pair_indices"], dtype=int)
    require(pair_indices.shape == (64, 2) and set(pair_indices.ravel()) == set(range(128)), "Atlas is not 64 disjoint pairs")
    freeze = read_json(args.source / "hbn_study2/STUDY2_FROZEN_BEFORE_R9.json")
    extension = read_json(args.source / "hbn_study2/EXTENSION_B_FROZEN_BEFORE_R8.json")
    require(freeze["selected_pair_ids"] == [59, 15, 44, 10, 6, 38, 34, 11, 14, 55, 33, 25], "Selected pairs changed")
    require(freeze["EO_threshold"] == 2.1616389178596007, "Base threshold changed")
    require(freeze["report_hybrid_tau"] == .30 and freeze["qualify_tau"] == .80, "Original routing cutoffs changed")
    require(freeze["test_mask_repeats"] == extension["test_repeats"] == 100, "Mask budget changed")
    geometry_file = args.source / "runtime_and_geometry.json"
    geometry = read_json(geometry_file)
    coords = np.asarray(geometry["normalized_E1_E128_coordinates"], dtype=float)
    require(coords.shape == (128, 3), "Incorrect geometry shape")
    require(np.isfinite(coords).all() and np.allclose(np.linalg.norm(coords, axis=1), 1, rtol=0, atol=1e-12), "Geometry not finite/unit-normalized")
    # Do not normalize the exported coordinates a second time: tiny rounding
    # changes can alter nearest-neighbour tie order in fixed spatial masks.
    rows, cohorts, masks_info, stability, spatial_masks, participants = direct_replay(args.source, freeze, extension, coords, pair_indices)
    historical = historical_check(rows, args.source, cohorts)
    spatial_comparison = historical_spatial_mask_check(args.source, spatial_masks)
    bound = risk_abstention_bound(freeze, rows)
    main_comparison = None if args.replay_only else compare_main(rows, args.main_counts)
    bootstrap_check = None if args.replay_only else targeted_bootstrap_check(participants, cohorts, args.main_counts.parent)
    args.output.mkdir(parents=True, exist_ok=True)
    csv_path = args.output / "independent_replay_counts.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=KEY_FIELDS + COUNT_FIELDS)
        writer.writeheader()
        writer.writerows(sorted(rows, key=row_key))
    result = {
        "status": "PASS",
        "scope": "Independent frozen-feature/mask replay, historical aggregate verification, and omission-count comparison; no model fitting or raw EEG rerun",
        "implementation_independent_of_main_engine": True,
        "original_scripts_imported_or_executed": False,
        "frozen_source_hashes": checked_hashes,
        "geometry_file_sha256": digest(geometry_file),
        "cohort_native_counts": cohorts,
        "mask_checks": masks_info,
        "numerical_action_stability": stability,
        "historical_aggregate_checks": historical,
        "historical_metric_cells_checked": sum(x["metrics_checked"] for x in historical),
        "historical_spatial_mask_comparison": spatial_comparison,
        "analytic_eligible_risk_bound": bound,
        "five_way_partition_groups_checked": len(rows),
        "nonzero_original_hybrid_conditions": sum(r["deletion_rate"] > 0 and r["policy"] == "frozen_spatial_hybrid" for r in rows),
        "nonzero_R8_nonspatial_conditions": sum(r["deletion_rate"] > 0 and r["policy"] == "nonspatial_risk" for r in rows),
        "main_count_comparison": main_comparison,
        "targeted_independent_bootstrap_check": bootstrap_check,
        "independent_counts_path": str(csv_path),
        "independent_counts_sha256": digest(csv_path),
        "verifier_sha256": digest(Path(__file__)),
    }
    out = args.output / "independent_omission_verification.json"
    out.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "groups": len(rows), "historical_metric_cells_checked": result["historical_metric_cells_checked"], "main_count_comparison": main_comparison, "report": str(out)}, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, FileNotFoundError, KeyError) as error:
        print(f"VERIFICATION FAILED: {error}", file=sys.stderr)
        raise
