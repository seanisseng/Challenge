import json

import pytest


@pytest.fixture
def game(full_database):
    sql = full_database
    session = sql("select session_id from create_session('Reset game',2,6)").stdout.strip()
    other = sql("select session_id from create_session('Other game',1,6)").stdout.strip()
    yield sql, session, other
    sql(f"delete from game_sessions where id in ('{session}','{other}');"
        f"delete from proof_upload_batches where session_id='{session}'")


def test_reset_restores_catalog_clears_progress_and_keeps_teams_settings(game):
    sql, session, other = game
    sql(f"select set_board_visibility('{session}',true)")
    team, code = sql(f"select id,join_code from teams where session_id='{session}' limit 1").stdout.strip().split('|')
    member = sql(f"select member_id from join_team('{code}')").stdout.strip()
    challenge = sql(f"select id from challenges where session_id='{session}' and is_active limit 1").stdout.strip()
    proof = sql(f"select submit_evidence('{team}','{member}','{challenge}','[]','Complete')").stdout.strip()
    sql(f"select approve_submission('{proof}')")
    sql(f"""update challenges set is_discarded=true,is_active=false
        where session_id='{session}' and title='Scenery, Twice' and status='open';
        update game_sessions set status='ended',ended_at=now(),map_started_at=now(),
            map_paused_at=now(),map_stage_floor=1 where id='{session}';
        insert into map_location_shares(session_id,team_id,device_id,lat,lng,updated_at)
        values('{session}','{team}',gen_random_uuid(),1.3,103.8,now());""")
    state = f"select to_jsonb(s)-array['status','board_visible','started_at','ended_at','map_started_at','map_paused_at','map_stage_floor','map_visibility_revision','reset_version'] from game_sessions s where id='{session}'"
    teams = f"select to_jsonb(t) from teams t where session_id='{session}' order by id"
    members = f"select to_jsonb(m) from team_members m where team_id in (select id from teams where session_id='{session}') order by id"
    untouched = f"select to_jsonb(c) from challenges c where session_id='{other}' order by id"
    saved = [sql(q).stdout for q in (state, teams, members, untouched)]
    old_ids = sql(f"select id from challenges where session_id='{session}' order by id").stdout
    sql(f"select reset_session('{session}',0)")
    assert [sql(q).stdout for q in (state, teams, members, untouched)] == saved
    assert sql(f"select status,board_visible,started_at is null,ended_at is null,map_started_at is null,map_paused_at is null,map_stage_floor,reset_version from game_sessions where id='{session}'").stdout.strip() == 'lobby|f|t|t|t|t|0|1'
    assert sql(f"select count(*),count(*) filter(where is_active),count(*) filter(where status<>'open' or is_discarded) from challenges where session_id='{session}'").stdout.strip() == '49|6|0'
    assert sql(f"select id from challenges where session_id='{session}' order by id").stdout != old_ids
    for table in ('submissions', 'map_location_shares'):
        assert sql(f"select count(*) from {table} where session_id='{session}'").stdout.strip() == '0'
    assert sql(f"select count(*) from team_clues where team_id='{team}'").stdout.strip() == '0'
    assert sql(f"select count(*) from submission_events where submission_id='{proof}'").stdout.strip() == '0'
    # Lost responses/double clicks must not erase progress in the new game.
    sql(f"select set_board_visibility('{session}',true)")
    sql(f"select reset_session('{session}',0)")
    assert sql(f"select status,reset_version from game_sessions where id='{session}'").stdout.strip() == 'active|1'


def test_reset_rejects_missing_future_or_unauthorized_requests(game):
    sql, session, _ = game
    for version in ('null', '-1', '2'):
        assert sql(f"select reset_session('{session}',{version})", check=False).returncode != 0
    assert sql("select reset_session('00000000-0000-0000-0000-000000000000',0)", check=False).returncode != 0
    for role in ('anon', 'authenticated'):
        assert sql(f"set role {role};select reset_session('{session}',0)", check=False).returncode != 0


def test_reset_invalidates_old_uploads_without_deleting_capability_tombstones(game):
    sql, session, _ = game
    sql(f"select set_board_visibility('{session}',true)")
    team, code = sql(f"select id,join_code from teams where session_id='{session}' limit 1").stdout.strip().split('|')
    member = sql(f"select member_id from join_team('{code}')").stdout.strip()
    challenge = sql(f"select id from challenges where session_id='{session}' and is_active limit 1").stdout.strip()
    batch = json.loads(sql(f"select authorize_proof_uploads(gen_random_uuid(),'{team}','{member}','{challenge}','[]')").stdout)['batch_id']
    proof = sql(f"select finalize_proof_uploads('{batch}','{team}','Complete')").stdout.strip()
    sql(f"select reset_session('{session}',0); select set_board_visibility('{session}',true)")
    assert sql(f"select finalize_proof_uploads('{batch}','{team}','Old proof')", check=False).returncode != 0
    assert sql(f"select count(*) from proof_upload_batches where id='{batch}'").stdout.strip() == '1'
    assert sql(f"select count(*) from submissions where id='{proof}'").stdout.strip() == '0'


def test_reset_does_not_count_old_unfinished_uploads_against_new_round(game):
    sql, session, _ = game
    sql(f"select set_board_visibility('{session}',true)")
    team, code = sql(f"select id,join_code from teams where session_id='{session}' limit 1").stdout.strip().split('|')
    member = sql(f"select member_id from join_team('{code}')").stdout.strip()
    challenge = sql(f"select id from challenges where session_id='{session}' and is_active limit 1").stdout.strip()
    manifest = json.dumps([{'name': 'proof.jpg', 'content_type': 'image/jpeg', 'size': 10}] * 10)
    batch = ''
    for _ in range(2):
        batch = json.loads(sql(f"select authorize_proof_uploads(gen_random_uuid(),'{team}','{member}','{challenge}','{manifest}')").stdout)['batch_id']
    sql(f"select reset_session('{session}',0); select set_board_visibility('{session}',true)")
    fresh = sql(f"select id from challenges where session_id='{session}' and is_active limit 1").stdout.strip()
    sql(f"select authorize_proof_uploads(gen_random_uuid(),'{team}','{member}','{fresh}','{manifest}')")
    assert sql(f"select count(*) from proof_uploads where batch_id='{batch}'").stdout.strip() == '10'
