"""
Script de prueba — NO es parte del código de producción.

Valida que AlertRule y AlertHistory importan sin errores, y que
SQLAlchemy resuelve correctamente todas sus relaciones (hacia
Server, User, y entre ellas mismas).

No escribe nada en la base de datos.

Uso:
    python test_alert_models.py
"""

from datetime import UTC, datetime

from sqlalchemy.orm import configure_mappers

from shared.db.base import Base
from shared.db.models.alert_history import AlertHistory, AlertSeverity
from shared.db.models.alert_rule import AlertRule, ComparisonOperator, MetricType
from shared.db.models.metric import Metric  # noqa: F401  (para que se registre la tabla)
from shared.db.models.server import Server, ServerStatus
from shared.db.models.user import User, UserRole


def main() -> None:
    print("→ Verificando que las tablas se registraron en Base.metadata ...")
    tablas = sorted(Base.metadata.tables.keys())
    print(f"   Tablas registradas: {tablas}")

    for t in ("users", "servers", "metrics", "alert_rules", "alert_history"):
        assert t in tablas, f"Falta la tabla {t}"
    print("✅ Las 5 tablas están registradas correctamente.")

    print("\n→ Verificando que SQLAlchemy resuelve TODAS las relaciones ...")
    configure_mappers()
    print("✅ Mapeo de relaciones resuelto sin errores.")

    print("\n→ Verificando Enums nuevos ...")
    print(f"   MetricType: {[m.value for m in MetricType]}")
    print(f"   ComparisonOperator: {[o.value for o in ComparisonOperator]}")
    print(f"   AlertSeverity: {[s.value for s in AlertSeverity]}")
    print("✅ Enums OK.")

    print("\n→ Creando instancias encadenadas en memoria (sin guardarlas en la BD) ...")

    admin = User(
        email="admin@serverwatch.local",
        password_hash="hash_de_prueba",
        role=UserRole.ADMIN,
    )

    server = Server(
        hostname="srv-test-01",
        ip_address="10.0.0.5",
        operating_system="Ubuntu 24.04",
        agent_token_hash="hash_de_token_de_prueba",
        status=ServerStatus.ONLINE,
    )

    rule = AlertRule(
        server=server,
        metric_type=MetricType.CPU_PERCENT,
        operator=ComparisonOperator.GREATER_THAN,
        threshold=90.0,
        label="CPU alta de prueba",
    )

    history = AlertHistory(
        alert_rule=rule,
        server=server,
        severity=AlertSeverity.CRITICAL,
        triggered_value=94.2,
        metric_snapshot={
            "cpu_percent": 94.2,
            "ram_used_mb": 15200,
            "ram_total_mb": 16384,
        },
        acknowledged_at=datetime.now(UTC),
        acknowledger=admin,
    )

    print(f"   {admin!r}")
    print(f"   {server!r}")
    print(f"   {rule!r}")
    print(f"   {history!r}")
    print(f"   history.is_acknowledged = {history.is_acknowledged}")
    print("✅ Las instancias se crean y encadenan sin errores.")

    print("\n🎉 Todo correcto — los 5 modelos están listos para usarse con la BD real.")


if __name__ == "__main__":
    main()
