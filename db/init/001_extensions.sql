-- Este archivo se ejecuta automáticamente la primera vez que se crea
-- el volumen de Postgres (ver docker-entrypoint-initdb.d en docker-compose.yml).
-- Las tablas normales y la hypertable se crean después vía Alembic.

CREATE EXTENSION IF NOT EXISTS timescaledb;z