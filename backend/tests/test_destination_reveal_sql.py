import pytest


@pytest.fixture
def game(full_database):
    sql=full_database
    session=sql("select session_id from create_session('Reveal destination',2,6)").stdout.strip()
    yield sql,session
    sql(f"delete from game_sessions where id='{session}'")


def test_reveal_is_explicit_active_only_and_idempotent(game):
    sql,session=game
    result=sql(f"select reveal_final_destination('{session}',0)",check=False)
    assert result.returncode!=0 and 'active' in result.stderr.lower()
    sql(f"select set_board_visibility('{session}',true)")
    before=sql(f"select map_visibility_revision from game_sessions where id='{session}'").stdout.strip()
    sql(f"select reveal_final_destination('{session}',0)")
    revealed=sql(f"select destination_revealed_at from game_sessions where id='{session}'").stdout.strip()
    assert revealed
    sql(f"select reveal_final_destination('{session}',0)")
    assert sql(f"select destination_revealed_at from game_sessions where id='{session}'").stdout.strip()==revealed
    assert int(sql(f"select map_visibility_revision from game_sessions where id='{session}'").stdout)==int(before)+1


def test_reset_clears_reveal_and_rejects_an_old_hosts_request(game):
    sql,session=game
    sql(f"select set_board_visibility('{session}',true); select reveal_final_destination('{session}',0)")
    sql(f"select reset_session('{session}',0)")
    assert sql(f"select destination_revealed_at is null from game_sessions where id='{session}'").stdout.strip()=='t'
    sql(f"select set_board_visibility('{session}',true)")
    result=sql(f"select reveal_final_destination('{session}',0)",check=False)
    assert result.returncode!=0 and 'changed' in result.stderr.lower()
    sql(f"select reveal_final_destination('{session}',1)")


def test_destination_required_and_only_backend_can_execute(game):
    sql,session=game
    sql(f"select set_board_visibility('{session}',true); update game_sessions set final_destination=null where id='{session}'")
    result=sql(f"select reveal_final_destination('{session}',0)",check=False)
    assert result.returncode!=0 and 'destination' in result.stderr.lower()
    for role in ('anon','authenticated'):
        result=sql(f"set role {role}; select reveal_final_destination('{session}',0)",check=False)
        assert result.returncode!=0 and 'permission denied' in result.stderr
