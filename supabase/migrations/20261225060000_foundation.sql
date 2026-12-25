-- Fail closed: a new table in "public" is invisible to browsers until a migration grants access.
alter default privileges in schema public revoke all on tables from anon, authenticated;
alter default privileges in schema public revoke all on sequences from anon, authenticated;
alter default privileges in schema public revoke execute on functions from anon, authenticated;
alter default privileges revoke execute on functions from public;

create schema if not exists private;
create extension if not exists vector with schema extensions;

create type time_accuracy     as enum ('exact','approximate','unknown');
create type review_status     as enum ('candidate','in_review','approved','rejected','superseded');
create type rights_status     as enum ('public_domain','licensed','non_commercial_licence','permission_granted','unclear','restricted');
create type conversation_mode as enum ('general','personal','comparison','learning');
create type job_status        as enum ('queued','running','needs_review','done','failed');
