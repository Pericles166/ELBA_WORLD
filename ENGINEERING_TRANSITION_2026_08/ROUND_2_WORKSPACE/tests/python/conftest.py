"""Shared test path setup for the source-layout Round-2 repository."""

from __future__ import annotations

import sys
from pathlib import Path


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
TOOLS_ROOT = WORKSPACE_ROOT / "tools"

for entry in (WORKSPACE_ROOT / "src" / "python", TOOLS_ROOT):
    value = str(entry)
    if value not in sys.path:
        sys.path.insert(0, value)
