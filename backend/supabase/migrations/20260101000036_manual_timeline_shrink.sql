-- Timeline stage buttons can select a saved zone without starting the clock.
-- Live and paused clocks retain their existing seek behavior.
create or replace function public.seek_map_timer(p_session_id uuid,p_elapsed_seconds integer)
returns void language plpgsql security definer set search_path=public as $$
declare s public.game_sessions; duration integer; stage integer;
begin
    select * into s from public.game_sessions where id=p_session_id for update;
    if not found then raise exception 'session not found'; end if;
    if s.status not in ('lobby','active') or s.playing_area is null
       or (s.map_started_at is not null and s.status<>'active') then
        raise exception 'Configure the map in a lobby or active game first';
    end if;
    select coalesce(max((value->>'after_seconds')::integer),0) into duration
        from jsonb_array_elements(s.playing_area->'stages');
    if p_elapsed_seconds is null or p_elapsed_seconds<0 or p_elapsed_seconds>duration or duration=0 then
        raise exception 'Timer position is outside the scheduled stages';
    end if;
    if s.map_started_at is null and not exists(
        select 1 from jsonb_array_elements(s.playing_area->'stages')
        where (value->>'after_seconds')::integer=p_elapsed_seconds
    ) then
        raise exception 'Start the shrink countdown before adjusting its position';
    end if;
    select coalesce(max(ordinality::integer-1),0) into stage
        from jsonb_array_elements(s.playing_area->'stages') with ordinality
        where (value->>'after_seconds')::integer<=p_elapsed_seconds;
    update public.game_sessions set
        map_started_at=case when s.map_started_at is null then null
            else coalesce(map_paused_at,clock_timestamp())-make_interval(secs=>p_elapsed_seconds) end,
        map_stage_floor=stage where id=p_session_id;
end $$;
revoke all on function public.seek_map_timer(uuid,integer) from public,anon,authenticated;
grant execute on function public.seek_map_timer(uuid,integer) to service_role;
