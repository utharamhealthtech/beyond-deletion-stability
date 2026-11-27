#!/usr/bin/env python3
"""Study2 Extension B: HBN Release 8 raw-feature acquisition ONLY AFTER final extension freeze.
One recording at a time on default machine; no model fitting, thresholding or outcomes.
Restart-safe based on subject files and separately logged exclusions.
"""
import argparse,os,sys,json,hashlib,time,gc
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
import numpy as np
sys.path.insert(0,str(Path.cwd()))
import stream_extract_r10 as e
P=Path("hbn_study2")
RES=P/"r8_participants";ERR=P/"r8_failures";TMP=P/"r8_tmp_raw"
BASE="https://data.nemar.org/on005512/v1.0.0/"
R10=Path("hbn_r10_stream/FROZEN_BEFORE_RELEASE11.json")
R10_SHA="f610273575d2f866000402d5660756ee8467e648eb937997332f469aebe93b1a"
S2=P/"STUDY2_FROZEN_BEFORE_R9.json"
S2_SHA="788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af"
FREEZE=P/"EXTENSION_B_FROZEN_BEFORE_R8.json"
THIS=P/"extension_b_extract_r8.py"
def verify(expected):
    assert R10.exists() and hashlib.sha256(R10.read_bytes()).hexdigest()==R10_SHA
    assert S2.exists() and hashlib.sha256(S2.read_bytes()).hexdigest()==S2_SHA
    assert FREEZE.exists() and hashlib.sha256(FREEZE.read_bytes()).hexdigest()==expected
    f=json.loads(FREEZE.read_text())
    assert f["stage"]=="EXTENSION_B_FROZEN_BEFORE_ANY_R8_EEG"
    assert f["study1_sha256"]==R10_SHA and f["study2_sha256"]==S2_SHA
    assert f["r8_eeg_untouched_at_freeze"] is True and f["test_dataset"]=="on005512 v1.0.0 R8"
    assert hashlib.sha256(THIS.read_bytes()).hexdigest()==f["extractor_source_sha256"]
    return f
def process(subject,relpath,pairs,names,expected):
    out=RES/(subject+".json")
    if out.exists():
        obj=json.loads(out.read_text())
        assert obj["subject"]==subject and obj["source_dataset"]=="on005512 v1.0.0"
        assert obj["source_path"]==relpath and obj["extension_b_frozen_sha256"]==expected
        assert obj["study1_sha256"]==R10_SHA and obj["study2_sha256"]==S2_SHA
        return "already_done",0
    if (ERR/(subject+".json")).exists():
        return "prior_exclusion",0
    assert relpath.startswith(subject+"/eeg/") and relpath.endswith("_eeg.set")
    ev=e.fetch(BASE+relpath.replace("_eeg.set","_events.tsv"),limit=10000)
    rawpath=TMP/(subject+"_task-RestingState_eeg.set")
    raw=None;start=time.monotonic()
    try:
        nbytes=e.fetch(BASE+relpath,target=rawpath,limit=600_000_000)
        raw=e.mne.io.read_raw_eeglab(rawpath,preload=False,verbose="ERROR")
        marks=e.marks_from_events(raw,ev)
        if len(marks)<2 or len(set(m[1] for m in marks))<2:raise ValueError("Missing EO/EC markers")
        feat=e.extract(raw,marks,names,pairs)
        a=np.asarray([np.nan if x is None else x for x in feat["open"]])
        b=np.asarray([np.nan if x is None else x for x in feat["closed"]])
        d={
            "subject":subject,"source_dataset":"on005512 v1.0.0","source_path":relpath,
            "raw_size_bytes":int(nbytes),"event_sha256":hashlib.sha256(ev).hexdigest(),
            "sampling_hz":float(raw.info["sfreq"]),"n_channels":len(raw.ch_names),
            "n_state_marks":len(marks),"n_valid_open":int(np.isfinite(a).sum()),
            "n_valid_closed":int(np.isfinite(b).sum()),
            "n_valid_both":int((np.isfinite(a)&np.isfinite(b)).sum()),
            "feature":feat,"elapsed_sec":round(time.monotonic()-start,2),
            "extension_b_frozen_sha256":expected,"study1_sha256":R10_SHA,
            "study2_sha256":S2_SHA
        }
        tmp=out.with_suffix(".part")
        tmp.write_text(json.dumps(d,allow_nan=False))
        os.replace(tmp,out)
        return ("included" if d["n_valid_both"]>=4 else "insufficient"),nbytes
    finally:
        if raw is not None:raw.close()
        rawpath.unlink(missing_ok=True)
        gc.collect()
