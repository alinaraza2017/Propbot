"""Business rules of compliance rating (FR-3.3-FR-3.6, FR-3.9, FR-3.10; D7, D8)."""

import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.core.errors import ValidationFailedError
from app.domain.compliance_matrix import ComplianceMatrix
from app.domain.compliance_row import ComplianceRow
from app.domain.constraint import Constraint
from app.domain.constraint_parser import ConstraintParser
from app.domain.evidence_thresholds import EvidenceThresholds
from app.domain.rating import Rating
from app.domain.spec_source import SpecSource
from app.domain.specification import Specification
from app.infrastructure.rule_config import RuleConfig

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"
RULES = RuleConfig(CONFIG_DIR)
UNITS = RULES.unit_table()
TOLERANCE = 0.10
THRESHOLDS = EvidenceThresholds(fully_compliant=0.70, partially_compliant=0.50, needs_review=0.50)


def _spec(**parameters: tuple) -> Specification:
    """Specification with entries name=(value, unit[, is_optional])."""
    return Specification(
        SpecSource.DATABASE,
        {
            key: {
                "label": key.replace("_", " "),
                "value": entry[0],
                "unit": entry[1],
                "is_confirmed": True,
                "is_optional": len(entry) > 2 and entry[2],
            }
            for key, entry in parameters.items()
        },
    )


def _rate(text: str, specification: Specification) -> Rating:
    constraint = ConstraintParser(UNITS, RULES.constraint_rules()).parse(text)
    assert constraint is not None
    return constraint.evaluate(specification, UNITS, TOLERANCE).rating


def test_constraint_parser_reads_parameter_operator_value_and_unit_d7_fr_3_3() -> None:
    """FR-3.3 / D7: a numeric sentence becomes (parameter, operator, value, unit); prose stays descriptive."""
    parser = ConstraintParser(UNITS, RULES.constraint_rules())
    numeric = parser.parse("The switch shall provide a switching capacity of at least 480 Gbps.")
    assert (numeric.operator, numeric.value, numeric.unit) == (">=", 480.0, "Gbps")
    assert parser.parse("The switch shall support IPv6 dual stack.").is_boolean
    assert parser.parse("The vendor shall assign a named account manager.") is None


@pytest.mark.parametrize(
    ("value", "expected"),
    [(640, Rating.FC), (480, Rating.FC), (440, Rating.PC), (432, Rating.PC), (431, Rating.NC)],
)
def test_numeric_rating_uses_the_ten_percent_tolerance_fr_3_3(value: float, expected: Rating) -> None:
    """FR-3.3: FC when satisfied, PC when short by at most 10 %, NC beyond the tolerance."""
    assert _rate("Switching capacity of at least 480 Gbps.", _spec(switching_capacity=(value, "Gbps"))) is expected


def test_units_are_normalised_before_comparison_fr_3_3() -> None:
    """FR-3.3: 0.5 Tbps satisfies a requirement written in Gbps."""
    assert _rate("Switching capacity of at least 480 Gbps.", _spec(switching_capacity=(0.5, "Tbps"))) is Rating.FC


def test_upper_limits_are_rated_with_the_same_tolerance_fr_3_3() -> None:
    """FR-3.3: for a maximum, exceeding it by more than the tolerance is NC."""
    spec = _spec(power_consumption=(500, "W"))
    assert _rate("Power consumption shall not exceed 480 W.", spec) is Rating.PC
    assert _rate("Power consumption shall not exceed 400 W.", spec) is Rating.NC


def test_missing_parameter_is_non_compliant_fr_3_3() -> None:
    """FR-3.3: a parameter missing from the specification is NC with a reason."""
    constraint = Constraint(parameter="data_rate", operator=">=", value=480, unit="Gbps")
    outcome = constraint.evaluate(_spec(poe_budget=(740, "W")), UNITS, TOLERANCE)
    assert outcome.rating is Rating.NC
    assert "missing" in outcome.reason


def test_optional_module_or_licence_gives_partial_compliance_fr_3_3() -> None:
    """FR-3.3: met only through an optional module or licence -> PC."""
    assert _rate("Switching capacity of at least 480 Gbps.", _spec(switching_capacity=(640, "Gbps", True))) is Rating.PC
    assert _rate("The switch shall support IPv6.", _spec(ipv6=("Optional licence", None))) is Rating.PC


def test_boolean_requirements_fr_3_3() -> None:
    """FR-3.3: a boolean requirement is FC when supported and NC when not or when missing."""
    assert _rate("The switch shall support IPv6.", _spec(ipv6=("Yes", None))) is Rating.FC
    assert _rate("The switch shall support IPv6.", _spec(ipv6=("No", None))) is Rating.NC
    assert _rate("The switch shall support IPv6.", _spec(poe_budget=(740, "W"))) is Rating.NC


