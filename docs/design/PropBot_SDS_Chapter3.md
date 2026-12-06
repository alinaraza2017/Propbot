> Approved Chapter 3 (Software Design Specification) of the PropBot report, converted to Markdown for implementation. Figure files that belong to this implementation phase are in `diagrams/`; the others are only named.

# Chapter 3: Design and Architecture

This chapter turns the requirements of Chapter 2 into a design that can be built. Section 3.1 presents the system architecture at three levels of detail: a line-and-box view of the main components, a conceptual architecture with technologies and security mechanisms, and a summary table of components. Section 3.2 names and defends the internal architecture style. Section 3.3 gives the object-oriented design models, use case by use case: activity diagrams, class diagrams, sequence diagrams and state transition diagrams. Section 3.4 describes the data design: the relational schema, its entity relationship diagrams, the data dictionary, the vector store and the file vault. Every model is followed by a short description of its purpose and its key elements, and every model refers back to the functional requirements (FR-x.y) and screens (W-xx, M-xx) of Chapter 2.

## 3.1 System Architecture Overview

This section describes the external architecture of PropBot: the major components, where each one runs, the technologies it uses, and how control and data move between components. It is a macro-level view for stakeholders; the internal decomposition of the backend into layers is given in Section 3.2.

### 3.1.1 Purpose

The purpose of the architecture overview is to show the big picture of the system in one place: which component is responsible for which part of the RFP-to-submission workflow, which components depend on external services, and where the security mechanisms of Section 2.7.4 are applied.

### 3.1.2 Line and Box Diagram

Figure 3.1 shows only the main components of PropBot and the relationships between them. As required for a line-and-box diagram, components are connected by plain lines that show which components work together; the diagram does not show the direction of data flow, and the database is deliberately left out because it is a storage resource rather than a functional component (the data stores are covered in Figure 3.2 and Section 3.4).

The two client applications, the web application and the Android-first mobile application, both connect only to the API Gateway and Security component, which authenticates every request and checks the user’s role before any application service is reached. The gateway is also linked to the Malware Scanner, because every uploaded file is checked at this boundary (SEC-9). The ten application services are attached to the gateway through a common line: RFP Analysis (Module 1), Checklist and Evaluation (Modules 2 and 4), Compliance Engine (Module 3), Proposal Generator and Review (Module 6), Deliverables (Modules 5, 7 and 8), Knowledge Base (Module 11), Submission Packaging (Module 10), Project Vault (Module 9), Tasks and Notifications (Modules 17 and 18) and Administration and Audit (Modules 12 to 16). Submission Packaging is also linked directly to the Project Vault, where every built package is stored.

The seven services that use artificial intelligence share one AI Processing Pipeline, which is the only component that talks to the local AI models (section classifier, entity extractor and reranker) and to the OpenAI API. Keeping these links in one place means that model calls, time-outs and retries (REL-5) are handled once. Tasks and Notifications is linked to the Push Notification Service, and Administration and Audit to the Email Service used for invitations and password resets.

![Figure 3.1: Line and Box Diagram of PropBot](diagrams/f_linebox.png)

*Figure 3.1: Line and Box Diagram of PropBot*

### 3.1.3 Conceptual Architecture

Figure 3.2 is the conceptual architecture of PropBot. It extends Figure 3.1 with the technology used by each component, the data layer, the deployment boundary and the direction of the main control and data flows (arrows).

Users work with the web application (React 18, Vite, TailwindCSS and shadcn/ui) or the mobile application (React Native with Expo). Both clients call the backend over HTTPS with TLS 1.2 or later, sending a JWT bearer token with every protected request (CI-1); the live running score of Module 4 is pushed back to the web client over a WebSocket connection (CI-3). Everything inside the dashed boundary runs as Docker containers on the company’s own server (CON-7).

Each request first passes through the security services: JWT authentication with a 24-hour expiry and token-version check (FR-13.4), the RBAC middleware that enforces the five fixed roles and returns no data on refusal (FR-13.1, SEC-1), the rate limiter (SEC-8) and upload validation with file-signature checking and ClamAV scanning (SEC-9). Only then does the request reach the FastAPI application services, grouped by module. Services that need AI call the AI Processing Pipeline, which is orchestrated with LangGraph and LangChain; the classifier, entity extractor and reranker run locally (SI-5), while generation and embedding calls go to the OpenAI API over HTTPS (SI-1). Application services store structured data in PostgreSQL 15 through SQLAlchemy, embeddings in ChromaDB, and files in the project vault; all three stores are scoped by org_id (FR-12.2) and are backed up daily to a separate disk (REL-7). Alerts leave the server through the push service (SI-4) and the SMTP email service (CI-2).

![Figure 3.2: Conceptual Architecture of PropBot](diagrams/f_concept.png)

*Figure 3.2: Conceptual Architecture of PropBot*

### 3.1.4 Technologies and Services

Table 3.1 lists each architectural component with its responsibility, the technology used and the security mechanism applied to it.

**Table 3.1: Technologies, Components and Security Mechanisms Used in the System Architecture**

| Component | Description | Technology Used | Security Mechanism |
|---|---|---|---|
| Web Application | Screens W-01 to W-47 for engineers, reviewers, read-only users and administrators | React 18, Vite 5, TailwindCSS 3, shadcn/ui, TipTap, Recharts, Axios | HTTPS only; JWT kept in memory; role-filtered navigation; input validation |
| Mobile Application | Screens M-01 to M-14 for approvals, document capture, tasks and alerts (Android-first) | React Native, Expo, Expo Camera | Same JWT and RBAC as the web client; self-approval rule applied on the server (FR-18.3) |
| API Gateway and Security | Single entry point; authenticates, authorises, rate-limits and validates every request | FastAPI middleware, python-jose (HS256), bcrypt/Argon2, ClamAV | JWT with 24 h expiry and token version; RBAC; lockout after 5 failures; rate limits; file-signature and malware checks |
| Application Services | Business logic of Modules 1 to 18 (RFP analysis, checklist, compliance, proposal, deliverables, packaging, tasks, administration) | Python 3.11, FastAPI, Uvicorn, Pydantic v2 | Server-side business rules (FR-2.6, FR-6.8, FR-10.7, FR-13.3); every query scoped by org_id |
| AI Processing Pipeline | Orchestrates classification, extraction, retrieval, reranking and generation | LangGraph, LangChain, Hugging Face Transformers, spaCy, sentence-transformers | Local models keep text on the server; 60 s time-out and retry; token budget per organisation (OPS-3) |
| OpenAI API | Structured extraction, section generation and embeddings | GPT-4o-mini, text-embedding-3-small | API key in environment variables only (SEC-6); HTTPS; no data stored by PropBot outside the server |
| Relational Database | System of record for users, projects, requirements, outputs and the audit log | PostgreSQL 15, SQLAlchemy, Alembic | Row scoping by org_id; audit_logs insert-only (FR-15.4); daily backup kept 14 days |
| Vector Store | Embeddings of knowledge-base chunks and past project summaries | ChromaDB (local container) | One collection per organisation; deleted documents removed with their vectors (SEC-11) |
| Project Vault | Permanent per-project folders for RFPs, drafts, approved outputs and submission packages | Server file system, Python zipfile, openpyxl, python-docx | Paths scoped by org_id/project_id; readable only by the PropBot service account (SEC-10) |
| Notification Services | Push alerts to the mobile app; invitation and reset emails | Expo Push / Firebase Cloud Messaging, SMTP | Push content limited to event type, project name and link (SEC-12); signed, time-limited email links |

## 3.2 Architecture Style / Pattern

PropBot uses a layered architecture inside a client-server system. The two clients form the presentation layer; the backend is decomposed into an API and security layer, an application (business logic) layer, and an infrastructure layer made of two blocks, AI Processing and Integration, and Data Access and Storage. Figure 3.3 maps the components of PropBot onto these layers.

![Figure 3.3: Layered Architecture of PropBot](diagrams/f_layers.png)

*Figure 3.3: Layered Architecture of PropBot*

### 3.2.1 Layers and Their Interactions

A request always travels down the layers and the response travels back up. The presentation layer only displays data and collects input; it never applies a business rule on its own. The API and security layer turns HTTP requests into calls on the application layer only after the token, the role and any uploaded file have been checked. The application layer holds the domain classes of Section 3.3.2 and enforces every business rule. It calls the AI block when a step needs a model and the data block to read or write state. The AI block reaches stored vectors and files only through the data block, so the org_id scoping of FR-12.2 is applied in one place. Table 3.2 summarises the responsibility of each layer.

**Table 3.2: Layers of the PropBot Architecture**

