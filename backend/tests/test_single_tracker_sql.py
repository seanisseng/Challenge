from concurrent.futures import ThreadPoolExecutor
import json
from uuid import uuid4
import pytest

@pytest.fixture
def game(full_database):
    sql=full_database
    session=sql("select session_id from create_session('Single tracker',2,6)").stdout.strip()
    sql(f"select set_board_visibility('{session}',true)")
    teams=sql(f"select id from teams where session_id='{session}' order by id").stdout.splitlines()
    yield sql,session,teams
    sql(f"delete from game_sessions where id='{session}'")

def start(sql,team,device):
    return json.loads(sql(f"select start_location_share('{team}','{device}')").stdout)

def test_only_one_player_can_track_a_team_and_stopping_allows_a_replacement(game):
    sql,_,teams=game;a,b=str(uuid4()),str(uuid4());team=teams[0]
    first=start(sql,team,a)
    blocked=sql(f"select start_location_share('{team}','{b}')",check=False)
    assert blocked.returncode!=0 and 'teammate' in blocked.stderr.lower()
    assert sql(f"select count(*) from map_location_shares where team_id='{team}'").stdout.strip()=='1'
    start(sql,teams[1],b)
    sql(f"select stop_location_share('{team}','{a}','{first['lease']}')")
    assert start(sql,team,b)['lease']!=first['lease']

def test_stale_tracker_can_be_replaced_and_old_lease_cannot_resume(game):
    sql,_,teams=game;team=teams[0];a,b=str(uuid4()),str(uuid4());first=start(sql,team,a)
    sql(f"update map_location_shares set tracking_started_at=now()-interval '3 minutes',updated_at=now()-interval '3 minutes' where team_id='{team}'")
    second=start(sql,team,b)
    result=sql(f"select update_map_location('{team}','{a}','{first['lease']}',1.3,103.8,10)",check=False)
    assert result.returncode!=0
    assert sql(f"select update_map_location('{team}','{b}','{second['lease']}',1.3,103.8,10)").returncode==0
    sql(f"select stop_location_share('{team}','{a}','{first['lease']}')")
    assert sql(f"select device_id from map_location_shares where team_id='{team}'").stdout.strip()==b

def test_simultaneous_players_cannot_both_become_the_tracker(game):
    sql,_,teams=game
    def claim(device):return sql(f"select start_location_share('{teams[0]}','{device}')",check=False).returncode
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(claim,[uuid4(),uuid4()]))
    assert sorted(results)==[0,3]
