"""
Jurykit public package interface.
"""
from importlib.metadata import PackageNotFoundError, version as _version

try:
    __version__ = _version("jurykit")
except PackageNotFoundError:  # pragma: no cover - during editable installs before build metadata exists
    __version__ = "0.0.0"

__all__ = ["__version__"]
