from unittest.mock import AsyncMock,Mock
from fastapi.testclient import TestClient
from app import repo
from app.game_map import public_map
from app.main import app
from app.deps import require_admin
from app.realtime import hub


def test_finish_is_only_public_after_explicit_reveal():
    session={'status':'active','playing_area':{'stages':[]},'final_destination':{'lat':1.3,'lng':103.9,'private_note':'secret'}}
    assert public_map(session,[]).get('revealed_destination') is None
    session['destination_revealed_at']='2026-12-03T01:00:00Z'
    data=public_map(session,[])
    assert data['revealed_destination']=={'lat':1.3,'lng':103.9}
    assert data['destination_revealed_at']==session['destination_revealed_at']
    assert 'secret' not in str(data)


def test_reveal_api_requires_admin_and_broadcasts_complete_map(monkeypatch):
    reveal=Mock();broadcast=AsyncMock()
    monkeypatch.setattr(repo,'reveal_final_destination',reveal,raising=False)
    monkeypatch.setattr(hub,'broadcast',broadcast)
    client=TestClient(app)
    path='/api/admin/sessions/room/map/reveal-destination'
    assert client.post(path,json={'expected_reset_version':0}).status_code in (401,503)
    app.dependency_overrides[require_admin]=lambda:None
    try:
        for body in ({'expected_reset_version':3},{'expected_reset_version':3,'confirmation':'reset'},
                     {'expected_reset_version':3,'confirmation':'REVEAL'}):
            assert client.post(path,json=body).status_code==422
        reveal.assert_not_called()
        result=client.post(path,json={'expected_reset_version':3,'confirmation':'reveal'})
        assert result.status_code==200
        reveal.assert_called_once_with('room',3)
        broadcast.assert_awaited_once_with('room')
        assert client.post(path,json={'expected_reset_version':-1,'confirmation':'reveal'}).status_code==422
    finally:app.dependency_overrides.pop(require_admin,None)
