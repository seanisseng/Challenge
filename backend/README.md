# Backend - API + Supabase Database

On 2026-12-03 (Singapore), Supabase MCP applied migration 46
(`fix_admin_snapshot_member_alias`, `20261202173154`) to repair admin session reads,
then migration 45 (`reveal_final_destination`, `20261202174353`) after approval.
Both live sessions now return HTTP 200. Before/after hashes confirmed unchanged
game data, and zero destinations were revealed. The pending app update replaces
End game with Reveal final destination and requires exact typed confirmations
(`reveal` / `reset`) in the UI and API. These UI/API safeguards require deployment.
See [reveal and admin-access verification](../docs/reveal-destination-verification.md).

Hosted Supabase now has all 44 repository migrations. Migration 44
(`restore_team_location_aggregation`, version `20261202171906`) was applied through
Supabase MCP on 2026-12-03 (Singapore time), restoring voluntary multi-device GPS
sharing without deleting existing fixes or leases. The browser combines consenting
devices into one accuracy-weighted team tracker. This averaging itself makes no
server calls; additional sharing phones still generate additional GPS uploads.
The single-phone restriction from migration 43 is superseded. Approved migrations 42
(`efficient_snapshots`, version `20261202153312`), 43 (`single_team_tracker`,
`20261202153314`) and 41 (`live_board_size`, `20261202155833`) were applied through
Supabase MCP on 2026-12-02. The new snapshot/board RPC guards were verified through
the API using null identities. The matching frontend/backend update is local: the deployment tool
reported a rejected call and the user explicitly chose to leave deployment pending.
Migration 42 adds revision checks, a single snapshot RPC, throttled presence and
paged history; the pending backend update relays events through Supabase Broadcast.
See [verification and rollout](../docs/efficient-state-verification.md).

Hosted migration audit on 2026-12-02: all 40 repository migrations are applied.
Supabase MCP installed `sync_challenge_tiers` (`20261202100625`),
`reset_session` (`20261202100710`), `refresh_challenge_catalog`
(`20261202100712`) and `refresh_clue_catalog` (`20261202100713`). Migration 36
was already present as `20261129155020`. The reset API was verified with a null
session ID and returned the expected `PT404` response. Before/after checksums
confirmed unchanged session settings, challenge state/order, teams, members,
submissions, unlocks and clue IDs. No live session was reset. All 40 clue records
match `clues/clues.md` exactly (16 / 16 / 8).

Direct proof uploads require migration `20260101000032_direct_proof_uploads.sql`.
The API authorizes private Storage paths, verifies uploaded bytes and 60-second
video duration, then finalizes one proof transactionally. Configure the
backend-only `CRON_SECRET` for daily Vercel orphan cleanup. See
[submission evidence](../docs/submission-evidence.md) for rollout and limits.

Migration `20260101000035_one_minute_proof_videos.sql` was applied to hosted
Supabase on 2026-11-29 as version `20261129093501`. The database accepts
60-second videos and rejects 60.1-second videos. Deploy the updated frontend
and backend to enable the one-minute limit throughout the app.

New-session forms and API requests default to eight teams. Apply migration
`20260101000031_saved_session_zones.sql` before deploying lobby shrinking:
new sessions save their default zones and destination atomically at creation,
and the host can shrink in the lobby or during an active game without starting
the countdown. Existing sessions and explicitly supplied plans are preserved.
The final-zone limit and ended-game restriction still apply.

Hosted migration audit on 2026-11-27: all 34 repository migrations are applied.
The remaining migrations were installed as `20261127110328` (24, timer seek),
`20261127110329` (25, timer pause), `20261127110330` (30, review RPC), and
`20261127110331` (31, saved zones). The API schema cache was refreshed and
`review_submission` was verified through the Supabase API using a null proof ID,
which correctly returned `Submission not found`. Existing sessions, challenge
rows, submissions and clue rewards were verified unchanged during application.

For multi-image/video/text proof submission, compressed upload copies, and
migration 26 deployment requirements, see [Submission evidence](../docs/submission-evidence.md).

