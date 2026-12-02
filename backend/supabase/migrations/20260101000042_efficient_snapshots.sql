-- Revisions live outside game_sessions: cosmetic presence and GPS never
-- invalidate game history. Sequence values also distinguish recreated rooms.
-- A restrictive policy prevents future permissive browser policies from
-- exposing the backend relay, which can carry private GPS lease data.
do $$ begin
    if to_regclass('realtime.messages') is not null then
        execute $policy$create policy backend_relay_isolation on realtime.messages as restrictive
            for all to anon,authenticated using (realtime.topic()<>'challenge:backend-events')
            with check (realtime.topic()<>'challenge:backend-events')$policy$;
    end if;
end $$;
create sequence public.snapshot_revision_seq;
create table public.session_revisions (
    session_id uuid primary key references public.game_sessions(id) on delete cascade,
    game bigint not null default nextval('public.snapshot_revision_seq'),
    map bigint not null default nextval('public.snapshot_revision_seq')
);
insert into public.session_revisions(session_id) select id from public.game_sessions;
alter table public.session_revisions enable row level security;
revoke all on public.session_revisions,public.snapshot_revision_seq from public,anon,authenticated;
grant all on public.session_revisions,public.snapshot_revision_seq to service_role;

create function public.bump_snapshot_revision() returns trigger
language plpgsql security definer set search_path=public as $$
declare sid uuid; row_data jsonb; old_data jsonb;
begin
    row_data=case when tg_op='DELETE' then to_jsonb(old) else to_jsonb(new) end;
    if tg_table_name='game_sessions' then
        sid=(row_data->>'id')::uuid;
    elsif tg_table_name='team_members' then
        if tg_op='UPDATE' and (to_jsonb(new)-'last_seen_at')=(to_jsonb(old)-'last_seen_at') then return null; end if;
        select session_id into sid from public.teams where id=(row_data->>'team_id')::uuid;
    elsif tg_table_name='team_clues' then
        select session_id into sid from public.teams where id=(row_data->>'team_id')::uuid;
    else sid=(row_data->>'session_id')::uuid;
    end if;
    if sid is null or not exists(select 1 from public.game_sessions where id=sid) then return null; end if;
    insert into public.session_revisions(session_id) values(sid) on conflict do nothing;
    if tg_table_name='map_location_shares' then
        update public.session_revisions set map=nextval('public.snapshot_revision_seq') where session_id=sid;
    else
        update public.session_revisions set game=nextval('public.snapshot_revision_seq') where session_id=sid;
    end if;
    return null;
end $$;
revoke all on function public.bump_snapshot_revision() from public,anon,authenticated;
do $$ declare tab text; begin
    foreach tab in array array['game_sessions','teams','team_members','challenges','submissions','team_clues','map_location_shares'] loop
        execute format('create trigger snapshot_revision after insert or update or delete on public.%I for each row execute function public.bump_snapshot_revision()',tab);
    end loop;
end $$;
-- Catalog clue edits invalidate the games that have unlocked that clue.
create function public.bump_clue_snapshots() returns trigger language plpgsql security definer set search_path=public as $$
begin
    update public.session_revisions set game=nextval('public.snapshot_revision_seq')
      where session_id in(select t.session_id from public.teams t join public.team_clues u on u.team_id=t.id where u.clue_id=new.id);
    return null;
end $$;
revoke all on function public.bump_clue_snapshots() from public,anon,authenticated;
create trigger snapshot_clue_revision after update on public.clues for each row execute function public.bump_clue_snapshots();

create index submissions_team_history_idx on public.submissions(team_id,submitted_at desc,id desc);
create index submissions_session_history_idx on public.submissions(session_id,submitted_at desc,id desc);

-- Only the trusted backend can call this. Player identity is resolved here,
-- within the same statement snapshot as the revision and game data reads.
create function public.read_game_snapshot_data(p_session_id uuid,p_token uuid,p_since text,
    p_device uuid,p_lease uuid) returns jsonb
language plpgsql stable security definer set search_path=public as $$
declare s public.game_sessions; m public.team_members; t public.teams;
    sid uuid; tid uuid; tag text; rev public.session_revisions; result jsonb;
    game_same boolean; until_at timestamptz;
