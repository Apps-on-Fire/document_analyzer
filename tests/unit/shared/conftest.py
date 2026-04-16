"""Shared test configuration — ensure nextlex_shared is importable."""

import sys
from pathlib import Path

# Add packages/shared_py to sys.path so that ``import nextlex_shared`` works
# without requiring an editable install.
_SHARED_PY_DIR = Path(__file__).resolve().parents[3] / "packages" / "shared_py"
if str(_SHARED_PY_DIR) not in sys.path:
    sys.path.insert(0, str(_SHARED_PY_DIR))
