#!/usr/bin/env python3
"""Memory-bounded HBN Release 10-only EEG extraction.
Implements the fixed 2026-11-12 HBN-MCWS-R10R11-v1 preprocessing contract.
Sequential one-raw-file-at-a-time access; no Release 11 URL or samples.
"""
import argparse, hashlib, json, os, re, time, traceback, urllib.request, gc
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import numpy as np
import pandas as pd
import mne
from scipy.signal.windows import hamming

BASE="https://data.nemar.org/on005515/v1.0.0/"
INDEX="https://zarr.nemar.org/on005515/zarr/index.json"
OUT=Path("hbn_r10_stream")
RES=OUT/"participants"
ATLAS_FILE=OUT/"atlas.json"
OPEN=re.compile(r"instructed_to\s*open\s*eyes|instructed_toOpenEyes",re.I)
CLOSE=re.compile(r"instructed_to\s*close\s*eyes|instructed_toCloseEyes",re.I)
MIN_CLEAN=3
P2P_UV=250.
WIN_SEC=2.
N_CH=128
def fetch(url, target=None, limit=250_000_000):
    req=urllib.request.Request(url,headers={"User-Agent":"HBN-R10-onefile-research/1.0"})
    for trial in range(3):
        try:
            with urllib.request.urlopen(req,timeout=120) as response:
                if target is None:
                    blob=response.read(limit+1)
                    if len(blob)>limit:raise RuntimeError("Metadata size exceeded")
                    return blob
                target=Path(target); target.parent.mkdir(parents=True,exist_ok=True)
                tmp=target.with_name(target.name+".part")
                total=0
                with tmp.open("wb") as f:
                    while True:
                        chunk=response.read(1024*1024)
                        if not chunk:break
                        total+=len(chunk)
                        if total>limit:raise RuntimeError("Recording exceeds per-file cap")
                        f.write(chunk)
                os.replace(tmp,target)
                return total
        except Exception:
            if target is not None:
                try:tmp.unlink(missing_ok=True)
                except Exception:pass
            if trial==2:raise
            time.sleep(1+trial)
def get_manifest():
    OUT.mkdir(parents=True,exist_ok=True);RES.mkdir(parents=True,exist_ok=True)
    raw=fetch(INDEX,limit=5_000_000)
    obj=json.loads(raw)
    rows=[s for s in obj["stores"] if "task-RestingState" in s["path"] and s["path"].endswith("_eeg.set")]
    ids={}
    for s in rows:
        part=s["path"].split("/")[0]
        if part.startswith("sub-"):ids.setdefault(part,s["path"])
    if len(ids)<300:raise RuntimeError("Expected hundreds of release-10 resting state subjects; not found")
    manifest={"dataset":"on005515","dataset_version":"v1.0.0",
       "index_sha256":hashlib.sha256(raw).hexdigest(),
       "n_recordings":len(ids),"subjects":dict(sorted(ids.items()))}
    target=OUT/"r10_manifest.json"
    if target.exists():
        old=json.loads(target.read_text())
        if old["subjects"]!=manifest["subjects"]:
            raise RuntimeError("R10 manifest changed; manual provenance review required")
    else:target.write_text(json.dumps(manifest,indent=2))
    return manifest
def atlas():
    mt=mne.channels.make_standard_montage("GSN-HydroCel-129")
    names=["E"+str(i) for i in range(1,129)]
    ch=mt.get_positions()["ch_pos"];xyz=np.asarray([ch[n] for n in names])
    xyz=xyz/np.linalg.norm(xyz,axis=1,keepdims=True)
    angles=np.arccos(np.clip(xyz@xyz.T,-1,1))
    edges=sorted((round(float(angles[i,j]),12),i,j) for i in range(128) for j in range(i+1,128))
    free=set(range(128)); pairs=[]
    for _,i,j in edges:
        if i in free and j in free:
            pairs.append((i,j));free.remove(i);free.remove(j)
            if not free:break
    assert len(pairs)==64 and not free
    return names,pairs
