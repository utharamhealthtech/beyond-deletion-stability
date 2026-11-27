"""Verify bundled public sources, or restore missing files from pinned URLs.

Usage:
    python data_audit/restore_public_sources.py --verify-only
    python data_audit/restore_public_sources.py --download-missing

Existing files with a different hash are never silently overwritten. The
catalog contains source assets only; its contents are never imported/executed.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import argparse
import hashlib
import json
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def verify_or_restore(item, download_missing):
    relative = Path(item["path"])
    if relative.is_absolute() or ".." in relative.parts or relative.parts[:2] != ("data", "source"):
        raise ValueError("Source path is outside the intended directory")
    destination = ROOT / relative
    if destination.exists():
        blob = destination.read_bytes()
        acquisition = "verified existing"
    elif download_missing:
        headers = {"User-Agent": "AIMH-public-data-reproducibility"}
        if "byte_range_end_inclusive" in item:
            headers["Range"] = f"bytes=0-{item['byte_range_end_inclusive']}"
        request = urllib.request.Request(item["url"], headers=headers)
        with urllib.request.urlopen(request, timeout=45) as response:
            blob = response.read(item["bytes"] + 1)
        acquisition = "downloaded missing"
    else:
        raise FileNotFoundError(str(relative))
    if len(blob) != item["bytes"] or hashlib.sha256(blob).hexdigest() != item["sha256"]:
        raise ValueError(f"Source bytes/hash mismatch: {relative}")
    if not destination.exists():
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_name(destination.name + ".download")
        temporary.write_bytes(blob)
        temporary.replace(destination)
    return {"path": str(relative), "status": acquisition, "sha256": item["sha256"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--verify-only", action="store_true")
    choice.add_argument("--download-missing", action="store_true")
    args = parser.parse_args()
    catalog = json.loads((ROOT / "data_audit/restore_catalog.json").read_text())
    successful, failed = [], []
    with ThreadPoolExecutor(max_workers=6) as pool:
        tasks = {pool.submit(verify_or_restore, item, args.download_missing): item["path"] for item in catalog["files"]}
        for task in as_completed(tasks):
            path = tasks[task]
            try:
                successful.append(task.result())
            except Exception as error:
                failed.append({"path": path, "error": f"{type(error).__name__}: {error}"})
    result = {"mode": "download-missing" if args.download_missing else "verify-only",
              "verified_count": len(successful), "failed": failed,
              "files": sorted(successful, key=lambda item: item["path"])}
    (ROOT / "data_audit/source_restoration_validation.json").write_text(json.dumps(result, indent=2))
    print(f"Verified {len(successful)} public source assets; failures: {len(failed)}")
    if failed:
        for error in failed:
            print(error["path"], error["error"])
        raise SystemExit(1)


if __name__ == "__main__":
    main()
