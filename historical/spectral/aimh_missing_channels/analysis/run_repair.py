#!/usr/bin/env python3
"""Run a frozen missing-channel repair comparison and save auditable outcomes.

Example:
 python analysis/run_repair.py --fit inputs/dortmund_reference.npz \
   --config protocol/config_v1.json --out results/dortmund \
   --original-study ../aimh_complete

External replication can supply the same NPZ schema and a separately locked
cohort-specific config. It never reuses Dortmund numerical thresholds.
"""
from __future__ import annotations
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
os.environ.setdefault('OMP_NUM_THREADS','2')
from pathlib import Path
import argparse,hashlib,json,datetime,time,platform
import numpy as np
import pandas as pd
from scipy.stats import binom
from threadpoolctl import threadpool_limits
from repair_core import (METHODS,OUTCOMES,ScoreEngine,rank_threshold,bootstrap_interval,
                         conditional_interval,make_shifts,mechanism_orders,erase_channels)

REGIMES=('frozen_natural','matched_mechanism')
RULES=('ordinary','tolerance')


def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def clean(x):
    if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):return [clean(v) for v in x]
    if isinstance(x,np.ndarray):return clean(x.tolist())
    if isinstance(x,(np.bool_,)):return bool(x)
    if isinstance(x,(np.integer,)):return int(x)
    if isinstance(x,(float,np.floating)):return float(x) if np.isfinite(x) else None
    return x


def write_json(path,obj):Path(path).write_text(json.dumps(clean(obj),indent=2,allow_nan=False)+'\n')


def verify_original(original,fit,baseline_cal,baseline_test,engine):
    old=np.load(original/'results/fitted_reference.npz',allow_pickle=False)
    np.testing.assert_array_equal(fit['cal_ids'],old['cal_ids'])
    np.testing.assert_array_equal(fit['test_ids'],old['test_ids'])
    for name,array in [('cal_max',baseline_cal.scores[:,0,0]),('cal_lw',baseline_cal.scores[:,0,1]),
                       ('test_max',baseline_test.scores[:,0,0]),('test_lw',baseline_test.scores[:,0,1])]:
        np.testing.assert_allclose(array,old[name],rtol=1e-10,atol=1e-10)
    thresholds=pd.read_csv(original/'results/thresholds.csv').query('alpha == .05').set_index('method')
    comparisons=[]
    for index,method in enumerate(['max','lw']):
        for rule,delta in [('cp',None),('tol',.05)]:
            q,k=rank_threshold(baseline_cal.scores[:,0,index],.05,delta)
            expected=thresholds.loc[method+'_'+rule]
            assert k==expected['rank']
            np.testing.assert_allclose(q,expected['threshold'],rtol=1e-12,atol=1e-12)
            comparisons.append({'method':method+'_'+rule,'threshold':q,'rank':k,'flags':int((baseline_test.scores[:,0,index]>q).sum())})
    # Reconstruct the original person-specific20mask draws and zero-filled
    # comparator directly. This is separate from the new shared-order design.
    complete=fit['masktest'].all(axis=1);z=fit['ztest'][complete];n=len(z)
    assert n==94
    orders=np.argsort(np.random.default_rng(2026110506).random((n,20,63)),axis=2)
    old_stress=pd.read_csv(original/'results/exploratory_mask_stress.csv')
    rep=[]
    for removed in [0,3,6,12,19]:
        channel_masks=np.ones((n,20,63),dtype=bool)
        if removed:np.put_along_axis(channel_masks,orders[:,:,:removed],False,axis=2)
        masks=np.repeat(channel_masks,3,axis=2)
        zz=np.broadcast_to(z[:,None,:],(n,20,189))
        maximum=np.max(np.where(masks,np.abs(zz),-np.inf),axis=2)
        dense=(np.where(masks,zz,0.)-fit['location']).reshape(-1,189)
        covariance=np.sqrt(np.maximum(np.einsum('ij,ij->i',dense@fit['precision'],dense),0.)).reshape(n,20)
        for method in ['max_cp','max_tol','lw_cp','lw_tol']:
            s=maximum if method.startswith('max') else covariance
            rate=float((s>thresholds.loc[method,'threshold']).mean(axis=1).mean())
            expected=float(old_stress.query('method == @method and removed_channels == @removed').iloc[0].flag_rate)
            np.testing.assert_allclose(rate,expected,rtol=1e-13,atol=1e-13)
            rep.append({'method':method,'removed_channels':removed,'reproduced_rate':rate})
    return {'status':'PASS','score_and_threshold_checks':comparisons,'old_mask_experiment_reproduced':rep}


