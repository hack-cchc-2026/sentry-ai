# SENTRY Windows x64 · 0.3.0 local

La ventana Win32 en [desktop.cpp](desktop.cpp) inicia un Python embebido desde el paquete. Espera una confirmación del proceso propio antes de abrir WebView2 y cierra la entrada del proceso al salir. La consola [main.cpp](main.cpp) conserva `--local-test` en 127.0.0.1:8197 y `--fixture-stdin` para pruebas. Los dos ejecutables tienen funciones distintas.

### Compilar en Windows

Usa Visual Studio con herramientas de C++, Windows SDK, CMake y el SDK Microsoft.Web.WebView2 1.0.4370.26. Define `WEBVIEW2_NATIVE` como la ruta de su directorio `build/native`. Ejecuta desde la raíz del repo con la exportación de [phone](../phone/README.md) en `phone/dist`.

```powershell
cmake -S companion -B build/native -A x64 -DSENTRY_LOCAL_DESKTOP=ON "-DWEBVIEW2_NATIVE=$env:WEBVIEW2_NATIVE"
cmake --build build/native --config Release
```

Para la consola sola omite la opción de escritorio y el SDK. En Linux se puede probar el analizador con stdin. La validación de WinHTTP requiere Windows.

### Empaquetar y probar

Prepara en una carpeta de trabajo el paquete embebible oficial de CPython 3.12.10 x64 extraído en `runtime`. Usa Python 3.12 x64 para instalar las dependencias en una carpeta nueva. Con `package.ps1` se generan un ZIP, una carpeta ejecutable y un instalador .NET Framework por usuario. La distribución es local y sin firma.

```powershell
py -3.12 -m pip install --only-binary=:all: --target build/deps ezdxf==1.4.5
.\companion\package.ps1 -Binaries build/native/Release -Runtime build/runtime -Dependencies build/deps -WebViewLicense "$env:WEBVIEW2_NATIVE/../../LICENSE.txt" -Destination build/review
Push-Location build/review/SENTRY
py -3 -B .\companion\smoke.py
py -3 -B .\companion\browser_check.py
Pop-Location
```

La segunda prueba requiere Playwright y Chrome con `CHROMIUM` definido. Ejecutar con el puerto libre. El paquete se identifica por SHA-256. Compara la huella del instalador con el registro entregado por separado. El instalador comprueba la integridad del ZIP embebido y usa directorios de versión independientes. Su opción `--verify` extrae una copia de prueba en `verify-package` bajo el directorio de trabajo. No instala servicios. Un hash empacado por el mismo emisor no acredita su identidad. El canal de actualizaciones automáticas permanece deshabilitado hasta disponer de manifiestos firmados y control de versión.

## Siguientes etapas, aún sin habilitar

1. Una identidad por emisor y sujeto OIDC, con registros de cliente distintos.
   Web mediante inicio hospedado y sesión de servidor con cookie Secure,
   HttpOnly, SameSite, rotación y protección CSRF. Escritorio mediante navegador
   del sistema, flujo de código con PKCE y callback registrado. Seleccionar SDK
   mantenido del proveedor autorizado. No recoger contraseñas en SENTRY.
   Referencia: https://www.rfc-editor.org/rfc/rfc8252
2. Solo HTTPS con verificación de certificado. API común versionada para obra,
   revisión y referencias opacas de evidencia. Validar emisor, audiencia,
   caducidad y permisos por recurso en cada operación. El servidor determina
   usuario, empresa y permisos. Ningún privilegio por usar Windows. Tokens
   breves y de alcance mínimo. Usar almacén del sistema para persistencia
   autorizada y revocar sesión al cerrar o perder el dispositivo.
3. Inscripción consentida mediante clave no exportable de Windows CNG, TPM
   si está disponible. Usar librería estándar de prueba de posesión.
   Guardar solo clave pública e identificador aleatorio de inscripción,
   nunca HWID. Servidor comprueba vigencia, licencia, dispositivo y versión.
   Recuperación mediante reautenticación, revocación del equipo anterior,
   nueva inscripción y auditoría. Ningún secreto dentro del instalador.
4. Distribución solo tras autorización del titular. Firmar el artefacto final
   con Authenticode y sellado de tiempo, proteger la clave de firma fuera
   del repositorio y validar con SignTool verify /pa /v. Probar revocación,
   actualización y retirada en un Windows de prueba antes de publicar.
   https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool
