"""Zero-shot label wording (D3)."""

from dataclasses import dataclass

from app.domain.section_category import SectionCategory


@dataclass(frozen=True)
class SectionLabels:
    """Hypothesis template and the wording used for each of the five fixed categories. Implements FR-1.3."""

    hypothesis_template: str
    wording: dict[SectionCategory, str]