def run(fit_path,config_path,out,original=None):
    started=time.time();out.mkdir(parents=True,exist_ok=True)
    config=json.loads(config_path.read_text());alpha=float(config['alpha']);delta=float(config['delta'])
    source_hashes={'fit':digest(fit_path),'config':digest(config_path),
                   'run_repair.py':digest(__file__),'repair_core.py':digest(Path(__file__).with_name('repair_core.py'))}
    if original:
        for rel,expected in config['original_source_sha256'].items():assert digest(original/rel)==expected,rel
    fit=np.load(fit_path,allow_pickle=False)
    channels=fit['channel_names'].astype(str);c=len(channels);p=3*c
    zc,zt=fit['zcal'],fit['ztest'];mc,mt=fit['maskcal'],fit['masktest']
    nc,nt=len(zc),len(zt)
    assert zc.shape==(nc,p) and zt.shape==(nt,p)
    assert mc.dtype==bool and mt.dtype==bool
    ids=fit['test_ids'].astype(str);cal_ids=fit['cal_ids'].astype(str)
    assert len(set(ids))==nt and len(set(cal_ids))==nc and not(set(ids)&set(cal_ids))
    assert not(set(fit['train_ids'].astype(str))&set(ids)) and not(set(fit['train_ids'].astype(str))&set(cal_ids))
    if config.get('channel_names') is not None:np.testing.assert_array_equal(channels,config['channel_names'])
    quality=np.vstack([fit['qualitycal'],fit['qualitytest']])
    all_natural=np.vstack([mc,mt]).reshape(nc+nt,c,3)[:,:,0]
    assert np.isfinite(quality[all_natural]).all()
    complete=mt.all(axis=1)
    shifts,sparse=make_shifts(channels,config['sparse_channels'],config['main_perturbation_sd'])
    engine=ScoreEngine(fit['covariance'],fit['precision'],fit['location'],config['min_observed_channels'])
    start_record={'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'status':'before new score outcomes','inputs_and_code_sha256':source_hashes,
        'fit_path':str(fit_path),'config_path':str(config_path),'calibration_n':nc,'evaluation_n':nt,
        'originally_complete_evaluation_n':int(complete.sum()),'channel_n':c,'sparse_indices':sparse,
        'sparse_channels':channels[sparse],'post_hoc_development':not config.get('independent_validation',False),
        'separate_independent_cohort':config.get('independent_validation',False)}
    write_json(out/'execution_start.json',start_record)
    print(f'Frozen inputs verified; n_cal={nc}, n_eval={nt}, channels={c}.',flush=True)
    baseline_cal=engine.score(zc,mc)
    baseline_test=engine.score(zt,mt,shifts)
    if original:assert baseline_cal.assessed.all() and baseline_test.assessed.all()
    if original:write_json(out/'original_replication_check.json',verify_original(original,fit,baseline_cal,baseline_test,engine))
    natural_thresholds=np.empty((2,4));natural_ranks=np.empty((2,4),dtype=int)
    for ri,rule in enumerate(RULES):
        for mi,method in enumerate(METHODS):
            natural_thresholds[ri,mi],natural_ranks[ri,mi]=rank_threshold(baseline_cal.scores[:,0,mi],alpha,None if rule=='ordinary' else delta)
    order_records=mechanism_orders(channels,quality,config)
    scenario_rows=[];cal_scores=[];test_scores=[];cal_masks=[];test_masks=[]
    test_qzero=[];test_qmarg=[];threshold_arrays=[];flag_arrays=[];threshold_rows=[]
    monotonic={'maximum_score_max_increase':0.,'marginal_q_max_increase':0.,
               'maximum_frozen_new_flags':0,'marginal_frozen_new_flags':0}
    # Each mapping/replicate has a genuine nc-person calibration sample.
    for mechanism,replicate,orders in order_records:
        previous_test=baseline_test
        for removed in config['deletions']:
            cm=erase_channels(all_natural,orders,int(removed))
            fm=np.repeat(cm,3,axis=1)
            if removed==0:
                cp,tp=baseline_cal,baseline_test
            else:
                cp=engine.score(zc,fm[:nc])
                tp=engine.score(zt,fm[nc:],shifts)
            max_inc=np.max(tp.scores[:,:,0]-np.where(np.isfinite(previous_test.scores[:,:,0]),previous_test.scores[:,:,0],0.))
            # Raw Q is available even for abstained reports. This verifies
            # algebra separately from the assessment gate.
            raw_inc=float(np.max(tp.q_marginal-previous_test.q_marginal))
            monotonic['marginal_q_max_increase']=max(monotonic['marginal_q_max_increase'],raw_inc)
            assert raw_inc<2e-6
            comparable=tp.assessed & previous_test.assessed
            if comparable.any():
                max_inc=float(np.max(tp.scores[comparable,:,0]-previous_test.scores[comparable,:,0]))
                monotonic['maximum_score_max_increase']=max(monotonic['maximum_score_max_increase'],max_inc)
                assert max_inc<1e-10
            previous_test=tp
            qs=np.empty((2,2,4));ff=np.empty((2,2,nt,5,4),dtype=bool)
            for gi,regime in enumerate(REGIMES):
                for ri,rule in enumerate(RULES):
                    for mi,method in enumerate(METHODS):
                        if regime=='frozen_natural':q,k=natural_thresholds[ri,mi],natural_ranks[ri,mi]
                        else:q,k=rank_threshold(cp.scores[:,0,mi],alpha,None if rule=='ordinary' else delta)
                        qs[gi,ri,mi]=q;ff[gi,ri,:,:,mi]=tp.scores[:,:,mi]>q
                        assert not ff[gi,ri,~tp.assessed,:,mi].any()
                        threshold_rows.append({'scenario_index':len(scenario_rows),'mechanism':mechanism,'replicate':replicate,
                            'removed_channels':removed,'regime':regime,'rule':rule,'method':method,
                            'alpha':alpha,'nominal_delta':delta if rule=='tolerance' else np.nan,
                            'calibration_n':nc,'calibration_assessed_n':int(cp.assessed.sum()),
                            'rank':int(k),'threshold':q,'finite_threshold':bool(np.isfinite(q)),
                            'rank_failure_bound_under_matched_iid':float(binom.sf(k-1,nc,1-alpha)) if k<=nc else 0.})
                        if regime=='frozen_natural' and method in ['maximum','marginal']:
                            new=ff[gi,ri,:,:,mi]&~(baseline_test.scores[:,:,mi]>q)
                            assert not new.any()
                            monotonic[method+'_frozen_new_flags']+=int(new.sum())
            scenario_rows.append({'scenario_index':len(scenario_rows),'mechanism':mechanism,'replicate':replicate,
                'removed_channels':removed,'removed_fraction_of_nominal':removed/c,'calibration_n':nc,
                'calibration_assessed_n':int(cp.assessed.sum()),'evaluation_n':nt,
                'evaluation_assessed_n':int(tp.assessed.sum()),'observed_channel_min':int(tp.observed_channels.min()),
                'observed_channel_max':int(tp.observed_channels.max()),
                'primary_removal_level':removed==config['primary_deleted_channels']})
            cal_scores.append(cp.scores[:,0,:]);test_scores.append(tp.scores)
            cal_masks.append(cm[:nc]);test_masks.append(cm[nc:]);test_qzero.append(tp.q_zero);test_qmarg.append(tp.q_marginal)
            threshold_arrays.append(qs);flag_arrays.append(ff)
        print(f'Scored {mechanism} replicate {replicate+1}; cached distinct masks={engine.audit["unique_masks"]}.',flush=True)
    scores_c=np.stack(cal_scores);scores_t=np.stack(test_scores);masks_c=np.stack(cal_masks);masks_t=np.stack(test_masks)
    qzero=np.stack(test_qzero);qmarg=np.stack(test_qmarg);qvalues=np.stack(threshold_arrays);flags=np.stack(flag_arrays)
    scenarios=pd.DataFrame(scenario_rows);thresholds=pd.DataFrame(threshold_rows)
    scenarios.to_csv(out/'scenario_index.csv',index=False);thresholds.to_csv(out/'thresholds.csv',index=False)
    np.savez_compressed(out/'raw_scores_masks_and_flags.npz',scores_cal=scores_c,scores_test=scores_t,
        masks_cal=masks_c,masks_test=masks_t,q_zero_test=qzero,q_marginal_test=qmarg,
        thresholds=qvalues,flags=flags,cal_ids=cal_ids,test_ids=ids,channel_names=channels,
        methods=np.asarray(METHODS),outcomes=np.asarray(OUTCOMES),regimes=np.asarray(REGIMES),rules=np.asarray(RULES),
        complete_test=complete,sparse_indices=sparse,natural_mask_cal=mc,natural_mask_test=mt)
    print('Raw scores and all paired flags saved. Summarizing people, not synthetic copies.',flush=True)
    weights={};subsets={'all':np.ones(nt,dtype=bool)}
    if any('complete' in str(name) for name in config.get('subsets',[])):
        assert complete.any(),'Requested complete subset is empty'
        subsets['originally_complete']=complete
    for offset,(subset,selection) in enumerate(subsets.items()):
        n=int(selection.sum())
        weights[subset]=np.random.default_rng(config['bootstrap_seed']+offset).multinomial(n,np.full(n,1/n),size=config['bootstrap_repeats'])
    interval_cache={}
    def interval(values,subset,signed=False):
        v=np.asarray(values,dtype=float);key=(subset,signed,v.tobytes())
        if key not in interval_cache:interval_cache[key]=bootstrap_interval(v,weights[subset],signed)
        return interval_cache[key]
    summaries=[];participant_frames=[];metric_cache={};mechanistic=[];retention=[]
    groups=scenarios.groupby(['mechanism','removed_channels'],sort=False)
    for (mechanism,removed),g in groups:
        indexes=g.scenario_index.to_numpy(dtype=int)
        baseline_indexes=scenarios.query('mechanism == @mechanism and removed_channels == 0').scenario_index.to_numpy(dtype=int)
        assert len(indexes)==len(baseline_indexes)
        assessed=(masks_t[indexes].sum(axis=2)>=config['min_observed_channels']).mean(axis=0)
        assert np.all((assessed==0)|(assessed==1))
        observed=masks_t[indexes].sum(axis=2).mean(axis=0)
        sparse_remaining=masks_t[indexes][:,:,sparse].sum(axis=2)
        any_target=(sparse_remaining>0).mean(axis=0)
        all_targets_lost=(sparse_remaining==0).mean(axis=0)
        for subset,selection in subsets.items():
            retention.append({'mechanism':mechanism,'removed_channels':removed,'subset':subset,'participant_n':int(selection.sum()),
                'mean_sparse_targets_observed':float(sparse_remaining[:,selection].mean()),
                'fraction_masks_no_sparse_targets':float(all_targets_lost[selection].mean()),
                'assessment_coverage':float(assessed[selection].mean())})
            pperson=(qzero[indexes,:,0]-qmarg[indexes,:,0]).mean(axis=0)
            fperson=np.divide(qzero[indexes,:,0]-qmarg[indexes,:,0],qzero[indexes,:,0],
                              out=np.zeros_like(qzero[indexes,:,0]),where=qzero[indexes,:,0]>0).mean(axis=0)
            mechanistic.append({'mechanism':mechanism,'removed_channels':removed,'subset':subset,
                'participant_n':int(selection.sum()),'mean_zero_fill_q':float(qzero[indexes][:,selection,0].mean()),
                'mean_marginal_q':float(qmarg[indexes][:,selection,0].mean()),
                'mean_conditional_mismatch_penalty':float(pperson[selection].mean()),
                'median_participant_mean_penalty':float(np.median(pperson[selection])),
                'mean_penalty_fraction_of_qzero':float(fperson[selection].mean()),
                'assessment_coverage':float(assessed[selection].mean())})
        for gi,regime in enumerate(REGIMES):
            for ri,rule in enumerate(RULES):
                for mi,method in enumerate(METHODS):
                    f=flags[indexes,gi,ri,:,:,mi];fb=flags[baseline_indexes,gi,ri,:,:,mi]
                    ref=f[:,:,0].mean(axis=0);diffuse=f[:,:,1:3].mean(axis=(0,2));sparse_detection=f[:,:,3:5].mean(axis=(0,2))
                    new=(f[:,:,0]&~fb[:,:,0]).mean(axis=0);lost=(~f[:,:,0]&fb[:,:,0]).mean(axis=0)
                    md={'reference':ref,'diffuse_detection':diffuse,'sparse_detection':sparse_detection,
                        'new_reference_alerts':new,'lost_reference_alerts':lost,'coverage':assessed}
                    key=(mechanism,int(removed),regime,rule,method);metric_cache[key]=md
                    frame=pd.DataFrame({'participant_id':ids,'originally_complete':complete,
                        'mechanism':mechanism,'removed_channels':removed,'replicates':len(indexes),
                        'regime':regime,'rule':rule,'method':method,'assessed':assessed,
                        'observed_channels':observed,'reference_alert_rate':ref,
                        'diffuse_detection':diffuse,'sparse_detection':sparse_detection,
                        'new_reference_alert_rate':new,'lost_reference_alert_rate':lost,
                        'mean_sparse_targets_observed':sparse_remaining.mean(axis=0),
                        'fraction_masks_no_sparse_targets':all_targets_lost})
                    participant_frames.append(frame)
                    for subset,selection in subsets.items():
                        row={'mechanism':mechanism,'removed_channels':removed,'replicates':len(indexes),
                            'subset':subset,'participant_n':int(selection.sum()),'regime':regime,'rule':rule,'method':method,
                            'primary_removal_level':removed==config['primary_deleted_channels'],
                            'mean_observed_channels':float(observed[selection].mean()),
                            'fraction_masks_no_sparse_targets':float(all_targets_lost[selection].mean())}
                        for metric,v in md.items():
                            ci,kind=interval(v[selection],subset)
                            row.update({metric:float(v[selection].mean()),metric+'_ci95_low':ci[0],metric+'_ci95_high':ci[1],metric+'_interval':kind})
                        denominator=assessed[selection]
                        for metric,v in [('reference_given_assessed',ref),('diffuse_given_assessed',diffuse),('sparse_given_assessed',sparse_detection)]:
                            ci,kind=conditional_interval(v[selection],denominator,weights[subset])
                            row[metric]=float(v[selection].sum()/denominator.sum()) if denominator.sum()>0 else np.nan
                            row[metric+'_ci95_low'],row[metric+'_ci95_high']=ci
                            row[metric+'_interval']=kind
                        summaries.append(row)
    pd.DataFrame(summaries).to_csv(out/'summary.csv',index=False)
    pd.concat(participant_frames,ignore_index=True).to_csv(out/'participant_outcomes.csv.gz',index=False,compression='gzip')
    pd.DataFrame(mechanistic).to_csv(out/'mechanistic_summary.csv',index=False)
    pd.DataFrame(retention).to_csv(out/'sparse_target_retention.csv',index=False)
    contrasts=[]
    for mechanism in config['mechanisms']:
        for removed in config['deletions']:
            for regime in REGIMES:
                for rule in RULES:
                    base=metric_cache[(mechanism,int(removed),regime,rule,'zero_fill')]
                    for repair in ['marginal','dimension_adjusted']:
                        alt=metric_cache[(mechanism,int(removed),regime,rule,repair)]
                        values={'reference_reduction':base['reference']-alt['reference'],
                                'diffuse_detection_change_repair_minus_zero':alt['diffuse_detection']-base['diffuse_detection'],
                                'sparse_detection_change_repair_minus_zero':alt['sparse_detection']-base['sparse_detection'],
                                'new_alert_reduction':base['new_reference_alerts']-alt['new_reference_alerts']}
                        for subset,selection in subsets.items():
                            row={'mechanism':mechanism,'removed_channels':removed,'regime':regime,'rule':rule,
                                'repair':repair,'comparator':'zero_fill','subset':subset,'participant_n':int(selection.sum()),
                                'primary_removal_level':removed==config['primary_deleted_channels']}
                            for metric,v in values.items():
                                ci,kind=interval(v[selection],subset,signed=True)
                                row[metric]=float(v[selection].mean());row[metric+'_ci95_low'],row[metric+'_ci95_high']=ci
                                row[metric+'_interval']=kind
                            contrasts.append(row)
    pd.DataFrame(contrasts).to_csv(out/'repair_contrasts.csv',index=False)
    write_json(out/'score_verification.json',{'status':'PASS','algebra_audit':engine.audit,
        'nested_deletion_audit':monotonic,'method_count':4,'conditional_imputation_is_separate_method':False,
        'coverage_gate_same_for_all_methods':True,
        'rank_scope':'per declared method and mapping; no simultaneous selection claim',
        'frozen_erasure_scope':'Max/raw marginal pointwise flag inclusion transfers the original natural-population unconditional cap under pure erasure; dimension-adjusted/zero-filled scores have no such monotonicity guarantee.'})
    for name,expected in source_hashes.items():
        path={'fit':fit_path,'config':config_path,'run_repair.py':Path(__file__),'repair_core.py':Path(__file__).with_name('repair_core.py')}[name]
        assert digest(path)==expected,name
    if original:
        for rel,expected in config['original_source_sha256'].items():assert digest(original/rel)==expected,rel
    outputs={str(f.relative_to(out)):digest(f) for f in sorted(out.iterdir()) if f.is_file() and f.name!='completion.json'}
    completion={**start_record,'completed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'status':'PASS','runtime_seconds':time.time()-started,'scenario_count':len(scenarios),
        'summary_rows':len(summaries),'contrast_rows':len(contrasts),'input_hashes_unchanged':True,
        'bootstrap_independent_unit':'original participant; masks and signs averaged within person',
        'bootstrap_repeats':config['bootstrap_repeats'],'bootstrap_seed':config['bootstrap_seed'],
        'original_study_modified':False,'outputs_sha256':outputs,
        'runtime':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__}}
    write_json(out/'completion.json',completion)
    print(json.dumps(clean({'status':'PASS','out':str(out),'runtime_seconds':completion['runtime_seconds'],
        'scenario_count':len(scenarios),'summary_rows':len(summaries),'input_hashes_unchanged':True}),indent=2),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fit',required=True,type=Path);parser.add_argument('--config',required=True,type=Path)
    parser.add_argument('--out',required=True,type=Path);parser.add_argument('--original-study',type=Path)
    args=parser.parse_args()
    with threadpool_limits(limits=2):run(args.fit.resolve(),args.config.resolve(),args.out.resolve(),
                                        args.original_study.resolve() if args.original_study else None)


if __name__=='__main__':main()
