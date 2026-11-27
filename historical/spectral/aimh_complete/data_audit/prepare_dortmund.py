"""Outcome-blind preparation of the public Dortmund per-channel derivatives.

This program does not assign research partitions, fit a model, calculate a
deviation score, estimate coverage, or examine calibration outcomes. It applies
source-based recording QC and exports the original features plus explicit masks.
All downstream fitting/imputation must be learned from training people only.
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd

from restricted_numpy import load_feature_dictionary

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/source/author_repository"
AUDIT = ROOT / "data_audit"
OUT = ROOT / "data"
FAMILIES = ("exponents", "offsets", "alpha_absolute")
CONDITIONS = ("EyesClosed_1_pre", "EyesOpen_1_pre", "EyesClosed_2_pre", "EyesOpen_2_pre")
MIN_VALID_CHANNELS = 32
FIT_MIN = 0.9
RETENTION_MIN_EXCLUSIVE = 0.5
REFERENCE_BAD_SENTINEL = 99


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def channel_mapping():
    metadata = ROOT / "data/source/openneuro_metadata"
    files = [
        metadata / "sub-101/ses-1/eeg/sub-101_ses-1_task-EyesClosed_acq-pre_channels.tsv",
        metadata / "sub-001/ses-1/eeg/sub-001_ses-1_task-EyesOpen_acq-pre_channels.tsv",
        metadata / "sub-001/ses-2/eeg/sub-001_ses-2_task-EyesClosed_acq-pre_channels.tsv",
    ]
    frames = [pd.read_csv(path, sep="\t") for path in files]
    names = frames[0]["name"].tolist()
    if len(names) != 64 or len(set(names)) != 64:
        raise ValueError("Unexpected original channel inventory")
    if not all(frame["name"].tolist() == names for frame in frames[1:]):
        raise ValueError("Channel orders differ in inspected public metadata")
    if not all((frame["type"] == "EEG").all() for frame in frames):
        raise ValueError("Unexpected channel types")
    # Exact order of source preprocessing operations, not a generic montage:
    # add_reference_channels appends FCZ; drop TP10/Status; epoch and drop TP9.
    augmented = names + ["FCZ"]
    processed = [name for name in augmented if name not in {"TP9", "TP10", "Status"}]
    if len(processed) != 63 or processed[-1] != "FCZ":
        raise ValueError("Unexpected derivative channel inventory")
    frame = pd.DataFrame({
        "array_index_zero_based": np.arange(63),
        "channel_name": processed,
        "source_index_zero_based": [names.index(x) if x in names else -1 for x in processed],
        "origin": ["raw EEG channel" if x in names else "reconstructed online reference appended by MNE" for x in processed],
    })
    frame.to_csv(AUDIT / "channel_mapping.csv", index=False)
    proof = {
        "status": "Canonical target order reconstructed from pinned BIDS metadata and author operations; each recording is then aligned by its own channel names",
        "raw_channel_count": 64,
        "derivative_channel_count": 63,
        "raw_channel_names": names,
        "derivative_channel_names": processed,
        "operations": ["append reconstructed FCZ", "drop TP10 and Status if present", "drop TP9 before spectral estimation"],
        "source_preprocessing": "data/source/author_repository/src/preprocessing.py",
        "source_preprocessing_sha256": sha256(SOURCE / "src/preprocessing.py"),
        "metadata_files": [{"path": str(path.relative_to(ROOT)), "sha256": sha256(path)} for path in files],
        "qualification": "The feature object contains no embedded channel labels. Native ordering is established from source processing and recording-specific BIDS metadata, not by fitting feature values or matching spectra. Sub-075 requires first-two-position alignment.",
    }
    (AUDIT / "channel_mapping_provenance.json").write_text(json.dumps(proof, indent=2))
    return np.asarray(processed, dtype="U8")


def native_channel_orders(channels):
    tree = json.loads((ROOT / "data/source/openneuro_metadata/dataset_tree_snapshot1.0.2.json").read_text())
    if tree.get("truncated"):
        raise ValueError("Incomplete source metadata tree")
    variants = json.loads((AUDIT / "channel_variant_audit.json").read_text())
    orders = {}
    for variant in variants:
        path = ROOT / variant["relative_path"]
        blob = path.read_bytes()
        git_hash = hashlib.sha1(b"blob " + str(len(blob)).encode() + bytes([0]) + blob).hexdigest()
        if git_hash != variant["blob_sha1"]:
            raise ValueError("Channel metadata Git blob does not match pinned tree")
        frame = pd.read_csv(path, sep="\t")
        native = [name for name in frame["name"].tolist() + ["FCZ"] if name not in {"TP9", "TP10", "Status"}]
        if len(native) != 63 or set(native) != set(channels):
            raise ValueError("Channel inventory differs from canonical target")
        orders[git_hash] = native
    by_recording = {}
    changed = []
    counts = {}
    for item in tree["tree"]:
        if not item["path"].endswith("_channels.tsv"):
            continue
        native = orders[item["sha"]]
        by_recording[item["path"]] = native
        counts[item["sha"]] = counts.get(item["sha"], 0) + 1
        indices = [native.index(name) for name in channels]
        if indices != list(range(63)):
            changed.append({"recording_metadata_path": item["path"], "native_blob_sha1": item["sha"],
                            "canonical_to_native_indices": indices})
    report = {
        "purpose": "Source-driven channel alignment, discovered after first model run and documented in protocol amendmentv1.1",
        "source_tree_commit": "bcb763846faad8ed31e6e85bd39739b67b7a7e5e",
        "recording_metadata_files": len(by_recording), "variant_counts": counts,
        "nonidentity_recordings": changed,
        "evidence": "Both BIDS channel metadata and actual sub-075 EDF header beginFp2,Fp1. Source pipeline preserves native order before appendingFCZ/removingreferencechannels and exportingfeatures.",
        "outcome_independence": "Correction uses channel names and source code only. No threshold, eligibility rule, partition, seed, model, or endpoint changed.",
    }
    (AUDIT / "recording_channel_alignment.json").write_text(json.dumps(report, indent=2))
    return by_recording


def prepare_one(condition, demographics, channels, native_orders):
    state, session, acquisition = condition.split("_")
    path = SOURCE / f"Results/fooof_params_dict_{condition}.npy"
    data = load_feature_dictionary(path)
    ids = sorted(data["exponents"])
    if not set(ids).issubset(demographics.index):
        raise ValueError(f"Missing demographic ID for {condition}")
    frame = demographics.loc[ids].copy()
    arrays = {family: np.stack([subjects[subject] for subject in ids]) for family, subjects in data.items()}
    source_indices = []
    for subject in ids:
        metadata_path = f"{subject}/ses-{session}/eeg/{subject}_ses-{session}_task-{state}_acq-{acquisition}_channels.tsv"
        native = native_orders[metadata_path]
        source_indices.append([native.index(name) for name in channels])
    source_indices = np.asarray(source_indices, dtype=np.int16)
    reordered = np.any(source_indices != np.arange(63)[None, :], axis=1)
    arrays = {family: np.take_along_axis(array, source_indices, axis=1) for family, array in arrays.items()}
    raw = np.stack([arrays[family] for family in FAMILIES], axis=2)
    assert raw.shape == (len(ids), 63, 3)

    fit_valid = np.isfinite(arrays["fits"]) & (arrays["fits"] >= FIT_MIN)
    exponent_valid = np.isfinite(arrays["exponents"]) & (arrays["exponents"] >= 0)
    finite_primary = np.isfinite(raw).all(axis=2)
    joint_valid = fit_valid & exponent_valid & finite_primary
    pass_fit = fit_valid.sum(axis=1) >= MIN_VALID_CHANNELS
    pass_exponent = exponent_valid.sum(axis=1) >= MIN_VALID_CHANNELS
    pass_joint = joint_valid.sum(axis=1) >= MIN_VALID_CHANNELS
    retained_col = f"EpochsRetained_{condition}"
    original_col = f"EpochsOriginal_{condition}"
    proportion_col = f"EpochsProportion_{condition}"
    channels_col = f"Channels_Removed_task-{state}_ses-{session}_acq-{acquisition}"
    relevant_metadata = frame[[retained_col, original_col, proportion_col, channels_col]]
    if relevant_metadata.isna().any().any():
        raise ValueError(f"Incomplete recording QC metadata for {condition}")
    ratio = frame[retained_col].to_numpy(dtype=float) / frame[original_col].to_numpy(dtype=float)
    if not np.allclose(ratio, frame[proportion_col].to_numpy(dtype=float), atol=1e-12, rtol=0):
        raise ValueError("Retention ratio does not match authored metadata")
    pass_retention = np.isfinite(ratio) & (ratio > RETENTION_MIN_EXCLUSIVE)
    channels_removed = frame[channels_col].to_numpy(dtype=float)
    pass_reference = np.isfinite(channels_removed) & (channels_removed < REFERENCE_BAD_SENTINEL)

    # Reproduce the source's per-recording fit and exponent flags before using
    # these rules. No paired-session Good_Retention or Good_Ref flag is used.
    authored_fit = frame[f"Good_Fits_{condition}"].to_numpy(dtype=bool)
    authored_exponent = frame[f"Good_Exponent_{condition}"].to_numpy(dtype=bool)
    if not np.array_equal(pass_fit, authored_fit):
        raise ValueError(f"Fit-QC disagreement with source for {condition}")
    if not np.array_equal(pass_exponent, authored_exponent):
        raise ValueError(f"Exponent-QC disagreement with source for {condition}")

    source_eligible = pass_fit & pass_exponent & pass_retention & pass_reference
    eligible = source_eligible & pass_joint
    masked = np.where(joint_valid[:, :, None], raw, np.nan)
    baseline_age = frame["age"].to_numpy(dtype=float)
    # Actual follow-up ages/intervals are not supplied. Never silently add five.
    age = baseline_age.copy() if session == "1" else np.full(len(ids), np.nan)
    age_role = "reported baseline age" if session == "1" else "follow-up age unavailable; see baseline_age"
    sex = frame["sex"].astype(str).to_numpy(dtype="U8")
    if not set(sex).issubset({"F", "M"}):
        raise ValueError("Unexpected recorded sex category")

    reasons = []
    for i in range(len(ids)):
        failed = [label for label, passed in (
            ("reference_bad_or_missing", pass_reference[i]),
            ("epoch_retention_not_over_half", pass_retention[i]),
            ("fewer_than_32_fit_valid_channels", pass_fit[i]),
            ("fewer_than_32_nonnegative_exponents", pass_exponent[i]),
            ("fewer_than_32_joint_valid_channels", pass_joint[i]),
        ) if not passed]
        reasons.append(";".join(failed))

    packet = OUT / f"dortmund_{condition}.npz"
    np.savez_compressed(
        packet,
        values=masked,
        raw_values=raw,
        ids=np.asarray(ids, dtype="U16"),
        channel_names=channels,
        source_channel_indices=source_indices,
        channel_order_corrected=reordered,
        family_names=np.asarray(FAMILIES, dtype="U32"),
        valid_mask=joint_valid,
        fit_valid_mask=fit_valid,
        exponent_valid_mask=exponent_valid,
        finite_primary_mask=finite_primary,
        fit_r_squared=arrays["fits"],
        fit_error=arrays["errors"],
        age=age,
        baseline_age=baseline_age,
        sex=sex,
        eligible=eligible,
        source_eligible=source_eligible,
        original_epochs=frame[original_col].to_numpy(dtype=int),
        retained_epochs=frame[retained_col].to_numpy(dtype=int),
        epoch_retention=ratio,
        channels_removed=channels_removed,
        exclusion_reasons=np.asarray(reasons, dtype="U256"),
        condition=np.asarray(condition, dtype="U32"),
        age_role=np.asarray(age_role, dtype="U96"),
        source_sha256=np.asarray(sha256(path), dtype="U64"),
    )
    audit = pd.DataFrame({
        "participant_id": ids, "condition": condition,
        "channel_order_corrected": reordered,
        "baseline_age": baseline_age, "recording_age": age, "sex": sex,
        "original_epochs": frame[original_col].to_numpy(dtype=int),
        "retained_epochs": frame[retained_col].to_numpy(dtype=int),
        "epoch_retention": ratio, "channels_removed": channels_removed,
        "fit_valid_channels": fit_valid.sum(axis=1),
        "nonnegative_exponent_channels": exponent_valid.sum(axis=1),
        "finite_primary_channels": finite_primary.sum(axis=1),
        "joint_valid_channels": joint_valid.sum(axis=1),
        "pass_reference": pass_reference, "pass_retention": pass_retention,
        "pass_fit": pass_fit, "pass_exponent": pass_exponent,
        "pass_joint": pass_joint, "source_eligible": source_eligible,
        "eligible": eligible, "exclusion_reasons": reasons,
    })
    audit.to_csv(AUDIT / f"qc_{condition}.csv", index=False)
    stages = [("source_feature_rows", np.ones(len(ids), dtype=bool)),
              ("reference_good", pass_reference),
              ("reference_and_retention_good", pass_reference & pass_retention),
              ("plus_fit_good", pass_reference & pass_retention & pass_fit),
              ("plus_exponent_good", source_eligible),
              ("plus_joint_valid_channels", eligible)]
    summary = {
        "condition": condition, "source_n": len(ids),
        "channel_aligned_subjects": np.asarray(ids)[reordered].tolist(),
        "source_qc_eligible_n": int(source_eligible.sum()),
        "final_eligible_n": int(eligible.sum()),
        "sequential_flow": [{"stage": name, "n": int(mask.sum())} for name, mask in stages],
        "individual_failures_overlap": {
            "reference": int((~pass_reference).sum()), "retention": int((~pass_retention).sum()),
            "fit": int((~pass_fit).sum()), "exponent": int((~pass_exponent).sum()),
            "joint_valid": int((~pass_joint).sum()),
        },
        "additional_joint_exclusions_after_source_qc": np.asarray(ids)[source_eligible & ~pass_joint].tolist(),
        "eligible_joint_valid_channel_cells": int(joint_valid[eligible].sum()),
        "eligible_possible_channel_cells": int(eligible.sum() * 63),
        "eligible_minimum_valid_channels": int(joint_valid[eligible].sum(axis=1).min()),
        "eligible_baseline_age_range": [float(baseline_age[eligible].min()), float(baseline_age[eligible].max())],
        "eligible_sex_counts": {str(k): int(v) for k, v in pd.Series(sex[eligible]).value_counts().items()},
        "zero_exponent_cells": int((arrays["exponents"] == 0).sum()),
        "source_fit_flags_reproduced": True,
        "source_exponent_flags_reproduced": True,
        "recording_age_known": session == "1",
        "source_sha256": sha256(path),
        "npz": str(packet.relative_to(ROOT)), "npz_sha256": sha256(packet),
    }
    return summary, set(np.asarray(ids)[eligible]), set(ids)


def main():
    AUDIT.mkdir(parents=True, exist_ok=True)
    rules = {
        "scope": "Outcome-blind preparation; no partitions, scores, model fitting or coverage evaluation",
        "feature_families": list(FAMILIES), "array_layout": "people x channels x feature families",
        "channel_alignment": "Align every recording from its own pinned channel-metadata order to canonical names; source-specific first-two-channel swap for sub-075 is documented in post-initial-run amendmentv1.1",
        "source_recording_rules": {
            "fit": "At least32/63 finite channels with R-squared >=0.9",
            "exponent": "At least32/63 finite channels with exponent >=0",
            "retention": "Retained epochs / original epochs >0.5 in this recording",
            "reference": "This recording's Channels_Removed <99;99 is source's bad-reference sentinel",
        },
        "additional_prespecified_rule": "At least32/63 channels jointly pass fit, exponent and finiteness of all three primary values",
        "mask": "All three primary feature values at a channel are NaN if that channel fails the joint rule; raw values are retained separately",
        "imputation": "None performed",
        "followup_age": "Unknown actual follow-up age is saved as NaN; baseline_age is preserved separately; no five-year addition",
        "alpha_absolute_unit": "log10 integrated8-13Hz power in microvolt squared; do not re-log or multiply by10",
        "original_608th_person": "Source notebook removes sub-485 due to TP9 being identified as bad; current pre-task derivatives have607 baseline subjects",
        "post_task": "Audit-only: post exports omit alpha_absolute and differ in processing metadata; not included as an interchangeable primary-panel recording",
    }
    (AUDIT / "PREPARATION_RULES.json").write_text(json.dumps(rules, indent=2))
    frame = pd.read_csv(SOURCE / "Results/demographic_data_hlm_pre.csv")
    if frame.participant_id.duplicated().any():
        raise ValueError("Duplicate demographic IDs")
    demographics = frame.set_index("participant_id")
    channels = channel_mapping()
    native_orders = native_channel_orders(channels)
    summaries, eligible_sets, source_sets = [], {}, {}
    for condition in CONDITIONS:
        summary, eligible_ids, ids = prepare_one(condition, demographics, channels, native_orders)
        summaries.append(summary)
        eligible_sets[condition] = eligible_ids
        source_sets[condition] = ids
        print(condition, "source", summary["source_n"], "eligible", summary["final_eligible_n"], flush=True)
    primary = "EyesClosed_1_pre"
    intersections = {condition: {
        "primary_eligible_with_recording_present": len(eligible_sets[primary] & source_sets[condition]),
        "primary_eligible_and_condition_eligible": len(eligible_sets[primary] & eligible_sets[condition]),
    } for condition in CONDITIONS}
    result = {
        "prepared_utc": datetime.now(timezone.utc).isoformat(),
        "scope": rules["scope"], "conditions": summaries,
        "overlap_with_primary_eligible": intersections,
        "rules_sha256": sha256(AUDIT / "PREPARATION_RULES.json"),
        "preparer_sha256": sha256(__file__),
        "restricted_loader_sha256": sha256(Path(__file__).with_name("restricted_numpy.py")),
    }
    (AUDIT / "preparation_summary.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(intersections, indent=2), flush=True)


if __name__ == "__main__":
    main()