begin
    if p_token is not null then
        select * into m from public.team_members where token=p_token;
        if not found then raise sqlstate 'PT401' using message='invalid or missing team token'; end if;
        select * into t from public.teams where id=m.team_id;
        sid=t.session_id; tid=t.id;
    else
        if p_session_id is null then raise sqlstate 'PT401' using message='invalid or missing team token'; end if;
        sid=p_session_id;
    end if;
    select * into s from public.game_sessions where id=sid;
    if not found then raise sqlstate 'PT404' using message='Session not found'; end if;
    select * into rev from public.session_revisions where session_id=sid;
    -- A small map-only refresh every 30 seconds also reconciles lease expiry,
    -- expired fixes and scheduled shrink stages without reloading game history.
    tag=rev.game||':'||rev.map||':'||floor(extract(epoch from now())/30)::bigint;
    if tid is not null then
        select updated_at+interval '120 seconds' into until_at from public.map_location_shares
          where team_id=tid and device_id=p_device and lease=p_lease and lat is not null;
        tag=tag||':'||md5(coalesce(p_device::text,'')||':'||coalesce(p_lease::text,''));
    end if;
    result=jsonb_build_object('etag',tag,'unchanged',p_since is not null and p_since=tag);
    if p_since=tag then return result; end if;
    game_same=split_part(coalesce(p_since,''),':',1)=rev.game::text;
    result=result||jsonb_build_object('game_unchanged',game_same,'session',to_jsonb(s),
        'location_until',coalesce(extract(epoch from until_at),0),
        'member',case when tid is not null then to_jsonb(m)||jsonb_build_object('team',to_jsonb(t),'session',jsonb_build_object('id',sid)) else null end,
        'locations',coalesce((select jsonb_agg((to_jsonb(l)-'session_id'-'lease')||jsonb_build_object('team_name',lt.name))
          from public.map_location_shares l join public.teams lt on lt.id=l.team_id
          where l.session_id=sid and l.lat is not null and l.updated_at>=now()-interval '120 seconds'
          and (tid is null or l.team_id=tid or until_at>now() and not(l.team_id=any(coalesce(s.map_hidden_team_ids,'{}'::uuid[]))))),'[]'::jsonb));
    if game_same then return result; end if;
    result=result||jsonb_build_object(
        'board',coalesce((select jsonb_agg(to_jsonb(c) order by c.sort_order,c.created_at,c.id) from public.challenges c where c.session_id=sid and c.is_active and not c.is_discarded),'[]'::jsonb),
        'progress',coalesce((select jsonb_agg(jsonb_build_object('team_id',a.id,'team_name',a.name,
            'member_count',(select count(*) from public.team_members x where x.team_id=a.id),
            'clue_count',(select count(*) from public.team_clues x where x.team_id=a.id),
            'claimed_count',(select count(*) from public.challenges c where c.session_id=sid and c.claimed_by_team_id=a.id),
            'clue_tier_counts',jsonb_build_object(
              'tier1',(select count(*) from public.team_clues x join public.clues c on c.id=x.clue_id where x.team_id=a.id and c.tier='tier1'),
              'tier2',(select count(*) from public.team_clues x join public.clues c on c.id=x.clue_id where x.team_id=a.id and c.tier='tier2'),
              'tier3',(select count(*) from public.team_clues x join public.clues c on c.id=x.clue_id where x.team_id=a.id and c.tier='tier3'))) order by a.name) from public.teams a where a.session_id=sid),'[]'::jsonb),
        'clue_awards',coalesce((select jsonb_agg(to_jsonb(a) order by a.awarded_at desc) from
            (select u.id,u.team_id,a.name team_name,c.tier,u.unlocked_at awarded_at from public.team_clues u join public.teams a on a.id=u.team_id join public.clues c on c.id=u.clue_id where a.session_id=sid order by u.unlocked_at desc limit 50) a),'[]'::jsonb),
        'clues',coalesce((select jsonb_agg(jsonb_build_object('team_id',u.team_id,'id',c.id,'tier',c.tier,'title',c.title,'body',c.body,'media_url',c.media_url,'unlocked_at',u.unlocked_at) order by c.tier,u.unlocked_at)
            from public.team_clues u join public.clues c on c.id=u.clue_id join public.teams a on a.id=u.team_id where a.session_id=sid and (tid is null or u.team_id=tid)),'[]'::jsonb),
        'submissions',coalesce((select jsonb_agg(to_jsonb(h) order by h.submitted_at desc,h.id desc) from (
            select x.*,jsonb_build_object('title',c.title) challenges,jsonb_build_object('name',a.name) teams,jsonb_build_object('name',b.name) team_members
            from public.submissions x join public.challenges c on c.id=x.challenge_id join public.teams a on a.id=x.team_id left join public.team_members b on b.id=x.team_member_id
            where x.session_id=sid and (tid is null or x.team_id=tid) and (x.status='pending' or x.id in(
                select y.id from public.submissions y where y.session_id=sid and (tid is null or y.team_id=tid) order by y.submitted_at desc,y.id desc limit 100)
                or x.id in(select distinct on (y.team_id,y.challenge_id) y.id from public.submissions y join public.challenges c on c.id=y.challenge_id where y.session_id=sid and (tid is null or y.team_id=tid) and c.is_active order by y.team_id,y.challenge_id,y.submitted_at desc,y.id desc))
        ) h),'[]'::jsonb),
        'history_more',(select count(*)>100 from public.submissions x where x.session_id=sid and (tid is null or x.team_id=tid)));
    if tid is null then
        result=result||jsonb_build_object(
            'teams',coalesce((select jsonb_agg(to_jsonb(a) order by a.name) from public.teams a where a.session_id=sid),'[]'::jsonb),
            'members',coalesce((select jsonb_agg(to_jsonb(m)-'token') from public.team_members m join public.teams a on a.id=m.team_id where a.session_id=sid),'[]'::jsonb),
            'queue',coalesce((select jsonb_agg(to_jsonb(c) order by c.sort_order,c.created_at,c.id) from public.challenges c where c.session_id=sid and not c.is_active and not c.is_discarded and c.status='open'),'[]'::jsonb));
    end if;
    return result;
