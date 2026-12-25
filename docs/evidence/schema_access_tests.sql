\set ON_ERROR_STOP 1
insert into auth.users values('00000000-0000-0000-0000-00000000000a'),('00000000-0000-0000-0000-00000000000b');
insert into profiles(id) select id from auth.users;
insert into birth_profiles(id,owner_id,birth_date,local_birth_time,time_accuracy,birthplace,latitude,longitude,timezone) values
('10000000-0000-0000-0000-00000000000a','00000000-0000-0000-0000-00000000000a','1990-01-01','10:00','exact','Pune',18.5,73.8,'Asia/Kolkata'),
('10000000-0000-0000-0000-00000000000b','00000000-0000-0000-0000-00000000000b','1991-01-01','11:00','exact','Pune',18.5,73.8,'Asia/Kolkata');
insert into chart_runs(id,owner_id,birth_profile_id,input_snapshot,input_hash,engine_version,ephemeris_version,timezone_database_version,convention_version,ayanamsa,ayanamsa_degrees,house_system,node_type,has_birth_time)
select ('20000000-0000-0000-0000-00000000000'||x)::uuid,('00000000-0000-0000-0000-00000000000'||x)::uuid,('10000000-0000-0000-0000-00000000000'||x)::uuid,'{}','h','1','DE440','2026','1','lahiri',23.7,'whole_sign','mean',true from unnest(array['a','b']) x;
insert into planetary_positions(chart_run_id,planet,longitude,sign,degree,nakshatra,pada,speed,retrograde) select id,'sun',256,9,16,20,1,1,false from chart_runs;
insert into ai_conversations(id,user_id,mode,selected_profile_id,language) select ('30000000-0000-0000-0000-00000000000'||x)::uuid,('00000000-0000-0000-0000-00000000000'||x)::uuid,'personal',('10000000-0000-0000-0000-00000000000'||x)::uuid,'hi' from unnest(array['a','b']) x;
insert into ai_messages(conversation_id,role,content) select id,'user','q' from ai_conversations;
create function pg_temp.must_fail(q text,label text) returns text language plpgsql as $$ begin execute q; return 'FAIL '||label; exception when others then return 'PASS '||label||' ['||left(sqlerrm,60)||']'; end $$;
set role authenticated; select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-00000000000a',false);
select t||' visible='||n||case when n=1 then ' PASS' else ' FAIL' end from (select 'profiles' t,count(*) n from profiles union all select 'birth_profiles',count(*) from birth_profiles union all select 'chart_runs',count(*) from chart_runs union all select 'planetary_positions',count(*) from planetary_positions union all select 'ai_conversations',count(*) from ai_conversations union all select 'ai_messages',count(*) from ai_messages) q;
with u as (update birth_profiles set display_name='x' where id='10000000-0000-0000-0000-00000000000b' returning 1), d as (delete from ai_conversations where id='30000000-0000-0000-0000-00000000000b' returning 1) select case when (select count(*) from u)+(select count(*) from d)=0 then 'PASS' else 'FAIL' end||' cannot edit/delete B rows';
select pg_temp.must_fail($$insert into birth_profiles(owner_id,birth_date,time_accuracy,birthplace,latitude,longitude,timezone) values('00000000-0000-0000-0000-00000000000b','1990-01-01','unknown','x',1,1,'UTC')$$,'create profile as B');
select pg_temp.must_fail($$insert into ai_conversations(user_id,mode,selected_profile_id,language) values('00000000-0000-0000-0000-00000000000a','personal','10000000-0000-0000-0000-00000000000b','hi')$$,'attach B birth profile to A chat');
select pg_temp.must_fail($$insert into ai_messages(conversation_id,role,content,model) values('30000000-0000-0000-0000-00000000000a','assistant','fake','m')$$,'forge assistant message');
select pg_temp.must_fail($$select * from passage_embeddings$$,'read embeddings');
select pg_temp.must_fail($$select * from private.audit_events$$,'read private schema');
reset role; 
select pg_temp.must_fail($$update chart_runs set ayanamsa='x'$$,'edit finished chart run');
select pg_temp.must_fail($$insert into compatibility_reports(owner_id,profile_a_chart_run_id,profile_b_chart_run_id,role_convention,ruleset_version) values('00000000-0000-0000-0000-00000000000a','20000000-0000-0000-0000-00000000000a','20000000-0000-0000-0000-00000000000b','{}','1')$$,'match across two owners');
select pg_temp.must_fail($$insert into birth_profiles(owner_id,birth_date,local_birth_time,time_accuracy,birthplace,latitude,longitude,timezone) values('00000000-0000-0000-0000-00000000000a','1990-01-01','10:00','unknown','x',1,1,'UTC')$$,'unknown time with a time');
select pg_temp.must_fail($$insert into source_texts(title,language,category,may_retrieve) values('x','en','x',true)$$,'retrieve from unclear-rights book');
insert into source_texts(id,title,language,category,rights_status,may_retrieve,may_display_quote) values('40000000-0000-0000-0000-000000000001','ok','en','x','public_domain',true,true);
insert into jyotish_rules(rule_code,version,ruleset,tradition,category,conditions,interpretation,confidence,proposed_by,review_status,reviewed_at) values('R1',1,'s','parashari','career','{}','{}','direct_verse','human','approved',now());
select pg_temp.must_fail($$update jyotish_rules set conditions='{"a":1}'$$,'edit approved rule');
select pg_temp.must_fail($$insert into jyotish_rules(rule_code,version,ruleset,tradition,category,conditions,interpretation,confidence,proposed_by,review_status) values('R2',1,'s','p','c','{}','{}','direct_verse','ai_extraction','approved')$$,'approve rule without review');
set role anon; select pg_temp.must_fail('select * from birth_profiles','signed-out visitor reads birth data'); reset role;
delete from auth.users where id='00000000-0000-0000-0000-00000000000a';
select case when (select count(*) from birth_profiles)=1 and (select count(*) from chart_runs)=1 and (select count(*) from planetary_positions)=1 and (select count(*) from ai_messages)=1 and (select count(*) from profiles)=1 then 'PASS' else 'FAIL' end||' deleting account A removes all A data, keeps B';
select 'tables without RLS: '||count(*) from pg_tables p join pg_class c on c.relname=p.tablename join pg_namespace n on n.oid=c.relnamespace and n.nspname='public' where p.schemaname='public' and not relrowsecurity;
select 'public tables '||count(*) from pg_tables where schemaname='public';
select 'foreign keys '||count(*) from pg_constraint c join pg_namespace n on n.oid=connamespace where contype='f' and nspname='public';
