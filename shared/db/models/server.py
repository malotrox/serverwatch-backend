"""
Modelo de servidores monitoreados.

Cada fila representa un nodo (físico o virtual) donde corre el Agente
de Monitoreo (Go). No confundir con "users" — estos son los servidores
vigilados, no las personas que los vigilan.
"""

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.db.base import Base, TimestampMixin
from shared.db.models.user import User  # noqa: F401  (usado por relationship)


class ServerStatus(str, enum.Enum):
    """
    Estado explícito que ingestion-svc actualiza en cada paquete
    recibido (ver base.html: "Actualiza el campo last_seen ... cada
    vez que recibe un paquete"). Además de last_seen, guardamos este
    status para no tener que recalcularlo al vuelo en cada query del
    dashboard — el frontend solo lee status directo.
    """

    ONLINE = "online"
    OFFLINE = "offline"
    WARNING = "warning"


class Server(TimestampMixin, Base):
    __tablename__ = "servers"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    hostname: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # Se guarda como string (no un tipo INET nativo) porque tanto IPv4
    # como IPv6 caben aquí sin complicar el modelo, y este campo es
    # solo informativo para el dashboard, nunca se usa para queries
    # complejas que se beneficien de un tipo de red especializado.
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)

    # Reportado por el agente al registrarse (ver base.html paso 03:
    # "Se registra enviando su hostname, IP y sistema operativo").
    operating_system: Mapped[str] = mapped_column(String(100), nullable=False)

    # NUNCA se guarda el token real. Este es el hash bcrypt — el token
    # original solo se muestra una vez al admin, al momento de generarlo
    # (ver base.html: "generar token de agente para un nodo").
    # Si se pierde, no hay recuperación: se genera uno nuevo y se
    # reconfigura el agente con `config.yaml` actualizado.
    agent_token_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    status: Mapped[ServerStatus] = mapped_column(
        Enum(ServerStatus, name="server_status", native_enum=True),
        nullable=False,
        default=ServerStatus.OFFLINE,
    )

    # nullable=True porque un servidor recién registrado, que nunca
    # se ha conectado todavía, no tiene un last_seen real aún.
    last_seen: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Para auditoría: qué admin registró este servidor.
    # ondelete="SET NULL" -> si ese usuario se elimina por completo de
    # la base de datos (caso raro, normalmente se usa is_active en vez
    # de borrar), el servidor NO se borra en cascada; solo se pierde el
    # rastro de quién lo creó. nullable=True por la misma razón.
    created_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    creator: Mapped["User | None"] = relationship(foreign_keys=[created_by])

    def __repr__(self) -> str:
        return f"<Server id={self.id} hostname={self.hostname!r} status={self.status.value}>"
