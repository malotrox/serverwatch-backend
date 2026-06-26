-- ════════════════════════════════════════════════════════════════
-- 002_metrics_hypertable.sql
-- ════════════════════════════════════════════════════════════════
--
-- Convierte la tabla `metrics` (ya creada por SQLAlchemy/Alembic a
-- partir de shared/db/models/metric.py) en una hypertable real de
-- TimescaleDB, y configura su política de retención.
--
-- Requiere que la extensión timescaledb ya esté habilitada
-- (debería estar en 001_extensions.sql).
--
-- IMPORTANTE: este script asume que la tabla `metrics` YA EXISTE.
-- El orden correcto de ejecución es:
--   1. Alembic corre las migraciones (crea la tabla `metrics` normal)
--   2. Este script corre DESPUÉS, para convertirla en hypertable
--
-- Si usas db/init/ con docker-entrypoint-initdb.d, ten en cuenta que
-- esos scripts solo corren la PRIMERA VEZ que se crea el volumen de
-- Postgres — no en cada arranque. Si ya tenías el volumen creado
-- antes de tener la tabla `metrics`, este script no se va a ejecutar
-- solo con un `docker compose up`; hay que correrlo a mano una vez
-- (ver instrucciones al final de este archivo).

-- Convierte la tabla normal en hypertable, particionada por la
-- columna `time`. if_not_exists evita error si se corre dos veces.
SELECT create_hypertable(
    'metrics',
    'time',
    if_not_exists => TRUE,
    migrate_data => TRUE
);

-- Política de retención: TimescaleDB borra automáticamente los
-- chunks completos que tengan más de 30 días de antigüedad. Esto es
-- muchísimo más eficiente que un DELETE fila por fila, porque borra
-- particiones enteras de una vez (ver base.html: "una política de
-- retención de 30 días configurada nativamente").
SELECT add_retention_policy(
    'metrics',
    INTERVAL '30 days',
    if_not_exists => TRUE
);

-- Índice adicional para el patrón de consulta más común del
-- dashboard: "métricas de ESTE servidor en ESTE rango de tiempo"
-- (ver base.html: GET /metrics/{server_id} con parámetro range).
-- TimescaleDB ya indexa `time` automáticamente al crear la
-- hypertable, pero un índice compuesto con server_id acelera el
-- filtro por servidor específico.
CREATE INDEX IF NOT EXISTS idx_metrics_server_time
    ON metrics (server_id, time DESC);

-- ────────────────────────────────────────────────────────────────
-- Cómo ejecutar este script manualmente (si el volumen de Docker
-- ya existía antes de tener la tabla `metrics`):
--
--   docker exec -i serverwatch-db psql -U serverwatch -d serverwatch \
--     < db/init/002_metrics_hypertable.sql
--
-- O desde dentro del contenedor:
--   docker exec -it serverwatch-db psql -U serverwatch -d serverwatch
--   luego pega el contenido de este archivo en la consola psql.
-- ────────────────────────────────────────────────────────────────