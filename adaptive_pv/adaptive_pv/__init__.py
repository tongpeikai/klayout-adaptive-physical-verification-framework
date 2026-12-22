"""KLayout Adaptive Physical Verification Framework.

The package requires the real ``klayout.db`` Python binding for layout I/O and
geometry.  No geometry mocks are used.
"""
__version__ = "0.1.0"

try:
    import klayout.db as db  # noqa: F401
    HAS_KLAYOUT = True
except ImportError:
    HAS_KLAYOUT = False

from .analyzer import HierarchicalAnalyzer
from .partition import AdaptivePartitioner
from .cache import GeometryCache
from .verify import Verifier
from .scheduler import ResourceScheduler
from .violations import Violation, deduplicate
from .metrics import Metrics
from .incremental import IncrementalVerifier, Change

__all__ = ["HierarchicalAnalyzer", "AdaptivePartitioner", "GeometryCache",
           "Verifier", "IncrementalVerifier", "Change", "ResourceScheduler",
           "Violation", "deduplicate", "Metrics"]
