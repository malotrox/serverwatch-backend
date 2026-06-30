"""
Evaluación de alertas para ingestion-svc.

Por cada métrica recibida, consulta las reglas activas del servidor
y crea una fila en alert_history cuando se supera un umbral.

Decisiones de diseño de esta primera versión:
- Severidad siempre WARNING al dispararse -- el admin puede cambiarla
  manualmente desde el dashboard cuando exista api-svc.
- Sin deduplicación: si la CPU lleva varios minutos alta, se crea
  una fila por cada ciclo de 5s que siga superando el umbral. Esto
  se puede refinar después con una política de "una alerta por
  ventana de tiempo", pero para esta fase es lo más simple y seguro.
"""

import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ingestion.validator import MetricPacket
from shared.db.models.alert_history import AlertHistory, AlertSeverity
from shared.db.models.alert_rule import AlertRule, ComparisonOperator, MetricType

logger = logging.getLogger(__name__)

# Mapa de MetricType al campo correspondiente en MetricPacket.
# Si en el futuro se agregan más tipos de métrica al Enum, solo
# hace falta agregar la entrada aquí -- el resto del código se
# adapta solo.
METRIC_FIELD_MAP: dict[MetricType, str] = {
    MetricType.CPU_PERCENT: "cpu_percent",
    MetricType.RAM_PERCENT: "ram_used_mb",   # ver nota abajo
    MetricType.DISK_PERCENT: "disk_usage",   # ver nota abajo
}


def _get_metric_value(metric: MetricPacket, metric_type: MetricType) -> float | None:
    """
    Extrae el valor numérico comparable de la métrica según el tipo
    de regla que se está evaluando.

    NOTA sobre RAM y disco: el Agente manda ram_used_mb/ram_total_mb
    (valores absolutos en MB, no porcentajes), y disk_usage como
    lista de particiones. Para compararlos contra un umbral expresado
    en porcentaje (ej. "RAM > 85%"), los convertimos aquí.
    Para disco, tomamos el peor caso (la partición más llena).
    """
    if metric_type == MetricType.CPU_PERCENT:
        return metric.cpu_percent

    if metric_type == MetricType.RAM_PERCENT:
        if metric.ram_total_mb == 0:
            return None
        return (metric.ram_used_mb / metric.ram_total_mb) * 100

    if metric_type == MetricType.DISK_PERCENT:
        if not metric.disk_usage:
            return None
        # Toma la partición con mayor uso relativo
        worst = max(
            metric.disk_usage,
            key=lambda d: d.used_gb / d.total_gb if d.total_gb > 0 else 0,
        )
        return (worst.used_gb / worst.total_gb) * 100 if worst.total_gb > 0 else None

    return None


def _evaluates_rule(value: float, rule: AlertRule) -> bool:
    """Retorna True si el valor dispara la regla."""
    if rule.operator == ComparisonOperator.GREATER_THAN:
        return value > rule.threshold
    return value < rule.threshold


async def evaluate_alerts(
    server_id: int,
    metric: MetricPacket,
    db: AsyncSession,
) -> list[AlertHistory]:
    """
    Evalúa todas las reglas activas del servidor contra la métrica
    recibida. Crea y persiste una fila en alert_history por cada
    regla que se dispare.

    Retorna la lista de AlertHistory creadas (puede estar vacía si
    ninguna regla se dispara) -- el caller las usa para publicar
    en Redis.
    """
    # Consultar solo las reglas activas de este servidor
    result = await db.execute(
        select(AlertRule).where(
            AlertRule.server_id == server_id,
            AlertRule.is_enabled == True,  # noqa: E712
        )
    )
    rules = result.scalars().all()

    if not rules:
        return []

    # Snapshot completo de la métrica en este momento -- se guarda
    # en alert_history para que Dev 3 (IA) pueda usarlo directo
    # sin tener que ir a buscar la fila en metrics (que además
    # puede borrarse por la retención de 30 días).
    snapshot = {
        "cpu_percent": metric.cpu_percent,
        "ram_used_mb": metric.ram_used_mb,
        "ram_total_mb": metric.ram_total_mb,
        "network_in_kbps": metric.network_in_kbps,
        "network_out_kbps": metric.network_out_kbps,
        "disk_usage": [d.model_dump() for d in metric.disk_usage],
        "top_processes": [p.model_dump() for p in metric.top_processes],
    }

    triggered: list[AlertHistory] = []

    for rule in rules:
        value = _get_metric_value(metric, rule.metric_type)
        if value is None:
            continue

        if not _evaluates_rule(value, rule):
            continue

        alert = AlertHistory(
            alert_rule_id=rule.id,
            server_id=server_id,
            severity=AlertSeverity.WARNING,
            triggered_value=round(value, 4),
            metric_snapshot=snapshot,
            # ai_analysis queda en None -- Dev 3 lo rellena después
            # cuando el servicio de IA procese el evento de Redis
        )
        db.add(alert)
        triggered.append(alert)
        logger.warning(
            f"Alerta disparada: server_id={server_id} "
            f"rule_id={rule.id} "
            f"{rule.metric_type.value}={value:.2f} "
            f"(umbral: {rule.operator.value} {rule.threshold})"
        )

    if triggered:
        await db.commit()
        for alert in triggered:
            await db.refresh(alert)

    return triggered