| Layer | Main Components | Responsibility | Requirements Supported |
|---|---|---|---|
| Presentation | Web application (React), mobile application (React Native) | Show data and collect user input; show progress for long operations; filter screens by role | Section 2.8.1, USE-3, USE-4, FR-18.2 |
| API and Security | REST routers, WebSocket endpoint, JWT authentication, RBAC middleware, rate limiter, upload validation | Authenticate and authorise every request; reject invalid input and files before business logic runs | FR-13.1, FR-13.4, SEC-1, SEC-2, SEC-8, SEC-9, CI-1, CI-3 |
| Application (Business Logic) | Services for Modules 1 to 18 built on the domain classes of Figures 3.22 to 3.25 | Run the RFP-to-submission workflow and enforce all business rules on the server | FR-2.6, FR-3.3, FR-4.4, FR-6.8, FR-10.7, FR-13.3, FR-17.1 |
| Infrastructure: AI Processing and Integration | LangGraph orchestrator, section classifier, entity extractor, reranker, LLM and embedding client, document exporter, diagram renderer, notification gateway | Wrap every model and external service behind one interface with time-outs, retries and logging | FR-1.3, FR-1.4, FR-3.9, FR-6.5, FR-5.5, REL-5, REL-6, OPS-3 |
| Infrastructure: Data Access and Storage | SQLAlchemy repositories, PostgreSQL 15, ChromaDB, project vault | Persist and retrieve all data, always scoped by org_id; apply database-level rules | FR-9.1, FR-9.3, FR-12.2, FR-15.4, REL-7 |

### 3.2.2 Rationale for the Layered Style

The layered style was chosen because it directly supports the quality attributes that matter most for PropBot:

- Security that cannot be bypassed. Self-approval prevention, submission blocking and the readiness check must hold even when the user interface is bypassed (SEC-5, REL-3, REL-4). In a layered design these rules live in the application layer behind the security layer, so every request from the web app, the mobile app or a direct API call passes through the same checks.
- One backend for two clients. The web and mobile applications share the same API, authentication and roles (FR-18.1). Because the presentation layer contains no business logic, the mobile app adds screens without duplicating rules.
- Isolation of AI and external services. Models and the OpenAI API can fail or change. Placing them in a separate infrastructure block lets the application layer keep the last saved output when an AI step fails (REL-5, REL-6) and allows a model to be replaced without touching business logic.
- Data isolation in one place. Every repository adds the org_id filter, so multi-tenant isolation (FR-12.2, SEC-3) is enforced by the data block rather than by every service separately.
- Fit to the team and the deployment. A three-member team can build, test and deploy one layered FastAPI application with Docker Compose on a single company server (CON-7, OPS-4), and each layer can be unit-tested on its own.

Two alternative styles were considered and rejected, as shown in Table 3.3.

**Table 3.3: Architecture Styles Considered**

| Style | Why it was not chosen for PropBot |
|---|---|
| Microservices | Separate deployable services per module would need service discovery, inter-service authentication and distributed transactions. This adds operational load that a single on-premises server and a three-member team cannot justify, and the audit rule that an action and its audit record are saved together (Table 2.52) is far simpler inside one database transaction. |
| MVC (server-rendered) | PropBot has two separate clients that consume a JSON API, so view rendering does not belong on the server. MVC also does not give a separate place for the AI and integration components, which need their own time-out and retry handling. |

## 3.3 Design Models

PropBot is designed with an object-oriented approach, so the design is expressed with activity diagrams, class diagrams, sequence diagrams and state transition diagrams. Data flow diagrams are not used, because they belong to the procedural approach. Following the guidelines, the models focus on core workflows and critical processes. Activity and sequence diagrams are given for the 18 non-trivial main use cases of Figure 2.1. The three remaining main use cases are basic sign-in or view operations: User Authentication, View Audit Log and View Analytics. Their behaviour is covered by the User Account state diagram (Figure 3.47), the event–response tables of Section 2.5.2 and the data design of Section 3.4.

Table 3.4 maps each use case to its design models, so that every use case can be traced from Figure 2.1 to its activity diagram, its sequence diagram and the classes that implement it.

**Table 3.4: Use Case to Design Model Traceability**

| Use Case | Activity Diagram | Sequence Diagram | Main Classes | Functional Requirements |
|---|---|---|---|---|
| Upload RFP | Figure 3.4 | Figure 3.27 | Project, RFPDocument, RFPSection, ExtractedEntity, Requirement | FR-1.1–1.11, FR-17.1 |
| Manage Checklist | Figure 3.5 | Figure 3.28 | Project, ChecklistItem, EvaluationSheet | FR-2.1–2.7, FR-18.4 |
| Track Evaluation Score | Figure 3.6 | Figure 3.29 | EvaluationSheet, ScoringCriterion, Notification | FR-4.1–4.6 |
| Generate Compliance Matrix | Figure 3.7 | Figure 3.30, Figure 3.31 | ComplianceMatrix, ComplianceRow, Requirement, Constraint, Specification | FR-3.1–3.10 |
| Generate Proposal | Figure 3.8 | Figure 3.32, Figure 3.33 | Proposal, ProposalSection, KnowledgeChunk | FR-6.1–6.12, FR-11.3 |
| Approve Proposal | Figure 3.9 | Figure 3.34 | ProposalSection, Review, User, Proposal | FR-6.8, FR-13.3, FR-18.3 |
| Generate BOQ | Figure 3.10 | Figure 3.35 | BOQ, BOQLine, BOQTemplate | FR-7.1–7.5 |
| Generate HLD Diagram | Figure 3.11 | Figure 3.36 | HLDDiagram, NetworkDevice | FR-5.1–5.7 |
| Generate Responsibility Matrix | Figure 3.12 | Figure 3.37 | ResponsibilityMatrix, ResponsibilityRow, ResponsibilityTemplate | FR-8.1–8.4 |
| Build Submission Package | Figure 3.13 | Figure 3.38 | SubmissionPackage, SubmissionFile, ReadinessIssue | FR-10.1–10.7, FR-2.6 |
| Manage Tasks | Figure 3.14 | Figure 3.39 | Project, Task, Notification | FR-17.1–17.5, FR-18.5 |
| Upload Past Proposal | Figure 3.15 | Figure 3.40 | KnowledgeDocument, KnowledgeChunk | FR-11.1, FR-11.2, FR-11.4 |
| Search Project Vault | Figure 3.16 | Figure 3.41 | Project, User, KnowledgeDocument | FR-9.1–9.7, FR-18.7 |
| Manage Accounts | Figure 3.17 | Figure 3.42 | User, AuditLog | FR-13.1, FR-13.2, FR-13.5 |
| Manage Templates | Figure 3.18 | Figure 3.43 | Template, BOQTemplate, ResponsibilityTemplate | FR-8.5, FR-14.1–14.3 |
| Manage Knowledge Base | Figure 3.19 | Figure 3.44 | KnowledgeDocument | FR-11.5, FR-11.6 |
| Manage Organisations | Figure 3.20 | Figure 3.45 | Organisation, User | FR-12.1–12.3 |
| Receive Notifications | Figure 3.21 | Figure 3.46 | Notification | FR-4.5, FR-17.4, FR-18.6 |

### 3.3.1 Activity Diagrams

Each activity diagram is derived from one use case and expresses the actions of the real process, not the navigation between screens. Swimlanes show who performs each action: an actor, or PropBot itself. Decisions use the UML decision node: an empty diamond whose outgoing flows carry guard conditions in square brackets. Merge nodes join the branches again. Fork and join bars show actions that run in parallel, and the bull’s-eye marks the end of the activity.

Figure 3.4 shows how an RFP enters the system (FR-1.1 to FR-1.11). The engineer submits the document. PropBot checks its type, size and content for malware, and a rejected file ends the activity with its reason reported. An accepted file is stored in the /RFP folder of the project vault and its text is extracted. The client format decides whether client-specific or generic parsing rules are applied (FR-1.6). After the sections are classified into the five categories, four extraction steps run in parallel: equipment and specifications, delivery scope, requirements with their IDs, and the closing date. The engineer then corrects section labels and accepts, edits, merges or rejects requirements (FR-1.8, FR-1.10). The closing date is entered by hand only when it was not found (FR-1.9). Finally PropBot generates the bid tasks (FR-17.1) and records the audit event.

![Figure 3.4: Activity Diagram – Upload RFP](diagrams/a01_upload_rfp.png)

*Figure 3.4: Activity Diagram – Upload RFP*

Figure 3.5 shows how the submission checklist is built and completed (FR-2.1 to FR-2.7, FR-18.4). PropBot extracts the required documents, marks each one mandatory or optional from its modal verb (“shall”, “must” and “should” mean mandatory, “may” means optional), assigns a responsible team and sets the counts. The engineer then repeats a loop until no item is outstanding. If a needed document is missing from the list, a custom item is added. Each document is attached, from a file or from the phone camera. PropBot validates and scans the file. A valid file is stored, the item is marked collected, the counts are updated and the running evaluation score is recomputed (FR-4.4); a rejected file only records its reason.

![Figure 3.5: Activity Diagram – Manage Checklist](diagrams/a02_manage_checklist.png)

*Figure 3.5: Activity Diagram – Manage Checklist*

Figure 3.6 covers the Technical Evaluation Criteria Analyser (FR-4.1 to FR-4.6). PropBot looks for the scoring table in the RFP. If none is found, the activity ends with the message that no evaluation criteria were detected (FR-4.6). Otherwise the criteria, marks and thresholds are extracted, and PropBot suggests the checklist item that evidences each criterion; the engineer confirms or changes these links. The running score is then recomputed every time a checklist item is ticked. It counts the marks of criteria whose linked item has been collected. A warning is raised whenever the score falls below the qualifying threshold (FR-4.5).

*Figure 3.6: Activity Diagram – Track Evaluation Score (diagram not included: outside this implementation phase)*

