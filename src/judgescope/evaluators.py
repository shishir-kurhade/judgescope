"""Provider-neutral evaluator interfaces and adapters."""

from collections.abc import Callable
from typing import Protocol

from .schemas import ExecutionTrace, Judgment, QualificationCase


class Evaluator(Protocol):
    """A callable evaluator that can be qualified by JudgeScope."""

    name: str
    version: str
    purpose: str

    def evaluate(
        self, case: QualificationCase, trace: ExecutionTrace | None = None
    ) -> Judgment: ...


class CallableEvaluator:
    """Adapt a plain Python callable without coupling the core to a provider SDK."""

    def __init__(
        self,
        *,
        name: str,
        version: str,
        purpose: str,
        function: Callable[[QualificationCase, ExecutionTrace | None], tuple[bool, float, str]],
    ) -> None:
        self.name = name
        self.version = version
        self.purpose = purpose
        self._function = function

    def evaluate(self, case: QualificationCase, trace: ExecutionTrace | None = None) -> Judgment:
        label, score, explanation = self._function(case, trace)
        return Judgment(
            case_id=case.case_id,
            evaluator_name=self.name,
            evaluator_version=self.version,
            purpose=self.purpose,
            label=label,
            score=score,
            explanation=explanation,
        )
