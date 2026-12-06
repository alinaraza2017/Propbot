"""Structured-output schema of checklist extraction (FR-2.1, D11)."""

from pydantic import BaseModel, Field

from app.domain.team import Team


class ChecklistDocument(BaseModel):
    """One submission document the RFP asks for, as returned by GPT-4o-mini. Implements FR-2.1."""

    document_name: str = Field(description="Short name of the document to submit, e.g. 'Bid security'.")
    mandatory: bool = Field(description="True when the RFP requires the document, false when it is optional.")
    responsible_team: Team = Field(description="Team that usually prepares it: presales, sales or finance.")
    source_sentence: str = Field(description="The exact RFP sentence that asks for the document.")
    section_number: int = Field(description="The number n of the [§n] marker of the section with that sentence.")


class ChecklistExtraction(BaseModel):
    """All submission documents found in one chunk of RFP text. Implements FR-2.1."""

    documents: list[ChecklistDocument]
