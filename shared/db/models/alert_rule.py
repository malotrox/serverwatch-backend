"""
Modelo de reglas de alerta.

Cada regla pertenece a UN servidor específico (no son globales) --
así un servidor de base de datos puede tener un umbral de RAM más
alto que un servidor web ligero, sin que un solo valor fuerce a
todos los nodos por igual.
"""

import enum

from sqlalchemy import Boolean, Enum, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.db.base import Base, TimestampMixin
from shared.db.models.server import Server  # noqa: F401  (usado por relationship)


class MetricType(str, enum.Enum):
    """
    Qué métrica vigila la regla. Fijo por Enum (no string libre) a
    propósito: así backend, frontend, y el servicio de IA siempre
    coinciden en qué significa "cpu_percent" -- un string libre
    permitiría inconsistencias de tipeo entre los tres servicios.

    Si más adelante se necesita que el admin defina métricas
    custom dinámicamente, esto se puede migrar a string -- pero
    implica una migración de Alembic (cambiar el tipo de columna en
    Postgres) y revisar cualquier comparación que use este Enum en
    código. Ver discusión con el equipo antes de hacer ese cambio.
    """

    CPU_PERCENT = "cpu_percent"
    RAM_PERCENT = "ram_percent"
    DISK_PERCENT = "disk_percent"


class ComparisonOperator(str, enum.Enum):
    """
    Cómo se compara el valor real contra el umbral.

    GREATER_THAN cubre el caso de base.html ("CPU supera 90%").
    LESS_THAN cubre el caso inverso (ej. alertar si queda poco
    espacio libre en disco).
    """

    GREATER_THAN = "greater_than"
    LESS_THAN = "less_than"


class AlertRule(TimestampMixin, Base):
    __tablename__ = "alert_rules"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # ondelete="CASCADE": si se borra el servidor, sus reglas de
    # alerta ya no tienen sentido por sí solas -- se borran junto
    # con él. A diferencia de created_by en Server (que usa SET
    # NULL), aquí no hay nada útil que conservar sin el servidor.
    server_id: Mapped[int] = mapped_column(
        ForeignKey("servers.id", ondelete="CASCADE"), nullable=False, index=True
    )

    metric_type: Mapped[MetricType] = mapped_column(
        Enum(MetricType, name="metric_type", native_enum=True), nullable=False
    )

    operator: Mapped[ComparisonOperator] = mapped_column(
        Enum(ComparisonOperator, name="comparison_operator", native_enum=True),
        nullable=False,
        default=ComparisonOperator.GREATER_THAN,
    )

    # El valor del umbral. Float en vez de int porque cpu_percent
    # puede necesitar decimales (ej. 89.5).
    threshold: Mapped[float] = mapped_column(Float, nullable=False)

    # Nombre descriptivo opcional para que el admin identifique la
    # regla en el dashboard (ej. "CPU alta en servidor de BD").
    label: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Permite desactivar una regla temporalmente sin borrarla --
    # mismo patrón que is_active en User.
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    server: Mapped["Server"] = relationship(foreign_keys=[server_id])

    def __repr__(self) -> str:
        op_symbol = ">" if self.operator == ComparisonOperator.GREATER_THAN else "<"
        return (
            f"<AlertRule id={self.id} server_id={self.server_id} "
            f"{self.metric_type.value} {op_symbol} {self.threshold}>"
        )
