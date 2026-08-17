"""JudgeScope: know what your evaluator can judge."""

from .schemas import (
    ContextDocument,
    EvaluationCase,
    EvidenceScope,
    ExecutionEvent,
    ExecutionTrace,
    ExpectedOutcome,
    Judgment,
    NormalizedResponse,
    QualificationCase,
    QualificationPolicy,
    QualificationReport,
    QualificationStatus,
    ToolCall,
    TraceEvent,
    TraceRecord,
)
from .traces import normalize_legacy_trace

__all__ = [
    "ContextDocument",
    "EvaluationCase",
    "EvidenceScope",
    "ExecutionEvent",
    "ExecutionTrace",
    "ExpectedOutcome",
    "Judgment",
    "NormalizedResponse",
    "QualificationCase",
    "QualificationPolicy",
    "QualificationReport",
    "QualificationStatus",
    "ToolCall",
    "TraceEvent",
    "TraceRecord",
    "normalize_legacy_trace",
]

__version__ = "0.1.0"
