"""
Chuck — Give any agent or human the right context at the right time.

Quick start:
    import chuck

    c = chuck.init(".")
    c.context("src", ["src/**/*.py"])
    c.snapshot("src")
    print(c.digest("src"))
"""

from .core import Chuck, ChuckError, ContextNotFoundError, NoSnapshotError
from .snapshot import Snapshot, SnapshotDiff, FileDiff
from .context import ContextDef
from .tokens import count_tokens, is_tiktoken_available

__version__ = "1.0.0"
__all__ = [
    "init",
    "Chuck",
    "ChuckError",
    "ContextNotFoundError",
    "NoSnapshotError",
    "Snapshot",
    "SnapshotDiff",
    "FileDiff",
    "ContextDef",
    "count_tokens",
    "is_tiktoken_available",
    "__version__",
]


def init(path: str = ".") -> Chuck:
    """
    Initialize Chuck at the given path and return a Chuck instance.

    Creates a .chuck/ directory if it doesn't exist. Safe to call multiple
    times (idempotent).

    Args:
        path: Project root directory. Defaults to current directory.

    Returns:
        A Chuck instance ready to use.

    Example:
        c = chuck.init(".")
        c.context("src", ["src/**/*.py"])
    """
    return Chuck.init(path)
