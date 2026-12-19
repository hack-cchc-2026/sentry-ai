# SENTRY-AI · arquitectura comercial para Astra

## Decisión

**El sitio Vercel es el frontend, no el producto completo.** Es el app web principal en iPhone: escanear QR, abrir el plano, slider, cámara, visualización 3D y revisión de alertas. El MVP público conserva exclusivamente datos ficticios y no depende del backend comercial.

**El producto comercial es un núcleo C++23 desplegable, estilo Trama.** Reutilizar el patrón, no importar su código, credenciales ni datos. Construir el servicio y módulos en un repo privado del producto, con binario firmado y un proceso persistente desplegable en un contenedor o en infraestructura del cliente según contrato. El sitio habla HTTPS/JSON mediante API versionada; al usuario final no se le pide instalar un ejecutable para usar el móvil.

## Límites del sistema

- **Frontend:** experiencia móvil, mapa/escena y permisos de cámara. Sin algoritmos propietarios, secretos, credenciales de almacenamiento ni reglas con autoridad sobre clientes. La visualización local puede presentar resultados del API; no reemplaza validaciones del servidor.
- **Núcleo C++:** autenticación delegada a proveedor de identidad establecido, autorización por cliente y obra, catálogo de planos y revisiones aprobadas, reglas de desviación, procesos CAD/BIM, cálculo de avance, evidencias, revisión y trazabilidad. Colas durables para importaciones costosas, reintentos e idempotencia. Un humano aprueba acciones de campo.
- **Persistencia:** PostgreSQL para metadatos y bitácora; almacenamiento privado de objetos para planos y evidencia. El QR referencia solo un ID estable de obra/zona. Nunca autoriza por sí solo acceso a un plano privado.
- **Interfaz inicial:** `GET /v1/sites/{id}/approved-plan`, `GET /v1/sites/{id}/progress`, `POST /v1/observations`, `POST /v1/issues/{id}/ack`. Contrato OpenAPI, ejemplos ficticios y errores estables. Mostrar evidencia insuficiente en vez de una falsa certeza.

## Seguridad y licencia comercial

- Firmar binarios y actualizaciones; gestionar credenciales de despliegue fuera del código; aplicar mínimo privilegio, separación entre clientes, registros con redacción de secretos y revocación de sesiones/licencias. La protección base es acceso autorizado, no oscuridad del binario.
- **Hardware D-lock:** para instalación local, licencia firmada ligada a una clave generada en el dispositivo; preferir almacén de claves respaldado por hardware cuando esté disponible. Evitar seriales/MAC como único identificador. Diseñar migración de equipo, revocación, recuperación con soporte y periodo offline explícito. Para SaaS, licenciar organización y entorno, no bloquear el iPhone de cada obrero.
- Evaluar ofuscación comercial solo como medida secundaria para distribución local. Si el binario vive en un servidor que controlamos, mantener código y artefactos privados aporta más que ofuscar. No usar criptografía propia.

## Primer corte implementable

En el repositorio privado: definir contrato OpenAPI y un único caso de prueba ficticio, QR → R4 aprobado → desviación → acuse con rol y bitácora. Asegurar aislamiento por cliente y confirmar que duplicar una observación no crea dos incidencias. Después añadir almacenamiento de archivos y una importación autorizada. Mantener el demo Vercel estable durante el cambio. **Ningún backend comercial, pago, firma de distribución ni bloqueo de hardware está activado en el MVP público.**
