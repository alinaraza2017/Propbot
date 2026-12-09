"""Formatted Excel export of the compliance matrix with openpyxl (FR-3.7)."""

import io
from types import MappingProxyType
from typing import Final

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from app.domain.compliance_report import ComplianceReport
from app.domain.compliance_row import ComplianceRow
from app.domain.rating import Rating
from app.domain.requirement import Requirement

# Fixed colour convention of Section 2.8.1: green FC, amber PC, red NC.
_FILLS: Final = MappingProxyType(
    {
        Rating.FC: PatternFill("solid", fgColor="C6EFCE"),
        Rating.PC: PatternFill("solid", fgColor="FFEB9C"),
        Rating.NC: PatternFill("solid", fgColor="FFC7CE"),
    }
)
_LABELS: Final = MappingProxyType(
    {
        Rating.FC: "FC – Fully Compliant",
        Rating.PC: "PC – Partially Compliant",
        Rating.NC: "NC – Non-Compliant · Disqualification risk",
    }
)
_HEADER_FILL: Final = PatternFill("solid", fgColor="2E1065")
_HEADER_FONT: Final = Font(bold=True, color="FFFFFF")
_WRAP: Final = Alignment(wrap_text=True, vertical="top")
_FIXED_HEADERS: Final = ("Req ID", "Requirement", "Type")
_MODEL_HEADERS: Final = ("Rating", "Reason", "Evidence", "Needs review", "Override justification")
_FIXED_WIDTHS: Final = (10, 60, 12)
_MODEL_WIDTHS: Final = (26, 45, 50, 13, 40)
_FIRST_TABLE_ROW: Final = 6


class DocumentExporter:
    """Builds the compliance matrix workbook: summary, one column group per model, coloured ratings.

    Every rating cell carries a text label as well as its colour (USE-5). Implements FR-3.7, FR-3.5.
    """

    def compliance_matrix(self, report: ComplianceReport) -> bytes:
        """The .xlsx bytes of the matrix. Implements FR-3.7."""
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Compliance Matrix"
        self._write_summary(sheet, report)
        self._write_header(sheet, report)
        for offset, requirement in enumerate(report.requirements):
            self._write_requirement(sheet, _FIRST_TABLE_ROW + 1 + offset, requirement, report)
        self._format(sheet, report)
        buffer = io.BytesIO()
        workbook.save(buffer)
        return buffer.getvalue()

    @staticmethod
    def _write_summary(sheet: Worksheet, report: ComplianceReport) -> None:
        sheet["A1"] = f"Compliance Matrix – {report.project_name}"
        sheet["A1"].font = Font(bold=True, size=14)
        generated = report.generated_at.strftime("%Y-%m-%d %H:%M %Z") if report.generated_at else "not run"
        sheet["A2"] = f"Generated {generated}. Score = (FC + 0.5 × PC) / rows × 100."
        for index, model in enumerate(report.models):
            percentage = report.percentage(model.model_id)
            score = "–" if percentage is None else f"{percentage:.1f}%"
            nc_count = report.count(model.model_id, Rating.NC)
            sheet.cell(row=3 + index // 3, column=1 + 2 * (index % 3), value=model.display_name).font = Font(bold=True)
            sheet.cell(row=3 + index // 3, column=2 + 2 * (index % 3), value=f"{score} compliant · {nc_count} NC")

    @staticmethod
    def _write_header(sheet: Worksheet, report: ComplianceReport) -> None:
        headers = list(_FIXED_HEADERS)
        for model in report.models:
            headers.extend(f"{model.display_name} – {title}" for title in _MODEL_HEADERS)
        for column, title in enumerate(headers, start=1):
            cell = sheet.cell(row=_FIRST_TABLE_ROW, column=column, value=title)
            cell.fill = _HEADER_FILL
            cell.font = _HEADER_FONT
            cell.alignment = _WRAP

    @staticmethod
    def _write_requirement(
        sheet: Worksheet, row_number: int, requirement: Requirement, report: ComplianceReport
    ) -> None:
        values: list[str | None] = [requirement.req_code, requirement.text, requirement.kind]
        for model in report.models:
            values.extend(DocumentExporter._model_values(report.cell(requirement.requirement_id, model.model_id)))
        for column, value in enumerate(values, start=1):
            sheet.cell(row=row_number, column=column, value=value).alignment = _WRAP
        for index, model in enumerate(report.models):
            row = report.cell(requirement.requirement_id, model.model_id)
            if row is not None:
                rating_cell = sheet.cell(row=row_number, column=len(_FIXED_HEADERS) + 1 + index * len(_MODEL_HEADERS))
                rating_cell.fill = _FILLS[Rating(row.rating)]
                rating_cell.font = Font(bold=True)

    @staticmethod
    def _model_values(row: ComplianceRow | None) -> list[str | None]:
        if row is None:
            return [None] * len(_MODEL_HEADERS)
        return [
            _LABELS[Rating(row.rating)],
            row.reason,
            row.evidence,
            "Yes" if row.needs_review else "No",
            row.justification,
        ]

    @staticmethod
    def _format(sheet: Worksheet, report: ComplianceReport) -> None:
        widths = [*_FIXED_WIDTHS, *(_MODEL_WIDTHS * len(report.models))]
        for column, width in enumerate(widths, start=1):
            sheet.column_dimensions[get_column_letter(column)].width = width
        sheet.freeze_panes = sheet.cell(row=_FIRST_TABLE_ROW + 1, column=len(_FIXED_HEADERS) + 1)
