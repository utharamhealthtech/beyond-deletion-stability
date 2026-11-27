#!/usr/bin/env python3
"""Replay the archived R8/R9 evaluators without changing frozen source.

The run is a reproduction of already-seen data, not a new independent test.
No fitting or new acquisition is executed. Requires numpy/pandas/scipy/mne.
"""
from __future__ import annotations
import argparse, datetime as dt, hashlib, json, math, platform, shutil, subprocess, sys, tempfile, time
from pathlib import Path

R9_SHA = "788da5347428c64c04cd68e064c7a2c790ca882cb4fd701523598035bea5e7af"
R8_SHA = "d4d01fe3c56ba2670d5b88ef592871d066c35d1203766489a3c370ad1791c83f"
RESULTS = {"r9": "R9_INDEPENDENT_EVALUATION_RESULTS.json", "r8": "EXTENSION_B_R8_INDEPENDENT_RESULTS.json"}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def compare(expected, actual, path="", stats=None):
    if stats is None:
        stats={"numerical_values":0,"other_values":0,"max_absolute_difference":0.0,"differences":[]}
    if isinstance(expected,dict) and isinstance(actual,dict):
        if set(expected)!=set(actual):
            stats["differences"].append({"path":path,"error":"key mismatch","expected":sorted(expected),"actual":sorted(actual)})
        for k in sorted(set(expected)&set(actual)):
            if k=="utc":
                continue
            compare(expected[k],actual[k],f"{path}/{k}",stats)
    elif isinstance(expected,list) and isinstance(actual,list):
        if len(expected)!=len(actual):
            stats["differences"].append({"path":path,"error":"length mismatch","expected":len(expected),"actual":len(actual)})
        for i,(e,a) in enumerate(zip(expected,actual)):
            compare(e,a,f"{path}/{i}",stats)
    elif isinstance(expected,(int,float)) and not isinstance(expected,bool) and isinstance(actual,(int,float)) and not isinstance(actual,bool):
        stats["numerical_values"]+=1
        if not math.isclose(expected,actual,rel_tol=1e-12,abs_tol=1e-12):
            stats["differences"].append({"path":path,"expected":expected,"actual":actual})
        if math.isfinite(expected) and math.isfinite(actual):
            stats["max_absolute_difference"]=max(stats["max_absolute_difference"],abs(expected-actual))
    else:
        stats["other_values"]+=1
        if expected!=actual:
            stats["differences"].append({"path":path,"expected":expected,"actual":actual})
    return stats

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source",type=Path,required=True,help="Original HBN tree containing hbn_study2 and hbn_r10_stream")
    ap.add_argument("--output",type=Path,required=True)
    args=ap.parse_args()
    source=args.source.resolve();output=args.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    import numpy, pandas, scipy, mne
    started=time.monotonic()
    audit={"kind":"reproduction_of_archived_frozen_evaluations","fit_performed":False,"source_modified":False,
           "started_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
           "runtime":{"python":platform.python_version(),"numpy":numpy.__version__,"pandas":pandas.__version__,"scipy":scipy.__version__,"mne":mne.__version__},
           "comparison":{"ignored_fields":["utc"],"relative_tolerance":1e-12,"absolute_tolerance":1e-12},"evaluations":{}}
    original_hashes={str(p.relative_to(source)):digest(p) for p in source.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    for cohort in ("r9","r8"):
        expected_path=source/"hbn_study2"/RESULTS[cohort]
        expected=json.loads(expected_path.read_text())
        with tempfile.TemporaryDirectory(prefix="beyond_deletion_replay_") as temp:
            stage=Path(temp)/"input"
            shutil.copytree(source,stage,ignore=shutil.ignore_patterns(*RESULTS.values(),"__pycache__","*.pyc"))
            protocol_adapter=None
            if cohort=="r8":
                correct=stage/"hbn_study2/EXTENSION_B_PROTOCOL_V2_PRE_FREEZE.md"
                alias=stage/"hbn_study2/EXTENSION_B_PROSPECTIVE_PROTOCOL_DRAFT.md"
                shutil.copyfile(correct,alias)
                protocol_adapter={"kind":"working-copy-only path alias","documented_original":"hbn_study2/EXTENSION_B_R8_EXECUTION_PATH_ADAPTER_AUDIT.json",
                                  "alias":str(alias.relative_to(stage)),"content_from":str(correct.relative_to(stage)),
                                  "sha256":digest(correct),"source_files_changed":False}
            script="evaluate_frozen_r9.py" if cohort=="r9" else "extension_b_evaluate_r8.py"
            arg="--study2-sha" if cohort=="r9" else "--extension-sha"
            sha=R9_SHA if cohort=="r9" else R8_SHA
            cmd=[sys.executable,str(stage/"hbn_study2"/script),arg,sha]
            print(f"Replaying {cohort.upper()} frozen evaluator",flush=True)
            start=time.monotonic()
            with (output/f"{cohort}_stdout.log").open("w") as log:
                proc=subprocess.run(cmd,cwd=stage,stdout=log,stderr=subprocess.STDOUT)
            if proc.returncode:
                raise RuntimeError(f"{cohort} evaluator exited {proc.returncode}; see {output/f'{cohort}_stdout.log'}")
            actual_path=stage/"hbn_study2"/RESULTS[cohort]
            actual=json.loads(actual_path.read_text())
            validation=compare(expected,actual)
            shutil.copyfile(actual_path,output/RESULTS[cohort])
            record={"status":"PASS" if not validation["differences"] else "FAIL",
                    "source_script_sha256":digest(source/"hbn_study2"/script),"expected_result_sha256":digest(expected_path),
                    "new_result_sha256":digest(actual_path),"elapsed_seconds":time.monotonic()-start,
                    "comparison":validation,"protocol_path_adapter":protocol_adapter}
            audit["evaluations"][cohort.upper()]=record
            (output/"replay_audit.json").write_text(json.dumps(audit,indent=2)+"\n")
            if validation["differences"]:
                raise AssertionError(f"{cohort} mismatch: {validation['differences'][:3]}")
            print(f"{cohort.upper()}: PASS; {validation['numerical_values']} numerical values checked; max difference {validation['max_absolute_difference']}",flush=True)
    after={str(p.relative_to(source)):digest(p) for p in source.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    if original_hashes!=after:
        raise AssertionError("Original source tree changed during reproduction")
    audit.update(status="PASS",source_file_count=len(original_hashes),source_hashes_unchanged=True,elapsed_seconds=time.monotonic()-started,finished_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    (output/"replay_audit.json").write_text(json.dumps(audit,indent=2)+"\n")

if __name__=="__main__":
    main()

