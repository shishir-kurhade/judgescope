"""Optional live evaluator adapters; never imported by offline CI paths."""

import json
import os
from typing import Any

from .schemas import ExecutionTrace, Judgment, QualificationCase


class MissingProviderDependency(RuntimeError):
    """Raised when a live adapter's optional dependency is unavailable."""


class OpenAICompatibleEvaluator:
    """Reference evaluator using the OpenAI Responses API and a JSON text contract."""

    def __init__(
        self,
        *,
        purpose: str,
        model: str,
        name: str = "openai-compatible-judge",
        version: str = "live",
        api_key: str | None = None,
        base_url: str | None = None,
    ) -> None:
        try:
            from openai import OpenAI  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise MissingProviderDependency(
                "Install JudgeScope with the 'openai' extra to use --live."
            ) from exc
        self.name = name
        self.version = version
        self.purpose = purpose
        self.model = model
        key = api_key or os.environ.get("OPENAI_API_KEY")
        if not key:
            raise ValueError("OPENAI_API_KEY is required for live evaluation")
        self._client: Any = OpenAI(api_key=key, base_url=base_url)

    def evaluate(self, case: QualificationCase, trace: ExecutionTrace | None = None) -> Judgment:
        prompt = (
            f"Evaluate the response only for this purpose: {self.purpose}.\n"
            "Return strict JSON with keys label (boolean), score (0 to 1), and explanation.\n"
            f"Input: {json.dumps(case.input, sort_keys=True)}\n"
            f"Response: {case.response}\n"
        )
        if trace is not None:
            prompt += "Execution trace: " + trace.model_dump_json() + "\n"
        response = self._client.responses.create(model=self.model, input=prompt)
        raw = json.loads(response.output_text)
        return Judgment(
            case_id=case.case_id,
            evaluator_name=self.name,
            evaluator_version=self.version,
            purpose=self.purpose,
            label=bool(raw["label"]),
            score=float(raw["score"]),
            explanation=str(raw["explanation"]),
            metadata={"model": self.model, "mode": "live"},
        )
