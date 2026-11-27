"""Locked, outcome-blind spectral preparation of public LEMON EC data.

Feature extraction and QC precede the participant split and reference fitting.
The script never computes alert/detection outcomes or selects a score.
"""
from __future__ import annotations
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
os.environ.setdefault('OMP_NUM_THREADS', '1')
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import warnings
import numpy as np
import pandas as pd
from scipy.signal import periodogram

ROOT = Path(__file__).resolve().parent
if (ROOT / 'vendor').exists():
    sys.path.insert(0, str(ROOT / 'vendor'))
with warnings.catch_warnings():
    warnings.simplefilter('ignore')
    from fooof import FOOOFGroup

PLAN = ROOT / 'protocol/external_plan_v1_1.json'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def extract_recording(subject):
    plan = json.loads(PLAN.read_text())
    names = plan['eligibility']['canonical_channels']
    output = ROOT / 'data/per_person' / f'{subject}.npz'
    receipt_file = ROOT / 'data/per_person' / f'{subject}.json'
    if output.exists() and receipt_file.exists():
        receipt = json.loads(receipt_file.read_text())
        assert receipt['plan_sha256'] == sha(PLAN)
        assert receipt['feature_file_sha256'] == sha(output)
        return receipt
    source_file = ROOT / 'source/recordings' / f'{subject}.json'
    if not source_file.exists():
        excluded_file = ROOT / 'source/source_compatibility_exclusions.json'
        exclusions = json.loads(excluded_file.read_text()) if excluded_file.exists() else []
        match = [item for item in exclusions if item['participant_id'] == subject]
        return {'participant_id': subject,
                'status': 'source_incompatible' if match else 'source_unavailable',
                'eligible_signal': False,
                'exclusion_reason': match[0]['reason'] if match else 'Acquisition not completed'}
    source = json.loads(source_file.read_text())
    waveform = ROOT / source['prefix_path']
    assert sha(waveform) == source['prefix_receipt']['sha256']
    n_channels = len(source['channels'])
    samples = np.fromfile(waveform, dtype='<f4')
    assert samples.size == n_channels * source['prefix_n_samples']
    x = samples.reshape((n_channels, source['prefix_n_samples']), order='F')
    fs = source['sampling_frequency']
    assert fs == 250
    width = int(fs * plan['feature_extraction']['epoch_seconds'])
    n_epochs = x.shape[1] // width
    assert n_epochs >= 1
    epochs = x[:, :n_epochs * width].reshape(n_channels, n_epochs, width).transpose(1, 0, 2)
    starts = np.arange(n_epochs) * width
    boundary = np.asarray([z['cut_after_n_samples'] for z in source['boundaries']], dtype=int)
    crosses = np.asarray([np.any((a < boundary) & (boundary < a + width)) for a in starts])
    finite = np.isfinite(epochs).all(axis=(1, 2))
    ptp = np.ptp(epochs, axis=2).max(axis=1)
    amplitude_ok = ptp <= 200.
    retained = ~crosses & finite & amplitude_ok
    retained_count = int(retained.sum())
    temporal_ok = retained_count >= 30 and retained_count / n_epochs > .5
    c = len(names)
    values = np.full((c, 3), np.nan)
    r_squared = np.full(c, np.nan)
    fit_error = np.full(c, np.nan)
    fit_failed = np.ones(c, dtype=bool)
    canonical_psd = np.full((c, 181), np.nan)
    good = np.zeros(c, dtype=bool)
    fitted = 0
    if retained_count:
        freq, psds = periodogram(epochs[retained].astype(float), fs=fs, window='hamming',
                                nfft=1000, detrend='constant', scaling='density',
                                return_onesided=True, axis=-1)
        mean_psd = psds.mean(axis=0)
        settings = dict(plan['feature_extraction']['fooof_settings'])
        fit_range = settings.pop('freq_range')
        fg = FOOOFGroup(**settings, verbose=False)
        fg.fit(freq, mean_psd, fit_range)
        results = fg.get_results()
        assert len(results) == n_channels
        band = (freq >= 8) & (freq <= 13)
        alpha = np.log10(np.trapezoid(mean_psd[:, band], freq[band], axis=1))
        for j, name in enumerate(source['channels']):
            i = names.index(name)
            result = results[j]
            canonical_psd[i] = mean_psd[j, freq <= 45]
            assert len(result.aperiodic_params) == 2
            offset, exponent = result.aperiodic_params
            values[i] = [exponent, offset, alpha[j]]
            r_squared[i] = result.r_squared
            fit_error[i] = result.error
            fit_failed[i] = not np.isfinite([offset, exponent, result.r_squared]).all()
            fitted += not fit_failed[i]
        good = np.isfinite(values).all(axis=1) & np.isfinite(r_squared) & (r_squared >= .9) & (values[:, 0] >= 0)
    eligible_signal = temporal_ok and good.sum() >= plan['eligibility']['min_valid_channels']
    output.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output, participant_id=np.array(subject), channel_names=np.asarray(names),
                        raw_features=values, features=np.where(good[:, None], values, np.nan),
                        valid_mask=good, r_squared=r_squared, fit_error=fit_error,
                        psd=canonical_psd, frequencies=np.arange(181) * .25,
                        epoch_retained=retained, epoch_crosses_boundary=crosses,
                        epoch_finite=finite, epoch_peak_to_peak_max_uv=ptp)
    receipt = {'participant_id': subject, 'status': 'prepared', 'eligible_signal': bool(eligible_signal),
               'source_channels': n_channels, 'valid_channels': int(good.sum()),
               'fitted_channels': int(fitted), 'epochs_available': int(n_epochs),
               'epochs_retained': retained_count, 'retained_fraction': retained_count / n_epochs,
               'epochs_crossing_boundary': int(crosses.sum()),
               'epochs_nonfinite': int((~finite).sum()), 'epochs_above_200uv': int((~amplitude_ok).sum()),
               'minimum_duration_met': bool(retained_count >= 30),
               'retention_met': bool(retained_count / n_epochs > .5),
               'minimum_channels_met': bool(good.sum() >= plan['eligibility']['min_valid_channels']),
               'plan_sha256': sha(PLAN), 'source_record_json_sha256': sha(source_file),
               'feature_file_sha256': sha(output), 'created_at_utc': datetime.now(timezone.utc).isoformat()}
    receipt_file.write_text(json.dumps(receipt, indent=2) + '\n')
    return receipt


