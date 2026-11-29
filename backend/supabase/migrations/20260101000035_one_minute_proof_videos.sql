-- Raise the limit for new/changed video attachments without rewriting history.
create or replace function public.tg_limit_new_proof_video()
returns trigger language plpgsql set search_path=public as $$
begin
 if exists(select 1 from jsonb_array_elements(new.attachments) item
   where item->>'content_type' like 'video/%' and
   (coalesce((item->>'duration_seconds')::numeric,0)<=0 or (item->>'duration_seconds')::numeric>60)) then
  raise exception 'Videos must be 60 seconds or shorter'; end if;
 return new;
end $$;
revoke all on function public.tg_limit_new_proof_video() from public,anon,authenticated;
