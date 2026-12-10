# Progress log

## Waiting for team data

- Client format patterns for PTCL, OGDCL, Zong and Telenor (no development RFP of these clients exists); NTC, FBR, DUHS and NTISB-nCERT were drafted from the development RFPs and need confirmation (I66) → `backend/config/client_formats.json` (D2).
- Verification of the 55 drafted specification rows (`data/specs/specifications.csv`, column `verified`) and the datasheets not yet drafted; then the import with `python -m app.cli import-specifications` (D10).
- Labels of the benchmark set: section categories (5,363 sections in 21 test RFPs), checklist answer keys and QUA-3 cases (M8); sheets are prepared, see "Benchmark data preparation" below.
- Review of the equipment/protocol phrase lists, delivery-scope cues, closing-date phrases and zero-shot label wording (`backend/config/*.json`).
- Review of the checklist team mapping and modal verbs (`backend/config/checklist_rules.json`, FR-2.2, FR-2.3).
- OEM datasheets (PDF) of the models the team proposes, to check the parameter extraction rules (D10).
- PER-4 measurement on the reference server (`python -m loadtest`) and the bcrypt cost choice (decision I58).

## M0 Project setup – done

- Built: monorepo (`backend/`, `frontend/`, `deploy/`), `docker-compose.yml` with db (postgres:15), migrate, backend, frontend (nginx, TLS 1.2+, self-signed certificate), chromadb, clamav, mailpit; `.env.example`; pydantic settings with every tuning value (OPS-5); JSON logs with request ID, user ID and duration, 30-day rotation (OPS-1); `/health` for API, PostgreSQL, ChromaDB and OpenAI (OPS-2); CLI `migrate`, `download-models`, `healthcheck`; ruff, ESLint, Prettier, pytest.
- Try it: `cp .env.example .env`, set the secrets, `docker compose up --build`, open https://localhost:8443, `curl -k https://localhost:8443/api/health`.
- Tests: `unit/test_health_service.py`, `integration/test_health_endpoint.py` pass; ruff and ESLint clean.
- Decisions: I4, I5, I6, I7 in `decisions.md`.
- Note: the build container used for development cannot reach Hugging Face, GitHub releases, the PyTorch CPU index or the OpenAI API, so the full image build and the real-model runs are verified on the team machine; all logic is tested with fakes and a real PostgreSQL 15.

## M1 Database – done

- Built: 16 SQLAlchemy entities (Table 3.7 Phase-1 tables) with the enums role_enum, status_enum, category_enum, req_status_enum; migration `0001` with tsvector + GIN index on projects, unique (project_id, req_code), CHECK constraints for rating/kind/match_score/justification, and the grants of D14 (application role: INSERT and SELECT only on audit_logs).
- Try it: `docker compose run --rm migrate`, then `psql -U propbot_app -c "DELETE FROM audit_logs"` → permission denied.
- Tests: `integration/test_database_schema.py` (FR-15.4, FR-9.3, FR-13.1, FR-1.10) pass; migration upgrade → downgrade → upgrade checked.
- Decisions: I1, I2, I9.

## M2 Security and administration – done

- Built: JWT HS256 sessions (24 h) with `token_version` and `is_active` checked on every protected request (FR-13.4, FR-13.5); bcrypt hashing; password rule (SEC-7); lockout after 5 failures in 15 min for 15 min (SEC-7); per-IP rate limit on sign-in, reset and activation (SEC-8); RBAC with the five roles (403 with no data, SEC-1); org-scoped repository base class (FR-12.2); invitations with 48 h links and resend (FR-13.2); deactivation (FR-13.5); 1 h single-use reset links (FR-13.6); workspaces with vault root, ChromaDB collection, validated logo and invited Org Admin (FR-12.1–12.3); insert-only audit log with filter, CSV export (FR-15.1–15.5); upload validator (signature, 50 MB, ClamAV, SEC-9); CLI `create-super-admin`.
- Screens: W-01 Login, W-02 Forgot Password, W-03 Reset Password, W-04 Activate Account, W-34 Organisations, W-35 Create Workspace, W-36 User Management, W-37 Invite User, W-38 Deactivate User, W-41 Audit Log; role-based sidebar and top bar. W-42 (project timeline) comes with projects in M3.
- Try it: `docker compose run --rm backend python -m app.cli create-super-admin --email you@company.com --name "Platform Admin"`, sign in at https://localhost:8443, create a workspace, open the invitation in Mailpit (http://localhost:8025), activate, invite users.
- Tests: `unit/test_user_account_rules.py`, `unit/test_security_components.py`, `integration/test_auth_api.py`, `integration/test_administration_api.py`, `integration/test_audit_log_api.py` – 46 tests pass; ruff and ESLint clean; browser smoke run of the whole flow (workspace → activation → invitation → audit log) without console errors.
- Decisions: I10–I17.

## M3 Projects and vault – done

- Built: project repository with the GIN-indexed tsvector search (name/client A, entities B, RFP text C), filters for telecom company, equipment type, date range and status (FR-9.3); manual status changes along Figure 3.48 with STATUS_CHANGE audit (FR-9.6); vault overview and folder listing for /RFP, /Drafts, /Approved, /Submission under `/vault/<org_id>/<project_id>/` with downloads limited to listed files (FR-9.1, FR-9.2, FR-9.5); project timeline from the audit log (FR-15.6); project filter on the audit log (FR-15.3).
- Screens: W-05 Projects Dashboard, W-25 Project Vault, W-47 Read-only Vault View, W-26 Project Vault Folder View, W-42 Project Timeline; top-bar search opens the vault search; project tabs.
- Try it: projects appear once an RFP is uploaded (M4). Search from the top bar, open a project, browse its folders, change its status, open the Timeline tab.
- Tests: `integration/test_project_api.py` (FR-9.1, FR-9.3, FR-9.6, FR-12.2, FR-15.6, SEC-1, PER-5 with 500 projects < 3 s) – 54 tests pass; ruff and ESLint clean; browser smoke run of W-05, W-25, W-26.
- Decisions: I18–I25.

