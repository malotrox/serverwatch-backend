"""
Publicador de alertas en Redis.

Cuando ingestion-svc detecta que una métrica dispara una regla,
publica el evento en el canal "alerts:new" de Redis. Desde ahí:
- El servicio de IA (Dev 3) lo recibe, consulta métricas históricas
  y llama a Gemini para generar un análisis.
- api-svc lo reenvía al dashboard del operador en tiempo real
  (ver base.html: WebSocket /ws/alerts).

Este archivo es intencionalmente pequeño -- su única responsabilidad
es serializar y publicar. La lógica de qué hacer con el evento
vive en los servicios que lo consumen, no aquí.
"""

import json
import logging

import redis.asyncio as aioredis

from shared.config import settings
from shared.db.models.alert_history import AlertHistory

logger = logging.getLogger(__name__)

# Cliente Redis compartido para todo ingestion-svc.
# Se crea una sola vez al importar el módulo (patrón singleton
# seguro para asyncio -- un solo event loop, un solo cliente).
redis_client = aioredis.from_url(settings.redis_url)

ALERTS_CHANNEL = "alerts:new"


async def publish_alert(alert: AlertHistory) -> None:
    """
    Publica un evento de alerta en el canal Redis 'alerts:new'.

    El payload incluye solo lo necesario para que los consumidores
    (IA y api-svc) puedan identificar la alerta y actuar -- el
    snapshot completo ya está guardado en alert_history, así que
    no necesitan recibirlo por Redis también.
    """
    payload = {
        "alert_id": alert.id,
        "server_id": alert.server_id,
        "alert_rule_id": alert.alert_rule_id,
        "severity": alert.severity.value,
        "triggered_value": alert.triggered_value,
        "triggered_at": alert.created_at.isoformat() if alert.created_at else None,
    }

    try:
        await redis_client.publish(ALERTS_CHANNEL, json.dumps(payload))
        logger.info(
            f"Alerta publicada en Redis: alert_id={alert.id} "
            f"server_id={alert.server_id} severity={alert.severity.value}"
        )
    except Exception as e:
        # No propagamos el error hacia arriba: si Redis falla al
        # publicar, la alerta ya está guardada en alert_history
        # (la fila se creó antes de llegar aquí), así que el dato
        # no se pierde -- solo no se notifica en tiempo real.
        logger.error(f"Error publicando alerta en Redis: {e}")
