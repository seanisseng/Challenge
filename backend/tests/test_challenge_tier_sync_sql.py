"""Tier changes preserve game state and previously submitted challenges."""
import json
from pathlib import Path

MIGRATION = (Path(__file__).resolve().parents[1] / 'supabase/migrations/'
             '20260101000037_sync_challenge_tiers.sql').read_text(encoding='utf-8')


def test_tiers_match_document(full_database):
    document = Path(__file__).resolve().parents[2] / 'challenges/challenges.md'
    expected = []
    for line in document.read_text(encoding='utf-8').splitlines():
        cells = [cell.strip() for cell in line.strip('|').split('|')]
        if len(cells) == 6 and cells[0].isdigit():
            expected.append([int(cells[0]), cells[2], f'tier{cells[1]}'])
    actual = full_database('select json_build_array(sort_order,title,clue_tier) '
                           'from challenge_templates order by sort_order').stdout
    assert [json.loads(row) for row in actual.splitlines()] == expected


def test_tier_sync_is_repeatable_and_preserves_other_fields(full_database):
    sql = full_database
    session = sql("select session_id from create_session('Tier sync',2,6)").stdout.strip()
    try:
        sql(f"""update challenges set clue_tier='tier2'
            where session_id='{session}' and title in ('Scenery, Twice','Natto for Everyone');
            update challenges set status='pending_approval'
            where session_id='{session}' and title='Natto for Everyone';""")
        # The standard update trigger advances updated_at for changed rows.
        snapshot = f"""select to_jsonb(c)-'clue_tier'-'updated_at' from challenges c
            where session_id='{session}' order by id"""
        before = sql(snapshot).stdout
        for _ in range(2):
            sql('begin;' + MIGRATION + 'commit;')
            assert sql(snapshot).stdout == before
            assert sql(f"""select title,clue_tier from challenges
                where session_id='{session}' and title in
                ('Scenery, Twice','Natto for Everyone') order by title""").stdout.strip() == (
                    'Natto for Everyone|tier2\nScenery, Twice|tier1')
    finally:
        sql(f"delete from game_sessions where id='{session}'")
