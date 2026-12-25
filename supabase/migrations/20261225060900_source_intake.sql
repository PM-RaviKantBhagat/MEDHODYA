-- Phase 1: source intake provenance.
-- This migration adds reviewable rights evidence and an append-only audit trail.
-- It deliberately does not grant browser access or create a public upload bucket.

alter table public.source_texts
  add column if not exists source_status text not null default 'registered'
    check (source_status in ('registered','rights_review','rights_cleared','ingesting','proofreading','ready_for_review','retired','blocked')),
  add column if not exists source_priority smallint not null default 100
    check (source_priority between 1 and 1000),
  add column if not exists original_filename text,
  add column if not exists file_size_bytes bigint
    check (file_size_bytes is null or file_size_bytes >= 0),
  add column if not exists rights_evidence text,
  add column if not exists rights_reviewed_at timestamptz,
  add column if not exists rights_reviewed_by uuid references public.profiles(id) on delete set null,
  add column if not exists reviewer_notes text,
  add column if not exists preferred_citation_style text,
  add column if not exists source_language_notes text;

-- A source cannot enter extraction or retrieval while rights are unclear.
alter table public.source_texts
  add constraint source_status_rights_gate
  check (
    source_status not in ('rights_cleared','ingesting','proofreading','ready_for_review')
    or (
      rights_status in ('public_domain','licensed','permission_granted','non_commercial_licence')
      and rights_evidence is not null
      and length(btrim(rights_evidence)) > 0
      and rights_reviewed_at is not null
    )
  );

-- Store transitions as events rather than overwriting the audit history.
create table if not exists public.source_intake_events (
  id uuid primary key default gen_random_uuid(),
  source_id uuid not null references public.source_texts(id) on delete restrict,
  event_type text not null check (event_type in (
    'registered','metadata_updated','rights_submitted','rights_approved',
    'rights_rejected','ingestion_started','ingestion_completed',
    'proofreading_started','passages_verified','source_blocked','source_retired'
  )),
  from_status text,
  to_status text,
  actor_id uuid references public.profiles(id) on delete set null,
  notes text,
  evidence jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists source_intake_events_source_created_idx
  on public.source_intake_events (source_id, created_at desc);

alter table public.source_intake_events enable row level security;
revoke all on public.source_intake_events from anon, authenticated;
-- Staff/API access is intentionally provisioned separately after the MEDHODYA
-- Supabase project and staff-role model are confirmed.