end $$;
revoke all on function public.read_game_snapshot_data(uuid,uuid,text,uuid,uuid) from public,anon,authenticated;
grant execute on function public.read_game_snapshot_data(uuid,uuid,text,uuid,uuid) to service_role;
-- Keep presence current without a write on every consistency check. The stable
-- helper above reads all data from one MVCC snapshot before this cosmetic write.
create function public.read_game_snapshot(p_session_id uuid,p_token uuid,p_since text,p_device uuid,p_lease uuid)
returns jsonb language plpgsql security definer set search_path=public as $$
declare result jsonb; begin
    result=public.read_game_snapshot_data(p_session_id,p_token,p_since,p_device,p_lease);
    if p_token is not null then
        update public.team_members set last_seen_at=now() where token=p_token and last_seen_at<now()-interval '90 seconds';
    end if;
    return result;
end $$;
revoke all on function public.read_game_snapshot(uuid,uuid,text,uuid,uuid) from public,anon,authenticated;
grant execute on function public.read_game_snapshot(uuid,uuid,text,uuid,uuid) to service_role;

create function public.read_submission_history(p_session_id uuid,p_team_id uuid,p_before uuid default null)
returns jsonb language plpgsql stable security definer set search_path=public as $$
declare boundary public.submissions; result jsonb; begin
    if p_session_id is null then raise sqlstate 'PT400' using message='Session required'; end if;
    if p_before is not null then
        select * into boundary from public.submissions where id=p_before and session_id=p_session_id and (p_team_id is null or team_id=p_team_id);
        if not found then raise sqlstate 'PT404' using message='Submission not found'; end if;
    end if;
    select coalesce(jsonb_agg(to_jsonb(h) order by submitted_at desc,id desc),'[]'::jsonb) into result from (
        select x.*,jsonb_build_object('title',c.title) challenges,jsonb_build_object('name',t.name) teams,
               jsonb_build_object('name',m.name) team_members
        from public.submissions x join public.challenges c on c.id=x.challenge_id join public.teams t on t.id=x.team_id left join public.team_members m on m.id=x.team_member_id
        where x.session_id=p_session_id and (p_team_id is null or x.team_id=p_team_id)
          and (p_before is null or (x.submitted_at,x.id)<(boundary.submitted_at,boundary.id))
        order by x.submitted_at desc,x.id desc limit 51
    ) h;
    return result;
end $$;
revoke all on function public.read_submission_history(uuid,uuid,uuid) from public,anon,authenticated;
grant execute on function public.read_submission_history(uuid,uuid,uuid) to service_role;
notify pgrst,'reload schema';
