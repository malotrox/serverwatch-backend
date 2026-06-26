"""
Modelo de usuarios del sistema.

Los usuarios son quienes operan el dashboard (login, ver métricas,
gestionar alertas). No confundir con los "servers" monitoreados —
esos son los nodos vigilados, no personas con acceso al sistema.
"""

import enum

from sqlalchemy import Boolean, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from shared.db.base import Base, TimestampMixin


class UserRole(str, enum.Enum):
    """
    Hereda de str además de Enum: esto hace que el valor se comporte
    como un string normal en comparaciones y serialización JSON
    (ej. Pydantic lo serializa directo como "admin", no como
    "UserRole.ADMIN"), sin perder la validación de Enum en Python.
    """

    ADMIN = "admin"
    READER = "reader"


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)

    # Nunca se guarda la contraseña en texto plano. Este campo guarda
    # el hash que produce bcrypt (vía passlib o bcrypt directo en la
    # capa de auth) — la longitud 255 da margen de sobra para el hash.
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role", native_enum=True),
        nullable=False,
        default=UserRole.READER,
    )

    # Permite "desactivar" un usuario sin borrarlo, así no se rompen
    # las referencias existentes (ej. alertas que ese usuario reconoció
    # en el pasado, en alert_history.acknowledged_by).
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r} role={self.role.value}>"