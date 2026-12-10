# Chapter 4 notes (Implementation)

Facts about what is actually built, kept up to date per milestone. Section numbers follow
CLAUDE.md section 8.

## 1. Methodology
- Project vault search (FR-9.3): each project row carries a `tsvector` built with `setweight(to_tsvector('english', …))` from the project name and telecom client (A), the entities extracted from its RFP (B) and its RFP section text (C). It is rebuilt after upload and after parsing. A query is parsed with `websearch_to_tsquery` (quoted phrases, OR, minus), matched with `@@` through the GIN index and ordered by `ts_rank`; filters are added as SQL conditions, always together with `org_id`. Measured with 500 projects in the test suite: well under the 3 s of PER-5.
- Vault (FR-9.1, FR-9.2, FR-9.5): files live on the server under `/vault/<org_id>/<project_id>/{RFP,Drafts,Approved,Submission}/`, written with exclusive create (no overwrite: a second file of the same name gets " (2)"), directory mode 0700, file mode 0600; nothing is deleted.

- RFP parsing (FR-1.1–FR-1.10, Figure 3.27): the upload request validates the file (signature, size, ClamAV), creates the project and its vault folders, saves the file in /RFP and returns 202. A FastAPI background task then runs two LangGraph `StateGraph`s:
  1. Stage 1 (sequential): `DocumentTextExtractor` (PyMuPDF `get_text("dict")` lines with font size and bold flag; python-docx paragraphs with heading levels and table rows) → `ClientFormatDetector` (case-insensitive string match against `config/client_formats.json`, else generic rules) → `SectionSplitter` (heading rules of I72: numbered clause or client/generic heading pattern or Word heading style; table rows and headingless lines stay in the section; sections under `min_section_chars` merge into the previous one) → `SectionClassifier` (zero-shot). Sections are committed and the document becomes Classified, so W-06 shows them while stage 2 runs.
  2. Stage 2 (four parallel branches from START): entities of technical sections, delivery scope of the technical text, requirement sentences of technical and presales sections, closing-date candidates of the full text. The branches share one spaCy parse per section (`EntityExtractor.shared_parses()`), and requirement sentences take their modal-verb tags from that parse, so no text is parsed twice (I90). All results are written in one transaction; each requirement is parsed into a constraint (D7); the project search vector is rebuilt; the run is audited with its timings. Any exception rolls back and marks the document Failed with a readable reason; "Retry parsing" deletes the partial sections and starts again.
  The engineer then corrects categories (W-07), confirms the closing date (W-08) and decides on each requirement (W-09); every correction is audited.
- Submission checklist (FR-2.1–FR-2.5, FR-2.7, Figure 3.28, D11): after parsing, "Generate Checklist" sends the section text to GPT-4o-mini in chunks of whole sections (≈ 12 000 characters, each section marked `[§n] heading`), up to 4 calls in parallel. Each call uses OpenAI structured output with a Pydantic schema (document name, mandatory, team, requesting sentence, section number); the prompt forbids documents the text does not request. Every returned item is then checked by rules: the modal verb of the requesting sentence (spaCy tag `MD` / phrase match) decides mandatory (shall/must/should/required to) or optional (may); the responsible team follows the section's category; items with the same normalised name are merged. Items, token usage and the audit record are stored in one transaction. Tick-off is one click, optionally with a file that passes the upload checks and is saved to /Drafts; each change returns the live counters.
- Compliance matrix (FR-3.1–FR-3.10, Figures 3.30/3.31, D7–D10): the engineer adds up to three proposed models. A model found in the organisation's specification database (loaded by the import command) brings a confirmed parameter table; any other model needs an OEM datasheet PDF, from which `DatasheetParameterExtractor` reads table rows (PyMuPDF `find_tables`) and "label: value" lines, marking values that are exactly "number + known unit" as confident. The engineer edits and confirms the parameters on W-13; the run is refused while any parameter is unconfirmed. `ComplianceService.run()` then rates every accepted requirement for every model: requirements with a constraint (numeric/boolean, parsed at extraction time by D7 patterns) are evaluated by `Constraint.evaluate()` after unit normalisation; descriptive requirements go through `EvidenceMatcher` – one batched text-embedding-3-small call for all requirement texts and passages, cosine top-5 per model in NumPy, one batched cross-encoder rerank, sigmoid to 0–1, rating by thresholds. All rows are computed first and then replace the old ones in one transaction; overrides are carried over. The matrix shows the percentage per model and NC rows in red with "Disqualification risk"; the engineer can override any rating with a mandatory note and export the matrix to .xlsx in /Approved.

