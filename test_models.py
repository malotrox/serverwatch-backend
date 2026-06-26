"""
Script de prueba — NO es parte del código de producción.

Valida que:
  1. Los modelos User y Server importan sin errores.
  2. SQLAlchemy puede registrar ambas tablas y resolver la relación
     Server.creator -> User correctamente (sin esto, un error de
     mapeo solo aparecería hasta que algo intente usar la BD real).

No escribe nada en la base de datos — solo verifica que el "mapa"
de los modelos esté bien construido en memoria.

Uso:
    python test_models.py
"""

from shared.db.base import Base
from shared.db.models.server import Server, ServerStatus
from shared.db.models.user import User, UserRole


def main() -> None:
    print("→ Verificando que los modelos se registraron en Base.metadata ...")
    tablas = sorted(Base.metadata.tables.keys())
    print(f"   Tablas registradas: {tablas}")

    assert "users" in tablas, "Falta la tabla users"
    assert "servers" in tablas, "Falta la tabla servers"
    print("✅ Ambas tablas están registradas correctamente.")

    print("\n→ Verificando que los Enums funcionan ...")
    print(f"   UserRole: {[r.value for r in UserRole]}")
    print(f"   ServerStatus: {[s.value for s in ServerStatus]}")
    print("✅ Enums OK.")

    print("\n→ Verificando que SQLAlchemy resuelve la relación Server.creator -> User ...")
    # Esto fuerza a SQLAlchemy a "compilar" el mapeo de relaciones.
    # Si hubiera un error en la FK o en la relationship, falla aquí,
    # no hasta que alguien intente usarlo contra la base de datos real.
    from sqlalchemy.orm import configure_mappers

    configure_mappers()
    print("✅ Mapeo de relaciones resuelto sin errores.")

    print("\n→ Creando instancias en memoria (sin guardarlas en la BD) ...")
    u = User(
        email="admin@serverwatch.local",
        password_hash="hash_de_prueba",
        role=UserRole.ADMIN,
    )
    s = Server(
        hostname="srv-test-01",
        ip_address="10.0.0.5",
        operating_system="Ubuntu 24.04",
        agent_token_hash="hash_de_token_de_prueba",
        status=ServerStatus.OFFLINE,
    )
    print(f"   {u!r}")
    print(f"   {s!r}")
    print("✅ Las instancias se crean sin errores de validación.")

    print("\n🎉 Todo correcto — los modelos están listos para usarse con la BD real.")


if __name__ == "__main__":
    main()