Figure 3.7 shows the compliance evaluation (FR-3.1 to FR-3.10). The engineer enters up to three models per equipment category. Each specification comes from the internal database or, if the model is not there, from an uploaded OEM datasheet. Either way, the engineer must confirm the parameters (FR-3.2). The loop then rates every requirement. A numeric or boolean requirement is converted into a constraint, its units are normalised, and it is rated FC, PC or NC by rule (FR-3.3). A descriptive requirement is rated using the top-ranked datasheet passage as evidence (FR-3.9). Reason, evidence and match score are stored for every row. After the loop, low-confidence rows are marked “needs review” (FR-3.10), the percentage is calculated per model (FR-3.4), and NC rows are labelled and counted in a notification. The engineer may override a rating only with a justification (FR-3.6).

![Figure 3.7: Activity Diagram – Generate Compliance Matrix](diagrams/a04_compliance.png)

*Figure 3.7: Activity Diagram – Generate Compliance Matrix*

Figure 3.8 shows Retrieval-Augmented Generation of the technical proposal (FR-6.1 to FR-6.12). PropBot embeds the accepted requirements and retrieves the top five chunks from the company’s knowledge base. Chunks from won bids are boosted (optional, FR-11.3), and all chunks are reranked. The four sections are then generated in parallel (fork and join, PER-3). If any generation fails or times out, the last saved sections are kept and the failure is reported (REL-5, REL-6). Otherwise the sections are validated against the output schema, linked to requirement IDs, and checked for uncovered requirements (FR-6.11, FR-6.12). The engineer edits and submits the sections for review. Export to .docx is allowed only when every section is approved (FR-6.8, FR-6.9).

*Figure 3.8: Activity Diagram – Generate Proposal (diagram not included: outside this implementation phase)*

Figure 3.9 shows the review of one proposal section on the web or the mobile application (FR-6.8, FR-18.3). PropBot first compares the reviewer with the user who generated the section. If they are the same person, the action is refused and the activity ends; this is the self-approval rule (FR-13.3). Otherwise the reviewer either approves the section or requests changes with a comment. Request Changes is the <<extend>> use case. An approval is recorded with an audit event; when all four sections are approved, the proposal is marked approved and the engineer is told that export is allowed. A change request returns the section to the generating engineer, who revises and resubmits it.

*Figure 3.9: Activity Diagram – Approve Proposal (diagram not included: outside this implementation phase)*

Figure 3.10 shows the generation of the Bill of Quantities (FR-7.1 to FR-7.5). PropBot selects the active BOQ template of the telecom client and pins that template version to the project, so later template changes do not affect it (FR-14.3). It imports the proposed models and quantities from the compliance matrix and fills the template lines, leaving costing, margin and formula columns blank (FR-7.3). The engineer reviews the lines and adds, edits or removes items until the BOQ is ready (FR-7.4). PropBot then exports the .xlsx file and saves it in the project vault.

*Figure 3.10: Activity Diagram – Generate BOQ (diagram not included: outside this implementation phase)*

Figure 3.11 shows how the high-level network diagram is produced (FR-5.1 to FR-5.7). The engineer enters the existing devices and their connections. Proposed equipment is imported from the compliance matrix when one exists, and is otherwise entered by hand (FR-5.2). PropBot builds the device graph, converts it into a Mermaid definition and renders it with one standard icon per device type (FR-5.3, FR-5.4). This loop repeats until the engineer confirms the topology. Three outputs are then produced in parallel: the PNG export, the 2–4 paragraph connectivity description, and the optional draw.io file (FR-5.5 to FR-5.7). All outputs are saved in the vault.

*Figure 3.11: Activity Diagram – Generate HLD Diagram (diagram not included: outside this implementation phase)*

Figure 3.12 shows the responsibility matrix (FR-8.1 to FR-8.4). PropBot loads the active standard template, which has at least 24 rows, and assigns each row to the IT company, the OEM vendor, the customer or presales using the rule-based mapping table (FR-8.2). The engineer adds project-specific rows or changes assignments only when the project needs it. PropBot then exports the .xlsx file and saves it in the project vault.

*Figure 3.12: Activity Diagram – Generate Responsibility Matrix (diagram not included: outside this implementation phase)*

Figure 3.13 shows the final packaging step (FR-10.1 to FR-10.7, FR-2.6). The engineer uploads the final documents. PropBot validates and scans each file, identifies its document type and matches it to a checklist item, marking that item fulfilled (FR-10.2). The readiness check then runs four checks in parallel: mandatory checklist items, justification of NC items, approval of proposal sections, and the running score together with requirement links. The blocker and warning list is compiled from their results. While blockers remain, the engineer resolves them and the check runs again (FR-10.3, FR-10.7). With no blockers, PropBot builds the ZIP with the four standard folders, generates the submission summary, stores the package in /Submission and records the audit event (FR-10.4 to FR-10.6).

*Figure 3.13: Activity Diagram – Build Submission Package (diagram not included: outside this implementation phase)*

Figure 3.14 shows bid task management (FR-17.1 to FR-17.5, FR-18.5). PropBot creates tasks from checklist items and proposal sections. Proposal-section tasks are due 28 days and checklist-item tasks 14 days before the closing date. A computed date that has already passed is moved to the midpoint between today and the closing date (Table 2.55). The Org Admin or engineer assigns tasks and adjusts due dates, and the assigned users are notified. As work proceeds, every status change is written to the audit log. A daily check marks incomplete tasks whose due date has passed as overdue and sends push and in-app alerts (FR-17.3, FR-17.4).

*Figure 3.14: Activity Diagram – Manage Tasks (diagram not included: outside this implementation phase)*

Figure 3.15 shows how an old proposal is added to the knowledge base (FR-11.4, with the ingestion steps of FR-11.1 and FR-11.2). The engineer uploads the proposal with its tags: client, equipment, year and won or lost. After validation and scanning, PropBot stores the document, splits its text into 400-token chunks with a 50-token overlap (FR-6.1), embeds each chunk, and stores the vectors with their metadata in the company’s collection (FR-6.2). Finally it updates the coverage counts of the knowledge base.

*Figure 3.15: Activity Diagram – Upload Past Proposal (diagram not included: outside this implementation phase)*

Figure 3.16 shows the vault search used by engineers, read-only users and the Org Admin (FR-9.1 to FR-9.7, FR-18.7). The user enters search terms and filters. PropBot runs a full-text query limited to the user’s company (FR-9.3, FR-12.2) and ranks the matching projects. The folders and documents of the selected project are provided. When traceability is needed, PropBot builds the links of every requirement to its checklist item, compliance row, proposal section and BOQ line, and lists requirements with no link (FR-9.7). A user with permission can change the project status. Setting the status to submitted triggers ingestion of the approved proposal into the knowledge base (FR-9.6, FR-11.1).

![Figure 3.16: Activity Diagram – Search Project Vault](diagrams/a13_search_vault.png)

*Figure 3.16: Activity Diagram – Search Project Vault*

Figure 3.17 shows the two account actions of the Org Admin (FR-13.1, FR-13.2, FR-13.5). To deactivate a user, PropBot sets the account inactive and increments its token version so that every existing session is rejected on its next request, then records the audit event. To add a user, the admin enters an email address and a role, and PropBot creates a pending user with a 48-hour activation token and emails the link. The invited user sets a password through the link. The account is activated only when the token is still valid and the password meets the policy of SEC-7. Otherwise activation is rejected and the admin resends the invitation.

![Figure 3.17: Activity Diagram – Manage Accounts](diagrams/a14_accounts.png)

*Figure 3.17: Activity Diagram – Manage Accounts*

Figure 3.18 shows template maintenance (FR-14.1 to FR-14.3, FR-8.5). The Org Admin either uploads a new BOQ template for a telecom client, which PropBot validates, or edits the rows of the responsibility matrix template. In both cases PropBot saves the result as a new version with a timestamp and makes it the active version for new projects only. Earlier versions are kept for projects that are pinned to them (FR-14.3), and the change is recorded in the audit log.

*Figure 3.18: Activity Diagram – Manage Templates (diagram not included: outside this implementation phase)*

Figure 3.19 shows knowledge-base administration (FR-11.5, FR-11.6). After reviewing the documents and coverage, the Org Admin deletes an obsolete document or corrects the tags of a document. A deletion removes the file and its vectors in one operation, so no orphaned vectors remain (SEC-11). A tag change updates the metadata both in the database and in the vector collection. In both cases the coverage per client and equipment category is recomputed.

*Figure 3.19: Activity Diagram – Manage Knowledge Base (diagram not included: outside this implementation phase)*

Figure 3.20 shows how the Super Admin creates a company workspace (FR-12.1 to FR-12.3). PropBot creates the organisation record. In parallel it creates the two storage scopes that make data isolation possible (FR-12.2): the vault root folder and the vector collection for the new org_id. It then invites the first Org Admin, and the organisation appears in the list with its active user count (FR-12.3).

![Figure 3.20: Activity Diagram – Manage Organisations](diagrams/a17_orgs.png)

*Figure 3.20: Activity Diagram – Manage Organisations*

