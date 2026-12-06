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
