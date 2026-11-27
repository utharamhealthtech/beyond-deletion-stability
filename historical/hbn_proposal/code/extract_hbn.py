#!/usr/bin/env python3
"""Extract preregistered reference-invariant bipolar-alpha features from HBN BIDS.

This deliberately does NOT interpolate, use average re-reference or re-fit ICA.
The spectral feature for every atlas edge is computed solely from the two
corresponding voltage traces and a fixed event window. The source reference
cancels under subtraction of channels sharing the same recording reference.
"""
from __future__ import annotations
import argparse,hashlib,json,re,traceback
from pathlib import Path
import numpy as np,pandas as pd
import mne
from scipy.signal.windows import hamming
from hbn_core import atlas,ROOT,CFG

CLOSE=re.compile(r'instructed_to\s*close\s*eyes|instructed_toCloseEyes',re.I)
OPEN=re.compile(r'instructed_to\s*open\s*eyes|instructed_toOpenEyes',re.I)

def event_marks(raw,events_file:Path|None):
    """Use explicit recorded instruction markers only, never infer from time alone."""
    out=[]
    if events_file and events_file.exists():
        df=pd.read_csv(events_file,sep='\t',dtype=str,keep_default_na=False)
        if 'onset' in df.columns:
            cols=[c for c in ['trial_type','event_type','value','description','HED','hed','stim_type'] if c in df.columns]
            for row in df.itertuples(index=False,name=None):
                d=dict(zip(df.columns,row)); txt='|'.join(str(d.get(c,'')) for c in cols)
                try:t=float(d['onset'])
                except Exception:continue
                c=bool(CLOSE.search(txt));o=bool(OPEN.search(txt))
                if c!=o:out.append((t,'closed' if c else 'open'))
    if len(out)<2:
        out=[]
        for onset,descr in zip(raw.annotations.onset,raw.annotations.description):
            s=str(descr);c=bool(CLOSE.search(s));o=bool(OPEN.search(s))
            if c!=o:out.append((float(onset),'closed' if c else 'open'))
    # Some HBN files duplicate event annotations in EEG and BIDS; deduplicate.
    return sorted(set((round(t,3),lab) for t,lab in out))


def pair_features(raw,marks,atlas_names,pairs,remove_sensors=()):
    """Calculate edge features from the retained raw electrodes (in V).

    DO NOT compute signal references from the available electrodes; doing so
    would invalidate the exact fixed-support deletion certificate.
    """
    banned=set(remove_sensors)
    mapping={str(n).strip().upper():i for i,n in enumerate(raw.ch_names)}
    ch_idx=[mapping.get(n.upper()) for n in atlas_names]
    sf=float(raw.info['sfreq']);nper=int(round(sf*CFG['epoch_seconds']))
    ny=float(np.round(sf/2,3))
    if ny<=CFG['alpha_hz'][1]:raise ValueError(f'Sampling rate too low ({sf}) for 8-13Hz')
    f=np.fft.rfftfreq(nper,1/sf);in_band=(f>=8)&(f<=13)
    if not np.any(in_band):raise ValueError('Insufficient band resolution')
    window=hamming(nper,sym=False).astype(float)
    valid_edges=np.array([(ch_idx[i] is not None and ch_idx[j] is not None and
                          atlas_names[i] not in banned and atlas_names[j] not in banned)
                          for i,j in pairs],dtype=bool)
    candidate_edges=np.flatnonzero(valid_edges)
    outputs={'open':[], 'closed':[]}
    # Construct epochs by explicit state instruction timestamps, with no inferred state.
    for idx,(t,label) in enumerate(marks):
        lo,hi=CFG['eyes_closed_epoch_window_after_instruction_seconds'] if label=='closed' else CFG['eyes_open_epoch_window_after_instruction_seconds']
        start=t+lo;end=t+hi
        if idx+1<len(marks) and marks[idx+1][0]<end:continue
        if start<0 or end>raw.times[-1]:continue
        if len(candidate_edges)==0:continue
        unique_ch=sorted(set(ch_idx[v] for k in candidate_edges for v in pairs[k]))
        vals=raw.get_data(picks=unique_ch,start=int(round(start*sf)),stop=int(round(end*sf))) * 1e6
        lut={val:i for i,val in enumerate(unique_ch)}
        if vals.shape[1]<7*nper:continue
        first=np.asarray([lut[ch_idx[pairs[k][0]]] for k in candidate_edges]);second=np.asarray([lut[ch_idx[pairs[k][1]]] for k in candidate_edges])
        dif=(vals[first]-vals[second])[:,:7*nper].reshape(-1,7,nper)
        # Edge-only QC: one electrode pair cannot change another's selection.
        q=np.isfinite(dif).all(axis=2)&(np.ptp(dif,axis=2)<=CFG['artifact_peak_to_peak_uv'])
        centered=np.where(np.isfinite(dif),dif,0)-np.nanmean(dif,axis=-1,keepdims=True)
        power=np.abs(np.fft.rfft(centered*window[None,None,:],axis=-1))**2
        alpha=np.mean(power[:,:,in_band],axis=-1)/(sf*np.sum(window**2))
        logpower=np.log10(np.maximum(alpha,1e-16))
        logpower[~q]=np.nan
        epoch_vals=np.full((7,len(pairs)),np.nan)
        epoch_vals[:,candidate_edges]=logpower.T
        outputs[label].append(epoch_vals)
    final={}
    for state in ('open','closed'):
        v=np.concatenate(outputs[state],axis=0) if outputs[state] else np.empty((0,len(pairs)))
        count=np.isfinite(v).sum(axis=0)
        with np.errstate(all='ignore'):
            # nanmedian warns for empty groups; use explicit per-edge slices.
            med=np.asarray([np.median(v[np.isfinite(v[:,j]),j]) if count[j]>=CFG['minimum_clean_epochs_per_condition'] else np.nan
                            for j in range(len(pairs))])
        final[state]=med
        final[f'{state}_valid_epoch_count']=count
    return final


