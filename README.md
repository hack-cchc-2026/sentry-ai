# SENTRY-AI

Repositorio del equipo **SENTRY-AI** en el Hack 2026 CChC (18 al 20 de diciembre de 2026).

**Track:** Agentes para la cadena de valor

## Control de obra

[Presentación del MVP](https://sentry-estudio-obra.vercel.app/presentar) · [Estudio en línea](https://sentry-estudio-obra.vercel.app/obra) · [Compilar y probar](pilot/internet/README.md) · [Guion de presentación](pilot/internet/PRESENTACION.md)

La versión integrada está en [pilot/internet](pilot/internet/). El editor muestra una reconstrucción aproximada del Costanera Center y permite compartir cambios en 3D desde Windows. El QR público abre una maqueta fija en realidad aumentada. La obra Norte es un entorno separado con datos ficticios para probar las revisiones y el inventario.

Para preparar la presentación sin credenciales, usa Python 3.12 desde la raíz del proyecto.

```powershell
python -m pip install -r pilot/internet/requirements-build.txt
python -B pilot/internet/build.py --public-only
python -B pilot/internet/kit.py
```

Abre `build/outputs/SENTRY-Presentacion/INICIO.html` para mostrar el editor y los cinco hitos sin conexión. El QR requiere Internet en el teléfono.

## Revisión de planos

**¿La cuadrilla abrió el plano vigente?** SENTRY compara la revisión del QR con la aprobada para la obra. Si difieren, pausa la confirmación digital, conserva el aviso y pide una decisión al encargado.

[Inicio de obra](https://sentry-inicio-obra.vercel.app/) · [Probar R3 en Torre A](https://sentry-ai-obra.vercel.app/?plan=torre-a&rev=R3) · [Windows x64](companion/WINDOWS-TEST.md) · [Arquitectura](docs/ARCHITECTURE.md)

![Portal local de SENTRY con revisión R4 de Norte, accesos a planos, presupuesto, predio y chat](docs/assets/portal.png)

*Portal del paquete local en Chrome. El encabezado consulta la API de la obra ficticia Norte. Las vistas públicas funcionan por separado con ejemplos estáticos.*

## Del DXF a la decisión

| Oficina técnica | Terreno | Encargado |
| --- | --- | --- |
| Registrar una propuesta DXF → revisar origen, geometría y huella → confirmar la publicación | Abrir un QR → comparar con el plano vigente → consultar el aviso | Acusar recibo → revisar respaldo → registrar motivo y decisión con hora UTC |

![Propuesta EL-01 R5 en milímetros con trazado DXF, huella y confirmación de sustitución de R4](docs/assets/dxf.png)

*Publicación local. El servidor comprueba el rol, la revisión anterior y la huella del archivo original. Admite DXF ASCII 2D de líneas, en mm o m, con un máximo de 500 líneas y 100 000 bytes. DWG queda fuera de este flujo.*

![Aviso de revisión en Norte, con R3 en uso, R4 aprobada y aviso registrado en UTC](docs/assets/pause.png)

*Caso inicial de Norte. Las aperturas repetidas de R3 producen una sola pausa EL-01/R3/R4. El acuse mantiene el bloqueo. La hora del aviso y la fecha de la evidencia tienen significados distintos. La confirmación digital no autoriza trabajos físicos.*

### Reproducirlo en Windows

1. En el paquete local, abre `companion\SentryDesktop.exe`. Requiere Windows x64 y WebView2 Runtime. La ventana inicia Python incluido y una base temporal en 127.0.0.1. Cerrar la ventana termina la sesión.
2. Entra en **Planos y revisión**. Abre [el QR R3 de prueba](http://127.0.0.1:8197/?plan=EL-01&rev=R3) en Chrome. En ambos clientes comprueba R4 y la pausa. En otra consola, desde el paquete, ejecuta `.\companion\SentryCompanion.exe --local-test`.
3. Pulsa **Volver sin resolver** y **Acusar recibo**. Repite la lectura de consola. La pausa sigue activa. Abre **Revisar EL-01/R3/R4**, escribe el motivo y registra la revisión.
4. Abre [la vista móvil local](http://127.0.0.1:8197/mobile). Para ensayar publicación, registra un DXF nuevo como R5 en **Planos → Planos de AutoCAD**. Revisa el dibujo y marca la confirmación. Publicar produce el nuevo caso R4/R5. El caso de casa de [presupuesto](field/CAMBIOS.md) usa su propia base.

La demo pública de Torre A empieza con R3 obsoleta y R4 vigente. Su botón **Abrir plano vigente R4** cambia la vista del ejemplo. Los acuses, el historial y las pruebas de permisos se ejecutan en el servidor local.

## Tres vistas sobre una misma sesión

| Cliente | Entrada | Alcance comprobado |
| --- | --- | --- |
| Windows | [C++ Win32 y WebView2](companion/desktop.cpp) | Inicio del proceso local, portal, escena 3D y actualización del aviso. [Consola WinHTTP](companion/main.cpp) de solo lectura |
| Web | [Portal](previews/sentry-frontend/index.html) y [obra](field/index.html) | DXF, revisión humana, hallazgos, presupuesto y consulta de fuentes |
| Móvil | [Expo web](phone/Connected.js) en `/mobile` | Lectura, apertura de R3, sincronización de R5 y guía de nivelación. [Expo Go](phone/README.md) conserva la muestra autónoma |

| Ruta de datos | Responsabilidad |
| --- | --- |
| Clientes → [API Python](field/server.py) | Origen local, JSON limitado, identidad de prueba fijada en servidor y operaciones por recurso |
| API → [sesión](field/workspace.py) → [obra](field/field.py) | Empresa, obra, rol, pertenencia al canal y control de revisión |
| Obra → [SQLite](field/core_link.py) ↔ [núcleo C++](src/main.cpp) | Revisiones, originales, decisiones y movimientos con transacciones |
| Observación fechada → [pronóstico](progress/progress.hpp) | Verifica revisión, evidencia y fechas. Retiene la proyección ante datos insuficientes |

[Ver captura de la vista móvil conectada con un aviso de R3 y la guía de barrido a mano](docs/assets/mobile.png)

El contrato local [v1](docs/HTTP-CONTRACT.md) incluye renovación y revocación ficticias. Cada arranque de escritorio crea una sesión desechable. La fase privada requiere identidad central, inicio en navegador, inscripción revocable con clave por instalación, recuperación auditada y distribución verificable. La evaluación futura de Themida queda fuera del desarrollo y de las decisiones de acceso.

## Predio, escena y terreno

![Escena de ejemplo con cubierta, vecino, muro, piscina y árbol en planta local, con controles de órbita y variantes](docs/assets/scene.png)

*Predio → referencia CIP y plano → escena A/B → sol y sombra → inspección. El visor utiliza volúmenes declarados en metros, terreno plano y norte verdadero introducido por el usuario. La sombra y el muestreo de fachadas son orientativos.*

| Módulo | Qué puede probarse |
| --- | --- |
| [Predio y CIP](previews/sentry-frontend/predio/index.html) | Parámetros transcritos, referencias y capas ficticias. La comparación queda asociada a una versión local |
| [Escena y sol](previews/sentry-frontend/predio/viewer.js) | Selección, edición, copia A/B, deshacer, planta, órbita y sombras. [Three.js 0.160.1](previews/sentry-frontend/predio/vendor/three-LICENSE.txt) y [SunCalc 1.9.0](previews/sentry-frontend/predio/vendor/suncalc-LICENSE.txt) incluidos. La [serie PVGIS](previews/sentry-frontend/predio/solar-study.js) se importa por separado |
| [Muros](field/WALL.md) y [suelo](docs/PILOTO-MEDICION.md) | Desplazamiento firmado y plano robusto con puntos sintéticos. Pendientes y cota requieren referencias verificadas |
| [Ruido](previews/sentry-frontend/ruido/INTEGRACION.md) | CSV ambiental por punto, LAeq ponderado por energía y duración. Sin equipos conectados |
| [Chat](previews/sentry-frontend/chat/index.html) | En el portal local, escribe `@SENTRY plano vigente` en el canal planos. La respuesta cita la revisión accesible |
| [Materiales](field/materials.py) | Piloto de backend separado de la presentación. Recepción, retención, inspección, liberación manual, uso por zona y correcciones auditadas |
| [Avance](docs/PROGRESS-WORKFLOW.md) | Reglas C++ sobre observaciones fechadas. El recorrido visual público usa un corte ficticio |

## Ejecutar desde las fuentes

Usa Python 3.12, Node con npm y Chrome o Chromium. Desde la raíz, con un entorno virtual activo, prepara la exportación móvil y el portal local. El servidor usa el SQL sintético del repositorio. Mantén la consola abierta y pulsa Enter para cerrar.

```powershell
python -m pip install ezdxf==1.4.5 playwright
Push-Location phone
npm ci --ignore-scripts
npx expo export --platform web
Pop-Location
python -B companion/desktop.py
```

Abre [el portal local](http://127.0.0.1:8197/desktop). El EXE y el servidor manual comparten el puerto 8197. Usa una instancia a la vez. Para conservar datos sintéticos entre procesos del servidor de campo, pasa una ruta SQLite explícita a [server.py](field/README.md).

### Núcleo y regresiones

Requisitos adicionales para el núcleo independiente y las pruebas de campo con bases nuevas: CMake, C++23, SQLite 3.37+ con cabeceras y biblioteca, y Bash. En Windows usa la consola de desarrollo x64. Si falta SQLite indica sus rutas como en [la guía de compilación](docs/PROGRESS-WORKFLOW.md).

```powershell
cmake -S . -B build -A x64 -DSENTRY_FIELD_TESTS=ON -DBASH_PROGRAM="C:/Program Files/Git/bin/bash.exe"
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
$env:SENTRY_BIN = (Resolve-Path build/Release/sentry.exe).Path
$env:CHROMIUM = "C:\Program Files\Google\Chrome\Application\chrome.exe"
Push-Location field
python -B fixture.py
python -B drawing_check.py
python -B pause_check.py
python -B budget_check.py
Pop-Location
Push-Location previews/sentry-frontend/ruido
node test-core.cjs
python -B test-browser.py
Pop-Location
python -B previews/sentry-frontend/predio/test-cip.py
```

Si Chrome está fuera de PATH, asigna a `CHROMIUM` la ruta completa del ejecutable. [Compilar y empaquetar Windows](companion/README.md) · [Prueba aislada del paquete](companion/WINDOWS-TEST.md) · [Flujo del núcleo en Linux](docs/LOCAL-WORKFLOW.md).

## Evidencia del corte local

Windows x64, MSVC 19.51, Chrome 159 y Python 3.12. La ejecución local pasó cuatro suites CTest, incluidas 37 pruebas Python. El cliente WinHTTP realizó tres lecturas correctas y seis rechazos simulados. Chrome y el EXE verificaron el mismo estado antes y después del acuse. El reinicio del servidor conservó decisiones al reabrir la misma base temporal. La prueba de revocación retiró los datos visibles del plano.

Las capturas de este documento corresponden al producto local con datos ficticios. Quedan pendientes el ensayo con iPhone y Android físicos, la comparación metrológica independiente, instrumentos conectados, identidad operativa, actualizaciones firmadas y despliegue privado. El prototipo no certifica la obra.
