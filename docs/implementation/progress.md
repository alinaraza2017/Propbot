# Progress log

## Waiting for team data

- Real client format patterns (detection strings and heading rules) for PTCL, OGDCL, Zong and Telenor → `backend/config/client_formats.json` (D2).
- Specification CSV/JSON of the OEM models for the internal specification database → `python -m app.cli import-specifications <file>` (D10).
- Labelled benchmark set (≥ 20 RFPs from ≥ 3 clients): section category labels, checklist answer keys and the QUA-3 rating CSV (M8).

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
