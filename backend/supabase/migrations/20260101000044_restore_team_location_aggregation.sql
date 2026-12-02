-- Restore voluntary multi-device sharing. Averaging is performed by the
-- browser; keeping this device-keyed storage permits independent consent and
-- stop/rejoin behavior. Preserve existing fixes, leases and game progress.
drop index if exists public.one_tracker_per_team;

create or replace function public.start_location_share(p_team_id uuid,p_device_id uuid)
returns jsonb language plpgsql security definer set search_path=public as $$
declare s public.game_sessions; r public.map_location_shares;
begin
    select gs.* into s from public.game_sessions gs join public.teams t on t.session_id=gs.id where t.id=p_team_id for update of gs;
    if not found or s.status<>'active' or s.playing_area is null then raise exception 'Location sharing is available during a configured active game'; end if;
    insert into public.map_location_shares(session_id,team_id,device_id)
    values(s.id,p_team_id,p_device_id)
    on conflict(team_id,device_id) do update set lease=gen_random_uuid(),lat=null,lng=null,
        accuracy_m=null,updated_at=null,tracking_started_at=clock_timestamp(),revision=nextval('public.map_location_revision_seq')
    returning * into r;
    return jsonb_build_object('lease',r.lease,'revision',r.revision);
end $$;

create or replace function public.update_map_location(p_team_id uuid,p_device_id uuid,p_lease uuid,p_lat double precision,p_lng double precision,p_accuracy_m double precision)
returns jsonb language plpgsql security definer set search_path=public as $$
declare s public.game_sessions; r public.map_location_shares;
begin
    -- Preserve the session-first lock order introduced for reset safety.
    select gs.* into s from public.game_sessions gs join public.teams t on t.session_id=gs.id where t.id=p_team_id for update of gs;
    if not found or s.status<>'active' then raise exception 'Location sharing is available during an active game'; end if;
    update public.map_location_shares l set lat=p_lat,lng=p_lng,accuracy_m=p_accuracy_m,
        updated_at=clock_timestamp(),revision=nextval('public.map_location_revision_seq')
    where l.team_id=p_team_id and l.device_id=p_device_id and l.lease=p_lease returning l.* into r;
    if not found then raise exception 'Location sharing has stopped; start sharing again'; end if;
    return jsonb_build_object('team_id',r.team_id,'device_id',r.device_id,'lat',r.lat,'lng',r.lng,'accuracy_m',r.accuracy_m,'updated_at',r.updated_at,'revision',r.revision);
end $$;
revoke all on function public.start_location_share(uuid,uuid),public.update_map_location(uuid,uuid,uuid,double precision,double precision,double precision) from public,anon,authenticated;
grant execute on function public.start_location_share(uuid,uuid),public.update_map_location(uuid,uuid,uuid,double precision,double precision,double precision) to service_role;
notify pgrst,'reload schema';
