You are implementing Phase 1 (about 40%) of PropBot, our Final Year Project. Before you write
any code, read `CLAUDE.md` (standing rules), then `docs/requirements/PropBot_SRS_Ch1_Ch2.md`,
`docs/design/PropBot_SDS_Chapter3.md`, the diagrams in `docs/design/diagrams/` and the mockups in
`docs/mockups/`. The SRS and SDS are approved by our supervisor: the code must match them.

# 1. Goal of Phase 1

A working, locally deployed web application (no mobile app yet) that covers the platform
foundation and the RFP analysis core: a user signs in, creates a project, uploads an RFP, gets
classified sections, extracted entities, a requirement registry and the closing date, generates
and ticks off the submission checklist, enters up to three OEM models and gets an FC/PC/NC
compliance matrix with reasons, evidence and an .xlsx export. Everything is role-protected,
organisation-isolated, audited and stored in the project vault.

# 2. Scope: exactly these requirements (45 of 118 FRs, plus the shared foundation)

| Module | FRs in Phase 1 | Screens (mockups) |
|---|---|---|
| 12 Company & Organisation Management | FR-12.1, 12.2, 12.3 | W-34, W-35 |
| 13 User & Role Management | FR-13.1, 13.2, 13.4, 13.5, 13.6 | W-01–W-04, W-36–W-38 |
| 15 Audit Log & Activity Tracking | FR-15.1–15.6 (events of in-scope features only) | W-41, W-42 |
| 9 Project Vault | FR-9.1, 9.2, 9.3, 9.5, 9.6 | W-05, W-25, W-26, W-47 |
| 1 RFP Parser & Classifier | FR-1.1–1.10 | W-06–W-10 |
| 2 Submission Checklist Generator | FR-2.1–2.5, 2.7 | W-11, W-12 |
| 3 Compliance Matrix Generator | FR-3.1–3.10 | W-13–W-15 |

Non-functional requirements to meet in Phase 1: SEC-1 to SEC-10, REL-1, REL-2, REL-5, REL-6
(compliance run), USE-1, USE-2, USE-4, USE-5, PER-1, PER-2, PER-4, PER-5, PER-6, QUA-1 to QUA-3
(measured by the harness in milestone M8), OPS-1 to OPS-5.

Out of scope for Phase 1. Do not create code, tables, routes, menu items or stubs for them:
Modules 4, 5, 6, 7, 8, 10, 11, 14, 16, 17, 18; FR-1.11 (optional), FR-2.6 (enforced in Module 10),
FR-9.4, FR-9.7, FR-13.3 (needs proposals). Where a Phase-1 sequence diagram calls an out-of-scope
class (e.g. `EvaluationSheet.recomputeScore()` in Figure 3.28, `Notification.send()` in
Figure 3.30, task generation in Figure 3.27), leave that step out; it is added in a later phase.
Only create the database tables that Phase 1 uses (from the Chapter 3 data dictionary):
organisations, users, projects, project_members, rfp_documents, rfp_sections, extracted_entities,
requirements, constraints, checklist_items, proposed_models, compliance_matrices, matrix_models,
compliance_rows, audit_logs, ai_usage.

# 3. Decisions already made (the SRS/SDS leave these open; record each in `docs/implementation/decisions.md`)

- D1 Section splitting: headings from PyMuPDF font size/bold and numbering patterns (1., 1.1, A.),
  python-docx heading styles for .docx. Client-specific heading patterns come from
  `config/client_formats.json`; generic rules otherwise (FR-1.6).
- D2 Client format dictionary (PTCL, OGDCL, Zong, Telenor): keep detection strings and parsing
  rules in `config/client_formats.json`. Create the file structure with the generic rules only and
  list the real client patterns under "Waiting for team data"; do not invent them.
- D3 Section classification: zero-shot over the five fixed labels using the heading plus the
  first part of the section text (truncate to the model limit), batched, to meet PER-1.
  The hypothesis template and label wording are configurable.
- D4 Parsing runs as a background job (FastAPI background task) with status stored in
  `rfp_documents.parse_status` and polled by the UI with a progress indicator (USE-4). Stage 1
  (text, client format, sections, classification) is saved first so sections show within 60 s;
  stage 2 (entities, delivery scope, requirements, closing date) runs in parallel branches of a
  LangGraph graph, as in activity diagram Figure 3.4. On startup, jobs left `processing` are marked
  `failed` with a retry option. No Celery/Redis.
- D5 Entities (FR-1.4): spaCy en_core_web_trf on technical sections, plus an EntityRuler with
  equipment, protocol and unit patterns from `config/equipment_patterns.json`.
