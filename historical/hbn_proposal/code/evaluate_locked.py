#!/usr/bin/env python3
"""One-shot held-out R11 evaluation; no parameter tuning, no adaptive selection."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import beta
from hbn_core import ROOT,CFG,atlas,policy_scores,zscore,exact_certificate,assess,spatial_masks,random_masks


def ci_exact(x,n,alpha=.05):
    return [0. if x==0 else float(beta.ppf(alpha/2,x,n-x+1)),
            1. if x==n else float(beta.ppf(1-alpha/2,x+1,n-x))]

def evaluate(r11_path:Path):
    frozen_path=ROOT/'results'/'frozen_policies.json'
    frozen=json.loads(frozen_path.read_text())
    if frozen['protocol_sha256']!=hashlib.sha256((ROOT/'protocol.json').read_bytes()).hexdigest():
        raise RuntimeError('Protocol was edited after policy selection. Stop.')
    data=np.load(r11_path,allow_pickle=False)
    if str(data['dataset'])!='on005516':raise ValueError('External test must use HBN release 11')
    names,xyz,pairs=atlas();assert np.array_equal(data['pair_indices'],np.asarray(pairs))
    ids=list(map(str,data['ids']));n=len(ids)
    if n<100:raise ValueError('Too few held-out HBN participants for primary evaluation')
    mu=np.asarray(frozen['mu'],float);sd=np.asarray(frozen['sd'],float)
    eo=zscore(data['eye_open'],mu,sd);ec=zscore(data['eye_closed'],mu,sd)
    random_drop=random_masks(k=int(round(128*CFG['random_erasure_fraction'])),replicates=CFG['random_mask_replicates'])
    patch_drop=spatial_masks(xyz,k=int(round(128*CFG['random_erasure_fraction'])),centers=CFG['spatial_patch_masks'])
    rows=[];summary={}
    for mode in ('random','certificate'):
        ix=frozen['selected'][mode];q=frozen['calibration'][mode]['threshold'];s=[]
        for i,ident in enumerate(ids):
            f_open=np.isfinite(eo[i]);f_closed=np.isfinite(ec[i])
            so,ao=policy_scores(eo[i],f_open,ix,CFG['minimum_observed_pairs'])
            sc,ac=policy_scores(ec[i],f_closed,ix,CFG['minimum_observed_pairs'])
            radius=exact_certificate(ec[i],f_closed,ix,q,CFG['minimum_observed_pairs'])
            r_flags,r_cov=assess(ec[i],f_closed,ix,q,pairs,random_drop,CFG['minimum_observed_pairs'])
            p_flags,p_cov=assess(ec[i],f_closed,ix,q,pairs,patch_drop,CFG['minimum_observed_pairs'])
            rows.append({'id':ident,'policy':mode,'eo_alert':int(so>q),'ec_alert':int(sc>q),
                         'eo_assessed':int(ao),'ec_assessed':int(ac),
                         'certificate_radius':int(radius),'certified_3':int(radius>CFG['adversarial_deletions']),
                         'random_detection':float(r_flags.mean()),'random_coverage':float(r_cov.mean()),
                         'spatial_detection':float(p_flags.mean()),'spatial_coverage':float(p_cov.mean())})
        subset=pd.DataFrame(rows);subset=subset[subset.policy==mode]
        summary[mode]={key:float(subset[key].mean()) for key in ['eo_alert','ec_alert','eo_assessed','ec_assessed','certified_3','random_detection','random_coverage','spatial_detection','spatial_coverage']}
        summary[mode]['eo_alert_exact_95ci']=ci_exact(int(subset.eo_alert.sum()),n)
        summary[mode]['n']=n
    df=pd.DataFrame(rows)
    wide=df.pivot(index='id',columns='policy',values='certified_3')
    delta=(wide['certificate']-wide['random']).to_numpy(float)
    rng=np.random.default_rng(261115);bootstrap=np.mean(delta[rng.integers(0,n,size=(CFG['n_bootstrap'],n))],axis=1)
    lower,upper=map(float,np.quantile(bootstrap,[.025,.975]))
    result={'test_dataset':'on005516','n':n,'primary_delta_certificate_minus_random':float(delta.mean()),
        'primary_participant_bootstrap_95ci':[lower,upper],
        'primary_positive_by_predeclared_rule':bool(lower>0 and delta.mean()>=.05 and
             summary['certificate']['eo_alert']<=.05 and summary['certificate']['ec_assessed']>=.90),
        'methods':summary,'protocol_sha256':frozen['protocol_sha256'],
        'frozen_policies_sha256':hashlib.sha256(frozen_path.read_bytes()).hexdigest(),
        'hbn_r11_features_sha256':hashlib.sha256(r11_path.read_bytes()).hexdigest(),
        'important_limitation':'R11 site/release shift may invalidate within-R10 distributional calibration risk bounds; scores are non-diagnostic EO/EC state responses'}
    out=ROOT/'results';out.mkdir(exist_ok=True)
    target=out/'external_r11_results.json'
    if target.exists():raise FileExistsError('Refusing to overwrite external results; independent test is one shot')
    target.write_text(json.dumps(result,indent=2))
    df.to_csv(out/'external_r11_person_level.csv',index=False)
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--r11-features',required=True,type=Path)
    a=ap.parse_args();evaluate(a.r11_features)
