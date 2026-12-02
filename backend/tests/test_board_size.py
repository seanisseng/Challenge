from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import repo, snapshots
from app.config import get_settings
from app.main import app
from app.routers.admin import hub


@pytest.fixture
def board_size(monkeypatch):
    monkeypatch.setenv('ADMIN_PIN', 'board-size-tests')
    get_settings.cache_clear()
    action, broadcast = Mock(), AsyncMock()
    monkeypatch.setattr(repo, 'set_board_size', action, raising=False)
    monkeypatch.setattr(hub, 'broadcast', broadcast)
    yield TestClient(app), {'X-Admin-Token': get_settings().admin_token}, action, broadcast
    get_settings.cache_clear()


def test_board_size_requires_admin_and_valid_integer_limits(board_size):
    client, headers, action, broadcast = board_size
    url = '/api/admin/sessions/selected/board/size'
    body = {'active_task_limit': 8, 'expected_limit': 6, 'expected_reset_version': 0}
    assert client.post(url, json=body).status_code == 401
    for value in (0, 25, 2.5, True, '8'):
        assert client.post(url, headers=headers, json={**body, 'active_task_limit': value}).status_code == 422
    assert client.post(url, headers=headers, json={'active_task_limit': 8}).status_code == 422
    action.assert_not_called()
    broadcast.assert_not_awaited()


def test_board_size_changes_only_selected_room_and_broadcasts(board_size):
    client, headers, action, broadcast = board_size
    response = client.post('/api/admin/sessions/selected/board/size', headers=headers,
                           json={'active_task_limit': 8, 'expected_limit': 6, 'expected_reset_version': 2})
    assert response.status_code == 200
    assert response.json() == {'ok': True}
    action.assert_called_once_with('selected', 8, 6, 2)
    broadcast.assert_awaited_once_with('selected')


def test_board_size_conflict_is_reported_without_broadcast(board_size):
    client, headers, action, broadcast = board_size
    action.side_effect = HTTPException(409, 'Review pending submissions first.')
    response = client.post('/api/admin/sessions/selected/board/size', headers=headers,
                           json={'active_task_limit': 1, 'expected_limit': 6})
    assert response.status_code == 409
    assert response.json()['detail'] == 'Review pending submissions first.'
    broadcast.assert_not_awaited()


def test_repository_uses_replay_safe_board_size_rpc(monkeypatch):
    action = Mock()
    monkeypatch.setattr(repo, 'rpc', action)
    repo.set_board_size('selected', 8, 6, 2)
    action.assert_called_once_with('set_board_size', {
        'p_session_id': 'selected', 'p_limit': 8,
        'p_expected_limit': 6, 'p_expected_reset_version': 2,
    })
    assert 'set_board_size' in repo.REPLAY_SAFE_RPCS


def test_live_updates_keep_reset_version_and_current_board_limit(monkeypatch):
    monkeypatch.setattr(repo,'read_game_snapshot',lambda **_: {
        'session':{'id':'selected','name':'Game','room_code':'CODE','team_count':2,'status':'active','board_visible':True,'active_task_limit':8,'reset_version':3},
        'board':[],'submissions':[],'clues':[]})
    monkeypatch.setattr(repo, 'get_session', lambda _: {
        'id': 'selected', 'status': 'active', 'board_visible': True,
        'active_task_limit': 8, 'reset_version': 3,
    })
    for name in ('list_teams', 'active_challenges', 'progress', 'recent_clue_awards',
                 'session_submissions', 'queued_challenges'):
        monkeypatch.setattr(repo, name, lambda *_: [])
    monkeypatch.setattr(repo, 'clues_by_team', lambda _: {})
    event = snapshots.admin_game_update(snapshots.game_data('selected'))
    assert event['changes']['session']['reset_version'] == 3
    assert event['changes']['session']['active_task_limit'] == 8
