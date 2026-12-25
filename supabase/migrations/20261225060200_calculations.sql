create table chart_runs (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null,
  birth_profile_id uuid not null,
  input_snapshot jsonb not null,                                      -- the exact birth input used, so later edits cannot rewrite history
  input_hash text not null,
  engine_version text not null,
  ephemeris_version text not null,
  timezone_database_version text not null,
  convention_version text not null,
  ayanamsa text not null,
  ayanamsa_degrees numeric(10,7) not null,
  house_system text not null,
  node_type text not null check (node_type in ('mean','true')),
  has_birth_time boolean not null,                                    -- false: no ascendant, houses or exact dashas
  warnings jsonb not null default '[]',
  calculated_at timestamptz not null default now(),
  foreign key (birth_profile_id, owner_id) references birth_profiles(id, owner_id) on delete cascade,
  unique (id, owner_id),
  unique (birth_profile_id, input_hash, engine_version, convention_version, ephemeris_version, timezone_database_version)
);
create index on chart_runs (owner_id, calculated_at desc);

create table planetary_positions (
  id uuid primary key default gen_random_uuid(),
  chart_run_id uuid not null references chart_runs(id) on delete cascade,
  planet text not null check (planet in ('sun','moon','mars','mercury','jupiter','venus','saturn','rahu','ketu')),
  longitude numeric(10,7) not null check (longitude >= 0 and longitude < 360),
  sign smallint not null check (sign between 1 and 12),
  degree numeric(9,7) not null check (degree >= 0 and degree < 30),
  nakshatra smallint not null check (nakshatra between 1 and 27),
  pada smallint not null check (pada between 1 and 4),
  speed numeric(10,7) not null,
  retrograde boolean not null,
  near_boundary boolean not null default false,
  unique (chart_run_id, planet)
);
create table house_positions (
  id uuid primary key default gen_random_uuid(),
  chart_run_id uuid not null references chart_runs(id) on delete cascade,
  house_number smallint not null check (house_number between 1 and 12),
  sign smallint not null check (sign between 1 and 12),
  cusp_longitude numeric(10,7) not null check (cusp_longitude >= 0 and cusp_longitude < 360),
  unique (chart_run_id, house_number)
);
create table divisional_charts (
  id uuid primary key default gen_random_uuid(),
  chart_run_id uuid not null references chart_runs(id) on delete cascade,
  division smallint not null check (division between 1 and 60),
  method text not null,
  chart_data jsonb not null,
  unique (chart_run_id, division, method)
);
create table dasha_periods (
  id uuid primary key default gen_random_uuid(),
  chart_run_id uuid not null references chart_runs(id) on delete cascade,
  parent_period_id uuid,
  system text not null default 'vimshottari',
  level smallint not null check (level between 1 and 5),
  planet text not null,
  start_at timestamptz not null,
  end_at timestamptz not null,
  check (end_at > start_at),
  check ((level = 1) = (parent_period_id is null)),
  unique (id, chart_run_id),
  foreign key (parent_period_id, chart_run_id) references dasha_periods(id, chart_run_id) on delete cascade
);
create index on dasha_periods (chart_run_id, system, level, start_at);
create index on dasha_periods (parent_period_id);
