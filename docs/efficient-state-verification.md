# Efficient game updates

Admin-access repair on 2026-12-03: migration 46 corrected an ambiguous table alias
in the admin snapshot branch. Both hosted admin sessions were verified loading
successfully; before/after data hashes were unchanged. Migration 45 was also
applied for the requested reveal feature, without revealing any destination.
See [current reveal/confirmation status](reveal-destination-verification.md).

Current GPS behavior (2026-12-03, Singapore): migration 44
`restore_team_location_aggregation` (`20261202171906`) supersedes migration 43's
single-phone restriction. Multiple consenting teammates can share independently;
the browser renders one accuracy-weighted tracker. Averaging adds no server calls
and has negligible server latency impact; each additional sharing device still
adds its own GPS uploads. Snapshot, revision, relay and polling improvements remain.
No app deployment was attempted for this restoration; deployment remains deferred.

Restoration checks: 54 frontend unit tests, 11 local SQL tests and four browser
tests passed, along with the production build. Tests cover concurrent independent
devices, per-device lease rotation, stopping one phone without stopping teammates,
weighted aggregation and map visibility on desktop/iPhone. Supabase MCP verified
the unique team-only index is absent, the per-device upsert is restored, and the
efficient snapshot RPC remains installed. All 44 migrations are recorded.

Implemented on 2026-12-02. After explicit approval, Supabase MCP applied migration
42 (`20261202153312`), 43 (`20261202153314`) and the separately approved missing
migration 41 (`20261202155833`). All 43 local migration names are present in hosted
history. Null-identity API calls returned expected `PT401`/`PT404` guards, confirming
the schema cache. A read-only SQL check confirmed one tracker per team (zero active
trackers at verification). No load test was run and no live room was resized/reset.

The Vercel deployment tool reported "user rejected MCP tool call". Deployment
history confirmed no new deployment. The user then explicitly selected "Leave
deployment pending"; no retry was made. Frontend/backend changes remain local.

## Behavior

- Full frontend reads and periodic refreshes use one backend-only RPC that
  authenticates team tokens and builds a consistent snapshot. Older API clients
  remain supported through the legacy read path.
- Durable revisions distinguish game changes from GPS changes. Unchanged
  requests return 304 with `Cache-Control: private, no-store`. Map-only updates
  retain the board, clues and submission data already on the screen.
- Healthy HTTP consistency checks run approximately every 60 seconds with 10%
  jitter. Fallback checks remain approximately every five seconds. Revision tags
  are saved only after an HTTP snapshot passes the existing race checks and is
  accepted. A 304 never reinstalls a cached, older game snapshot.
- Presence writes are throttled to once per 90 seconds per shared team member.
  Cosmetic presence writes do not invalidate game revisions.
- Routine history includes the latest 100 proofs, all pending proofs and the
  latest attempt for each active challenge. Older records are retained in the
  database. Host decision logs load older pages on demand; a team-scoped history
  API is also available. Cursor pagination uses timestamp and ID for stable ties.
- Backend instances exchange events through a private Supabase Broadcast topic.
  The service key remains on the backend. A restrictive Realtime policy protects
  that topic from anon/authenticated subscribers, including future broad policies.
  The relay can carry GPS leases and must never be exposed to browsers.
- Events are relayed even if the instance receiving a mutation has no local
  sockets. Remote recipients rebuild/filter their own payloads. Own-origin events
  are ignored. Bounded relay queues request reconciliation on overflow.
- Periodic socket reconciliation checks room revisions once per instance and
  sends map-only changes or nothing when game history is unchanged. Regular
  mutation broadcasts also use one bounded snapshot RPC.
- Session reset clears cached socket location permissions; a previous game's
  GPS lease cannot carry tracking access into the next game.
- Historical migration 43 enforced one consenting GPS phone per team. Concurrent claims
  cannot both succeed; a different phone can claim after a stop or two minutes
  without a fix. A replaced lease cannot resume or stop the new tracker. Existing
  duplicate GPS rows were reduced to their newest fix during migration. This
  restriction has been removed by migration 44 without further GPS deletions.
