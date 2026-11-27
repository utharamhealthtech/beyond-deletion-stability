#!/usr/bin/env python3
"""External R9 EEG extraction only AFTER Study-2 freeze.
No model fitting or evaluation; sequential raw one-recording-at-a-time on default 2CPU/5GB.
"""
import argparse,os,sys,json,hashlib,time,gc,traceback
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
import numpy as np
# Add project root when executing this script from its hbn_study2/ subdirectory.
sys.path.insert(0,str(Path.cwd()))
import stream_extract_r10 as e
P=Path("hbn_study2")
RES=P/"r9_participants";ERR=P/"r9_failures";TMP=P/"r9_tmp_raw"
BASE="https://data.nemar.org/on005514/v1.0.0/"
R10=Path("hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json")
R10_SHA="f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a"
FROZEN=P/"STUDY2_FROZEN_BEFORE_R9.json"
def verify(expected):
    assert R10.exists() and hashlib.sha256(R10.read_bytes()).hexdigest()==R10_SHA
    assert FROZEN.exists() and hashlib.sha256(FROZEN.read_bytes()).hexdigest()==expected
    f=json.loads(FROZEN.read_text())
    assert f["stage"]=="STUDY2_FROZEN_BEFORE_ANY_R9_SUBJECT_DATA"
    assert f["R9_subjects_still_untouched"] is True
    assert f["original_Study1_R10_SHA256"]==R10_SHA
    assert hashlib.sha256((P/"study2_crossfit_v02.py").read_bytes()).hexdigest()==f["study2_source_sha256"]
    assert f["test_dataset"]=="on005514 v1.0.0 R9"
    return f
def process(subject,relpath,pairs,names,expected):
    out=RES/(subject+".json")
    if out.exists():
        obj=json.loads(out.read_text())
        assert obj["subject"]==subject and obj["source_dataset"]=="on005514 v1.0.0"
        assert obj["study2_frozen_sha256"]==expected
        return "already_done",0
    if (ERR/(subject+".json")).exists():
        return "prior_exclusion",0
    assert relpath.startswith(subject+"/eeg/") and relpath.endswith("_eeg.set")
    ev=e.fetch(BASE+relpath.replace("_eeg.set","_events.tsv"),limit=10000)
    rawpath=TMP/(subject+"_task-RestingState_eeg.set")
    raw=None
    start=time.monotonic()
    try:
        nbytes=e.fetch(BASE+relpath,target=rawpath,limit=600_000_000)
        raw=e.mne.io.read_raw_eeglab(rawpath,preload=False,verbose="ERROR")
        marks=e.marks_from_events(raw,ev)
        if len(marks)<2 or len(set(m[1] for m in marks))<2:raise ValueError("Missing EO/EC markers")
        feat=e.extract(raw,marks,names,pairs)
        a=np.asarray([np.nan if x is None else x for x in feat["open"]])
        b=np.asarray([np.nan if x is None else x for x in feat["closed"]])
        d={"subject":subject,"source_dataset":"on005514 v1.0.0","source_path":relpath,
        "raw_size_bytes":int(nbytes),"event_sha256":hashlib.sha256(ev).hexdigest(),
        "sampling_hz":float(raw.info["sfreq"]),"n_channels":len(raw.ch_names),
        "n_state_marks":len(marks),"n_valid_open":int(np.isfinite(a).sum()),
        "n_valid_closed":int(np.isfinite(b).sum()),
        "n_valid_both":int((np.isfinite(a)&np.isfinite(b)).sum()),
        "feature":feat,"elapsed_sec":round(time.monotonic()-start,2),
        "study2_frozen_sha256":expected,
        "study1_original_r10_frozen_sha256":R10_SHA}
        tmp=out.with_suffix(".part")
        tmp.write_text(json.dumps(d,allow_nan=False))
        os.replace(tmp,out)
        return ("included" if d["n_valid_both"]>=4 else "insufficient"),nbytes
    finally:
        if raw is not None:raw.close()
        rawpath.unlink(missing_ok=True)
        gc.collect()
def checkpoint(expected,subjects,processed,summary,run_start,run_limit):
    d={"stage":"R9 independent acquisition, AFTER Study2 freeze",
    "timestamp_utc":datetime.now(timezone.utc).isoformat(),
    "study2_frozen_sha256":expected,"n_manifest":len(subjects),
    "run_start":run_start,"run_limit":run_limit,
    "run_processed":processed,"run_outcomes":dict(summary),
    "n_participants_saved":len(list(RES.glob("sub-*.json"))),
    "n_exclusion_records":len(list(ERR.glob("sub-*.json")))}
    d["n_accounted"]=d["n_participants_saved"]+d["n_exclusion_records"]
    path=P/"r9_last_batch.json";tmp=path.with_suffix(".part")
    tmp.write_text(json.dumps(d,indent=2));os.replace(tmp,path)
    print("R9_CHECKPOINT",json.dumps(d,sort_keys=True),flush=True)
def main():
    arg=argparse.ArgumentParser()
    arg.add_argument("--study2-sha",required=True)
    arg.add_argument("--start",type=int,default=0)
    arg.add_argument("--limit",type=int,default=269)
    args=arg.parse_args()
    frozen=verify(args.study2_sha)
    m=json.loads((P/"r9_holdout_manifest.json").read_text())
    assert m["study2_status"]["manifest_only"] and m["study2_status"]["n_resting_subjects"]==269
    assert m["study2_status"]["index_sha256"]==frozen["R9_holdout_metadata_index_sha256"]
    assert m["study2_status"]["subject_manifest_sha256"]==frozen["R9_holdout_manifest_sha256"]
    names,pairs=e.atlas()
    assert [list(x) for x in pairs]==json.loads((Path("hbn_r10_stream")/"atlas.json").read_text())["pair_indices"]
    RES.mkdir(parents=True,exist_ok=True);ERR.mkdir(parents=True,exist_ok=True);TMP.mkdir(parents=True,exist_ok=True)
    manifest=sorted(m["subjects"].items())
    entries=manifest[args.start:args.start+args.limit]
    if not entries:raise ValueError("Empty range")
    seen=Counter()
    for i,(subject,relpath) in enumerate(entries,1):
        verify(args.study2_sha)
        try:
            outcome,nbytes=process(subject,relpath,pairs,names,args.study2_sha)
            seen[outcome]+=1
            print("R9",args.start+i,"/",len(manifest),subject,outcome,round(nbytes/1e6,1),"MB",flush=True)
        except Exception as ex:
            seen["failed"]+=1
            info={"subject":subject,"path":relpath,"error":repr(ex),
                "utc":datetime.now(timezone.utc).isoformat(),"frozen_sha":args.study2_sha}
            (ERR/(subject+".json")).write_text(json.dumps(info,indent=2))
            print("R9_EXCLUSION",subject,repr(ex),flush=True)
            if seen["failed"]>=40:
                checkpoint(args.study2_sha,manifest,i,seen,args.start,args.limit)
                raise RuntimeError("Too many R9 failures; investigate systematic source issue")
        if i%10==0:checkpoint(args.study2_sha,manifest,i,seen,args.start,args.limit)
    checkpoint(args.study2_sha,manifest,len(entries),seen,args.start,args.limit)
    print("R9_BATCH_COMPLETE",dict(seen),flush=True)
if __name__=="__main__":main()