Figure 3.21 shows how every alert is delivered (FR-4.5, FR-17.4, FR-18.6). PropBot detects a notifiable event: an approval request, a deadline or overdue task, NC items after a compliance run, or a score below the threshold. It finds the recipients and composes a minimal message that contains only the event type, the project name and a link, never RFP text (SEC-12). The push notification and the in-app alert are sent in parallel. The user acts on the linked item, and the alert is marked read.

*Figure 3.21: Activity Diagram – Receive Notifications (diagram not included: outside this implementation phase)*

### 3.3.2 Class Diagram

The class model has 35 domain classes and one enumeration (Role), plus 11 service classes that wrap the AI models and external systems. To keep every class readable at page size, the model is presented in four domain views and one view of the service classes. A class drawn with a stereotype such as <<see Figure 3.23>> and no compartments is defined in full in the figure it names, and appears only to show an association. All views use the same notation:

- Simple association: a plain line with a verb label and a reading direction (for example, User receives Notification).
- Composition: a filled diamond at the whole, used when the part cannot exist without it (for example, a Proposal consists of exactly 4 ProposalSections).
- Aggregation: a hollow diamond at the whole, used when the part exists independently (for example, a SubmissionPackage includes SubmissionFiles that stay in the vault).
- Generalisation: a hollow triangle pointing to the parent class (BOQTemplate and ResponsibilityTemplate specialise Template).
- Every association end carries a multiplicity (1, 0..1, 0..*, 1..*, 1..3, 4, 24..*), and reflexive associations are used where a class relates to itself (Requirement duplicate of Requirement, NetworkDevice connects to NetworkDevice).

Figure 3.22 shows the organisation, access and governance classes. An Organisation is composed of its Users, Projects and Templates, because none of them exists outside a company workspace. A Project aggregates the Users who form its team, since users exist independently of any one project. Project schedules Tasks, each assigned to at most one User. Users receive Notifications and perform AuditLog entries; an AuditLog entry is also recorded against at most one Project. Template is abstract and is specialised by BOQTemplate and ResponsibilityTemplate.

![Figure 3.22: Class Diagram – Organisation, Access and Governance](diagrams/c1.png)

*Figure 3.22: Class Diagram – Organisation, Access and Governance*

Figure 3.23 shows RFP analysis, the requirement registry and compliance, the core of PropBot. A Project contains its RFPDocuments, and each RFPDocument is divided into RFPSections, which mention ExtractedEntities. The Project registers Requirements. Each Requirement is stated in one section, may be a duplicate of another Requirement, and can be expressed as at most one Constraint. ChecklistItems and the EvaluationSheet with its ScoringCriteria belong to the Project, and a criterion is linked to the checklist item that evidences it. The ComplianceMatrix holds the ComplianceRows and aggregates 1 to 3 ProposedModels (FR-3.8). Each row evaluates one Requirement against one model, and each model is described by one Specification.

![Figure 3.23: Class Diagram – RFP Analysis, Requirements and Compliance](diagrams/c2.png)

*Figure 3.23: Class Diagram – RFP Analysis, Requirements and Compliance*

Figure 3.24 shows the proposal and knowledge classes. A Project drafts at most one Proposal, which consists of exactly four ProposalSections. Each section is generated by one User, addresses Requirements, and receives Reviews, each given by one User. A section is grounded in up to five KnowledgeChunks (FR-6.3); this is an aggregation because the chunks belong to KnowledgeDocuments of the Organisation and outlive the proposal. A submitted Proposal is ingested as a KnowledgeDocument (FR-11.1).

*Figure 3.24: Class Diagram – Proposal, Review and Knowledge Base (diagram not included: outside this implementation phase)*

Figure 3.25 shows the deliverables and the submission package. The BOQ itemises BOQLines, uses one BOQTemplate version and lists ProposedModels. The ResponsibilityMatrix contains at least 24 ResponsibilityRows and is based on one ResponsibilityTemplate. The HLDDiagram shows NetworkDevices, which connect to each other. A Project is submitted as SubmissionPackages. Each package includes SubmissionFiles (aggregation) and reports ReadinessIssues, and each SubmissionFile fulfils at most one ChecklistItem.

*Figure 3.25: Class Diagram – Deliverables and Submission Package (diagram not included: outside this implementation phase)*

Figure 3.26 shows the service classes of the AI Processing and Integration block (Figure 3.3) and the domain classes that use them through <<use>> dependencies. Each service hides one model or external system behind a small interface: SectionClassifier, EntityExtractor and Reranker wrap the local models; LLMClient and EmbeddingClient wrap the OpenAI API with a 60-second time-out; VectorStore wraps ChromaDB; FileVault, MalwareScanner, DocumentExporter, DiagramRenderer and NotificationService wrap the remaining infrastructure. FileVault and DocumentExporter are also used by every other class that saves or exports a file (for example BOQ, ResponsibilityMatrix, ChecklistItem and KnowledgeDocument); to keep the figure readable, those dependencies are not all drawn. The sequence diagrams of Section 3.3.3 call these operations by name.

![Figure 3.26: Class Diagram – Service and Integration Classes](diagrams/c5.png)

*Figure 3.26: Class Diagram – Service and Integration Classes*

Table 3.5 discusses every class of Figures 3.22 to 3.26, including the service classes: its responsibility, its most important attributes and operations, and the requirements it implements.

**Table 3.5: Description of Classes**

