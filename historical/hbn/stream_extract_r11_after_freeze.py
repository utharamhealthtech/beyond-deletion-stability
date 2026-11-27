#!/usr/bin/env python3
"""Independent HBN R11 streaming extraction (on005516) AFTER irrevocable R10 freeze.
Calls exactly the unchanged R10 EO/EC extraction functions; no fit, model selection,
threshold calibration, or R10 alteration. Sequential one-recording-at-a-time on 2CPU/5GB.
"""
import os,sys,json,hashlib,time,gc,traceback
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
import numpy as np
import stream_extract_r10 as e
P=Path("hbn_r11_stream")
RES=P/"participants"
ERR=P/"failures"
TMP=P/"tmp_raw"
BASE="https://data.nemar.org/on005516/v1.0.0/"
FREEZE=Path("hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json")
FROZEN_SHA="f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a"
FIT_SHA="9991addf77880436c26031fe0cc460438c4d49e51c91722873853802c6109ed9"
EXTRACT_SHA="eaf18c8840934ce84a0530c28bb4a7a4238934f465fb4786fe4791430b97f8e5"
def verify_locked():
    assert FREEZE.exists() and hashlib.sha256(FREEZE.read_bytes()).hexdigest()==FROZEN_SHA
    f=json.loads(FREEZE.read_text())
    assert f["stage"]=="FROZEN BEFORE RELEASE 11"
    assert f["reference_protocol_id"]=="HBN-MCWS-R10R11-v1-2026-11-12"
    assert hashlib.sha256(Path("r10_fit_locked.py").read_bytes()).hexdigest()==FIT_SHA
    assert hashlib.sha256(Path("stream_extract_r10.py").read_bytes()).hexdigest()==EXTRACT_SHA
    return f
def validate_manifest(f):
    m=json.loads((P/"r11_manifest.json").read_text())
    assert m["dataset"]=="on005516" and m["freeze_sha256"]==FROZEN_SHA
    assert len(m["subjects"])==m["n_recordings"] and len(m["subjects"])>=40
    names,pairs=e.atlas()
    assert [list(x) for x in pairs]==f["atlas"]["pair_indices"]
    assert names==f["atlas"]["electrode_names"]
    assert not(set(m["subjects"]) & set(json.loads(Path("hbn_r10_stream/r10_manifest.json").read_text())["subjects"]))
    return m,names,pairs
def process(sub,path,names,pairs):
    out=RES/(sub+".json")
    if out.exists():
        d=json.loads(out.read_text())
        assert d["subject"]==sub and d["source_dataset"]=="on005516 v1.0.0"
        return "already_done",0
    start=time.monotonic()
    assert path.startswith(sub+"/eeg/") and path.endswith("_eeg.set")
    ev=e.fetch(BASE+path.replace("_eeg.set","_events.tsv"),limit=10000)
    rawpath=TMP/(sub+"_task-RestingState_eeg.set")
    raw=None
    try:
        rawsize=e.fetch(BASE+path,target=rawpath,limit=600_000_000)
        raw=e.mne.io.read_raw_eeglab(rawpath,preload=False,verbose="ERROR")
        marks=e.marks_from_events(raw,ev)
        if len(marks)<2 or len(set(x[1] for x in marks))<2:
            raise ValueError("Missing EO/EC markers")
        feat=e.extract(raw,marks,names,pairs)
        a=np.asarray([np.nan if x is None else x for x in feat["open"]])
        b=np.asarray([np.nan if x is None else x for x in feat["closed"]])
        d={"subject":sub,"source_dataset":"on005516 v1.0.0",
           "source_path":path,"raw_size_bytes":int(rawsize),
           "event_sha256":hashlib.sha256(ev).hexdigest(),
           "sampling_hz":float(raw.info["sfreq"]),
           "n_channels":len(raw.ch_names),"n_state_marks":len(marks),
           "n_valid_open":int(np.isfinite(a).sum()),
           "n_valid_closed":int(np.isfinite(b).sum()),
           "n_valid_both":int((np.isfinite(a)&np.isfinite(b)).sum()),
           "feature":feat,"elapsed_sec":round(time.monotonic()-start,2),
           "R10_frozen_model_sha256":FROZEN_SHA}
        tmp=out.with_suffix(".part")
        tmp.write_text(json.dumps(d,allow_nan=False))
        os.replace(tmp,out)
        (ERR/(sub+".json")).unlink(missing_ok=True)
        return ("included" if d["n_valid_both"]>=4 else "insufficient"),rawsize
    finally:
        if raw is not None:raw.close()
        rawpath.unlink(missing_ok=True)
        gc.collect()
def checkpoint(total,processed,summary):
    d={"stage":"R11 extraction ONLY after R10 model freeze; never fit on R11",
       "timestamp_utc":datetime.now(timezone.utc).isoformat(),"n_manifest":total,
       "n_processed_this_run":processed,
       "status_this_run":dict(summary),
       "n_saved":len(list(RES.glob("sub-*.json"))),
       "n_failure_records":len(list(ERR.glob("sub-*.json"))),
       "frozen_sha256":FROZEN_SHA}
    t=P/"last_batch.json"
    tmp=t.with_suffix(".part")
    tmp.write_text(json.dumps(d,indent=2))
    os.replace(tmp,t)
    print("R11_CHECKPOINT",json.dumps(d,sort_keys=True),flush=True)
def main():
    f=verify_locked()
    m,names,pairs=validate_manifest(f)
    RES.mkdir(parents=True,exist_ok=True);ERR.mkdir(parents=True,exist_ok=True);TMP.mkdir(parents=True,exist_ok=True)
    names_paths=list(m["subjects"].items())
    print("R11_START",len(names_paths),"R10_frozen_hash",FROZEN_SHA,flush=True)
    summary=Counter()
    for i,(sub,path) in enumerate(names_paths,1):
        try:
            verify_locked()
            outcome,size=process(sub,path,names,pairs)
            summary[outcome]+=1
            print("R11",i,"/",len(names_paths),sub,outcome,"source_MB",round(size/1e6,1),flush=True)
        except Exception as exc:
            summary["failed"]+=1
            err={"subject":sub,"path":path,"error":repr(exc),"when_utc":datetime.now(timezone.utc).isoformat()}
            (ERR/(sub+".json")).write_text(json.dumps(err,indent=2))
            print("R11_ERROR",i,sub,repr(exc),flush=True)
            if summary["failed"]>=40:
                checkpoint(len(names_paths),i,summary)
                raise RuntimeError("R11 extraction stopped after 40 failed records, investigate systematic cause")
        if i%10==0:checkpoint(len(names_paths),i,summary)
    checkpoint(len(names_paths),len(names_paths),summary)
    print("R11_COMPLETE",dict(summary),"saved",len(list(RES.glob("sub-*.json"))),flush=True)
if __name__=="__main__":main()
