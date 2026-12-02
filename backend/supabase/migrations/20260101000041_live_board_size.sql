-- Change board capacity atomically without resetting the room or its progress.
create or replace function public.set_board_size(
    p_session_id uuid, p_limit integer, p_expected_limit integer,
    p_expected_reset_version integer default 0
) returns void language plpgsql security definer set search_path = public as $$
declare
    s public.game_sessions;
    pending_count integer;
    live_count integer;
    queue_base integer;
    returned uuid[];
begin
    select * into s from public.game_sessions where id=p_session_id for update;
    if not found then raise exception 'session not found' using errcode='PT404'; end if;
    if s.status='ended' then raise exception 'This game has ended' using errcode='PT409'; end if;
    if p_limit is null or p_limit not between 1 and 24
       or p_expected_limit is null or p_expected_limit not between 1 and 24 then
        raise exception 'Board size must be a whole number from 1 to 24';
    end if;
    if p_expected_reset_version is distinct from s.reset_version then
        raise exception 'Session was reset. Refresh before changing board size.' using errcode='PT409';
    end if;
    -- Retrying a committed request must not rotate any additional cards.
    if p_limit=s.active_task_limit then return; end if;
    if p_expected_limit<>s.active_task_limit then
        raise exception 'The board size changed. Refresh and try again.' using errcode='PT409';
    end if;

    select count(*) into pending_count from public.challenges
        where session_id=p_session_id and is_active and not is_discarded and status='pending_approval';
    if p_limit<pending_count then
        raise exception 'There are % challenges awaiting review. Review them before reducing the board below %.',
            pending_count,pending_count using errcode='PT409';
    end if;
    select count(*) into live_count from public.challenges
        where session_id=p_session_id and is_active and not is_discarded
          and status in ('open','pending_approval');
    if live_count>p_limit then
        select array_agg(id) into returned from (
            select id from public.challenges
            where session_id=p_session_id and is_active and not is_discarded and status='open'
            order by sort_order desc,created_at desc,id desc limit (live_count-p_limit)
        ) picked;
        update public.challenges set is_active=false where id=any(returned);
        -- Returned cards lead the queue; preserve their order and the old queue's order.
        select coalesce(max(sort_order),0) into queue_base from public.challenges
            where session_id=p_session_id and (is_active or is_discarded or status<>'open');
        with queued as (
            select id,row_number() over (
                order by case when id=any(returned) then 0 else 1 end,sort_order,created_at,id
            )::integer as position
            from public.challenges where session_id=p_session_id
                and not is_active and not is_discarded and status='open'
        )
        update public.challenges c set sort_order=queue_base+q.position
            from queued q where c.id=q.id;
    end if;
    update public.game_sessions set active_task_limit=p_limit where id=p_session_id;
    perform public.refill_board(p_session_id);
end $$;
revoke all on function public.set_board_size(uuid,integer,integer,integer) from public,anon,authenticated;
grant execute on function public.set_board_size(uuid,integer,integer,integer) to service_role;
notify pgrst, 'reload schema';