Session deletion now includes durable Storage cleanup and shared-reference
preservation. See [Complete session deletion](../docs/session-deletion.md) for
migration 28, automatic retry behavior and operational checks.

New games default to Stage 2 at 60 minutes and Stage 3 at 120 minutes. Migration
29 (`20261118081829`, applied 2026-11-18) changes the database insert default;
existing saved schedules are not modified. The host can still edit these values
or clear them for manual-only stages.

FastAPI service plus the **Postgres/Supabase data layer** for the scavenger
hunt. The database folder (`supabase/`) is the heart of the project: the
sniping and clue-unlock mechanics are enforced in Postgres so they stay
race-safe no matter which client calls them.

```
backend/
  app/
    main.py            app wiring, CORS, routers
    config.py          env-driven settings + admin token derivation
    models.py          request schemas
    repo.py            every database and storage call
    snapshots.py       the payloads pushed to clients
    realtime.py        in-process WebSocket hub
    deps.py            the two credential gates
    routers/
      play.py          /api/join, /api/state, /api/submissions, /api/clues
      admin.py         PIN login, sessions, content, review
      ws.py            /ws
  tests/               pytest suite (unit + optional live flow)
  supabase/
    migrations/        schema, RLS, RPCs, storage, realtime, hardening
    seed.sql           optional demo session (not applied anywhere)
  requirements.txt
```

## Running the database

The database is **hosted on Supabase Cloud** - project `ceqfgjqwvuqhtsbmxfdn`
("Game 2 Challenge", `ap-southeast-1`, Postgres 17). There is no local database
container; nothing here needs Docker or the Supabase CLI.

Connection details live in `backend/.env`:

| Variable | Used for |
|----------|----------|
| `SUPABASE_URL` | `https://ceqfgjqwvuqhtsbmxfdn.supabase.co` |
| `SUPABASE_SECRET_KEY` | new-style `sb_secret_...` key - the only key the backend uses; bypasses RLS |
| `SUPABASE_SERVICE_ROLE_KEY` | legacy `eyJ...` JWT with the same privileges; either name works |
| `DATABASE_URL` | direct Postgres connection for `psql` / migration tooling |
| `ADMIN_PIN` | the host console PIN (never stored in the database) |

Set **one** of the two key variables - `config.service_key` takes whichever is
present. Both resolve to the `service_role` Postgres role, and Supabase is
deprecating the legacy `service_role` JWT by the end of 2026, so the
`sb_secret_...` secret key is the better choice.

No anon/publishable key is needed anywhere: the frontend never talks to
Supabase, and RLS has no policies for it to read.

Migration 20 was applied through Supabase MCP on 2026-11-15 as hosted version
`20261115142016` (`global_clue_catalog`); all 24 shared clues were verified.
Migrations 21/22 were applied on 2026-11-16 as hosted versions
`20261116054423` and `20261116055049`. Verify the live migration state with:

```sql
select * from supabase_migrations.schema_migrations order by version;
```

## Auth model

There are no user accounts anywhere - not in Supabase Auth, not in a table.

| Role | Credential | Where it lives | Sent as |
|------|-----------|----------------|---------|
| Host | a PIN | `ADMIN_PIN` in `backend/.env` | `X-Admin-Token` |
| Player | a per-team join code | `teams.join_code` | `X-Team-Token` after joining |

- **The admin token is derived, not stored.** `POST /api/admin/login` checks the
  PIN and returns `hmac_sha256(ADMIN_PIN, "challenge-admin-v1")`. Rotating
  `ADMIN_PIN` invalidates every token that was ever issued, with no session
  table to clean up.
- **A team code is a shared credential.** The host picks the team count when
  creating a session; the database generates one unique 6-character code per
  team. Every teammate enters only that code and receives the same shared team
  token. Rejoining preserves team clues, submissions and progress. One internal
  `team_members` access row is reused per team; legacy records/tokens remain valid.
- **Any teammate may rename their team.** `PATCH /api/team` derives the team
  from its token. Names are trimmed, limited to 40 characters and unique within
  the game regardless of case. The team code and credential do not change.
