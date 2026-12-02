"""The reviewed catalog has exactly 16/16/8 clues and preserves existing unlocks."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / 'backend/supabase/migrations/20260101000040_refresh_clue_catalog.sql'


def document_rows():
    text = (ROOT / 'clues/clues.md').read_text(encoding='utf-8').split('## Host-only destination facts')[0]
    return [[f'tier{tier}', int(number)-1, title, body, None]
            for tier, number, title, body in re.findall(
                r'^\| T([123])-(\d{2}) \| (.*?) \| (.*?) \|$', text, re.M)]


def test_catalog_matches_reviewed_document_and_required_counts(full_database):
    sql = full_database
    actual = sql('select json_build_array(tier,sort_order,title,body,media_url) '
                 'from clues order by tier,sort_order').stdout.splitlines()
    expected = document_rows()
    assert [json.loads(row) for row in actual] == expected
    assert {tier: sum(row[0] == tier for row in expected)
            for tier in ('tier1', 'tier2', 'tier3')} == {'tier1': 16, 'tier2': 16, 'tier3': 8}
    for tier, _, title, body, _ in expected:
        if tier != 'tier3':
            assert not re.search(r'\b(?:401|920|C1)\b', title+' '+body)
    assert sql("select count(*) from clues where tier='tier2' and body ilike '%underpass%'").stdout.strip() == '0'


def test_refresh_is_repeatable_and_preserves_awards_and_ids(full_database):
    sql = full_database
    session = sql("select session_id from create_session('Clue refresh',1,6)").stdout.strip()
    try:
        team = sql(f"select id from teams where session_id='{session}'").stdout.strip()
        clue = sql("select id from clues where tier='tier1' and sort_order=7").stdout.strip()
        challenge = sql(f"select id from challenges where session_id='{session}' limit 1").stdout.strip()
        sql(f"""insert into team_clues(team_id,clue_id,challenge_id) values('{team}','{clue}','{challenge}');
            update challenges set clue_id='{clue}' where id='{challenge}';
            update clues set title='Old route clue',body='401' where id='{clue}';""")
        identities = sql('select id from clues order by id').stdout
        awards = sql(f"select to_jsonb(t) from team_clues t where team_id='{team}'").stdout
        for _ in range(2):
            sql('begin;'+MIGRATION.read_text(encoding='utf-8')+'commit;')
            assert sql('select id from clues order by id').stdout == identities
            assert sql(f"select to_jsonb(t) from team_clues t where team_id='{team}'").stdout == awards
            assert sql(f"select clue_id from challenges where id='{challenge}'").stdout.strip() == clue
            assert sql(f"select body from clues where id='{clue}'").stdout.strip() == 'Horizon.'
    finally:
        sql(f"delete from game_sessions where id='{session}'")
