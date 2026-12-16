#!/usr/bin/env python3
"""Backward-compatibility shim forwarding to skills/repo-sync/scripts/docs_update.py."""

from __future__ import annotations

import importlib.util
import pathlib
import sys

_CANONICAL = pathlib.Path(__file__).resolve().parents[2] / "repo-sync" / "scripts" / "docs_update.py"
_SPEC = importlib.util.spec_from_file_location("_canonical_docs_update", str(_CANONICAL))
if _SPEC is None or _SPEC.loader is None:
    raise ImportError(f"Unable to load canonical docs_update.py from {_CANONICAL}")
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MOD
_SPEC.loader.exec_module(_MOD)

for _attr in dir(_MOD):
    if not _attr.startswith("__"):
        globals()[_attr] = getattr(_MOD, _attr)

if __name__ == "__main__":
    raise SystemExit(_MOD.main())
