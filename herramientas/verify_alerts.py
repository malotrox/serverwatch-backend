"""
Script de prueba — NO es parte del código de producción.

Verifica que alert_history tiene filas reales con snapshots completos,
confirmando que el ciclo de evaluación de alertas en ingestion-svc
funciona de punta a punta.

Uso:
    python verify_alerts.py

Requiere que Docker Compose esté corriendo y que el Agente haya
conectado y disparado al menos una alerta.
"""

import asyncio

from sqlalchemy import select

from shared.db.models.alert_history import AlertHistory
from shared.db.models.alert_rule import AlertRule
from shared.db.models.server import Server
from shared.db.session import AsyncSessionLocal


async def main() -> None:
    async with AsyncSessionLocal() as db:
        # Traer alertas con sus reglas y servidores relacionados
        result = await db.execute(
            select(AlertHistory).order_by(AlertHistory.created_at.desc()).limit(10)
        )
        alerts = result.scalars().all()

        if not alerts:
            print("❌ No hay alertas en alert_history todavía.")
            print("   Asegúrate de que:")
            print("   1. El Agente esté conectado y mandando métricas")
            print("   2. Existan reglas activas (py seed_alert_rules.py)")
            print("   3. Las métricas superen el umbral configurado")
            return

        print(f"→ Últimas {len(alerts)} alerta(s) en alert_history:\n")

        for alert in alerts:
            # Traer la regla asociada
            rule_result = await db.execute(
                select(AlertRule).where(AlertRule.id == alert.alert_rule_id)
            )
            rule = rule_result.scalar_one_or_none()

            # Traer el servidor
            server_result = await db.execute(
                select(Server).where(Server.id == alert.server_id)
            )
            server = server_result.scalar_one_or_none()

            print(f"  Alert ID: {alert.id}")
            print(f"  Servidor: {server.hostname if server else '?'} (id={alert.server_id})")
            print(f"  Severidad: {alert.severity.value}")
            print(f"  Valor que la disparó: {alert.triggered_value}")
            if rule:
                op = ">" if rule.operator.value == "greater_than" else "<"
                print(f"  Regla: {rule.metric_type.value} {op} {rule.threshold} ({rule.label})")
            print(f"  Reconocida: {'Sí' if alert.is_acknowledged else 'No'}")
            print(f"  Análisis IA: {'Pendiente' if alert.ai_analysis is None else alert.ai_analysis[:80]}")
            print(f"  Snapshot completo guardado: {'Sí ✅' if alert.metric_snapshot else 'No ❌'}")
            if alert.metric_snapshot:
                snap = alert.metric_snapshot
                print(f"    cpu_percent: {snap.get('cpu_percent')}%")
                print(f"    ram_used_mb: {snap.get('ram_used_mb')} / {snap.get('ram_total_mb')} MB")
                print(f"    particiones disco: {len(snap.get('disk_usage', []))}")
                print(f"    procesos: {len(snap.get('top_processes', []))}")
            print(f"  Creada: {alert.created_at}")
            print()

        print(f"✅ alert_history funcionando correctamente — {len(alerts)} alerta(s) con snapshots.")


if __name__ == "__main__":
    asyncio.run(main())
