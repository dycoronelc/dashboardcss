-- Ejecutar como superusuario (postgres) antes de alembic upgrade head
-- en servidores con idle_in_transaction_session_timeout agresivo.

-- Sustituya dashboard_app por el usuario de DATABASE_URL
ALTER ROLE dashboard_app SET idle_in_transaction_session_timeout = '0';
ALTER ROLE dashboard_app SET statement_timeout = '0';
