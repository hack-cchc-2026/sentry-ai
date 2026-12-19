# SENTRY-AI Obra · Handoff para Astra

**Arranca aquí.** El MVP público es [Torre A](https://sentry-ai-obra.vercel.app/?plan=torre-a). Rama `demo/obra-3d`; el código original de la demo está desplegado desde `7991288f5d93c8b5d5626762c5e72849e3c03575`. No tocar `main`, la demo privada ni la configuración de otras aplicaciones.

## Qué funciona
- Un solo producto: web móvil sin login, UI Liquid Glass y geometría original ficticia. La escena SVG se genera en 3D y se proyecta en pantalla; usa botones o gesto para girar. El slider va de excavación a terminaciones.
- QR de obra, URL `/?plan=torre-a`; QR antiguo `/?plan=torre-a&rev=R3`. El plan vigente ficticio es R4. Los dos SVG del repo se pueden imprimir para probar en un segundo dispositivo.
- Cámara opcional con pedido de permiso explícito, frames locales y sin micrófono ni grabación. Con dos lecturas seguidas de un QR de esta demo, guía la posición de pantalla y alerta si la etiqueta indica una revisión distinta de R4. Esto no autentica el plano ni prueba que un obrero lo esté utilizando. No hay registro geométrico métrico ni certificación de seguridad. Sin cámara se conserva toda la navegación 3D.
- **Simular captura** carga evidencia ficticia. Comparación: avance agregado ponderado por alcance; faltante por elemento = (cantidad prevista al corte − cantidad observada) / alcance total. La evidencia insuficiente se distingue del incumplimiento. Seguimiento al capataz simulado, sin enviar notificaciones ni modificar datos reales.

## Dónde tocar
| Archivo | Responsabilidad |
| --- | --- |
| `index.html` | UI en español, casos ficticios, escena, cálculo y estado de revisión |
| `camera.js`, `camera.css` | Cámara, privacidad, detección de etiquetas y aviso |
| `jsqr.min.js`, `jsqr-LICENSE.txt` | jsQR 1.4.0, Apache-2.0, sin CDN |
| `plan-qr.svg`, `plan-qr-r3.svg` | QR vigente R4 y etiqueta antigua de prueba R3 |

`python -m http.server 8080` en la raíz; abrir `http://localhost:8080/?plan=torre-a`. Los QR impresos apuntan al Vercel público. Probar 320/390/1440 px, slider de extremo a extremo y estado sin cámara. En producción, abrir el app en un teléfono, activar **Ver sobre la cámara** y apuntar al SVG R3 en otra pantalla: debe mostrarse el aviso. Apuntar a R4 para descartarlo. La simulación también debe mostrar evidencia, dejar asignar y registrar acuse sin salir del app. No cambiar al dominio real de un cliente ni usar planos sensibles en este despliegue público.

## Mentoría Ignacio Penna: siguiente implementación
1. **Revisión DWG/IFC.** Ingerir un plano y un BIM autorizados en privado. Conservar ID de obra, zona, versión, unidades, sistema de coordenadas, IDs de elementos y registro de aprobación. Un DWG 2D no se convierte por sí solo en un BIM 3D. Piloto: dos revisiones de un mismo archivo y enlace QR estable a la vigente. Referencias: [Autodesk APS Model Derivative](https://aps.autodesk.com/en/docs/model-derivative/v2/overview/supported-translations), [IFC](https://technical.buildingsmart.org/standards/ifc/) e [IfcOpenShell](https://docs.ifcopenshell.org/).
2. **No conformidad con evidencia.** Empezar con una sola desviación detectable antes del cierre, por ejemplo, canalización fuera de tolerancia. Equipo técnico define tolerancia y calibración, fotos autorizadas, medición manual de control y muestras negativas. Mostrar zona/objeto, diferencia con unidades, antigüedad y cobertura de evidencia; abstenerse si no alcanza. Capataz confirma o descarta y deja un registro; no reemplaza inspección. [Buildots: detección de desviaciones](https://buildots.com/solutions/deviation-detection/) y [BCF de buildingSMART](https://technical.buildingsmart.org/standards/bcf/).
3. **Cortes y bodega.** Probar un lote de tableros y comparar contra cortes manuales. Considerar espesor de corte, márgenes, veta y piezas no rotables; mostrar número de tableros, merma y retazos recuperables. Mantener test separado del programa de reposición. [MaxCut](https://maxcutsoftware.com/features/cutting-optimization/) y [OR-Tools](https://developers.google.com/optimization/cp/cp_solver).
4. **Accesibilidad para coordinación eléctrica.** Mantener controles preferentemente de 44×44 px, lector de pantalla, zoom sin desborde, contraste, aviso no basado solo en color y alternativa a permisos/cámara. Observar a un coordinador mayor escanear, interpretar y confirmar sin asistencia. [W3C para usuarios mayores](https://www.w3.org/WAI/older-users/).
5. **Benchmark británico.** [UK Construction Week](https://www.ukconstructionweek.com/) es una feria y fuente de expositores; no un programa. Benchmark de flujos públicos, implementación propia.

**Orden para ahorrar contexto:** leer este archivo; cargar solo la sección de `index.html` que se va a cambiar. Antes de introducir dependencias, extraer cálculo y fixture a módulos pequeños con pruebas. No mezclar en el mismo cambio la importación de BIM, el análisis de imágenes y la publicación.
