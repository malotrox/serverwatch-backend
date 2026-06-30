"""
Script de prueba — NO es parte del código de producción.

Crea físicamente todas las tablas conocidas por SQLAlchemy en la
base de datos real, usando Base.metadata.create_all().

Esto es un ATAJO para esta etapa temprana del proyecto. Más adelante,
cuando el esquema esté más estable, se debe migrar a Alembic, que
versiona los cambios y permite revertirlos -- create_all() no sabe
hacer eso, solo crea lo que falta, nunca modifica ni borra columnas
existentes.

Uso:
    python create_tables.py
"""

import asyncio

from sqlalchemy.ext.asyncio import create_async_engine

from shared.config import settings
from shared.db.base import Base

# Importamos los modelos aunque no se usen "directamente" en este
# archivo (por eso el # noqa). Si no se importan, SQLAlchemy nunca
# se entera de que existen, y create_all() no crearía sus tablas.
from shared.db.models.ai_chat_history import AIChatHistory  # noqa: F401
from shared.db.models.alert_history import AlertHistory  # noqa: F401
from shared.db.models.alert_rule import AlertRule  # noqa: F401
from shared.db.models.metric import Metric  # noqa: F401
from shared.db.models.server import Server  # noqa: F401
from shared.db.models.user import User  # noqa: F401


async def main() -> None:
    print(f"→ Conectando a: {settings.database_url.split('@')[-1]} ...")
    engine = create_async_engine(settings.database_url, echo=True)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    await engine.dispose()
    print("\n✅ Tablas creadas (o confirmadas existentes) en la base de datos.")


if __name__ == "__main__":
    asyncio.run(main())