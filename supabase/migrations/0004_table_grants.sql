-- Netritva.AI — baseline table grants
--
-- Postgres checks two separate things: whether a role can touch a table at
-- all (a GRANT), and which rows it can see once it's in (Row-Level
-- Security, from 0002). Tables created through Supabase's Table Editor get
-- sensible grants automatically; tables created by hand via the SQL Editor
-- (as these were) don't, so the service_role key was correctly bypassing
-- RLS but still hitting a "permission denied" wall underneath it. This
-- migration switches on the same baseline access Supabase's own
-- dashboard-created tables get by default, then leaves RLS (already in
-- place) to do the actual narrowing down to "your own firm's rows only."

grant usage on schema public to authenticated, service_role;

grant select, insert, update, delete on
  firms, profiles, clients, mandates, candidates, mandate_candidates, audit_logs
to authenticated, service_role;

grant select on candidates_nearing_deletion to service_role;

-- anon (an unauthenticated visitor) gets nothing — every screen in this
-- product requires logging in first.