- The former single-player frontend displayed that player's actual coordinates and GPS accuracy,
  without averaging. Legacy multi-device snapshots deterministically select one
  latest fix. Other teammates' sharing controls are disabled while the current
  tracker is fresh; a server conflict stops retries. Existing per-device rival
  visibility rules are preserved.

## Expected effect

These are estimates from code paths, not measured throughput or cost savings.
For 60 active devices over five hours, regular HTTP checks decrease from roughly
36,000 to 18,000 when sockets work. Full refresh database API round trips decrease
from roughly 12-14 to one. Fallback request frequency stays similar but each check
uses one RPC; unchanged checks omit the response body and GPS-only changes omit
game history. Database work still occurs inside the RPC. Mutation volume,
instance count, media use and remaining monthly quotas still affect capacity.

## Validation

- RED: four SQL tests failed because `read_game_snapshot` did not exist; two API
  tests failed for the extra identity query/missing renderer; three relay tests
  failed because cross-instance dispatch did not exist.
- GREEN: six snapshot SQL tests passed using all migrations in disposable local
  PostgreSQL. Combined snapshot and board-size SQL checks passed 12 tests before
  final policy/presence refinements; the final snapshot suite passed again.
- Backend regression run: 203 passed, three skipped, one deselected. The
  deselected existing seed test expects 29 challenges, while the canonical file
  has 49. Its seed fixture is already outdated; this change does not modify it.
- Frontend unit tests: 54 passed. Production build and TypeScript passed, with
  the existing large-bundle warning.
- Browser checks: 21 passed on desktop, phone and iPhone WebKit. These cover the
  actual polling hook/API handling, on-demand history, reconnect and board size.
  The conditional-response hook test uses an in-browser fetch fixture because
  WebKit's Playwright route fulfillment rejects status 304.
- A single read-only private Supabase subscription reached `SUBSCRIBED` using
  the existing backend key. An initial attempt reported `CHANNEL_ERROR`; the
  retry succeeded. No game events were published in this live check.
- No coverage percentage or five-hour reliability claim is made. No checkpoint
  commits were created; repository Git metadata is outside the writable roots.
- Single-tracker SQL and existing map SQL tests: 11 passed. GPS/map browser
  checks: eight passed on desktop and iPhone WebKit. Frontend unit tests remained
  at 54 passing, and the final GPS production build passed.

## Rollout

1. Database migrations are complete through 44, verified through Supabase MCP.
2. App deployment remains pending at the user's explicit request. When requested,
   deploy backend and frontend together, then reload open clients. No new
   credential or browser Supabase integration is required.
3. Verify two backend instances can relay an isolated test-room update, and
   confirm 304/map-only responses, history pagination and team privacy.
4. Observe actual Vercel CPU/memory and Supabase egress/storage during ordinary
   use before claiming the five-hour event fits the free allowances.

If the relay is unavailable, periodic HTTP/socket reconciliation remains enabled.
The database migration must precede deployment: the new read paths require its
RPCs. To roll back the app, leave the additive revision tables/functions in place
until clients have reverted; do not remove them while updated clients are active.

## Self-evaluation

| Axis | Score | Evidence / improvement |
|---|---|---|
| Accuracy | 4/5 | SQL, API, relay and browser checks pass; hosted publish/receive and event-scale usage remain unmeasured. |
| Completeness | 5/5 | Requested reductions implemented and database migrations applied; app deployment deferred exactly as requested. |
| Clarity | 5/5 | Behavior, estimates, existing failure and rollout boundaries are distinguished. |
| Actionability | 5/5 | Database verified, app source/build ready and remaining deployment step documented. |
| Conciseness | 4/5 | Existing privacy renderers reused; one RPC replaces repeated query orchestration. |

Overall: 4.6/5. Highest-impact follow-ups: deploy when requested; verify actual
cross-instance delivery; inspect remaining monthly quotas. The user should agree
if local implementation is clearly distinguished from live deployment and proven
five-hour capacity.
