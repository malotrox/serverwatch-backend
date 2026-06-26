# Contrato de conexión — Agente ↔ ingestion-svc

Este documento define exactamente cómo debe conectarse el Agente de Monitoreo (Go) al `ingestion-svc` (Python) de ServerWatch. Si tu código sigue esta especificación al pie de la letra, debería conectar sin sorpresas.

> ⚠️ **Estado actual: modo de desarrollo.** Este servicio todavía **no valida ningún token de seguridad**. Cualquier conexión se auto-registra como un servidor nuevo. Esto va a cambiar cuando `api-svc` esté listo — en ese punto, el flujo de registro va a requerir un token generado por un admin desde el dashboard. Por ahora, es solo para que ambos lados puedan probar su integración sin bloquearse mutuamente.

---

## 1. Cómo conectarse

```
ws://localhost:8001/ws/metrics
```

Si pruebas en máquinas distintas en la misma red, cambia `localhost` por la IP de la máquina donde corre `ingestion-svc`.

---

## 2. Paso 1 — Registro (una sola vez, justo al conectar)

Apenas se abre la conexión WebSocket, el Agente debe mandar **un único mensaje** con esta forma exacta, antes de mandar cualquier métrica:

```json
{
  "hostname": "srv-produccion-01",
  "ip_address": "192.168.1.50",
  "operating_system": "Ubuntu 24.04"
}
```

| Campo | Tipo | Notas |
|---|---|---|
| `hostname` | string | 1-255 caracteres |
| `ip_address` | string | 1-45 caracteres (cabe IPv4 e IPv6) |
| `operating_system` | string | 1-100 caracteres |

### Respuesta del servidor

```json
{
  "server_id": 1
}
```

Tu Agente debe guardar ese `server_id` (aunque en este primer corte no se necesita reenviarlo en cada métrica — el servidor ya sabe a qué servidor pertenece esta conexión).

Si el registro tiene un campo faltante o de tipo incorrecto, el servidor cierra la conexión inmediatamente con código `1003` y no llega a la fase de métricas.

---

## 3. Paso 2 — Métricas (cada 5 segundos, en loop)

Después del registro, el Agente debe mandar un mensaje por cada ciclo de recolección, con esta forma:

```json
{
  "cpu_percent": 45.2,
  "ram_used_mb": 8192.0,
  "ram_total_mb": 16384.0,
  "network_in_kbps": 120.5,
  "network_out_kbps": 80.3,
  "disk_usage": [
    {"partition": "/", "used_gb": 45.2, "total_gb": 100.0},
    {"partition": "/home", "used_gb": 80.5, "total_gb": 200.0}
  ],
  "top_processes": [
    {"name": "python", "pid": 1234, "cpu_percent": 12.5},
    {"name": "chrome", "pid": 5678, "cpu_percent": 8.3}
  ]
}
```

| Campo | Tipo | Rango / notas |
|---|---|---|
| `cpu_percent` | float | 0–100 |
| `ram_used_mb` | float | ≥ 0 |
| `ram_total_mb` | float | > 0 |
| `network_in_kbps` | float | ≥ 0 |
| `network_out_kbps` | float | ≥ 0 |
| `disk_usage` | lista de objetos | cada uno con `partition` (string), `used_gb` (float ≥ 0), `total_gb` (float > 0) |
| `top_processes` | lista de objetos | cada uno con `name` (string), `pid` (int), `cpu_percent` (float ≥ 0) |

**Importante:** `disk_usage` y `top_processes` siempre van como **lista de objetos**, nunca como diccionario con la partición/proceso como llave.

El servidor **no responde nada** después de recibir una métrica válida — solo la guarda. No esperes una confirmación por cada paquete.

### Si un paquete es inválido

El servidor lo descarta, lo registra en su log, y **mantiene la conexión abierta** — no se desconecta por un solo paquete malo. Tu Agente puede seguir mandando el siguiente normalmente.

---

## 4. Reconexión

`ingestion-svc` no implementa todavía ninguna lógica especial de reconexión de su lado — simplemente acepta una nueva conexión WebSocket normal. La lógica de backoff exponencial (1s, 2s, 4s... hasta 60s) y el buffer de 5 minutos en memoria que se mencionó en el diseño original son responsabilidad del Agente, no del servidor.

Ten en cuenta: con el auto-registro actual, **cada vez que el Agente se reconecta, se crea un servidor nuevo** (un `server_id` distinto), porque el servidor no tiene forma de reconocer que es "el mismo" agente reconectándose. Esto se resuelve cuando el flujo real de tokens esté listo.

---

## 5. Para probar sin esperar a que ambos lados estén listos al mismo tiempo

Si quieres probar tu Agente contra el servidor real ahora mismo: solo necesitas que `ingestion-svc` esté corriendo (`uvicorn ingestion.main:app --port 8001`) y los contenedores de Docker (`docker compose up -d`) levantados. No necesitas nada más de mi lado para que conectes.

Si en algún momento el servidor no responde, lo más probable es que los contenedores de Docker no estén corriendo — eso se confirma con `docker compose ps`.

---

## 6. Próximos cambios que vienen (para que no te tomen por sorpresa)

- La ruta probablemente cambie a `/ws/metrics/{server_id}` cuando se implemente el flujo real con tokens.
- Se va a requerir un token (probablemente vía query string: `?token=...`) en el handshake.
- Las métricas van a empezar a evaluarse contra reglas de alerta (esto no afecta el formato que mandas, solo lo que el servidor hace internamente con el dato).
