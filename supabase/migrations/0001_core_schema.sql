-- Netritva.AI — Phase 1 core schema
-- One row per client search firm ("tenant"), and everything else hangs off firm_id.

create extension if not exists pgcrypto;

-- ---------------------------------------------------------------------------
-- firms: one row per subscribing executive search firm
-- ---------------------------------------------------------------------------
create table firms (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  -- logo/colors/consultant name & designation for client-branded reports (blueprint: Branding Options)
  branding jsonb not null default '{}'::jsonb,
  subscription_plan text not null default 'trial'
    check (subscription_plan in ('trial', 'quarterly', 'annual')),
  created_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- profiles: one row per user, 1:1 with Supabase's built-in auth.users
-- ---------------------------------------------------------------------------
create table profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  firm_id uuid not null references firms (id) on delete cascade,
  full_name text,
  role text not null default 'consultant' check (role in ('admin', 'consultant')),
  created_at timestamptz not null default now()
);

create index profiles_firm_id_idx on profiles (firm_id);

-- ---------------------------------------------------------------------------
-- clients: the search firm's own hiring-company clients
-- ---------------------------------------------------------------------------
create table clients (
  id uuid primary key default gen_random_uuid(),
  firm_id uuid not null references firms (id) on delete cascade,
  name text not null,
  industry text,
  contact_info jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create index clients_firm_id_idx on clients (firm_id);

-- ---------------------------------------------------------------------------
-- mandates: one search project (a leadership hiring mandate)
-- ---------------------------------------------------------------------------
create table mandates (
  id uuid primary key default gen_random_uuid(),
  firm_id uuid not null references firms (id) on delete cascade,
  client_id uuid references clients (id) on delete set null,
  role_title text not null,
  status text not null default 'active'
    check (status in ('active', 'on_hold', 'placed', 'closed')),
  jd_raw_text text,
  -- output of the JD Intelligence Engine module (Module 1)
  jd_summary jsonb,
  created_by uuid references profiles (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index mandates_firm_id_idx on mandates (firm_id);
create index mandates_client_id_idx on mandates (client_id);

create or replace function set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create trigger mandates_set_updated_at
  before update on mandates
  for each row execute function set_updated_at();

-- ---------------------------------------------------------------------------
-- candidates: one row per sourced person, subject to the 90-day retention
-- policy (see 0003_candidate_retention.sql)
-- ---------------------------------------------------------------------------
create table candidates (
  id uuid primary key default gen_random_uuid(),
  firm_id uuid not null references firms (id) on delete cascade,
  full_name text not null,
  cv_file_url text,
  parsed_profile jsonb,
  uploaded_at timestamptz not null default now(),
  auto_delete_at timestamptz not null default (now() + interval '90 days'),
  deleted_at timestamptz,
  created_by uuid references profiles (id) on delete set null
);

create index candidates_firm_id_idx on candidates (firm_id);
-- speeds up the daily retention scan (only looks at rows not yet deleted)
create index candidates_auto_delete_at_idx on candidates (auto_delete_at)
  where deleted_at is null;

-- ---------------------------------------------------------------------------
-- mandate_candidates: a candidate's pipeline stage on a specific mandate
-- ---------------------------------------------------------------------------
create table mandate_candidates (
  id uuid primary key default gen_random_uuid(),
  firm_id uuid not null references firms (id) on delete cascade,
  mandate_id uuid not null references mandates (id) on delete cascade,
  candidate_id uuid not null references candidates (id) on delete cascade,
  stage text not null default 'sourced'
    check (stage in ('sourced', 'screened', 'shortlisted', 'interviewed', 'offered', 'placed', 'rejected')),
  match_score numeric,
  ai_analysis jsonb,
  created_at timestamptz not null default now(),
  unique (mandate_id, candidate_id)
);

create index mandate_candidates_firm_id_idx on mandate_candidates (firm_id);
create index mandate_candidates_mandate_id_idx on mandate_candidates (mandate_id);
create index mandate_candidates_candidate_id_idx on mandate_candidates (candidate_id);

-- ---------------------------------------------------------------------------
-- audit_logs: required by the blueprint's Data Policy ("Audit logs maintained")
-- Written by trusted server-side code only — see 0002_rls_policies.sql.
-- ---------------------------------------------------------------------------
create table audit_logs (
  id uuid primary key default gen_random_uuid(),
  firm_id uuid not null references firms (id) on delete cascade,
  actor_user_id uuid references profiles (id) on delete set null,
  action text not null,
  target_table text not null,
  target_id uuid,
  details jsonb not null default '{}'::jsonb,
  occurred_at timestamptz not null default now()
);

create index audit_logs_firm_id_idx on audit_logs (firm_id);
