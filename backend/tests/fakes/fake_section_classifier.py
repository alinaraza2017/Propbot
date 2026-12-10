"""Test double of SectionClassifier."""

from collections.abc import Sequence

from app.ai.classification import Classification
from app.ai.split_section import SplitSection
from app.domain.section_category import SectionCategory


class FakeSectionClassifier:
    """Picks the category whose name appears in the heading; the default is presales.

    Stands in for facebook/bart-large-mnli, which is not loaded in tests.
    """

    def __init__(self, is_failing: bool = False) -> None:
        """Optionally fail every call, to test the Failed state."""
        self._is_failing = is_failing
        self.calls = 0
        self.load_count = 0

    def load(self) -> None:
        """Nothing to load; counts the preload at start-up."""
        self.load_count += 1

    def classify(self, sections: Sequence[SplitSection]) -> list[Classification]:
        """One classification per section."""
        self.calls += 1
        if self._is_failing:
            raise RuntimeError("model unavailable")
        return [Classification(self._category_of(section.heading), 0.9) for section in sections]

    @staticmethod
    def _category_of(heading: str) -> SectionCategory:
        lowered = heading.lower()
        return next((category for category in SectionCategory if category.value in lowered), SectionCategory.PRESALES)
