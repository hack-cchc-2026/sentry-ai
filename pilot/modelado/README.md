# SENTRY · Modelado 3D

El editor reconstruye la Gran Torre Santiago en su entorno a partir de una malla propia. El edificio de referencia y el archivo de hitos de Avance permanecen intactos. La envolvente es aproximada. El resultado es un estudio de forma y no acredita medidas de obra, número de pisos, viabilidad estructural ni porcentaje ejecutado.

## Uso

1. Abre `modelado.html` en Chrome o Edge o ejecuta `SentryModeler.exe` con WebView2 en Windows x64. Cada aplicación contiene el editor completo. No necesita un servidor.
2. Cambia a **B** para conservar A. Arrastra el rombo de altura o uno de los seis deslizadores. Los campos numéricos aceptan valores exactos dentro del intervalo de cada control. Un gesto se deshace en un solo paso.
3. En **Conjunto** se ve la torre junto al centro comercial y el Mapocho. **Base** y **Corona** acercan esos detalles. **Aislar** oculta la ciudad para estudiar la forma en proyección paralela. Gira arrastrando el modelo, acerca con la rueda o dos dedos y desplaza con Mayús y arrastre. En Alzado o Planta basta arrastrar para desplazar. Usa Encuadrar para recuperar el modelo.
4. **Referencia** superpone el contorno original en dorado. **Copiar a B** reemplaza B con A y se puede deshacer. **Restablecer** afecta solo a la propuesta activa. También funcionan Ctrl+Z y Ctrl+Y.
5. **Exportar → Proyecto editable** guarda las dos propuestas en un JSON local. Vuelve a abrirlo con **Abrir**. Guarda antes de salir o recargar. No hay sincronización automática. Los archivos de más de 32 KiB, de otro esquema o con valores inválidos se rechazan sin reemplazar la propuesta.
6. **Modelo 3D** guarda la propuesta activa en GLB, con geometría en metros y materiales básicos. El GLB incluye la torre y sus accesos. El entorno urbano, los reflejos, la cuadrícula y el contorno comparativo solo se ven en el visor y en la imagen PNG. **Imagen de la vista** guarda un PNG. Si el navegador integrado limita las descargas, usa la copia HTML.

## Modelo y límites

El formato `sentry-tower-1` describe el edificio de referencia, la alternativa activa y los parámetros de A y B. Está separado del formato de predios `sentry-scene-1`. El origen es el centro de la base y el eje Y apunta arriba. El ancho y fondo corresponden a la envolvente en la base. La corona se mide desde su arranque hasta la altura total. El ensanche superior es un porcentaje respecto de la sección inicial correspondiente. La torsión es la rotación acumulada de la base a la punta. La variación es proporcional a la cota de origen. La forma no modifica el USDZ de la presentación ni los registros históricos.

La cámara en perspectiva usa un mapa cúbico generado a 126 m a partir de la escena local. El ángulo del vidrio y del observador determinan qué parte del entorno se refleja. La captura del entorno es fija. Las sombras de WebGL 2 se recalculan al editar la envolvente. Las propuestas mantienen la ciudad en su lugar y pueden intersectarla al ensancharse. La forma inicial queda documentada en [fuentes y límites](FUENTES.md).

Se reutilizan las constantes y la paleta de `../costanera.js` y Three.js 0.160.1, distribuido en el repositorio con su licencia MIT. El empaquetador incluye la licencia en ambos archivos. La vista WebGL usa geometría triangulada y sombreado procedural. Si el contexto falta o se pierde, el editor mantiene una proyección por software simplificada de la torre sin ciudad ni reflejos. El cliente C++ responde desde su recurso integrado sin servicio HTTP, almacenamiento de credenciales ni puente nativo para JavaScript.

## Compilación y pruebas

Desde la raíz de esta rama, con Python 3, Playwright, Chrome, WebKit y para el EXE el SDK de WebView2 y MSVC disponibles localmente.

```powershell
py -B pilot/modelado/package.py build/modelado.html
py -B pilot/modelado/test_modelado.py build/modelado.html build/pruebas
cmake -S companion -B build/modelado-win -A x64 -DSENTRY_LOCAL_DESKTOP=ON -DSENTRY_MODELER=ON "-DWEBVIEW2_NATIVE=$env:WEBVIEW2_NATIVE"
cmake --build build/modelado-win --config Release --target SentryModeler
```

La prueba de navegador lee la ruta de Chrome de `CHROMIUM`. También comprueba los cuatro encuadres del entorno en escritorio y en una ventana móvil de WebKit. Comprueba fotogramas durante el arrastre, las seis medidas, materiales, vistas, deshacer y rehacer, el archivo A/B, la estructura binaria y cotas del GLB, PNG, entradas inválidas y ausencia de solicitudes HTTP. La prueba visual en Windows requiere abrir el ejecutable y mover el rombo en la propia ventana.