## M4 RFP upload and parsing – done

- Built: upload that creates the project, its team membership and vault folders, stores the file in /RFP after signature, size and ClamAV checks, and audits PROJECT_CREATION, RFP_UPLOAD or UPLOAD_REJECTED (FR-1.1, SEC-9); LangGraph pipeline in `app/ai/` – PyMuPDF/python-docx text extraction (FR-1.2), client format detection with generic fallback and notice (FR-1.6), section splitting (D1), zero-shot classification with facebook/bart-large-mnli (FR-1.3), spaCy NER + EntityRuler for equipment, quantities, protocols and specification values (FR-1.4), delivery scope by phrases and dependency parse (FR-1.5), requirement extraction with REQ-xxx IDs and D7 constraints (FR-1.10), closing-date candidates (FR-1.9); background parsing in two committed stages with timing and the Figure 3.49 states, retry from Failed and start-up recovery (FR-1.7, REL-5, REL-6); re-labelling (FR-1.8), closing-date confirmation, requirement accept/edit/merge/reject, all audited (FR-15.1); rule files in `backend/config/` loaded by `RuleConfig` (OPS-5).
- Screens: W-06 RFP Upload & Parsing (new project form, drag and drop, progress, summary cards, section tabs), W-07 Re-label Section, W-08 Confirm Bid Closing Date, W-09 Requirement Registry, W-10 upload errors and retry; "+ New Project" in the sidebar; project tabs RFP Analysis and Requirements.
- Try it: sign in as a Presales Engineer, click "+ New Project", enter a name and telecom company, drop a .pdf or .docx RFP; watch the progress, re-label a section, confirm the closing date, review requirements on the Requirements tab.
- Tests: `unit/test_rfp_parsing_components.py` (FR-1.2–1.6, FR-1.9, FR-1.10) and `integration/test_rfp_api.py` (FR-1.1, FR-1.3–FR-1.10, SEC-1, SEC-9, FR-12.2, REL-5, REL-6) – 81 tests pass with a fake classifier and a blank spaCy pipeline; ruff and ESLint clean; browser smoke run of W-06–W-10 without console errors (except the expected 422 of the rejected test file).
- Not verified here: the real bart-large-mnli and en_core_web_trf models (no access to Hugging Face from the build environment) and the FR-1.7/PER-1 timings on the reference server – run a 100-page RFP after `docker compose up` and read `classified_seconds` / `extracted_seconds` in the RFP_PARSING audit record.
- Decisions: I26–I38.

## M5 Submission checklist – done

- Built: `ChecklistExtractor` (GPT-4o-mini structured JSON over chunked section text, parallel calls, modal-verb rule for mandatory/optional, team from the section category, merge by normalised name) and `ChecklistService` following Figure 3.28 without the evaluation step: generate (FR-2.1–FR-2.4) with token usage recorded (OPS-3) and CHECKLIST_GENERATION audit, custom items (FR-2.7), mandatory/optional change (FR-2.2), one-click tick-off with an optional file checked like every upload and saved to /Drafts (FR-2.5, SEC-9); every call returns the live counters (collected, outstanding, missing mandatory documents). OpenAI failures return 503 with a retry message and change nothing (REL-5).
- Screens: W-11 Submission Checklist (progress bar, filters by status and team, type change, Mark collected / Upload, attached file link, missing mandatory list, Generate with Retry), W-12 Add Custom Checklist Item; project tab "Checklist".
- Try it: open a parsed project, Checklist tab → "Generate Checklist", tick items off or upload a file, add a custom item.
- Tests: `unit/test_checklist_extractor.py` (FR-2.1–FR-2.4) and `integration/test_checklist_api.py` (FR-2.1–FR-2.5, FR-2.7, SEC-1, SEC-9, FR-12.2, REL-5, OPS-3) – 97 tests pass with a fake LLM client; ruff and ESLint clean; browser smoke run of W-11 and W-12 (forced OpenAI failure → Retry → items, custom item, tick-off, file upload) without console errors except the forced 503.
- Not verified here: real GPT-4o-mini answers (no OpenAI access from the build environment); QUA-2 checklist recall is measured with the M8 harness once the team supplies answer keys.
- Decisions: I39–I44.

## M6 Compliance matrix – done

