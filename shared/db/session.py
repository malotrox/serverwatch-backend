"""
Engine y sesión de base de datos compartidos entre ingestion-svc y
api-svc. Ambos servicios importan get_db_session desde aquí, así
solo hay un lugar que sabe cómo conectarse a Postgres.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from shared.config import settings

engine = create_async_engine(settings.database_url, echo=False, pool_size=10)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    class_=AsyncSession,
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependencia de FastAPI: entrega una sesión por request/conexión,
    y la cierra automáticamente al terminar (incluso si hubo error).

    Uso en un endpoint:
        async def mi_endpoint(db: AsyncSession = Depends(get_db_session)):
            ...
    """
    async with AsyncSessionLocal() as session:
        yield session
