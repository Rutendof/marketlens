-- Read-only login for Power BI: it can read the `reporting` views and nothing else.
-- Idempotent: re-running it resets the password. Run with psql, passing the password as a variable:
--   psql -v role=marketlens_reporting -v password="$REPORTING_DB_PASSWORD" -f create_reporting_role.sql
-- The password comes from the environment (.env), never from this file.
\set ON_ERROR_STOP on

SELECT format(
    CASE WHEN EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'role')
         THEN 'ALTER ROLE %I WITH LOGIN PASSWORD %L'
         ELSE 'CREATE ROLE %I WITH LOGIN PASSWORD %L' END,
    :'role', :'password') \gexec

SELECT format('ALTER ROLE %I NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION CONNECTION LIMIT 20', :'role') \gexec
SELECT format('ALTER ROLE %I SET default_transaction_read_only = on', :'role') \gexec
SELECT format('ALTER ROLE %I SET statement_timeout = %L', :'role', '120s') \gexec

SELECT format('REVOKE ALL ON SCHEMA public FROM %I', :'role') \gexec
SELECT format('GRANT CONNECT ON DATABASE %I TO %I', current_database(), :'role') \gexec
SELECT format('GRANT USAGE ON SCHEMA reporting TO %I', :'role') \gexec
SELECT format('GRANT SELECT ON ALL TABLES IN SCHEMA reporting TO %I', :'role') \gexec
-- Views added by later migrations are readable too.
SELECT format('ALTER DEFAULT PRIVILEGES IN SCHEMA reporting GRANT SELECT ON TABLES TO %I', :'role') \gexec
