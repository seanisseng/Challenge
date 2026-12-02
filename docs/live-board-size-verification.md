# Live board size

Implemented 2026-12-02. Host → Board → Change board size accepts 1–24 live
challenges in a lobby or active game. Confirmation explains what will happen.

Increasing draws the next available queued tasks. Reducing keeps pending-review
tasks live and returns the last open tasks to the front of the queue in their
existing relative order. The previous queue follows them in its saved order.
The operation neither discards tasks nor clears submissions, claims or clues.
If too many challenges await review, shrinking below that count is rejected.
If the queue runs out, the board may contain fewer tasks than the saved limit.

The service-role-only RPC locks the session before touching challenges, matching
submission/review lock order. It validates the previous limit and reset version,
supports replay after a lost response and rejects ended rooms. The backend
broadcasts the new state. Lightweight updates now retain reset_version, fixing
updates being rejected by clients after a prior session reset.

## Evidence

| Check | Result |
|---|---|
| API/repository tests initially, before implementation | 4 failures: absent endpoint/function |
| Reset-version regression before correction | Failed with missing reset_version |
| Board size, existing board controls, realtime, submission latency and reset API | 38 passed |
| Actual SQL migrations in disposable PostgreSQL 18 | 6 passed: growth, shrink, pending protection, exhausted/discarded queue, invalid/stale/auth checks and concurrent hosts |
| Frontend unit tests | 52 passed |
| Playwright on desktop, phone and iPhone WebKit | 6 passed: growth/shrink, keyboard submission, cancellation, validation and server errors |
| Production build and TypeScript | Passed; existing bundle-size warning |
| Whitespace review | Passed |

Commands: `python -m pytest backend/tests/test_board_size.py
backend/tests/test_board_controls.py backend/tests/test_realtime.py
backend/tests/test_submission_latency.py backend/tests/test_reset_session.py
-o addopts='' -q -p no:cacheprovider`; `python -m pytest
backend/tests/test_board_size_sql.py -o addopts='' -q` with POSTGRES_BIN set;
`npm test`, `npm run build`, `npm run typecheck`, and `npx playwright test
tests/e2e/board-size.spec.ts --project=desktop --project=phone
--project=iphone-webkit` in frontend.

No coverage percentage was measured; pytest-cov is not installed. No checkpoint
commits were created. Browser tests use deterministic API/WebSocket fixtures;
the SQL tests run actual migration SQL locally. No live room was resized.

## Rollout status

Migration 41 and app deployment remain pending. Automatic approval review
rejected installing this new production migration because the current feature
request did not explicitly authorize that deployment. Explicit user approval has
been requested for applying migration 41 and deploying the frontend/backend.
Apply the database migration before the app update. Installing it only creates
the resize function and permissions; it does not resize existing rooms.

## Self-evaluation

| Axis | Score | Evidence / improvement |
|---|---|---|
| Accuracy | 4/5 | API, SQL, browser and build checks pass; live rollout remains unverified. |
| Completeness | 4/5 | The complete feature is implemented; production deployment awaits authorization. |
| Clarity | 5/5 | UI explains queue behavior, pending-review limits and exhausted queues. |
| Actionability | 4/5 | Ready-to-apply migration and deployment sequence supplied; approval is still required. |
| Conciseness | 5/5 | One control, one endpoint and one new RPC, reusing existing refill/broadcast behavior. |

Overall: 4.4/5. Next step: apply the migration and deploy after approval, then
verify using a dedicated test room. Would the user agree? Likely, if the pending
live deployment is clearly distinguished from the tested local implementation.