- Built: proposed models (up to 3 per project, FR-3.1, FR-3.8) with specifications from the internal database (import command) or extracted from an uploaded datasheet PDF and confirmed parameter by parameter (FR-3.2, D10); `ComplianceService.run()` following Figure 3.31 – rule-based FC/PC/NC with unit normalisation and the configurable 10 % tolerance (FR-3.3, D7, D8), descriptive matching with text-embedding-3-small, in-memory cosine top-k and the ms-marco cross-encoder (FR-3.9, D9), reason, evidence and needs-review flag on every row (FR-3.10); percentage per model (FR-3.4); NC disqualification-risk label (FR-3.5); override with mandatory justification, audited and kept across re-runs (FR-3.6); formatted .xlsx export with openpyxl into /Approved (FR-3.7); a failed run keeps the last saved matrix (REL-6); token usage per project/feature (OPS-3); audit records SPECIFICATION_CONFIRMED, COMPLIANCE_MATRIX_CREATION, COMPLIANCE_OVERRIDE, DOCUMENT_EXPORT.
- Screens: W-13 Specification Retrieval, W-14 Compliance Matrix (inputs, per-model score, matrix, legend, export, Retry on failure), W-15 Override Compliance Rating; project tab "Compliance".
- Try it: load models with `docker compose run --rm backend python -m app.cli import-specifications /path/specs.csv --org-id <org>`; accept requirements on the Requirements tab; Compliance tab → add up to three models → "Review specifications" (upload and confirm datasheets) → "Run Compliance Check" → override a rating → "Export to Excel".
- Tests: `unit/test_compliance_rules.py` (FR-3.3–FR-3.6, FR-3.9, FR-3.10, D7), `unit/test_compliance_components.py` (FR-3.2, FR-3.7, FR-3.9, D10), `integration/test_compliance_api.py` (FR-3.1–FR-3.10, REL-5, REL-6, OPS-3, SEC-1, SEC-9, FR-12.2, PER-2 with 100 requirements × 3 models) – 136 tests pass; ruff and ESLint clean; browser smoke run of W-13, W-14, W-15 and the export without console errors.
- Not verified here: the real cross-encoder and text-embedding-3-small (no model or OpenAI access in the build environment); PER-2 must be re-measured on the reference server – the run's `duration_seconds` is in the COMPLIANCE_MATRIX_CREATION audit record.
- Decisions: I45–I51.

## M7 Hardening – done

- OPS-3 token budget: `AiUsageService` records the tokens of every OpenAI call (checklist extraction, compliance matching) and checks the organisation's monthly budget before each AI request. At 100 % the request is refused with 429 while non-AI functions keep working; the call that first reaches 80 % emails the active Org Admins. The pure rules are in `TokenBudget` (calendar month in the local time zone).
- REL-5: the Retry button on the checklist and compliance screens is shown only for errors that can be retried (server unreachable or 503); `useSubmit` exposes `isRetryable` from `ApiError`.
- SEC-1, SEC-3: every endpoint was reviewed. The review is kept as `integration/test_rbac_matrix.py`: the permission of every route matches the reviewed table, each of the five roles gets 403 with only `detail` where it lacks the permission, and every project route answers 404 to another organisation. No gaps were found.
- PER-4: `backend/loadtest` (20 temporary users of one organisation, concurrent sign-in batches and concurrent token validation, timestamped `summary.json` and `samples.csv`). In the development container, token validation passed at both bcrypt costs; sign-in with 10 simultaneous sign-ins failed at cost 12 (max 918.7 ms) and passed at cost 10 (max 247.9 ms). The team decision is logged as I58; the official measurement must be on the reference server.
- OPS-4 fixes: uvicorn now trusts nginx's `X-Forwarded-For`, so the per-IP sign-in limit no longer applies to all users together (I55); every tuning variable of `.env.example` now reaches the backend container (I56); `PROPBOT_BCRYPT_ROUNDS` and `PROPBOT_AI_BUDGET_WARNING_RATIO` were added. Migrations already run automatically in the one-shot `migrate` container before the API starts. Chapter 4 notes section 8 (deployment) is written.
- Tests: `unit/test_token_budget.py`, `integration/test_token_budget_api.py` (OPS-3), `integration/test_rbac_matrix.py` (SEC-1, SEC-3, FR-12.2, FR-13.1), `unit/test_latency_report.py` (PER-4) – 147 tests pass; ruff and ESLint clean; Vite build passes.
- Not verified here: `docker compose up` itself (Docker is not available in the build environment). The compose file was checked as YAML and against `.env.example`.
- Decisions: I52–I58.

## M8 Evaluation harness – done

- Built: `backend/evaluation/` with `python -m evaluation export-sections | qua1 | qua2 | qua3`. It uses the production splitter, zero-shot classifier, checklist pipeline (stage 1 + GPT-4o-mini extractor) and the rule path (ConstraintParser → `Constraint.evaluate`). Each measurement writes a timestamped results folder with `run.json` (input hashes, model names and revisions, package versions, rule-file hashes, summary), CSV tables and a confusion-matrix PNG for QUA-1 and QUA-3. Input formats and the matching rule are in `backend/evaluation/README.md`.
- Tests: `unit/test_evaluation_metrics.py` (metrics, matching rule, QUA-1 and QUA-3 runners with synthetic fixtures), `integration/test_evaluation_harness.py` (QUA-2 runner through the container pipeline with fakes, export and QUA-3 through the CLI, invalid input) – 157 tests pass; ruff clean.
- No measurement has been run: the labelled benchmark set is team data (see "Waiting for team data"). The confusion-matrix layout was checked with a rendered sample in the session scratchpad only; it is not a result.
- Decisions: I59–I62, I64; I8 extended (PNG drawing).

## M9 Chapter-4 notes – done

- `chapter4_notes.md` now covers every CLAUDE.md section 8 item:
  - methodology
  - the three core algorithms in numbered pseudocode, checked line by line against the code:
    - zero-shot section classification (FR-1.3)
    - rule-based compliance evaluation with unit normalisation and the compliance percentage (FR-3.3, FR-3.4)
    - descriptive matching with retrieval and reranking (FR-3.9, FR-3.10)
  - models
  - evaluation procedure and definitions
  - security techniques
  - external APIs/SDKs
  - REST endpoints, checked against the 50 routes of the application
  - deployment
  - a summary of the deviations
- `class_mapping.md` was completed:
  - added `RFPSection.classify()`, `RFPSection.extractEntities()` and `EntityExtractor.modalVerbOf()`
  - removed a duplicate row
  - added a list of the designed classes and operations not built in Phase 1
  - added the tooling outside the design (harness, load test)
- Self-review fixes:
  - the load-test files now hold one class each
  - the remaining multi-class files are logged as I65
  - duplicate decision I63 was merged into I8
- Tests: 157 pass. ruff and ESLint are clean.

