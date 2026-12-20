# Cambios de plano y presupuesto · contrato v1

Antes de aprobar, el encargado compara EL-01 vigente con una propuesta DXF
registrada en la misma empresa y obra. Cada fila manual identifica elemento,
material, unidad y cantidades de ambas revisiones. Una diferencia positiva es
alta, una negativa es retiro. El retrabajo se indica aparte sobre la parte común.
Ejemplo: antes 4, después 6, rehacer 2 implica 2 nuevas y 2 repuestas.
No se deducen ahorros ni se asume recuperable lo retirado. Reutilizables son
existencias ya inspeccionadas distintas del resto. Un dato ausente queda pendiente.
Ningún lector de planos produce metrados en este corte.

Agrupar por material antes de asignar existencias. Usar solo lotes de la obra
aptos, presentes al corte y disponibles a tiempo, descontando todas sus reservas.
No consultar saldos de otra obra ni suponer entregas futuras. Proyección sin compra
= disponible apto menos demanda. El déficit se cotiza por separado. Costear cada
unidad una sola vez, a valor de inventario o precio de compra. Moneda CLP,
montos enteros netos sin IVA, sin conversiones. El total inicial conserva costos
ya comprometidos. Sumar solo el incremento, incluida mano de obra adicional si
se declara. Sin precio o cantidad no publicar total definitivo. La caja inmediata
solo contempla pagos de material expresamente fechados para hoy, no compromisos
previos, impuestos ni pagos laborales. El saldo es una simulación.

Registrar una instantánea inmutable desde la aplicación con autor, hora UTC,
alcance y huella de la propuesta. Mostrar riesgos para revisión humana, sin
inferir impacto de plazo o conformidad. No aprobar, reservar, comprar ni
modificar existencias. Después de aprobación humana quedará por implementar
la preparación de una solicitud de compra.

## Ejecución reproducible

Aplicar tras el parche de control DXF. Desde field, con Python y ezdxf 1.4.5:

```sh
python seed_house.py
python server.py luz 8102 house.sqlite3
```

Usar un directorio de trabajo sin house.sqlite3 previa. El inicializador
rechaza sobrescrituras. Abrir http://127.0.0.1:8102/, Planos de AutoCAD,
Cambios de plano y presupuesto. R5 permanece pendiente frente a R4.
La casa pasa de una pieza a dos. Ingresar los valores de house.json en
el formulario y la clave casa-1. Cada elemento lleva su ID, material y unidad
dentro de la comparación de revisiones. La cantidad en blanco queda pendiente.
Usar metros enteros o milímetros, sin conversiones automáticas. Los precios
son valores declarados para el escenario, no cotizaciones de proveedores.
Repetir los mismos valores unitarios y fechas para filas del mismo material.
Los lotes se cargan solo al crear la base sintética. Una base vacía no permite
inferir el inventario real. No usar para compras o decisiones de obra.

Resultado esperado y observado, neto CLP:

| Concepto | Resultado |
|---|---:|
| Proyecto anterior | 20.000 |
| Paneles necesarios | 4 |
| Físico / reservado / apto disponible | 6 / 2 / 2 |
| Reutilizable dentro de los dos disponibles | 1 |
| Consumo valorizado | 4.000 |
| Déficit de dos paneles y pago previsto al corte | 4.000 |
| Mano de obra adicional | 2.000 |
| Diferencia | +10.000 |
| Proyecto estimado | 30.000 |

Al borrar el precio de compra, el subtotal conocido es 26.000 y quedan
pendientes total, diferencia y pago al corte. Guardar genera un registro
en proposals y otro en history. Una repetición idéntica no duplica el registro.
La pantalla muestra las últimas 20 solicitudes de la obra. La aplicación no
edita el historial, aunque SQLite local no ofrece un registro inviolable.
La comparación usa exclusivamente material adicional y retrabajo declarados.
No calcula créditos por retiros, costos indirectos, impuestos ni rutas críticas.

## Comprobaciones

Con Playwright y Chromium instalado, o CHROMIUM apuntando al binario:

```sh
python -m unittest -v
python browser_check.py
python drawing_check.py
python budget_check.py
```

En el corte de presupuesto inicial se verificaron 14 pruebas y tres recorridos con Chromium 143 emulado.
Los casos incluyen aislamiento, cambios de vigencia, reservas, material dañado
o tardío, falta de precios, datos incompletos y no duplicación de costos.
Pendientes acceso autenticado, ensayo en iPhone físico y datos autorizados.

En la integración del PR 1 compilar primero el CLI y definir SENTRY_BIN como
en docs/FIELD-INTEGRATION.md. El servidor comprueba el rol del núcleo y lee
la revisión en la misma transacción que el guardado. Un material sin ninguna
fila de bodega tiene saldo desconocido. La interfaz revisa las propuestas
cada dos segundos e invalida el cálculo al cambiar la vigencia. Las solicitudes
guardadas conservan el contexto anterior para auditoría.
