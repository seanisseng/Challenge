# Final destination reveal and typed confirmation

Implemented 2026-12-03 (Singapore). The host header's End game button is replaced
by Reveal final destination. This action keeps the game active and, after typed
confirmation, publishes the final destination to every player, including those
not sharing GPS. The confirmation must exactly match lowercase `reveal`.

The player popup says time is running out and asks everyone to head to the final
destination. It provides a View destination on map action. Acknowledgement is
stored per team/device, session, round and reveal timestamp. Late/reconnecting
players who have not acknowledged it still see it. A reset removes the reveal;
the next round can show a fresh notice. Private destination fields are never
included in player payloads; only lat/lng become public after host reveal.

Reset session also requires exact lowercase `reset`. Both confirmation controls
block submission with empty/wrong text, including Enter, clear the input when reopened,
prevent duplicate requests and validate the same words in their API schemas.
Server-side reset/reveal version checks still reject stale host requests.

## Live database status

- Migration 45 `reveal_final_destination` applied through Supabase MCP as
  `20261202174353`. Installing it adds a nullable column, functions and a trigger;
  it does not reset or reveal any session. Before/after hashes excluding the new
  nullable column confirmed unchanged sessions, teams, challenges, submissions,
  clues and unlocks. A read-only check found two sessions and zero reveals.
- Migration 46 `fix_admin_snapshot_member_alias` applied as `20261202173154`.
  Admin reads previously failed with `column reference "m.team_id" is ambiguous`.
  The migration repairs that alias in the snapshot helper, preserving its other
  logic. Before/after hashes confirmed unchanged game data. Both THE HUNT and
  Demo Session returned HTTP 200 from both admin state read paths after repair,
  and still returned 200 after migration 45.
- The database was not cleared. Inspection found two sessions, 16 teams, 98
  session challenges, 49 templates and 40 clues. There were zero submissions or
  team unlocks. Each session recorded one earlier reset; metadata does not
  establish who performed it or when. No live reset was performed in this work.

## Deployment status

The reveal UI/API and typed confirmation changes have **not been deployed**.
Their safeguards take effect after deploying frontend and backend together.
App deployment remains deferred per the user's earlier explicit instruction.
Do not infer that applying a database migration changes the live interface.

## Validation

- RED: new reveal SQL/API tests failed for missing function/endpoint; the admin
  snapshot regression reproduced the exact production alias error; typed API
  confirmation tests initially accepted missing words and failed as intended.
- Reveal/reset local SQL: seven passed. Snapshot SQL, including actual admin
  reads and member token redaction: seven passed.
- Backend regression suite before typed confirmation refinement: 208 passed,
  three skipped, one deselected. The deselected existing seed test expects an
  obsolete 29-entry catalog. Final reset/reveal API tests: seven passed.
- Frontend unit tests: 56 passed. Production build and TypeScript passed after
  typed confirmation and header placement; existing bundle-size warning remains.
- Final browser suite: 15 passed on desktop, phone and iPhone WebKit. This covers
  header replacement, typed confirmation, cancellation/retry, no duplicate reset,
  no-GPS map display, popup acknowledgement, late joins and round reset.
- No load test, live reveal, live reset, or app deployment was performed.

## Self-evaluation

| Axis | Score | Evidence / improvement |
|---|---|---|
| Accuracy | 4/5 | Live admin reads and unchanged-data hashes verified; reveal path tested locally, not in a live room. |
| Completeness | 5/5 | Reveal, popup, map, typed confirmations and requested migrations completed; deployment intentionally deferred. |
| Clarity | 5/5 | Live database repair and pending UI/API activation are explicitly distinguished. |
| Actionability | 5/5 | Migrations applied; frontend/backend build and targeted browser checks pass. |
| Conciseness | 4/5 | Existing dialogs, snapshot privacy and broadcast mechanisms reused. |

Overall: 4.6/5. Next steps when requested: deploy frontend/backend together and
verify a reveal only in an isolated test room. The user should agree provided the
pending deployment and unchanged live game data are made explicit.
