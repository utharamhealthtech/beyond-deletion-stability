"""Fit the locked, cohort-specific LEMON reference on training people only.

The public source supplies age bins. Models use the declared older-group and
female indicators; this program never fabricates continuous ages.
"""
from __future__ import annotations
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
os.environ.setdefault('OMP_NUM_THREADS', '1')
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf

ROOT = Path(__file__).resolve().parent
PLAN = ROOT / 'protocol/external_plan_v1_1.json'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    plan = json.loads(PLAN.read_text())
    assert sha(PLAN) == json.loads((ROOT / 'protocol/external_lock_v1_1.json').read_text())['plan_sha256']
    data_path = ROOT / 'data/lemon_EC_first180s_features.npz'
    preparation = json.loads((ROOT / 'data/preparation_summary.json').read_text())
    assert sha(data_path) == preparation['cohort_sha256']
    data = np.load(data_path, allow_pickle=False)
    ids = data['ids'].astype(str)
    assert len(ids) == len(set(ids)) and list(ids) == sorted(ids)
    n, c, f = data['values'].shape
    assert c == 61 and f == 3 and n > 139
    p = c * f
    order = np.random.default_rng(plan['partition']['seed']).permutation(n)
    train = order[:60]; calibration = order[60:139]; evaluation = order[139:]
    assert len(set(train) | set(calibration) | set(evaluation)) == n
    assert not (set(train) & set(calibration) or set(train) & set(evaluation) or set(calibration) & set(evaluation))
    roles = np.empty(n, dtype='<U12')
    roles[train] = 'training'; roles[calibration] = 'calibration'; roles[evaluation] = 'evaluation'
    assignment = pd.DataFrame({'participant_id': ids, 'role': roles,
                               'age_bin': data['age_bin'], 'older_group': data['older_group'],
                               'female': data['female'], 'valid_channels_before_training': data['valid_mask'].sum(axis=1)})
    assignment.to_csv(ROOT / 'data/participant_assignments.csv', index=False)
    start = {'started_at_utc': datetime.now(timezone.utc).isoformat(),
             'plan_sha256': sha(PLAN), 'feature_data_sha256': sha(data_path),
             'assignment_sha256': sha(ROOT / 'data/participant_assignments.csv'),
             'code_sha256': sha(__file__), 'status': 'before reference fit and before alert/detection scores',
             'training_n': len(train), 'calibration_n': len(calibration), 'evaluation_n': len(evaluation)}
    (ROOT / 'data/reference_fit_start.json').write_text(json.dumps(start, indent=2)+'\n')
    x = np.column_stack([np.ones(n), data['older_group'].astype(float), data['female'].astype(float)])
    y = data['values'].reshape(n, p)
    natural = np.repeat(data['valid_mask'], 3, axis=1)
    coefficients = np.zeros((3, p)); scales = np.ones(p)
    fitted = np.zeros(p, dtype=bool); counts = np.zeros(p, dtype=int); ranks = np.zeros(p, dtype=int)
    for j in range(p):
        good = train[natural[train, j] & np.isfinite(y[train, j])]
        counts[j] = len(good)
        if len(good) < 15:
            continue
        design = x[good]
        rank = np.linalg.matrix_rank(design); ranks[j] = rank
        beta = np.linalg.lstsq(design, y[good, j], rcond=None)[0]
        residual = y[good, j] - design @ beta
        scale = np.sqrt(np.sum(residual**2) / (len(good)-rank))
        if not (np.isfinite(scale) and scale > 0):
            continue
        coefficients[:, j] = beta; scales[j] = scale; fitted[j] = True
    global_channel_valid = fitted.reshape(c, 3).all(axis=1)
    mask_channels = data['valid_mask'] & global_channel_valid[None, :]
    mask = np.repeat(mask_channels, 3, axis=1)
    z = (y-x@coefficients) / scales[None, :]
    z[~mask] = np.nan
    assert np.isfinite(z[mask]).all()
    lw = LedoitWolf().fit(np.where(mask[train], z[train], 0.))
    covariance = lw.covariance_; precision = lw.precision_; location = lw.location_
    np.linalg.cholesky(covariance)
    np.testing.assert_allclose(precision@covariance, np.eye(p), rtol=1e-7, atol=1e-7)
    output = ROOT / 'data/lemon_fitted_reference.npz'
    np.savez_compressed(output, ztrain=z[train], zcal=z[calibration], ztest=z[evaluation],
                        masktrain=mask[train], maskcal=mask[calibration], masktest=mask[evaluation],
                        qualitytrain=data['quality'][train], qualitycal=data['quality'][calibration], qualitytest=data['quality'][evaluation],
                        train_ids=ids[train], cal_ids=ids[calibration], test_ids=ids[evaluation],
                        channel_names=data['channel_names'], covariance=covariance, precision=precision,
                        location=location, coefficients=coefficients, residual_scales=scales,
                        training_feature_valid=fitted, training_feature_n=counts, training_design_rank=ranks,
                        global_channel_valid=global_channel_valid, xtrain=x[train], xcal=x[calibration], xtest=x[evaluation])
    counts_frame = pd.DataFrame({'channel': np.repeat(data['channel_names'],3),
                                 'feature': np.tile(data['family_names'],c),
                                 'training_valid_n': counts, 'design_rank': ranks,
                                 'feature_fit_valid': fitted, 'residual_sd': scales})
    counts_frame.to_csv(ROOT / 'data/training_feature_audit.csv', index=False)
    summary = {'completed_at_utc': datetime.now(timezone.utc).isoformat(),
               'independent_cohort': 'LEMON', 'role': 'independent method replication with cohort-specific fit/calibration',
               'plan_sha256': sha(PLAN), 'prepared_data_sha256': sha(data_path),
               'source_participants_n': plan['source']['inventory_n'], 'eligible_n': n,
               'train_n': len(train), 'calibration_n': len(calibration), 'evaluation_n': len(evaluation),
               'female_n': int(data['female'].sum()), 'older_group_n': int(data['older_group'].sum()),
               'valid_training_features': int(fitted.sum()), 'global_valid_channels': int(global_channel_valid.sum()),
               'training_feature_valid_n_min': int(counts.min()), 'training_feature_valid_n_max': int(counts.max()),
               'calibration_assessed_at_baseline': int((mask_channels[calibration].sum(axis=1)>=31).sum()),
               'evaluation_assessed_at_baseline': int((mask_channels[evaluation].sum(axis=1)>=31).sum()),
               'calibration_complete_n': int(mask[calibration].all(axis=1).sum()),
               'evaluation_complete_n': int(mask[evaluation].all(axis=1).sum()),
               'evaluation_valid_channels_min': int(mask_channels[evaluation].sum(axis=1).min()),
               'evaluation_valid_channels_max': int(mask_channels[evaluation].sum(axis=1).max()),
               'covariance_shrinkage': float(lw.shrinkage_),
               'reference_file_sha256': sha(output), 'alert_or_detection_outcomes_examined': False,
               'no_dortmund_numeric_fit_or_threshold_used': True}
    (ROOT / 'data/reference_fit_summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    assert sha(data_path) == preparation['cohort_sha256']
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
