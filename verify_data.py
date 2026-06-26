"""
Script de prueba — NO es parte del código de producción.

Lee directo de la base de datos para confirmar que la simulación
anterior (simulate_agent.py) sí guardó datos reales en Postgres,
no solo que el WebSocket respondió "ok".

Uso:
    python verify_data.py
"""

import asyncio

from sqlalchemy import select

from shared.db.models.metric import Metric
from shared.db.models.server import Server
from shared.db.session import AsyncSessionLocal


async def main() -> None:
    async with AsyncSessionLocal() as db:
        print("→ Servidores registrados:")
        result = await db.execute(select(Server))
        servers = result.scalars().all()
        for s in servers:
            print(f"   {s!r} | last_seen={s.last_seen}")

        print("\n→ Métricas guardadas:")
        result = await db.execute(select(Metric).order_by(Metric.time))
        metrics = result.scalars().all()
        print(f"   Total de filas en metrics: {len(metrics)}")
        for m in metrics:
            print(f"   {m!r}")


if __name__ == "__main__":
    asyncio.run(main())