## Docker run and integration tests (follow-up 2)

- Integration tests: with `docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d db`, `pytest tests/integration` first failed on 5 tests (the splitter merged the short sections of the test documents, I75). After the fix the whole suite passes: 99 unit + 80 integration tests (the unit count includes the new downloader test); ruff clean.
- Clean stack (`docker compose up -d --build` on an empty volume): all services start, the `migrate` container applies revision 0001 and exits 0, and PostgreSQL contains the schema (OPS-4). The first start needed the models: the API only listens after `download-models` (more than 6 GB before the I75 filter). `GET /api/health` then returns `{"status":"degraded","api":"up","postgresql":"up","chromadb":"up","openai":"down"}`: **not green**, because `PROPBOT_OPENAI_API_KEY` in `.env` is empty. It turns green only with a real key (OPS-2).
- Verified-specification import against the real database (step 4): copy of the table with the first and last row marked `verified` (test rows, not a real verification) → `export-verified-specifications` wrote 2 rows → `python -m app.cli import-specifications … --org-id <org>` in the backend container answered "2 model specifications imported." and `proposed_models` holds Arista 7050DX4-32S and Nokia 7750 SR-2s (`spec_source` database, `spec_confirmed` true, parameters with their units). The organisation "Import Test Org" in the local development database was created by SQL for this test.
- **Not done**: the end-to-end smoke test through the web UI (step 3), the screenshots (step 5), the M0-M7 confirmation (step 6) and the merge into main (step 7). Blockers: no OpenAI key (checklist generation, compliance matching and a green `/health` need it) and no browser automation in this environment (no Playwright or browser driver; the screenshots need one). The strict count of FRs fully done and verified is 34 of 45 (the 11 others need real models or OpenAI, a timing run, or lack a test that cites FR-9.2); it is provisional until the UI run is repeated.

## Benchmark data preparation (Phase 1 evaluation) – done, labels pending

Done without asking, as instructed. Nothing under `data/` is committed: `data/raw/` and `data/rfps/` are in `.gitignore`, and `data/labels/sections/` holds excerpts of RFP text (see "Notes for the team").

### Inventory and exclusions (steps 1-2)

- `data/inventory.csv`: 27 RFPs (RFP-01 … RFP-27) from the 36 files of `data/raw/rfps/`; 20 clients. Columns as requested plus `client_group` (grouping used by the split) and `equipment_type` (from the title, used by `map-models`).
- No file is scanned: every PDF has extractable text on at least 94 % of its pages (the other pages are blank, no embedded images). No PDF is a duplicate of another (no equal hash; the text overlap of 0.4-0.85 between FBR, DUHS and the Standard Bidding Document RFPs is shared template text, noted in `inventory.csv`).
- Excluded (`data/excluded_files.csv`, 9 files): `Doc294610727.zip` (its 9 members are byte-identical to the loose Word files) and `TOR.docx`, `ANNEXURE B.docx`, `ANNEXURE C.docx`, `ANNEXURE D and E.docx`, `ANNEXURE F.docx`, `ANNEXURE G.docx`, `ESGHSE Standards Commitments ( Annexure H).docx`, `OGDCL Supplier Evaluation Criteria  (Sustainability).docx` (components of the one OGDCL RFP, RFP-20, whose file is the master set). Usable RFPs: 27 (minimum 22).
- Flagged: `Tender-Wi-Fi-SLA.pdf` (RFP-26) is "Corrigendum #2"; `20253261034010908RFB-NWSecEqp-230325-updated.pdf` (RFP-07) says "updated"; the original versions are not in the set.

### Split (step 3, seed 42, `data/split.csv`)

- Development (6): RFP-03 (NTC), RFP-04 and RFP-07 (FBR), RFP-10 and RFP-11 (DUHS), RFP-23 (NTISB-nCERT). Test (21, from 19 clients): all others, copied to `data/rfps/test/`.
- Fewer than 7 development RFPs because only four clients have more than one RFP and one RFP of each stays in the test set (I69).

### Client patterns and phrase lists (steps 4-5, development RFPs only)

- `data/client_patterns_draft.md` (reference number, headings, closing-date wording and required-document list per client, with file and page); `client_formats.json` filled for NTC, FBR, DUHS, NTISB-nCERT (I66).
- Additions to `closing_date_rules.json`, `equipment_patterns.json`, `unit_table.json` with their sources (I67) and to `section_labels.json` (I68). None of them has been measured.

### Specifications (step 6, `data/specs/`)

- `specifications.csv`: 55 rows, 11 models, 9 datasheets (Arista 7050DX4-32S and 7050QX-32S, FortiGate FG-400G, Palo Alto PA-440, Ruckus R750 and R770, Huawei S5735-S24T4XE-V2, Cisco C9500-48Y4C and C9500-16X, HPE CX8325-32C, Nokia 7750 SR-1x-48D). Every row has the datasheet file, the page and a quotation (`evidence`); `check-specifications` confirms that each quotation is on its page (all 55 pass). `verified` is empty.
- `model_rfp_map.csv`: 43 suggestions from equipment type and title only.
- Values to look at first: `forwarding rate` of the Arista 7050DX4-32S (5.3 Bpps given as 5300 Mpps) and Cisco C9500-48Y4C (1 Bpps as 1000 Mpps); Huawei `switching capacity` (datasheet shows two values, `176 Gbps/520 Gbps`, only the first is recorded); "up to" values of the Cisco rows; FortiGate rows whose columns are shared by FG-400G and FG-401G; PA-440 values read from an 8-model table by column order.
- Second round (follow-up): see "Follow-up" below; the table now has 77 rows of 19 models.
- Not equipment datasheets, skipped: `ai-transparency-datasheet-*` (3), `cortex-cloud-privacy-datasheet.pdf`, `device-security-privacy.pdf`, `precision-ai-pro-bundle.pdf` (Palo Alto software, privacy and AI documents).

