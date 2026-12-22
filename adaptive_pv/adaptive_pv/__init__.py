"""KLayout Adaptive Physical Verification Framework.

The package requires the real ``klayout.db`` Python binding for layout I/O and
geometry.  No geometry mocks are used.
"""
__version__ = "1.1.0"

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
from .incremental import IncrementalVerifier, Change, LayoutEdit, apply_edits
from .dependency import HierarchyDependencies
from .engine import VerificationEngine
from .spatial import Rect, IndexedObject, SpatialIndex, DensityPartitioner
from .rules import Rule, RuleSet, NativeRuleEngine
from .attribution import Attribution, Sample, compare
from .analysis import LayoutAnalyzer, HierarchyReport, InstancePath
from .transactions import LayoutTransaction, EditJournal
from .graph import CellDAG
from .pipeline import PipelineConfig, ResourceLimits, ExecutionReport, PipelineState, Mode
from .results import ViolationSet, DifferentialReport
from .operations import GeometryKey, GeometrySnapshot, GeometrySnapshotBuilder, ChangeSet, EditPlanner, VersionLedger, diff_snapshots
from .diagnostics import TaskTrace, ResourceLedger, RegressionMonitor, CorrectnessGate
from .verification import VerificationOptions, VerificationResult, MultiLayerVerifier, ResultAccumulator
from .reporting import ReportBuilder, ReleaseAudit
from .runner import RunOptions, VerificationRunner
from .recovery import FailureKind, Failure, RecoveryManager
from .cost import Cost, CostModel
from .policies import FallbackReason, PolicyDecision, VerificationPolicy
from .config import CacheConfig, PartitionConfig, RuleConfig, FrameworkConfig, ConfigResolver
from .geometry import ShapeRecord, GeometryExtractor
from .models import TaskState, VerificationTask, TaskGraph, BudgetWindow
from .audit import AuditItem, LocalAudit

__all__ = ["HierarchicalAnalyzer", "AdaptivePartitioner", "GeometryCache",
           "Verifier", "IncrementalVerifier", "Change", "LayoutEdit", "apply_edits", "ResourceScheduler",
           "Violation", "deduplicate", "Metrics", "HierarchyDependencies", "VerificationEngine",
           "Rect", "IndexedObject", "SpatialIndex", "DensityPartitioner", "Rule", "RuleSet",
           "NativeRuleEngine", "Attribution", "Sample", "compare"]
__all__ += ["LayoutAnalyzer", "HierarchyReport", "InstancePath", "LayoutTransaction", "EditJournal", "CellDAG", "PipelineConfig", "ResourceLimits", "ExecutionReport", "PipelineState", "Mode", "ViolationSet", "DifferentialReport"]
__all__ += ["GeometryKey", "GeometrySnapshot", "GeometrySnapshotBuilder", "ChangeSet", "EditPlanner", "VersionLedger", "diff_snapshots", "TaskTrace", "ResourceLedger", "RegressionMonitor", "CorrectnessGate"]
__all__ += ["VerificationOptions", "VerificationResult", "MultiLayerVerifier", "ResultAccumulator", "ReportBuilder", "ReleaseAudit"]
__all__ += ["RunOptions", "VerificationRunner", "FailureKind", "Failure", "RecoveryManager"]
__all__ += ["Cost", "CostModel", "FallbackReason", "PolicyDecision", "VerificationPolicy"]
__all__ += ["CacheConfig", "PartitionConfig", "RuleConfig", "FrameworkConfig", "ConfigResolver", "ShapeRecord", "GeometryExtractor"]
__all__ += ["AuditItem", "LocalAudit"]
__all__ += ["TaskState", "VerificationTask", "TaskGraph", "BudgetWindow"]