Bid tasks (Module 17, added to Phase 1 on 10 December 2026, web only). When the engineer confirms the closing date (and whenever checklist items are added afterwards) `BidTaskGenerator` creates one Pending task per checklist item without a task, due a configured 14 days before the closing date; a due date already passed is moved to the midpoint between now and the closing date (Table 2.55). Engineers and Org Admins add tasks, assign them and change due date and status along Figure 3.53; every change is written to the audit log. A daily job inside the API (`DailyJobRunner` -> `TaskDeadlineCheck`, at start-up and every 24 h) moves incomplete past-due tasks to Overdue and writes one in-app alert to the assignee on entry, plus one "due soon" alert when a task comes within 2 days of its due date. Alerts hold only the event type, the project and a link (SEC-12). Push and email delivery (Module 18) are not built (decisions I83-I88).

## 2. Algorithms

### Algorithm 1 – Zero-shot section classification (FR-1.3, D3)
`SectionClassifier.classify()` in `backend/app/ai/section_classifier.py`; label wording in `backend/config/section_labels.json`.

Input: the sections produced by the splitter, each with a heading and a body; the five categories C = {technical, commercial, financial, legal, presales} with one descriptive wording w(c) each; the hypothesis template H = "This section of a telecom tender document is about {}."; the limits `input_chars` (1 200), `max_tokens` (256) and `batch_size` (16).
Output: for every section, one category and its confidence score (0–1).

1. If there are no sections, return an empty list.
2. Load facebook/bart-large-mnli as a transformers `zero-shot-classification` pipeline on the CPU (once, when the API starts, then cached in memory; I89).
3. For each section s:
   1. text ← heading(s) + newline + body(s).
   2. Keep the first `input_chars` characters of text, tokenise them and keep at most `max_tokens` tokens; decode back to text x(s).
4. For every input x(s) and every category c, form the premise–hypothesis pair (x(s), H with w(c) inserted). The pairs are processed in batches of `batch_size`.
5. For each pair, the NLI model gives logits for contradiction, neutral and entailment; take the entailment logit e(s, c).
6. For each section, apply softmax over the five entailment logits: p(c | s) = exp(e(s, c)) / Σ_c' exp(e(s, c')).
7. category(s) ← argmax_c p(c | s); confidence(s) ← max_c p(c | s).
8. Return [(category(s), confidence(s))] in section order.

After classification, the engineer can re-label any section (FR-1.8); the correction is stored and audited.

### Algorithm 2 – Rule-based compliance evaluation with unit normalisation, and the compliance percentage (FR-3.3, FR-3.4, D7, D8)
`ConstraintParser.parse()`, `Constraint.evaluate()`, `Constraint.normalise()`, `Specification.value_of()` and `ComplianceMatrix.percentage()` in `backend/app/domain/`; units in `backend/config/unit_table.json`.

