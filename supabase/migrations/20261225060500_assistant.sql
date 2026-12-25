create table ai_conversations (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete cascade,
  mode conversation_mode not null default 'general',
  selected_profile_id uuid,
  second_profile_id uuid,
  language text not null,
  title text, summary text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  -- a deleted birth profile takes its personal conversations with it
  foreign key (selected_profile_id, user_id) references birth_profiles(id, owner_id) on delete cascade,
  foreign key (second_profile_id,  user_id) references birth_profiles(id, owner_id) on delete cascade,
  check (mode <> 'personal'   or selected_profile_id is not null),
  check (mode <> 'comparison' or (selected_profile_id is not null and second_profile_id is not null and selected_profile_id <> second_profile_id))
);
create index on ai_conversations (user_id, updated_at desc);
create index on ai_conversations (selected_profile_id);
create index on ai_conversations (second_profile_id);
create table ai_messages (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references ai_conversations(id) on delete cascade,
  role text not null check (role in ('user','assistant')),            -- system prompts are versioned in code, never stored here
  content text not null check (length(content) <= 20000),
  chart_run_ids uuid[] not null default '{}',                         -- which calculations the answer used
  model text, prompt_version text,
  validation_status text check (validation_status in ('passed','repaired','blocked')),
  created_at timestamptz not null default now(),
  check ((role = 'assistant') = (model is not null))
);
create index on ai_messages (conversation_id, created_at);
create table ai_citations (
  id uuid primary key default gen_random_uuid(),
  message_id uuid not null references ai_messages(id) on delete cascade,
  passage_id uuid not null references source_passages(id) on delete restrict,
  relevance_score real,
  unique (message_id, passage_id)
);
create index on ai_citations (passage_id);