def find_raw_records(root:Path):
    # Only BIDS raw sub- directories, never derivatives or sourcedata.
    for p in sorted(root.glob('sub-*/**/*task-RestingState*eeg.*')):
        if p.suffix.lower() not in ('.set','.bdf','.edf','.vhdr','.fif'):continue
        if any(k in p.parts for k in ['derivatives','sourcedata','stimuli']):continue
        yield p


def load_raw(p):
    if p.suffix=='.set':return mne.io.read_raw_eeglab(p,preload=False,verbose='ERROR')
    if p.suffix=='.bdf':return mne.io.read_raw_bdf(p,preload=False,verbose='ERROR')
    if p.suffix=='.edf':return mne.io.read_raw_edf(p,preload=False,verbose='ERROR')
    if p.suffix=='.vhdr':return mne.io.read_raw_brainvision(p,preload=False,verbose='ERROR')
    if p.suffix=='.fif':return mne.io.read_raw_fif(p,preload=False,verbose='ERROR')
    raise ValueError(f'Unsupported EEG extension {p.suffix}')


def extract(root:Path,out:Path,dataset:str):
    if dataset not in ('on005515','on005516'):raise ValueError('Only precommitted HBN releases allowed')
    if dataset=='on005516' and not (ROOT/'results'/'frozen_policies.json').exists():
        raise RuntimeError('R11 untouched test extraction locked until R10 policies are frozen')
    names,xyz,pairs=atlas()
    paths=list(find_raw_records(root))
    if not paths:raise FileNotFoundError(f'No task-RestingState EEG recordings found under {root}. Download task first.')
    records={};log=[]
    for i,p in enumerate(paths):
        participant=next((x for x in p.parts if x.startswith('sub-')),None)
        if participant in records:
            log.append({'subject':participant,'file':str(p),'status':'duplicate_task_record_skipped'})
            continue
        events=p.with_name(p.name.replace('_eeg'+p.suffix,'_events.tsv'))
        try:
            raw=load_raw(p)
            marks=event_marks(raw,events)
            if len(marks)<2 or not {'open','closed'}<=set(x[1] for x in marks):
                raise ValueError('No explicit open and close instruction labels; no time inference permitted')
            res=pair_features(raw,marks,names,pairs)
            vopen=res['open'];vclosed=res['closed']
            records[participant]=(vopen,vclosed)
            status='included' if (np.isfinite(vopen)&np.isfinite(vclosed)).sum()>=4 else 'incomplete_features'
            log.append({'subject':participant,'file':str(p),'status':status,'instruction_n':len(marks),
                        'valid_pair_open':int(np.isfinite(vopen).sum()),'valid_pair_closed':int(np.isfinite(vclosed).sum())})
            raw.close()
        except Exception as e:
            log.append({'subject':participant,'file':str(p),'status':'excluded','error':repr(e)})
        if (i+1)%25==0:print(f'Processed {i+1}/{len(paths)} recordings')
    keys=sorted(records)
    if not keys:raise RuntimeError('No readable participants; inspect extraction log / event markers')
    eo=np.vstack([records[k][0] for k in keys]);ec=np.vstack([records[k][1] for k in keys])
    out.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(out, ids=np.asarray(keys),eye_open=eo,eye_closed=ec,
                        pair_indices=np.asarray(pairs),dataset=np.asarray(dataset),atlas=np.asarray(names))
    pd.DataFrame(log).to_csv(out.with_suffix('.qc.csv'),index=False)
    print(json.dumps({'dataset':dataset,'records':len(keys),'raw_files':len(paths),'status': 'DERIVED_REAL_SIGNALS',
                      'paired_assessable':int(((np.isfinite(eo)&np.isfinite(ec)).sum(axis=1)>=4).sum()),
                      'output':str(out)},indent=2))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--data-root',type=Path,required=True);ap.add_argument('--dataset',choices=['on005515','on005516'],required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();extract(a.data_root,a.out,a.dataset)
