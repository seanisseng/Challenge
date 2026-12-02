-- Restart a room without changing teams, member tokens, clues or map settings.
alter table public.game_sessions add column reset_version integer not null default 0
    check (reset_version >= 0);
alter table public.proof_upload_batches add column invalidated boolean not null default false;

create or replace function public.reset_session(p_session_id uuid, p_expected_version integer)
returns void language plpgsql security definer set search_path = public as $$
declare s public.game_sessions;
begin
    -- Use the same session-first lock as submissions, reviews and board edits.
    select * into s from public.game_sessions where id = p_session_id for update;
    if not found then raise exception 'session not found' using errcode = 'PT404'; end if;
    if p_expected_version is null or p_expected_version < 0 then
        raise exception 'A valid reset version is required';
    end if;
    -- A lost response/repeated confirmation must not reset the next round.
    if s.reset_version = p_expected_version + 1 then return; end if;
    if s.reset_version <> p_expected_version then
        raise exception 'Session changed. Refresh before resetting.' using errcode = 'PT409';
    end if;
    if not exists (select 1 from public.challenge_templates) then
        raise exception 'The challenge catalog is empty; reset cancelled';
    end if;

    delete from public.team_clues where team_id in (
        select id from public.teams where session_id = p_session_id
    );
    delete from public.submissions where session_id = p_session_id;
    -- Keep upload capability tombstones until the original expiry for cleanup.
    -- Invalidated batches cannot be renewed/finalized or consume new quota.
    update public.proof_upload_batches set invalidated = true
        where session_id = p_session_id and not invalidated;
    delete from public.challenges where session_id = p_session_id;
    delete from public.map_location_shares where session_id = p_session_id;
    update public.game_sessions set status = 'lobby', board_visible = false,
        started_at = null, ended_at = null, map_started_at = null,
        map_paused_at = null, map_stage_floor = 0,
        map_visibility_revision = map_visibility_revision + 1,
        reset_version = reset_version + 1 where id = p_session_id;

    insert into public.challenges
        (session_id,title,location_area,completion_condition,clue_tier,sort_order,image_path)
    select p_session_id,title,location_area,completion_condition,clue_tier,
        (row_number() over (order by random()))::integer,image_path
    from public.challenge_templates;
    perform public.refill_board(p_session_id);
end $$;
revoke all on function public.reset_session(uuid,integer) from public,anon,authenticated;
grant execute on function public.reset_session(uuid,integer) to service_role;


-- Preserve the original upload expiry while fencing out the previous round.
create or replace function public.authorize_proof_uploads(
 p_request_id uuid,p_team_id uuid,p_member_id uuid,p_challenge_id uuid,p_files jsonb
) returns jsonb language plpgsql security definer set search_path=public as $$
declare b public.proof_upload_batches; s public.game_sessions; c public.challenges;
        item jsonb; upload_id uuid; i integer=0; extension text;
