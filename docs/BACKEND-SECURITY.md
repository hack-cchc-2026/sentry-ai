# SENTRY-AI — controles de seguridad del producto C++23

**Estado:** requisitos de lanzamiento; el backend comercial aún no existe. La demo pública trabaja con planes y datos ficticios. El empaquetado de Windows es una tarea separada.

## Controles antes de aceptar un cliente

| Control del servidor | Criterio verificable |
| --- | --- |
| Identidad y autorización por recurso | Verificar sesiones con un proveedor de identidad mantenido. Derivar el cliente activo de la identidad autorizada, nunca de un parámetro del navegador. Verificar permisos por obra y objeto al leer, editar, descargar y confirmar. Un usuario de otra organización no puede averiguar si existe el objeto. |
| Planes y aprobaciones | Sólo el rol autorizado publica una revisión. Mantener versiones anteriores, registrar quién aprobó cada una y exigir que las confirmaciones referencien una revisión concreta. Un QR nunca concede acceso. |
| Carga e importación | Cuarentena privada; validar tipo real, límites de tamaño/recursos y formatos admitidos antes de abrir. Procesar CAD/BIM en un trabajador aislado sin credenciales de cliente ni acceso de red innecesario. No ejecutar macros o código incrustado. |
| Acciones y API | Validar esquemas y tamaños, limitar intentos/consumo por cliente, deduplicar solicitudes y guardar aprobaciones de forma atómica. Evitar mensajes de error con credenciales o trazas internas. |
| Evidencia y auditoría | Objetos privados con descargas autorizadas y de corta duración; cifrado gestionado y rotación de claves; registro de cambios de versión, rol y cliente sin copiar secretos o material sensible a los logs. Procedimiento de revocación y restauración probado. |
| Distribución y licencias | Firmar binarios, manifiestos y actualizaciones con claves gestionadas. Validar firma y versión antes de instalar. Tratar una licencia como permiso de uso, no como autenticación ni acceso a planes. Prever revocación y recuperación de equipos. |

## Poscuántico: interoperabilidad en vez de construir criptografía

- El objetivo es proteger el tráfico, las claves y las firmas de larga vigencia. No existe una capa de “qubits” que impida leer o modificar un binario que se ejecuta en un dispositivo ajeno. Mantener lógica que da autoridad en el servidor.
- Usar TLS de una plataforma mantenida. Evaluar intercambio híbrido con **ML-KEM** cuando el proveedor y los clientes lo soporten y puedan comprobarse juntos. **ML-DSA** es candidato para firmar artefactos de larga vida cuando Windows, los verificadores y el canal de distribución lo admitan de forma verificable; no sustituir Authenticode ni firmas compatibles sin pruebas.
- No implementar algoritmos propios ni protocolos a mano. Mantener inventario de bibliotecas y claves, rotación y pruebas de negociación y verificación. Antes de cambiar defaults, comprobar que clientes reales pueden conectarse, que un artefacto alterado no se instala, y que el sistema falla de forma segura ante una firma o cadena de confianza inválida. [Estándares poscuánticos de NIST](https://csrc.nist.gov/News/2024/postquantum-cryptography-fips-approved).

## Puerta de liberación

Probar en staging con dos organizaciones ficticias: lectura y escritura denegadas entre ellas; archivos privados no descargables sin autorización; sesión revocada rechazada; revisión vieja no aprobada por error; duplicado no genera dos incidencias; importación defectuosa no detiene el servicio; copia de seguridad restaurable en entorno aislado. Publicar sólo tras registrar resultados y revisar los hallazgos. No describir un sistema como invulnerable.
