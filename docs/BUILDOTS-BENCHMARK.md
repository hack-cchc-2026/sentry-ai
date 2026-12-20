# Benchmark público · Buildots móvil

Se revisaron las siete capturas de iPhone y la ficha pública de [Buildots en App Store](https://apps.apple.com/us/app/buildots/id6476070139), más la documentación de [seguimiento de avance](https://buildots.com/blog/project-progress-tracking/). La [demo completa de Buildots](https://buildots.com/Demo/) es guiada; no se instaló el app ni se accedió a un proyecto de Buildots. No reutilizar diseños, capturas o código del proveedor.

| Patrón observado | Propuesta propia para SENTRY-AI |
| --- | --- |
| Inicio resume avance contra plan | Abrir directamente la zona del QR; mostrar revisión vigente, fecha de evidencia y tres hechos operativos, sin obligar a pasar por un dashboard. |
| Plano por piso con actividades marcadas manualmente | Selección sincronizada plano/3D, etiquetas con texto además de color, y evidencia manual con autor/fecha. Un punto no se vuelve “hecho” sin registro. |
| Explorador con imagen de terreno y fecha | Mantener dos controles con funciones distintas: fecha de captura (evidencia) y etapa constructiva (proyección). Comparación Evidencia / Plano / superposición cuando haya registro geométrico validado, con posición del visor estable. |
| Pronóstico de atrasos y asistente | Dejar pronóstico/chat fuera del primer corte comercial; primero persistir evidencias y decisiones por elemento, zona y revisión. |

## Próximo corte después del núcleo

QR → zona y R vigente → evidencia anterior / actual → señalar elemento afectado en 3D → tarjeta con brecha, fecha, confianza y razón → decisión del capataz. El diseño Liquid Glass se limita a controles; la información y los avisos críticos se presentan en superficies opacas y de alto contraste. Escena ficticia para pruebas; sin etiquetar una proyección como evidencia capturada en terreno.

**Criterio para decir que mejoró:** en pruebas con usuarios, medir si encuentran una discrepancia de una zona y la reconocen en menos pasos, sin sacrificar la capacidad de distinguir evidencia reciente, antigua o insuficiente. No afirmar superioridad ni equivalencia de CV sin datos comparables.
