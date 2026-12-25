create table private.staff_roles (user_id uuid primary key references auth.users(id) on delete cascade,
  role text not null check (role in ('reviewer','admin')), granted_at timestamptz not null default now());
create table private.audit_events (id bigint generated always as identity primary key,
  actor_hash text, action text not null, entity text, entity_id uuid, details jsonb not null default '{}', -- never birth data
  created_at timestamptz not null default now());
create index on private.audit_events (created_at);
create table private.model_usage (id bigint generated always as identity primary key,
  user_id uuid references auth.users(id) on delete set null, model text not null,
  input_tokens int not null, cached_tokens int not null default 0, output_tokens int not null,
  cost_usd numeric(10,6) not null, created_at timestamptz not null default now());
create index on private.model_usage (created_at);
create table private.rate_limits (bucket text not null, window_start timestamptz not null, hits int not null default 0,
  primary key (bucket, window_start));
create table private.app_config (key text primary key, value jsonb not null, updated_at timestamptz not null default now());
create table private.feature_flags (key text primary key, enabled boolean not null default false, rules jsonb not null default '{}');
