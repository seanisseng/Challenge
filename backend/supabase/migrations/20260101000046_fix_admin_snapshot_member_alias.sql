-- Repair the admin-only snapshot query. The table alias `m` conflicted with
-- the PL/pgSQL member record of the same name. No data is changed or removed.
do $repair$
declare original text; repaired text;
begin
    original=pg_get_functiondef('public.read_game_snapshot_data(uuid,uuid,text,uuid,uuid)'::regprocedure);
    repaired=replace(original,
        'jsonb_agg(to_jsonb(m)-''token'') from public.team_members m join public.teams a on a.id=m.team_id',
        'jsonb_agg(to_jsonb(member_row)-''token'') from public.team_members member_row join public.teams a on a.id=member_row.team_id');
    if repaired=original then raise exception 'Expected admin snapshot query not found; repair cancelled'; end if;
    execute repaired;
end $repair$;
notify pgrst,'reload schema';
