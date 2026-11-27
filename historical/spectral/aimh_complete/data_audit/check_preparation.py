"""Check prepared data against independent original identity/QC source tables.

This validation does not reimplement any model or evaluate research outcomes.
It checks identity/order, units/schema, source hashes, original QC logs, channel
provenance and the absence of silently imputed observations/follow-up ages.
"""
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd

from restricted_numpy import load_feature_dictionary

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/source/author_repository"


def main():
    participants = pd.read_csv(ROOT / "data/source/openneuro_metadata/participants.tsv", sep="\t").set_index("participant_id")
    epoch_log = pd.read_csv(SOURCE / "notebooks/epoch_numbers.csv").set_index("ID")
    channel_log = pd.read_csv(SOURCE / "notebooks/channels_removed.csv").set_index("ID")
    source_qc = pd.read_csv(SOURCE / "Results/demographic_data_hlm_pre.csv").set_index("participant_id")
    manifest = json.loads((ROOT / "data_audit/source_manifest.json").read_text())
    for item in manifest["files"]:
        path = ROOT / item["relative_path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], item["relative_path"]
    checked = []
    for path in sorted((ROOT / "data").glob("dortmund_*.npz")):
        with np.load(path, allow_pickle=False) as data:
            ids = data["ids"].tolist()
            condition = data["condition"].item()
            state, session, acquisition = condition.split("_")
            assert ids == sorted(ids) and len(ids) == len(set(ids))
            assert data["values"].shape == (len(ids), 63, 3)
            assert data["raw_values"].shape == data["values"].shape
            assert np.array_equal(data["family_names"], ["exponents", "offsets", "alpha_absolute"])
            source_features = load_feature_dictionary(SOURCE / f"Results/fooof_params_dict_{condition}.npy")
            for row, subject in enumerate(ids):
                native = np.stack([source_features[family][subject] for family in data["family_names"]], axis=1)
                expected = native[data["source_channel_indices"][row]]
                assert np.allclose(data["raw_values"][row], expected, equal_nan=True)
            assert np.array_equal(np.isfinite(data["values"]).all(2), data["valid_mask"])
            assert np.all(np.isnan(data["values"][~data["valid_mask"]]))
            assert np.allclose(data["values"][data["valid_mask"]], data["raw_values"][data["valid_mask"]])
            assert np.array_equal(data["sex"], participants.loc[ids, "sex"].to_numpy())
            assert np.array_equal(data["baseline_age"], participants.loc[ids, "age"].to_numpy())
            if session == "1":
                assert np.array_equal(data["age"], data["baseline_age"])
            else:
                assert np.isnan(data["age"]).all()
            assert source_qc.loc[ids, [f"Good_Fits_{condition}", f"Good_Exponent_{condition}"]].notna().all().all()
            epoch_keys = [f"{subject}_ses-{session}_task-{state}_acq-{acquisition}_proc-preproc_eeg.fif" for subject in ids]
            raw_keys = [f"{subject}_ses-{session}_task-{state}_acq-{acquisition}_eeg.edf" for subject in ids]
            assert np.array_equal(data["original_epochs"], epoch_log.loc[epoch_keys, "Original_N"].to_numpy())
            assert np.array_equal(data["retained_epochs"], epoch_log.loc[epoch_keys, "Retained_N"].to_numpy())
            assert np.array_equal(data["channels_removed"], channel_log.loc[raw_keys, "Channels Removed"].to_numpy())
            assert np.all(data["valid_mask"].sum(1)[data["eligible"]] >= 32)
            if condition == "EyesClosed_1_pre":
                assert len(ids) == 607 and data["eligible"].sum() == 561
            checked.append({"condition": condition, "n": len(ids), "eligible_n": int(data["eligible"].sum()), "independent_source_identity_and_qc_checks": "passed"})
    mapping = pd.read_csv(ROOT / "data_audit/channel_mapping.csv")
    edf_path = ROOT / "data_audit/edf_header_audit.json"
    channel_evidence = "BIDS metadata and author processing"
    if edf_path.exists():
        edf = json.loads(edf_path.read_text())
        labels = [x for x in edf["signal_labels"] + ["FCZ"] if x not in {"TP9", "TP10", "Status"}]
        assert mapping.channel_name.tolist() == labels
        channel_evidence += "; actual EDF header labels also agree"
    tree_path = ROOT / "data_audit/channel_metadata_tree_audit.json"
    if tree_path.exists():
        tree = json.loads(tree_path.read_text())
        assert tree["truncated"] is False
        variants = json.loads((ROOT / "data_audit/channel_variant_audit.json").read_text())
        assert set(tree["channel_metadata_blob_counts"]) == {item["blob_sha1"] for item in variants}
        for variant in variants:
            native_frame = pd.read_csv(ROOT / variant["relative_path"], sep="\t")
            processed = [name for name in native_frame.name.tolist() + ["FCZ"] if name not in {"TP9", "TP10", "Status"}]
            assert set(processed) == set(mapping.channel_name)
        alignment = json.loads((ROOT / "data_audit/recording_channel_alignment.json").read_text())
        assert alignment["recording_metadata_files"] == tree["channel_metadata_count"]
        assert len(alignment["nonidentity_recordings"]) == 4
        assert all(item["recording_metadata_path"].startswith("sub-075/ses-1/") for item in alignment["nonidentity_recordings"])
        channel_evidence += f"; all {tree['channel_metadata_count']} channel sidecars audited across3metadata variants; native sub-075 order explicitly aligned"
    output = {"status": "passed", "checked": checked, "source_hashes_checked": len(manifest["files"]), "channel_evidence": channel_evidence, "no_models_or_inferential_outcomes_computed": True}
    (ROOT / "data_audit/validation_results.json").write_text(json.dumps(output, indent=2))
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
