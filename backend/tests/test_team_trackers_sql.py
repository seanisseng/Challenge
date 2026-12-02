from concurrent.futures import ThreadPoolExecutor
import json
from uuid import uuid4
import pytest

@pytest.fixture
def game(full_database):
    sql=full_database
    session=sql("select session_id from create_session('Team trackers',2,6)").stdout.strip()
    sql(f"select set_board_visibility('{session}',true)")
    teams=sql(f"select id from teams where session_id='{session}' order by id").stdout.splitlines()
    yield sql,session,teams
    sql(f"delete from game_sessions where id='{session}'")

def start(sql,team,device):
    return json.loads(sql(f"select start_location_share('{team}','{device}')").stdout)

def test_multiple_players_can_share_for_one_team_and_stop_independently(game):
    sql,_,teams=game;a,b=str(uuid4()),str(uuid4());team=teams[0]
    first=start(sql,team,a);second=start(sql,team,b)
    assert first['lease']!=second['lease']
    assert sql(f"select count(*) from map_location_shares where team_id='{team}'").stdout.strip()=='2'
    sql(f"select update_map_location('{team}','{a}','{first['lease']}',1.3,103.8,10)")
    sql(f"select update_map_location('{team}','{b}','{second['lease']}',1.31,103.81,20)")
    sql(f"select stop_location_share('{team}','{a}','{first['lease']}')")
    assert sql(f"select device_id from map_location_shares where team_id='{team}'").stdout.strip()==b


def test_rejoining_one_device_rotates_only_its_lease_and_keeps_teammates(game):
    sql,_,teams=game;team=teams[0];a,b=str(uuid4()),str(uuid4())
    first=start(sql,team,a);second=start(sql,team,b);renewed=start(sql,team,a)
    assert renewed['lease']!=first['lease']
    assert sql(f"select update_map_location('{team}','{a}','{first['lease']}',1.3,103.8,10)",check=False).returncode!=0
    assert sql(f"select update_map_location('{team}','{b}','{second['lease']}',1.3,103.8,10)").returncode==0
    sql(f"select stop_location_share('{team}','{a}','{first['lease']}')")
    assert sql(f"select count(*) from map_location_shares where team_id='{team}'").stdout.strip()=='2'


def test_simultaneous_players_can_both_share_without_replacing_each_other(game):
    sql,_,teams=game
    def claim(device):return sql(f"select start_location_share('{teams[0]}','{device}')",check=False).returncode
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(claim,[uuid4(),uuid4()]))
    assert results==[0,0]
    assert sql(f"select count(*) from map_location_shares where team_id='{teams[0]}'").stdout.strip()=='2'