Input: a requirement sentence r; a confirmed specification S of one proposed model (parameters with label, value, unit, optional flag); the unit table U (alias → unit with dimension and factor to the dimension's base unit); the tolerance τ (`PROPBOT_PC_TOLERANCE`, 0.10).
Output: a rating in {FC, PC, NC} with reason and evidence; per model, the compliance percentage.

Constraint extraction (done once, when requirements are extracted):
1. Search r for a number directly followed by a unit alias of U. If found:
   1. Look in the 40 characters before the number for an operator phrase ("at least", "minimum", "≥", "not exceed", …); if none is found, use the default operator of the unit's dimension (for example ≤ for latency, ≥ otherwise).
   2. The parameter is the words right after the value (when no operator was found before it) or the words before the operator, cut at stop words and units.
   3. Return Constraint(parameter, operator, value, unit).
2. Else, if r contains a boolean cue (support, comply, compliant, capable, equipped with, provide, include) and a configured feature phrase (for example "dual power supply" → redundant power supply), return Constraint(feature, boolean).
3. Else return none: the requirement is descriptive and is rated by Algorithm 3.

Evaluation of a constraint k against S:
4. If k is boolean:
   1. Find the parameter of S whose label best overlaps k.parameter (Jaccard overlap of significant words); if there is none, return NC "parameter missing".
   2. If the parameter is optional, or its value mentions optional/licence/add-on/module, return PC.
   3. If the value is true, yes, supported, included, available or a positive number, return FC; otherwise return NC.
5. Otherwise (numeric) normalise k: convert k.value from k.unit to the base unit of its dimension: value_base = value × factor(unit) / factor(base).
6. Candidates ← parameters of S whose unit has the same dimension and whose value is numeric.
7. Choose the candidate with the highest word overlap with k.parameter. If the best overlap is 0, accept it only when it is the only candidate of that dimension; otherwise return NC "parameter missing".
8. Convert the chosen value to the base unit: actual = value × factor(unit) / factor(base).
9. Compute the relative shortfall g:
   - for ≥: g = (required − actual) / |required|
   - for ≤: g = (actual − required) / |required|
   - for =: g = |actual − required| / |required|
   (when required = 0 the absolute difference is used).
10. If g ≤ 0, rating ← FC; else if g ≤ τ, rating ← PC; else rating ← NC.
11. If rating = FC but the parameter is optional (only through a module or licence), rating ← PC.
12. Return the rating, the reason ("Required ≥ 480 Gbps; the model provides 460 Gbps. Short by 4.2 %, within the 10 % tolerance.") and the evidence (specification parameter, datasheet page when known).

Compliance percentage of a model m (FR-3.4):
13. Let R_m be the rows of m (one per accepted requirement), with the engineer's override applied where present.
14. If R_m is empty, the percentage is undefined (shown as "–").
15. Otherwise percentage(m) = (#FC + 0.5 × #PC) / |R_m| × 100, rounded to one decimal.

### Algorithm 3 – Descriptive requirement matching with retrieval and reranking (FR-3.9, FR-3.10, D9)
`ModelPassageSource`, `PassageSplitter`, `EvidenceMatcher.match()`, `Reranker.score()` and `ComplianceRow.rate_by_evidence()`.

Input: the descriptive accepted requirements q_1 … q_n (no constraint); for each compared model m, its datasheet text per page and its specification parameters; settings chunk size 600, overlap 80, top-k 5, reranker batch 32, thresholds θ_FC = 0.70, θ_PC = 0.50, θ_review = 0.50.
Output: for each (q_i, m), a rating, the evidence passage, the match score and the needs-review flag.

1. For each model m, build its passages P_m:
   1. Split each datasheet page with RecursiveCharacterTextSplitter (600 characters, 80 overlap); reference "Datasheet p.N".
   2. Add every specification parameter as the text "label: value unit"; reference "Specification".
2. Embed all requirement texts and all passages of all models together with text-embedding-3-small (one request list, sent in API calls of at most 256 texts); L2-normalise every vector.
3. Similarity matrix Sim = Q · Pᵀ (cosine similarity, because the vectors are normalised).
4. For each requirement q_i and each model m: candidates C(i, m) ← the k = 5 passages of P_m with the highest Sim(q_i, p).
5. Rerank all candidate pairs (q_i, p) of all requirements and models in one call to cross-encoder/ms-marco-MiniLM-L-6-v2 (batch size 32), which returns a raw relevance logit z.
6. score(q_i, p) = σ(z) = 1 / (1 + e^(−z)).
7. best(i, m) ← the candidate with the highest score.
8. Rate each (q_i, m):
   1. If m has no passage (best is none): rating ← NC, reason "No datasheet passage was found", needs_review ← true.
   2. Otherwise, with s = score(best): rating ← FC if s ≥ θ_FC; PC if θ_PC ≤ s < θ_FC; NC if s < θ_PC.
   3. evidence ← reference · "passage text"; match_score ← s; needs_review ← (s < θ_review).
9. Record the embedding tokens against the organisation, project and feature "compliance_matching" (OPS-3).

All rows of Algorithms 2 and 3 are computed before anything is stored; the previous matrix is then replaced in one transaction, and a failure leaves it unchanged (REL-6).

## 3. Models used
| Model | Version | Where | Purpose | Key parameters |
|---|---|---|---|---|
| facebook/bart-large-mnli | Hugging Face Hub, transformers 4.47.1 `pipeline("zero-shot-classification")` | local CPU (SI-5) | Section classification into the five categories (FR-1.3) | hypothesis "This section of a telecom tender document is about {}.", 5 descriptive labels, input = heading + first 1 200 chars cut to 256 tokens, batch size 16, top label wins, its score stored as `confidence` |
| gpt-4o-mini | OpenAI API, openai 1.58.1 | cloud | Structured extraction of submission documents for the checklist (FR-2.1) | `beta.chat.completions.parse` with a Pydantic `response_format`, timeout 60 s, one retry, ≈ 12 000 characters per call, 4 parallel calls; tokens recorded per organisation/project/feature in `ai_usage` |
| text-embedding-3-small | OpenAI API, openai 1.58.1 | cloud | Embeddings of descriptive requirements and datasheet passages (FR-3.9) | 1536 dimensions, batches of 256 texts, cosine similarity in memory, top-k 5 per model |
| cross-encoder/ms-marco-MiniLM-L-6-v2 | sentence-transformers 3.3.1 `CrossEncoder` | local CPU (SI-5) | Reranking of candidate evidence passages (FR-3.9) | raw logit → sigmoid (0–1), batch size 32; FC ≥ 0.70, PC ≥ 0.50, else NC; needs review < 0.50 or no passage |
| en_core_web_trf | spaCy 3.8.3 | local CPU (SI-5) | NER (CARDINAL/QUANTITY/DATE/TIME), sentence split, lemmas and dependency parse; EntityRuler (`overwrite_ents`, before `ner`) for EQUIPMENT and PROTOCOL phrases (FR-1.4, FR-1.5, FR-1.9, FR-1.10) | patterns from `config/equipment_patterns.json`, token `LOWER` match |

## 4. Evaluation
The harness in `backend/evaluation/` measures QUA-1 to QUA-3 with the production components (splitter, zero-shot classifier, checklist extractor, ConstraintParser and `Constraint.evaluate`). It never creates labels or results. Full instructions and input formats are in `backend/evaluation/README.md`.

| Step | Command | Input (from the team) | Output |
|---|---|---|---|
| Section export | `python -m evaluation export-sections <rfps…> --output sections.csv` | benchmark RFPs (PDF/DOCX) | CSV with an empty `category` column to label |
| QUA-1 | `python -m evaluation qua1 sections.csv` | labelled sections | accuracy, macro-F1, per-category precision/recall/F1/support, sections and RFPs tested, `confusion_matrix.csv`/`.png`, `predictions.csv` |
| QUA-2 | `python -m evaluation qua2 --rfp-dir rfps --answer-key answer_key.csv` | RFPs and answer key (`rfp_file, document_name`) | recall and precision per RFP, means, pooled values, RFPs meeting the targets, tokens used, `items.csv` |
| QUA-3 | `python -m evaluation qua3 --cases cases.csv --specifications specs.csv` | labelled cases and specifications | agreement over rule-evaluated cases, cases not parsed as a constraint, `cases.csv`, confusion matrix |

Every run writes `<results-dir>/<UTC timestamp>-qua1|qua2|qua3/run.json` with the input file hashes, model names and downloaded revisions, package versions, rule-file hashes and the summary. Numbers in Chapter 4 are copied only from these files.

Definitions used:
- Accuracy = correct / sections tested. Per-category recall = correct in the category / labelled in the category. Macro-F1 = mean F1 over the categories that occur in labels or predictions; a category with no correct prediction scores 0.
- QUA-2 matching: names are compared after `DocumentName.key()` (lower case; every run of characters other than letters and digits becomes one space). An answer-key entry may list alternatives with `|`. Matching is one-to-one in answer-key order. Recall = matched / answer-key entries, precision = matched / extracted items, both per RFP (targets 0.90 and 0.80).
- QUA-3 agreement = ratings equal to the label / rule-evaluated cases. Cases that the parser does not turn into a constraint are reported separately.

Benchmark data preparation (before the measurements): `python -m evaluation.benchmark_data <command>` (no model or API key needed).

| Command | Purpose |
|---|---|
| `split` | Stratified development/test split with a fixed seed (42) of the usable RFPs of `data/inventory.csv`; copies the files to `data/rfps/dev|test/<rfp_id>.<ext>` and writes `data/split.csv`. At most 2 RFPs of a client go to development, at least 1 stays in test, development has at most 7 RFPs. |
| `export-labelling-sections` | One sheet `<rfp_id>_sections.csv` per test RFP (section number, heading, first 300 characters, page, empty category) with the production splitter; no predicted category. An RFP with more than 30 sections gets a seeded sample of 30 on the sheet and the full list in `--full-dir` (I73). |
| `agreement` | Percent agreement and Cohen's kappa of two labellers' files (`…_A.csv`, `…_B.csv`) and a CSV of every item to resolve (label differs, label missing, item in one file only). |
| `check-specifications` | Finds the quotation of every drafted specification row on its cited datasheet page. |
| `export-verified-specifications` | Writes the rows the team marked `verified` in the import format of `python -m app.cli import-specifications`. |
| `map-models` | Suggests models for RFPs from the equipment type and the title in `inventory.csv` only. |
| `build-evaluation-inputs` | Builds `answer_key.csv` (QUA-2) and `qua3_cases.csv` (QUA-3) from the team's checklist sheets and case sheet. |

Cohen's kappa = (observed agreement - chance agreement) / (1 - chance agreement), where chance agreement is the sum over labels of the product of the two labellers' label frequencies; it is 1.0 when both always use one label. Protocol rules and decisions: `decisions.md` I66-I71, `labelling_guide.md`.

Results: not yet available. They depend on the team's labelled benchmark set (see progress.md, "Waiting for team data").

## 5. Security techniques
- Secrets only in environment variables; the API refuses to start with a JWT key shorter than 32 characters (SEC-6).
- Database: migrations run as `propbot_owner` in a one-shot container; the API connects as `propbot_app`, which has INSERT and SELECT only on `audit_logs` (FR-15.4, REL-2, D14).
- Transport: nginx terminates HTTPS with `ssl_protocols TLSv1.2 TLSv1.3`, HTTP redirects to HTTPS, HSTS header (SEC-10).
- Vault directory created with mode 0700 and owned by the non-root `propbot` service user (SEC-10).
- Authentication: email + password; bcrypt (cost 12, configurable) password hashes; password rule ≥ 10 characters with letters and digits (SEC-7).
- Sessions: HS256 JWT with claims `sub`, `typ`, `ver` (token version) and `exp`; 24 h lifetime; on every protected request the token type, signature, expiry, `is_active` and `token_version` are checked (FR-13.4). Deactivation increments `token_version`, so all earlier tokens fail on next use (FR-13.5). Tokens are kept in browser memory only.
- Links: invitation tokens (48 h, single use because activation sets a password and the token must match the current version), reset tokens (1 h, single use through a fingerprint of the current password hash in claim `pwf`) (FR-13.2, FR-13.6, SEC-4). Tokens travel in request bodies so they never appear in logs.
- Lockout: 5 failed sign-ins within a 15-minute window lock the account for 15 minutes; the lock is audited as ACCOUNT_LOCKED (SEC-7).
- Rate limiting: sliding one-minute window per client IP on sign-in, reset and activation (10/min, configurable) → HTTP 429 (SEC-8).
- RBAC: role → permission table (`app/domain/role_permissions.py`); a FastAPI dependency `require(permission)` refuses with 403 and only `{"detail": ...}` (FR-13.1, SEC-1).
- Tenant isolation: every repository of tenant data derives from `OrgScopedRepository`, which adds `org_id = <caller's org>` to every SELECT; ChromaDB collection `kb_<org_id>`; vault paths `/vault/<org_id>/…` with a containment check on every read (FR-12.2, SEC-3).
- Upload checks: size ≤ 50 MB, file signature must match the extension (PDF magic, PNG/JPG magic, Office ZIP with `word/document.xml` or `xl/workbook.xml`), ClamAV INSTREAM scan that fails closed, sanitised file name (SEC-9).
- RFP uploads: same checks; rejected files are never stored and the rejection is audited (UPLOAD_REJECTED); RFP text is never written to the application log.
- Audit: insert-only table enforced by grants; records written in the same transaction as the action (FR-15.1, FR-15.4).
- Client address behind the proxy: nginx overwrites `X-Forwarded-For` with the real client address and uvicorn trusts it (`--proxy-headers`), so the per-IP sign-in limit counts each client rather than the nginx container (SEC-8, decision I55).
- AI cost control: every OpenAI call's tokens are stored in `ai_usage` against organisation, project and feature. Each AI request first checks the organisation's usage in the current calendar month against `PROPBOT_AI_MONTHLY_TOKEN_BUDGET`: at 100 % it is refused with HTTP 429 while non-AI endpoints keep working, and the call that first reaches 80 % emails the active Org Admins (OPS-3, decision I52). A per-user limit of 10 AI requests per minute applies as well (SEC-8).
- RBAC review as a test: `test_rbac_matrix.py` reads the permission of every route from FastAPI's dependency tree, compares it with the reviewed table, and checks 403 for each of the five roles and 404 across organisations on every project route (SEC-1, SEC-3, decision I57).

## 6. External APIs/SDKs
| Name and version | Description | Purpose | Endpoint / function / class used |
|---|---|---|---|
| python-jose 3.3.0 | JOSE/JWT library | Sign and verify HS256 tokens | `jose.jwt.encode`, `jose.jwt.decode` |
| bcrypt 4.2.1 | Password hashing | Store password hashes | `bcrypt.hashpw`, `bcrypt.checkpw`, `bcrypt.gensalt` |
| ClamAV 1.4 (clamd) | Malware scanner daemon | Scan uploads before storage | TCP `zINSTREAM` command |
| smtplib (Python 3.11) | SMTP client | Invitation and reset emails | `smtplib.SMTP.send_message` |
| chromadb-client 0.5.23 | ChromaDB HTTP client | One collection per organisation | `HttpClient.get_or_create_collection` |
| email-validator 2.2.0 | Address validation | Request validation via Pydantic `EmailStr` | `EmailStr` |
| PyMuPDF 1.25.1 | PDF library | Raw text with font size and bold flag (FR-1.2); datasheet text and tables (FR-3.2); confusion-matrix PNG of the benchmark harness (QUA-1, QUA-3) | `fitz.open(stream=…)`, `Page.get_text("dict")`, `Page.get_text("text")`, `Page.find_tables()`, `Document.new_page`, `Page.draw_rect`, `Page.insert_textbox`, `Page.get_pixmap(dpi).save` |
| python-docx 1.1.2 | Word library | Paragraph text, heading styles and tables (FR-1.2) | `docx.Document`, `Paragraph.style.name`, `Table.rows` |
| LangGraph 0.2.60 | Graph orchestration | Two-stage parsing pipeline with parallel stage-2 branches | `StateGraph`, `add_node`, `add_edge(START/END)`, `compile().invoke()` |
| transformers 4.47.1 | Hugging Face pipelines | Zero-shot classification (FR-1.3) | `transformers.pipeline("zero-shot-classification", model=…, device=-1)` |
| spaCy 3.8.3 | NLP library | NER, EntityRuler, dependency parse (FR-1.4, FR-1.5) | `spacy.load`, `nlp.add_pipe("entity_ruler")`, `Doc.ents`, `Doc.sents`, `Token.dep_`, `Token.lemma_` |
| openai 1.58.1 | OpenAI Python SDK | GPT-4o-mini structured JSON extraction (FR-2.1), text-embedding-3-small embeddings (FR-3.9) and health check | `OpenAI(timeout=60, max_retries=1)`, `client.beta.chat.completions.parse(model, messages, response_format)`, `client.embeddings.create(model, input)`, `client.models.retrieve` |
| openpyxl 3.1.5 | Excel library | Formatted compliance matrix export (FR-3.7) | `Workbook`, `PatternFill`, `Font`, `Alignment`, `Worksheet.freeze_panes`, `Workbook.save` |
| sentence-transformers 3.3.1 | Cross-encoder wrapper | Passage reranking (FR-3.9) | `CrossEncoder(model, device="cpu", cache_dir=…)`, `CrossEncoder.predict(pairs, batch_size, activation_fct=Identity())` |
| langchain-text-splitters 0.3.4 | Text splitting | Datasheet passages (FR-3.9, D9) | `RecursiveCharacterTextSplitter(chunk_size, chunk_overlap).split_text` |
| NumPy 1.26.4 | Array maths | Cosine similarity and top-k of passages (D9) | `np.asarray`, `np.linalg.norm`, matrix product, `np.argsort` |
| httpx 0.28.1 | HTTP client | Container health check (OPS-2) and the PER-4 load test | `httpx.get`, `httpx.AsyncClient.post/get` |
| python-dateutil 2.9.0 | Date parsing | Closing date and time (FR-1.9) | `dateutil.parser.parse(…, dayfirst=True, fuzzy=True)` |

## 7. REST API endpoints
| Method | Path | Role | FR |
|---|---|---|---|
| GET | /health | none (internal) | OPS-2 |
| POST | /auth/login | public (rate limited) | FR-13.4, SEC-7, SEC-8 |
| GET | /auth/me | any signed-in user | FR-13.1, FR-13.4 |
| POST | /auth/forgot-password | public (rate limited) | FR-13.6 |
| POST | /auth/reset-password | public (rate limited) | FR-13.6 |
| POST | /auth/invitation | public (rate limited) | FR-13.2 |
| POST | /auth/activate | public (rate limited) | FR-13.2 |
| GET | /organisations | Super Admin | FR-12.3 |
| POST | /organisations | Super Admin | FR-12.1, FR-12.2 |
| GET | /organisations/{org_id}/logo | Super Admin | FR-12.1 |
| GET | /users | Org Admin | FR-13.1 |
| POST | /users/invitations | Org Admin | FR-13.2 |
| POST | /users/{user_id}/invitation | Org Admin | FR-13.2 |
| POST | /users/{user_id}/deactivation | Org Admin | FR-13.5 |
| GET | /audit-logs | Org Admin | FR-15.3 |
| GET | /audit-logs/action-types | Org Admin | FR-15.3 |
| GET | /audit-logs/export.csv | Org Admin | FR-15.5 |
| GET | /projects | all organisation roles | FR-9.3, PER-5 |
| GET | /projects/filter-options | all organisation roles | FR-9.3 |
| GET | /projects/{project_id} | all organisation roles | FR-9.1 |
| PUT | /projects/{project_id}/status | Org Admin, Presales Engineer | FR-9.6 |
| GET | /projects/{project_id}/timeline | Org Admin, Presales Engineer | FR-15.6 |
| GET | /projects/{project_id}/vault | all organisation roles | FR-9.1 |
| GET | /projects/{project_id}/vault/{folder} | all organisation roles | FR-9.1, FR-9.2 |
| GET | /projects/{project_id}/vault/{folder}/{file_name} | all organisation roles | FR-9.1, FR-9.5 |
| GET | /projects/{project_id}/tasks | all organisation roles | FR-17.3 |
| POST | /projects/{project_id}/tasks | Presales Engineer, Org Admin | FR-17.2, FR-17.5 |
| PUT | /projects/{project_id}/tasks/{task_id} | Presales Engineer, Org Admin | FR-17.2, FR-17.5 |
| GET | /tasks | all organisation roles | FR-17.3 |
| GET | /tasks/assignees | Presales Engineer, Org Admin | FR-17.2 |
| GET | /notifications | any signed-in user | FR-17.4 |
| PUT | /notifications/{notification_id}/read | any signed-in user | FR-17.4 |
| POST | /projects (multipart: project_name, telecom_client, file) | Presales Engineer | FR-1.1, FR-1.7, SEC-9 |
| GET | /projects/{project_id}/rfp | all organisation roles | FR-1.5–FR-1.7, FR-1.9 |
| POST | /projects/{project_id}/rfp/parsing | Presales Engineer | FR-1.7, REL-5 |
| GET | /projects/{project_id}/rfp/sections | all organisation roles | FR-1.3, FR-1.4 |
| PUT | /projects/{project_id}/rfp/sections/{section_id}/category | Presales Engineer | FR-1.8 |
| PUT | /projects/{project_id}/closing-date | Presales Engineer | FR-1.9, FR-17.1 |
| GET | /projects/{project_id}/requirements | all organisation roles | FR-1.10 |
| PUT | /projects/{project_id}/requirements/{requirement_id}/status | Presales Engineer | FR-1.10 |
| PUT | /projects/{project_id}/requirements/{requirement_id}/text | Presales Engineer | FR-1.10 |
| POST | /projects/{project_id}/requirements/merge | Presales Engineer | FR-1.10 |
| GET | /projects/{project_id}/checklist | all organisation roles | FR-2.1, FR-2.5 |
| POST | /projects/{project_id}/checklist | Presales Engineer (AI rate limited) | FR-2.1–FR-2.4, REL-5 |
| POST | /projects/{project_id}/checklist/items | Presales Engineer | FR-2.7 |
| PUT | /projects/{project_id}/checklist/items/{item_id}/mandatory | Presales Engineer | FR-2.2 |
| POST | /projects/{project_id}/checklist/items/{item_id}/collection (multipart, optional file) | Presales Engineer | FR-2.5, SEC-9 |
| GET | /projects/{project_id}/compliance | all organisation roles | FR-3.4, FR-3.5, FR-3.8, FR-3.10 |
| POST | /projects/{project_id}/compliance/models | Presales Engineer | FR-3.1, FR-3.2, FR-3.8 |
| DELETE | /projects/{project_id}/compliance/models/{model_id} | Presales Engineer | FR-3.8 |
| POST | /projects/{project_id}/compliance/models/{model_id}/datasheet (multipart) | Presales Engineer | FR-3.2, SEC-9 |
| PUT | /projects/{project_id}/compliance/models/{model_id}/parameters/{parameter_key} | Presales Engineer | FR-3.2 |
| POST | /projects/{project_id}/compliance/models/{model_id}/confirmation | Presales Engineer | FR-3.2 |
| POST | /projects/{project_id}/compliance/runs | Presales Engineer (AI rate limited) | FR-3.3, FR-3.4, FR-3.9, FR-3.10, REL-5, REL-6, PER-2 |
| PUT | /projects/{project_id}/compliance/rows/{row_id}/rating | Presales Engineer | FR-3.6 |
| POST | /projects/{project_id}/compliance/export | Presales Engineer | FR-3.7 |

## 8. Deployment
One `docker compose up` on a server with Docker Engine and the Compose plugin (OPS-4). Copy `.env.example` to `.env` and fill it in first.

| Container | Image / build | Purpose | Ports | Volumes |
|---|---|---|---|---|
| db | `postgres:15-alpine` | PostgreSQL 15; `deploy/postgres/01-create-app-role.sh` creates the restricted `propbot_app` role on first start | internal 5432 | `pgdata` |
| migrate | built from `backend/` (python:3.11-slim) | one-shot `python -m app.cli migrate`: Alembic upgrade as `propbot_owner`; the API starts only after it completes successfully | – | – |
| backend | built from `backend/` (python:3.11-slim, CPU PyTorch 2.5.1, spaCy `en_core_web_trf`) | FastAPI with uvicorn; on start it downloads missing local models (bart-large-mnli, ms-marco cross-encoder) into the `models` volume, then loads bart-large-mnli and spaCy in a background thread (I89); health check `python -m app.cli healthcheck` | internal 8000 | `vault`, `models`, `logs` |
| frontend | built from `frontend/` (node:20-alpine build → `nginx:1.27-alpine`) | React build served by nginx, HTTPS (TLS 1.2+), `/api/` proxied to the backend; a self-signed certificate is generated when none is mounted | 8443 (HTTPS), 8080 (redirect) | `certs` |
| chromadb | `chromadb/chroma:0.5.23` | vector store, collection per organisation | internal 8000 | `chroma` |
| clamav | `clamav/clamav:1.4` | clamd malware scan of uploads | internal 3310 | `clamav` |
| mailpit | `axllent/mailpit:v1.21` | local SMTP catcher for invitation, reset and budget emails (replace with a real SMTP server in production) | 8025 (web UI) | – |

All long-running containers use `restart: unless-stopped`. The backend stops PID 1, so that Docker restarts it, only after 5 consecutive failed health checks (REL-1, OPS-2; I78, I80).

Environment variables (names only; see `.env.example`):
- Secrets (SEC-6): `PROPBOT_OWNER_DB_PASSWORD`, `PROPBOT_APP_DB_PASSWORD`, `PROPBOT_JWT_SECRET`, `PROPBOT_OPENAI_API_KEY`, `PROPBOT_SMTP_PASSWORD`.
- Email: `PROPBOT_SMTP_HOST`, `PROPBOT_SMTP_PORT`, `PROPBOT_SMTP_USERNAME`, `PROPBOT_SMTP_USE_TLS`, `PROPBOT_PUBLIC_BASE_URL`.
- Tuning (OPS-5): `PROPBOT_AI_MONTHLY_TOKEN_BUDGET`, `PROPBOT_AI_BUDGET_WARNING_RATIO`, `PROPBOT_PC_TOLERANCE`, `PROPBOT_NEEDS_REVIEW_THRESHOLD`, `PROPBOT_DESCRIPTIVE_FC_THRESHOLD`, `PROPBOT_DESCRIPTIVE_PC_THRESHOLD`, `PROPBOT_RETRIEVAL_TOP_K`, `PROPBOT_PASSAGE_CHUNK_CHARS`, `PROPBOT_PASSAGE_CHUNK_OVERLAP`, `PROPBOT_CHECKLIST_CHUNK_CHARS`, `PROPBOT_CHECKLIST_PARALLEL_CALLS`, `PROPBOT_BCRYPT_ROUNDS`, `PROPBOT_AUTH_RATE_LIMIT_PER_MINUTE`, `PROPBOT_AI_RATE_LIMIT_PER_MINUTE`, `PROPBOT_TASK_CHECKLIST_ITEM_OFFSET_DAYS`, `PROPBOT_TASK_DEADLINE_ALERT_DAYS`, `PROPBOT_TASK_CHECK_INTERVAL_HOURS`, `PROPBOT_PRELOAD_MODELS`.
- AI provider (temporary development deviation from CON-3, I76; leave unset for OpenAI): `PROPBOT_LLM_API_KEY`, `PROPBOT_LLM_BASE_URL`, `PROPBOT_LLM_MODEL`, `PROPBOT_LLM_TOKENS_PER_MINUTE`, `PROPBOT_LLM_REASONING_EFFORT`, `PROPBOT_EMBEDDING_PROVIDER`.
- Health check: `PROPBOT_HEALTH_FAILURES_BEFORE_RESTART`.
- Optional in the container environment: `PROPBOT_WORKERS` (uvicorn workers, default 1), `PROPBOT_FORWARDED_ALLOW_IPS` (default `*`). Every other field of `app/core/settings.py` can also be set as `PROPBOT_<FIELD_NAME>`.

First start:

```bash
cp .env.example .env            # fill in the passwords, JWT secret and OpenAI key
docker compose up -d --build
docker compose exec backend python -m app.cli create-super-admin --email <email> --name "<name>"
```

The application is then at `https://<server>:8443`. The first start downloads the local models and the ClamAV signatures, so it takes longer than later starts.

PER-4 load test: `docker compose exec backend python -m loadtest --org-id <uuid> --output /var/log/propbot/loadtest` (see `backend/loadtest/README.md`). Only numbers from its `summary.json` are reported.

## 9. Deviations and decisions
All decisions are in `decisions.md`: D1–D15 from the kickoff, I1–I64 taken during implementation (I63 was merged into I8), each marked "taken" or "needs team confirmation". The main differences from the approved design are:
- Data model: operational columns were added beyond the data dictionary (I1, I2). Proposed models belong to the organisation rather than to one project (I45).
- Out-of-phase steps left out: the Notification step of Figures 3.30/3.46 (Module 18) and the EvaluationSheet step of Figure 3.28 (Module 4). The project-status guard "[submission package stored]" is not checked because Module 10 is out of scope (I3).
- Screens that differ from their mockups: W-05 (I20), W-06/W-09 layout (I38), W-11 bulk upload and banner (I43), W-14 one rating column per model (I51), W-25 similar projects (I21), W-26 columns (I22), W-34 (I13), W-36 without "Reactivate" (I12), W-37 with a name field (I11).
- Access: an extra permission `view_project_timeline` (I24); Read-only users start on the vault search (I25); a project is created by uploading its RFP (I27).
- Libraries: shadcn/ui components written by hand in the Tailwind v3 style (I7); PyMuPDF draws the evaluation PNG instead of a plotting library (I8); the spaCy model is installed with `spacy download` (I6).
- Fixes found in hardening: client IP behind nginx (I55); tuning variables passed to the container (I56).
- Open for the team: the PER-4 result on the reference server and the bcrypt cost (I58), the evaluation definitions (I59–I62), and all other rows marked "needs team confirmation".