### Labelling sheets (steps 7-9)

- `data/labels/sections/<rfp_id>_sections.csv` for the 21 test RFPs: (first export, production splitter before the fix: 5,363 sections; replaced by the follow-up export below) empty `category`, no prediction. The test RFP texts were not read for this, only counted.
- `data/labels/checklist/<rfp_id>_checklist.csv` (21 blank templates), `data/labels/compliance_cases.csv` (blank), `docs/implementation/labelling_guide.md` (SRS quotations, team decisions to write down before labelling).
- Agreement check: `agreement` command (below). Tests: `backend/tests/unit/test_benchmark_data.py` (12 tests); the unit suite passes (89 tests); ruff clean.

### Findings and notes for the team

1. **The labelling load is large.** The production splitter cuts the RFPs into clause-level and table-row sections (5,363 sections in the 21 test RFPs; on development RFP-03 it produces 780 sections of a median of 55 characters, many of them rows such as "Total"). QUA-1 labels every section, so this is thousands of rows. Options for the team: label a random sample of sections per RFP, or improve the splitter first (it is measured as it is; changing it changes the benchmark). I did not change it.
2. **Privacy.** Fixed in the follow-up: `data/labels/`, `data/rfps/`, `data/evaluation_inputs/`, `data/results/` and `data/client_patterns_draft.md` are ignored.
3. Test RFP use: first pages and file names of all RFPs for the inventory, an overlap computation of all RFPs for duplicate detection, and the section export. No test RFP was classified, run through the checklist or compliance code, or used for any config change.
4. Docker was not running in this environment, so the commands were run in a Python 3.12 virtual environment (outside the repository) with the pinned packages of `requirements.txt` (without the Hugging Face models). The AI measurements (`qua1`-`qua3`) were not run (no labels yet).

### Follow-up: splitter, sampling, datasheets, Docker

**1. Privacy.** `.gitignore` now lists `data/raw/`, `data/rfps/`, `data/labels/`, `data/evaluation_inputs/`, `data/results/` and `data/client_patterns_draft.md`. `git status` shows `data/` only as untracked, and `git ls-files data` is empty: no RFP text is committed. The committed docs contain only short heading and phrase snippets of the six development RFPs (I66-I68, I72), no body text.

**2. Splitter (I72, development RFPs only).** Sections per development RFP before → after: RFP-03 777 → 58, RFP-04 568 → 111, RFP-07 424 → 100, RFP-10 105 → 17, RFP-11 93 → 17, RFP-23 24 → 3. Headings checked by eye on the development RFPs: remaining false headings were removed with the title-case ratio, the no-dot upper-case rule and case-sensitive letter/annex patterns (table cells such as "S. No", "900 GB", "50 HZ; 220 VAC" and list items "d. Pursuant …" stay inside their section). RFP-23 is a short document, so 3 sections is plausible. Tests: `tests/unit/test_section_splitter.py` (8) and the changed splitter test; 98 unit tests pass; ruff clean. No test RFP was opened for this change except by the export below (counts only).

**3. Test export (I73).** 21 sheets in `data/labels/sections/` (sample of 30 where an RFP has more than 30 sections), full lists in `data/labels/sections_full/`. Sections per test RFP (all / on the sheet): RFP-01 62/30, RFP-02 30/30, RFP-05 127/30, RFP-06 113/30, RFP-08 1/1, RFP-09 18/18, RFP-12 59/30, RFP-13 74/30, RFP-14 61/30, RFP-15 66/30, RFP-16 62/30, RFP-17 3/3, RFP-18 1/1, RFP-19 29/29, RFP-20 26/26, RFP-21 61/30, RFP-22 6/6, RFP-24 3/3, RFP-25 41/30, RFP-26 123/30, RFP-27 120/30. **Total 1,086 sections, 477 to label** (was 5,363). RFP-08 and RFP-18 (1 section), RFP-17 and RFP-24 (3) and RFP-22 (6) may be under-split (a heading style the rules do not know, or a table-only document). I did not open them to find out, since tuning on test RFPs is not allowed; the team should look at them and decide whether to label them whole or add a client pattern.

**4. Datasheets (I74).** 22 rows added for 8 models (Arista 7280CR2-60, Ciena 6500-D14 and 6500-D4, Cisco C9300-48P, HPE CX6300M-48p, Nokia 7250 IXR-e3x, 7250 IXR-e2, 7750 SR-2s); `check-specifications`: all 77 quotations are on their pages. `model_rfp_map.csv` regenerated (58 suggestions). Status of the 25 files:
- Used: the 9 of the first round plus `7280R-DataSheet.pdf`, `6500-D14_DS.pdf`, `6500_D4_DS.pdf`, `nb-06-cat9300-ser-data-sheet-cte-en.pdf`, `HPE … CX6300 … a00073540enw.pdf`, `Nokia_7250_IXR_e3 …`, `Nokia_7250_IXR_e_and_IXR_e2 …`, `Nokia_7750_SR_s …`.
- Not used, reason: `HPE … CX8325 … (1).pdf` is Version 44 (74 pages) of the QuickSpecs of which the Version 49 file (56 pages) is already used; two sources would give two rows for one model. The six AI/privacy documents and `device-security-privacy.pdf` are not equipment datasheets.
- Rows left out inside used files: Arista 7280R packets per second and the other column-grouped values (the table headers and values are not aligned in the page text); Nokia 7750 SR-s system capacity (twelve values for six models without a clear pairing); Ciena OTN capacity of the D14 ("4.8T", no unit in the table); the other models of the Cisco 9300, HPE CX6300 and Nokia 7250 families (not needed for a suggested model, can be added).