| Class | Responsibility | Key Attributes and Operations | Requirements |
|---|---|---|---|
| Organisation | A company workspace on the platform; the root of data isolation. | orgId, name; createWorkspace(), countActiveUsers() | FR-12.1–12.3 |
| User | A person with one of five roles; holds credentials, session version and lockout state. | role, isActive, tokenVersion, failedLogins; invite(), activate(), authenticate(), deactivate(), hasPermission() | FR-13.1–13.6, SEC-7 |
| Role | Enumeration of the five fixed roles. | SUPER_ADMIN, ORG_ADMIN, PRESALES_ENGINEER, REVIEWER, READ_ONLY | FR-13.1 |
| Project | One bid for one RFP; owns all outputs and the vault folders. | status, closingDate; createVaultFolders(), search(), setStatus(), generateChecklist(), generateTasks(), getTraceability() | FR-9.1, FR-9.6, FR-9.7, FR-17.1 |
| Task | A bid task with a due date, an optional assignee and a status. | dueDate, status; assignTo(), updateStatus(), isOverdue() | FR-17.1–17.5 |
| Notification | An alert to one user with minimal content and a link. | eventType, link, isRead; send(), markRead() | FR-4.5, FR-17.4, FR-18.6 |
| AuditLog | An insert-only record of a significant action. | actionType, timestamp, detailsJson; record(), filter(), exportCsv() | FR-15.1–15.6 |
| Template | Abstract versioned template; only the active version is used by new projects. | version, isActive; newVersion(), activeVersion() | FR-14.1, FR-14.3 |
| BOQTemplate | Client-specific Excel BOQ template. | telecomClient, filePath | FR-7.1, FR-14.1 |
| ResponsibilityTemplate | Standard responsibility matrix rows. | rowsJson; editRows() | FR-8.1, FR-8.5, FR-14.2 |
| RFPDocument | An uploaded RFP file and its parsing results. | clientFormat, deliveryScope, parseStatus; validate(), extractText(), detectClientFormat(), detectDeliveryScope(), extractRequirements(), extractClosingDate() | FR-1.1, FR-1.2, FR-1.5–1.7, FR-1.9 |
| RFPSection | One section of the RFP with its category. | category, confidence; classify(), relabel(), extractEntities() | FR-1.3, FR-1.4, FR-1.8 |
| ExtractedEntity | Equipment name, quantity, protocol or value found in a section. | entityType, value, quantity | FR-1.4 |
| Requirement | An RFP requirement with a project-unique ID in the registry. | reqCode, kind, status, isVague; accept(), edit(), mergeInto(), reject(), toConstraint(), checkVagueOrDuplicate() | FR-1.10, FR-1.11, BO-10 |
| Constraint | A numeric or boolean requirement as parameter, operator, value and unit. | normalise(), evaluate(spec) | FR-3.3 |
| ChecklistItem | A required submission document and its collection state. | isMandatory, responsibleTeam, isCollected, isCustom; markCollected(), setMandatory() | FR-2.1–2.7 |
| EvaluationSheet | The RFP’s scoring table, thresholds and running score. | runningScore, qualifyingThreshold; extractCriteria(), recomputeScore(), isBelowThreshold() | FR-4.1–4.6 |
| ScoringCriterion | One criterion with its marks and its evidencing checklist item. | marksAvailable; linkTo(), isEvidenced() | FR-4.1, FR-4.4 |
| ProposedModel | An OEM model proposed for an equipment category. | vendor, modelNumber; getSpecification() | FR-3.1, FR-3.8 |
| Specification | The confirmed parameter table of a model. | source, parameters, isConfirmed; loadFromDatabase(), extractFromDatasheet(), confirm(), valueOf() | FR-3.2 |
| ComplianceMatrix | The set of compliance rows for up to three models. | run(), percentage(), proposedEquipment(), exportXlsx() | FR-3.4, FR-3.7, FR-3.8 |
| ComplianceRow | One requirement rated for one model with reason and evidence. | rating, reason, evidence, matchScore, needsReview; rateByRule(), rateByEvidence(), override() | FR-3.3, FR-3.5, FR-3.6, FR-3.9, FR-3.10 |
| Proposal | The technical proposal of a project. | version, status; generate(), runCoverageCheck(), isFullyApproved(), exportDocx() | FR-6.5, FR-6.8, FR-6.9, FR-6.12 |
| ProposalSection | One of the four proposal sections with its review state. | sectionType, content, state, savedVersion; edit(), submitForReview(), approve(), requestChanges(), linkRequirements() | FR-6.6, FR-6.7, FR-6.8, FR-6.11, FR-13.3 |
| Review | One reviewer decision on a section. | decision, comment, channel, reviewedAt | FR-6.8, FR-18.3 |
| KnowledgeDocument | A past proposal stored for reuse, with metadata. | telecomClient, equipmentTypes, winLoss; ingest(), retag(), remove() | FR-11.1, FR-11.2, FR-11.4, FR-11.5 |
| KnowledgeChunk | A 400-token segment of a document and its embedding reference. | text, embeddingId; relevance() | FR-6.1–6.3, FR-11.3 |
| BOQ | The Bill of Quantities of a project. | templateVersion; populateFrom(), addLine(), removeLine(), exportXlsx() | FR-7.2–7.5 |
| BOQLine | One equipment line; unit price left blank. | description, quantity, unitPrice | FR-7.2, FR-7.3 |
| ResponsibilityMatrix | The responsibility matrix of a project. | loadTemplate(), autoAssign(), addRow(), exportXlsx() | FR-8.1–8.4 |
| ResponsibilityRow | One activity and its responsible party. | activity, responsibleParty | FR-8.2, FR-8.3 |
| HLDDiagram | The network diagram and its exports and description. | mermaidDefinition, connectivityText; buildGraph(), render(), exportPng(), exportDrawio(), describeConnectivity() | FR-5.3, FR-5.5–5.7 |
| NetworkDevice | An existing or proposed device in the diagram. | deviceType, isProposed; connect() | FR-5.1, FR-5.2, FR-5.4 |
| SubmissionPackage | The packaged bid and its readiness state. | state, zipPath; runReadinessCheck(), build(), storeInVault() | FR-10.4–10.7 |
| SubmissionFile | An uploaded final document matched to the checklist. | documentType; classifyType(), matchToChecklist() | FR-10.1, FR-10.2 |
| ReadinessIssue | One blocker or warning from the readiness check. | severity, issueType, description | FR-10.3, FR-10.7 |
| SectionClassifier | Service that sorts RFP text into the five section categories with the local zero-shot model. | model = bart-large-mnli; classify(text, labels) | FR-1.3, SI-5 |
| EntityExtractor | Service that finds entities and modal verbs with the local spaCy model. | model = en_core_web_trf; extractEntities(), modalVerbOf() | FR-1.4, FR-1.5, FR-2.2 |
| LLMClient | Service that sends structured-extraction and generation prompts to GPT-4o-mini with a time-out and retry. | timeoutSec = 60; extractJson(prompt, schema), generate(prompt, context) | FR-2.1, FR-4.1, FR-5.7, FR-6.5, FR-10.2, REL-5 |
| EmbeddingClient | Service that turns text into 1536-dimension vectors. | model = text-embedding-3-small; embed(texts) | FR-3.9, FR-6.2, FR-6.3, FR-11.1 |
| VectorStore | Service that stores and searches vectors in the organisation’s ChromaDB collection. | upsert(), query(vector, k, filter), delete(), createCollection() | FR-6.3, FR-9.4, FR-12.2, SEC-11 |
| Reranker | Service that reorders retrieved passages with the local cross-encoder. | model = ms-marco-MiniLM-L-6-v2; rerank(query, passages) | FR-3.9, FR-6.4 |
| FileVault | Service that reads and writes files under /vault/<org_id>/<project_id>/. | save(), createFolders(), createRoot(), delete() | FR-9.1, FR-9.2, FR-9.5, SEC-10 |
| MalwareScanner | Service that scans every uploaded file before it is stored. | scan(file) | SEC-9 |
| DocumentExporter | Service that writes .xlsx, .docx and .zip outputs from templates. | toXlsx(), toDocx(), toZip() | FR-3.7, FR-6.9, FR-7.5, FR-8.4, FR-10.4 |
| DiagramRenderer | Service that renders Mermaid definitions and exports PNG through a headless browser. | renderMermaid(), toPng() | FR-5.3, FR-5.5 |
| NotificationService | Service that delivers push notifications and emails with minimal content. | push(), email() | FR-13.2, FR-13.6, FR-18.6, SEC-12 |

### 3.3.3 Sequence Diagrams

The sequence diagrams are developed use case by use case and are mapped to the class diagram. Every lifeline is one of three kinds: an actor; the presentation-layer boundary, labelled with its screen IDs; or an object of a class from Figures 3.22 to 3.26. Every message sent to an object is an operation of that object’s class. Solid arrows are calls, and dashed arrows are returns. The combined fragments alt, opt, loop and par show alternatives, optional steps, repetition and parallel calls; their guards are in square brackets. Where a use case includes a large sub-flow, the sub-flow is drawn in its own diagram and referenced with a ref frame.

Figure 3.27 realises Upload RFP. The boundary creates an RFPDocument and calls validate(), which asks the MalwareScanner to scan the file. An alt fragment separates a rejected file from an accepted one. For an accepted file, the document is saved through FileVault, its text is extracted and its client format detected. A loop then creates one RFPSection per section; each section calls classify() on the SectionClassifier and extractEntities() on the EntityExtractor. The document then detects the delivery scope, extracts requirements and extracts the closing date. If no closing date is found, an opt fragment lets the engineer set it on the Project. The upload is recorded in the AuditLog, and task generation is referenced to Figure 3.39.

![Figure 3.27: Sequence Diagram – Upload RFP](diagrams/s01_upload_rfp.png)

*Figure 3.27: Sequence Diagram – Upload RFP*

Figure 3.28 realises Manage Checklist. Project.generateChecklist() calls LLMClient.extractJson() with the checklist schema. For each document it then asks the EntityExtractor for the modal verb and creates a ChecklistItem. In the collection loop, a custom item can be created (opt), and every attached file is scanned. For an accepted file, ChecklistItem.markCollected() saves it through FileVault, and EvaluationSheet.recomputeScore() returns the new running score shown with the updated counts.

![Figure 3.28: Sequence Diagram – Manage Checklist](diagrams/s02_checklist.png)

*Figure 3.28: Sequence Diagram – Manage Checklist*

Figure 3.29 realises Track Evaluation Score. EvaluationSheet.extractCriteria() obtains the scoring table from the LLMClient. When a table is found, one ScoringCriterion is created per criterion and linked to its checklist item through linkTo(). After each checklist tick (ref to Manage Checklist), recomputeScore() asks every criterion isEvidenced(), then calls isBelowThreshold(). If the score is below the threshold, it creates a Notification and sends it. The new score is pushed to the screen over the WebSocket. When no table is found, the no-criteria message is returned instead.

*Figure 3.29: Sequence Diagram – Track Evaluation Score (diagram not included: outside this implementation phase)*

Figure 3.30 realises Generate Compliance Matrix. An alt fragment loads the Specification either from the internal database (loadFromDatabase()) or from an uploaded datasheet (extractFromDatasheet()), and the engineer confirms it with confirm(). ComplianceMatrix.run() then performs the Rate Compliance sub-flow, which is referenced to Figure 3.31. It calculates percentage() for each model and, if NC rows exist, sends a Notification. Two optional fragments follow: an override with justification on a ComplianceRow, and export of the matrix to .xlsx.

![Figure 3.30: Sequence Diagram – Generate Compliance Matrix](diagrams/s04_compliance.png)

*Figure 3.30: Sequence Diagram – Generate Compliance Matrix*

Figure 3.31 shows the Rate Compliance sub-flow, which is the <<include>> use case of Generate Compliance Matrix. For every accepted requirement and every model, a ComplianceRow is created. For a numeric or boolean requirement, rateByRule() obtains the Constraint from the Requirement and calls evaluate(). The Constraint normalises the units, reads the model value through Specification.valueOf() and returns FC, PC (short by at most 10%) or NC. For a descriptive requirement, rateByEvidence() embeds the text with the EmbeddingClient and reranks the candidate passages with the Reranker. It returns the rating, the top passage as evidence, and the needs-review flag when the score is below 0.5.

![Figure 3.31: Sequence Diagram – Rate Compliance (included in Generate Compliance Matrix)](diagrams/s04b_rate.png)

*Figure 3.31: Sequence Diagram – Rate Compliance (included in Generate Compliance Matrix)*

Figure 3.32 realises Generate Proposal. Proposal.generate() performs the retrieval and generation sub-flow referenced to Figure 3.33. An alt fragment then separates two outcomes. If a call failed or timed out, the error is returned and the saved sections are kept. Otherwise one ProposalSection is created for each of the four sections and linked to its requirements, and runCoverageCheck() returns the uncovered requirements. The engineer edits and submits sections; approval is referenced to Figure 3.34. On export, isFullyApproved() decides between building the .docx through the DocumentExporter and saving it in /Approved, or refusing the export.

*Figure 3.32: Sequence Diagram – Generate Proposal (diagram not included: outside this implementation phase)*

