-- One consenting player's phone supplies a team's GPS. A replacement can
-- claim the tracker after the current player stops or has no fix for 2 minutes.
alter table public.map_location_shares add column tracking_started_at timestamptz not null default now();
with ranked as (
    select team_id,device_id,row_number() over(partition by team_id order by updated_at desc nulls last,revision desc,device_id) position
    from public.map_location_shares
)
delete from public.map_location_shares l using ranked r
where l.team_id=r.team_id and l.device_id=r.device_id and r.position>1;
create unique index one_tracker_per_team on public.map_location_shares(team_id);

create or replace function public.start_location_share(p_team_id uuid,p_device_id uuid)
returns jsonb language plpgsql security definer set search_path=public as $$
declare s public.game_sessions; r public.map_location_shares;
begin
    select gs.* into s from public.game_sessions gs join public.teams t on t.session_id=gs.id where t.id=p_team_id for update of gs;
    if not found or s.status<>'active' or s.playing_area is null then raise exception 'Location sharing is available during a configured active game'; end if;
    select * into r from public.map_location_shares where team_id=p_team_id;
    if found and r.device_id<>p_device_id and coalesce(r.updated_at,r.tracking_started_at)>clock_timestamp()-interval '2 minutes' then
        raise sqlstate 'PT409' using message='A teammate is already sharing GPS for your team. You can share after they stop or their signal expires.';
    end if;
    delete from public.map_location_shares where team_id=p_team_id;
    insert into public.map_location_shares(session_id,team_id,device_id,tracking_started_at)
    values(s.id,p_team_id,p_device_id,clock_timestamp()) returning * into r;
    return jsonb_build_object('lease',r.lease,'revision',r.revision);
end $$;

create or replace function public.update_map_location(p_team_id uuid,p_device_id uuid,p_lease uuid,p_lat double precision,p_lng double precision,p_accuracy_m double precision)
returns jsonb language plpgsql security definer set search_path=public as $$
declare s public.game_sessions; r public.map_location_shares;
begin
    -- Match claim/reset lock order so a stale phone cannot resume while another
    -- phone takes over, and a reset cannot leave behind an old location grant.
    select gs.* into s from public.game_sessions gs join public.teams t on t.session_id=gs.id where t.id=p_team_id for update of gs;
    if not found or s.status<>'active' then raise exception 'Location sharing is available during an active game'; end if;
    update public.map_location_shares l set lat=p_lat,lng=p_lng,accuracy_m=p_accuracy_m,
        updated_at=clock_timestamp(),revision=nextval('public.map_location_revision_seq')
    where l.team_id=p_team_id and l.device_id=p_device_id and l.lease=p_lease returning l.* into r;
    if not found then
        raise sqlstate 'PT409' using message='This phone is no longer sharing GPS for your team. A teammate may have taken over; share again when the tracker is available.';
    end if;
    return jsonb_build_object('team_id',r.team_id,'device_id',r.device_id,'lat',r.lat,'lng',r.lng,'accuracy_m',r.accuracy_m,'updated_at',r.updated_at,'revision',r.revision);
end $$;
revoke all on function public.start_location_share(uuid,uuid),public.update_map_location(uuid,uuid,uuid,double precision,double precision,double precision) from public,anon,authenticated;
grant execute on function public.start_location_share(uuid,uuid),public.update_map_location(uuid,uuid,uuid,double precision,double precision,double precision) to service_role;
notify pgrst,'reload schema';
