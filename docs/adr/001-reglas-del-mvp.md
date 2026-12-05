# ADR-001 · Reglas del MVP de ventas e inventario

Estado · Accepted
Fecha · 2026-12-04

## Contexto

Las decisiones confirmadas de [SPEC-001](../../specs/001-standalone-sales/tasks.md) fijan el costeo, los cambios de precio, los datos mínimos y la salida de información del MVP.

| Tema | Opciones consideradas | Decisión y consecuencias |
| --- | --- | --- |
| D-016 · Costeo | FIFO, costo promedio u otro método | FIFO. Las unidades compradas primero se asignan primero a la venta. Se conserva el costo por lote. |
| D-017 · Cambio a abonos | Aplicar el nuevo precio al total o al saldo pendiente | Aplicarlo al total. Los pagos se preservan y se recalcula el saldo. |
| D-018 · Reducciones de precio | Limitarlas a la captura o permitirlas tras recibir pagos | Permitir ambas y auditar los cambios posteriores al registro. Devoluciones, cancelaciones y reembolsos quedan fuera del MVP. |
| D-019 · Captura | Categorizar gastos y exigir teléfono o simplificar la captura | Registrar gastos con nombre e importe, sin categorías. El teléfono del cliente es opcional. |
| D-020 · Indicadores | Usar una sola base temporal o distinguir ventas, cobros, gastos y cartera | Usar fecha de venta para ventas y costo de productos vendidos, fecha de pago para cobros y gastos, y todas las ventas abiertas para cartera. Aplicar las [fórmulas acordadas](../../specs/001-standalone-sales/spec.md#indicadores). |
| D-021 · Archivos | CSV, Excel o ambos para reportes, y respaldo recuperable | Exportar reportes en Excel e incluir respaldo y restauración. El formato de respaldo se confirma en D-035. |
| D-022 · Inventario y catálogo | Exigir o permitir omitir inventario inicial, mostrar un saldo negativo o desglosar el faltante, permitir o rechazar duplicados | La apertura es opcional. Con saldo negativo se muestran 0 disponibles y el faltante registrado. Los nombres son únicos e incluyen la presentación cuando varía. |
| D-023 · Fecha de cobro | Sugerir hasta tres días después o el mismo día | Sugerir el mismo día de la venta de contado y permitir editar la fecha. |
| D-024 · Catálogo | Incluir categoría o código desde el MVP, o aplazarlos | Aplazar ambos campos. El producto se identifica por nombre único. |
| D-025 · Faltantes | Dejar el costo pendiente o registrar una estimación identificable | Crear una compra «Por confirmar» por las unidades faltantes. Tomar el precio unitario aplicado como costo provisional. |
| D-026 · Reducciones | Ajustar el total o repartir el cambio entre partidas | Ajustar el total acordado y conservar el historial de pagos y de cambios. |
| D-027 · Historial estadístico | Congelar totales históricos o recalcularlos con los datos vigentes | Recalcular. Usar la fecha más antigua entre los registros de ventas, compras y gastos como inicio sugerido. |
| D-028 · Excel | Resumen o resumen con detalle | Incluir ambos para comprobar los totales. Omitir el teléfono del cliente. |
| D-029 · Nombres | Comparar tal como fueron escritos o en minúsculas | Comparar en minúsculas y conservar la escritura original para mostrarla. |
| D-030 · Apertura | Capturar unidades con o sin costo | Exigir costo unitario si se registran unidades de apertura. |
| D-031 · Confirmación de faltantes | Recalcular el costo histórico o conservar el costo original | Conservar el costo registrado en la venta original al confirmar la compra provisional. |
| D-032 · Total y saldo | Aceptar un total menor a lo cobrado o rechazarlo | Rechazarlo y corregir primero el abono si hubo un error de captura. Si un ajuste reabre saldo de una venta liquidada, solicitar otra fecha de cobro. |
| D-033 · Compras provisionales | Registrar manualmente o generar desde la venta con faltantes | Generar automáticamente y permitir confirmar o modificar el costo en Compras. |
| D-034 · Corrección de abonos | Corregir solo importe o también fecha | Permitir corregir importe y fecha de recepción, conservar historial y recalcular con los datos vigentes. |
| D-035 · Respaldo | Copia SQLite o formato de intercambio | Usar un archivo SQLite descargable. Validar el archivo, conservar una copia previa y pedir confirmación antes de restaurar. |
| D-036 · Recepción y pago | Flujo especial para compras provisionales o flujo habitual | Registrar recepción y pago en el flujo habitual. Confirmar el costo de compra conserva el costo de la venta original. |
| D-037 · Compras independientes | Vincular la compra habitual a una provisional o mantener ambas separadas | Guardarlas por separado. Confirmar la provisional solo si corresponde a otra compra real. Cada compra real genera sus propios movimientos y gastos una sola vez. |
