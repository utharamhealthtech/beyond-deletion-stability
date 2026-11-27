#!/usr/bin/env python3
"""Reproduce archived R11 evaluation and post-hoc three-deletion audit.

Uses existing prepared features and frozen parameters only. Archived R11
primary/secondary labels are preserved as historical evidence, not endorsed;
the original plan prioritized targeted-three-deletion robustness.
"""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from replay_hbn import compare, digest

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--targeted-script",type=Path)
    ap.add_argument("--expected-targeted",type=Path)
    args=ap.parse_args()
    source=args.source.resolve();out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    args.targeted_script=args.targeted_script or source.parent/"submission/checks/audit_hbn_targeted_endpoint.py"
    args.expected_targeted=args.expected_targeted or source.parent/"submission/evidence/R11_targeted_three_deletion_posthoc_audit.json"
    old=source/"hbn_r11_stream/independent_validation_results.json"
    expected=json.loads(old.read_text())
    before={str(p.relative_to(source)):digest(p) for p in source.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    start=time.monotonic()
    with tempfile.TemporaryDirectory(prefix="beyond_deletion_r11_") as temp:
        stage=Path(temp)/"input";shutil.copytree(source,stage,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
        with (out/"r11_stdout.log").open("w") as log:
            p=subprocess.run([sys.executable,str(stage/"r11_validate_frozen.py")],cwd=stage,stdout=log,stderr=subprocess.STDOUT)
        if p.returncode:
            raise RuntimeError(f"R11 evaluator exited {p.returncode}; see {out/'r11_stdout.log'}")
        result=stage/"hbn_r11_stream/independent_validation_results.json"
        actual=json.loads(result.read_text())
        validation=compare({k:v for k,v in expected.items() if k!="timestamp_utc"},{k:v for k,v in actual.items() if k!="timestamp_utc"})
        shutil.copyfile(result,out/"R11_original_evaluation.json")
        if validation["differences"]:
            raise AssertionError(validation["differences"][:3])
    spec=importlib.util.spec_from_file_location("archived_targeted_audit",args.targeted_script.resolve())
    audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    targeted=audit.audit(source)
    ref=json.loads(args.expected_targeted.read_text())
    selected_expected={"n":ref["n"],"random_count":ref["random_certified_count"],"certificate_count":ref["certificate_certified_count"],
        "percent_each":ref["percent_each"],"difference_pp":ref["difference_pp"],"ci95_pp":ref["ci95_pp"],
        "bootstrap_repeats":ref["bootstrap_repeats"],"bootstrap_seed":ref["bootstrap_seed"],
        "certificate_only":ref["certificate_only_count"],"random_only":ref["random_only_count"]}
    selected_actual={"n":targeted["n"],"random_count":targeted["methods"]["random"]["certified_count"],"certificate_count":targeted["methods"]["certificate"]["certified_count"],
        "percent_each":targeted["methods"]["random"]["certified_percent"],"difference_pp":targeted["difference_pp"],"ci95_pp":targeted["paired_bootstrap95_pp"],
        "bootstrap_repeats":targeted["bootstrap_repeats"],"bootstrap_seed":targeted["bootstrap_seed"],
        "certificate_only":targeted["certificate_only"],"random_only":targeted["random_only"]}
    target_validation=compare(selected_expected,selected_actual)
    if target_validation["differences"]:
        raise AssertionError(target_validation["differences"])
    if targeted["methods"]["random"]["certified_percent"]!=targeted["methods"]["certificate"]["certified_percent"]:
        raise AssertionError("Targeted percentages differ")
    (out/"R11_targeted_endpoint.json").write_text(json.dumps(targeted,indent=2)+"\n")
    after={str(p.relative_to(source)):digest(p) for p in source.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    if before!=after:
        raise AssertionError("Original source files changed")
    report={"status":"PASS","n":274,"fit_performed":False,"source_hashes_unchanged":True,"original_evaluation":validation,
            "targeted_endpoint":target_validation,"expected_original_sha256":digest(old),"targeted_script_sha256":digest(args.targeted_script),
            "expected_targeted_sha256":digest(args.expected_targeted),"elapsed_seconds":time.monotonic()-start,
            "plan_note":"Original targeted robustness endpoint was completed post hoc on already-seen R11 data; random-loss effects were secondary despite an archived label error."}
    (out/"r11_replay_audit.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main()

