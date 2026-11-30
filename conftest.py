"""Make the vendored packages importable when pytest runs from the repository root.

This repository is an umbrella: `effect-broker/effectbroker`, `proofgate/`, `gamai_guard/` and the rest sit next to
each other, each a top-level package. Running pytest from the root therefore needs those directories on
`sys.path`; without this, collection fails with `ModuleNotFoundError: No module named 'effectbroker'` — which is
how the broken collection in this repository was found (2026-11-30).
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
for child in ROOT.iterdir():
    if not child.is_dir() or child.name.startswith((".", "_")):
        continue
    if (child / "pyproject.toml").exists() or any(p.is_dir() and (p / "__init__.py").exists()
                                                  for p in child.iterdir()):
        path = str(child)
        if path not in sys.path:
            sys.path.insert(0, path)
