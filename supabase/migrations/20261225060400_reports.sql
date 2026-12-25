create table compatibility_reports (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null,
  profile_a_chart_run_id uuid not null,
  profile_b_chart_run_id uuid not null,
  role_convention jsonb not null,                                     -- which side is treated as bride / groom, where a koota needs it
  ruleset_version text not null,
  manglik jsonb not null default '{}',
  created_at timestamptz not null default now(),
  check (profile_a_chart_run_id <> profile_b_chart_run_id),
  foreign key (profile_a_chart_run_id, owner_id) references chart_runs(id, owner_id) on delete cascade,
  foreign key (profile_b_chart_run_id, owner_id) references chart_runs(id, owner_id) on delete cascade
);
create index on compatibility_reports (owner_id, created_at desc);
create index on compatibility_reports (profile_a_chart_run_id);
create index on compatibility_reports (profile_b_chart_run_id);
create table compatibility_scores (
  id uuid primary key default gen_random_uuid(),
  report_id uuid not null references compatibility_reports(id) on delete cascade,
  koota text not null check (koota in ('varna','vashya','tara','yoni','graha_maitri','gana','bhakoot','nadi')),
  obtained_score numeric(3,1) not null,
  maximum_score numeric(3,1) not null,
  explanation_key text not null,
  evaluation_details jsonb not null,
  check (obtained_score between 0 and maximum_score),
  check (maximum_score = case koota when 'varna' then 1 when 'vashya' then 2 when 'tara' then 3 when 'yoni' then 4
         when 'graha_maitri' then 5 when 'gana' then 6 when 'bhakoot' then 7 when 'nadi' then 8 end),
  unique (report_id, koota)
);
create table career_reports (
  id uuid primary key default gen_random_uuid(),
  chart_run_id uuid not null references chart_runs(id) on delete cascade,
  ruleset_version text not null,
  report_data jsonb not null,
  created_at timestamptz not null default now(),
  unique (chart_run_id, ruleset_version)
);
