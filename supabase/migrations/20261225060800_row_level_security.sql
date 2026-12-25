do $$ declare t text; begin
  for t in select tablename from pg_tables where schemaname = 'public' loop
    execute format('alter table %I enable row level security', t);
  end loop; end $$;
revoke all on all tables in schema public from anon, authenticated;
revoke all on schema private from public;

create policy own on profiles for select to authenticated using (id = (select auth.uid()));
create policy own_edit on profiles for update to authenticated using (id = (select auth.uid())) with check (id = (select auth.uid()));
create policy own on user_consents for select to authenticated using (user_id = (select auth.uid()));
create policy own_add on user_consents for insert to authenticated with check (user_id = (select auth.uid()));
create policy own on birth_profiles for all to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy own on chart_runs for select to authenticated using (owner_id = (select auth.uid()));
create policy own on compatibility_reports for select to authenticated using (owner_id = (select auth.uid()));
create policy own on ai_conversations for all to authenticated using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
do $$ declare t text; begin
  foreach t in array array['planetary_positions','house_positions','divisional_charts','dasha_periods','rule_evaluations','career_reports'] loop
    execute format('create policy own on %I for select to authenticated using (exists
      (select 1 from chart_runs c where c.id = chart_run_id and c.owner_id = (select auth.uid())))', t);
  end loop; end $$;
create policy own on compatibility_scores for select to authenticated using (exists
  (select 1 from compatibility_reports r where r.id = report_id and r.owner_id = (select auth.uid())));
create policy own on ai_messages for select to authenticated using (exists
  (select 1 from ai_conversations c where c.id = conversation_id and c.user_id = (select auth.uid())));
create policy own on ai_citations for select to authenticated using (exists
  (select 1 from ai_messages m join ai_conversations c on c.id = m.conversation_id where m.id = message_id and c.user_id = (select auth.uid())));
create policy cleared on source_texts for select to authenticated using (may_display_quote);
create policy cleared on source_passages for select to authenticated using (verification_status = 'approved'
  and exists (select 1 from source_texts s where s.id = source_id and s.may_display_quote));
create policy approved on jyotish_rules for select to authenticated using (review_status in ('approved','superseded'));
create policy approved on rule_sources for select to authenticated using (exists
  (select 1 from jyotish_rules r where r.id = rule_id));
-- passage_embeddings and ingestion_jobs: RLS on, no policy, so users can never read them.

grant usage on schema public to authenticated;
grant select on profiles,user_consents,birth_profiles,chart_runs,planetary_positions,house_positions,divisional_charts,dasha_periods,
  rule_evaluations,compatibility_reports,compatibility_scores,career_reports,ai_conversations,ai_messages,ai_citations,
  source_texts,source_passages,jyotish_rules,rule_sources to authenticated;
-- Column lists: a user cannot backdate a consent or touch their own id and timestamps.
grant insert (user_id, purpose, granted, notice_version, notice_language) on user_consents to authenticated;
grant update (display_name, preferred_language) on profiles to authenticated;
grant insert, update, delete on birth_profiles, ai_conversations to authenticated;
-- Results (chart runs, reports, assistant messages) are written only by the API's server role after its own ownership check.