def test_percentage_formula_per_model_fr_3_4() -> None:
    """FR-3.4: (FC + 0.5 x PC) / rows x 100, separately per model."""
    first, second = uuid.uuid4(), uuid.uuid4()
    rows = [
        ComplianceRow(model_id=first, rating=Rating.FC),
        ComplianceRow(model_id=first, rating=Rating.PC),
        ComplianceRow(model_id=first, rating=Rating.NC),
        ComplianceRow(model_id=first, rating=Rating.FC),
        ComplianceRow(model_id=second, rating=Rating.NC),
    ]
    assert ComplianceMatrix.percentage(rows, first) == 62.5
    assert ComplianceMatrix.percentage(rows, second) == 0.0
    assert ComplianceMatrix.percentage(rows, uuid.uuid4()) is None


def test_nc_rows_carry_the_disqualification_risk_label_fr_3_5() -> None:
    """FR-3.5: only NC rows are disqualification risks."""
    assert ComplianceRow(rating=Rating.NC).is_disqualification_risk
    assert not ComplianceRow(rating=Rating.PC).is_disqualification_risk


def test_override_requires_a_justification_fr_3_6() -> None:
    """FR-3.6: an override without a justification note is refused; with one it is stored."""
    row = ComplianceRow(rating=Rating.NC.value, reason="r")
    user = uuid.uuid4()
    with pytest.raises(ValidationFailedError):
        row.override(Rating.PC, "   ", user, datetime.now(UTC))
    previous = row.override(Rating.PC, "Optional PSU module quoted.", user, datetime.now(UTC))
    assert (previous, row.rating, row.justification, row.overridden_by) == (
        "NC",
        "PC",
        "Optional PSU module quoted.",
        user,
    )


def test_override_survives_a_re_run_fr_3_6() -> None:
    """FR-3.6: a new row of the same requirement and model keeps the engineer's override."""
    earlier = ComplianceRow(rating=Rating.NC.value)
    earlier.override(Rating.FC, "Checked with the OEM.", uuid.uuid4(), datetime.now(UTC))
    fresh = ComplianceRow(rating=Rating.NC.value)
    fresh.keep_override(earlier)
    assert (fresh.rating, fresh.justification, fresh.is_overridden) == ("FC", "Checked with the OEM.", True)


@pytest.mark.parametrize(
    ("score", "rating", "needs_review"),
    [(0.91, Rating.FC, False), (0.70, Rating.FC, False), (0.55, Rating.PC, False), (0.49, Rating.NC, True)],
)
def test_descriptive_rating_and_review_flag_fr_3_9_fr_3_10(score: float, rating: Rating, needs_review: bool) -> None:
    """FR-3.9 / D9: >= 0.70 FC, >= 0.50 PC, else NC; FR-3.10: below 0.50 needs review; evidence is stored."""
    row = ComplianceRow()
    row.rate_by_evidence('Datasheet p.4 · "Full dual-stack support"', score, THRESHOLDS)
    assert (row.rating, row.needs_review) == (rating.value, needs_review)
    assert row.evidence.startswith("Datasheet p.4") and row.reason


def test_no_evidence_passage_is_flagged_for_review_fr_3_10() -> None:
    """FR-3.10: when no passage is found the row needs review."""
    row = ComplianceRow()
    row.rate_by_evidence(None, None, THRESHOLDS)
    assert (row.rating, row.needs_review, row.evidence) == ("NC", True, None)


def test_rule_rows_store_reason_and_evidence_fr_3_10() -> None:
    """FR-3.10: rule-based rows store a short reason and the parameter used as evidence."""
    row = ComplianceRow()
    constraint = Constraint(parameter="poe budget", operator=">=", value=740, unit="W")
    row.rate_by_rule(constraint, _spec(poe_budget=(715, "W")), UNITS, TOLERANCE)
    assert row.rating == "PC"
    assert "715 W" in row.reason and row.evidence == "Specification: poe budget = 715 W"


@pytest.mark.parametrize(
    ("text", "operator", "value", "parameter"),
    [
        (
            "Cooling Units having 300mm max width, with minimum cooling capacity of 25kW.",
            ">=",
            25.0,
            "cooling capacity",
        ),
        ("The maximum power draw of the unit shall be 500 W.", "<=", 500.0, "power draw unit"),
        ("The unit shall have a minimum throughput of 10 Gbps.", ">=", 10.0, "throughput"),
    ],
)
def test_operator_word_apart_from_the_value_is_used_d7_fr_3_3(text: str, operator: str, value: float, parameter: str):
    """FR-3.3: "minimum <name> of <value>" is a lower limit even where the unit defaults to an upper one."""
    constraint = ConstraintParser(UNITS, RULES.constraint_rules()).parse(text)
    assert (constraint.operator, constraint.value, constraint.parameter) == (operator, value, parameter)
