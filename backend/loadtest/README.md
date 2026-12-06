# PER-4 load test

PER-4: authentication and token-validation endpoints respond within 500 ms with up to
20 concurrent signed-in users of one organisation.

What the test does (`python -m loadtest`):

1. Creates 20 temporary Presales Engineers (random passwords, kept only in memory) in the
   organisation given by `--org-id`.
2. Sign-in phase: every user calls `POST /auth/login`. Requests go out in concurrent batches no
   larger than `PROPBOT_AUTH_RATE_LIMIT_PER_MINUTE`, with a 61 s pause between batches, because
   the load generator has one IP address and the sign-in limit is per IP (SEC-8).
3. Token-validation phase: all 20 users call `GET /auth/me` at the same time, `--rounds` times
   (default 10). Every protected request runs the same JWT, `token_version` and `is_active`
   checks (FR-13.4, FR-13.5).
4. Deactivates the temporary accounts (final, FR-13.5), even when the run fails.
5. Writes `summary.json` (count, failures, mean, median, p95, max per endpoint, verdict) and
   `samples.csv` (every request) to a timestamped folder, and prints the summary. The exit code is 0
   only when every endpoint passed. An endpoint passes when no request failed and the slowest
   request took 500 ms or less.

Run it on the reference server against the deployed stack. The stack must not have had any other
sign-ins from the same IP in the last minute:

```bash
docker compose exec backend python -m loadtest --org-id <organisation-uuid> \
    --output /var/log/propbot/loadtest
```

Copy the result folder out with `docker compose cp backend:/var/log/propbot/loadtest ./loadtest-results`.
Report the numbers only from `summary.json`.
