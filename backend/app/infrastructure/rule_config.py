"""Loads the editable rule files of `backend/config/` (OPS-5, D1-D7, D12)."""

import json
from pathlib import Path
from typing import Any

from app.ai.checklist_rules import ChecklistRules
from app.ai.client_format import ClientFormat
from app.ai.closing_date_rules import ClosingDateRules
from app.ai.heading_rules import HeadingRules
from app.ai.scope_cues import ScopeCues
from app.ai.section_labels import SectionLabels
from app.domain.constraint_rules import ConstraintRules
from app.domain.entity_type import EntityType
from app.domain.section_category import SectionCategory
from app.domain.team import Team
from app.domain.unit_definition import UnitDefinition
from app.domain.unit_table import UnitTable


class RuleConfig:
    """Reads the JSON rule files into typed rule objects.

    The files hold data, not code, so the team can tune patterns and wording
    without changing the program (OPS-5). Keys starting with "_" are comments.
    Implements OPS-5 for FR-1.3-FR-1.6, FR-1.9, FR-1.10, FR-2.2, FR-2.3, FR-3.3.
    """

    def __init__(self, config_dir: Path) -> None:
        """Keep the directory of the rule files."""
        self._config_dir = config_dir

    def unit_table(self) -> UnitTable:
        """Units, aliases and default operators (D7)."""
        raw = self._read("unit_table.json")
        units = {
            symbol: UnitDefinition(symbol, unit["dimension"], float(unit["factor"]))
            for symbol, unit in raw["units"].items()
        }
        return UnitTable(units, raw["aliases"], raw["default_operators"])

    def constraint_rules(self) -> ConstraintRules:
        """Operator phrases, boolean cues and features of the constraint parser (D7)."""
        raw = self._read("constraint_rules.json")
        return ConstraintRules(
            raw["operator_phrases"],
            raw["boolean_cues"],
            raw["boolean_features"],
            raw["parameter_stopwords"],
            raw["max_parameter_words"],
        )

    def heading_rules(self) -> HeadingRules:
        """Generic heading rules of the section splitter (D1)."""
        raw = self._read("client_formats.json")["generic"]
        return HeadingRules(
            tuple(raw["heading_patterns"]),
            raw["max_heading_words"],
            raw["heading_font_ratio"],
            raw["max_numbered_depth"],
            raw["toc_leader_dots"],
            raw["min_title_word_ratio"],
            raw["min_section_chars"],
            raw["use_layout_headings"],
        )

    def client_formats(self) -> tuple[ClientFormat, ...]:
        """The supported client formats with their detection strings (FR-1.6, D2)."""
        clients = self._read("client_formats.json")["clients"]
        return tuple(
            ClientFormat(name, tuple(client["detection_strings"]), tuple(client["heading_patterns"]))
            for name, client in clients.items()
        )

    def section_labels(self) -> SectionLabels:
        """Hypothesis template and label wording of the zero-shot classifier (D3)."""
        raw = self._read("section_labels.json")
        wording = {SectionCategory(category): text for category, text in raw["labels"].items()}
        if set(wording) != set(SectionCategory):
            raise ValueError("section_labels.json must word exactly the five fixed categories (FR-1.3).")
        return SectionLabels(raw["hypothesis_template"], wording)

    def entity_patterns(self) -> dict[EntityType, tuple[str, ...]]:
        """EntityRuler phrases per entity type (D5)."""
        raw = self._read("equipment_patterns.json")
        return {EntityType[name]: tuple(phrases) for name, phrases in self._data(raw).items()}

    def scope_cues(self) -> dict[str, ScopeCues]:
        """Verbs and phrases per delivery scope (FR-1.5)."""
        raw = self._data(self._read("delivery_scope.json"))
        return {
            scope: ScopeCues(frozenset(verb.lower() for verb in cues["verbs"]), tuple(cues["phrases"]))
            for scope, cues in raw.items()
        }

    def closing_date_rules(self) -> ClosingDateRules:
        """Closing-date phrases and search window (D12)."""
        raw = self._read("closing_date_rules.json")
        return ClosingDateRules(tuple(raw["keywords"]), raw["window_chars"])

    def requirement_modal_phrases(self) -> tuple[str, ...]:
        """Modal phrases that make a sentence a requirement (D6)."""
        return tuple(self._read("requirement_rules.json")["modal_phrases"])

    def requirement_categories(self) -> frozenset[SectionCategory]:
        """Section categories searched for requirements (D6)."""
        return frozenset(SectionCategory(name) for name in self._read("requirement_rules.json")["categories"])

    def checklist_rules(self) -> ChecklistRules:
        """Team per section category and mandatory/optional modal verbs (D11, FR-2.2, FR-2.3)."""
        raw = self._read("checklist_rules.json")
        return ChecklistRules(
            {SectionCategory(category): Team(team) for category, team in raw["team_by_category"].items()},
            tuple(raw["mandatory_modals"]),
            tuple(raw["optional_modals"]),
        )

    def _read(self, file_name: str) -> dict[str, Any]:
        return json.loads((self._config_dir / file_name).read_text(encoding="utf-8"))

    @staticmethod
    def _data(raw: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in raw.items() if not key.startswith("_")}