def main(workers):
    plan = json.loads(PLAN.read_text())
    lock = json.loads((ROOT / 'protocol/external_lock_v1_1.json').read_text())
    assert sha(PLAN) == lock['plan_sha256']
    acquisition = json.loads((ROOT / 'source/acquisition_manifest.json').read_text())
    assert acquisition['requested_n'] == acquisition['completed_n'] == len(plan['source']['inventory_subjects'])
    metadata = pd.read_csv(ROOT / 'source/META.csv').set_index('ID')
    assert metadata.index.is_unique
    records = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(extract_recording, subject): subject for subject in plan['source']['inventory_subjects']}
        for future in as_completed(futures):
            subject = futures[future]
            try:
                receipt = future.result()
            except Exception as exc:
                # Never hide exclusions: a code/data error is reported and must be
                # investigated before the completed preparation is used downstream.
                receipt = {'participant_id': subject, 'status': 'preparation_error',
                           'eligible_signal': False, 'error': f'{type(exc).__name__}: {exc}'}
            row = metadata.loc[subject]
            age_bin = str(row['Age'])
            gender = int(row['Gender_ 1=female_2=male'])
            lower = int(age_bin.split('-')[0])
            demographic_ok = gender in (1, 2) and lower in (20, 25, 30, 35, 55, 60, 65, 70, 75)
            receipt.update({'age_bin': age_bin, 'gender_code': gender,
                            'older_group': bool(lower >= 55), 'female': bool(gender == 1),
                            'eligible_demographics': demographic_ok,
                            'eligible': bool(receipt['eligible_signal'] and demographic_ok)})
            records.append(receipt)
            if len(records) % 20 == 0 or receipt['status'] != 'prepared' or len(records) == len(futures):
                print(json.dumps({'prepared': len(records), 'requested': len(futures),
                                  'signal_eligible_so_far': sum(r['eligible'] for r in records),
                                  'last': subject, 'status': receipt['status'], 'error': receipt.get('error')}), flush=True)
    records.sort(key=lambda x: x['participant_id'])
    pd.DataFrame(records).to_csv(ROOT / 'data/preparation_qc.csv', index=False)
    if any(r['status'] == 'preparation_error' for r in records):
        raise RuntimeError('Preparation errors require investigation; see preparation_qc.csv. No fitting performed.')
    valid = [r for r in records if r['eligible']]
    assert len(valid) > 139, 'Protocol has insufficient eligible participants for60+79+evaluation'
    values = []; masks = []; quality = []; all_psds = []
    for row in valid:
        z = np.load(ROOT / 'data/per_person' / f"{row['participant_id']}.npz", allow_pickle=False)
        values.append(z['features']); masks.append(z['valid_mask']); quality.append(z['r_squared']); all_psds.append(z['psd'])
    cohort_path = ROOT / 'data/lemon_EC_first180s_features.npz'
    np.savez_compressed(cohort_path, values=np.asarray(values), valid_mask=np.asarray(masks),
                        quality=np.asarray(quality), ids=np.asarray([r['participant_id'] for r in valid]),
                        channel_names=np.asarray(plan['eligibility']['canonical_channels']),
                        family_names=np.asarray(plan['feature_extraction']['families']),
                        age_bin=np.asarray([r['age_bin'] for r in valid]),
                        older_group=np.asarray([r['older_group'] for r in valid]),
                        female=np.asarray([r['female'] for r in valid]),
                        psd=np.asarray(all_psds), frequencies=np.arange(181)*.25)
    summary = {'completed_at_utc': datetime.now(timezone.utc).isoformat(), 'plan_sha256': sha(PLAN),
               'code_sha256': sha(__file__), 'inventory_n': len(records), 'eligible_n': len(valid),
               'excluded_n': len(records)-len(valid), 'calibration_or_detection_outcomes_computed': False,
               'cohort_sha256': sha(cohort_path), 'qc_sha256': sha(ROOT / 'data/preparation_qc.csv'),
               'numpy_version': np.__version__, 'fooof_version': '1.1.1'}
    (ROOT / 'data/preparation_summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=4)
    main(parser.parse_args().workers)
