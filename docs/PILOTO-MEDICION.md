# Medición a pulso en obra

## Qué medir

| Pregunta | Dato mínimo | Resultado admisible |
|---|---|---|
| ¿Hacia dónde cae el piso? | Varios barridos con gravedad validada, pose, ejes registrados y escala | Pendientes X e Y, dirección de caída, cobertura y dispersión |
| ¿A qué altura está? | Lo anterior y una cota de referencia independiente en el mismo marco | Diferencia vertical respecto a la cota |
| ¿Dónde está en coordenadas absolutas? | Control topográfico, transformación validada y sistema horizontal y vertical definidos | Coordenadas con su incertidumbre, fuera del piloto actual |

La inclinación del teléfono describe el equipo. El cálculo del suelo utiliza puntos de la superficie. En el marco local de obra, +X apunta a la derecha del plano, +Y al fondo y +Z hacia arriba. Para un ajuste en metros `z = ax + by + c`, las pendientes porcentuales son `100a` y `100b`. La caída sigue `(-a, -b)`. Su ángulo crece en sentido horario desde +Y. Con a positivo se desciende hacia la izquierda. La altura en el origen se informa como `c − referencia` solo con una cota conocida.

## Captura por plataforma

- **iPhone nativo.** Preguntar a ARKit por la capacidad de profundidad en la configuración activa. Si está disponible, registrar distancia, confianza, intrínsecos y transformación de cámara de la misma captura. Validar la orientación gravitatoria y el control de escala de cada sesión. [ARKit sceneDepth](https://developer.apple.com/documentation/arkit/arframe/scenedepth)
- **Android nativo.** Consultar compatibilidad de Depth en el equipo. Raw Depth aporta información de confianza y puede tener huecos. Descartar puntos sin soporte y evitar contar una reproyección de la misma captura como observación independiente. [ARCore Raw Depth](https://developers.google.com/ar/develop/c/depth/raw-depth)
- **Web y Expo Go.** La cámara permite encuadrar donde el dispositivo y el permiso lo admiten. La disponibilidad de profundidad WebXR es limitada. La pantalla conectada actual guía al operador y procesa muestras ficticias. El cliente de prueba de Windows bloquea la cámara. [WebXR Depth](https://developer.mozilla.org/en-US/docs/Web/API/XRDepthInformation)

## Ensayo de menor costo

1. Usar un nivel comprobado y una regla graduada que ya tenga la obra. Marcar puntos fijos, anotar la distancia horizontal entre ellos y medir sus cotas desde la misma referencia. Con un nivel láser, medir las distancias verticales desde su plano de luz y respetar el signo. La diferencia de cota entre dos puntos dividida por la distancia horizontal da la pendiente en esa dirección.
2. Con el teléfono en mano, quedarse quieto, orientar los ejes y mantener visible una marca plana de dimensiones conocidas cuando el método dependa de ella. Un apoyo breve en una base independiente verificada es opcional. Mantener libre el teléfono durante el barrido.
3. Barrer despacio desde al menos tres posiciones. Repetir la serie en piso nivelado y en pendientes conocidas opuestas. Añadir luz adversa, oclusión, giro del teléfono, superficies uniformes y un caso próximo a la tolerancia del proyecto. Repetir por modelo y versión del sistema.
4. Separar el control usado para calibrar de los puntos usados para evaluar. Guardar por ensayo el error por eje, error de cota, dispersión entre repeticiones, cobertura, descartes y latencia de captura a pantalla. Comparar contra el instrumento independiente con su incertidumbre documentada.
5. Si falta control o la deriva excede el límite, recalibrar. Si el intervalo de error alcanza la tolerancia acordada, retener la decisión y medir con equipo dedicado. Para replanteo absoluto, recepción contractual o discrepancias relevantes, derivar al profesional responsable.

**Si falta instrumento.** Pedir prestado un nivel comprobado es la primera opción. Un nivel digital permite transcribir lecturas por eje sobre una base conocida. Un láser horizontal y una regla permiten comparar cotas de varios puntos. En Chile, Adtools publicaba $19.900 CLP por dos días con IVA, garantía reembolsable de $50.000 y traslado opcional en RM por $10.000. Confirmar modelo, verificación, precisión y disponibilidad antes de reservar. El soporte del láser es independiente del teléfono. No se ha verificado inventario para una fecha ni se requiere una compra para este ensayo. [Arriendo en Chile](https://adtools.cl/products/nivel-laser-alquiler) · [Ejemplo de nivel digital y unidades, Bosch GIM](https://www.bosch-professional.com/binary/manualsmedia/o387950v21_160992A7M2_202205.pdf)

## Intercambio propuesto para equipos externos

El registro manual y el archivo CSV de nivelación comparten una fila por punto, con fecha UTC, equipo, referencia, marco y precisión declarada. Este contrato es una propuesta para la captura de campo. La función actual [floor.py](../field/floor.py) recibe puntos ya registrados y el endpoint solo admite los casos sintéticos.

```csv
timestamp_utc,source_id,frame_id,reference_id,scan_id,point_id,x_m,y_m,z_m,precision_mm,calibration,quality
2026-12-19T12:00:00Z,nivel-demo,site-xyz,banco-01,S1,P01,0.00,0.00,0.14,2,verificada,manual
```

Exigir identificadores únicos por barrido y punto, magnitudes finitas, trazabilidad del instrumento y fecha de calibración comprobable. Un valor manual permanece etiquetado como tal. Rechazar cambios de unidades, duplicados y marcos incompatibles. Los adaptadores futuros deben declarar fabricante, modelo, firmware, transporte, permisos y formato comprobado. Comparar los resultados contra el instrumento antes de habilitar una fuente conectada.

El [CSV de ruido operativo](../previews/sentry-frontend/ruido/sample.csv) conserva inicio UTC, duración, punto y LAeq en dBA. LAFmax en dBA y LCpeak en dBC son opcionales. El promedio usa energía ponderada por duración dentro de cada punto. Conservar calibración y calidad desconocidas si faltan. Mantener separada la dosimetría laboral. Ningún sonómetro figura como conectado.

## Límite actual

La implementación de referencia selecciona un consenso de puntos, ajusta por mínimos cuadrados y compara inclinación y altura entre barridos. Los parámetros de la muestra y su margen diagnóstico son ficticios. Faltan una captura nativa registrada, control físico, error, repetibilidad y latencia en iPhone y Android. La app no otorga conformidad.
