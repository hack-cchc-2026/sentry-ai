# Sol y sombra · referencias funcionales
Revisión de la comparación oficial, Studio y capturas enviadas. No se integra la API comercial ni se copian modelos, datos propietarios, marca o interfaz.

| Capacidades revisadas | SENTRY |
| --- | --- |
| Buscar dirección y elegir fechas, horas y estaciones | Dirección en el expediente; carga manual PVGIS, selector de día/hora, deslizador y cuatro atajos de referencia dentro del mismo predio. La búsqueda real por dirección no está conectada. |
| Trayectoria solar, brújula, horizonte | Elevación importada; azimut, norte real y trazado angular quedan para el motor de Astra 6.3. |
| Edificios/árboles/terreno, mapas base y nivel de elevación | Capas esquemáticas en el prototipo. Para 3D real: proveedor autorizado, cobertura de Chile, fuente y resolución, escala/datum y objetos verificados. No extraer imágenes de Google. |
| Vista libre, primera persona y focal variable, pisos visibles | Vista por planta/ventana y alternativa, prevista. Controles de navegación y cámara no implican medición. |
| Editar árboles y edificios; agregar volúmenes, cubiertas y formas libres | Previsto: edición provisional por alternativa sin alterar la geometría original. |
| Importar geometría 3D y publicar/incrustar proyectos | Previsto: IFC/formatos validados, georreferencia y acceso explícito. No publicar datos de un cliente por defecto. |
| Horas de sol y sombras por fecha, radiación 3D en fachadas/cubiertas/terreno | Ahora: comparación horaria de dos fechas para una misma serie importada. Pendiente: simulación geométrica, intensidad por superficie y mapa de exposición. |
| Visualización de clima/UV e historial | Backlog; necesita fuente, licencia y una indicación clara de histórico frente a pronóstico. No se añade al primer flujo. |
| Cobertura premium, suscripciones y asientos | No se replica. La herramienta vale por resolver una decisión de proyecto, no por copiar un catálogo comercial. |

Referencias: https://shadowmap.org/es/ · https://shadowmap.org/pricing · https://shadowmap.org/solutions/shadowmap-studio.
Astra 6.3: validar sombras con volúmenes conocidos, azimut/elevación contra una referencia de posición solar, chequeos de hora/estación en Chile y sensibilidad a altura de obstáculos. Mostrar faltantes; no atribuir precisión de planta o permiso a una vista decorativa.
