#!/usr/bin/env python3
"""Read-only completion of the original three-electrode-loss endpoint.
Run against the existing Deepnote project root (not the small submission ZIP):
    python audit_hbn_targeted_endpoint.py --project-root .
Uses frozen Study 1 parameters and previously extracted R11 features.
This is post-hoc endpoint completion, not a fresh holdout or refit.
"""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
import numpy as np
EXPECTED_SHA = 'f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a'

def audit(root: Path) -> dict:
    fp = root / 'hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json'
    if not fp.is_file():
        raise FileNotFoundError('The complete Deepnote research project is required; frozen model not found.')
    digest = hashlib.sha256(fp.read_bytes()).hexdigest()
    if digest != EXPECTED_SHA:
        raise ValueError('Frozen-model checksum mismatch; do not substitute a newly fitted model.')
    frozen = json.loads(fp.read_text())
    paths = sorted((root / 'hbn_r11_stream/participants').glob('sub-*.json'))
    if len(paths) != 274:
        raise ValueError(f'Expected exactly 274 archived R11 records, found {len(paths)}.')
    records = [json.loads(p.read_text()) for p in paths]
    mu, sd = np.asarray(frozen['mu'], float), np.asarray(frozen['sd'], float)
    z = (np.asarray([[np.nan if v is None else v for v in r['feature']['closed']]
                     for r in records], float) - mu) / sd
    result = {'status': 'post-hoc completion; no refitting', 'n': len(records),
              'frozen_sha256': digest, 'methods': {}}
    valid = {}
    for method in ('random', 'certificate'):
        selected = np.asarray(frozen['selected'][method], int)
        cutoff = frozen['calibration'][method]['threshold']
        observed = np.isfinite(z[:, selected]).sum(axis=1)
        hits = (z[:, selected] > cutoff).sum(axis=1)
        valid[method] = (observed >= 7) & (hits >= 4)
        result['methods'][method] = {
            'certified_count': int(valid[method].sum()),
            'certified_percent': float(valid[method].mean() * 100)}
    difference = valid['certificate'].astype(float) - valid['random'].astype(float)
    rng = np.random.default_rng(261115)
    bootstrap = np.array([difference[rng.integers(0, len(difference), len(difference))].mean()
                          for _ in range(5000)]) * 100
    result.update(difference_pp=float(difference.mean()*100),
                  paired_bootstrap95_pp=np.quantile(bootstrap, [.025, .975]).tolist(),
                  certificate_only=int((difference > 0).sum()),
                  random_only=int((difference < 0).sum()),
                  bootstrap_repeats=5000, bootstrap_seed=261115)
    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-root', type=Path, default=Path('.'))
    args = parser.parse_args()
    print(json.dumps(audit(args.project_root), indent=2))