- **RLS stays on with zero policies.** Anon and authenticated have no table
  grants at all, so a leaked anon key reads nothing. Every query runs through
  the backend's service-role client.

## Entity relationships

```
game_sessions 1---* teams 1---* team_members
                 |     |
                 |     +---* team_clues *---1 clues
                 |     +---* submissions
                 +---* challenges *---1 submissions
submission_events *---1 submissions
```

### Tables

| Table | Purpose | Notable columns |
|-------|---------|-----------------|
| `game_sessions` | Game room + lifecycle | `room_code` unique, `status`, `team_count`, `active_task_limit`, `final_destination` |
| `teams` | One team slot per session | unique `(session_id, name)`, unique `join_code` |
| `team_members` | Internal shared access identity; legacy records retained | `name`, unique `(team_id, lower(name))`, unique `token` |
| `clues` | Permanent shared catalog, independent of sessions | `tier` (`tier1/2/3`), `body`, `media_url` |
| `challenges` | Pool + live board | `clue_tier`, `clue_id`, `status`, `is_active`, `claimed_by_team_id` |
| `submissions` | Photo proof + review | `photo_path`, `status`, `team_member_id`, `reviewed_by` |
| `team_clues` | Unlocked clue inventory | unique `(team_id, clue_id)` |
| `submission_events` | Audit trail | `event`, `actor_id` (text: member id or `'admin'`) |

### Enums

`session_status`: `lobby` -> `active` -> `ended`
`challenge_status`: `open` -> `pending_approval` -> `claimed`
`clue_tier`: `tier1` -> `tier2` -> `tier3`
`submission_status`: `pending` -> `approved` | `rejected`

## Sniping mechanics (enforced in Postgres)

- **Many pending, one winner.** A partial unique index permits unlimited
  `pending` submissions per challenge but only **one** `approved` row
  (`submissions_one_approved_per_challenge`). A second index stops a team from
  double-submitting the same challenge while pending.
- **Guard trigger.** `submissions_before_insert` locks the challenge and
  refuses inserts against a `claimed` challenge, and flips `open ->
  pending_approval` - so even a direct REST insert cannot cheat.
- **Atomic approval.** `approve_submission()` runs in one transaction: marks
  the winner, claims the challenge, grants the matching tier clue, auto-rejects
  rival pending submissions, and refills the board.
- **Clue rewards.** For every approved challenge, `approve_submission` filters
  the shared clue catalog to the rewarded tier, excludes clues the winning team
  already owns, and randomly grants one remaining clue. `challenges.clue_id`
  does not override the draw. Teams can collect multiple clues per tier;
  another team's inventory does not affect eligibility. If the team has
  exhausted the tier, approval succeeds without repeating an owned clue.
  The shared catalog requires migration `20260101000020` on the hosted database.
  A missing tier aborts approval; an exhausted tier still succeeds without a duplicate.

## RPC reference

All are `SECURITY DEFINER` and executable only by `service_role`.

| RPC | Effect |
|-----|--------|
| `generate_join_code()` | 6 chars from a 32-char alphabet with no `0/O/1/I/L` |
| `create_session(name, team_count, task_limit?, room_code?)` | Creates team slots and a hidden, prepopulated challenge board |
| `join_team(join_code, member_name?)` | Returns shared team access; legacy name argument is ignored |
| `rename_team(team_id, name)` | Legacy service-role-only maintenance RPC; player rename API requests are forbidden |
| `submit_proof(team_id, member_id, challenge_id, photo_path, photo_url?)` | Creates a pending submission |
| `approve_submission(submission_id, note?)` | Claims the challenge, grants the clue, rejects rivals, refills |
| `reject_submission(submission_id, note?)` | Rejects; reopens the board if it was the last pending |
| `refill_board(session_id)` | Retires claimed challenges, activates pool up to `active_task_limit` |
| `set_board_visibility(session_id, visible)` | Reveal/start the board or hide it without losing the preview |
| `discard_challenge(session_id, challenge_id)` | Permanently remove for this session, reject pending proofs and refill |
| `reorder_challenge_queue(session_id, ids, expected_ids)` | Save a complete queue order; reject stale or invalid orders |
| `defer_challenge(session_id, challenge_id)` | Legacy alias for session-local removal |

