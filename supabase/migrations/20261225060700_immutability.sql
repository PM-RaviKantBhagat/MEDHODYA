-- No updates to finished calculations or approved rules.
create function private.block_update() returns trigger language plpgsql as
$$ begin raise exception '% rows are immutable', tg_table_name; end $$;
do $$ declare t text; begin
  foreach t in array array['chart_runs','planetary_positions','house_positions','divisional_charts','dasha_periods',
      'rule_evaluations','compatibility_reports','compatibility_scores','career_reports','user_consents'] loop
    execute format('create trigger immutable before update on %I for each row execute function private.block_update()', t);
  end loop; end $$;
create function private.guard_approved_rule() returns trigger language plpgsql as $$
begin
  if old.review_status in ('approved','superseded') and
     (new.rule_code,new.version,new.ruleset,new.conditions,new.interpretation,new.tradition,new.category,new.confidence)
     is distinct from
     (old.rule_code,old.version,old.ruleset,old.conditions,old.interpretation,old.tradition,old.category,old.confidence)
  then raise exception 'approved rules are immutable: create a new version'; end if;
  return new;
end $$;
create trigger guard_rule before update on jyotish_rules for each row execute function private.guard_approved_rule();
