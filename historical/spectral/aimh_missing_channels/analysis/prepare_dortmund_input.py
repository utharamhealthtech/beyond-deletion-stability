"""Attach frozen source fit-quality metadata without fitting or scoring."""
from pathlib import Path
import argparse,datetime,hashlib,json
import numpy as np

ROOT=Path(__file__).resolve().parents[1]

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main(original):
    config=json.loads((ROOT/'protocol/config_v1.json').read_text())
    for relative,expected in config['original_source_sha256'].items():
        assert sha(original/relative)==expected,relative
    f=np.load(original/'results/fitted_reference.npz',allow_pickle=False)
    d=np.load(original/'data/dortmund_EyesClosed_1_pre.npz',allow_pickle=False)
    lookup={str(pid):i for i,pid in enumerate(d['ids'])}
    bundle={key:f[key] for key in f.files}
    for phase in ['cal','test']:
        ii=np.array([lookup[str(pid)] for pid in f[phase+'_ids']])
        np.testing.assert_array_equal(np.repeat(d['valid_mask'][ii],3,axis=1),f['mask'+phase])
        bundle['quality'+phase]=d['fit_r_squared'][ii]
        assert np.isfinite(bundle['quality'+phase][d['valid_mask'][ii]]).all()
    bundle['channel_names']=d['channel_names']
    output=ROOT/'inputs/dortmund_reference.npz'
    np.savez_compressed(output,**bundle)
    provenance={'created_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'status':'metadata-only input assembly; no fitting or new scores',
        'original_source_sha256':config['original_source_sha256'],
        'script_sha256':sha(__file__),'output':str(output.relative_to(ROOT)),
        'output_sha256':sha(output),'source_features':'existing frozen residuals and covariance',
        'added_metadata':'source channel names and per-channel unperturbed FOOOF fit R-squared',
        'train_n':len(f['train_ids']),'calibration_n':len(f['cal_ids']),'evaluation_n':len(f['test_ids'])}
    (ROOT/'inputs/dortmund_input_provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    print(json.dumps(provenance,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--original-study',type=Path,default=ROOT.parent/'aimh_complete')
    args=p.parse_args();main(args.original_study.resolve())
