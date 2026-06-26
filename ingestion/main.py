"""
Punto de entrada de ingestion-svc.

Este servicio SOLO recibe WebSockets de los agentes (ver base.html:
"Solo recibe WebSockets de los agentes... No tiene lógica de usuarios
ni REST"). No confundir con api-svc, que es el que habla con el
frontend.

Para correrlo en desarrollo:
    uvicorn ingestion.main:app --reload --port 8001
"""

from fastapi import Depends, FastAPI, WebSocket
from sqlalchemy.ext.asyncio import AsyncSession

from ingestion.ws_handler import handle_agent_connection
from shared.db.session import get_db_session

app = FastAPI(title="ServerWatch — Ingestion Service")


@app.websocket("/ws/metrics")
async def metrics_websocket(
    websocket: WebSocket,
    db: AsyncSession = Depends(get_db_session),
) -> None:
    """
    Endpoint que reciben los Agentes de Monitoreo.

    NOTA: base.html define la ruta como /ws/metrics/{server_id},
    pensada para cuando el server_id ya existe de antemano (admin
    pre-registró el servidor). En este primer corte, como el agente
    SE AUTO-REGISTRA, todavía no tiene un server_id al conectarse
    -- por eso la ruta no lo incluye aún. Cuando se conecte el flujo
    real con api-svc, esta ruta debe volver a incluir {server_id} y
    el handler debe validar contra un servidor ya existente.
    """
    await handle_agent_connection(websocket, db)


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Endpoint simple para confirmar que el servicio está vivo."""
    return {"status": "ok"}
