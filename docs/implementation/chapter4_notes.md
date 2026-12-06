# Chapter 4 notes (Implementation)

Facts about what is actually built, kept up to date per milestone. Section numbers follow
CLAUDE.md section 8.

## 1. Methodology
(filled from M4 onward)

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

## 6. External APIs/SDKs
(filled per milestone)

## 7. REST API endpoints
| Method | Path | Role | FR |
|---|---|---|---|
| GET | /health | none (internal) | OPS-2 |

## 8. Deployment
(filled in M7)

## 9. Deviations and decisions
See `decisions.md`.
