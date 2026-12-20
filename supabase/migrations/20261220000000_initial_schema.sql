-- SonaM.1 initial schema (2026-12-20)
-- UUID PKs, timestamps, RLS on every user-owned table, least-privilege policies.
-- Apply: Supabase SQL Editor, or `supabase db push`. Safe to re-run only on a fresh DB
-- (tables use IF NOT EXISTS where sensible; policies are dropped/recreated).

create extension if not exists "pgcrypto";

-- updated_at helper
create or replace function public.touch_updated_at()
returns trigger language plpgsql as $$
begin new.updated_at = now(); return new; end $$;

-- profiles (1:1 with auth.users)
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text,
  avatar_url text,
  locale text not null default 'si',
  role text not null default 'researcher' check (role in ('researcher','admin')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.conversations (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null default 'New conversation',
  model_name text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.messages (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references public.conversations(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  role text not null check (role in ('user','assistant','system','tool')),
  content text not null,
  tokens int,
  created_at timestamptz not null default now()
);

create table if not exists public.models (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete set null,
  name text not null,
  slug text not null unique,
  description text,
  base_model text,
  license text,
  is_public boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.model_versions (
  id uuid primary key default gen_random_uuid(),
  model_id uuid not null references public.models(id) on delete cascade,
  version text not null,
  hf_repo text,
  adapter_path text,
  config jsonb not null default '{}'::jsonb,
  notes text,
  created_at timestamptz not null default now(),
  unique (model_id, version)
);

create table if not exists public.datasets (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  name text not null,
  description text,
  format text not null check (format in ('json','jsonl','csv','txt','parquet')),
  storage_path text,
  row_count int,
  language text,
  license text,
  license_verified boolean not null default false,
  version text not null default '1.0.0',
  stats jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.training_jobs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  model_id uuid references public.models(id) on delete set null,
  dataset_id uuid references public.datasets(id) on delete set null,
  environment text not null default 'colab' check (environment in ('colab','kaggle','local','external')),
  status text not null default 'queued' check (status in ('queued','running','succeeded','failed','cancelled')),
  config jsonb not null default '{}'::jsonb,
  logs_url text,
  checkpoint_path text,
  started_at timestamptz,
  finished_at timestamptz,
  created_at timestamptz not null default now()
);

create table if not exists public.experiments (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  training_job_id uuid references public.training_jobs(id) on delete set null,
  name text not null,
  hypothesis text,
  metrics jsonb not null default '{}'::jsonb,
  notes text,
  created_at timestamptz not null default now()
);

create table if not exists public.evaluations (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  model_version_id uuid references public.model_versions(id) on delete set null,
  benchmark text not null,
  language text,
  metrics jsonb not null default '{}'::jsonb,
  report_path text,
  created_at timestamptz not null default now()
);

create table if not exists public.documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  storage_path text,
  mime_type text,
  chunk_count int,
  created_at timestamptz not null default now()
);

create table if not exists public.api_keys (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  name text not null,
  key_hash text not null unique,          -- SHA-256 hash ONLY, never plaintext
  scopes text[] not null default '{}',
  last_used_at timestamptz,
  revoked_at timestamptz,
  created_at timestamptz not null default now()
);

create table if not exists public.audit_logs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete set null,
  action text not null,
  entity text,
  entity_id text,
  meta jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

-- indexes
create index if not exists idx_messages_conv on public.messages(conversation_id, created_at);
create index if not exists idx_conversations_user on public.conversations(user_id, updated_at desc);
create index if not exists idx_datasets_user on public.datasets(user_id);
create index if not exists idx_training_user_status on public.training_jobs(user_id, status);
create index if not exists idx_evaluations_model on public.evaluations(model_version_id);
create index if not exists idx_audit_user_time on public.audit_logs(user_id, created_at desc);

-- updated_at triggers
do $$ declare t text; begin
  foreach t in array array['profiles','conversations','models','datasets']
  loop
    execute format('drop trigger if exists trg_touch on public.%I;', t);
    execute format('create trigger trg_touch before update on public.%I
                    for each row execute function public.touch_updated_at();', t);
  end loop;
end $$;

-- ===== Row Level Security =====
do $$ declare t text; begin
  foreach t in array array['profiles','conversations','messages','models','model_versions',
                           'datasets','training_jobs','experiments','evaluations',
                           'documents','api_keys','audit_logs']
  loop execute format('alter table public.%I enable row level security;', t); end loop;
end $$;

-- profiles: own row only
drop policy if exists profiles_own on public.profiles;
create policy profiles_own on public.profiles for all to authenticated
  using (id = auth.uid()) with check (id = auth.uid());

-- generic owner-isolation for user-owned tables
create or replace function public._owner_policy(tbl text) returns void
language plpgsql as $f$
begin
  execute format('drop policy if exists %1$s_owner on public.%1$s;', tbl);
  execute format('create policy %1$s_owner on public.%1$s for all to authenticated
                  using (user_id = auth.uid()) with check (user_id = auth.uid());', tbl);
end $f$;

select public._owner_policy('conversations');
select public._owner_policy('messages');
select public._owner_policy('datasets');
select public._owner_policy('training_jobs');
select public._owner_policy('experiments');
select public._owner_policy('evaluations');
select public._owner_policy('documents');
select public._owner_policy('api_keys');
select public._owner_policy('audit_logs');

-- messages also scoped via conversation ownership for SELECT joins (user_id check above is primary)
drop policy if exists messages_owner on public.messages;
create policy messages_owner on public.messages for all to authenticated
  using (user_id = auth.uid()
         and exists (select 1 from public.conversations c
                     where c.id = conversation_id and c.user_id = auth.uid()))
  with check (user_id = auth.uid()
         and exists (select 1 from public.conversations c
                     where c.id = conversation_id and c.user_id = auth.uid()));

-- models / model_versions: public rows readable by anyone; owners manage their own
drop policy if exists models_read on public.models;
create policy models_read on public.models for select to anon, authenticated
  using (is_public = true or user_id = auth.uid());
drop policy if exists models_write on public.models;
create policy models_write on public.models for all to authenticated
  using (user_id = auth.uid()) with check (user_id = auth.uid());

drop policy if exists model_versions_read on public.model_versions;
create policy model_versions_read on public.model_versions for select to anon, authenticated
  using (exists (select 1 from public.models m where m.id = model_id
                 and (m.is_public = true or m.user_id = auth.uid())));
drop policy if exists model_versions_write on public.model_versions;
create policy model_versions_write on public.model_versions for all to authenticated
  using (exists (select 1 from public.models m where m.id = model_id and m.user_id = auth.uid()))
  with check (exists (select 1 from public.models m where m.id = model_id and m.user_id = auth.uid()));

-- auto-create profile on signup
create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles (id, display_name)
  values (new.id, coalesce(new.raw_user_meta_data->>'display_name', split_part(new.email,'@',1)))
  on conflict (id) do nothing;
  return new;
end $$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users for each row execute function public.handle_new_user();

comment on table public.api_keys is 'Store SHA-256 hashes only. Plaintext shown once at creation.';