begin
 select gs.* into s from public.game_sessions gs join public.teams t on t.session_id=gs.id
 where t.id=p_team_id for update of gs;
 if not found then raise exception 'Session not found'; end if;
 if not exists(select 1 from public.team_members where id=p_member_id and team_id=p_team_id) then
  raise exception 'Member is not part of this team'; end if;
 select * into b from public.proof_upload_batches where team_id=p_team_id and request_id=p_request_id for update;
 if found then
  if b.invalidated then raise sqlstate 'PT410' using message='Session was reset. Start a new upload.'; end if;
  if b.challenge_id<>p_challenge_id or b.manifest<>p_files then raise exception 'Upload request does not match its original draft'; end if;
  if b.submission_id is not null then
   return jsonb_build_object('batch_id',b.id,'submission_id',b.submission_id,'uploads','[]'::jsonb);
  end if;
  if b.expires_at<=now() then raise sqlstate 'PT410' using message='Upload session expired. Start a new upload.'; end if;
 end if;
 select * into c from public.challenges where id=p_challenge_id and session_id=s.id;
 if not found or c.status='claimed' or not c.is_active or c.is_discarded
    or s.status<>'active' or not s.board_visible then raise sqlstate 'PT409' using message='Challenge is no longer open'; end if;
 if exists(select 1 from public.submissions where team_id=p_team_id and challenge_id=p_challenge_id and status='pending') then
  raise sqlstate 'PT409' using message='Your proof is awaiting host review'; end if;
 if jsonb_typeof(p_files) is distinct from 'array' or jsonb_array_length(p_files)>10 then raise exception 'Attach at most 10 files'; end if;
 if b.id is null then
  if (select count(*) from public.proof_uploads u join public.proof_upload_batches ub on ub.id=u.batch_id
      where ub.team_id=p_team_id and not ub.invalidated and ub.submission_id is null and ub.expires_at>now())+jsonb_array_length(p_files)>20 then
   raise sqlstate 'PT409' using message='Too many unfinished uploads. Resume your saved draft or try again after uploads expire.'; end if;
  insert into public.proof_upload_batches(request_id,session_id,team_id,member_id,challenge_id,manifest)
   values(p_request_id,s.id,p_team_id,p_member_id,p_challenge_id,p_files) returning * into b;
  for item in select value from jsonb_array_elements(p_files) loop
   if item->>'content_type' not in ('image/jpeg','image/png','image/webp','image/gif','image/heic','image/heif','video/mp4')
      or coalesce((item->>'size')::bigint,0)<=0
      or (item->>'size')::bigint>(case when item->>'content_type'='video/mp4' then 47185920 else 26214400 end)
      or coalesce(length(item->>'name'),0) not between 1 and 255 then raise exception 'Invalid upload metadata'; end if;
   extension=case item->>'content_type' when 'image/jpeg' then '.jpg' when 'image/png' then '.png'
    when 'image/webp' then '.webp' when 'image/gif' then '.gif' when 'image/heic' then '.heic'
    when 'image/heif' then '.heif' else '.mp4' end;
   upload_id=gen_random_uuid();
   insert into public.proof_uploads(id,batch_id,session_id,team_id,ordinal,path,name,content_type,size)
    values(upload_id,b.id,s.id,p_team_id,i,s.id::text||'/'||p_team_id::text||'/'||upload_id::text||extension,
           item->>'name',item->>'content_type',(item->>'size')::bigint);
   i=i+1;
  end loop;
 end if;
 -- A refreshed signed token gets a fresh cleanup horizon, while the session
 -- lock prevents issuing new capabilities after deletion commits.
 update public.proof_upload_batches set expires_at=now()+interval '25 hours' where id=b.id;
 return jsonb_build_object('batch_id',b.id,'submission_id',null,'uploads',
  coalesce((select jsonb_agg(to_jsonb(u) order by ordinal) from public.proof_uploads u where batch_id=b.id),'[]'::jsonb));
end $$;

create or replace function public.finalize_proof_uploads(p_batch_id uuid,p_team_id uuid,p_text text)
returns uuid language plpgsql security definer set search_path=public as $$
declare b public.proof_upload_batches; sid uuid; attachments jsonb;
begin
 select * into b from public.proof_upload_batches where id=p_batch_id and team_id=p_team_id;
 if not found then raise sqlstate 'PT404' using message='Upload session not found'; end if;
 perform id from public.game_sessions where id=b.session_id for update;
 if not found then raise sqlstate 'PT410' using message='Session was deleted'; end if;
 select * into b from public.proof_upload_batches where id=p_batch_id for update;
 if b.invalidated then raise sqlstate 'PT410' using message='Session was reset. Start a new upload.'; end if;
 if b.submission_id is not null then return b.submission_id; end if;
 if b.expires_at<=now() then raise sqlstate 'PT410' using message='Upload session expired'; end if;
 if exists(select 1 from public.proof_uploads where batch_id=b.id and verified_at is null) then
  raise sqlstate 'PT409' using message='Finish verifying all attachments first'; end if;
 if exists(select 1 from public.submissions where team_id=p_team_id and challenge_id=b.challenge_id and status='pending') then
  raise sqlstate 'PT409' using message='Your proof is awaiting host review'; end if;
 select coalesce(jsonb_agg(jsonb_strip_nulls(jsonb_build_object('path',path,'name',name,'content_type',content_type,
  'size',size,'duration_seconds',duration_seconds)) order by ordinal),'[]'::jsonb) into attachments
 from public.proof_uploads where batch_id=b.id;
 sid=public.submit_evidence(b.team_id,b.member_id,b.challenge_id,attachments,p_text);
 update public.proof_upload_batches set submission_id=sid where id=b.id;
 return sid;
end $$;

notify pgrst, 'reload schema';
