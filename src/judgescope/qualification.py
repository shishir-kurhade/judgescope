"""Statistical qualification of evaluators against human-labelled evidence."""

import hashlib
import json
import math
from collections import defaultdict
from collections.abc import Sequence

from .schemas import (
    EvidenceScope,
    Judgment,
    MetricResult,
    QualificationCase,
    QualificationPolicy,
    QualificationReport,
    QualificationStatus,
)


class QualificationError(ValueError):
    """Qualification inputs are inconsistent or incomplete."""


def _fingerprint(items: Sequence[object]) -> str:
    payload = json.dumps(
        [item.model_dump(mode="json") for item in items],  # type: ignore[attr-defined]
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def wilson_interval(
    successes: int, total: int, *, z: float = 1.959963984540054
) -> tuple[float, float]:
    """Return a 95% Wilson score interval for a binomial proportion."""
    if total <= 0:
        raise ValueError("Wilson interval requires at least one observation")
    proportion = successes / total
    denominator = 1 + z * z / total
    center = (proportion + z * z / (2 * total)) / denominator
    margin = (
        z
        * math.sqrt(proportion * (1 - proportion) / total + z * z / (4 * total * total))
        / denominator
    )
    return max(0.0, center - margin), min(1.0, center + margin)


def _metric(successes: int, total: int, threshold: float, *, minimum: bool) -> MetricResult:
    if total == 0:
        return MetricResult(
            value=None,
            numerator=successes,
            denominator=total,
            threshold=threshold,
            passed=None,
        )
    lower, upper = wilson_interval(successes, total)
    value = successes / total
    passed = value >= threshold if minimum else value <= threshold
    return MetricResult(
        value=value,
        numerator=successes,
        denominator=total,
        lower_bound=lower,
        upper_bound=upper,
        threshold=threshold,
        passed=passed,
    )


def qualify(
    cases: Sequence[QualificationCase],
    judgments: Sequence[Judgment],
    policy: QualificationPolicy,
    *,
    agent_name: str,
    agent_version: str,
    model_name: str,
    model_version: str,
    graph_signature: str,
) -> QualificationReport:
    """Qualify exactly one evaluator for one purpose and evidence scope."""
    purpose_cases = [case for case in cases if case.purpose == policy.purpose]
    purpose_judgments = [judgment for judgment in judgments if judgment.purpose == policy.purpose]
    if not purpose_judgments:
        raise QualificationError(f"no judgments found for purpose {policy.purpose!r}")
    evaluator_identities = {
        (judgment.evaluator_name, judgment.evaluator_version) for judgment in purpose_judgments
    }
    if len(evaluator_identities) != 1:
        raise QualificationError("qualification requires exactly one evaluator name and version")
    evaluator_name, evaluator_version = next(iter(evaluator_identities))
    by_case = {case.case_id: case for case in purpose_cases}
    judgments_by_case = {judgment.case_id: judgment for judgment in purpose_judgments}
    unknown = set(judgments_by_case) - set(by_case)
    if unknown:
        raise QualificationError(f"judgments reference unknown cases: {sorted(unknown)!r}")
    matched = [
        (case, judgments_by_case[case.case_id])
        for case in purpose_cases
        if case.case_id in judgments_by_case
    ]

    findings: list[str] = []
    insufficient = False
    if len(matched) < policy.min_labeled_examples:
        insufficient = True
        findings.append(
            f"Only {len(matched)} labeled examples; policy requires {policy.min_labeled_examples}."
        )
    for required in policy.required_slices:
        slice_count = sum(case.slices.get(required.field) == required.value for case, _ in matched)
        if slice_count < required.min_examples:
            insufficient = True
            findings.append(
                f"Slice {required.field}={required.value} has {slice_count} examples; "
                f"policy requires {required.min_examples}."
            )

    correct = sum(case.human_label == judgment.label for case, judgment in matched)
    negative = [(case, judgment) for case, judgment in matched if not case.human_label]
    false_passes = sum(judgment.label for _, judgment in negative)
    groups: dict[str, list[bool]] = defaultdict(list)
    for case, judgment in matched:
        if case.perturbation_group:
            groups[case.perturbation_group].append(judgment.label)
    comparable_groups = [labels for labels in groups.values() if len(labels) >= 2]
    flipped_groups = sum(len(set(labels)) > 1 for labels in comparable_groups)

    metrics = {
        "agreement": _metric(correct, len(matched), policy.min_agreement, minimum=True),
        "false_pass_rate": _metric(
            false_passes, len(negative), policy.max_false_pass_rate, minimum=False
        ),
        "flip_rate": _metric(
            flipped_groups, len(comparable_groups), policy.max_flip_rate, minimum=False
        ),
    }
    scores = [judgment.score for _, judgment in matched if judgment.score is not None]
    metrics["mean_score"] = MetricResult(
        value=sum(scores) / len(scores) if scores else None,
        numerator=sum(scores),
        denominator=len(scores),
    )

    status = (
        QualificationStatus.INSUFFICIENT_EVIDENCE if insufficient else QualificationStatus.QUALIFIED
    )
    if not insufficient:
        violated = [name for name, metric in metrics.items() if metric.passed is False]
        if violated:
            status = QualificationStatus.NOT_QUALIFIED
            findings.append(f"Point-estimate thresholds failed: {', '.join(violated)}.")
        else:
            uncertain: list[str] = []
            agreement = metrics["agreement"]
            if agreement.lower_bound is not None and agreement.lower_bound < policy.min_agreement:
                uncertain.append("agreement")
            for name in ("false_pass_rate", "flip_rate"):
                metric = metrics[name]
                threshold = (
                    policy.max_false_pass_rate
                    if name == "false_pass_rate"
                    else policy.max_flip_rate
                )
                if metric.upper_bound is not None and metric.upper_bound > threshold:
                    uncertain.append(name)
            if uncertain:
                status = QualificationStatus.REVIEW
                findings.append(
                    "Point estimates pass, but confidence bounds remain inconclusive for: "
                    + ", ".join(uncertain)
                    + "."
                )
    if status == QualificationStatus.QUALIFIED:
        findings.append(
            f"Evaluator is qualified only for purpose {policy.purpose!r} in this scope."
        )

    scope = EvidenceScope(
        evaluator_name=evaluator_name,
        evaluator_version=evaluator_version,
        purpose=policy.purpose,
        dataset_fingerprint=_fingerprint(purpose_cases),
        agent_name=agent_name,
        agent_version=agent_version,
        model_name=model_name,
        model_version=model_version,
        graph_signature=graph_signature,
    )
    return QualificationReport(status=status, scope=scope, metrics=metrics, findings=findings)