**5. Docker and tests.**
- Unit tests: 98 pass. **Integration tests were not run**: Docker Desktop starts but reports "Docker Desktop is unable to start" and the Linux engine does not come up, because the Windows Subsystem for Linux is not installed on this machine (`wsl --status`: "not installed"), and no local PostgreSQL exists. Needed: `wsl --install` (administrator, restart), then `docker compose up -d db` and `cd backend && pytest tests/integration`. I did not install WSL since it changes the system and needs a restart.
- Import test: the 2-row test could only be run up to the database. With 2 rows marked `verified` in a copy of the table (the first and last row, not real verification) `export-verified-specifications` wrote exactly those 2 rows, and the importer's own file reader (`SpecificationFileReader`) parsed them; with all 77 rows marked in a copy it read 77 parameters and every unit is known. The `import-specifications` write to a database copy is still to be run (needs PostgreSQL).
- Evaluation commands on empty label sets (virtual environment, dummy secrets): `qua1` and `qua2` start and write results; `qua3` starts with the (empty) file written by `export-verified-specifications`. The real specification file is not in import format, which is why `qua3` rejects it: use the exported file.

**6. Team decisions to confirm** (all in `decisions.md`): I66-I68 (client patterns and phrase lists from development RFPs), I69 (split protocol), I71 and I74 (specification drafts), **I72 (splitter rules and values)**, **I73 (30-section sample per RFP, seed 42; QUA-1 must report that it is a sample)**. Plus the labelling-guide decisions (three open items at the end of `labelling_guide.md`) and what to do with the five RFPs that have 1-6 sections.

### Commands

Labellers: copy each template `X.csv` to `X_A.csv` and `X_B.csv` (for sections: `RFP-01_sections_A.csv`), fill in `category` (or `document_name`/`mandatory`/`page`, or `expected_rating`), then:

```bash
# Agreement (percent agreement, Cohen's kappa, list of items to resolve)
cd backend
python -m evaluation.benchmark_data agreement ../data/labels/sections --key section_id --label category --context heading --disagreements ../data/labels/sections_disagreements.csv
python -m evaluation.benchmark_data agreement ../data/labels/checklist --key document_name --label mandatory --context page --disagreements ../data/labels/checklist_disagreements.csv
python -m evaluation.benchmark_data agreement ../data/labels/compliance_cases_A.csv --key case_id --label expected_rating --context requirement_text --disagreements ../data/labels/cases_disagreements.csv
```

After resolving, the resolved file is the benchmark file: sections in `data/labels/sections/RFP-xx_sections.csv` (the template file itself, `category` filled), checklist in `RFP-xx_checklist.csv` (the `document_name` column is the answer key), cases in `compliance_cases.csv`.

Specifications: open each cited page, set `verified` to `yes` for the rows that match the datasheet, then:

```bash
cd backend
python -m evaluation.benchmark_data check-specifications --specifications ../data/specs/specifications.csv --datasheet-dir ../data/raw/datasheets
python -m evaluation.benchmark_data export-verified-specifications --specifications ../data/specs/specifications.csv --output ../data/specs/verified_import.csv
docker compose run --rm -v "$PWD/data:/data" backend python -m app.cli import-specifications /data/specs/verified_import.csv --org-id <organisation UUID>
```

Evaluation (after labels are resolved and the verified specifications exist):

```bash
cd backend
python -m evaluation.benchmark_data build-evaluation-inputs --split ../data/split.csv --checklist-dir ../data/labels/checklist --cases ../data/labels/compliance_cases.csv --specifications ../data/specs/specifications.csv --output-dir ../data/evaluation_inputs
cd ..
docker compose run --rm --entrypoint sh -v "$PWD/data:/benchmark" backend -c '
python -m evaluation --results-dir /benchmark/results qua1 /benchmark/labels/sections/RFP-*_sections.csv &&
python -m evaluation --results-dir /benchmark/results qua2 --rfp-dir /benchmark/rfps/test --answer-key /benchmark/evaluation_inputs/answer_key.csv &&
python -m evaluation --results-dir /benchmark/results qua3 --cases /benchmark/evaluation_inputs/qua3_cases.csv --specifications /benchmark/specs/verified_import.csv'
```

Rebuild the split and the sheets from `data/inventory.csv`: `python -m evaluation.benchmark_data split --inventory ../data/inventory.csv --raw-dir ../data/raw/rfps --rfps-dir ../data/rfps --output ../data/split.csv --seed 42`, then `export-labelling-sections --split ../data/split.csv --rfps-dir ../data/rfps --output-dir ../data/labels/sections --full-dir ../data/labels/sections_full --seed 42` (this overwrites filled sheets: run it only before labelling).

What the team must do next: (1) write the three decisions at the end of `labelling_guide.md`; (2) decide how to handle the labelling load (finding 1); (3) label (two labellers), run the agreement check, resolve; (4) verify the specification rows and draft the rest; (5) write the QUA-3 cases; (6) confirm decisions I66-I71; (7) run the evaluation and copy numbers only from the `run.json` files.

## Phase 1 verification run (10 December 2026, temporary AI provider)

Docker Compose stack on a development machine (CPU only, Docker limited to 7.6 GB; **not** the reference server).
LLM: Groq `openai/gpt-oss-120b`; embeddings: local `all-MiniLM-L6-v2` (I76). Only development RFPs were opened.

**Result:** 43 of 45 FRs verified. FR-1.7 is not met (timing) and FR-1.6 is partial (waiting for team data).
**M0-M7 are therefore not fully done:** M4 stays open on FR-1.6 and FR-1.7, and PER-4 (M7) was not re-measured.
Results that depend on the LLM or embeddings (FR-2.1, FR-3.9) must be repeated on the CON-3 models.

