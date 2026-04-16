"""Root conftest for pytest.

Adds the shared package to sys.path so it's always importable.
"""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
_SHARED_PY = _ROOT / "packages" / "shared_py"

if str(_SHARED_PY) not in sys.path:
    sys.path.insert(0, str(_SHARED_PY))
