"""
Modelo de historial de alertas.

Cada fila es UN EVENTO real de alerta disparada (no la regla en sí,
esa vive en AlertRule). Guarda un snapshot completo de la métrica en
el momento exacto del disparo -- así el contexto sobrevive aunque la
fila original en `metrics` ya se haya borrado por la retención de
30 días, y el servicio de IA puede usar este snapshot directo para
su análisis sin tener que reconstruirlo.
"""

import enum
from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.db.base import Base, TimestampMixin
from shared.db.models.alert_rule import AlertRule  # noqa: F401  (usado por relationship)
from shared.db.models.server import Server  # noqa: F401  (usado por relationship)
from shared.db.models.user import User  # noqa: F401  (usado por relationship)


class AlertSeverity(str, enum.Enum):
    """
    Nivel de severidad según qué tan lejos está el valor real del
    umbral configurado en la regla. El cálculo exacto (qué tan lejos
    cuenta como "critical") se decide en la lógica de evaluación de
    ingestion-svc, no aquí -- este Enum solo define los niveles
    posibles que esa lógica puede asignar.
    """

    WARNING = "warning"
    CRITICAL = "critical"


class AlertHistory(TimestampMixin, Base):
    __tablename__ = "alert_history"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # CASCADE: si se borra la regla que la generó, el registro
    # histórico de que "se disparó algo" ya no tiene una regla a la
    # que referirse de forma significativa. Mismo criterio que en
    # AlertRule.server_id.
    alert_rule_id: Mapped[int] = mapped_column(
        ForeignKey("alert_rules.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # Duplicamos server_id aquí (aunque ya se puede llegar a él vía
    # alert_rule_id -> server_id) porque las consultas más comunes
    # del dashboard van a ser "alertas de ESTE servidor" -- tener la
    # FK directa evita un JOIN extra en cada consulta del historial.
    server_id: Mapped[int] = mapped_column(
        ForeignKey("servers.id", ondelete="CASCADE"), nullable=False, index=True
    )

    severity: Mapped[AlertSeverity] = mapped_column(
        Enum(AlertSeverity, name="alert_severity", native_enum=True), nullable=False
    )

    # El valor puntual que disparó la alerta (ej. 94.2 si la regla
    # era "cpu_percent > 90"). Queda también dentro de
    # metric_snapshot, pero tenerlo en su propia columna permite
    # ordenar/filtrar por él sin tener que parsear el JSON.
    triggered_value: Mapped[float] = mapped_column(Float, nullable=False)

    # Snapshot completo de TODAS las métricas del servidor en el
    # momento del disparo (cpu, ram, red, disco, procesos) -- ver
    # shared/db/models/metric.py para la forma de estos datos.
    metric_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Análisis generado por Gemini (ver base.html: "Guarda el
    # análisis en la tabla alert_history... para que el frontend lo
    # muestre"). Nullable porque el análisis llega DESPUÉS del
    # disparo -- la fila se crea primero sin esto, el servicio de IA
    # la actualiza cuando termina de procesar.
    ai_analysis: Mapped[str | None] = mapped_column(nullable=True)

    # ── Reconocimiento (ver base.html: "reconocer una alerta activa") ──
    acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    acknowledged_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    alert_rule: Mapped["AlertRule"] = relationship(foreign_keys=[alert_rule_id])
    server: Mapped["Server"] = relationship(foreign_keys=[server_id])
    acknowledger: Mapped["User | None"] = relationship(foreign_keys=[acknowledged_by])

    @property
    def is_acknowledged(self) -> bool:
        return self.acknowledged_at is not None

    def __repr__(self) -> str:
        return (
            f"<AlertHistory id={self.id} server_id={self.server_id} "
            f"severity={self.severity.value} value={self.triggered_value}>"
        )
