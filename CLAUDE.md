# PropBot – Standing Instructions for Claude Code

PropBot is our Final Year Project: a web platform that automates the RFP response workflow
for presales engineers at telecom IT companies. The approved requirements and design are in
`docs/`. They are the single source of truth. Read this file at the start of every session.

## 1. Source documents (read before writing code)

| File | What it gives you |
|---|---|
| `docs/requirements/PropBot_SRS_Ch1_Ch2.md` | Approved SRS: modules, functional requirements (FR-x.y) with business rules, NFRs (REL, USE, PER, SEC, QUA, OPS), constraints (CON-1..8), interfaces |
| `docs/design/PropBot_SDS_Chapter3.md` | Approved design: layered architecture, class diagrams, sequence/activity/state diagrams, data dictionary, vault layout |
| `docs/design/diagrams/` | Diagram images referenced by Chapter 3 (only the ones for the current phase) |
| `docs/mockups/` | Approved screen mockups (W-xx). Follow their layout and content |
| `docs/standards/Coding_Standards_Appendix_D.md` | University coding standards. Mandatory |
| `docs/implementation/` | Notes you maintain for the Implementation chapter (see section 8) |

Rules about the documents:
- Never invent a requirement or a business rule. If the SRS/SDS is silent or ambiguous, do not
  stop to ask: choose the option that fits the approved documents best, make any number
  configurable, log it in `docs/implementation/decisions.md` as "needs team confirmation", and continue.
- Never change the approved FR wording. If the code must differ from the design, keep the
  difference as small as possible and log the deviation in `decisions.md` with the reason.
- Never invent real-world data (OEM specifications, RFP content, client parsing patterns,
  benchmark labels, evaluation metrics). Build the loader or the form; we supply the data.

## 2. Tech stack (fixed by the approved SRS – do not swap frameworks or add new ones)

- Backend: Python 3.11, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.x, Alembic, python-jose (HS256 JWT)
- Database: PostgreSQL 15 (full-text search with tsvector/tsquery + GIN index)
- Vector store: ChromaDB (local container)
- AI (cloud): OpenAI GPT-4o-mini (structured JSON extraction), text-embedding-3-small (1536-d)
- AI (local, SI-5): facebook/bart-large-mnli (zero-shot), spaCy en_core_web_trf (NER, dependency parse),
  cross-encoder/ms-marco-MiniLM-L-6-v2 (reranker, via sentence-transformers)
- AI orchestration: LangGraph / LangChain
- Documents: PyMuPDF (PDF text), python-docx, openpyxl (.xlsx export), zipfile
- Security: bcrypt or Argon2 password hashing, ClamAV (clamd container) malware scan
- Frontend: React 18 + Vite 5, JavaScript (JSX), TailwindCSS v3, shadcn/ui (use the shadcn CLI
  version that still supports Tailwind v3; do not upgrade to Tailwind v4), Axios, React Router v6
- Deployment: Docker + Docker Compose, one `docker compose up` (OPS-4); nginx in front for HTTPS (SEC-10)
- Dev-only tools (allowed): pytest, ruff, ESLint, Prettier, Mailpit (local SMTP catcher)

## 3. Architecture (Chapter 3, Section 3.2 – layered)

Keep these layers separate. A layer may only call the layer directly below it.

```
backend/app/
  api/            API & Security layer: routers, request/response schemas, dependencies
  security/       JWT service, password hasher, RBAC access policy, rate limiter, upload validator
  services/       Application (business logic) layer: one service class per use case group
  domain/         Domain entities (SQLAlchemy mapped classes) + enums; pure business rules only, no I/O
  ai/             Infrastructure – AI processing: SectionClassifier, EntityExtractor, LLMClient,
                  EmbeddingClient, Reranker, LangGraph pipeline
  infrastructure/ Infrastructure – data access & storage: database session, repositories,
                  FileVault, MalwareScanner, DocumentExporter, EmailSender
  core/           Settings (pydantic-settings), logging, error types
backend/config/   Editable rule files (client formats, equipment patterns, unit table) – data, not code
backend/alembic/  Migrations
backend/tests/    unit/ and integration/
backend/evaluation/  Benchmark harness for QUA-1..QUA-3
frontend/src/     api/ (classes), pages/, components/, layouts/, context/, hooks/
```

- Class names and operation names come from the Chapter 3 class diagrams (Table 3.5).
  Python class names stay exactly as designed (`RFPDocument`, `ComplianceRow`, `LLMClient`);
  operations become snake_case (`extractText()` -> `extract_text()`).
- Pure rules (e.g. `Constraint.evaluate`, `ComplianceRow.override`, `Requirement.accept`) live on
  the domain entity. Operations that need I/O live in the application service under the same
  name. Keep `docs/implementation/class_mapping.md` up to date (designed class/operation -> file/method).
- Application services follow the sequence diagrams step by step (e.g. upload follows Figure 3.27).
- Inject collaborators through constructors (FastAPI dependencies wire them). No global singletons
  except the settings object.
- Every query is scoped by `org_id` (FR-12.2, SEC-3). Put this in the repository base class so it
  cannot be forgotten.
- Business rules are enforced on the server, never only in the UI.

## 4. Coding standards (Appendix D + team rules) – mandatory

Object-oriented style
- Backend logic is written as classes with single responsibilities (SRP). Short methods, few
  parameters, no long if/else chains (use a mapping or polymorphism).
