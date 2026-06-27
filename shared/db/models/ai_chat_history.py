"""
Modelo de historial de chat con la IA.

Cada fila es UN MENSAJE individual (no una conversación completa) --
esto facilita paginar y consultar mensaje por mensaje. El orden
cronológico de una conversación se reconstruye ordenando por
created_at (heredado de TimestampMixin) filtrando por server_id.

Toda conversación está ligada a un servidor específico (decisión de
producto: el chat vive dentro del contexto de un servidor, no como
sección general de toda la infraestructura) -- ver base.html:
"consulta métricas históricas" sugiere que la IA necesita saber de
qué servidor se habla para poder darle contexto a Gemini.
"""

import enum

from sqlalchemy import Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.db.base import Base, TimestampMixin
from shared.db.models.server import Server  # noqa: F401  (usado por relationship)
from shared.db.models.user import User  # noqa: F401  (usado por relationship)


class ChatRole(str, enum.Enum):
    """
    Mismo vocabulario que usan las APIs de chat de LLMs (Gemini,
    Claude, OpenAI, etc.): "user" para el mensaje humano, "assistant"
    para la respuesta del modelo. Esto permite que el servicio de IA
    tome filas de esta tabla casi directo para construir el array de
    mensajes que le manda a Gemini, sin traducir de otro formato.
    """

    USER = "user"
    ASSISTANT = "assistant"


class AIChatHistory(TimestampMixin, Base):
    __tablename__ = "ai_chat_history"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # CASCADE: el historial de chat sobre un servidor no tiene
    # sentido sin ese servidor -- mismo criterio que AlertRule.
    server_id: Mapped[int] = mapped_column(
        ForeignKey("servers.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # Quién escribió el mensaje humano. nullable=True porque los
    # mensajes con role=ASSISTANT no tienen un user_id real (los
    # escribió la IA, no una persona) -- y SET NULL porque si se
    # borra el usuario, el mensaje histórico sigue siendo válido,
    # solo se pierde el rastro de quién lo escribió.
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    role: Mapped[ChatRole] = mapped_column(
        Enum(ChatRole, name="chat_role", native_enum=True), nullable=False
    )

    # El contenido del mensaje en sí, sin límite de longitud fijo --
    # las respuestas de la IA pueden ser largas.
    content: Mapped[str] = mapped_column(nullable=False)

    server: Mapped["Server"] = relationship(foreign_keys=[server_id])
    user: Mapped["User | None"] = relationship(foreign_keys=[user_id])

    def __repr__(self) -> str:
        preview = self.content[:40] + ("..." if len(self.content) > 40 else "")
        return f"<AIChatHistory id={self.id} server_id={self.server_id} role={self.role.value} '{preview}'>"
