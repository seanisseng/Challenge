from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest


@pytest.fixture
def game(full_database):
    sql = full_database
    session = sql("select session_id from create_session('Board size',2,6)").stdout.strip()
    other = sql("select session_id from create_session('Other game',1,6)").stdout.strip()
    sql(f"select set_board_visibility('{session}',true)")
    yield sql, session, other
    sql(f"delete from game_sessions where id in ('{session}','{other}')")


def board(sql, session):
    return sql(f"select id from challenges where session_id='{session}' and is_active "
               "and status in ('open','pending_approval') order by sort_order,created_at,id").stdout.splitlines()


def queue(sql, session):
    return sql(f"select id from challenges where session_id='{session}' and not is_active "
               "and not is_discarded and status='open' order by sort_order,created_at,id").stdout.splitlines()


def test_increase_draws_next_queued_cards_and_preserves_game_state(game):
    sql, session, other = game
    live, queued = board(sql, session), queue(sql, session)
    snapshot = f"select to_jsonb(t)-'active_task_limit' from game_sessions t where id='{session}'"
    before = sql(snapshot).stdout
    other_board = board(sql, other)
    sql(f"select set_board_size('{session}',8,6,0)")
    assert board(sql, session) == live + queued[:2]
    assert queue(sql, session) == queued[2:]
    assert sql(snapshot).stdout == before
    assert board(sql, other) == other_board
    sql(f"select set_board_size('{session}',8,6,0)")  # lost response retry
    assert board(sql, session) == live + queued[:2]


def test_decrease_keeps_pending_proofs_and_returns_last_open_cards_to_queue(game):
    sql, session, _ = game
    live, queued = board(sql, session), queue(sql, session)
    team = sql(f"select id from teams where session_id='{session}' limit 1").stdout.strip()
    proof = sql(f"select submit_evidence('{team}',null,'{live[-1]}','[]','Proof')").stdout.strip()
    proof_snapshot = sql(f"select to_jsonb(t) from submissions t where id='{proof}'").stdout
    sql(f"select set_board_size('{session}',4,6,0)")
    assert board(sql, session) == live[:3] + live[-1:]
    assert queue(sql, session) == live[3:5] + queued
    assert sql(f"select to_jsonb(t) from submissions t where id='{proof}'").stdout == proof_snapshot
    sql(f"select set_board_size('{session}',6,4,0)")
    assert board(sql, session) == live[:3] + live[-1:] + live[3:5]
    assert queue(sql, session) == queued
    assert sql(f"select count(*) from challenges where session_id='{session}' and is_discarded").stdout.strip() == '0'


def test_cannot_shrink_below_pending_challenge_count(game):
    sql, session, _ = game
    live = board(sql, session)
    team = sql(f"select id from teams where session_id='{session}' limit 1").stdout.strip()
    for challenge in live[:2]:
        sql(f"select submit_evidence('{team}',null,'{challenge}','[]','Proof')")
    result = sql(f"select set_board_size('{session}',1,6,0)", check=False)
    assert result.returncode != 0 and 'awaiting review' in result.stderr
    assert board(sql, session) == live
    assert sql(f"select active_task_limit from game_sessions where id='{session}'").stdout.strip() == '6'


def test_exhausted_queue_and_discarded_cards_are_respected_in_hidden_lobby(game):
    sql, session, _ = game
    live = board(sql, session)
    sql(f"""update game_sessions set status='lobby',board_visible=false where id='{session}';
        update challenges set is_discarded=true where session_id='{session}' and not is_active;""")
    sql(f"select set_board_size('{session}',24,6,0)")
    assert board(sql, session) == live
    assert sql(f"select status,board_visible,active_task_limit from game_sessions where id='{session}'").stdout.strip() == 'lobby|f|24'


def test_stale_invalid_ended_and_unauthorized_requests_do_not_change_board(game):
    sql, session, _ = game
    before = board(sql, session)
    for limit, expected, version in [('null',6,0),(0,6,0),(25,6,0),(8,5,0),(8,6,1),(8,'null',0)]:
        assert sql(f"select set_board_size('{session}',{limit},{expected},{version})", check=False).returncode != 0
    assert sql("select set_board_size('00000000-0000-0000-0000-000000000000',8,6,0)", check=False).returncode != 0
    for role in ('anon', 'authenticated'):
        assert sql(f"set role {role};select set_board_size('{session}',8,6,0)", check=False).returncode != 0
    sql(f"update game_sessions set status='ended' where id='{session}'")
    assert sql(f"select set_board_size('{session}',8,6,0)", check=False).returncode != 0
    assert board(sql, session) == before


def test_concurrent_size_changes_have_one_winner(game):
    sql, session, _ = game
    barrier = Barrier(2)
    def resize(limit):
        barrier.wait(timeout=5)
        return sql(f"select set_board_size('{session}',{limit},6,0)", check=False)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(resize, (4,8)))
    assert sorted(r.returncode == 0 for r in results) == [False, True]
    limit = int(sql(f"select active_task_limit from game_sessions where id='{session}'").stdout.strip())
    assert len(board(sql, session)) == limit
    assert len(board(sql, session)) + len(queue(sql, session)) == 49
