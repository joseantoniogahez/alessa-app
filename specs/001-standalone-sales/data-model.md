# Modelo de datos de SPEC-001

Estado · Aprobado el 4 de diciembre de 2026 en T-002. Este diseño implementa las [reglas aprobadas](spec.md).

## Esquema lógico

Las tablas usan identificadores UUID en texto. Los importes en MXN se guardan como centavos enteros. Las cantidades de unidades se guardan como enteros. Las claves foráneas conservan la relación con los registros que componen el historial.

| Tabla | Campos principales y restricciones |
| --- | --- |
| `product` | `id`, `name`, `name_key` único, `active`, precios predeterminados en centavos y fechas de auditoría. `name_key` se obtiene en Python con `name.lower()`. |
| `customer` | `id`, `name`, `phone` opcional, notas y fechas de auditoría. |
| `purchase` | `id`, `source_sale_id` opcional y único para la compra provisional, proveedor opcional, `created_on`, `received_on`, `paid_on`, `status` (`pending_confirmation`, `paid`) y fechas de auditoría. Recepción y pago son nulos mientras la compra sigue provisional. |
| `purchase_line` | `id`, `purchase_id`, `product_id`, `source_sale_line_id` opcional, cantidad y costo unitario. La referencia a la partida original distingue las unidades que generaron la compra provisional. |
| `inventory_lot` | `id`, `product_id`, `purchase_line_id` opcional y único, `stocked_on`, `recorded_at`, cantidad ingresada, cantidad aplicada a cubrir el saldo de inventario negativo y costo unitario. En apertura, el lote se vincula con un movimiento de apertura. |
| `inventory_movement` | `id`, `product_id`, tipo, `quantity_delta`, `occurred_on`, `recorded_at` y referencia a la partida de venta o al lote de ingreso según el tipo. La suma por producto da la existencia registrada. |
| `sale` | `id`, `customer_id`, `sold_on`, modalidad vigente, total original, total vigente y fechas de auditoría. El saldo y la liquidación se derivan del total vigente y los pagos efectivos. |
| `sale_line` | `id`, `sale_id`, `product_id`, cantidad, orden y precio unitario aplicado. Conserva los valores de captura. |
| `sale_cost_allocation` | `id`, `sale_line_id`, cantidad, costo unitario histórico y origen. El origen identifica exactamente un lote FIFO o una partida de compra provisional. |
| `expense` | `id`, `name`, importe, `incurred_on`, `paid_on`, indicador de envío y `purchase_id` opcional. |
| `payment` | `id`, `sale_id`, tipo, importe original, fecha original de recepción y fecha de auditoría. Se guarda el pago inicial de cero para conservar su fecha y distinguirlo de una captura incompleta. |
| `payment_correction` | `id`, `payment_id`, revisión consecutiva única por abono, importe y fecha efectiva corregidos, y fecha de auditoría. Cada corrección añade una fila. |
| `receivable_schedule` | `id`, `sale_id`, `due_on`, importe esperado opcional, `created_at` y `superseded_at`. Índice único parcial para permitir un solo vencimiento vigente por venta. |
| `sale_adjustment` | `id`, `sale_id`, total anterior y nuevo, motivo, fecha de auditoría y modalidad anterior y nueva cuando cambie. El importe del ajuste se deriva de ambos totales. |
| `operation_receipt` | Clave de operación única, tipo y referencia al resultado. Se escribe junto con los efectos de la operación para devolver el mismo resultado ante un reintento. |

## Operaciones e integridad

- **Venta.** En una transacción, guardar venta y partidas, asignar lotes disponibles por fecha de ingreso y registrar costo histórico, movimientos y compra provisional, junto con el pago inicial y vencimiento cuando correspondan. En empates FIFO ordenar por el instante de registro del lote y luego por su identificador. Cada partida distribuye toda su cantidad entre asignaciones FIFO y provisionales. El costo provisional por unidad es el precio aplicado al guardar la venta.
- **Faltantes.** La venta reduce la existencia registrada por la cantidad completa. La compra provisional queda visible en Compras desde ese momento. Su creación carece de movimiento de entrada y de desembolso. Al registrar la recepción y el pago, el flujo habitual guarda el costo confirmado, incorpora el ingreso de unidades una sola vez y registra el desembolso en su fecha efectiva. La asignación histórica de la venta conserva el costo inicial. Una compra habitual del mismo producto se guarda por separado y deja la provisional «Por confirmar». Solo confirmar la provisional cuando corresponda a otra compra real.
- **Disponibilidad FIFO tras un ingreso.** Del nuevo lote, aplicar primero hasta el máximo del faltante visible antes de la entrada. Las unidades restantes del lote quedan disponibles para ventas nuevas. Esta compensación afecta la disponibilidad por producto y mantiene separadas las compras. Guardar la cantidad aplicada en el lote y conservar el costo de las ventas previas.
- **Abonos.** La vista `effective_payment` toma la última revisión, o los valores originales si el abono carece de correcciones. Al dar de alta o corregir un pago, validar el total de abonos efectivos contra el total vigente, considerando una sola vez el abono corregido. Saldos, cartera e indicadores se calculan con los valores efectivos. Un pago nuevo con saldo requiere otro vencimiento. Una corrección que conserva el estado pendiente mantiene el vencimiento vigente. Si la corrección liquida la venta, se cierra el vencimiento. Si la corrección reabre el saldo, se captura una fecha de cobro para programarlo. Guardar el pago o corrección y el cambio de vencimiento en una sola transacción cuando corresponda.
- **Ajustes.** Verificar que el nuevo total cubra lo efectivamente cobrado. Registrar el ajuste y actualizar el total vigente dentro de la misma transacción. Con saldo cero, cerrar el vencimiento vigente. Si una venta liquidada vuelve a tener saldo por un ajuste, exigir una fecha nueva y crear el vencimiento en la misma operación.
- **Concurrencia.** Activar `PRAGMA foreign_keys = ON` en cada conexión. Los casos de uso adquieren la transacción de escritura antes de consultar saldos o lotes para decidir una mutación. Comparan la clave de operación y reutilizan el resultado registrado al reintentar. Las restricciones `CHECK`, `UNIQUE` y claves foráneas cubren integridad local. El caso de uso valida reglas que abarcan varias filas dentro de la misma transacción.

