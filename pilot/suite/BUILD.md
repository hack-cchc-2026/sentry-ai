# Compilar y probar el estudio en Windows

Desde la raíz del repositorio usa el SDK x64 de WebView2 instalado, Visual Studio con C++, CMake, Python 3.12 y qrcode 8.3.1. El directorio de artefactos necesita Costanera-3D/Conjunto.png y Costanera-iPhone/{Conjunto.jpg, Costanera.usdz, santiago.json, FUENTES.md} de la reconstrucción aprobada para esta prueba. El empaquetador verifica el SHA-256 del USDZ y conserva sus atribuciones. Usa la distribución embebida de Python x64 con su licencia. Define las rutas de tus directorios de entrada y de compilación en PowerShell.

```powershell
cmake -S companion -B $Build -A x64 -DSENTRY_LOCAL_DESKTOP=ON "-DWEBVIEW2_NATIVE=$Sdk"
cmake --build $Build --config Release --target SentryEstudio SentryDesktop SentryPilot
python -B pilot/suite/package_studio.py $Package $Assets $PythonRuntime "$Build/Release/SentryEstudio.exe"
python -B pilot/suite/test_session.py
python -B pilot/suite/test_dxf.py $CorpusZip
python -B pilot/suite/test_suite.py $Package $Evidence $CorpusZip
```

Las pruebas usan Node, OpenCV, NumPy y Playwright con WebKit instalado y la variable CHROMIUM apuntando a Chrome. El corpus ZIP debe conservar su archivo .sha256. El último argumento de test_suite.py es opcional. La prueba completa requiere una red privada IPv4 de confianza, abre un acceso temporal para contenido público y una forma de prueba y lo revoca al terminar. Usa procesos de navegador en la misma máquina. Los resultados móviles no validan hardware ni la red de un teléfono físico.

## Interfaz de sesión v1

Cada ventana inicia su propio servidor de lectura en 127.0.0.1 en un puerto asignado por Windows. La respuesta de inicio por la tubería privada contiene solo ese puerto. Al cerrar la ventana termina el servidor.

- GET v1/session responde con la versión del contrato y el estado. El PC recibe la dirección del QR y un indicador de solicitudes. El teléfono recibe únicamente la versión de la escena y su forma activa cuando está compartida.
- POST v1/session solo admite el origen local de la ventana, JSON de hasta 1.024 bytes y una acción de apertura, cierre o cambio de escena.
- La red local se activa por decisión del operador. El lector usa una ruta temporal por sesión, solo en la subred /24 de una dirección privada. Los únicos documentos compartidos son los archivos públicos incluidos en la lista de server.py. Las formas se limitan a variante A/B, seis medidas y un acabado enumerado. Ningún DXF, CSV, texto libre, nombre de archivo o historial se transmite a este servicio.
- El envío de una escena nula detiene la transmisión de cambios. Cerrar el acceso detiene también el servidor de lectura del teléfono. La ruta se renueva al volver a abrir.
- Una solicitud del USDZ indica una descarga iniciada. La aceptación física de Quick Look se hace por separado, como indica README.md.
