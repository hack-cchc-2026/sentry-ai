# SENTRY · Estudio de obra

En Windows x64 extrae el paquete completo. Abre **companion/SentryEstudio.exe** con el runtime de WebView2 disponible. Conserva las carpetas juntas. La ventana recuerda el tamaño. El archivo histórico, el editor y la consulta de fuentes funcionan en el PC sin Internet.

## De la torre al teléfono

1. Abre **Editar en 3D**. Prueba la base y la corona. Selecciona B y cambia altura, torsión o vidrio. **Referencia** muestra el contorno de la torre original. **Exportar** guarda las dos propuestas en JSON o la torre activa en GLB. Guarda antes de recargar o salir.
2. Abre **Ver en móvil** y pulsa **Generar QR** en una red Wi-Fi de confianza. Escanea una sola vez. La cámara abre la página del teléfono. En iPhone con Safari y Quick Look, pulsa **Colocar en mi espacio** y elige **RA**. Busca una superficie iluminada. La maqueta original mide unos 70 cm de ancho. Los cambios del editor son independientes del USDZ.
3. Para ver los cambios del PC en el navegador del teléfono, marca **Mostrar mis cambios 3D en vivo** en Windows y elige **Seguir edición del PC** en el teléfono. Regresa a **RA** para salir de la vista compartida. Las ediciones independientes del teléfono nunca se suben al PC.
4. Pulsa **Cerrar acceso** en Windows cuando termines. Un enlace anterior deja de funcionar. Si el teléfono no abre la página comprueba que los equipos se vean entre sí, sin red de invitados ni aislamiento de clientes. Respeta las advertencias del sistema.

## Planos

En **Planos y revisión** abre una imagen, GeoJSON o DXF de texto en UTF-8. El visor local de DXF lee el espacio modelo plano XY en metros o milímetros, hasta 1 MB y 4.000 entidades. Incluye LINE, LWPOLYLINE de segmentos rectos sin ancho, ARC, CIRCLE y TEXT básico. Filtra por capa, acerca o arrastra. Los estilos, tipos de línea y textos son aproximados. Para bloques, curvas no admitidas, cotas o dibujo 3D solicita una exportación 2D compatible. Este visor no registra ni aprueba revisiones y no lee DWG.

## Alcance

La maqueta es una reconstrucción aproximada. **Avance** contiene alturas publicadas de 2010 a 2012 y fichas históricas separadas de NYC Parks. La altura de una propuesta no actualiza los hitos. Las estaciones de Barcelona son un archivo independiente. Las consultas buscan por palabras clave. En cada panel se distingue el origen de la información. Ver FUENTES.md y los créditos de los proveedores.

La app usa un proceso local con puerto dinámico. Cuando lo autorizas, el segundo servidor permite lectura mediante enlace temporal en la misma subred IPv4 /24. Usa HTTP local, sin cifrado ni cuentas. Comparte solo material público y, si se activa, la forma de la propuesta activa. Cualquier persona con el enlace en ese segmento de red puede verlo. Los archivos importados quedan en el dispositivo. Al revocar no se borran copias ya descargadas.

Para validar RA en un equipo físico coloca la maqueta, retira por completo el QR de la vista y recorre la mesa. Vuelve al punto de partida y comprueba posición, escala y orientación frente a una referencia fija. Si deriva o pide reubicarla, anótalo. El contador de solicitudes de Windows solo indica tráfico de la red.

El paquete local es de evaluación. No incluye gestión de identidad empresarial, sincronización de documentos privados, seguimiento topográfico, captura de avance en terreno ni RA nativa para Android.
