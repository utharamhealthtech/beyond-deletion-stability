#!/usr/bin/env python3
"""Run the unchanged alert-omission engine from its exact archived source subset.

Additional HBN release files may coexist in --source. Only files listed in the
original source_manifest.json are copied to an isolated working tree. The
manifest, scientific scripts, masks, models and thresholds are not modified.
"""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--extension",type=Path,help="Folder with analyze_omissions.py, verify_omissions.py and analysis_plan.json")
    args=ap.parse_args()
    source=args.source.resolve();output=args.output.resolve()
    extension=(args.extension or source.parent.parent/"extensions/alert_omission").resolve()
    if output==source or source in output.parents:
        raise ValueError("Output must be outside the archived input tree")
    output.mkdir(parents=True,exist_ok=True)
    manifest_path=source/"source_manifest.json"
    manifest=json.loads(manifest_path.read_text())
    entries=manifest["files"]
    expected={}
    for r in entries:
        rel=r["path"];p=(source/rel).resolve()
        if not p.is_relative_to(source) or rel in expected or not p.is_file():
            raise ValueError(f"Invalid or missing source-manifest path: {rel}")
        if p.stat().st_size!=r["size"] or digest(p)!=r["sha256"]:
            raise ValueError(f"Source checksum mismatch: {rel}")
        expected[rel]=r["sha256"]
    expected["source_manifest.json"]=digest(manifest_path)
    report={"status":"RUNNING","original_manifest_sha256":expected["source_manifest.json"],"staged_source_files":len(expected),
            "strategy":"Isolated exact manifest subset; extra original R10/R11 files remain outside the staged omission tree",
            "original_manifest_modified":False,"fit_performed":False,
            "scripts_sha256":{n:digest(extension/n) for n in ("analyze_omissions.py","verify_omissions.py","analysis_plan.json")},"steps":[]}
    started=time.monotonic()
    env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1","OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1"}
    try:
        with tempfile.TemporaryDirectory(prefix="beyond_deletion_omission_") as td:
            stage=Path(td)/"source";stage.mkdir()
            for rel in expected:
                destination=stage/rel;destination.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(source/rel,destination)
            commands=[
                ("main",[sys.executable,str(extension/"analyze_omissions.py"),"--source",str(stage),"--output",str(output/"main"),"--plan",str(extension/"analysis_plan.json")]),
                ("independent",[sys.executable,str(extension/"verify_omissions.py"),"--source",str(stage),"--main-counts",str(output/"main/counts_by_condition.csv"),"--output",str(output/"independent")])
            ]
            for label,command in commands:
                print(f"Running omission {label}",flush=True);begin=time.monotonic()
                with (output/f"{label}.log").open("w") as log:
                    proc=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,env=env)
                report["steps"].append({"name":label,"returncode":proc.returncode,"seconds":time.monotonic()-begin})
                if proc.returncode:
                    raise RuntimeError(f"Omission {label} failed; see {output/f'{label}.log'}")
            engine=json.loads((output/"main/audit.json").read_text())
            check=json.loads((output/"independent/independent_omission_verification.json").read_text())
            if engine["status"]!="passed" or check["status"]!="PASS" or not check["main_count_comparison"]["all_match"]:
                raise AssertionError("Engine or independent-verifier acceptance failed")
            for rel,sha in expected.items():
                if digest(source/rel)!=sha or digest(stage/rel)!=sha:
                    raise AssertionError(f"Source modified during calculation: {rel}")
            report.update(status="PASS",source_hashes_unchanged=True,condition_groups=engine["condition_rows"],state_mask_rows=engine["state_mask_rows"],
                          bootstrap_replicates=10000,independent_metric_cells=check["historical_metric_cells_checked"],
                          independent_integer_cells=check["main_count_comparison"]["integer_cells_checked"])
    except Exception as error:
        report.update(status="FAIL",error=str(error))
        raise
    finally:
        report["elapsed_seconds"]=time.monotonic()-started
        (output/"omission_replay_audit.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main()