## Fechas y consultas

- Guardar fechas de negocio y vencimientos como `YYYY-MM-DD` en America/Mexico_City. Guardar instantes de auditoría en UTC. Inyectar el reloj para sugerencias dependientes del día actual.
- Indexar ventas por `sold_on`, compras y gastos por `paid_on`, correcciones por abono y revisión, movimientos por producto y lotes por producto y orden FIFO. La cartera usa el vencimiento vigente y el saldo efectivo.
- Usar la fecha de venta para ventas y costo vendido. Usar las fechas efectivas de recepción de pagos y desembolsos para cobros y gastos. Para sugerir el inicio de estadísticas, considerar la fecha de venta, la primera entre recepción y pago de cada compra y la primera entre realización y pago de cada gasto. Para una compra provisional se usa su fecha de creación. Aplicar la [base de fechas de cada indicador](spec.md#indicadores) dentro de un periodo con ambos extremos incluidos.
- Leer las operaciones de estadísticas en una sola transacción para que resumen y detalle reflejen los mismos datos. Multiplicar cantidad por costo y sumar los importes en Python con centavos enteros. Así se conserva la precisión cuando un acumulado supera el rango entero de SQLite.
- Existencia visible = máximo entre cero y la suma de movimientos. Faltante visible = máximo entre cero y el opuesto de esa suma. Ganancia bruta estimada conserva el costo histórico asignado a cada unidad vendida.

## Migraciones y respaldo

- Reservar `PRAGMA application_id` para identificar una base Alessa y `PRAGMA user_version` para la versión. La primera migración crea el esquema v1. Ejecutar migraciones ordenadas en transacciones y avanzar la versión solo al completar cada migración.
- La migración v2 añade compras, partidas, gastos y claves de operación. Los lotes de apertura conservan su costo y dejan nula la referencia a la partida de compra. Las referencias a la venta y a sus partidas se incorporan en T-008, cuando existan las tablas de ventas.
- La migración v3 añade ventas, partidas, asignaciones de costo, pagos iniciales y vencimientos. Vincula las compras provisionales y los movimientos con la venta que los originó. Cada asignación guarda su costo unitario en centavos, incluso cuando se confirma o corrige la partida provisional. Los vencimientos vigentes corresponden a ventas con saldo.
- La migración v4 añade correcciones de pagos, la vista de abonos efectivos y ajustes de venta. Los pagos y vencimientos de v3 siguen vigentes al abrir la base migrada.
- Para abrir un respaldo, comprobar el identificador, rechazar versiones futuras o incompatibles y aplicar en una copia temporal las migraciones disponibles. Ejecutar `integrity_check` y `foreign_key_check` antes de activar la copia. Si falla algún paso, conservar la base actual. El [plan de respaldo](plan.md#respaldo-y-restauración) describe el flujo aprobado.
- La restauración compara los objetos del esquema con los creados por las migraciones de la versión declarada. Antes del reemplazo guarda `alessa-restauracion-previa.sqlite3` en almacenamiento privado. Usa una transacción de la API de respaldo de SQLite para copiar la base validada sobre la activa.

## Casos verificables

| Caso | Resultado esperado |
| --- | --- |
| Lotes de dos unidades a $80 y dos a $100, venta de tres | Costo FIFO $260, una unidad disponible del segundo lote. |
| Venta de dos unidades a $150 con una unidad disponible a $90 | Costo histórico $240, una compra provisional a $150 y 0 disponibles con faltante de una unidad. Confirmar esa unidad a $120 preserva $240 de costo vendido. El pago efectivo de la compra aporta $120 a gastos de su periodo. |
| Faltante de una unidad y compra habitual de una unidad a $110 | Existencia cero y gasto efectivo de $110. La compra provisional sigue pendiente. Si después se confirma otra compra real a $120, queda una unidad disponible y los gastos de ambas compras suman $230 si se pagaron en el mismo periodo. |
| Venta de $500, abono de $200 corregido a $100 con cambio de fecha | Un solo cobro efectivo de $100 en la fecha corregida, saldo de $400 e historial con los valores originales. |
| Venta liquidada de $500 ajustada a $600 | Saldo $100 y un vencimiento nuevo. Si falla el registro del vencimiento, la venta sigue liquidada y el ajuste se revierte. |
