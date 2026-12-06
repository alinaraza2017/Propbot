"""Parsing state and summary of a project's RFP (W-06, W-08, W-10)."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.api.schemas.closing_date_candidate_response import ClosingDateCandidateResponse
from app.core.settings import Settings
from app.domain.parse_status import ParseStatus
from app.domain.rfp_document import RFPDocument


class RfpDocumentResponse(BaseModel):
    """File details, parse status with timing, client format, delivery scope and closing-date candidates.

    Implements FR-1.1, FR-1.5, FR-1.6, FR-1.7, FR-1.9, USE-4.
    """

    document_id: uuid.UUID
    project_id: uuid.UUID
    file_name: str
    file_type: str
    size_mb: float
    page_count: int | None
    parse_status: ParseStatus
    parse_error: str | None
    client_format: str | None
    is_client_format_recognised: bool
    delivery_scope: list[str]
    closing_date_candidates: list[ClosingDateCandidateResponse]
    uploaded_at: datetime
    classified_at: datetime | None
    extracted_at: datetime | None
    classified_target_seconds: int
    extracted_target_seconds: int
    time_zone: str

    @classmethod
    def of(cls, document: RFPDocument, settings: Settings) -> "RfpDocumentResponse":
        """Build the response with the FR-1.7 targets and the local time zone from the settings."""
        return cls(
            document_id=document.document_id,
            project_id=document.project_id,
            file_name=document.file_name,
            file_type=document.file_type,
            size_mb=float(document.size_mb),
            page_count=document.page_count,
            parse_status=ParseStatus(document.parse_status),
            parse_error=document.parse_error,
            client_format=document.client_format,
            is_client_format_recognised=document.is_client_format_recognised,
            delivery_scope=list(document.delivery_scope or []),
            closing_date_candidates=[
                ClosingDateCandidateResponse.model_validate(candidate)
                for candidate in document.closing_date_candidates or []
            ],
            uploaded_at=document.uploaded_at,
            classified_at=document.classified_at,
            extracted_at=document.extracted_at,
            classified_target_seconds=settings.classified_target_seconds,
            extracted_target_seconds=settings.extracted_target_seconds,
            time_zone=settings.local_timezone,
        )