Figure 3.33 shows the two included sub-flows, Retrieve Past Content and Generate Sections. The Proposal embeds the requirement text and queries the VectorStore for the top five chunks of the organisation. It asks each KnowledgeChunk for its relevance, applying the optional won-bid boost, and reranks the chunks with the Reranker. The par fragment then shows the four section calls to the LLMClient running at the same time. Each returns a section that conforms to the Pydantic schema (FR-6.5, FR-6.6).

*Figure 3.33: Sequence Diagram – Retrieve Past Content and Generate Sections (diagram not included: outside this implementation phase)*

Figure 3.34 realises Approve Proposal and its extension Request Changes. The reviewer’s decision calls either approve() or requestChanges() on the ProposalSection. The section checks the reviewer’s role through User.hasPermission() and compares the reviewer with the section generator. If the reviewer generated the section or lacks the role, the action is refused with HTTP 403 (FR-13.3, SEC-5). Otherwise a Review is created and the decision is recorded in the AuditLog. For an approval, the section asks Proposal.isFullyApproved() and notifies the engineer when all four sections are approved; a change request notifies the generating engineer.

*Figure 3.34: Sequence Diagram – Approve Proposal (diagram not included: outside this implementation phase)*

Figure 3.35 realises Generate BOQ. BOQ.populateFrom() obtains the active template version of the client from BOQTemplate.activeVersion() and the equipment from ComplianceMatrix.proposedEquipment(), and creates one BOQLine per model with the costing columns blank. A loop lets the engineer add or remove lines. exportXlsx() then builds the file through the DocumentExporter and saves it through FileVault.

*Figure 3.35: Sequence Diagram – Generate BOQ (diagram not included: outside this implementation phase)*

Figure 3.36 realises Generate HLD Diagram. NetworkDevice objects are created and connected for every existing device and link, and proposed devices are imported from the ComplianceMatrix when it exists. HLDDiagram.render() builds the device graph and asks the DiagramRenderer to render the Mermaid definition. A par fragment then produces the outputs: exportPng() renders the PNG and saves it, describeConnectivity() asks the LLMClient for the description, and exportDrawio() produces the optional draw.io file.

*Figure 3.36: Sequence Diagram – Generate HLD Diagram (diagram not included: outside this implementation phase)*

Figure 3.37 realises Generate Responsibility Matrix. ResponsibilityMatrix.loadTemplate() reads the active ResponsibilityTemplate and creates a ResponsibilityRow for each template row. autoAssign() then applies the rule-based mapping. An opt fragment lets the engineer add rows, and exportXlsx() builds and saves the file.

*Figure 3.37: Sequence Diagram – Generate Responsibility Matrix (diagram not included: outside this implementation phase)*

Figure 3.38 realises Build Submission Package. For each uploaded file, a SubmissionFile is created. classifyType() asks the LLMClient for the document type, matchToChecklist() finds the matching item, and ChecklistItem.markCollected() fulfils it. SubmissionPackage.runReadinessCheck() then checks mandatory items, NC justifications, section approvals, the score and the links, creating one ReadinessIssue per problem. An alt fragment separates a blocked package from a ready one. A ready package is built: the ZIP and the summary come from the DocumentExporter, the package is saved in /Submission, and the build is recorded in the AuditLog.

*Figure 3.38: Sequence Diagram – Build Submission Package (diagram not included: outside this implementation phase)*

Figure 3.39 realises Manage Tasks. Project.generateTasks() creates one Task for every checklist item and proposal section, with its due date offset from the closing date. Task.assignTo() records the assignment in the AuditLog and sends a Notification through the NotificationService. updateStatus() is also audited. A daily job, shown as a control lifeline, calls isOverdue() on each task and sends an overdue alert for incomplete overdue tasks.

*Figure 3.39: Sequence Diagram – Manage Tasks (diagram not included: outside this implementation phase)*

Figure 3.40 realises Upload Past Proposal. The uploaded file is scanned first. For an accepted file, KnowledgeDocument.ingest() saves it through FileVault and creates one KnowledgeChunk per 400-token segment. It then embeds the chunks with the EmbeddingClient into 1536-dimension vectors and stores them with upsert() in the organisation’s VectorStore collection.

*Figure 3.40: Sequence Diagram – Upload Past Proposal (diagram not included: outside this implementation phase)*

Figure 3.41 realises Search Project Vault. The boundary checks the user’s permission and calls Project.search() with the filters; the search always runs inside the user’s organisation. Opening a project returns its four folders. An opt fragment returns the traceability view through getTraceability(). A second opt fragment changes the status with setStatus(), which writes an audit record and, for the submitted status, ingests the approved proposal as a KnowledgeDocument.

![Figure 3.41: Sequence Diagram – Search Project Vault](diagrams/s13_vault.png)

*Figure 3.41: Sequence Diagram – Search Project Vault*

Figure 3.42 realises Manage Accounts. In the invite branch, User.invite() creates the pending user and asks the NotificationService to email the 48-hour activation link. The invited user’s activate() call succeeds only when the token is valid and the password meets the policy; the activation is then audited. In the deactivate branch, deactivate() sets the account inactive, increments the token version so that every existing session is revoked, and writes an audit record.

![Figure 3.42: Sequence Diagram – Manage Accounts](diagrams/s14_accounts.png)

*Figure 3.42: Sequence Diagram – Manage Accounts*

Figure 3.43 realises Manage Templates. A BOQ template upload calls BOQTemplate.newVersion(), which saves the file and makes the new version active for new projects only. A responsibility template change calls editRows() and then newVersion() on the ResponsibilityTemplate. Both changes are audited.

*Figure 3.43: Sequence Diagram – Manage Templates (diagram not included: outside this implementation phase)*

Figure 3.44 realises Manage Knowledge Base. Re-tagging calls KnowledgeDocument.retag(), which updates the vector metadata through VectorStore.upsert(). Deletion calls remove(), which deletes the vectors and the file in one operation. Both actions are audited, and the updated coverage is returned.

*Figure 3.44: Sequence Diagram – Manage Knowledge Base (diagram not included: outside this implementation phase)*

Figure 3.45 realises Manage Organisations. Organisation.createWorkspace() creates the isolated storage scopes, a vault root through FileVault.createRoot() and a collection through VectorStore.createCollection(), and invites the first Org Admin as a new User. The organisation list shows the result of countActiveUsers() for each company.

![Figure 3.45: Sequence Diagram – Manage Organisations](diagrams/s17_orgs.png)

*Figure 3.45: Sequence Diagram – Manage Organisations*

Figure 3.46 realises Receive Notifications. Any event source (an EvaluationSheet, ComplianceMatrix, Task or ProposalSection) calls Notification.send(). The message carries only the event type, the project name and a link. A par fragment sends the push notification through the NotificationService and the in-app alert at the same time. When the user opens the alert, markRead() is called and the linked item is shown.

*Figure 3.46: Sequence Diagram – Receive Notifications (diagram not included: outside this implementation phase)*

### 3.3.4 State Transition Diagrams

State transition diagrams are drawn for the objects whose life cycle is controlled by events and business rules, as identified from the event–response tables of Section 2.5.2 and the business rules of Section 2.6. These objects are the user account, the project, the RFP document during processing, the requirement, the proposal section, the submission package and the task. Each transition is labelled event [guard] / action. Rounded rectangles are states, and their entry or do actions are written inside them.

Figure 3.47 shows the life cycle of a user account (Module 13). An invitation creates the account in Pending Activation. A valid token with a password that meets the policy moves it to Active. If 48 hours pass first, the invitation expires until it is resent (FR-13.2). Five failed sign-ins within 15 minutes lock the account for 15 minutes and write an audit record (SEC-7). A password reset through a link younger than one hour keeps the account Active (FR-13.6). Deactivation increments the token version, which ends every session (FR-13.5), and is final.

![Figure 3.47: State Diagram – User Account](diagrams/t1_user.png)

*Figure 3.47: State Diagram – User Account*

Figure 3.48 shows the four project states of FR-9.6. A new project enters Active and its vault folders are created on entry. It moves to Submitted when the engineer or Org Admin sets that status after the package has been stored; on entry, the approved proposal is ingested into the knowledge base (FR-11.1). From Submitted, the result of the bid moves the project to Won or Lost. The won or lost status also feeds the relevance boost of FR-11.3.

![Figure 3.48: State Diagram – Project](diagrams/t2_project.png)

*Figure 3.48: State Diagram – Project*

Figure 3.49 shows the processing states of an uploaded RFP (Module 1). After upload, the file is validated. A wrong type, a size over 50 MB or a malware finding moves it to Rejected. An accepted file is saved and parsed. A text extraction error moves it to Failed, from which the engineer can retry. Classified is reached when the sections are shown, within 60 seconds. Extraction then continues in the background until Extracted, within 180 seconds (FR-1.7). Re-labelling a section keeps the document in Extracted.

![Figure 3.49: State Diagram – RFP Document Processing](diagrams/t3_rfp.png)

*Figure 3.49: State Diagram – RFP Document Processing*

Figure 3.50 shows a requirement in the registry (FR-1.10, FR-1.11, BO-10). An extracted requirement starts as Proposed and is checked for vagueness and duplication on entry. Editing keeps it Proposed; the engineer then accepts, merges or rejects it. Accepted is a composite state with two substates: Unlinked until the requirement is linked to a checklist item, compliance row, proposal section or BOQ line, and Linked afterwards. Unlinked accepted requirements are exactly those that the traceability view and the readiness warnings report.

