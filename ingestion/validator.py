"""
Schemas Pydantic para validar lo que envía el Agente por WebSocket.

Estos NO son los modelos de SQLAlchemy (esos viven en shared/db/models/).
Estos schemas validan la FORMA del JSON que llega por la red, antes de
que ese dato se convierta en una fila de la base de datos.
"""

from pydantic import BaseModel, Field


class DiskPartition(BaseModel):
    """Un elemento de la lista disk_usage."""

    partition: str
    used_gb: float = Field(ge=0)
    total_gb: float = Field(gt=0)


class ProcessInfo(BaseModel):
    """Un elemento de la lista top_processes."""

    name: str
    pid: int
    cpu_percent: float = Field(ge=0)


class AgentRegistration(BaseModel):
    """
    Lo que el agente envía UNA SOLA VEZ, justo al conectarse, antes
    de empezar a mandar métricas (ver base.html paso 03: "Se registra
    enviando su hostname, IP y sistema operativo").

    NOTA PARA QUIEN CONSTRUYA api-svc: este registro hoy NO valida
    ningún token -- es un modo de desarrollo temporal. Cuando exista
    el flujo real (admin pre-registra el servidor y genera un token
    hasheado en `servers.agent_token_hash`), este endpoint debe
    cambiar para EXIGIR ese token en vez de crear la fila a ciegas.
    """

    hostname: str = Field(min_length=1, max_length=255)
    ip_address: str = Field(min_length=1, max_length=45)
    operating_system: str = Field(min_length=1, max_length=100)


class MetricPacket(BaseModel):
    """
    Lo que el agente envía cada 5 segundos, una vez registrado
    (ver base.html paso 04 y 05).

    No incluye server_id ni time -- esos los agrega el servidor al
    momento de guardar (server_id viene de la conexión ya establecida,
    time lo pone el servidor al recibir, no el reloj del agente, para
    evitar problemas de relojes desincronizados entre máquinas).
    """

    cpu_percent: float = Field(ge=0, le=100)
    ram_used_mb: float = Field(ge=0)
    ram_total_mb: float = Field(gt=0)
    network_in_kbps: float = Field(ge=0)
    network_out_kbps: float = Field(ge=0)
    disk_usage: list[DiskPartition]
    top_processes: list[ProcessInfo]
