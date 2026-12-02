# Session reset verification

Implemented on 2026-12-02. The host's **Reset session** button opens a confirmation
dialog and returns the room to a hidden lobby board after confirmation.

## Accepted behavior

- Keep session ID, room code, teams, player access and map settings.
- Clear submissions, reviews, claims, unlocked clues and current locations.
- Stop the shrink timer and restore the initial map stage.
- Copy and shuffle the current catalog, including previously removed challenges.
- Clear session-only challenge edits; preserve other sessions.
- Send a fresh snapshot to connected players without signing them out.
- Repeated confirmations/retries use the same reset version and cannot reset
  progress earned after the first request completed.
- Invalidate previous upload batches without shortening their cleanup horizon.
  Old unfinished uploads do not consume the restarted game's allowance.
- Clear stale player dialogs and use a fresh draft scope for the new round.

## Validation

Commands run from the repository root unless stated otherwise:

| Check | Command | Result |
|---|---|---|
| Reset authentication, validation, broadcasts, RPC replay and old-upload verification | `backend/.venv/Scripts/python.exe -m pytest backend/tests/test_reset_session.py -o addopts='' -q -p no:cacheprovider` | 5 passed |
| Reset preservation, idempotency, access control and upload allowance; upload/approval regressions | `backend/.venv/Scripts/python.exe -m pytest backend/tests/test_reset_session_sql.py backend/tests/test_direct_uploads_sql.py backend/tests/test_claim_race_sql.py -q` | Passed in disposable PostgreSQL 18; `POSTGRES_BIN` set to the installed binaries |
| Existing backend controls, realtime, map runtime, clue awards and direct uploads | Targeted pytest run across the corresponding test modules | Passed; hosted live-flow test remained opt-in and skipped |
| Frontend helpers, including stale-update rejection and earning a clue again | `npm test` in `frontend` | 52 passed |
| Host cancellation, double-click protection, retry, player lobby return and earning a clue again | `npx playwright test tests/e2e/reset-session.spec.ts --project=desktop --project=phone --project=iphone-webkit` in `frontend` | 9 passed |
| Production compilation | `npm run build` in `frontend` | Passed; existing bundle-size warning |
| Final type check | `npm --prefix frontend run typecheck` | Passed |
| Whitespace | `git diff --check` | Passed |

Tests initially failed for the missing reset route/repository function. New
notification tests also failed before implementing the reset-version baseline
and stale-update guard. The old-upload allowance regression reproduced the
quota failure before upload invalidation was added. All were subsequently green.
Initial browser failures were incorrect test selectors, corrected against the
rendered controls. No checkpoint commits were created.

Coverage percentage was not measured: pytest-cov is not installed. Browser tests
use deterministic API/WebSocket fixtures; SQL tests execute actual migrations
against disposable local PostgreSQL. No live session was reset during testing.

## Rollout

Apply `20260101000038_reset_session.sql` before deploying the updated backend and
frontend. This migration installs the reset capability; it does not reset any
existing room. The reset feature has not been deployed or applied to hosted
Supabase in this task.

The latest `challenges/challenges.md` content was separately synced through the
Supabase HTTPS API: 8 catalog records and 16 eligible session challenges updated.
All 49 catalog entries were verified afterward, with tier counts 18 / 21 / 10.
Migration `20260101000039_refresh_challenge_catalog.sql` preserves that snapshot
for reproducibility; the SQL migration itself was not recorded as applied to the
hosted database. Its local catalog tests passed (2 tests).

## Self-evaluation

| Axis | Score | Evidence / improvement |
|---|---|---|
| Accuracy | 4/5 | API, SQL and browser checks pass; production reset remains unverified until rollout. |
| Completeness | 4/5 | Accepted behavior implemented; migration and app deployment are still pending. |
| Clarity | 5/5 | Confirmation names the data cleared and the teams/settings retained. |
| Actionability | 4/5 | Migration and deployment order documented; deployment requires separate authorization. |
| Conciseness | 4/5 | Upload invalidation adds SQL repetition to preserve existing capability behavior. |

Overall: 4.2/5. Next improvements: deploy the migration and app with approval,
then verify on a dedicated hosted test room; measure coverage when tooling is
available. Would the user agree with this assessment? Likely, provided the local
implementation and live deployment status remain explicit.