## API surface

Team endpoints take `X-Team-Token`; admin endpoints take `X-Admin-Token`
(except login).

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| `POST` | `/api/admin/login` | PIN body | Returns the derived admin token |
| `GET` | `/api/admin/sessions` | admin | List sessions |
| `POST` | `/api/admin/sessions` | admin | Create a session + team codes |
| `GET` | `/api/admin/sessions/{id}/state` | admin | Full console snapshot |
| `POST` | `/api/admin/sessions/{id}/start` | admin | Activate the board, go live |
| `POST` | `/api/admin/sessions/{id}/board/reveal` | admin | Reveal the prepared board; starts a lobby game |
| `POST` | `/api/admin/sessions/{id}/board/hide` | admin | Hide challenges from teams and block new proofs |
| `POST` | `/api/admin/sessions/{id}/challenges/{challenge_id}/discard` | admin | Remove a queued or live challenge for this game |
| `POST` | `/api/admin/sessions/{id}/queue/reorder` | admin | Save queue order with stale-order protection |
| `POST` | `/api/admin/sessions/{id}/challenges/{challenge_id}/defer` | admin | Legacy alias for removal |
| `POST` | `/api/admin/sessions/{id}/end` | admin | End the game |
| `POST` | `/api/admin/sessions/{id}/challenges` | admin | Add a challenge (goes live if there is room) |
| `GET` | `/api/admin/sessions/{id}/clues` | admin | Read the shared catalog after validating the session |
| `POST` | `/api/admin/submissions/{id}/approve` | admin | Approve a proof |
| `POST` | `/api/admin/submissions/{id}/reject` | admin | Reject a proof |
| `GET` | `/api/admin/submissions/{id}/photo` | admin | Short-lived signed photo URL |
| `DELETE` | `/api/admin/members/{id}` | admin | Remove a player |
| `POST` | `/api/join` | none | Join or rejoin using a team code, returns shared access |
| `PATCH` | `/api/team` | team | Change own team name and broadcast the update |
| `GET` | `/api/state` | team | Full player snapshot |
| `GET` | `/api/state?view=board` | team | Board-first restore with own submission statuses; remaining panels load later |
| `POST` | `/api/submissions` | team | Upload photo proof (multipart) |
| `GET` | `/api/clues` | team | Only this team's unlocked clues |
| `WS` | `/ws?token=...` or `/ws?admin_token=...&session_id=...` | either | Live snapshots |

`POST /api/join?view=board` also returns the lightweight response. Both endpoints
default to full snapshots for older clients. Board-first loading performs three
data reads in parallel after authentication (session, active challenges, own
submissions); it defers the presence write, clue reads, scores and map reads to
the later full-state request. Visibility and pending-proof protection remain in
the initial response. No database migration is required.

## Live updates

Transient room/game snapshot-read failures send `sync_required` instead of
disconnecting every healthy listener. Clients refresh through authenticated
HTTP while heartbeats continue, and subsequent pushes recover normally. Dead
or unresponsive sockets are still removed. Map visibility failures still close
connections to withhold locations when permission cannot be checked.

`app/realtime.py` keeps one in-process room per session. Every mutation ends
with `hub.broadcast(session_id)`, which rebuilds the snapshot and pushes a
tailored payload to each subscriber: players get their own clues and
submission states, the admin gets all teams and pending proofs.

This replaces Supabase Realtime deliberately. Without a JWT there is no
`auth.uid()`, so RLS cannot filter rows per team - the backend does the
filtering instead. The trade-off is that the API must run as a single process
(no horizontal scaling) and a restart drops sockets, which the client handles
by reconnecting with backoff.

Proof photos are never in the broadcast payload; the admin fetches a signed URL
on demand from `/api/admin/submissions/{id}/photo`. Challenge reference images
are public game assets; their stable `image_url` is included in board snapshots.