![Figure 3.50: State Diagram – Requirement](diagrams/t4_requirement.png)

*Figure 3.50: State Diagram – Requirement*

Figure 3.51 shows the review life cycle of a proposal section (FR-6.7, FR-6.8, FR-13.3). After generation the section is a Draft; a failed or timed-out call also returns to Draft with the last saved version kept (REL-6). Submitting moves it In Review. Approval is accepted only when the reviewer is not the generator. A change request moves the section to Changes Requested, and editing returns it to Draft. Editing an approved section withdraws its approval, so export can never include an unreviewed change.

*Figure 3.51: State Diagram – Proposal Section (diagram not included: outside this implementation phase)*

Figure 3.52 shows the readiness gate (FR-10.7, REL-4). While files are uploaded and matched, the package is Collecting. A request to package runs the readiness check. With one or more blockers the package is Blocked and shows the blocker and warning list; resolving the blockers re-runs the check. With no blockers the package is Ready, and the warnings are only shown. Building creates the ZIP and the summary; a build error returns the package to Ready. On success the package is Stored in the vault.

*Figure 3.52: State Diagram – Submission Package (diagram not included: outside this implementation phase)*

Figure 3.53 shows a bid task (FR-17.1 to FR-17.4, Table 2.55). A generated task is Pending, with its due date set from the closing date offset. The engineer moves it In Progress and later Complete. The daily check moves an incomplete task whose due date has passed to Overdue, sending an alert on entry. Moving the due date later returns it to Pending, and completing it ends its life cycle.

*Figure 3.53: State Diagram – Bid Task (diagram not included: outside this implementation phase)*

## 3.4 Data Design

This section explains how the information domain of PropBot is turned into stored data. The system uses three data stores, each chosen for one kind of data, plus a daily backup:

- PostgreSQL 15 (CON-2) is the system of record for all structured data: organisations, users, projects, the requirement registry, checklists, compliance results, proposal sections, reviews, deliverables, tasks, notifications and the audit log. Full-text search over projects uses a tsvector column with a GIN index (FR-9.3, PER-5).
- ChromaDB (CON-4) stores the embeddings of knowledge-base chunks and of past project summaries for semantic retrieval (FR-6.2, FR-6.3, FR-9.4).
- The project vault is a folder tree on the server’s file system that keeps every uploaded and generated file permanently (FR-9.1, FR-9.5).
- A daily backup copies the database, the ChromaDB data directory and the vault to a separate disk and keeps each copy for at least 14 days (REL-7).

Every table that holds company data carries an org_id, every ChromaDB collection is named after its org_id, and every vault path starts with the org_id. This gives the three-level isolation required by FR-12.2 and SEC-3.

### 3.4.1 Mapping of Classes to Data Stores

Table 3.6 shows where each class of Section 3.3.2 is stored. Most classes map one-to-one to a table. Three design decisions differ from a one-to-one mapping. The Template hierarchy uses a single templates table with a template_type discriminator. Specification is stored as a JSONB column of its ProposedModel, because the two have a one-to-one relationship. KnowledgeChunk lives only in ChromaDB, where its metadata refers back to its knowledge_documents row.

**Table 3.6: Mapping of Classes to Data Stores**

| Class(es) | Table(s) or Location | Store |
|---|---|---|
| Organisation, User, Project, Task, Notification | organisations, users, project_members, projects, tasks, notifications | PostgreSQL |
| AuditLog | audit_logs (insert-only; no UPDATE or DELETE grant) | PostgreSQL |
| Template, BOQTemplate, ResponsibilityTemplate | templates (template_type = boq or responsibility); BOQ files in the vault | PostgreSQL + vault |
| RFPDocument, RFPSection, ExtractedEntity | rfp_documents, rfp_sections, extracted_entities; RFP file in /RFP | PostgreSQL + vault |
| Requirement, Constraint | requirements (self-reference duplicate_of), constraints | PostgreSQL |
| ChecklistItem, EvaluationSheet, ScoringCriterion | checklist_items, evaluation_sheets, scoring_criteria | PostgreSQL |
| ProposedModel, Specification | proposed_models (spec_parameters JSONB, spec_confirmed) | PostgreSQL |
| ComplianceMatrix, ComplianceRow | compliance_matrices, matrix_models, compliance_rows | PostgreSQL |
| Proposal, ProposalSection, Review | proposals, proposal_sections, section_requirements, reviews; exported .docx in /Approved | PostgreSQL + vault |
| KnowledgeDocument, KnowledgeChunk | knowledge_documents; chunks and vectors in collection kb_<org_id> | PostgreSQL + ChromaDB + vault |
| BOQ, BOQLine, ResponsibilityMatrix, ResponsibilityRow | boqs, boq_lines, responsibility_matrices, responsibility_rows; .xlsx in /Drafts and /Approved | PostgreSQL + vault |
| HLDDiagram, NetworkDevice | hld_diagrams, network_devices, device_links; PNG and draw.io files in /Drafts | PostgreSQL + vault |
| SubmissionPackage, SubmissionFile, ReadinessIssue | submission_packages, submission_files, package_files, readiness_issues; ZIP in /Submission | PostgreSQL + vault |
| (operational) OpenAI token usage | ai_usage (OPS-3) | PostgreSQL |

### 3.4.2 Entity Relationship Diagrams

The relational schema is shown in three entity relationship diagrams in crow’s foot notation. Each diagram shows primary keys (PK), foreign keys (FK), unique keys (UQ) and the columns that carry business rules; the full column list of the key tables is given in Section 3.4.3. A bar on a line means one, a circle means zero, and a crow’s foot means many.

Figure 3.54 covers organisations, users and governance. Users, projects, templates, knowledge documents and token-usage records all belong to one organisation. A user’s org_id is empty only for the Super Admin. project_members resolves the many-to-many team relationship. The audit_logs table is linked by dashed lines because it stores copies of the user and project identifiers and names, not enforced foreign keys. An audit record therefore stays valid even if the row it refers to changes later, which supports the insert-only rule (FR-15.2, FR-15.4).

![Figure 3.54: Entity Relationship Diagram – Organisation, Users and Governance](diagrams/e1.png)

*Figure 3.54: Entity Relationship Diagram – Organisation, Users and Governance*

Figure 3.55 covers RFP analysis and compliance. An RFP document has one or more sections, and each section can state many requirements. Requirements belong to the project registry, with req_code unique within a project. duplicate_of is a self-referencing foreign key, and constraints shares the primary key of its requirement (one-to-zero-or-one). matrix_models limits a compliance matrix to its compared models, and every compliance row references one requirement and one model.

![Figure 3.55: Entity Relationship Diagram – RFP Analysis and Compliance](diagrams/e2.png)

*Figure 3.55: Entity Relationship Diagram – RFP Analysis and Compliance*

Figure 3.56 covers the proposal, the deliverables and the submission package. A project has at most one proposal, one BOQ, one responsibility matrix and one HLD diagram. The proposal holds its sections, and each section records its generator and its reviews. section_requirements stores the traceability links of FR-6.11. BOQs and responsibility matrices reference the exact template version they were built from (FR-14.3). device_links stores the connections between network devices. package_files records which submission files were included in each package, and readiness_issues records its blockers and warnings.

*Figure 3.56: Entity Relationship Diagram – Proposal, Deliverables and Submission (diagram not included: outside this implementation phase)*

### 3.4.3 Data Dictionary

Table 3.7 is the data dictionary of PropBot at table level. It gives the purpose and the keys of every table. Tables 3.8 to 3.12 then list the columns of the five tables that carry the most important business rules.

**Table 3.7: Data Dictionary – Tables**