### FR status

"Unit test" and "Integration test" mean a test that cites the FR ID.

| FR | Subject | Backend | Screen | Unit test | Integration test | Verified on the running stack |
|---|---|---|---|---|---|---|
| FR-1.1 | RFP upload | Yes | W-06 | – | Yes | Yes |
| FR-1.2 | Text extraction (PDF, Word) | Yes | W-06 | Yes | – | Yes (PDF; .docx by test only) |
| FR-1.3 | Section classification | Yes | W-06 | Yes | Yes | Yes |
| FR-1.4 | Entity extraction | Yes | W-06 | Yes | Yes | Yes |
| FR-1.5 | Delivery scope | Yes | W-06 | Yes | Yes | Yes |
| FR-1.6 | Client format detection | Partial | W-06 | Yes | Yes | Partial: DUHS detected; PTCL, OGDCL, Zong, Telenor have no patterns |
| FR-1.7 | Parsing turnaround | Yes | W-06 | Yes | Yes | **No**: RFP-10 now extracted in 137 s (≤ 180 s), but classified in 118 s (> 60 s); see "Parsing speed work" |
| FR-1.8 | Re-label section | Yes | W-07 | – | Yes | Yes |
| FR-1.9 | Closing date | Yes | W-08 | Yes | Yes | Yes (detected and confirmed; typed entry not exercised) |
| FR-1.10 | Requirement registry | Yes | W-09 | Yes | Yes | Yes |
| FR-2.1 | Checklist extraction | Yes | W-11 | Yes | Yes | Yes (temporary model) |
| FR-2.2 | Mandatory / optional | Yes | W-11 | Yes | Yes | Yes |
| FR-2.3 | Responsible team | Yes | W-11 | Yes | Yes | Yes |
| FR-2.4 | Tick-off | Yes | W-11 | – | Yes | Yes |
| FR-2.5 | Live counters | Yes | W-11 | – | Yes | Yes |
| FR-2.7 | Custom item | Yes | W-12 | – | Yes | Yes |
| FR-3.1 | Proposed equipment | Yes | W-13 | – | Yes | Yes |
| FR-3.2 | Specification retrieval | Yes | W-13 | Yes | Yes | Yes |
| FR-3.3 | Rule-based evaluation | Yes | W-14 | Yes | Yes | Yes |
| FR-3.4 | Compliance percentage | Yes | W-14 | Yes | Yes | Yes |
| FR-3.5 | NC highlighting | Yes | W-14 | Yes | Yes | Yes |
| FR-3.6 | Manual override | Yes | W-15 | Yes | Yes | Yes |
| FR-3.7 | Matrix export | Yes | W-14 | Yes | Yes | Yes |
| FR-3.8 | Multi-model comparison | Yes | W-14 | – | Yes | Yes (2 models; limit of 3 by test) |
| FR-3.9 | Descriptive matching | Yes | W-14 | Yes | – | Yes (temporary embeddings) |
| FR-3.10 | Evidence and review flag | Yes | W-14 | Yes | Yes | Yes |
| FR-9.1 | Folder structure | Yes | W-26 | – | Yes | Yes |
| FR-9.2 | Automatic vault saving | Yes | W-26 | – | Yes | Yes |
| FR-9.3 | Vault search | Yes | W-25 | – | Yes | Yes |
| FR-9.5 | On-premise storage | Yes | W-26 | – | Yes | Yes |
| FR-9.6 | Project status | Yes | W-25 | – | Yes | Yes |
| FR-12.1 | Company workspace | Yes | W-35 | – | Yes | Yes |
| FR-12.2 | Tenant isolation | Yes | all | – | Yes | Yes |
| FR-12.3 | Organisation list | Yes | W-34 | – | Yes | Yes |
| FR-13.1 | Roles (RBAC) | Yes | all | Yes | Yes | Yes |
| FR-13.2 | Invitation | Yes | W-37, W-04 | Yes | Yes | Yes |
| FR-13.4 | Session token | Yes | W-01 | Yes | Yes | Yes (24 h expiry by test only) |
| FR-13.5 | Deactivation | Yes | W-38 | Yes | Yes | Yes |
| FR-13.6 | Password reset | Yes | W-02, W-03 | – | Yes | Yes |
| FR-15.1 | Audit record | Yes | W-41 | – | Yes | Yes |
| FR-15.2 | Record fields | Yes | W-41 | – | Yes | Yes |
| FR-15.3 | Filtering | Yes | W-41 | – | Yes | Yes |
| FR-15.4 | Insert-only | Yes | none (database) | – | Yes | Yes (UPDATE and DELETE refused by PostgreSQL) |
| FR-15.5 | CSV export | Yes | W-41 | – | Yes | Yes |
| FR-15.6 | Project timeline | Yes | W-42 | – | Yes | Yes |
| FR-17.1 | Automatic task creation | Yes | W-44 | Yes | Yes | Yes (checklist items only, I84) |
| FR-17.2 | Manual task assignment | Yes | W-45 | Yes | Yes | Yes |
| FR-17.3 | Task views | Yes | W-44 | Yes | Yes | Yes |
| FR-17.4 | Deadline alerts | Partial | W-46 | Yes | Yes | Yes (web in-app only; Module 18 part open, I83) |
| FR-17.5 | Task audit logging | Yes | W-42 | – | Yes | Yes |

### Parsing time (FR-1.7, PER-1; upload and parsing only, no LLM)

| Development RFP | Pages | Sections classified (target 60 s) | Fully extracted (target 180 s) |
|---|---|---|---|
| RFP-10 | 43 | 145.5 s | 224.7 s |
| RFP-03 (largest; the targets apply up to 100 pages) | 169 | 351 s | 683 s (a short test ran at the same time) |

