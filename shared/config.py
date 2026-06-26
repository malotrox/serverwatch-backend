"""
Configuración centralizada de la aplicación.

Regla: nadie en el código llama a os.getenv() directamente.
Todo pasa por esta clase, así hay un solo lugar que sabe leer el entorno
y un solo lugar que valida que las variables requeridas existan.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Se leen en orden: .env primero, .env.local después.
        # Si .env.local existe, sus valores SOBREESCRIBEN a los de .env.
        # Si .env.local no existe (ej. dentro de un contenedor Docker,
        # o en un servidor), simplemente se ignora sin error.
        env_file=(".env", ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Base de datos
    database_url: str
    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str = "db"
    postgres_port: int = 5432

    # Redis
    redis_url: str

    # JWT
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_access_expire_minutes: int = 15
    jwt_refresh_expire_days: int = 7

    # Entorno
    # Literal en vez de str: si alguien escribe un valor inválido en el
    # .env (ej. "produccion" mal escrito), la app falla al arrancar con
    # un error claro, en vez de que is_production falle en silencio.
    environment: Literal["development", "staging", "production"] = "development"
    log_level: str = "INFO"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    """
    Cachea la instancia de Settings para no releer el .env en cada
    llamada. lru_cache aquí actúa como un singleton seguro para FastAPI.
    """
    return Settings()


settings = get_settings()