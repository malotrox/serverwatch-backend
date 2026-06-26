"""
Script de prueba — NO es parte del código de producción.

Valida que:
  1. pydantic-settings está leyendo bien la cascada .env -> .env.local
  2. Docker realmente expone los puertos de Postgres/Redis hacia
     localhost, y podemos conectarnos desde Python corriendo "suelto"
     (fuera de cualquier contenedor).

Uso:
    python test_connection.py

Requiere que `docker compose up` ya esté levantado y healthy.
"""

import asyncio

import asyncpg
import redis.asyncio as redis

from shared.config import settings


async def test_postgres() -> None:
    print(f"→ Conectando a Postgres en host={settings.postgres_host} ...")
    try:
        # asyncpg no entiende el prefijo "+asyncpg" de SQLAlchemy,
        # así que lo quitamos antes de pasarle la URL.
        dsn = settings.database_url.replace("postgresql+asyncpg://", "postgresql://")
        conn = await asyncpg.connect(dsn)
        result = await conn.fetchval("SELECT 1;")
        await conn.close()
        print(f"✅ Postgres OK — SELECT 1 devolvió: {result}")
    except Exception as e:
        print(f"❌ Postgres FALLÓ: {type(e).__name__}: {e}")


async def test_redis() -> None:
    print("→ Conectando a Redis ...")
    try:
        client = redis.from_url(settings.redis_url)
        pong = await client.ping()
        await client.aclose()
        print(f"✅ Redis OK — PING devolvió: {pong}")
    except Exception as e:
        print(f"❌ Redis FALLÓ: {type(e).__name__}: {e}")


async def main() -> None:
    print(f"Entorno: {settings.environment}")
    print("-" * 50)
    await test_postgres()
    await test_redis()


if __name__ == "__main__":
    asyncio.run(main())