- D6 Requirement extraction (FR-1.10): sentences with a modal verb (shall, must, should, will,
  is required to) in technical and presales sections become proposed requirements with IDs
  REQ-001, REQ-002... unique per project. Status follows state diagram Figure 3.50.
- D7 Requirement kind and constraint (FR-3.3): rule-based. `Requirement.to_constraint()` parses
  parameter, operator (>=, <=, =, boolean), value and unit with patterns and a unit table
  (`config/unit_table.json`, e.g. Mbps/Gbps, W/kW, GB/TB, ports). If parsing succeeds the kind is
  numeric or boolean, otherwise descriptive. No LLM in this step.
- D8 Constraint evaluation exactly as the FR-3.3 business rule: FC if satisfied; PC if a numeric
  value falls short by no more than the tolerance (default 10%, configurable) or the requirement is
  met only through an optional module or licence; NC otherwise or when the parameter is missing.
  Percentage per model = (FC + 0.5 × PC) / rows × 100 (FR-3.4).
- D9 Descriptive matching (FR-3.9): split the model's datasheet text into passages
  (LangChain RecursiveCharacterTextSplitter), embed passages and requirement with
  text-embedding-3-small, take the top-k by cosine similarity in memory (no Chroma collection, as
  in Figure 3.31), rerank with the cross-encoder, convert its score to 0–1 with a sigmoid.
  Rating from the top score: >= 0.70 FC, >= 0.50 PC, otherwise NC; below 0.50 or no passage sets
  `needs_review` (FR-3.10). All thresholds configurable. Every row stores reason and evidence.
- D10 Specification retrieval (FR-3.2): the internal specification database is the
  `proposed_models` table (spec_parameters JSONB) loaded by an import command from a CSV/JSON file
  that we prepare. From an uploaded OEM datasheet, parameters are extracted rule-based (PyMuPDF
  table extraction plus "parameter: value unit" patterns) and shown on W-13 for the engineer to
  edit and confirm. Unconfirmed specifications cannot be used.
- D11 Checklist (FR-2.1–2.3): GPT-4o-mini with a Pydantic schema returning document_name,
  mandatory, responsible_team and the source sentence. Mandatory/optional is then decided by the
  spaCy modal verb of the source sentence (shall/must/should -> mandatory, may -> optional, FR-2.2
  rule); the LLM flag is used only when no modal verb is found. Responsible team from the
  category of the section the item came from (mapping in config: technical/presales -> presales,
  commercial/legal -> sales, financial -> finance). Long RFPs are sent in chunks and merged,
  duplicates removed by normalised name.
- D12 Closing date (FR-1.9): keyword patterns (closing date, submission deadline, last date...)
  plus spaCy DATE/TIME entities, parsed with python-dateutil; W-08 asks the engineer when not found
  or when several candidates conflict.
- D13 Auth tokens are kept in memory on the client (Table 3.1). Email uses SMTP; locally Mailpit
  catches the mails. HTTPS through nginx with a self-signed certificate for the local demo.
- D14 Database roles: an owner role runs Alembic migrations; the application connects as
  `propbot_app`, which has only INSERT and SELECT on `audit_logs` (FR-15.4, REL-2).
- D15 A command-line command creates the first Super Admin (no default password in code).

If you find another gap like these, decide as section 5 says and log it; do not stop to ask.

# 4. Milestones (self-review each one as in section 5, then continue without waiting)

M0 Project setup. Monorepo layout from CLAUDE.md, docker-compose (backend, frontend+nginx,
   postgres:15, chromadb, clamav, mailpit), `.env.example`, settings, JSON logging, `/health`
   checking API, PostgreSQL, ChromaDB and OpenAI (OPS-2), ruff/eslint/pytest set up, model download
   into a cached volume. Write `docs/implementation/plan.md` with these milestones and the FRs and
   tests of each.
M1 Database. SQLAlchemy entities and the first Alembic migration for the Phase-1 tables, exactly
   as the data dictionary (names, types, keys, enums), tsvector + GIN index on projects, DB roles
   and audit grants (D14).
M2 Security & administration. Login with lockout, JWT, RBAC policy, rate limiter, invitations
   (48 h), activation, password reset (1 h), deactivation with token_version, organisations
   (Super Admin), user management (Org Admin), audit service writing records for every in-scope
   action, audit log filter + CSV export + project timeline. Frontend shell: top bar and
   role-filtered sidebar (Section 2.8.1), screens W-01–W-04, W-34–W-38, W-41, W-42.
