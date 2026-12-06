# Decisions and deviations

Decisions D1–D15 were made by the team in the kickoff prompt; the rest were taken during
implementation. Items marked **needs team confirmation** fill a gap in the SRS/SDS.

## Kickoff decisions (D1–D15)

| ID | Decision | Where in code |
|---|---|---|
| D1 | Section splitting from PyMuPDF font size/bold and numbering patterns; python-docx heading styles; client heading patterns from `config/client_formats.json`, generic rules otherwise | `app/ai/section_splitter.py`, `app/ai/document_text_extractor.py` |
| D2 | Client format dictionary in `config/client_formats.json`, generic rules only; real PTCL/OGDCL/Zong/Telenor patterns are "Waiting for team data" | `app/ai/client_format_detector.py` |
| D3 | Zero-shot classification over the five labels with heading + first part of the text, batched; template and label wording configurable | `app/ai/section_classifier.py`, `config/section_labels.json` |
| D4 | Parsing as a FastAPI background task, status in `rfp_documents.parse_status`, stage 1 saved first, stage 2 as parallel LangGraph branches; jobs left `parsing` are marked `failed` on startup; no Celery/Redis | `app/services/rfp_parsing_service.py`, `app/ai/rfp_analysis_pipeline.py` |
| D5 | spaCy en_core_web_trf on technical sections plus an EntityRuler from `config/equipment_patterns.json` | `app/ai/entity_extractor.py` |
| D6 | Modal-verb sentences (shall, must, should, will, is required to) of technical and presales sections become proposed requirements REQ-001… unique per project | `app/ai/requirement_extractor.py` |
| D7 | Rule-based kind and constraint with patterns and `config/unit_table.json`; no LLM | `app/domain/constraint_parser.py`, `app/domain/unit_table.py` |
| D8 | FC/PC/NC exactly as the FR-3.3 rule; tolerance default 10 % (configurable); percentage (FC + 0.5 × PC) / rows × 100 | `app/domain/constraint.py`, `app/domain/compliance_matrix.py` |
| D9 | Descriptive matching: RecursiveCharacterTextSplitter passages, text-embedding-3-small, in-memory cosine top-k, cross-encoder rerank, sigmoid; ≥ 0.70 FC, ≥ 0.50 PC, else NC; < 0.50 or no passage sets needs_review | `app/services/evidence_matcher.py`, `app/domain/compliance_row.py` |
| D10 | Internal specification database = `proposed_models` loaded by an import command from CSV/JSON; datasheet parameters extracted rule-based and confirmed on W-13; unconfirmed specifications cannot be used | `app/services/specification_service.py`, `app/ai/datasheet_parameter_extractor.py` |
| D11 | Checklist with GPT-4o-mini and a Pydantic schema; mandatory/optional from the spaCy modal verb of the source sentence, LLM flag only without a modal; team from the section category mapping; chunked, merged, duplicates removed by normalised name | `app/services/checklist_service.py`, `app/ai/checklist_extractor.py` |
| D12 | Closing date from keyword patterns plus spaCy DATE/TIME entities parsed with python-dateutil; W-08 asks the engineer when nothing or several conflicting dates are found | `app/ai/closing_date_extractor.py` |
| D13 | Tokens in memory on the client; SMTP email, Mailpit locally; HTTPS through nginx with a self-signed certificate | `frontend/src/api/ApiClient.js`, `frontend/nginx/` |
| D14 | Owner role runs Alembic; the application connects as `propbot_app` with only INSERT and SELECT on `audit_logs` | `alembic/versions/0001_phase_1_tables.py`, `deploy/postgres/` |
| D15 | A CLI command creates the first Super Admin; no default password in code | `app/cli.py` (`create-super-admin`) |

## Implementation decisions

