# Costanera Center · Fuentes y alcance

## Torre

La [ficha de Pelli Clarke & Partners](https://pcparch.com/es/work/gran-torre-santiago) documenta la altura de 300 m, el pliegue central de las caras, la separación de las esquinas y el remate de celosías. La [memoria sobre el coronamiento de la Universidad Diego Portales](https://repositoriobiblioteca.udp.cl/IT3879.pdf) describe la estructura superior. Se modelaron en 3D la envolvente, las aristas, las lamas, los apoyos, el anillo interior y los accesos. El detalle se interpretó con fines visuales.

Se mantienen los parámetros iniciales del editor para abrir proyectos anteriores. La sección de 51,9 m, la corona de 32 m, la posición de los accesos y las franjas visuales son aproximaciones. La reconstrucción carece de validación mediante planos de ejecución, BIM o escáner. Las ediciones A/B muestran alternativas de forma y no acreditan avance ni dimensiones medidas.

## Ciudad y paisaje

- Datos urbanos © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), bajo [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). La base derivada `santiago.json` se distribuye bajo esa misma licencia. Las dos extracciones de Overpass llevan las marcas UTC del 20 de diciembre de 2026, 06:43:55 y 06:52:08.
- Las coordenadas de planta son metros aproximados al este y al sur del centro de la torre. Se simplificaron 1.187 huellas y partes de edificios, 408 tramos viales y el eje del Mapocho. Se guardaron los límites rectangulares de 2.948 edificios más lejanos. Las alturas proceden de las etiquetas disponibles o se estiman con niveles y superficie. Las calles, árboles, vehículos, terminaciones, anchura del cauce y detalles del centro comercial son interpretaciones visuales. El terreno de la manzana se representa plano. La cobertura urbana es parcial.
- Relieve de [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/), Mapzen, consultado el 20 de diciembre de 2026. Datos mundiales GMTED2010 y SRTM por cortesía del U.S. Geological Survey. [Créditos del proveedor](https://github.com/tilezen/joerd/blob/master/docs/attribution.md). Se muestrearon nueve teselas Terrarium de nivel 9 en 54 anillos entre 1,8 y 62 km. Se redondeó la diferencia de elevación a intervalos de 25 m. La nieve, el cielo, la luz, la bruma y las superficies reflectantes son efectos calculados. No representan el clima de una fecha específica.

## Actualización opcional para desarrollo

El ejecutable y el HTML ya incluyen los datos. La generación del editor funciona sin red. Para actualizar las capas por separado, conserva las respuestas públicas de [Overpass](https://overpass-api.de/api/interpreter) con los nombres siguientes en una carpeta de trabajo.

`site.json`

```text
[out:json][timeout:35];
(
 way[building](-33.425,-70.615,-33.409,-70.597);
 way["building:part"](-33.419,-70.609,-33.416,-70.605);
 way[highway~"^(primary|secondary|tertiary|residential|motorway|trunk|unclassified|primary_link|trunk_link)$"](-33.425,-70.615,-33.409,-70.597);
 way[waterway=river](-33.425,-70.615,-33.409,-70.597);
);
out tags geom;
```

`skyline.json`

```text
[out:json][timeout:40];
(
 way[building]["building:levels"](-33.449,-70.646,-33.385,-70.565);
 way[building][height](-33.449,-70.646,-33.385,-70.565);
);
out tags bb;
```

Ejecuta `python -B pilot/modelado/prepare_site.py CARPETA` desde la raíz del repositorio con NumPy, Shapely y Pillow. Las versiones utilizadas fueron 2.5.3, 2.2.0 y 13.0.0, respectivamente. El script descarga únicamente las teselas públicas de relieve ausentes de la carpeta y regenera `santiago.json` y `andes.json`. Los datos pueden cambiar con el tiempo. Revisa las alturas, el recuento y los identificadores del conjunto antes de volver a empaquetar.
