#!/usr/bin/env python3
"""Verify an already extracted frozen v1.0.0 bundle, without downloading anything.

The default root is reproduction_bundle/beyond-deletion-stability in this
checkout. Run reproduce.py first, optionally with --archive PATH for offline use.
Use --root PATH to verify another extraction of the exact original release.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from release_bundle import BUNDLE_ROOT, BundleError, verify_bundle


def verify(root: Path = BUNDLE_ROOT) -> dict:
    return verify_bundle(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=BUNDLE_ROOT,
                        help="extracted original release root; never the lightweight checkout root")
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.root.expanduser()), indent=2))
    except (BundleError, OSError) as error:
        parser.exit(1, f"Integrity verification failed: {error}\n")