| ID | Decision | Reason | Status |
|---|---|---|---|
| I1 | Added `users.first_failed_login_at` (timestamptz, NULL). | Table 3.8 defines `failed_logins` as failures "in the current 15-minute window"; the window start must be stored to know when it expires (SEC-7). | needs team confirmation |
| I2 | Operational columns added beyond the data dictionary: `rfp_documents` (file_name, file_type, size_mb, file_path, page_count, client_format, delivery_scope, parse_error, closing_date_candidates, uploaded_by, uploaded_at, classified_at, extracted_at), `rfp_sections` (position, heading, text, confidence), `checklist_items` (document_name, responsible_team, is_custom, source_sentence, file_path, collected_by, collected_at), `proposed_models` (vendor, model_number, category, spec_source, datasheet_path, confirmed_by, confirmed_at), `compliance_matrices` (created_by, updated_at), `compliance_rows.overridden_at`, `matrix_models.position`, `ai_usage` (model, created_at), `projects` (name, telecom_client). | These are attributes of the Figure 3.23 classes (fileName, sizeMB, heading, documentName, vendor…) or needed for FR-1.7 timing, FR-1.9 conflicts, FR-3.6 and OPS-3 monthly sums; the ERD shows only key columns. | taken |
| I3 | Project status moves only along Figure 3.48 (active → submitted → won/lost). The guard "[submission package stored]" is not checked because Module 10 is outside Phase 1. | Figure 3.48. | needs team confirmation |
| I4 | Health endpoint returns 503 only when PostgreSQL is down; ChromaDB or OpenAI down gives `degraded` with 200. The compose health check runs `python -m app.cli healthcheck || kill 1` so the restart policy recovers an unhealthy API. | REL-5 says non-AI functions must stay available during an OpenAI outage; Docker Compose restarts only exited containers. | taken |
| I5 | Migrations run in a one-shot `migrate` service with the owner credentials; the API container receives only the `propbot_app` credentials. | D14 – keeps owner credentials out of the running API. | taken |
| I6 | The PyPI package `en-core-web-trf` (version 999.9.9) is a placeholder, so the image installs the model with `python -m spacy download en_core_web_trf` at build time. bart-large-mnli and the cross-encoder are downloaded into the `models` volume on first start. | Library availability. | taken |
| I7 | shadcn/ui components are written into `frontend/src/components/ui/` by hand in the shadcn (Tailwind v3) style, because the shadcn CLI registry was not reachable from the build environment. Same Radix primitives, same class names. | CLAUDE.md requires shadcn/ui on Tailwind v3. | taken |
| I8 | The QUA-1 confusion-matrix PNG is drawn with PyMuPDF (already in the stack) instead of adding matplotlib. | No new libraries (CLAUDE.md section 2). | taken |
| I9 | Super Admin actions without an organisation (sign-in, lock) are audited with `org_id` = the nil UUID `00000000-0000-0000-0000-000000000000`, because `audit_logs.org_id` is NOT NULL (Table 3.12) and the Super Admin has no organisation (Table 3.8). Creating a workspace is audited under the new organisation. | Data dictionary constraint. | needs team confirmation |
| I10 | Rate limits (SEC-8) are counted in the API process with a sliding one-minute window, keyed by client IP for sign-in, reset and activation, and by user ID for AI endpoints. The limit is configurable (`PROPBOT_AUTH_RATE_LIMIT_PER_MINUTE`, `PROPBOT_AI_RATE_LIMIT_PER_MINUTE`). | One API container (OPS-4); no Redis in the approved stack. With several API replicas the limit would apply per replica. | needs team confirmation |
| I11 | The Invite User modal (W-37) has a "Full name" field in addition to email and role. | `users.name` is NOT NULL (Table 3.8) and is shown in the user table and audit records (FR-15.2); the invitee cannot type it before activation. | needs team confirmation |
| I12 | No "Reactivate" action on W-36. Deactivation is final. | Figure 3.47 has no transition out of Deactivated; FR-13.5 describes deactivation only. The mockup button would add an unapproved rule. | needs team confirmation |
| I13 | W-34 shows organisation, initial admin, active users and created date; the "Status" column and "View" button of the mockup are left out. | No FR defines an organisation status or an organisation detail screen (FR-12.3 asks only for the list with active user count). | needs team confirmation |
| I14 | Email addresses are validated with `email-validator` (already in the stack through Pydantic `EmailStr`), which rejects reserved domains such as `.local` and `.test`. | Standard validation; real company domains are accepted. | taken |
| I15 | The audit CSV export (FR-15.5) is built in memory before it is returned, because the request's database session closes when the endpoint returns. | FastAPI 0.115 closes `yield` dependencies before a streamed body is sent. The log of one organisation is small enough. | taken |
| I16 | Signed link tokens (invitation, reset) are sent in the request body, not in the URL path, so they never appear in request logs (OPS-1: never log tokens). | CLAUDE.md section 4. | taken |
| I17 | Reloading the browser page signs the user out, because the access token is kept in memory only (D13). | D13. | taken |
