-- Netritva.AI — Row-Level Security (per-firm tenant isolation)
--
-- Plain-language summary: every table below only ever returns rows that
-- belong to the logged-in user's own firm. This is enforced by Postgres
-- itself at the database layer, not by application code — so even a bug in
-- the frontend, WeWeb, or the AI service cannot leak one firm's data to
-- another. This is the technical implementation of the blueprint's
-- "Isolated data. Complete privacy. No cross-access between clients."

-- Looks up the calling user's firm_id. SECURITY DEFINER means this function
-- runs with elevated privileges internally, which is what lets it read the
-- profiles table without itself getting blocked by the RLS policy we're
-- about to put on profiles (avoiding infinite recursion).
create or replace function current_firm_id()
returns uuid
language sql
security definer
stable
set search_path = public
as $$
  select firm_id from profiles where id = auth.uid()
$$;

alter table firms enable row level security;
alter table profiles enable row level security;
alter table clients enable row level security;
alter table mandates enable row level security;
alter table candidates enable row level security;
alter table mandate_candidates enable row level security;
alter table audit_logs enable row level security;

-- firms: a user can see their own firm's row, nothing more.
-- No client-side insert/update/delete policy is defined on purpose — firm
-- creation and plan changes go through server-side (service role) logic only.
create policy "firms_select_own" on firms
  for select using (id = current_firm_id());

-- profiles: everyone at a firm can see their colleagues; you can only edit
-- your own row.
create policy "profiles_select_same_firm" on profiles
  for select using (firm_id = current_firm_id());

create policy "profiles_update_self" on profiles
  for update using (id = auth.uid());

-- clients, mandates, candidates, mandate_candidates: standard
-- "read/write within my own firm only" policy.
create policy "clients_all_same_firm" on clients
  for all using (firm_id = current_firm_id()) with check (firm_id = current_firm_id());

create policy "mandates_all_same_firm" on mandates
  for all using (firm_id = current_firm_id()) with check (firm_id = current_firm_id());

create policy "candidates_all_same_firm" on candidates
  for all using (firm_id = current_firm_id()) with check (firm_id = current_firm_id());

create policy "mandate_candidates_all_same_firm" on mandate_candidates
  for all using (firm_id = current_firm_id()) with check (firm_id = current_firm_id());

-- audit_logs: firm members can read their own firm's audit trail, but cannot
-- write to it directly — entries are only ever written by trusted
-- server-side logic (the AI service, or SECURITY DEFINER functions like
-- expire_candidates()), so a user can't tamper with or fabricate their own log.
create policy "audit_logs_select_same_firm" on audit_logs
  for select using (firm_id = current_firm_id());

-- ---------------------------------------------------------------------------
-- Storage: candidate CV files are uploaded under a path of the form
-- {firm_id}/{candidate_id}/{filename}. These policies apply the exact same
-- isolation rule to file access as to database rows.
-- ---------------------------------------------------------------------------
insert into storage.buckets (id, name, public)
values ('candidate-files', 'candidate-files', false)
on conflict (id) do nothing;

create policy "candidate_files_select_same_firm" on storage.objects
  for select using (
    bucket_id = 'candidate-files'
    and (storage.foldername(name))[1] = current_firm_id()::text
  );

create policy "candidate_files_insert_same_firm" on storage.objects
  for insert with check (
    bucket_id = 'candidate-files'
    and (storage.foldername(name))[1] = current_firm_id()::text
  );

create policy "candidate_files_update_same_firm" on storage.objects
  for update using (
    bucket_id = 'candidate-files'
    and (storage.foldername(name))[1] = current_firm_id()::text
  );

create policy "candidate_files_delete_same_firm" on storage.objects
  for delete using (
    bucket_id = 'candidate-files'
    and (storage.foldername(name))[1] = current_firm_id()::text
  );
