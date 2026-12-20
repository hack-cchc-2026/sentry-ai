# SENTRY Obra · Expo Go primero

## Vista integrada

La exportación web servida por el paquete en `http://127.0.0.1:8197/mobile` usa [Connected.js](Connected.js) y la API v1. Abre R3, consulta la revisión de obra y muestra el estado de la pausa. La nivelación ofrece una guía de mano y ejemplos sintéticos. Esta ruta solo está disponible en la misma computadora. La captura nativa en dispositivos físicos requiere validación aparte.

## Modo autónomo

Previsualización local con datos sintéticos y navegación Obra, Planos,
Escanear, Hallazgos. No es un cliente autenticado. No reemplaza la web pública.
No se usaron diseños privados. El motor Python genera samples.json desde
field/wall.py. El archivo se incluye para arrancar sin Python. Para refrescarlo
dentro del repositorio ejecutar python generate.py y revisar la diferencia.
Solo se conservan identificadores de alertas de prueba en AsyncStorage. El
encargado no puede autorizar reanudaciones desde esta previsualización.
Los estados no se sincronizan con SQLite. La aprobación y el flujo DXF
permanecen en la web de trabajo. La cámara web local está separada de Expo.

## Probar desde una red privada de confianza

Descomprimir, entrar en phone y usar Node.js (probado con 24.24) y npm.
El teléfono y la computadora que ejecuta Metro deben estar en la misma
red privada. Comprobar que Expo Go admite SDK 58 en el dispositivo.

```sh
npm ci
npx expo start --go
```

Escanear el QR de la terminal con Cámara en iPhone o desde Expo Go en
Android. No usar túnel. El QR inicia el proyecto de desarrollo y es distinto
del QR de revisión de obra. Si el dispositivo no alcanza la computadora,
comprobar la red privada y sus permisos. No abrir el núcleo SQLite a la red.
Pulsar Ctrl+C para detener Metro. El QR de localhost solo sirve en el host.
No se distribuyen certificados, cuentas ni claves.

En Escanear, cambiar muestra y girar la vista. Registrar un aviso y volver
sin resolver. En Planos abrir R3, luego consultar Hallazgos y reiniciar
para ver que persisten los avisos. Sin carga de imágenes ni reconstrucción.
Para probar la aplicación completa usar docs/FIELD-INTEGRATION.md y field/WALL.md.

## Verificación

```sh
npx expo export --platform all
python check.py
```

Se generaron paquetes JavaScript/Hermes para web, iOS y Android. Con Python,
Playwright y Chromium (o ruta CHROMIUM), pasó la exportación web a anchos
320, 390 y 412. Metro mostró QR y devolvió manifiestos para iOS y Android
SDK 58 en localhost con EXPO_OFFLINE=1 y EXPO_UNSTABLE_BONJOUR=0. En nube
hubo avisos de recursos de manifiesto sin resolver (iconos o fuentes).
No se escaneó desde un teléfono físico. Pendientes Expo Go en iPhone y Android,
Safari y Chrome en iPhone, Chrome en Android y prueba de accesibilidad real.

## Fase 2 · TestFlight, sin ejecutar

1. Verificar titular y permisos Apple Developer y App Store Connect,
   identificador único, versión y número de compilación.
2. Definir privacidad, permisos, retención de evidencias y pruebas de sesión.
3. Revisar dependencias y compatibilidad nativa. Para módulos fuera de Expo Go
   preparar una compilación de desarrollo separada antes de cualquier beta.
4. Solo con autorización, firmar con una identidad de distribución y perfil
   válidos, validar en hardware de prueba y subir la beta a App Store Connect.
5. Configurar testers y notas, revisión beta si corresponde, caducidad y
   retirada. No se ha realizado alta, firma, pago ni envío.