## Storage

Bucket **`challenge-proofs`** (private, 25 MiB, images only). Path convention:

```
{session_id}/{team_id}/{uuid}.{ext}
```

Nothing is reachable directly: anon and authenticated have no `storage.objects`
grants. The backend uploads with the service-role key and mints short-lived
signed URLs for the admin console.

Bucket **`challenge-assets`** holds optional challenge reference photos (public
read, 10 MiB per image, JPEG / PNG / WebP). Only the backend service role can
write. `challenges.image_path` stores an object key; snapshots derive the public
URL. See [Supabase public bucket access](https://supabase.com/docs/guides/storage/buckets/fundamentals).

Reference photos come with the built-in challenge pool. The replacement upload route is
`POST /api/admin/sessions/{session_id}/challenges/{challenge_id}/image`, with an
admin token and multipart `file`. It validates ownership, MIME type, emptiness,
and the smaller of `MAX_UPLOAD_BYTES` and 10 MiB, then broadcasts the new URL.
Missing reference photos are hidden gracefully on both boards. Uploading a new
image replaces the challenge's reference; previous objects remain in storage.

## Admin board controls

**Change board size** on the Board tab lets hosts change the live challenge limit
from 1 to 24 in a lobby or during play. Increasing draws from the saved queue;
reducing returns the last open cards to the front of that queue. Challenges with
pending proof stay live; requests below their count return HTTP 409. No proofs,
claims, clue rewards or discarded tasks are reset. An exhausted queue may leave
the board below the configured limit. Ended games cannot be resized.

This feature requires `20260101000041_live_board_size.sql` and the corresponding
frontend/backend deployment, currently pending explicit deployment approval.
`POST /api/admin/sessions/{session_id}/board/size` accepts `active_task_limit`,
`expected_limit` and `expected_reset_version`. Session locking serializes resize
with submissions and reviews; stale host limits/reset versions are rejected.
Successful changes broadcast a fresh snapshot to connected hosts and teams.

The host header includes **Reset session**, with confirmation. Apply migration
`20260101000038_reset_session.sql` before deploying the updated backend/frontend.
Reset keeps the session ID, room code, teams, player access, global clue catalog
and map settings. It clears submissions, reviews, claims, unlocked clues and live
locations, stops the shrink timer, and returns everyone to a hidden lobby board.
The current built-in challenge catalog is copied and shuffled again, restoring
removed challenges and clearing session-only challenge changes.

Reset is atomic and serialized with submissions/reviews. The confirmation sends
an expected reset version, so double clicks and retried requests cannot erase a
new round. Old upload batches are invalidated; their capability records remain
until the original expiry so orphan-media cleanup can safely remove their files.
Legacy session-owned media remains subject to normal session-deletion cleanup.
Connected players keep their access and receive the reset state immediately.

Every new session receives the 49 built-in challenges from `challenge_templates`.
Apply migration `20260101000033_random_challenge_board.sql` to shuffle that pool
once per new session. The opening board takes the first `active_task_limit`
challenges; replacements follow the saved queue order, including host edits.
Refreshing, hiding or revealing the board does not reshuffle it. Existing games
keep their order. The opening board is prepared immediately but hidden from
teams. Migration 0014 also prepares existing lobby boards and fills existing
empty lobby pools.
The Content tab is replaced by a Board view and a separate Clues tab.

Migrations 33 and 34 were applied to hosted Supabase on 2026-11-27 as
`20261127103746` (`random_challenge_board`) and `20261127103747`
(`sync_challenge_catalog`). Migration 34 matches `challenges/challenges.md`,
updates untouched open challenges in unfinished games, and appends missing
entries to their queues. Claimed, discarded and previously submitted challenges
retain their content; IDs, submissions, rewards and existing queue positions are
preserved. Ended games are unchanged. The shared `challenge7.jpg` reference was
uploaded and verified. New sessions use all 49 updated entries.

- **Reveal Board** starts a lobby session and shows the prepared challenges to teams.
- **Hide Board** removes challenges from team snapshots and blocks submissions.
  The admin preview, queue, existing reviews and unlocked clues remain available.
- **×** on either a queued or live challenge removes it for the rest of that
  session. It cannot return through a refill, reorder or hide/reveal cycle.
  Removing a live challenge rejects all its pending submissions with a visible
  explanation, records review events and brings in the next eligible challenge.
  Previously rejected proofs cannot later win approval. Claimed challenges and
  ended games cannot be moved.
- The queue shows the next six challenges with an option to show all. Queue
  details are included only in admin snapshots. Drag a grip using mouse or touch
  to reorder; dragging expands the full queue and dropping saves once. Arrow
  buttons and arrow keys on the grip provide the same control without dragging.
  Escape or an interrupted drag
  cancels the preview. The queue scrolls as a dragged card approaches a viewport
  edge. Concurrent queue changes cancel a drag or reject a stale save with HTTP
  409 so another host's order is not silently overwritten.

Removed rows and submission history are retained with `is_discarded = true`.
New sessions copy fresh catalog rows, so removal affects only the current game.

The database enforces visibility, active-board membership and session ownership;
stale clients cannot submit to a hidden or moved challenge. Catalog templates
are service-role-only, and reuse the existing public reference object keys.
Changes to the built-in pool should update the canonical challenge file and use
a new migration to update `challenge_templates` for future sessions.

### Game2 content and reference photos

1. Apply `supabase/migrations/20260101000013_challenge_images.sql` in the SQL editor
   or with `psql` against the hosted database.
2. Apply `supabase/seed_challenges.sql`. It locks room `95Q2X3`, inserts the 29
   canonical challenges only if the pool is empty, and leaves them inactive.
   Apply migration 20 to populate the permanent clue catalog before play.
3. With a working service key in `backend/.env`, run from `backend/`:

   ```powershell
   .\.venv\Scripts\python.exe scripts/upload_challenge_assets.py --dry-run
   .\.venv\Scripts\python.exe scripts/upload_challenge_assets.py
   ```

The script checks that each local `challenges/challenge<N>.jpg` matches exactly
one row by `sort_order`, then upserts `{session_id}/challenge<N>.jpg` and links it
to that challenge. Run it before starting the hunt; a running UI refreshes on
its next snapshot. Reruns repair missing uploads without duplicating challenges.
For another session, pass `--room-code CODE` and optionally `--folder PATH`.

## Migrations

Timestamp-prefixed SQL in `supabase/migrations/`:

| File | Contents |
|------|----------|
| `*_0001_init_schema` | extensions, enums, tables |
| `*_0002_constraints_indexes` | partial indexes, indexes, triggers |
| `*_0003_helpers` | (superseded) auth-derived helper functions |
| `*_0004_rls_policies` | (superseded) the old auth policy matrix |
| `*_0005_rpc_functions` | (superseded) auth-based join / submit / approve |
| `*_0006_storage` | bucket + (superseded) storage policies |
| `*_0007_realtime` | publication + replica identity |
| `*_0008_hardening` | revoke `anon` EXECUTE on RPCs, pin trigger `search_path` |
| `*_0009_team_codes` | **the identity rewrite**: drops `admin_users` and all policies, adds `team_members` and `join_code`, rewrites every RPC |
| `*_0010_drop_legacy_auth_functions` | removes the dead auth-flavoured overloads |
| `*_0011_fix_create_session_ambiguity` | fixes the `room_code` OUT-parameter collision |
| `*_0012_member_name_case_insensitive` | unique `(team_id, lower(name))` |
| `*_0013_challenge_images` | optional reference image key + public assets bucket |
| `*_0014_board_controls` | built-in catalog, hidden preview, visibility and queue controls |
| `*_0015_board_reveal_events` | durable reveal identity for the player card-flop animation |
| `*_0016_queue_order_and_discards` | session-local removal, eligible-only refill and queue reordering |
| `*_0017_queue_conflict_response` | explicit HTTP conflict response for stale queue saves |
| `*_0018_approval_lock_order_and_clue_rotation` | one lock order for approve/reject/discard, clue fallback skips clues the team owns |
| `*_0019_random_unowned_clue_rewards` | every approved challenge randomly awards one same-tier clue the winning team does not own |
| `*_0020_global_clue_catalog` | shared permanent clues, preserved legacy unlocks, random global tier rewards |
| `*_0021_team_pool_access` | code-only joins reuse one shared team identity, preserving legacy access |
| `*_0022_team_names` | team-controlled names, case-insensitive room uniqueness |

`*_0018` is applied on the hosted project. It removes the `40P01` deadlock
between concurrent approvals and makes repeat wins of a clue tier rotate to the
next clue the team does not own. See `docs/backend-100-users.md` for the full
capacity work. Migration `*_0019` is also applied and supersedes the ordered
clue fallback with a random draw from the team's remaining clues in that tier.

To change the schema, add a new timestamped file to `supabase/migrations/` and
apply it to the project (SQL editor, `psql $DATABASE_URL`, or the Supabase MCP
tools). Keep the file in the repo so the schema stays reproducible from source.

## Backend app

For production, run `python -m app.server` from `backend/`. This entry point
uses one Uvicorn worker and rejects `WEB_CONCURRENCY` or `UVICORN_WORKERS` values
other than `1`. Keep the hosting replica/instance count at **one** as well.
Shared immediate broadcasting across processes is not implemented. `PORT` is
supported for hosting platforms. Development can continue using `--reload`.

The live hub rebuilds snapshots for connected rooms every 30 seconds as a
fallback for missed broadcasts. Failed snapshot/payload builds close affected
sockets so clients reconnect; ping/pong heartbeats detect silent connections.
Clients show Live after receiving data, and failed reconnects back off. The
periodic refresh does not replace the single-process requirement for immediate
updates. Deploy and restart the API to activate these changes; no database
migration is needed for this workflow update.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # fill in the keys and pick an ADMIN_PIN
uvicorn app.main:app --reload
```

- Health: <http://localhost:8000/health>
- Docs: <http://localhost:8000/docs>
- Tests: `python -m pytest`

### Tests

`tests/test_smoke.py`, `tests/test_api_surface.py`, and
`tests/test_realtime.py` need no database - they cover the routing surface,
both credential gates, and the WebSocket fan-out.

`tests/test_live_flow.py` drives a whole game against the hosted project
(create session, join two teams, race one challenge, approve, verify clue
unlock, reject, verify reopen) and deletes the session afterwards. It is
skipped unless you opt in:

```powershell
$env:CHALLENGE_LIVE_TESTS = "1"
.\.venv\Scripts\python.exe -m pytest tests/test_live_flow.py -v
```

## Demo data (`supabase/seed.sql`)

Optional and **not** applied to the hosted project. It calls `create_session`
for a 3-team "Sunset City Hunt", adds two clues per tier and eight challenges,
and prints the generated team codes. There are no auth users to create any
more - hand the printed codes out and play.


## Playing area and location sharing

Migration 23 adds private map configuration and expiring device fixes. It was
applied to hosted Supabase as `20261116071533` on 2026-11-16. New games persist
the default 7/5/3 km zones and hidden finish; existing games are not backfilled.
Shrink times are blank for manual control until the host sets them. Shrink area
advances one stage immediately and preserves future scheduled deadlines. The host saves a hidden destination and nested
circular stages, then starts the shrink countdown during an active game. Each
stage must contain the destination and fit inside the previous stage. Timers
use absolute server time and restore after restart. Current deployment uses
one backend process with the existing in-memory WebSocket room hub.

Players opt in per browser using Share my location. All teams and the host see
shared device positions under team names. Only the latest fix is kept; clients
hide fixes after two minutes and the backend clears expired coordinates every
30 seconds. Ending a game deletes shares. Devices need HTTPS and browser
location permission; visible-tab updates do not provide background tracking.
No Google API key is required. OSM standard tiles require attribution and
compliance with their best-effort public tile policy. Details and verification:
[playing-area-verification](../docs/playing-area-verification.md).
