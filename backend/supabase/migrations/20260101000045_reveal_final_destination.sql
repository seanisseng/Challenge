-- Explicit host-controlled reveal. Adding this feature does not reveal any
-- destination, reset a room, or remove game data.
alter table public.game_sessions add column destination_revealed_at timestamptz;

create function public.reveal_final_destination(p_session_id uuid,p_expected_reset_version integer)
returns void language plpgsql security definer set search_path=public as $$
declare s public.game_sessions;
begin
    select * into s from public.game_sessions where id=p_session_id for update;
    if not found then raise sqlstate 'PT404' using message='Session not found'; end if;
    if p_expected_reset_version is distinct from s.reset_version then
        raise sqlstate 'PT409' using message='Session changed. Refresh before revealing the destination.';
    end if;
    if s.status<>'active' then raise sqlstate 'PT409' using message='Reveal the destination during an active game'; end if;
    if s.final_destination is null or jsonb_typeof(s.final_destination->'lat') is distinct from 'number'
       or jsonb_typeof(s.final_destination->'lng') is distinct from 'number' then
        raise sqlstate 'PT409' using message='Set a final destination before revealing it';
    end if;
    if s.destination_revealed_at is not null then return; end if;
    update public.game_sessions set destination_revealed_at=clock_timestamp(),
        map_visibility_revision=map_visibility_revision+1 where id=p_session_id;
end $$;
revoke all on function public.reveal_final_destination(uuid,integer) from public,anon,authenticated;
grant execute on function public.reveal_final_destination(uuid,integer) to service_role;

-- An actual session reset clears the reveal atomically. Installing this trigger
-- does not execute a reset or touch existing session rows.
create function public.clear_destination_reveal_on_reset() returns trigger
language plpgsql set search_path=public as $$
begin
    if new.reset_version is distinct from old.reset_version then new.destination_revealed_at=null; end if;
    return new;
end $$;
revoke all on function public.clear_destination_reveal_on_reset() from public,anon,authenticated;
create trigger clear_destination_reveal_on_reset before update on public.game_sessions
for each row execute function public.clear_destination_reveal_on_reset();
notify pgrst,'reload schema';