M3 Projects & vault. Create/list projects, project members, status field, vault folders
   /vault/<org_id>/<project_id>/{RFP,Drafts,Approved,Submission} (FR-9.1), FileVault service with
   automatic saving (FR-9.2, 9.5), full-text vault search with filters (FR-9.3, PER-5),
   upload validation + ClamAV (SEC-9). Screens W-05, W-25, W-26, W-47.
M4 RFP upload & parsing. FR-1.1–1.10 following Figure 3.27 and Figure 3.4, D1–D7 and D12, with
   the LangGraph pipeline in `app/ai/`. Screens W-06–W-10, including re-labelling and the
   requirement registry (accept, edit, merge, reject).
M5 Submission checklist. FR-2.1–2.5, 2.7 following Figure 3.28 (without the evaluation step), D11.
   One-click tick-off with file attach (USE-1), live counters, custom items. Screens W-11, W-12.
M6 Compliance matrix. FR-3.1–3.10 following Figures 3.30 and 3.31, D7–D10. Up to three models,
   NC red with "Disqualification risk" label plus text labels (USE-2, USE-5), override with
   mandatory justification, .xlsx export with openpyxl saved to /Approved. A failed run keeps the
   last saved matrix (REL-6). Meets PER-2. Screens W-13–W-15.
M7 Hardening. Token budget per organisation (OPS-3), REL-5 retry flow in the UI, load test for
   PER-4, review of all endpoints for org scoping and RBAC, `docker compose up` on a clean
   machine works with migrations applied automatically (OPS-4).
M8 Evaluation harness (for the Implementation chapter, QUA-1 to QUA-3), in `backend/evaluation/`:
   - an export command that runs our splitter on a benchmark RFP and writes a CSV of sections for
     us to label (category column);
   - QUA-1: accuracy, macro-F1, per-category recall, confusion matrix (CSV + PNG), number of
     sections tested;
   - QUA-2: checklist recall and precision against our answer-key list per RFP (matching by
     normalised name, the matching rule documented);
   - QUA-3: FC/PC/NC agreement of rule-based ratings against our labelled CSV
     (requirement text, specification parameters, expected rating);
   - every run writes a timestamped results folder with the model names and versions used.
   The benchmark data (at least 20 RFPs from three clients) is labelled by us; never generate
   labels or results yourself.
M9 Chapter-4 notes. Complete `docs/implementation/chapter4_notes.md` (CLAUDE.md section 8) and
   `class_mapping.md`. The three algorithms to document in pseudocode are:
   (1) Zero-shot section classification (FR-1.3), (2) Rule-based compliance evaluation with unit
   normalisation and the compliance percentage (FR-3.3, FR-3.4), (3) Descriptive requirement
   matching with retrieval and reranking (FR-3.9, FR-3.10).

# 5. Definition of done: review your own work, then continue without asking

Do not ask me to review a milestone and do not wait for my approval. You are the reviewer.
At the end of every milestone, check all of the points below yourself. If any point fails, fix
it and check again. Only when all of them pass, commit and go straight on to the next milestone.

Self-review checklist for each milestone:
- Every in-scope FR of the milestone works end to end through the UI, matches its mockup, and has
  a test that cites its ID.
- Server-side enforcement of every rule (roles, org scoping, file checks, justification on override).
- ruff, eslint and all tests pass; no dead code, no stubs, no commented-out code; every class and
  public method has a docstring with the FR IDs it implements; names follow CLAUDE.md.
- Audit records are written for every significant in-scope action.
- `chapter4_notes.md`, `class_mapping.md` and `decisions.md` are updated.
- Re-read the milestone's FRs, business rules and sequence diagrams in the SRS/SDS and compare
  them line by line with the code you wrote; fix any mismatch.

After the checks pass, add a short entry to `docs/implementation/progress.md` (what was built,
how to try it, test results, decisions taken) instead of reporting to me and waiting.

When something is unclear or missing, do not stop:
- A gap in the SRS/SDS: choose the option that fits the approved documents best, keep it
  configurable, log it in `decisions.md` as "needs team confirmation", and continue.
- Real data we must supply (client patterns, OEM specifications, benchmark labels): build the
  loader, file format and screen, use no invented data, list what is needed under
  "Waiting for team data" in `progress.md`, and continue with the next work.
- Stop only if you cannot continue at all (for example a missing API key or a broken
  environment); then explain exactly what you need.

Start now with M0 and work through all milestones up to M9 in order. When M9 is finished, give
me one final summary: what works, how to run it, the "needs team confirmation" decisions and the
"Waiting for team data" list.
