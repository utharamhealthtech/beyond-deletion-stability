"""Prepare self-contained public EEG-derived residual features from the prior archived analysis.
No new raw EEG acquisition, reprocessing, or clinical data are claimed.
"""
from pathlib import Path
import numpy as np, pandas as pd, hashlib,json,os
ROOT=Path(os.environ.get('AIMH_REVISED_RESEARCH_ROOT','/mnt/data/aimh_novelty_work/AIMH2026_Revised_Research_Package'))
if not ROOT.exists():
 raise SystemExit('Set AIMH_REVISED_RESEARCH_ROOT to extracted AIMH2026_Revised_Research_Package directory; derived replay does not require this script.')
OUT=Path(__file__).resolve().parents[1]/'data';OUT.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

# Reuse numerical reference fits; do not refit on the evaluation set.
p=ROOT/'aimh_missing_channels/inputs/dortmund_reference.npz'
d=np.load(p,allow_pickle=False)
rp=ROOT/'aimh_missing_channels/results/dortmund/raw_scores_masks_and_flags.npz'
r=np.load(rp,allow_pickle=False)
source=(ROOT/'aimh_complete/data/dortmund_EyesClosed_1_pre.npz')
eo_source=(ROOT/'aimh_complete/data/dortmund_EyesOpen_1_pre.npz')
a=np.load(source,allow_pickle=False);o=np.load(eo_source,allow_pickle=False)
assert np.array_equal(a['ids'],o['ids']);assert np.array_equal(a['channel_names'],d['channel_names'])
lookup={str(id):i for i,id in enumerate(a['ids'])}
def transform(indices,values):
 age=a['age'][indices];sex=a['sex'][indices].astype(str)
 aa=(age-float(d['age_center']))/10
 X=np.column_stack([np.ones(len(indices)),aa,aa**2,(sex=='F').astype(float)])
 yy=values.reshape(len(indices),-1)
 z=(yy-X@d['coef'].T)/d['scale']
 return np.where(np.isfinite(yy),z,np.nan)
tr=np.array([lookup[str(id)] for id in d['train_ids']]);cal=np.array([lookup[str(id)] for id in d['cal_ids']]);tst=np.array([lookup[str(id)] for id in d['test_ids']])
ztr=transform(tr,a['values'][tr]);zc=transform(cal,a['values'][cal]);zt=transform(tst,a['values'][tst]);zeo=transform(tst,o['values'][tst])
np.testing.assert_allclose(zc,d['zcal'],atol=5e-9,rtol=1e-8,equal_nan=True)
np.testing.assert_allclose(zt,d['ztest'],atol=5e-9,rtol=1e-8,equal_nan=True)
np.savez_compressed(OUT/'dortmund_inputs.npz',ztrain=ztr,zcal=zc,ztest=zt,zeo=zeo,
    masktrain=np.isfinite(ztr[:,::3]),maskcal=d['maskcal'][:,::3],masktest=d['masktest'][:,::3],maskeo=np.isfinite(zeo[:,::3]),
    scenario_masks_cal=r['masks_cal'],scenario_masks_test=r['masks_test'],
    location=d['location'],covariance=d['covariance'],channel_names=d['channel_names'],
    cal_ids=d['cal_ids'],test_ids=d['test_ids'],train_ids=d['train_ids'],sparse_indices=r['sparse_indices'],
    age=a['age'][tst],sex=a['sex'][tst])
scenario=ROOT/'aimh_missing_channels/results/dortmund/scenario_index.csv'
pd.read_csv(scenario).to_csv(OUT/'dortmund_scenarios.csv',index=False)

p2=ROOT/'aimh_external/data/lemon_fitted_reference.npz';e=np.load(p2,allow_pickle=False)
r2p=ROOT/'aimh_external/results/lemon/raw_scores_masks_and_flags.npz';r2=np.load(r2p,allow_pickle=False)
feat=ROOT/'aimh_external/data/lemon_EC_first180s_features.npz';ld=np.load(feat,allow_pickle=False)
lidx={str(id):i for i,id in enumerate(ld['ids'])}
li=np.array([lidx[str(id)] for id in e['test_ids']]);
np.savez_compressed(OUT/'lemon_inputs.npz',ztrain=e['ztrain'],zcal=e['zcal'],ztest=e['ztest'],
    masktrain=e['masktrain'][:,::3],maskcal=e['maskcal'][:,::3],masktest=e['masktest'][:,::3],
    scenario_masks_cal=r2['masks_cal'],scenario_masks_test=r2['masks_test'],
    location=e['location'],covariance=e['covariance'],channel_names=e['channel_names'],
    cal_ids=e['cal_ids'],test_ids=e['test_ids'],train_ids=e['train_ids'],sparse_indices=r2['sparse_indices'],
    older_group=ld['older_group'][li],female=ld['female'][li])
scenario2=ROOT/'aimh_external/results/lemon/scenario_index.csv';pd.read_csv(scenario2).to_csv(OUT/'lemon_scenarios.csv',index=False)
prov={'source':'Prior AIMH2026_Revised_Research_Package.zip, completed 6 Nov 2026',
 'source_sha256':{str(k.relative_to(ROOT)):sha(k) for k in [p,rp,source,eo_source,p2,r2p,feat,scenario,scenario2]},
 'input_sha256':{f.name:sha(f) for f in OUT.glob('*') if f.suffix in ('.npz','.csv')},
 'scope':'Replays new derived-feature experiments only. Raw EEG re-extraction requires original archives; no new patient records used.',
 'source_license_notice':'See originating study datasets: Dortmund OpenNeuro CC0; LEMON release PDDL. Preserve authorship and attribution to both original studies.'}
(OUT/'PROVENANCE.json').write_text(json.dumps(prov,indent=2))
print('Prepared',[(f.name,f.stat().st_size) for f in OUT.iterdir()])