def checkpoint(expected,subjects,processed,summary,run_start,run_limit):
    d={"stage":"R8 Extension B acquisition AFTER final extension freeze",
        "timestamp_utc":datetime.now(timezone.utc).isoformat(),
        "extension_b_frozen_sha256":expected,"n_manifest":len(subjects),
        "run_start":run_start,"run_limit":run_limit,"run_processed":processed,
        "run_outcomes":dict(summary),
        "n_participants_saved":len(list(RES.glob("sub-*.json"))),
        "n_exclusion_records":len(list(ERR.glob("sub-*.json")))}
    d["n_accounted"]=d["n_participants_saved"]+d["n_exclusion_records"]
    path=P/"r8_last_batch.json";tmp=path.with_suffix(".part")
    tmp.write_text(json.dumps(d,indent=2));os.replace(tmp,path)
    print("R8_CHECKPOINT",json.dumps(d,sort_keys=True),flush=True)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--extension-sha",required=True)
    ap.add_argument("--start",type=int,default=0)
    ap.add_argument("--limit",type=int,default=30)
    args=ap.parse_args()
    frozen=verify(args.extension_sha)
    m=json.loads((P/"r8_holdout_manifest.json").read_text())
    assert m["stage"]=="R8_METADATA_ONLY_MANIFEST" and m["n_resting_subjects"]==223
    assert m["index_sha256"]==frozen["r8_index_sha256"]
    assert m["manifest_sha256"]==frozen["r8_manifest_sha256"]
    assert m["no_EEG_events_or_features_accessed"]
    assert len(m["subjects"])==223
    names,pairs=e.atlas()
    assert [list(x) for x in pairs]==json.loads(Path("hbn_r10_stream/atlas.json").read_text())["pair_indices"]
    RES.mkdir(parents=True,exist_ok=True);ERR.mkdir(parents=True,exist_ok=True);TMP.mkdir(parents=True,exist_ok=True)
    manifest=sorted(m["subjects"].items())
    assert args.start>=0 and args.limit>0
    entries=manifest[args.start:args.start+args.limit]
    if not entries:raise ValueError("Empty extraction range")
    seen=Counter()
    for i,(subject,relpath) in enumerate(entries,1):
        verify(args.extension_sha)
        try:
            outcome,nbytes=process(subject,relpath,pairs,names,args.extension_sha)
            seen[outcome]+=1
            print("R8",args.start+i,"/",len(manifest),subject,outcome,round(nbytes/1e6,1),"MB",flush=True)
        except Exception as exc:
            seen["failed"]+=1
            info={"subject":subject,"path":relpath,"error":repr(exc),
                "utc":datetime.now(timezone.utc).isoformat(),
                "extension_b_frozen_sha256":args.extension_sha}
            path=ERR/(subject+".json");tmp=path.with_suffix(".part")
            tmp.write_text(json.dumps(info,indent=2));os.replace(tmp,path)
            print("R8_EXCLUSION",subject,repr(exc),flush=True)
            if seen["failed"]>=20:
                checkpoint(args.extension_sha,manifest,i,seen,args.start,args.limit)
                raise RuntimeError("Many R8 acquisition failures; investigate systematic source issue")
        if i%10==0:checkpoint(args.extension_sha,manifest,i,seen,args.start,args.limit)
    checkpoint(args.extension_sha,manifest,len(entries),seen,args.start,args.limit)
    print("R8_BATCH_COMPLETE",dict(seen),flush=True)
if __name__=="__main__":main()
