# SENTRY · Estudio en línea

[Presentación](https://sentry-estudio-obra.vercel.app/presentar) · [Estudio](https://sentry-estudio-obra.vercel.app/obra) · [Maqueta](https://sentry-estudio-obra.vercel.app/obra?panel=qr) · [Fuentes](https://sentry-estudio-obra.vercel.app/fuentes.txt)

La Gran Torre Santiago se presenta como una reconstrucción aproximada con hitos históricos. La obra compartida Norte usa exclusivamente datos ficticios. Guarda en el piloto solo datos de ensayo. Las fotos, los planos privados y los datos de usuarios reales quedan fuera de este piloto.

## Probar desde dos equipos

1. En el perfil de Windows que preparó el despliegue, abre `SentryInternet.exe`. Entra en **Ver en móvil → Generar QR**. En el teléfono, escanea con la cámara una sola vez. También puedes abrir el Estudio, tocar **RA** y escribir los 12 caracteres de **Conectar sin cámara**.
2. Compara las seis cifras que muestra el teléfono con las de la ventana de Windows. **Solo 3D** da acceso de lectura hasta el cierre o vencimiento. **Inspección** habilita los registros de Norte. **Mi equipo** concede permisos de encargado. Reserva este último para tu propio equipo. Las sesiones de trabajo duran ocho horas, incluso tras cerrar el QR. Puedes revocarlas en **Cuenta**.
3. En Windows activa **Mostrar mis cambios 3D en vivo**. En el teléfono toca **Seguir edición del PC** si ya habías entrado. Prueba la variante B con altura de 239 m y vidrio bronce. Después prueba 275 m y plata. La última variante compartida se recupera desde **Ver en móvil**. El proyecto A/B completo se exporta en el equipo que lo edita.
4. Para revisar una alerta, abre **Obra compartida → EL-01 → Abrir R3** en Norte con la base inicial R4. El acuse mantiene la pausa. Solo el encargado puede registrar la decisión, con la revisión vigente y un motivo. Es una pausa de confirmación de software.
5. En **Materiales**, inspección recibe un lote, comprueba PANEL-R2 e indica una referencia de evidencia ficticia. El encargado lo libera o retiene. Inspección registra unidades instaladas y zona. En **Presupuesto**, el encargado puede guardar una estimación contra un DXF pendiente de aprobación. **Avance** conserva cortes declarados y **Chat** comparte el canal de la obra.

## Acceso del piloto

En el PC de origen, abre **Cuenta** y elige **Habilitar cuenta** para un equipo vinculado como inspección o encargado. En el navegador de ese equipo abre **Cuenta → Crear llave de acceso**. Tras cerrar sesión, elige **Entrar con llave de acceso** en el mismo navegador. La cuenta es ficticia y usa un identificador aleatorio. El servidor conserva la clave pública. Caduca en 30 días. **Revocar cuenta** bloquea el reingreso e invalida las sesiones asociadas. La pérdida de las cookies exige volver a vincular el dispositivo. El acceso con llave se ofrece en navegadores compatibles, fuera del WebView nativo.

## Aceptación física

- **iPhone**. Tomás confirmó en su equipo la recepción de las ediciones de Windows. También informó que la posición, la orientación y la escala se mantuvieron al retirar el QR y volver. Es un ensayo cualitativo. Para repetirlo abre Safari → RA → Colocar en mi espacio. Elige una mesa iluminada y coloca la base junto a una marca. Aparta por completo el QR, camina alrededor y regresa. Registra si la base permanece en la marca, con la misma orientación y escala, o si exige volver a colocarla. La maqueta USDZ de [Quick Look](https://developer.apple.com/augmented-reality/quick-look/) es fija. La edición en vivo se sigue en el visor 3D.
- **Android**. En Chrome y después en el cliente Expo, prueba el vínculo, los dos cambios de altura y vidrio, giro, regreso desde segundo plano, revocación y una pérdida de red. El enlace de Chrome abre [Scene Viewer](https://developers.google.com/ar/develop/scene-viewer) en equipos compatibles. Si el dispositivo carece de RA, se ofrece el visor 3D. El GLB se validó y renderizó en Chrome. Falta comprobar la colocación en un Android físico.
- En ambos teléfonos anota modelo, versión, cliente y resultado. Comprueba si deja de verse el estado compartido al cerrar el acceso. La maqueta carece de calibración o validez topográfica.

## Clientes y límites

Windows x64 usa WebView2 y una activación de piloto protegida por DPAPI en el perfil que preparó el servicio. Copiar el ejecutable abre el archivo público. El cliente Expo usa [react-native-webview](https://docs.expo.dev/versions/latest/sdk/webview/) y la misma aplicación HTTPS. En el navegador se puede añadir a inicio. Las sesiones de la app y del navegador pueden estar separadas.

La API `POST /api/v2` determina dispositivo, rol, empresa, obra y recursos en el servidor. La dirección compartida permite pedir acceso y caduca en una hora. La solicitud necesita la aprobación del emisor en tres minutos. La cookie de sesión se renueva desde Cuenta. Los roles corresponden a perfiles de prueba predefinidos. La autenticación corporativa, el alta de empresas reales, la recuperación de claves de producción y el acceso de clientes reales siguen pendientes.

Cada cambio del piloto persiste como una instantánea SQLite comprimida en un objeto privado de Vercel Blob, con condición de escritura por ETag. El Estudio usa revisión de escena para detectar ediciones concurrentes y consultas periódicas HTTPS. Capacidad de 2,5 MB comprimidos para el piloto. La edición 3D transmite los parámetros de la variante activa, sin exportar planos, coordenadas ni archivos locales. Solo **Registrar propuesta DXF** en la obra ficticia sube un DXF al servicio. Los otros visores de archivos funcionan localmente.

## Preparar un clon limpio

Desde la raíz del repositorio con Python 3.12, usa un entorno virtual para instalar las dependencias. La compilación pública usa los recursos de [assets](assets/), [el código del Estudio](../suite/) y [la geometría de Santiago](../modelado/FUENTES.md). Los modelos empaquetados incluyen la atribución de los datos utilizados.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r pilot/internet/requirements-build.txt
python -B pilot/internet/test_service.py
python -B pilot/internet/build.py --public-only
python -B pilot/internet/kit.py
```

Abre `build/outputs/SENTRY-Presentacion/INICIO.html`. El ZIP y su suma de verificación se generan en `build/outputs`. Las capturas de [evidencia](evidencia/) corresponden al piloto de prueba. Los archivos del editor y los hitos funcionan localmente. El QR abre el servicio HTTPS existente.

## Clientes

Con CMake, MSVC x64 y el SDK de WebView2 instalados, define `WEBVIEW2_NATIVE` como la ruta de `build/native` del SDK.

```powershell
cmake -S companion -B build/companion -A x64 -DSENTRY_LOCAL_DESKTOP=ON "-DWEBVIEW2_NATIVE=$env:WEBVIEW2_NATIVE"
cmake --build build/companion --config Release --target SentryInternet
python -B pilot/internet/kit.py
```

El kit incluye el cliente Windows cuando existe `build/companion/Release/SentryInternet.exe`. La cuenta de operador permanece en el perfil local que preparó el piloto. El cliente [Expo](mobile/) usa Node y npm. Su exportación produce los recursos de la aplicación. La firma y la ejecución en teléfonos físicos son verificaciones separadas.

```powershell
Push-Location pilot/internet/mobile
npm ci --ignore-scripts
npm run bundle
Pop-Location
```

## Pruebas de navegador

Con Playwright, OpenCV, WebKit y Chrome instalados, apunta `CHROMIUM` al ejecutable de Chrome. Tras compilar con `--public-only`, ejecuta `python -B pilot/internet/test_present.py` y `python -B pilot/internet/test_keys.py --local`. La segunda prueba usa un autenticador virtual y una base en memoria. `test_public.py` comprueba la versión publicada. `test_ar.py` compara los modelos publicados y locales y renderiza el GLB con Three.js 0.160.1 en `build/test-glb/node_modules`.

## Paquete de servidor

En el perfil de Windows autorizado, `python -B pilot/internet/build.py` prepara la aplicación y la API en `build/estudio-online`. El comando crea o reutiliza claves locales protegidas por DPAPI. La carpeta de salida queda excluida de Git. El servidor requiere almacenamiento privado y `BLOB_READ_WRITE_TOKEN` configurado en el entorno de alojamiento. Conserva esos datos fuera de Git. El comando de compilación no publica cambios ni copia los identificadores de enlace de Vercel.

Los clientes y la verificación de origen están configurados para el dominio del piloto. Antes de preparar otro entorno, revisa las referencias de dominio en los clientes, las pruebas y el servidor, y aísla su almacén. La opción `--qa` habilita el ensayo aislado durante seis horas. En un despliegue de ensayo autorizado ejecuta `test_keys.py`, `test_live.py` y `test_work.py` en ese orden. La entrega normal se genera sin esa opción.
