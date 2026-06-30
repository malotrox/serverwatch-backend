"""
Script de prueba — NO es parte del código de producción.

Inserta reglas de alerta de prueba para validar que la evaluación
de alertas en ingestion-svc funciona correctamente.

Usa un umbral bajo (CPU > 30%) para que se dispare fácilmente con
los datos reales de tu máquina, sin tener que forzar una carga alta.

Uso:
    python seed_alert_rules.py

Requiere que Docker Compose esté corriendo y las tablas ya existan.
"""

import asyncio

from sqlalchemy import select

from shared.db.models.alert_rule import AlertRule, ComparisonOperator, MetricType
from shared.db.models.server import Server
from shared.db.session import AsyncSessionLocal


async def main() -> None:
    async with AsyncSessionLocal() as db:
        # Traer todos los servidores existentes
        result = await db.execute(select(Server))
        servers = result.scalars().all()

        if not servers:
            print("❌ No hay servidores en la base de datos todavía.")
            print("   Conecta el Agente primero para que se auto-registre,")
            print("   y luego vuelve a correr este script.")
            return

        print(f"→ Creando reglas de prueba para {len(servers)} servidor(es)...\n")

        for server in servers:
            # Verificar si ya tiene reglas para no duplicar
            existing = await db.execute(
                select(AlertRule).where(AlertRule.server_id == server.id)
            )
            if existing.scalars().first():
                print(f"   server_id={server.id} ({server.hostname}) — ya tiene reglas, saltando.")
                continue

            # Regla 1: CPU > 30% (umbral bajo para dispararse fácil en pruebas)
            rule_cpu = AlertRule(
                server_id=server.id,
                metric_type=MetricType.CPU_PERCENT,
                operator=ComparisonOperator.GREATER_THAN,
                threshold=30.0,
                label=f"CPU alta (prueba) — {server.hostname}",
                is_enabled=True,
            )

            # Regla 2: RAM > 80%
            rule_ram = AlertRule(
                server_id=server.id,
                metric_type=MetricType.RAM_PERCENT,
                operator=ComparisonOperator.GREATER_THAN,
                threshold=80.0,
                label=f"RAM alta — {server.hostname}",
                is_enabled=True,
            )

            db.add(rule_cpu)
            db.add(rule_ram)
            print(f"   ✅ server_id={server.id} ({server.hostname})")
            print(f"      → CPU > 30% (prueba)")
            print(f"      → RAM > 80%")

        await db.commit()
        print("\n🎉 Reglas creadas. Ahora conecta el Agente y deberías ver")
        print("   alertas disparándose en los logs de uvicorn.")


if __name__ == "__main__":
    asyncio.run(main())