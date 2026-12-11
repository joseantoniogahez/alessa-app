# ADR-001 · Reglas del MVP de ventas e inventario

Estado · Accepted
Fecha · 2026-12-04

## Contexto

Las decisiones confirmadas de [SPEC-001](../../specs/001-standalone-sales/tasks.md) fijan el costeo, los cambios de precio, los datos mínimos y la salida de información del MVP.

| Tema | Opciones consideradas | Decisión y consecuencias |
| --- | --- | --- |
| D-016 · Costeo | FIFO, costo promedio u otro método | FIFO. Las unidades compradas primero se asignan primero a la venta. Se conserva el costo por lote. |
| D-017 · Cambio a abonos | Aplicar el nuevo precio al total o al saldo pendiente | Aplicarlo al total. Los pagos se preservan y se recalcula el saldo. |
| D-018 · Reducciones | Durante la captura o también tras recibir pagos | Permitir ambas y auditar cambios posteriores. |
| D-019 · Captura | Categorizar gastos y exigir teléfono o simplificar la captura | Registrar gastos con nombre e importe, sin categorías. El teléfono del cliente es opcional. |
| D-020 | Decisión histórica | Sustituida por D-038. |
| D-021 · Archivos | CSV, Excel o ambos para reportes, y respaldo recuperable | Exportar reportes en Excel e incluir respaldo y restauración. El formato de respaldo se confirma en D-035. |
| D-022 · Inventario y catálogo | Exigir o permitir omitir inventario inicial, mostrar un saldo negativo o desglosar el faltante, permitir o rechazar duplicados | La apertura es opcional. Con saldo negativo se muestran 0 disponibles y el faltante registrado. Los nombres son únicos e incluyen la presentación cuando varía. |
| D-023 | Decisión histórica | Sustituida por D-041. |
| D-024 · Catálogo | Incluir categoría o código desde el MVP, o aplazarlos | Aplazar ambos campos. El producto se identifica por nombre único. |
| D-025 | Decisión histórica | Sustituida por D-039. |
| D-026 · Reducciones | Ajustar el total o repartir el cambio entre partidas | Ajustar el total acordado y conservar el historial de pagos y de cambios. |
| D-027 · Historial estadístico | Congelar totales históricos o recalcularlos con los datos vigentes | Recalcular. Sugerir la fecha más antigua de las operaciones y sus eventos efectivos. |
| D-028 · Excel | Resumen o resumen con detalle | Incluir ambos para comprobar los totales. Omitir el teléfono del cliente. |
| D-029 · Nombres | Comparar tal como fueron escritos o en minúsculas | Comparar en minúsculas y conservar la escritura original para mostrarla. |
| D-030 · Apertura | Capturar unidades con o sin costo | Exigir costo unitario si se registran unidades de apertura. |
| D-031 | Decisión histórica | Sustituida por D-039. |
| D-032 · Total y saldo | Aceptar un total menor a lo cobrado o rechazarlo | Rechazarlo y corregir primero el abono si hubo un error de captura. Si un ajuste reabre saldo de una venta liquidada, solicitar otra fecha de cobro. |
| D-033 · Faltantes | Captura manual o registro generado | Generar y permitir confirmar la compra real según D-039. |
| D-034 · Corrección de abonos | Corregir solo importe o también fecha | Permitir corregir importe y fecha de recepción, conservar historial y recalcular con los datos vigentes. |
| D-035 · Respaldo | Copia SQLite o formato de intercambio | Usar un archivo SQLite descargable. Validar el archivo, conservar una copia previa y pedir confirmación antes de restaurar. |
| D-036 | Decisión histórica | Sustituida por D-039. |
| D-037 | Decisión histórica | Sustituida por D-039. |

## Revisión de diciembre de 2026

| Decisión confirmada | Consecuencia |
| --- | --- |
| D-038 · Rentabilidad y efectivo | El inventario se reconoce al vender. La compra pagada afecta el efectivo. Por cobrar sigue siendo global. |
| D-039 · Faltantes | Identificar costos pendientes y preservar los legados. Una compra real vinculada con recepción elegible actualiza el costo. Una recepción posterior queda fuera del costeo de esa venta. |
| D-040 · Precio | Conservar el original y el historial de ajustes fechados con delta y motivo. |
| D-041 · Contado | Sugerir hoy en America/Mexico_City, editable sin tope ni cargos automáticos. |
| D-042 · Cancelar ventas | Detener cobros y compensar el movimiento de stock. Registrar el reembolso al devolver el dinero y reportar según las fechas de ambos eventos. |
| D-043 · Cancelar compras | Permitir cancelación lógica y restauración. Las dependencias y el posible pedido pagado siguen [pendientes de decisión](../../specs/001-standalone-sales/spec.md#preguntas-abiertas). |
