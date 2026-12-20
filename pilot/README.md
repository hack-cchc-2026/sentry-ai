# SENTRY · Visor de obras

[Inicio de escritorio](https://sentry-obra-movil.vercel.app/obra#win32) y [vista móvil](https://sentry-obra-movil.vercel.app/obra). Windows x64 usa WebView2 y el ejecutable SENTRY.exe, compilado desde SentryPilot. La ventana inicial mide hasta 1380 × 900 unidades lógicas dentro del área útil. Arrastra un borde o usa Alt + Espacio para elegir tamaño. Solo se recuerdan las dimensiones y la preferencia de espaciado.

El QR de la Gran Torre Santiago del Costanera Center abre /ar.html directamente en 3D. El visor de Apple compatible permite colocar la maqueta USDZ sobre una superficie. Solo el modo de seguimiento del plano necesita ver el marcador. Los paneles y cortes son ilustrativos. El modelo no mide avance.

El visor, el seguimiento del marcador y el exportador USDZ usan la misma malla de `costanera.js`. La altura de 300 m, las fachadas plegadas y la corona abierta se basan en [Pelli Clarke & Partners](https://pcparch.com/es/work/gran-torre-santiago). El módulo vertical de 4,10 m y el núcleo de planta tipo de 26,8 × 24,6 m se tomaron de [BiT 86](https://www.cdt.cl/wp-content/uploads/2020/04/BiT-86-Septiembre-2012.pdf#page=35). La geometría es aproximada y no sustituye un BIM de obra. El archivo de Apple representa una maqueta de 30 cm antes de que el usuario la redimensione.

## Recorrido del Costanera Center

[Avance en abril de 2011](https://sentry-obra-movil.vercel.app/obra?panel=avance&hito=2011-04-12) abre un corte a 226 m. Elige otro hito con las flechas o con la fecha. **Explorar en 3D** conserva esa altura. El visor del QR permite volver a Avance con el hito seleccionado. El deslizador admite otras alturas como cortes libres. El archivo de realidad aumentada conserva el edificio completo.

| Fecha | Altura publicada | Respaldo |
| --- | ---: | --- |
| 9 sep 2010 | 160 m | [La Tercera, piso 41](https://www.latercera.com/diario-impreso/proyecto-costanera-center-finaliza-obra-gruesa-del-mall-y-torre-llega-a-piso-41/) |
| 4 nov 2010 | 205 m | [La Tercera, altura superior a Titanium](https://www.latercera.com/diario-impreso/costanera-center-supera-altura-de-titanium-y-paulmann-anuncia-que-construira-tunel/) |
| 12 abr 2011 | 226 m | [La Tercera, retrospectiva de diciembre](https://www.latercera.com/noticia/costanera-center-un-gigante-que-despierta/) |
| 30 dic 2011 | 280 m | [La Tercera, corona en construcción](https://www.latercera.com/noticia/costanera-center-un-gigante-que-despierta/) |
| 14 feb 2012 | 300 m | [La Tercera, fin de la obra gruesa](https://www.latercera.com/noticia/costanera-center-alcanza-su-altura-maxima-y-culmina-etapa-de-obra-gruesa/) |

Estas son referencias de prensa. La altura ilustra el crecimiento vertical con la envolvente final aproximada. El registro no permite calcular porcentaje ejecutado, verificar cierres de fachada ni reconstruir un estado BIM en cada fecha.

Planos presenta un esquema de las superficies de la [propuesta comercial del piso 34](https://officehubcostanera.cl/sites/default/files/2024-01/Brochure%20Pisos%20Habilitados%20copia.pdf#page=8). Presupuesto identifica por separado la [estimación del complejo de 2011](https://www.emol.com/noticias/economia/2011/10/21/509197/horst-paulmann-reconoce-que-el-costo-total-de-costanera-center-superara-los-us-1000-millones.html) y las cantidades de la fundación publicadas en BiT. Predio indica la [manzana descrita en prensa](https://www.latercera.com/diario-impreso/costanera-center-como-se-construye-el-proyecto-comercial-mas-grande-del-pais/). No hay láminas visadas, deslindes oficiales ni stock de la torre en este archivo.

Ruido agrupa 166 lecturas disponibles de 200 estaciones de Barcelona en intervalos de 5 dB(A). Se publica solo el conteo por tramo. La prueba lo recalcula desde el ZIP local y excluye las lecturas ausentes. Las mediciones corresponden a estaciones y horas distintas de Sentilo. La interfaz no calcula un promedio de ciudad ni las atribuye a Santiago.

Avance y Presupuesto también leen una copia de cuatro fichas públicas de NYC Parks. Los archivos de Mis registros, Planos, Predio y Ruido se procesan en la pestaña. Se descartan al recargar. Chat realiza búsquedas locales por palabras clave. Ninguno de estos módulos acredita identidad empresarial, vigencia documental ni mediciones certificadas.

## Compilación y pruebas actuales

Desde la raíz con Python 3.12, ejecuta en el directorio de despliegue aislado del proyecto móvil que ya contiene app/ y public/manifest.webmanifest. CHROMIUM debe apuntar al navegador. Las pruebas usan Playwright con WebKit y Chrome. Los ZIP originales permanecen fuera del despliegue.

    py -B pilot/parks.py RUTA_ZIP_DATOS_REALES
    py -B pilot/work_build.py DESTINO
    py -B pilot/test_archive.py --live
    py -B pilot/test_routes.py
    py -B pilot/test_real.py CARPETA_CON_AMBOS_ZIP --live
    py -B pilot/test_scan.py --live
    py -B pilot/test_ar.py live

test_scan.py captura el QR de la vista de escritorio, lo guarda en outputs/QR-Costanera.png y lo decodifica antes de abrir el visor. test_ar.py usa una cámara simulada. make_costanera.py reconstruye el USDZ con Node.js y usd-core 26.11. El archivo se distribuye junto al visor.

## Piloto anterior · Solo para referencia

El flujo de ensayo con el actor ficticio y los códigos de vinculación está archivado. Las indicaciones siguientes corresponden exclusivamente a una copia de ese entorno. No ejecutes build.py sobre la versión de trabajo actual.

En Windows, abre SentryPilot.exe → Planos QR → Vincular teléfono. Escanea desde la cámara del móvil y confirma en Windows únicamente si coinciden los ocho caracteres. Cada invitación dura 15 minutos y admite una solicitud. Si expira, cierra y vuelve a abrir el diálogo. La cuenta de prueba dura siete días. Cuenta → Revocar desconecta el dispositivo actual.

La interfaz móvil es web. En /obra se sirve el espacio compartido. /app/ conserva la muestra aislada. El ejecutable local SentryDesktop sigue usando loopback.

## Datos

Los equipos del piloto comparten el actor ficticio luz y una biblioteca de entrenamiento multisitio. Los permisos de las obras del ZIP no se importan. No cargar datos reales. El archivo de planos es independiente de las vistas Norte y Torre A. La lectura de foto decodifica el QR en el cliente. El servidor coteja el contenido con la huella del QR y registra el acuse por copia sin levantar la pausa. Los SVG proceden de los DXF con trazo adaptado para pantalla. No usar para medir. Ruido muestra el conteo y las últimas doce muestras por obra, y el inventario de estaciones del Ajuntament de Barcelona por separado.

## Reconstrucción

Desde la raíz, en un destino de prueba separado con app/ generado por phone/package_mobile.py y enlazado al proyecto sentry-obra-movil, usa Python 3.12 y ezdxf 1.4.5.

    py -B pilot/corpus.py RUTA_ZIP DESTINO
    py -B pilot/build.py DESTINO

El backend requiere BLOB_READ_WRITE_TOKEN de un almacén privado y SENTRY_PILOT_CODES con huellas SHA-256 separadas por comas de códigos aleatorios de un uso. No guardarlos en Git. El origen autorizado es fijo. Nunca copiar una base de obra al destino. El estado SQLite comprimido se actualiza con control de versión ETag. El ejecutable opcional SentryPilot se compila con la configuración WebView2 x64 de companion y usa un perfil independiente.

Las pruebas en vivo escriben en el piloto. Con Playwright y CHROMIUM configurados, check_live.py consume dos códigos nuevos en TEST_CODES separados por coma y test_link.py uno en TEST_CODE. Este último sustituye la invitación abierta. No correr durante una demostración. Las pruebas de navegador no validan hardware.
