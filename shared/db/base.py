"""
Base declaes compartidas parrativa y utilidada todos los modelos.

Todas las tablas del proyecto heredan de Base. El TimestampMixin se
agrega aparte (no está en Base directamente) porque la hypertable
`metrics` maneja el tiempo de otra forma (su propio campo `time`,
que es la clave de partición de TimescaleDB) y no debe llevar
created_at/updated_at genéricos.
"""

from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Clase base de la que heredan todos los modelos ORM del proyecto."""

    pass


class TimestampMixin:
    """
    Agrega created_at y updated_at automáticos.

    server_default=func.now() -> la fecha la pone Postgres al insertar,
    no Python. Esto evita inconsistencias si la app corre en varios
    procesos/zonas horarias: todos confían en el reloj de la base de
    datos, no en el suyo propio.

    onupdate=func.now() en updated_at -> Postgres actualiza el valor
    solo, cada vez que se hace un UPDATE sobre la fila, sin que el
    código tenga que recordar setearlo a mano.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )