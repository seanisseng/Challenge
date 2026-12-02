from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import repo
from app.config import get_settings
from app.main import app
from app.routers import admin
from app import direct_uploads


@pytest.fixture
def reset(monkeypatch):
    monkeypatch.setenv('ADMIN_PIN', 'reset-tests')
    get_settings.cache_clear()
    action = Mock()
    broadcast, cancel = AsyncMock(), AsyncMock()
    monkeypatch.setattr(repo, 'reset_session', action, raising=False)
    monkeypatch.setattr(admin.hub, 'broadcast', broadcast)
    monkeypatch.setattr(admin.map_runtime, 'cancel', cancel)
    yield TestClient(app), {'X-Admin-Token': get_settings().admin_token}, action, broadcast, cancel
    get_settings.cache_clear()


def test_reset_requires_admin_and_valid_confirmation_version(reset):
    client, headers, action, broadcast, cancel = reset
    url = '/api/admin/sessions/selected/reset'
    assert client.post(url, json={'expected_version': 0}).status_code == 401
    for body in ({}, {'expected_version': -1,'confirmation':'reset'}, {'expected_version': 0.5,'confirmation':'reset'},
                 {'expected_version':0}, {'expected_version':0,'confirmation':'reveal'},
                 {'expected_version':0,'confirmation':'RESET'}, {'expected_version':0,'confirmation':'reset '}):
        assert client.post(url, headers=headers, json=body).status_code == 422
    action.assert_not_called()
    broadcast.assert_not_awaited()
    cancel.assert_not_awaited()


def test_reset_only_selected_session_and_refreshes_connected_players(reset):
    client, headers, action, broadcast, cancel = reset
    response = client.post('/api/admin/sessions/selected/reset', headers=headers,
                           json={'expected_version': 3,'confirmation':'reset'})
    assert response.status_code == 200
    assert response.json() == {'ok': True}
    action.assert_called_once_with('selected', 3)
    cancel.assert_awaited_once_with('selected')
    broadcast.assert_awaited_once_with('selected')


def test_failed_reset_does_not_broadcast_success(reset):
    client, headers, action, broadcast, cancel = reset
    action.side_effect = HTTPException(404, 'session not found')
    assert client.post('/api/admin/sessions/missing/reset', headers=headers,
                       json={'expected_version': 0,'confirmation':'reset'}).status_code == 404
    broadcast.assert_not_awaited()
    cancel.assert_not_awaited()


def test_repository_uses_replay_safe_reset_rpc(monkeypatch):
    action = Mock()
    monkeypatch.setattr(repo, 'rpc', action)
    repo.reset_session('selected', 2)
    action.assert_called_once_with('reset_session', {
        'p_session_id': 'selected', 'p_expected_version': 2,
    }, retry=True)


def test_old_upload_cannot_be_verified_after_reset(monkeypatch):
    query = Mock()
    query.select.return_value = query
    query.eq.return_value = query
    query.limit.return_value = query
    query.execute.return_value.data = [{
        'session_id': 'selected',
        'proof_upload_batches': {'invalidated': True, 'expires_at': '2099-01-01T00:00:00Z'},
    }]
    monkeypatch.setattr(repo, '_select', lambda _: query)
    session = Mock()
    monkeypatch.setattr(repo, 'get_session', session)
    with pytest.raises(HTTPException) as error:
        direct_uploads.get_upload('old-upload', 'team')
    assert error.value.status_code == 410
    session.assert_not_called()
