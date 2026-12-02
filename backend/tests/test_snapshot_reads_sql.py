import json
import pytest


@pytest.fixture
def room(full_database):
    sql = full_database
    session = sql("select session_id from create_session('Snapshots',2,6)").stdout.strip()
    sql(f"select set_board_visibility('{session}',true)")
    rows = sql(f"select join_code from teams where session_id='{session}' order by id").stdout.splitlines()
    tokens = [sql(f"select member_token from join_team('{code}')").stdout.strip() for code in rows]
    yield sql, session, tokens
    sql(f"delete from game_sessions where id='{session}'")


def read(sql, token, since=None):
    tag = 'null' if since is None else "'" + since + "'"
    return json.loads(sql(f"select read_game_snapshot(null,'{token}',{tag},null,null)").stdout)


def test_one_read_authenticates_and_unchanged_skips_game_data(room):
    sql, session, tokens = room
    first = read(sql, tokens[0])
    assert first['session']['id'] == session
    assert len(first['board']) == 6 and first['member']['token'] == tokens[0]
    again = read(sql, tokens[0], first['etag'])
    assert again['unchanged'] is True and 'board' not in again
    sql(f"update team_members set last_seen_at=now() where token='{tokens[0]}'")
    assert read(sql, tokens[0], first['etag'])['unchanged'] is True
    result = sql("select read_game_snapshot(null,gen_random_uuid(),null,null,null)", check=False)
    assert result.returncode != 0 and 'invalid' in result.stderr.lower()


def test_admin_snapshot_with_members_uses_no_ambiguous_plpgsql_alias(room):
    sql,session,tokens=room
    data=json.loads(sql(f"select read_game_snapshot('{session}',null,null,null,null)").stdout)
    assert data['member'] is None and len(data['teams'])==2
    assert len(data['members'])==2
    assert all('token' not in member for member in data['members'])
    assert len(data['board'])==6


def test_game_mutations_invalidate_and_private_clues_stay_separate(room):
    sql, session, tokens = room
    first = read(sql, tokens[0])
    team = first['member']['team']['id']
    clue = sql("select id from clues order by id limit 1").stdout.strip()
    sql(f"insert into team_clues(team_id,clue_id) values('{team}','{clue}')")
    newer = read(sql, tokens[0], first['etag'])
    assert newer['etag'] != first['etag'] and len(newer['clues']) == 1
    assert read(sql, tokens[1])['clues'] == []
    sql(f"update challenges set title='Updated' where id='{first['board'][0]['id']}'")
    assert read(sql, tokens[0], newer['etag'])['game_unchanged'] is False


def test_gps_only_change_does_not_fetch_game_history(room):
    sql, session, tokens = room
    first = read(sql, tokens[0])
    team = first['member']['team']['id']
    sql(f"insert into map_location_shares(session_id,team_id,device_id,lat,lng,updated_at) values('{session}','{team}',gen_random_uuid(),1.3,103.8,now())")
    newer = read(sql, tokens[0], first['etag'])
    assert newer['game_unchanged'] is True and newer['unchanged'] is False
    assert 'submissions' not in newer and 'board' not in newer


def test_snapshot_is_backend_only_and_history_is_bounded(room):
    sql, session, tokens = room
    first = read(sql, tokens[0]); team = first['member']['team']['id']; challenge = first['board'][0]['id']
    sql(f"insert into submissions(session_id,challenge_id,team_id,photo_path,proof_text,status,submitted_at) select '{session}','{challenge}','{team}',null,'Proof','rejected',now()-i*interval '1 second' from generate_series(1,130) i")
    data = read(sql, tokens[0])
    assert len(data['submissions']) == 100
    assert data['history_more'] is True
    result = sql(f"set role authenticated; select read_game_snapshot(null,'{tokens[0]}',null,null,null)", check=False)
    assert result.returncode != 0 and 'permission denied' in result.stderr


def test_history_pagination_has_no_duplicates_and_rejects_foreign_cursor(room):
    sql, session, tokens = room
    first=read(sql,tokens[0]);team=first['member']['team']['id'];challenge=first['board'][0]['id']
    sql(f"insert into submissions(session_id,challenge_id,team_id,proof_text,status,submitted_at) select '{session}','{challenge}','{team}','Proof','rejected',now() from generate_series(1,120)")
    page=json.loads(sql(f"select read_submission_history('{session}','{team}',null)").stdout)
    assert len(page)==51
    following=json.loads(sql(f"select read_submission_history('{session}','{team}','{page[49]['id']}')").stdout)
    assert len(following)==51 and not ({x['id'] for x in page[:50]} & {x['id'] for x in following})
    other=read(sql,tokens[1])['member']['team']['id']
    result=sql(f"select read_submission_history('{session}','{other}','{page[0]['id']}')",check=False)
    assert result.returncode!=0 and 'not found' in result.stderr


def test_pending_and_old_active_attempts_survive_history_window_and_presence_is_throttled(room):
    sql,session,tokens=room
    first=read(sql,tokens[0]);team=first['member']['team']['id'];challenge=first['board'][0]['id']
    sql(f"update team_members set last_seen_at=now()-interval '2 minutes' where token='{tokens[0]}'")
    old=sql(f"select last_seen_at from team_members where token='{tokens[0]}'").stdout
    again=read(sql,tokens[0],first['etag'])
    assert again['unchanged'] is True
    assert sql(f"select last_seen_at from team_members where token='{tokens[0]}'").stdout!=old
    sql(f"insert into submissions(session_id,challenge_id,team_id,proof_text,status,submitted_at) values('{session}','{challenge}','{team}','Old pending','pending',now()-interval '1 day')")
    other=first['board'][1]['id']
    sql(f"insert into submissions(session_id,challenge_id,team_id,proof_text,status) select '{session}','{other}','{team}','Recent','rejected' from generate_series(1,110)")
    data=read(sql,tokens[0])
    assert any(x['status']=='pending' and x['challenge_id']==challenge for x in data['submissions'])
