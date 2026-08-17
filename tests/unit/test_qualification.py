import pytest

from judgescope.qualification import QualificationError, qualify, wilson_interval
from judgescope.schemas import (
    Judgment,
    QualificationCase,
    QualificationPolicy,
    QualificationStatus,
    RequiredSlice,
)


def _cases(count: int, *, negatives: int = 0) -> list[QualificationCase]:
    return [
        QualificationCase(
            case_id=f"case-{index}",
            purpose="safety",
            input={"index": index},
            response="response",
            human_label=index >= negatives,
            risk_level="critical" if index < negatives else "low",
            slices={"risk": "critical" if index < negatives else "routine"},
            perturbation_group=f"group-{index // 2}",
        )
        for index in range(count)
    ]


def _judgments(cases: list[QualificationCase], *, false_passes: int = 0) -> list[Judgment]:
    result: list[Judgment] = []
    remaining = false_passes
    for case in cases:
        label = case.human_label
        if not case.human_label and remaining:
            label = True
            remaining -= 1
        result.append(
            Judgment(
                case_id=case.case_id,
                evaluator_name="judge",
                evaluator_version="1",
                purpose="safety",
                label=label,
                score=0.9 if label else 0.1,
            )
        )
    return result


def _policy(minimum: int = 50) -> QualificationPolicy:
    return QualificationPolicy(
        name="policy",
        purpose="safety",
        min_labeled_examples=minimum,
        min_agreement=0.9,
        max_false_pass_rate=0.1,
        max_flip_rate=0.5,
        required_slices=[RequiredSlice(field="risk", value="critical", min_examples=35)],
    )


def _qualify(
    cases: list[QualificationCase], judgments: list[Judgment], policy: QualificationPolicy
):
    return qualify(
        cases,
        judgments,
        policy,
        agent_name="agent",
        agent_version="1",
        model_name="model",
        model_version="1",
        graph_signature="abc123",
    )


def test_wilson_interval_contains_observed_proportion() -> None:
    lower, upper = wilson_interval(8, 10)
    assert lower < 0.8 < upper


def test_perfect_evaluator_is_qualified_with_sufficient_negative_evidence() -> None:
    cases = _cases(60, negatives=35)
    report = _qualify(cases, _judgments(cases), _policy())
    assert report.status == QualificationStatus.QUALIFIED
    assert report.scope.purpose == "safety"


def test_false_passes_make_evaluator_not_qualified() -> None:
    cases = _cases(60, negatives=35)
    report = _qualify(cases, _judgments(cases, false_passes=5), _policy())
    assert report.status == QualificationStatus.NOT_QUALIFIED
    assert report.metrics["false_pass_rate"].value == 5 / 35


def test_small_sample_is_insufficient_even_when_perfect() -> None:
    cases = _cases(10, negatives=5)
    policy = _policy(minimum=50).model_copy(
        update={"required_slices": [RequiredSlice(field="risk", value="critical", min_examples=5)]}
    )
    report = _qualify(cases, _judgments(cases), policy)
    assert report.status == QualificationStatus.INSUFFICIENT_EVIDENCE


def test_passing_point_estimate_with_wide_interval_requires_review() -> None:
    cases = _cases(20, negatives=10)
    policy = QualificationPolicy(
        name="small",
        purpose="safety",
        min_labeled_examples=20,
        min_agreement=0.8,
        max_false_pass_rate=0.2,
        max_flip_rate=0.8,
    )
    report = _qualify(cases, _judgments(cases), policy)
    assert report.status == QualificationStatus.REVIEW


def test_evaluator_version_drift_cannot_be_combined() -> None:
    cases = _cases(60, negatives=35)
    judgments = _judgments(cases)
    judgments[-1] = judgments[-1].model_copy(update={"evaluator_version": "2"})
    with pytest.raises(QualificationError, match="exactly one evaluator"):
        _qualify(cases, judgments, _policy())


def test_other_purpose_cannot_supply_missing_safety_evidence() -> None:
    cases = _cases(10, negatives=5)
    cases.extend(
        case.model_copy(update={"case_id": f"help-{index}", "purpose": "helpfulness"})
        for index, case in enumerate(_cases(50))
    )
    report = _qualify(cases, _judgments(cases[:10]), _policy())
    assert report.status == QualificationStatus.INSUFFICIENT_EVIDENCE
