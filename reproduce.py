#!/usr/bin/env python3
"""Verify the frozen v1.0.0 release bundle and run its original reproduction code.

The first run downloads the pinned public release ZIP unless --archive supplies
an offline copy. Later runs verify and reuse the extracted bundle. Outputs are
written outside the immutable bundle, relative to this checkout by default.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
from release_bundle import BundleError, ensure_bundle, verify_bundle


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--suite", choices=["main", "omission", "mcws", "all"], default="main",
        help="main = paper's spectral/HBN results; omission and mcws are separate analyses",
    )
    parser.add_argument(
        "--output", type=Path,
        help="new output directory, relative to this checkout; default: reproduced/<UTC>_<suite>",
    )
    parser.add_argument(
        "--archive", type=Path,
        help="use a local, unmodified v1.0.0 ZIP instead of downloading (relative to the current directory)",
    )
    args = parser.parse_args()
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    chosen_output = args.output or Path("reproduced") / (stamp + "_" + args.suite)
    chosen_output = chosen_output.expanduser()
    output = (chosen_output if chosen_output.is_absolute() else ROOT / chosen_output).resolve()
    protected = [ROOT / name for name in (
        ".git", ".github", "historical", "paper", "extensions", "validation",
        "provenance", "scripts", "docs", "LICENSES", "reproduction_bundle",
    )]
    if output == ROOT or any(output == path or path in output.parents for path in protected):
        parser.error("Choose a separate output folder; release inputs must not be overwritten.")
    if output.exists():
        parser.error(f"Output directory already exists; choose a new path: {output}")

    try:
        bundle = ensure_bundle(args.archive)
        print(f"Running the original v1.0.0 reproduction code; output: {output}", flush=True)
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        process = subprocess.run(
            [sys.executable, str(bundle / "reproduce.py"), "--suite", args.suite,
             "--output", str(output)],
            cwd=ROOT, env=env,
        )
        # Check the full inventory again, including the separately pinned manifest.
        verify_bundle(bundle)
        return process.returncode
    except (BundleError, OSError) as error:
        print(f"Release bundle error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
