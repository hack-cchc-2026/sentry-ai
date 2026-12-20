# SENTRY · Costanera Center en iPhone

1. Abre `SentryCostaneraQR.exe` en el PC Windows x64 en la misma Wi-Fi que el iPhone. Deja esa ventana abierta.
2. Escanea una vez con Cámara, abre en Safari y toca **Colocar en mi espacio**. En [AR Quick Look de Apple](https://developer.apple.com/augmented-reality/quick-look/) elige RA si aparece el selector. Apunta a una mesa iluminada y mueve el teléfono lentamente.
3. Prueba el seguimiento sacando el QR por completo del encuadre. Camina alrededor de la mesa y vuelve a la posición inicial. Comprueba posición, orientación y tamaño respecto a un objeto quieto. Si solicita reubicar, registra esa pérdida de seguimiento.
4. Pulsa Esc en el PC para detener el servicio. La aplicación no modifica el firewall, no se instala y no publica en Internet. Para volver a probar con la misma IP, abre el ejecutable de nuevo.

Si el router aísla los dispositivos, puedes abrir directamente `Costanera.usdz` desde Archivos en un iPhone compatible. El QR apunta a la interfaz Wi-Fi seleccionada al compilar. Si cambia la IP o se ocupa el puerto, regenera el ejecutable y el QR juntos. El servidor solo acepta solicitudes desde la misma subred /24 y sirve por HTTP la página, la portada y el USDZ. Muestra si otro equipo de la red solicitó el modelo. Eso no confirma la colocación física.

## Qué representa

La propuesta inicial de 300 m se exporta a 1:1400 (21,4 cm). Se conserva la escala central hasta los 250 m de radio. El diámetro total de la base es de 69,9 cm. Se comprime el anillo urbano exterior y se ajustan las alturas del relieve para que la cordillera se vea alrededor de la ciudad. La vegetación se simplifica. Las cuatro fachadas incorporan reflejos precalculados del visor y materiales de Quick Look. El iPhone no ejecuta los shaders de escritorio. El modelo es aproximado y no sirve para tomar medidas de obra.

Las imágenes de portada, detalle y reverso se renderizan desde los datos empaquetados del USDZ. No son fotos de una prueba en un teléfono. Consulta FUENTES.md para los créditos de OpenStreetMap y Terrain Tiles. Esta versión no reemplaza la presentación ni el antiguo recurso de la torre aislada.

## Regeneración para desarrollo

Desde la raíz del repositorio con Python 3.12, usd-core 26.11, NumPy, OpenCV, qrcode, Pillow, Playwright y la variable CHROMIUM apuntando a Chrome. La compilación local del visor del QR usa el compilador de .NET Framework en Windows. Mantén la carpeta temporal separada del directorio de entrega.

```powershell
$ip = (Get-NetIPAddress -InterfaceAlias WiFi -AddressFamily IPv4 -AddressState Preferred | Where-Object PrefixLength -eq 24).IPAddress
python -B pilot/modelado/ar/build_ar.py build/maqueta
python -B pilot/modelado/ar/preview_ar.py build/maqueta
python -B pilot/modelado/ar/make_qr.py build/maqueta $ip build/entrega
Copy-Item -LiteralPath build/maqueta/Costanera.usdz,build/maqueta/Conjunto.jpg,build/maqueta/Detalle.jpg,build/maqueta/Reverso.jpg,pilot/modelado/FUENTES.md,pilot/modelado/santiago.json -Destination build/entrega
```

Con el ejecutable abierto, corre `python -B pilot/modelado/ar/test_wifi.py build/entrega build/maqueta`. Verifica QR, integridad, enlace AR, página WebKit, MIME, rangos HTTP y rutas permitidas. El ensayo de seguimiento en iPhone queda separado.
