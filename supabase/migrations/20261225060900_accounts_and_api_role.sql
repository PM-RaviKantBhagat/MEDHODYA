-- ---------- A profile for each login ----------
-- "language" comes from the sign-up form. It is user-editable, so it only ever sets a display preference.
create function private.create_profile() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (id, preferred_language)
  values (new.id, case when new.raw_user_meta_data ->> 'language' = 'en' then 'en' else 'hi' end);
  return new;
end $$;
create trigger create_profile after insert on auth.users for each row execute function private.create_profile();

create function private.touch_updated_at() returns trigger language plpgsql set search_path = '' as $$
begin new.updated_at := now(); return new; end $$;
create trigger touch before update on public.profiles for each row execute function private.touch_updated_at();
create trigger touch before update on public.birth_profiles for each row execute function private.touch_updated_at();
create trigger touch before update on public.ai_conversations for each row execute function private.touch_updated_at();

-- ---------- The API's own login ----------
-- It holds no table rights itself. For user data it switches to "authenticated", so row-level security applies.
-- It is created without a password; each environment sets one.
create role medhodya_api with login noinherit nocreatedb nocreaterole;
grant authenticated to medhodya_api with inherit false, set true;
grant usage on schema private to medhodya_api;

-- These act only on the user named in the verified token (auth.uid()), never on an id passed in.
create function private.record_audit(p_action text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception 'no signed-in user'; end if;
  insert into private.audit_events (actor_hash, action, entity)
  values (encode(sha256(convert_to(auth.uid()::text, 'UTF8')), 'hex'), p_action, 'account');
end $$;

create function private.delete_my_account() returns boolean
language plpgsql security definer set search_path = '' as $$
declare v_id uuid := auth.uid(); v_email text;
begin
  if v_id is null then raise exception 'no signed-in user'; end if;
  select email into v_email from auth.users where id = v_id;
  delete from auth.users where id = v_id;           -- cascades to every table that holds this user's data
  if not found then return false; end if;
  -- Supabase Auth keeps these two without a foreign key; the log holds the email address.
  delete from auth.flow_state where user_id = v_id;
  delete from auth.audit_log_entries
   where payload ->> 'actor_id' = v_id::text or payload ->> 'actor_username' = v_email
      or payload -> 'traits' ->> 'user_id' = v_id::text;
  perform private.record_audit('account_deleted');
  return true;
end $$;
revoke execute on function private.record_audit(text), private.delete_my_account() from public;
grant execute on function private.record_audit(text), private.delete_my_account() to medhodya_api;
