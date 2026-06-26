"""
Modelo de métricas — esta es la hypertable de TimescaleDB.

IMPORTANTE: a diferencia de los otros modelos, esta tabla NO usa
TimestampMixin (no tiene created_at/updated_at). Su columna `time`
ES el timestamp, y es la clave de partición que usa TimescaleDB
para dividir la tabla en chunks automáticamente.

Tampoco tiene una primary key autoincremental tradicional: en
TimescaleDB, la clave primaria de una hypertable casi siempre debe
incluir la columna de tiempo. Aquí usamos (server_id, time) como
clave compuesta, que además es la combinación que más se va a
consultar ("dame las métricas del servidor X entre estas fechas").

La conversión real a hypertable (SELECT create_hypertable(...)) NO
sucede aquí — sucede en db/init/, vía SQL puro, porque es una
función nativa de TimescaleDB que SQLAlchemy no conoce.
"""

from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from shared.db.base import Base


class Metric(Base):
    __tablename__ = "metrics"

    # Clave compuesta: ningún campo "id" autoincremental separado.
    # TimescaleDB requiere que la columna de tiempo participe en
    # cualquier constraint único/primary key de una hypertable.
    server_id: Mapped[int] = mapped_column(
        ForeignKey("servers.id", ondelete="CASCADE"), primary_key=True
    )
    time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), primary_key=True, nullable=False
    )

    # ── Valores simples, un número cada uno ─────────────────────
    cpu_percent: Mapped[float] = mapped_column(Float, nullable=False)
    ram_used_mb: Mapped[float] = mapped_column(Float, nullable=False)
    ram_total_mb: Mapped[float] = mapped_column(Float, nullable=False)
    network_in_kbps: Mapped[float] = mapped_column(Float, nullable=False)
    network_out_kbps: Mapped[float] = mapped_column(Float, nullable=False)

    # ── Estructuras variables (cantidad de elementos no es fija) ──
    # Ejemplo de disk_usage: [{"partition": "/", "used_gb": 45.2,
    #                          "total_gb": 100.0}, {...}, ...]
    disk_usage: Mapped[dict | list] = mapped_column(JSON, nullable=False)

    # Ejemplo de top_processes: [{"name": "python", "pid": 1234,
    #                             "cpu_percent": 12.5}, {...}, ...]
    top_processes: Mapped[dict | list] = mapped_column(JSON, nullable=False)

    def __repr__(self) -> str:
        return (
            f"<Metric server_id={self.server_id} time={self.time} "
            f"cpu={self.cpu_percent}%>"
        )