# Posición del muro · prueba local

Base 69496e8. Compilar según docs/FIELD-INTEGRATION.md con SENTRY_FIELD_TESTS=ON.
Desde field, definir SENTRY_BIN con ruta absoluta al ejecutable y usar una
base nueva de prueba. En dos terminales en la misma carpeta:

```sh
python server.py ana 8101 wall.sqlite3
python server.py luz 8102 wall.sqlite3
```

Abrir http://127.0.0.1:8101/ → Posición del muro M-01 → Comparar muro de prueba.
Girar la vista o elegir planta. La línea verde discontinua es la referencia y
el naranja la observación. El corte ampliado de abajo muestra el sentido de la
corrección geométrica desde la referencia hacia lo observado. Enviar a revisión
y consultar http://127.0.0.1:8102/ como encargado. Son puertos de operador local
sin autenticación, nunca exponerlos a Internet.

## Contrato wall-offset/1

El navegador selecciona solo un caso. El servidor controla escenario, alcance,
estado de aprobación, escala, incertidumbre y tolerancia. El elemento de prueba
es independiente de la geometría DXF: EL-01, pasillo M-01, R4, norte de demo-a.
No se deducen paredes de líneas 2D. Las cuatro esquinas de la cara vertical
están registradas de antemano en ejes locales este, norte y arriba. Se aplica
mm_per_unit antes de comprobar cuatro controles independientes. Se calcula
la distancia firmada de cada vértice a la cara por producto escalar con la
normal unitaria (B−A) × vertical. El giro es el ángulo de la base hacia esa
normal. La cámara nunca define el signo. No se estiman deformaciones interiores.

Límites sintéticos exclusivos de la prueba: cobertura mínima 95 %, error máximo
de control 3 mm, incertidumbre más residual hasta 5 mm, correspondencia de
extremos a 10 mm. Solo si el máximo absoluto menos la incertidumbre supera el
margen configurado de 20 mm se habilita revisión. El centro no oculta un giro.
El intervalo que toca el límite se marca incierto. Sin referencias válidas se
devuelve measurement nulo. Ninguna salida autoriza trabajos. El envío vuelve
a calcular y asocia la muestra al aviso persistente. No se escriben avances.

## Cámara web y siguiente conexión

Permiso al pulsar, cámara trasera preferida, sin audio, o selección local JPG,
PNG o WebP. En dispositivos físicos se necesita contexto seguro y permiso.
Las imágenes se descartan al cerrar o salir y no se envían. Los píxeles de
la vista, texturas y una foto aislada nunca son entradas métricas.

Para una conexión futura, el servidor autenticado debe resolver la secuencia
autorizada original por empresa, obra, revisión y elemento, verificar permisos,
fecha y procedencia, retener originales separados y descartar datos revocados.
El adaptador opcional LingBot-Map de feature/reconstruction solo inicia un
trabajo aislado. Su resultado no métrico requiere escala, registro independiente,
límites aprobados por obra, cobertura y validación frente a distancias medidas.
No se instaló ni ejecutó inferencia. No hay AR ni supuesto de LiDAR.

## Pruebas

Ejecutar python -m unittest test_wall -v y python wall_check.py (Playwright,
CHROMIUM opcional). Chromium 143 emulado a 375 y 412 px: permiso denegado,
vídeo simulado con canvas, carga local, imagen sin medición, giro, bloqueo por
calidad, envío interno y ausencia de transferencia de imágenes. Pendiente en
Safari y Chrome de iPhone y Chrome de Android físicos: permiso, cámara trasera,
orientación, descarte, precisión y comparación calibrada con controles reales.
