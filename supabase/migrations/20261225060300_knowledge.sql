create table source_texts (
  id uuid primary key default gen_random_uuid(),
  title text not null, author text, translator text, edition text, publisher text,
  language text not null, script text, publication_year int,
  tradition text, category text not null,
  file_sha256 text unique, origin_url text,
  rights_status rights_status not null default 'unclear',
  rights_metadata jsonb not null default '{}',                        -- evidence, territory, licence text, reviewer
  may_retrieve boolean not null default false,                        -- may the hosted assistant read it
  may_display_quote boolean not null default false,
  may_redistribute boolean not null default false,
  commercial_processing_allowed boolean not null default false,
  required_credit text,
  created_at timestamptz not null default now(),
  unique (id, may_retrieve),
  check (not may_retrieve or rights_status in ('public_domain','licensed','non_commercial_licence','permission_granted'))
);
create table source_passages (
  id uuid primary key default gen_random_uuid(),
  source_id uuid not null references source_texts(id) on delete restrict,
  chapter text, section text, verse text,
  page_start int, page_end int,
  original_text text not null, translation text, translation_source text,
  language text not null,
  extraction_method text not null check (extraction_method in ('typed','pdf_text','ocr')),
  ocr_confidence numeric(4,3),
  verification_status review_status not null default 'candidate',
  verified_by uuid references profiles(id) on delete set null,
  verified_at timestamptz,
  check (page_end is null or page_end >= page_start)
);
create index on source_passages (source_id, page_start);
create index on source_passages using gin (to_tsvector('simple', original_text || ' ' || coalesce(translation,'')));

create table passage_embeddings (
  passage_id uuid not null references source_passages(id) on delete cascade,
  model text not null,
  embedding extensions.vector(1024) not null,
  created_at timestamptz not null default now(),
  primary key (passage_id, model)
);
create table jyotish_rules (                                          -- one row per VERSION; approved rows never change
  id uuid primary key default gen_random_uuid(),
  rule_code text not null, version int not null,
  ruleset text not null,
  tradition text not null, category text not null,
  conditions jsonb not null,
  interpretation jsonb not null,                                      -- {"hi": "...", "en": "..."}
  confidence text not null check (confidence in ('direct_verse','commentary','later_practice')),
  review_status review_status not null default 'candidate',
  proposed_by text not null check (proposed_by in ('human','ai_extraction')),
  reviewed_by uuid references profiles(id) on delete set null,
  reviewed_at timestamptz,
  created_at timestamptz not null default now(),
  unique (rule_code, version),
  check (review_status <> 'approved' or reviewed_at is not null)
);
create unique index one_approved_version on jyotish_rules (rule_code) where review_status = 'approved';
create table rule_sources (
  id uuid primary key default gen_random_uuid(),
  rule_id uuid not null references jyotish_rules(id) on delete cascade,
  passage_id uuid not null references source_passages(id) on delete restrict,
  citation_type text not null check (citation_type in ('states','supports','contradicts','variant')),
  unique (rule_id, passage_id, citation_type)
);
create index on rule_sources (passage_id);
create table ingestion_jobs (
  id uuid primary key default gen_random_uuid(),
  source_id uuid not null references source_texts(id) on delete cascade,
  stage text not null, status job_status not null default 'queued',
  stats jsonb not null default '{}', error text,
  created_by uuid references profiles(id) on delete set null,
  created_at timestamptz not null default now(), finished_at timestamptz
);

create table rule_evaluations (
  id uuid primary key default gen_random_uuid(),
  chart_run_id uuid not null references chart_runs(id) on delete cascade,
  rule_id uuid not null references jyotish_rules(id) on delete restrict,
  evaluation_result text not null check (evaluation_result in ('present','absent','not_evaluable')),
  evidence jsonb not null,
  evaluation_version text not null,
  unique (chart_run_id, rule_id, evaluation_version)
);
create index on rule_evaluations (rule_id);
