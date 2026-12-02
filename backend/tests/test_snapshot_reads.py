from fastapi.testclient import TestClient
from app import repo, snapshots
from app.main import app


def test_conditional_player_read_uses_one_rpc_and_no_presence_write(monkeypatch):
    calls=[]
    def rpc(name, params, **kwargs):
        calls.append((name,params)); return {'etag':'1:2:3','unchanged':True}
    monkeypatch.setattr(repo,'rpc',rpc)
    monkeypatch.setattr(repo,'member_by_token',lambda _: (_ for _ in ()).throw(AssertionError('extra auth read')))
    response=TestClient(app).get('/api/state?efficient=true&since=1:2:3',headers={'X-Team-Token':'11111111-1111-4111-8111-111111111111'})
    assert response.status_code==304
    assert response.headers['cache-control']=='private, no-store'
    assert len(calls)==1 and calls[0][0]=='read_game_snapshot'


def test_invalid_player_token_does_not_become_admin_read(monkeypatch):
    monkeypatch.setattr(repo,'rpc',lambda *a,**k: (_ for _ in ()).throw(AssertionError('must reject before RPC')))
    assert TestClient(app).get('/api/state?efficient=true',headers={'X-Team-Token':'bad'}).status_code==401


def test_map_only_snapshot_never_exposes_finish_or_other_teams_clues():
    raw={'etag':'1:3:0','game_unchanged':True,'session':{
        'id':'s','name':'Game','room_code':'CODE','status':'active','team_count':2,'active_task_limit':6,
        'playing_area':{'stages':[]},'final_destination':{'lat':1,'lng':2}},
        'member':{'id':'m','name':'Team','team':{'id':'t','name':'Team'},'session':{'id':'s'}},'locations':[], 'location_until':0}
    payload=snapshots.optimized_payload(raw)
    assert payload['kind']=='team_update' and set(payload['changes'])=={'map','session'}
    assert 'final_destination' not in str(payload) and 'finish' not in payload['changes']['map']


def test_player_history_endpoint_derives_team_from_identity(monkeypatch):
    from app.deps import current_member
    seen=[]
    monkeypatch.setattr(repo,'submission_history',lambda session,team,before:seen.append((session,team,before)) or {'items':[], 'more':False,'next':None})
    app.dependency_overrides[current_member]=lambda:{'session':{'id':'s'},'team':{'id':'t'}}
    try:
        response=TestClient(app).get('/api/submissions/history')
        assert response.status_code==200 and seen==[('s','t',None)]
    finally:app.dependency_overrides.pop(current_member,None)
