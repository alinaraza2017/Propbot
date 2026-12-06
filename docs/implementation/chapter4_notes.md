# Chapter 4 notes (Implementation)

Facts about what is actually built, kept up to date per milestone. Section numbers follow
CLAUDE.md section 8.

## 1. Methodology
- Project vault search (FR-9.3): each project row carries a `tsvector` built with `setweight(to_tsvector('english', …))` from the project name and telecom client (A), the entities extracted from its RFP (B) and its RFP section text (C). It is rebuilt after upload and after parsing. A query is parsed with `websearch_to_tsquery` (quoted phrases, OR, minus), matched with `@@` through the GIN index and ordered by `ts_rank`; filters are added as SQL conditions, always together with `org_id`. Measured with 500 projects in the test suite: well under the 3 s of PER-5.
- Vault (FR-9.1, FR-9.2, FR-9.5): files live on the server under `/vault/<org_id>/<project_id>/{RFP,Drafts,Approved,Submission}/`, written with exclusive create (no overwrite: a second file of the same name gets " (2)"), directory mode 0700, file mode 0600; nothing is deleted.

## 2. Algorithms
(filled in M9)

## 3. Models used
(filled from M4 onward)

## 4. Evaluation
(filled in M8)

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
- Audit: insert-only table enforced by grants; records written in the same transaction as the action (FR-15.1, FR-15.4).

## 6. External APIs/SDKs
| Name and version | Description | Purpose | Endpoint / function / class used |
|---|---|---|---|
| python-jose 3.3.0 | JOSE/JWT library | Sign and verify HS256 tokens | `jose.jwt.encode`, `jose.jwt.decode` |
| bcrypt 4.2.1 | Password hashing | Store password hashes | `bcrypt.hashpw`, `bcrypt.checkpw`, `bcrypt.gensalt` |
| ClamAV 1.4 (clamd) | Malware scanner daemon | Scan uploads before storage | TCP `zINSTREAM` command |
| smtplib (Python 3.11) | SMTP client | Invitation and reset emails | `smtplib.SMTP.send_message` |
| chromadb-client 0.5.23 | ChromaDB HTTP client | One collection per organisation | `HttpClient.get_or_create_collection` |
| email-validator 2.2.0 | Address validation | Request validation via Pydantic `EmailStr` | `EmailStr` |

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

## 8. Deployment
(filled in M7)

## 9. Deviations and decisions
See `decisions.md`.
