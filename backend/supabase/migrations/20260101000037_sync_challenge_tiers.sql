-- Tier-only changes from challenges/challenges.md.
-- Keep historical rewards, submitted proofs, removals and queue order intact.
lock table public.game_sessions in share row exclusive mode;
lock table public.challenge_templates in access exclusive mode;
lock table public.challenges in share row exclusive mode;

update public.challenge_templates
set clue_tier = 'tier1'
where (sort_order, title) in (
    (39, 'Scenery, Twice'),
    (43, 'Natto for Everyone')
)
and clue_tier is distinct from 'tier1'::public.clue_tier;

update public.challenges c
set clue_tier = 'tier1'
where c.title in ('Scenery, Twice', 'Natto for Everyone')
  and c.clue_tier is distinct from 'tier1'::public.clue_tier
  and c.status = 'open' and not c.is_discarded
  and exists (
      select 1 from public.game_sessions s
      where s.id = c.session_id and s.status <> 'ended'
  )
  and not exists (
      select 1 from public.submissions proof where proof.challenge_id = c.id
  );
