"""Explicitly posthoc controlled masking experiment; never refits the model."""
from pathlib import Path
import json,hashlib,datetime
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'results'

def main():
    lock=json.loads((ROOT/'protocol/exploratory_mask_lock.json').read_text())
    assert hashlib.sha256((ROOT/'protocol/exploratory_mask_plan_v1.txt').read_bytes()).hexdigest()==lock['plan_sha256']
    d=np.load(R/'fitted_reference.npz',allow_pickle=False)
    complete=d['masktest'].all(axis=1)
    z=d['ztest'][complete].copy(); ids=d['test_ids'][complete]
    n=len(z); assert n>0
    thresholds=pd.read_csv(R/'thresholds.csv').query('alpha==.05').set_index('method').threshold.to_dict()
    rng=np.random.default_rng(2026110506)
    orders=np.argsort(rng.random((n,20,63)),axis=2)
    boot=np.random.default_rng(2026110507).multinomial(n,np.ones(n)/n,size=2000)
    rows=[];individual=[]
    original_max=np.max(np.abs(z),axis=1)
    for removed in [0,3,6,12,19]:
        masks=np.ones((n,20,63),bool)
        if removed:
            np.put_along_axis(masks,orders[:,:,:removed],False,axis=2)
        m=np.repeat(masks,3,axis=2)
        zz=np.broadcast_to(z[:,None,:],(n,20,189)).copy()
        maxs=np.max(np.where(m,np.abs(zz),-np.inf),axis=2)
        assert np.all(maxs<=original_max[:,None]+1e-12)
        dense=np.where(m,zz,0.)-d['location']
        dense=dense.reshape(-1,189)
        lw=np.sqrt(np.maximum(np.einsum('ij,ij->i',dense@d['precision'],dense),0)).reshape(n,20)
        for method in ['max_cp','max_tol','lw_cp','lw_tol']:
            score=maxs if method.startswith('max') else lw
            person_rate=(score>thresholds[method]).mean(axis=1)
            estimates=boot@person_rate/n
            low,high=np.quantile(estimates,[.025,.975])
            rows.append({'method':method,'removed_channels':removed,'removed_fraction':removed/63,
                         'participant_n':n,'masks_per_person':20,'flag_rate':float(person_rate.mean()),
                         'cluster_ci95_low':low,'cluster_ci95_high':high,
                         'mean_score':float(score.mean()),'analysis_class':'posthoc_exploratory'})
            for i in range(n):individual.append({'participant_id':str(ids[i]),'method':method,
                'removed_channels':removed,'fraction_of_masks_flagged':float(person_rate[i])})
    pd.DataFrame(rows).to_csv(R/'exploratory_mask_stress.csv',index=False)
    pd.DataFrame(individual).to_csv(R/'exploratory_mask_individual.csv',index=False)
    (R/'exploratory_mask_metadata.json').write_text(json.dumps({'completed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'plan_lock':lock,'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'fit_sha256':hashlib.sha256((R/'fitted_reference.npz').read_bytes()).hexdigest(),
        'n_complete_reports':n,'max_score_nonincrease_check':'passed',
        'status':'Posthoc exploratory; does not establish cause of original partiallymasked alerts'},indent=2))
    print(pd.DataFrame(rows).to_string(index=False))

if __name__=='__main__':
    with threadpool_limits(limits=2):main()
