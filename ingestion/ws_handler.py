"""
Lógica del WebSocket que reciben los Agentes de Monitoreo.

Estado actual:
  - Sin validación de token (auto-registro abierto) -- TEMPORAL.
  - Sin batch writes: cada métrica se guarda con su propio INSERT.
  - Con evaluación de alertas: cada métrica se evalúa contra las
    reglas activas del servidor y publica en Redis si se dispara.

NOTA PARA QUIEN CONSTRUYA api-svc: el auto-registro de este archivo
es temporal. El flujo real debe ser: admin crea el servidor y genera
un token vía api-svc -> agente se conecta YA con un server_id+token
existentes -> este handler valida el token contra
servers.agent_token_hash en vez de crear la fila a ciegas.
"""

import logging
from datetime import UTC, datetime

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from ingestion.alert_eval import evaluate_alerts
from ingestion.redis_publisher import publish_alert
from ingestion.validator import AgentRegistration, MetricPacket
from shared.db.models.metric import Metric
from shared.db.models.server import Server, ServerStatus

logger = logging.getLogger(__name__)


async def handle_agent_connection(websocket: WebSocket, db: AsyncSession) -> None:
    """
    Maneja el ciclo de vida completo de una conexión de agente:
    aceptar -> registrar -> recibir métricas en loop -> limpiar al
    desconectar.

    El parámetro `db` se obtiene en main.py a partir de
    shared.db.session.get_db_session().
    """
    await websocket.accept()
    server: Server | None = None

    try:
        # ── Paso 1: registro inicial ────────────────────────────
        # El agente debe mandar este mensaje ANTES que cualquier
        # métrica. Si manda algo con forma distinta, se rechaza.
        raw_registration = await websocket.receive_json()
        try:
            registration = AgentRegistration.model_validate(raw_registration)
        except ValidationError as e:
            logger.warning(f"Registro inválido recibido: {e}")
            await websocket.close(code=1003, reason="Registro inválido")
            return

        # NOTA: aquí es donde, en el flujo real, se buscaría un
        # Server EXISTENTE por su token, en vez de crear uno nuevo.
        server = Server(
            hostname=registration.hostname,
            ip_address=registration.ip_address,
            operating_system=registration.operating_system,
            agent_token_hash="SIN_TOKEN_MODO_DESARROLLO",
            status=ServerStatus.ONLINE,
            last_seen=datetime.now(UTC),
        )
        db.add(server)
        await db.commit()
        await db.refresh(server)  # para obtener el id que asignó Postgres

        await websocket.send_json({"server_id": server.id})
        logger.info(f"Agente registrado: server_id={server.id} hostname={server.hostname}")

        # ── Paso 2: loop de recepción de métricas ───────────────
        while True:
            raw_packet = await websocket.receive_json()
            try:
                packet = MetricPacket.model_validate(raw_packet)
            except ValidationError as e:
                # Paquete inválido: se descarta y se loguea, pero la
                # conexión sigue abierta (ver base.html paso 02 del
                # ingestion service: "lo descarta y loguea el error
                # sin cerrar la conexión").
                logger.warning(f"Paquete inválido de server_id={server.id}: {e}")
                continue

            metric = Metric(
                server_id=server.id,
                time=datetime.now(UTC),
                cpu_percent=packet.cpu_percent,
                ram_used_mb=packet.ram_used_mb,
                ram_total_mb=packet.ram_total_mb,
                network_in_kbps=packet.network_in_kbps,
                network_out_kbps=packet.network_out_kbps,
                disk_usage=[d.model_dump() for d in packet.disk_usage],
                top_processes=[p.model_dump() for p in packet.top_processes],
            )
            db.add(metric)

            server.last_seen = datetime.now(UTC)
            server.status = ServerStatus.ONLINE

            await db.commit()

            # ── Evaluación de alertas ───────────────────────────
            # Se ejecuta DESPUÉS del commit de la métrica, para que
            # alert_history pueda referenciar el server_id ya
            # persistido. Si no hay reglas activas para este servidor,
            # evaluate_alerts retorna [] sin hacer ninguna query extra.
            triggered = await evaluate_alerts(server.id, packet, db)
            for alert in triggered:
                await publish_alert(alert)

    except WebSocketDisconnect:
        logger.info(
            f"Agente desconectado: "
            f"server_id={server.id if server else 'desconocido (antes de registrar)'}"
        )
        if server is not None:
            server.status = ServerStatus.OFFLINE
            await db.commit()