def marks_from_events(raw,evbytes):
    try:
        import io
        tsv=pd.read_csv(io.BytesIO(evbytes),sep="\t",dtype=str,keep_default_na=False)
        pairs=[]
        for _,d in tsv.iterrows():
            tx="|".join(str(d.get(c,"")) for c in ["trial_type","event_type","value","description","HED","hed","stim_type"])
            op=bool(OPEN.search(tx));cl=bool(CLOSE.search(tx))
            if op!=cl:
                pairs.append((round(float(d["onset"]),3),"open" if op else "closed"))
        if len(pairs)>1 and len({x[1] for x in pairs})==2:
            return sorted(set(pairs))
    except Exception:pass
    pairs=[]
    for t,v in zip(raw.annotations.onset,raw.annotations.description):
        op=bool(OPEN.search(str(v)));cl=bool(CLOSE.search(str(v)))
        if op!=cl:pairs.append((round(float(t),3),"open" if op else "closed"))
    return sorted(set(pairs))
def extract(raw,marks,names,pairs):
    mapping={str(n).strip().upper():i for i,n in enumerate(raw.ch_names)}
    ch_idx=[mapping.get(n.upper()) for n in names]
    selected=np.asarray([(ch_idx[i] is not None and ch_idx[j] is not None) for i,j in pairs],bool)
    active=np.flatnonzero(selected)
    sf=float(raw.info["sfreq"]);nper=int(round(sf*WIN_SEC))
    if sf/2<=13:raise ValueError("Insufficient sampling rate")
    f=np.fft.rfftfreq(nper,1/sf);band=(f>=8)&(f<=13)
    window=hamming(nper,sym=False)
    out={"open":[],"closed":[]}
    for mi,(t,label) in enumerate(marks):
        lo,hi=(5,19) if label=="open" else (15,29)
        start=t+lo;end=t+hi
        if mi+1<len(marks) and marks[mi+1][0]<end:continue
        if start<0 or end>raw.times[-1] or not len(active):continue
        unique=sorted({ch_idx[v] for k in active for v in pairs[k]})
        data=raw.get_data(picks=unique,start=int(round(start*sf)),stop=int(round(end*sf)))*1e6
        lut={ch:i for i,ch in enumerate(unique)}
        if data.shape[1]<7*nper:continue
        left=np.asarray([lut[ch_idx[pairs[k][0]]] for k in active])
        right=np.asarray([lut[ch_idx[pairs[k][1]]] for k in active])
        dif=(data[left]-data[right])[:,:7*nper].reshape(-1,7,nper)
        valid=np.isfinite(dif).all(axis=2)&(np.ptp(dif,axis=2)<=P2P_UV)
        # Mean subtract from each local pair, preserving source-independent calculations.
        centered=np.where(np.isfinite(dif),dif,0)-np.nanmean(dif,axis=2,keepdims=True)
        alpha=(np.abs(np.fft.rfft(centered*window[None,None,:],axis=2))**2)[:,:,band]
        logp=np.log10(np.maximum(np.mean(alpha,axis=2)/(sf*np.sum(window**2)),1e-16))
        logp[~valid]=np.nan
        epochs=np.full((7,len(pairs)),np.nan)
        epochs[:,active]=logp.T
        out[label].append(epochs)
    result={}
    for label in ["open","closed"]:
        obs=np.concatenate(out[label],axis=0) if out[label] else np.empty((0,len(pairs)))
        cnt=np.isfinite(obs).sum(axis=0)
        avg=[float(np.median(obs[np.isfinite(obs[:,j]),j])) if cnt[j]>=MIN_CLEAN else None for j in range(len(pairs))]
        result[label]=avg
        result[label+"_clean_epochs"]=list(map(int,cnt))
    return result