- Use abstract base classes only where there are real alternative implementations or a test fake
  is needed (e.g. `Template` base class from the design). No speculative abstraction.
- One class per file; file name = class name in snake_case (`section_classifier.py` ->
  `SectionClassifier`). React components: one per file, PascalCase file name.
- Frontend: function components + hooks (React standard). API access is OOP: an `ApiClient` base
  class wrapping Axios, with one subclass per resource (`ProjectApi`, `RfpApi`, `ComplianceApi`...).
- Use the narrowest access: leading underscore for private members in Python, read-only
  properties (`@property` without setter) for values that must not change from outside, `Final`
  for constants.

Naming (consistent and meaningful)
- Python: `snake_case` variables/functions/modules, `PascalCase` classes, `UPPER_SNAKE_CASE` constants.
- JavaScript: `camelCase` variables/functions, `PascalCase` components/classes, `UPPER_SNAKE_CASE` constants.
- Database: `snake_case` tables and columns exactly as in the Chapter 3 data dictionary.
- Names say what the thing is: `closing_date`, `mandatory_item_count`, `compliance_percentage`;
  never `data`, `tmp`, `x`, `res2`, `handleStuff`. Booleans read as questions: `is_active`, `needs_review`.
- Use the domain vocabulary of the SRS (requirement, checklist item, compliance row, vault...)
  everywhere: code, API paths, UI labels.

Comments
- Every class and every public method has a docstring (Google style) / JSDoc block that states
  its purpose and the requirement IDs it implements, e.g. `Implements FR-3.3, FR-3.10.`
- Inline comments explain *why* (a business rule, a non-obvious choice), never the obvious *what*.
- One consistent style per language. No commented-out code.

No dead code
- No unused imports, variables, functions, classes, files, routes or components.
- No stubs, placeholders, `TODO`/`pass` bodies or empty endpoints for modules that are not in
  the current phase. If something is not in scope, it simply does not exist yet.
- No copy-pasted logic (DRY): shared logic goes into one class or helper.
- `ruff check` (with rules F, E, W, I, N, B, ERA, ARG) and `eslint` must pass with zero warnings
  before each commit.

Errors, logging, configuration
- Handle exceptions at the right layer; translate them to clear API errors (`{"detail": ...}`)
  and visible UI messages (red = blocking error, amber = warning, green = confirmation, Section 2.8.1).
- Structured JSON logs with request ID, user ID and duration (OPS-1). Never log passwords,
  tokens or RFP text.
- All tuning values (tolerances, thresholds, rate limits, budgets, model names, timeouts) come
  from settings/config (OPS-5), never hard-coded. Secrets only in `.env` (SEC-6); commit only
  `.env.example`.

## 5. Security rules that apply to every feature
- JWT HS256, 24 h expiry, `token_version` and `is_active` checked on every protected request (FR-13.4, FR-13.5).
- RBAC with exactly five roles; a refused request returns 403 and no data (SEC-1).
- Uploads: check file signature (not just extension), size <= 50 MB, ClamAV scan before storing (SEC-9).
- Rate limits and login lockout as SEC-7 and SEC-8. Passwords >= 10 chars with letters and digits.
- Audit log is insert-only at database level (FR-15.4): the application DB role has INSERT and
  SELECT only on `audit_logs`; migrations run as a separate owner role.
- OpenAI calls: 60 s timeout, one retry, visible error with a retry option (REL-5); token usage
  recorded per organisation/project/feature (OPS-3).

## 6. Testing
- Unit tests (pytest) for every business rule and service, using fakes for OpenAI, models,
  ClamAV and the file system. Integration tests for API endpoints against the PostgreSQL container.
- Every FR in the current phase has at least one test whose name or docstring cites the FR ID.
- All tests pass before a milestone is marked done.

## 7. Working method
- Work milestone by milestone as listed in `docs/implementation/plan.md`, without asking me to
  review and without waiting for approval. You review your own work: at the end of each milestone
  run the self-review checklist (PROMPT.md section 5), linters and tests, fix what fails, commit
  (`feat(m3): rule-based compliance evaluation (FR-3.3)`), add an entry to
  `docs/implementation/progress.md`, and go straight on to the next milestone.
- Stop only when you cannot continue at all (missing API key, broken environment) and say exactly
  what you need. Missing team data is listed under "Waiting for team data" in `progress.md`.
- Prefer small, focused changes. Do not refactor unrelated code.
- If a library version or API does not work, switch to the closest working version of the same
  library and log it in `decisions.md`.

## 8. Implementation-chapter notes (keep updated – we write Chapter 4 from these)
Maintain `docs/implementation/chapter4_notes.md` with, for what is actually built:
1. Methodology: the real pipeline stages (what, how, why) as implemented.
2. Algorithms: the 3 core algorithms (name, input, output, numbered pseudocode) – see the kickoff prompt.
3. Models used: name, version, local or API, purpose, key parameters (thresholds, batch size).
4. Evaluation: how to run the benchmark harness; results are copied only from its output files.
5. Security techniques implemented (authentication, hashing, RBAC, rate limits, upload checks, audit).
6. External APIs/SDKs table: name and version | description | purpose | exact endpoint/function/class used.
7. REST API endpoint list (method, path, role, FR).
8. Deployment: containers, images and versions, ports, volumes, environment variables (names only).
9. Deviations and decisions (link to `decisions.md`).