| Table | Purpose | Keys | Requirements |
|---|---|---|---|
| organisations | Company workspaces | PK org_id | FR-12.1 |
| users | Accounts, roles, session version, lockout state | PK user_id; FK org_id; UQ email | FR-13.1–13.6 |
| projects | Bids, status, closing date, search vector | PK project_id; FK org_id | FR-9.3, FR-9.6 |
| project_members | Team members of a project | PK (project_id, user_id) | Module 9 |
| rfp_documents | Uploaded RFP files and parse status | PK document_id; FK project_id | FR-1.1, FR-1.2 |
| rfp_sections | Classified sections | PK section_id; FK document_id | FR-1.3, FR-1.8 |
| extracted_entities | Equipment, quantities and values | PK entity_id; FK section_id | FR-1.4 |
| requirements | Requirement registry | PK requirement_id; FK project_id, section_id, duplicate_of; UQ (project_id, req_code) | FR-1.10, FR-1.11 |
| constraints | Constraint form of numeric or boolean requirements | PK/FK requirement_id | FR-3.3 |
| checklist_items | Required submission documents | PK item_id; FK project_id, requirement_id | FR-2.1–2.7 |
| evaluation_sheets | Scoring table thresholds and running score | PK sheet_id; FK project_id (unique) | FR-4.1–4.5 |
| scoring_criteria | Criteria and their evidencing checklist item | PK criterion_id; FK sheet_id, checklist_item_id | FR-4.1, FR-4.4 |
| proposed_models | Models with confirmed specification parameters | PK model_id; FK org_id | FR-3.1, FR-3.2 |
| compliance_matrices | One matrix per project | PK matrix_id; FK project_id (unique) | FR-3.4 |
| matrix_models | Models compared in a matrix (1 to 3) | PK (matrix_id, model_id) | FR-3.8 |
| compliance_rows | Ratings with reason and evidence | PK row_id; FK matrix_id, requirement_id, model_id | FR-3.3–3.10 |
| proposals | Proposal header and version | PK proposal_id; FK project_id | FR-6.5, FR-6.9 |
| proposal_sections | Four sections with review state | PK section_id; FK proposal_id, generated_by | FR-6.6–6.8 |
| section_requirements | Section-to-requirement links | PK (section_id, requirement_id) | FR-6.11, FR-6.12 |
| reviews | Approval and change-request decisions | PK review_id; FK section_id, reviewer_id | FR-6.8, FR-13.3 |
| templates | Versioned BOQ and responsibility templates | PK template_id; FK org_id; UQ (org_id, template_type, client, version) | FR-14.1–14.3 |
| boqs, boq_lines | BOQ and its lines (costing left blank) | PK boq_id / line_id; FK project_id, template_id, model_id | FR-7.1–7.5 |
| responsibility_matrices, responsibility_rows | Matrix and its rows | PK rm_id / row_id; FK project_id, template_id | FR-8.1–8.4 |
| hld_diagrams, network_devices, device_links | Diagram, devices and their connections | PK diagram_id / device_id / (from_device, to_device) | FR-5.1–5.7 |
| submission_files | Final uploaded documents | PK file_id; FK project_id, checklist_item_id | FR-10.1, FR-10.2 |
| submission_packages, package_files | Built packages and their files | PK package_id; PK (package_id, file_id) | FR-10.4–10.6 |
| readiness_issues | Blockers and warnings of a readiness check | PK issue_id; FK package_id | FR-10.3, FR-10.7 |
| knowledge_documents | Knowledge-base documents and metadata | PK kb_doc_id; FK org_id, project_id | FR-11.1–11.6 |
| tasks | Bid tasks | PK task_id; FK project_id, assignee_id | FR-17.1–17.5 |
| notifications | In-app alerts and push records | PK notification_id; FK user_id, project_id | FR-18.6 |
| audit_logs | Insert-only audit trail | PK log_id (bigserial) | FR-15.1–15.6 |
| ai_usage | OpenAI tokens per organisation, project and feature | PK usage_id; FK org_id, project_id | OPS-3 |

**Table 3.8: Data Dictionary – users**

| Column | Type | Constraint | Description |
|---|---|---|---|
| user_id | uuid | PK | Unique user identifier |
| org_id | uuid | FK organisations; NULL only for Super Admin | Organisation the user belongs to |
| name | varchar(120) | NOT NULL | Display name |
| email | varchar(254) | UNIQUE, NOT NULL | Sign-in and invitation address |
| password_hash | varchar(255) | NULL until activation | bcrypt or Argon2 hash; never plain text (SEC-7) |
| role | role_enum | NOT NULL; one of five values | Super Admin, Org Admin, Presales Engineer, Reviewer, Read-only (FR-13.1) |
| is_active | boolean | DEFAULT false | False while pending and after deactivation (FR-13.5) |
| token_version | integer | DEFAULT 0 | Incremented on deactivation; tokens with an older version are rejected (FR-13.4) |
| failed_logins | smallint | DEFAULT 0 | Failed sign-ins in the current 15-minute window |
| locked_until | timestamptz | NULL | End of the 15-minute lock (SEC-7) |
| created_at | timestamptz | DEFAULT now() | Creation time |

**Table 3.9: Data Dictionary – requirements**

| Column | Type | Constraint | Description |
|---|---|---|---|
| requirement_id | uuid | PK | Internal identifier |
| project_id | uuid | FK projects, NOT NULL | Project registry the requirement belongs to |
| section_id | uuid | FK rfp_sections, NULL | Section the requirement was extracted from |
| req_code | varchar(12) | UNIQUE (project_id, req_code) | Visible ID such as REQ-005 (FR-1.10) |
| text | text | NOT NULL | Requirement statement, editable by the engineer |
| kind | varchar(12) | numeric / boolean / descriptive | Decides rule-based or evidence-based rating (FR-3.3, FR-3.9) |
| status | req_status_enum | proposed / accepted / merged / rejected | Registry decision (Figure 3.50) |
| is_vague | boolean | DEFAULT false | Advisory vague flag (FR-1.11, optional) |
| duplicate_of | uuid | FK requirements, NULL | Possible duplicate or merge target |

**Table 3.10: Data Dictionary – compliance_rows**

| Column | Type | Constraint | Description |
|---|---|---|---|
| row_id | uuid | PK | Row identifier |
| matrix_id | uuid | FK compliance_matrices, NOT NULL | Owning matrix |
| requirement_id | uuid | FK requirements, NOT NULL | Requirement being rated |
| model_id | uuid | FK proposed_models, NOT NULL | Model being rated |
| rating | varchar(2) | CHECK IN (FC, PC, NC) | Compliance rating (FR-3.3) |
| reason | text | NOT NULL | Short explanation of the rating (FR-3.10) |
| evidence | text | NULL | Datasheet passage or parameter used as evidence |
| match_score | numeric(4,3) | 0 to 1, NULL for rule-based rows | Reranker score of the evidence passage |
| needs_review | boolean | DEFAULT false | True when the score is below the configured threshold (default 0.5) or there is no evidence |
| justification | text | NOT NULL when overridden | Engineer’s note for a manual override (FR-3.6) |
| overridden_by | uuid | FK users, NULL | User who overrode the rating |

**Table 3.11: Data Dictionary – proposal_sections**

| Column | Type | Constraint | Description |
|---|---|---|---|
| section_id | uuid | PK | Section identifier |
| proposal_id | uuid | FK proposals, NOT NULL | Owning proposal |
| section_type | varchar(30) | UNIQUE (proposal_id, section_type) | Executive Summary, Technical Approach, Proposed Solution or Methodology |
| content | text | NOT NULL | Current rich-text content (TipTap JSON) |
| saved_version | text | NULL | Last saved content kept when a generation fails (REL-6) |
| word_count | integer | ≥ 0 | From the output schema (FR-6.6) |
| state | section_state_enum | draft / in_review / changes_requested / approved | Review state (Figure 3.51) |
| generated_by | uuid | FK users, NOT NULL | Compared with the reviewer to block self-approval (FR-13.3) |
| chunk_ids | text[] | up to 5 values | Knowledge chunks used as context (FR-6.3) |

**Table 3.12: Data Dictionary – audit_logs**

| Column | Type | Constraint | Description |
|---|---|---|---|
| log_id | bigserial | PK | Sequential record number |
| org_id | uuid | NOT NULL | Organisation of the action |
| user_id, user_name | uuid, varchar | NOT NULL | Who performed the action (copied, not referenced) |
| action_type | varchar(40) | NOT NULL | For example RFP upload, section approval, package build |
| project_id, project_name | uuid, varchar | NULL for non-project actions | Project of the action (copied, not referenced) |
| timestamp | timestamptz | DEFAULT now() | Time of the action |
| details_json | jsonb | NOT NULL | Action details |
| (table privilege) | – | INSERT and SELECT only | No UPDATE or DELETE grant to any application role (FR-15.4, REL-2) |

### 3.4.4 Vector Store Design

ChromaDB holds two collections per organisation, as shown in Table 3.13. Each vector has 1536 dimensions (text-embedding-3-small) and is compared by cosine similarity. Because each collection is named after its org_id, a query from one company can never reach another company’s vectors (FR-12.2).

**Table 3.13: ChromaDB Collections**

| Collection | Content | Metadata Fields | Used By |
|---|---|---|---|
| kb_<org_id> | Chunks of approved and uploaded proposals (400 tokens, 50-token overlap) | kb_doc_id, source_file, section_type, telecom_client, equipment_types, service_type, year, win_loss | Proposal retrieval (FR-6.3), won-bid boost (FR-11.3), coverage (FR-11.6) |
| projects_<org_id> | One summary embedding per past project | project_id, telecom_client, year, status | Similar past project suggestion, threshold 0.70 (FR-9.4, optional) |

### 3.4.5 Project Vault Structure

Files are stored under /vault/<org_id>/<project_id>/ in four fixed folders (FR-9.1). Files are written only by the PropBot service account, and the folders are readable only by that account (SEC-10). Nothing in the vault is deleted automatically (SEC-11). Knowledge-base uploads that do not belong to a project are kept under /vault/<org_id>/knowledge/.

**Table 3.14: Project Vault Folders**

| Folder | Contents | Written By |
|---|---|---|
| /RFP | Original RFP files | Upload RFP (FR-1.1) |
| /Drafts | Draft BOQs, responsibility matrices, HLD PNG and draw.io files, checklist documents | Modules 2, 5, 7, 8 (FR-9.2) |
| /Approved | Exported proposal (.docx), final BOQ, compliance matrix and responsibility matrix (.xlsx) | Modules 3, 6, 7, 8 |
| /Submission | ZIP package with /Technical_Proposal, /Commercial, /Annexures, /Reference_Documents, and the submission summary | Build Submission Package (FR-10.4, FR-10.5) |
