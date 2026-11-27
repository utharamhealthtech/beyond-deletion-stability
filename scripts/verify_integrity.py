#!/usr/bin/env python3
"""Verify the release's file hashes without reading private or external state."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path


def verify(root: Path) -> dict:
    manifest = json.loads((root / "MANIFEST.sha256.json").read_text())
    failures = []
    for row in manifest["files"]:
        path = root / row["path"]
        if not path.is_file():
            failures.append({"path": row["path"], "reason": "missing"})
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != row["sha256"] or path.stat().st_size != row["size_bytes"]:
            failures.append({"path": row["path"], "reason": "hash or size differs"})
    result = {"status": "PASS" if not failures else "FAIL",
              "files_checked": len(manifest["files"]), "failures": failures,
              "scope": "byte integrity against this release manifest; not independent historical timestamp attestation"}
    if failures:
        raise AssertionError(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = ap.parse_args()
    print(json.dumps(verify(args.root.resolve()), indent=2))

