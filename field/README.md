# Control temprano de instalaciones · v1

Compilar primero el PR integrado desde la raíz. Usar una base nueva o un
fixture creado por el ejecutable actual. No hay migración desde los prototipos
anteriores. Requisitos adicionales en [integración](../docs/FIELD-INTEGRATION.md).

Pruebas locales exclusivamente con casos sintéticos. Desde field, instalar
ezdxf==1.4.5 y playwright para Python. Ejecutar python -m unittest y
python browser_check.py con Chromium instalado o CHROMIUM apuntando al binario.
Pasaron nueve pruebas en el corte DXF y el recorrido móvil Chromium 143 de 390 × 844.
La prueba recorre alerta por URL QR, acuse, corrección, reinspección y consulta
entre dos empresas. No cubre lector óptico, autenticación real ni iPhone físico.

En terminales separadas desde la misma carpeta arrancar python server.py ana 8101
y python server.py luz 8102. Abrir http://127.0.0.1:8101/?plan=EL-01&rev=R3
y luego http://127.0.0.1:8102/ para el encargado. Las revisiones y los avisos se actualizan automáticamente. Para otros cambios, recargar.
leo es encargado de otra obra y sol de otra empresa. Son identidades fijas de
prueba. Cualquiera con acceso local puede abrir esos puertos. Ningún envío externo.
El aviso se agrupa por empresa, obra, plano, versión vista y vigente.
El historial registra cada operación con hora UTC del servidor y referencia al caso.
La aplicación local y el CLI comparten revisions en la misma base SQLite.

## Guía de revisión v1

EL-01 R4 es el plano vigente del pasillo. R3 está obsoleto. El encargado decide.
Antes o durante la ejecución, registrar evidencia insuficiente, pedir corrección,
registrar la intervención y revisar de nuevo. Nunca se concede conformidad.
Crear pasillo.dxf con python fixture.py y registrar R5 en Planos de AutoCAD.
Admite solo exportaciones ASCII 2D de líneas 1:1 en mm o m de hasta 100000 bytes.
La tabla drawings conserva el texto DXF ASCII y su SHA-256. La ficha indica
unidades del encabezado, escala sin verificar o declarada manualmente, zona,
obra, identificador y revisión anterior. No se infieren dimensiones o metrados.
No se admiten PDF, DWG, bloques, polilíneas ni dibujos 3D. No se llama a APS.
Faltan custodia productiva, análisis aislado de archivos y autenticación real.

## Publicación local de prueba

Usar una base sintética nueva. Abrir Planos de AutoCAD como luz, indicar origen,
seleccionar pasillo.dxf y registrar R5. Verificar el SVG del espacio modelo y
la huella. Solo el encargado puede confirmar y pulsar Publicar como plano vigente.
La confirmación se vincula a la huella y la revisión anterior. Si otra versión
se adelanta, volver a registrar con otro número tras revisar la nueva base.
La versión inicial R4 es solo una referencia sin geometría. La página visible consulta cada dos segundos y al volver a primer plano. Probar como ana con
/?plan=EL-01&rev=R5 y luego /?plan=EL-01&rev=R4. La segunda apertura avisa
al encargado y oculta el dibujo. El acuse no se hereda a la siguiente revisión.
La acción publish queda en history con autor, momento UTC y versión.
Ejecutar también python drawing_check.py. Pasó en Chromium 143 a 375 × 812
con carga DXF, rechazo de publicación sin confirmar, apertura, alerta y acuse.
DWG queda para evaluación de permisos y costos de Autodesk APS. IFC sigue en el visor.

## Consulta y ruta privada

El catálogo de assistant_local.py materializa la guía v1 con revisión de la
obra y hallazgos visibles. Busca coincidencias de términos, cita y se abstiene.
No lee Internet, archivos generales ni credenciales del navegador.
Proveedor abstracto deshabilitado. Reservar SENTRY_PROVIDER_KEY y SENTRY_MODEL
solo en servidor. Límite local de 20 preguntas/minuto por actor y 240 caracteres.
Evaluar costo y calidad antes de activar un proveedor.

Para Vercel crear proyecto privado separado con protección de acceso en todos
los entornos. No servir esta carpeta como contenido estático. El adaptador
api/docs.py deniega por defecto y exige un resolvedor de sesión validada en
servidor. Antes de habilitarlo sustituir SQLite local por almacenamiento
persistente privado, validar membresía por recurso, proteger escrituras y probar
aislamiento, auditoría y cuotas compartidas. Nunca publicar la base o los documentos.
No hay despliegue. Próximos cortes separados: Visor 3D con reconstrucción autorizada
fuera del móvil, SmartCut con restricciones y retazos, y asistente generativo evaluado.

## Cambios de plano y presupuesto

Ver [contrato, caso de casa y pruebas](CAMBIOS.md). La solicitud queda sin aprobar.
