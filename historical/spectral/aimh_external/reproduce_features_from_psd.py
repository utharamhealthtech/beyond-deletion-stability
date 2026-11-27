"""Verify saved LEMON features directly from bundled mean PSDs.

This reproducibility path needs no waveform download. Full epoch/PSD extraction
can separately be rerun with acquire_lemon.py and prepare_lemon.py.
"""
from pathlib import Path
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
os.environ.setdefault('OMP_NUM_THREADS', '1')
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import argparse
import hashlib
import json
import sys
import numpy as np

ROOT = Path(__file__).resolve().parent
if (ROOT / 'vendor').exists():
    sys.path.insert(0, str(ROOT / 'vendor'))
from fooof import FOOOFGroup


def check_subject(index):
    data = np.load(ROOT / 'data/lemon_EC_first180s_features.npz', allow_pickle=False)
    subject = str(data['ids'][index])
    freq = data['frequencies']; psd = data['psd'][index]
    present = np.isfinite(psd).all(axis=1)
    settings = json.loads((ROOT / 'protocol/external_plan_v1_1.json').read_text())['feature_extraction']['fooof_settings'].copy()
    fit_range = settings.pop('freq_range')
    group = FOOOFGroup(**settings, verbose=False)
    group.fit(freq, psd[present], fit_range)
    exponent = group.get_params('aperiodic_params', 'exponent')
    offset = group.get_params('aperiodic_params', 'offset')
    r_squared = group.get_params('r_squared')
    band = (freq >= 8) & (freq <= 13)
    alpha = np.log10(np.trapezoid(psd[present][:,band], freq[band], axis=1))
    values = np.full((61,3), np.nan)
    quality = np.full(61, np.nan)
    values[present] = np.column_stack([exponent,offset,alpha]); quality[present]=r_squared
    mask = np.isfinite(values).all(axis=1) & (quality >= .9) & (values[:,0]>=0)
    np.testing.assert_array_equal(mask, data['valid_mask'][index])
    reproduced = np.where(mask[:,None],values,np.nan)
    expected = data['values'][index]
    np.testing.assert_allclose(reproduced,expected,rtol=1e-7,atol=1e-7,equal_nan=True)
    np.testing.assert_allclose(quality,data['quality'][index],rtol=1e-7,atol=1e-7,equal_nan=True)
    return {'participant_id':subject,'valid_channels':int(mask.sum()),
            'max_abs_feature_difference':float(np.nanmax(np.abs(reproduced-expected))),
            'max_abs_quality_difference':float(np.nanmax(np.abs(quality-data['quality'][index])))}


def main(workers):
    data_path=ROOT/'data/lemon_EC_first180s_features.npz'
    before=hashlib.sha256(data_path.read_bytes()).hexdigest()
    data=np.load(data_path,allow_pickle=False)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results=list(pool.map(check_subject,range(len(data['ids']))))
    assert hashlib.sha256(data_path.read_bytes()).hexdigest()==before
    record={'status':'PASS','completed_at_utc':datetime.now(timezone.utc).isoformat(),
            'participant_n':len(results),'source_cohort_sha256':before,
            'source_unchanged':True,'source_waveforms_required':False,
            'max_abs_feature_difference':max(r['max_abs_feature_difference'] for r in results),
            'max_abs_quality_difference':max(r['max_abs_quality_difference'] for r in results),
            'individual_results':results}
    (ROOT/'data/psd_feature_reproduction.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps({k:v for k,v in record.items() if k!='individual_results'},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--workers',type=int,default=4)
    main(parser.parse_args().workers)