def process(subject,source_path,pairs,names,manifest):
    file_out=RES/(subject+".json")
    if file_out.exists():return "already_done",0
    started=time.monotonic()
    file_url=BASE+source_path
    rawfile=Path("r10_pilot_raw")/subject/"eeg"/Path(source_path).name
    cached=rawfile.exists()
    if not cached:
        rawfile=OUT/"tmp_raw"/(subject+"_task-RestingState_eeg.set")
    ev_url=BASE+source_path.replace("_eeg.set","_events.tsv")
    evbytes=fetch(ev_url,limit=10_000)
    nbytes=rawfile.stat().st_size if cached else fetch(file_url,target=rawfile,limit=600_000_000)
    try:
        raw=mne.io.read_raw_eeglab(rawfile,preload=False,verbose="ERROR")
        try:
            marks=marks_from_events(raw,evbytes)
            if len(marks)<2 or len(set(x[1] for x in marks))<2:raise ValueError("Missing EO/EC markers")
            feat=extract(raw,marks,names,pairs)
            v1=np.asarray([np.nan if a is None else a for a in feat["open"]])
            v2=np.asarray([np.nan if a is None else a for a in feat["closed"]])
            result={"subject":subject,"source_dataset":"on005515 v1.0.0","source_path":source_path,
                    "raw_size_bytes":int(nbytes),"event_sha256":hashlib.sha256(evbytes).hexdigest(),
                    "sampling_hz":float(raw.info["sfreq"]), "n_channels":len(raw.ch_names),
                    "n_state_marks":len(marks),"n_valid_open":int(np.isfinite(v1).sum()),
                    "n_valid_closed":int(np.isfinite(v2).sum()),
                    "n_valid_both":int((np.isfinite(v1)&np.isfinite(v2)).sum()),
                    "feature":feat, "elapsed_sec":round(time.monotonic()-started,2)}
        finally:
            raw.close()
        tmp=file_out.with_suffix(".part")
        tmp.write_text(json.dumps(result,allow_nan=False))
        os.replace(tmp,file_out)
        return "included" if result["n_valid_both"]>=4 else "insufficient",nbytes
    finally:
        if not cached:
            rawfile.unlink(missing_ok=True)
        gc.collect()
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--start",type=int,default=0)
    parser.add_argument("--limit",type=int,default=10)
    parser.add_argument("--max-errors",type=int,default=5)
    args=parser.parse_args()
    m=get_manifest();names,pairs=atlas()
    atlas_out={"electrode_names":names,"pair_indices":pairs,
               "method":"globally greedy disjoint nearest angular neighbors, GSN-HydroCel-129"}
    if ATLAS_FILE.exists():
        assert json.loads(ATLAS_FILE.read_text())==json.loads(json.dumps(atlas_out))
    else:ATLAS_FILE.write_text(json.dumps(atlas_out,indent=2))
    records=list(m["subjects"].items())[args.start:args.start+args.limit]
    summary=Counter();errors=[]
    for j,(subject,path) in enumerate(records,1):
        try:
            outcome,num_bytes=process(subject,path,pairs,names,m)
            summary[outcome]+=1
            print("R10",args.start+j,"/",len(m["subjects"]),subject,outcome,"source_MB",round(num_bytes/1e6,1),flush=True)
        except Exception as exc:
            summary["failed"]+=1
            errors.append({"subject":subject,"source_path":path,"error":repr(exc)})
            print("ERROR",subject,repr(exc),flush=True)
            if len(errors)>=args.max_errors:
                print("Too many errors; stopping without accessing Release 11.")
                break
    info={"phase":"R10 only; no independent external test attempted",
          "timestamp":datetime.now(timezone.utc).isoformat(),
          "requested_start":args.start,"requested_limit":args.limit,
          "subjects_total":len(m["subjects"]),
          "status":dict(summary),"errors":errors,
          "cumulative_saved":len(list(RES.glob("sub-*.json")))}
    (OUT/"last_batch.json").write_text(json.dumps(info,indent=2))
    print("BATCH_SUMMARY",json.dumps(info,sort_keys=True))
if __name__=="__main__":main()