### Parsing speed work (11 December 2026, branch `parsing-speed`)

Measured per pipeline step inside the backend container on the same development machine, models already loaded,
old code (`main` before the change) and new code run one after the other on the same file. The outputs are identical
(requirements text and order, delivery scope, entity count, closing-date candidates).

| Development RFP | Sections | Stage 1 (classify) | Stage 2 old | Stage 2 new | spaCy parses old / new |
|---|---|---|---|---|---|
| RFP-10 (43 pages) | 17 | 130-144 s | 57.6 s | 20.9 s | 183 / 21 |
| RFP-03 (169 pages) | 58 | 381-386 s | 311.8 s | 74.1 s | 767 / 98 |

- End to end through the API after a restart (upload of RFP-10 by the engineer, RFP_PARSING audit record):
  classified 118.1 s (before 145.5 s), fully extracted **137.1 s** (before 224.7 s; target 180 s). 17 sections,
  103 requirements, DUHS format, scope supply and deploy, as before.
- Stage 2 shares one spaCy parse per section between its branches (I90).
- The models are loaded when the API starts (I89). The load took 16-62 s, and before this change the first upload
  after every restart paid it. The log line `models preloaded` records the time.
- Stage 1 is unchanged and still misses 60 s here: the zero-shot classifier needs about 7-8 s per section on
  4 physical cores. Quantization, shorter inputs and more threads were measured and rejected or left to the team (I91).
- **FR-1.7 stays open.** Stage 2 now fits well inside the 120 s between the two limits; stage 1 has to be measured on
  the reference server (8 or more cores), or the team chooses a shorter classifier input after QUA-1 (I91).
- Not changed, seen while comparing: on RFP-03 the closing-date extractor also proposes 10 Dec 2004 and
  10 Dec 1100 (a fuzzy-parsed fragment). The engineer confirms the date on W-08, so this is shown but never used
  unchecked.

### Walk-through on RFP-10

DUHS format detected; 17 sections; 103 requirements; closing date found and confirmed; checklist generated once
(41 items); custom item, tick-off and file attachment; compliance matrix for 2 models over 7 accepted requirements;
override; .xlsx export to /Approved; vault, timeline, audit log, read-only view, password reset, second
organisation sees nothing. The 12 specification rows of one model were marked verified in a scratch copy so that the
import could be exercised: **this is not the team's verification**; `data/specs/specifications.csv` is unchanged.
The compliance matrix was run twice: the first run exposed the parser defect below.

LLM tokens (`ai_usage`): checklist extraction 28,972; compliance matrix 0 (local embeddings); no other feature calls
the LLM.

### Defects found and fixed

- The model downloader and the classifier used different cache folders (I77).
- The container health check stopped the API while it was starting, and again during a long parse (I78, I80).
- "minimum cooling capacity of 25kW" was read as "at most 25 kW" (I81).
- Requests over the free-tier token rate and long checklist requests: token pacing and a longer proxy timeout (I79).

### Open

- A requirement is compared with the only specification value of the same dimension even when the names differ (I82).
- Datasheet parameter extraction is noisy; the engineer must review it before confirming.
- Screenshots of the 25 Phase-1 screens: `docs/implementation/screenshots/` (W-34 shows 0 active users because it was
  taken before the first activation).

## M10 Bid tasks and deadlines (Module 17) – done, web only

Added to Phase 1 on 10 December 2026 (I83): Phase 1 now has **50 FRs**. Branch `module-17`. No LLM calls.

- Built: `Task` and `Notification` entities with migration 0002 (`tasks`, `notifications`); `TaskDueDatePolicy`
  (14-day offset, midpoint rule, OPS-5); `BidTaskGenerator` called when the closing date is confirmed and when
  checklist items are added (FR-17.1); `TaskService` for manual tasks, assignment, due date and status along
  Figure 3.53, every change audited (FR-17.2, FR-17.5); per-project and per-engineer views with the overdue
  highlight (FR-17.3); `TaskDeadlineCheck` run daily inside the API by `DailyJobRunner`, which marks past-due tasks
  Overdue and sends the in-app "due soon" and "overdue" alerts (FR-17.4); `AlertService` and W-46 with the top-bar
  bell. Screens W-44 (project tab "Tasks" and sidebar "Tasks"), W-45, W-46.
- Scope limit: alerts are in-app on the web only; push, mobile and email (Module 18) are not built (I83). Decisions
  I84-I88 need team confirmation where marked.
- Tests: `unit/test_task_rules.py` (13), `integration/test_task_api.py` (7), RBAC table and schema test updated.
- Browser smoke run on the development project (RFP-10, DUHS): confirming the closing date created 42 tasks, one per
  checklist item; all were overdue because RFP-10 closed on 26 Feb 2025 (I84); manual task added and assigned; a
  generated task rescheduled, assigned and moved to In progress; per-engineer view; after a backend restart the
  daily check marked 41 tasks Overdue and the Org Admin received 2 "assigned" alerts and 1 "due soon" alert; opening
  an alert marked it read; all task events and the system's Overdue change are in the project timeline; the
  Read-only user sees the list without Add/Edit. No console errors and no failed requests.
- Screenshots: `W-44_Bid_Tasks_Deadlines.png`, `W-45_Assign_Edit_Task_Modal.png`,
  `W-46_Notifications_Alerts_Center.png` (dev data).
- **Phase 1 status: 47 of 50 FRs verified.** Open: FR-1.7 (timing), FR-1.6 (partial, team data), FR-17.4 (partial:
  web in-app alerts verified, the Module 18 delivery is out of scope).
