# Contrato de prueba local · v1

El cliente local opera en `http://127.0.0.1:8197`. Enviar JSON por POST a `/api/v1` desde ese mismo origen, con máximo de 220 000 bytes. El servidor de pruebas configura al actor de forma fija. Los datos de empresa, obra, rol, sesión y equipo se resuelven en servidor. El recurso `/api` conserva la compatibilidad de campo. Todos los clientes locales de la misma sesión de escritorio usan la identidad sintética de Luz. Cualquier proceso con acceso local podría utilizar el fixture. Solo se admiten datos ficticios.

| Acción | Entrada | Resultado |
| --- | --- | --- |
| read / open | Para open, revision | Estado de obra, current, pauses, alerts y vista permitida |
| register / publish | DXF ASCII, origen y revisión / revisión, anterior, SHA-256 y confirmación | Propuesta / revisión vigente y aviso |
| ack / resolve | id / id, revision y note | Acuse idempotente / decisión del encargado con sello UTC |
| account / renew / revoke | Solo action | Estado de prueba, generación renovada o acceso retirado |
| design / parcel / scene | Lectura o escritura condicionada por version y revision | Versión de predio, referencia de evidencia y escena A/B |
| history_channel / post | channel, para publicar body y parent opcional | Últimos 200 mensajes del canal autorizado |
| floor | case de la lista sintética | Estimación de muestra o motivo de bloqueo |

Una solicitud inválida recibe 400. La sesión revocada recibe 403. El origen nativo de prueba `GET /mock/v1/current` conserva el contrato SENTRY2 de solo lectura y sus respuestas 401/403. Las decisiones y renovaciones usan transacciones. El navegador carece de funciones nativas privilegiadas.

La simulación crea un identificador aleatorio por sesión, mantiene su generación en servidor y registra alta, renovación y revocación. Una generación anterior queda invalidada. Al cerrar se elimina la base de prueba. En producción se requiere inicio central en navegador mediante OIDC y PKCE, comprobación de permisos por recurso y clave por instalación protegida por el sistema, respaldada por hardware cuando esté disponible. Un cambio de equipo exige verificar de nuevo la identidad, revocar la clave anterior, emitir otra y auditar la recuperación. No se utiliza una huella de hardware como identidad.

# Private HTTPS adapter (proposed)

JSON over same-origin HTTPS via an authenticated, private gateway. The deployed browser must never submit actor ID, tenant ID, or role as authority. The gateway validates the real identity, and the server resolves the user's active membership and access to the site before touching storage. Data scopes are per tenant in the core and must remain so in the adapter.

1. `GET /v1/sites/{site}/approved-plan` → the currently approved revision for that site, or 404 for inaccessible/unknown site. The approved plan may be served from private storage only after a fresh authorization check. A QR is an identifier, never a permission.
2. `POST /v1/sites/{site}/observations` with `Idempotency-Key` and a bounded JSON body with plan revision, location/element, measured discrepancy and references to authorised evidence. Response 201 on first intake, same result on exact retry, 409 on conflicting reuse or a stale revision. Distinguish an observation from a certification; do not call an unreviewed observation safe.
3. `POST /v1/sites/{site}/issues/{issue}/ack` → reviewed/acknowledged by an authorized foreman. Both site and issue must belong to the same scope. Return the same state on an exact retry and preserve a single first acknowledgement. Roles cannot be granted by client headers or payloads.

Use 401 for an invalid/missing session; 403 for a known resource the actor can see but cannot mutate; 404 for an otherwise hidden resource; 400 for invalid input; 409 for conflicts; 429 for bounded rate limits. Keep the public hackathon preview disconnected. No realtime alerts, licensing or paid deployment in the first core change.

**Adapter acceptance:** real OIDC broker or platform identity, deny by default on configuration failure, transport tests with two distinct authenticated tenants and role checks, and no publicly reachable synthetic login. Add OpenAPI once payload names are locked to the implemented core.
