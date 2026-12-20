# Integración de campo sobre PR 1 · datos sintéticos

Base de revisión 94bb722d341403b409465cb9ae686975d4ac7181. Se conserva la
implementación de observe, progress y sus recibos. No aplicar encima los
parches originales de campo ni el kernel alternativo.

## Documentos de referencia

- ARCHITECTURE y PROGRESS-WORKFLOW definen la fuente única de vigencia,
  el corte de evidencia y la separación entre cero, ausencia de registros y
  falta de una línea base. No se copian mediciones al publicar.
- LOCAL-WORKFLOW y HTTP-CONTRACT separan el operador local del futuro
  transporte autenticado. Los puertos locales son de pruebas, sin identidad
  verificable. Nunca aceptar un actor como parámetro de navegador.
- BUILDOTS-BENCHMARK y PRODUCT-OPPORTUNITIES orientan la alerta de cambios,
  evidencia explícita y revisión humana. No se infieren cantidades ni ahorros.

## Fuente de vigencia y permisos

EL-01 corresponde a instalaciones. Norte de a es demo-a/torre, sur de a
es demo-a/sur y norte de b es demo-b/torre. El adaptador agrega el sitio sur
sintético. El alias local selecciona un actor provisionado y un permiso de
obra fijo. El rol foreman del núcleo por sí solo no concede publicación.
La aplicación comprueba la pertenencia antes de consultar el estado.
Se conservan separados acuses de revisión y de hallazgo. El núcleo C++
sigue siendo un adaptador de operador con permisos por empresa.

La propuesta DXF está separada de revisions hasta su aprobación. Al confirmar,
una transacción inmediata comprueba huella y versión anterior, sustituye la
única aprobación, añade la alerta y escribe la auditoría. Un fallo revierte
todo. Una revisión nueva sin calendario devuelve progress_baseline_not_found.
La solicitud original de observación puede reproducir su recibo anterior,
pero una observación nueva con revisión obsoleta falla. La vista web usa
consultas cada 2 s y al recuperar visibilidad. El navegador puede suspenderlas
en segundo plano. Si se pierde conexión se retira la vista al fallar la consulta.

## Prueba local

Instalar Python con ezdxf 1.4.5, Playwright y Chromium en un entorno aislado,
además de las dependencias C++ del PR. Desde la raíz:

```sh
cmake -S . -B build -DSENTRY_FIELD_TESTS=ON -DCMAKE_BUILD_TYPE=Debug
cmake --build build -j2
ctest --test-dir build --output-on-failure
export SENTRY_BIN="$PWD/build/sentry"
cd field
python browser_check.py
python drawing_check.py
python fixture.py
python server.py luz 8102
```

En otra terminal desde field usar la misma ruta absoluta SENTRY_BIN y
python server.py ana 8101. Abrir http://127.0.0.1:8101/?plan=EL-01&rev=R4
y dos ventanas en http://127.0.0.1:8102/. Registrar pasillo.dxf como R5,
comparar y marcar la confirmación en una ventana de encargado. Verificar en
las demás el aviso y la vigencia. No exponer estos puertos a la red.
Si Chromium está fuera de Playwright, definir CHROMIUM con su ruta.
Con compiladores multiconfiguración, apuntar SENTRY_BIN al ejecutable del
directorio Debug o Release. Repetir con Release en otro directorio.

No hubo planos externos autorizados en este corte. Sin conexión al sitio
público, envío de notificaciones, archivos de clientes, importación de
calendario, publicación por red ni datos de producción.

## Pausa de revisión y pruebas finales

En una base nueva, abrir como ana el QR local de EL-01 R3. Descartar el
diálogo permite registrar hallazgos y consultar planos. La pausa queda
persistida para la confirmación de EL-01 en la revisión vigente. Luz registra
acuse y luego abre Revisar, documenta el motivo y decide si reanuda esa
operación. El acuse no resuelve la pausa. No existe autorización de trabajos
físicos o de seguridad. Para un hallazgo, solo el encargado puede confirmar
una discrepancia con motivo explícito. Una revisión desconocida o la falta
de evidencia por sí sola no genera una discrepancia confirmada.
No hay fotos vinculadas a las alertas. La interfaz señala esa ausencia.
Las líneas base se consultan por plano y versión, sin inferir avance.

La prueba drawing_check.py retrasa solo la sincronización de lectura de una
sesión para presentar una decisión R4/R5 cuando R6 ya está publicada.
El servidor rechaza la solicitud, conserva la pausa para R6 y admite
registrar un hallazgo. El aviso identifica la ausencia de línea base R6.
La prueba pause_check.py verifica el diálogo con teclado y movimiento
reducido a 320 y 1280 px. La publicación solo está disponible para el
encargado local. Las alertas son internas, sin correo ni mensajería.

Ejecutar también desde field:

```sh
python budget_check.py
python pause_check.py
```

Para el ejemplo de casa usar las instrucciones de CAMBIOS.md y la base
separada house.sqlite3. El formulario /cambios está disponible en el puerto
del encargado. El presupuesto anterior se conserva en la solicitud incluso
si la propuesta se publica después. Ninguna cotización reserva inventario.
Sin una fila de inventario del material el faltante se mantiene desconocido.

Resultado en Linux, GCC 14.2, SQLite 3.46.1, Chromium 143.0.7499.0:
4/4 CTest en Debug y Release con SENTRY_FIELD_TESTS activado, incluyendo
20 casos Python. Pasaron browser_check.py, drawing_check.py, budget_check.py
y pause_check.py. Las páginas de prueba usan servidores efímeros locales.
Faltan Safari, iPhone físico, sesiones reales y autorización de documentos
externos. Las pruebas no acreditan seguridad de obra ni de producción.
