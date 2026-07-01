"""
Script de prueba — NO es parte del código de producción.

Se suscribe al canal Redis 'alerts:new' y muestra en tiempo real
los eventos que publique ingestion-svc cuando se dispare una alerta.

Esto confirma que el puente entre ingestion-svc y los servicios
consumidores (api-svc y el servicio de IA de Dev 3) funciona
correctamente.

Uso (en una terminal separada, mientras el Agente está corriendo):
    python verify_redis.py

Presiona Ctrl+C para salir.
"""

import asyncio
import json

import redis.asyncio as aioredis

from shared.config import settings

ALERTS_CHANNEL = "alerts:new"


async def main() -> None:
    print(f"→ Conectando a Redis en {settings.redis_url} ...")
    client = aioredis.from_url(settings.redis_url)

    async with client.pubsub() as pubsub:
        await pubsub.subscribe(ALERTS_CHANNEL)
        print(f"✅ Suscrito al canal '{ALERTS_CHANNEL}'")
        print("   Esperando eventos... (Ctrl+C para salir)\n")

        async for message in pubsub.listen():
            # El primer mensaje es la confirmación de suscripción
            if message["type"] != "message":
                continue

            try:
                payload = json.loads(message["data"])
                print("🚨 Alerta recibida en Redis:")
                print(f"   alert_id:      {payload.get('alert_id')}")
                print(f"   server_id:     {payload.get('server_id')}")
                print(f"   alert_rule_id: {payload.get('alert_rule_id')}")
                print(f"   severity:      {payload.get('severity')}")
                print(f"   valor:         {payload.get('triggered_value')}")
                print(f"   disparada en:  {payload.get('triggered_at')}")
                print()
            except json.JSONDecodeError as e:
                print(f"❌ Error decodificando mensaje: {e}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n→ Saliendo.")
