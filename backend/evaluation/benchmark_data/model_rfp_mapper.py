"""Suggests which drafted models fit which RFP from equipment type and title only."""

from collections.abc import Sequence
from typing import Final

EQUIPMENT_SEPARATOR: Final = ";"


class ModelRfpMapper:
    """A model is suggested for an RFP when the model's equipment type is one of the RFP's equipment types.

    Only the equipment type and the title from `inventory.csv` are used, never the RFP text; the
    title is shown so that the team can reject a suggestion. Supports QUA-3 case preparation.
    """

    def suggestions(
        self, inventory: Sequence[dict[str, str]], models: Sequence[dict[str, str]]
    ) -> list[tuple[str, str, str, str, str]]:
        """(rfp_id, rfp_title, model_id, model_name, matched equipment type), RFPs in inventory order."""
        rows = []
        for rfp in inventory:
            wanted = {part.strip().lower() for part in rfp["equipment_type"].split(EQUIPMENT_SEPARATOR)}
            for model in models:
                equipment_type = model["equipment_type"].lower()
                if equipment_type in wanted:
                    rows.append((rfp["rfp_id"], rfp["title"], model["model_id"], model["model_name"], equipment_type))
        return rows
