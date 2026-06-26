"""
Script de prueba — NO es parte del código de producción.

Simula un Agente de Monitoreo: se conecta al WebSocket de
ingestion-svc, se registra, y manda algunas métricas falsas cada
par de segundos. Sirve para validar el flujo completo sin necesitar
todavía el agente real en Go.

Requiere que ingestion-svc esté corriendo:
    uvicorn ingestion.main:app --reload --port 8001

Uso:
    python simulate_agent.py
"""

import asyncio
import json
import random

import websockets

WS_URL = "ws://localhost:8001/ws/metrics"


def fake_metric_packet() -> dict:
    """Genera un paquete de métricas con datos aleatorios pero válidos."""
    return {
        "cpu_percent": round(random.uniform(5, 95), 1),
        "ram_used_mb": round(random.uniform(2000, 14000), 1),
        "ram_total_mb": 16000,
        "network_in_kbps": round(random.uniform(10, 500), 1),
        "network_out_kbps": round(random.uniform(10, 500), 1),
        "disk_usage": [
            {"partition": "/", "used_gb": 45.2, "total_gb": 100.0},
            {"partition": "/home", "used_gb": 80.5, "total_gb": 200.0},
        ],
        "top_processes": [
            {"name": "python", "pid": 1234, "cpu_percent": 12.5},
            {"name": "chrome", "pid": 5678, "cpu_percent": 8.3},
        ],
    }


async def main() -> None:
    print(f"→ Conectando a {WS_URL} ...")
    async with websockets.connect(WS_URL) as ws:
        print("✅ Conexión WebSocket abierta.")

        # ── Paso 1: registro ────────────────────────────────────
        registration = {
            "hostname": "srv-simulado-01",
            "ip_address": "127.0.0.1",
            "operating_system": "Linux (simulado)",
        }
        await ws.send(json.dumps(registration))
        print(f"→ Registro enviado: {registration}")

        response = await ws.recv()
        data = json.loads(response)
        server_id = data["server_id"]
        print(f"✅ Servidor asignó server_id={server_id}")

        # ── Paso 2: enviar métricas cada 2 segundos, 5 veces ────
        for i in range(1, 6):
            packet = fake_metric_packet()
            await ws.send(json.dumps(packet))
            print(f"→ Métrica #{i} enviada: cpu={packet['cpu_percent']}%")
            await asyncio.sleep(2)

        print("\n🎉 Simulación completa. Revisa la base de datos para confirmar.")


if __name__ == "__main__":
    asyncio.run(main())
