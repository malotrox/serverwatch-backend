"""
Script de prueba — NO es parte del código de producción.

Valida el esquema COMPLETO (las 6 tablas) en memoria, sin tocar la
base de datos real todavía. Sirve para confirmar que el diseño es
correcto antes de decidir aplicarlo con create_tables.py.

Uso:
    python test_full_schema.py
"""

from sqlalchemy.orm import configure_mappers

from shared.db.base import Base
from shared.db.models.ai_chat_history import AIChatHistory, ChatRole
from shared.db.models.alert_history import AlertHistory, AlertSeverity
from shared.db.models.alert_rule import AlertRule, ComparisonOperator, MetricType
from shared.db.models.metric import Metric
from shared.db.models.server import Server, ServerStatus
from shared.db.models.user import User, UserRole

TABLAS_ESPERADAS = (
    "users",
    "servers",
    "metrics",
    "alert_rules",
    "alert_history",
    "ai_chat_history",
)


def main() -> None:
    print("→ Verificando que las 6 tablas se registraron en Base.metadata ...")
    tablas = sorted(Base.metadata.tables.keys())
    print(f"   Tablas registradas: {tablas}")

    for t in TABLAS_ESPERADAS:
        assert t in tablas, f"Falta la tabla {t}"
    assert len(tablas) == len(TABLAS_ESPERADAS), (
        f"Se esperaban exactamente {len(TABLAS_ESPERADAS)} tablas, "
        f"pero hay {len(tablas)}: {tablas}"
    )
    print("✅ Las 6 tablas están registradas, ni de más ni de menos.")

    print("\n→ Verificando que SQLAlchemy resuelve TODAS las relaciones ...")
    configure_mappers()
    print("✅ Mapeo de relaciones resuelto sin errores.")

    print("\n→ Creando una cadena completa en memoria: User → Server → ")
    print("   AlertRule → AlertHistory, y un par de mensajes de chat ...")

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
        creator=admin,
    )

    metric = Metric(
        server_id=1,  # placeholder: en memoria no hay id real todavía
        time=__import__("datetime").datetime.now(__import__("datetime").UTC),
        cpu_percent=94.2,
        ram_used_mb=15200,
        ram_total_mb=16384,
        network_in_kbps=100.0,
        network_out_kbps=50.0,
        disk_usage=[{"partition": "/", "used_gb": 45.2, "total_gb": 100.0}],
        top_processes=[{"name": "python", "pid": 1234, "cpu_percent": 12.5}],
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
        metric_snapshot={"cpu_percent": 94.2},
        acknowledger=admin,
    )

    chat_pregunta = AIChatHistory(
        server=server,
        user=admin,
        role=ChatRole.USER,
        content="¿Por qué se disparó la alerta de CPU?",
    )
    chat_respuesta = AIChatHistory(
        server=server,
        user=None,
        role=ChatRole.ASSISTANT,
        content="La CPU alcanzó 94.2%, probablemente por un proceso de Python consumiendo recursos.",
    )

    print(f"   {admin!r}")
    print(f"   {server!r}")
    print(f"   {metric!r}")
    print(f"   {rule!r}")
    print(f"   {history!r}")
    print(f"   {chat_pregunta!r}")
    print(f"   {chat_respuesta!r}")
    print("✅ Las 6 tablas se encadenan y crean sin errores.")

    print("\n🎉 Esquema completo validado. Listo para aplicarse con create_tables.py")
    print("   cuando decidas que es el momento correcto.")


if __name__ == "__main__":
    main()
