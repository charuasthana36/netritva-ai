-- Netritva.AI — 90-day candidate retention policy
--
-- Plain-language summary: the blueprint's Data Policy says candidate records
-- get auto-deleted 90 days after upload, with a manual-delete option, a
-- chance to download before deletion, and an audit trail. `auto_delete_at`
-- (set in 0001) marks *when* a candidate is due. The functions below do the
-- actual work; they are called on a daily schedule by the n8n workflow in
-- automation/n8n/candidate_retention_check.json — nothing runs automatically
-- inside the database on its own.

-- Candidates within 7 days of their deletion date, for n8n to warn the
-- responsible consultant so they can export/download first.
create or replace view candidates_nearing_deletion as
select id, firm_id, full_name, uploaded_at, auto_delete_at, created_by
from candidates
where deleted_at is null
  and auto_delete_at <= now() + interval '7 days'
  and auto_delete_at > now();

-- Deletes every candidate past their retention window, logging a
-- non-identifying audit entry first (so the fact and timing of the deletion
-- is provable without keeping the personal data it was meant to remove).
-- Returns how many rows were deleted, mainly so the n8n workflow can report it.
create or replace function expire_candidates()
returns integer
language plpgsql
security definer
set search_path = public
as $$
declare
  expired_count integer;
begin
  insert into audit_logs (firm_id, actor_user_id, action, target_table, target_id, details)
  select firm_id, null, 'candidate_auto_deleted_90_day_policy', 'candidates', id,
         jsonb_build_object('deleted_at', now())
  from candidates
  where auto_delete_at <= now() and deleted_at is null;

  delete from candidates
  where auto_delete_at <= now() and deleted_at is null;

  get diagnostics expired_count = row_count;
  return expired_count;
end;
$$;

-- Lock these down: only the n8n automation (using Supabase's service_role
-- key, which bypasses RLS by design for trusted backend jobs) may call
-- expire_candidates() or read the nearing-deletion view. Regular
-- consultants delete a candidate manually the ordinary way (a DELETE they're
-- already allowed via the candidates_all_same_firm policy in 0002).
revoke all on function expire_candidates() from public, anon, authenticated;
grant execute on function expire_candidates() to service_role;

revoke all on candidates_nearing_deletion from public, anon, authenticated;
grant select on candidates_nearing_deletion to service_role;
