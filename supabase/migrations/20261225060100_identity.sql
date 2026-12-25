create table profiles (
  id uuid primary key references auth.users(id) on delete cascade,   -- same id as the login: no separate USERS table
  display_name text check (length(display_name) <= 80),
  preferred_language text not null default 'hi' check (preferred_language ~ '^[a-z]{2,3}$'),
  settings jsonb not null default '{}',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create table user_consents (                                          -- append-only: a withdrawal is a new row
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete cascade,
  purpose text not null check (purpose in ('terms','adult_declaration','birth_data_storage','ai_processing','saved_preferences')),
  granted boolean not null,
  notice_version text not null,
  notice_language text not null,
  created_at timestamptz not null default now()
);
create index on user_consents (user_id, purpose, created_at desc);

create table birth_profiles (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references profiles(id) on delete cascade,
  display_name text check (length(display_name) <= 80),
  birth_date date not null check (birth_date >= date '1800-01-01'),
  local_birth_time time,                                              -- exactly as entered; never normalised
  time_accuracy time_accuracy not null,
  time_uncertainty_minutes int check (time_uncertainty_minutes between 1 and 720),
  birthplace text not null,
  geoname_id bigint,
  latitude  numeric(8,5) not null check (latitude between -90 and 90),
  longitude numeric(8,5) not null check (longitude between -180 and 180),
  timezone text not null,                                             -- IANA id
  utc_offset_override_minutes int check (utc_offset_override_minutes between -900 and 900), -- pre-1955 local time etc.
  offset_override_reason text,
  time_fold smallint not null default 0 check (time_fold in (0,1)),   -- which side of a clock change
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check ((time_accuracy = 'unknown') = (local_birth_time is null)),
  check ((time_accuracy = 'approximate') = (time_uncertainty_minutes is not null)),
  check ((utc_offset_override_minutes is null) = (offset_override_reason is null)),
  unique (id, owner_id)                                               -- lets children prove same owner
);
create index on birth_profiles (owner_id, created_at desc);
