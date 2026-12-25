#!/usr/bin/env python3
"""Top-level launcher for FX-991EX Omni Studio (used directly and by PyInstaller)."""

from __future__ import annotations

import os
import sys

# Ensure src/ is importable when running directly from repository root
_ROOT = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(_ROOT, "src")
if os.path.isdir(_SRC) and _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from fx991ex.main import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
