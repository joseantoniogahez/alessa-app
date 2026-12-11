# Modelo de datos de SPEC-001

Estado · Diseño de SPEC-001 con la revisión financiera y de cancelaciones.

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
| `sale` | `id`, `customer_id`, `sold_on`, modalidad vigente, total original, total vigente y fechas de auditoría. El saldo de una venta abierta se deriva del total vigente y los pagos efectivos. Una venta cancelada deja de aportar a Por cobrar. |
| `sale_line` | `id`, `sale_id`, `product_id`, cantidad, orden y precio unitario aplicado. Conserva los valores de captura. |
| sale_cost_allocation | Cantidad, costo original, origen e indicador de costo desconocido. En faltantes nuevos el campo heredado de costo se guarda con el indicador activo y la vista devuelve costo nulo. El cero de una compra real sigue siendo un costo conocido. Conserva estimaciones históricas y lotes que se asignaron antes de aplicar el filtro de fecha. |
| sale_cost_revision | Añade una revisión por lote real elegible, cantidad y fecha. Una asignación pendiente puede resolverse con varios lotes. La vista calcula el remanente y conserva el valor anterior. |
| sale_cancellation y sale_refund | Evento único de cancelación por venta con el total a devolver según los pagos efectivos. Reembolso vinculado con fecha e importe, registrado al cancelar o después. |
| purchase_event | Cambios de estado con fecha, motivo, orden e indicador de si la compra estaba pagada al guardar el evento. |
| inventory_movement_reversal | Enlace de movimientos compensatorios con el evento de venta o compra. |
| inventory_shortage_use | Identifica lotes que han cubierto un faltante físico. |
| `expense` | `id`, `name`, importe, `incurred_on`, `paid_on`, indicador de envío y `purchase_id` opcional. |
| `payment` | `id`, `sale_id`, tipo, importe original, fecha original de recepción y fecha de auditoría. Se guarda el pago inicial de cero para conservar su fecha y distinguirlo de una captura incompleta. |
| `payment_correction` | `id`, `payment_id`, revisión consecutiva única por abono, importe y fecha efectiva corregidos, y fecha de auditoría. Cada corrección añade una fila. |
| `receivable_schedule` | `id`, `sale_id`, `due_on`, importe esperado opcional, `created_at` y `superseded_at`. Índice único parcial para permitir un solo vencimiento vigente por venta. |
| sale_adjustment | Anterior, nuevo, delta firmado derivado de ambos, motivo, fecha UTC y modalidades. |
| `operation_receipt` | Clave de operación única, tipo y referencia al resultado. Se escribe junto con los efectos de la operación para devolver el mismo resultado ante un reintento. |

## Operaciones e integridad

- **Venta.** FIFO por fecha de ingreso hasta la fecha de venta, luego registro e identificador. Guardar movimiento, asignaciones, faltante, pago y vencimiento en la misma transacción.
- **Faltantes.** Guardar un costo pendiente sin entrada ni pago. La confirmación real registra el costo revisado si el lote es elegible. La recepción posterior afecta stock y efectivo con sus propias fechas.
- **Cambios de estado de compras.** Una compra por confirmar usa la fecha de creación como inicio de su historial. En una compra pagada se validan las fechas efectivas de recepción y pago. Cada cambio debe respetar la fecha del evento anterior.
- **Disponibilidad FIFO.** Reservar unidades con costo real asignado a ventas vigentes y luego compensar faltantes con el remanente FIFO. Una venta cancelada libera sus reservas. Una compra cancelada queda fuera de los lotes elegibles.
- **Abonos.** La vista `effective_payment` toma la última revisión, o los valores originales si el abono carece de correcciones. Al dar de alta o corregir un pago, validar el total de abonos efectivos contra el total vigente, considerando una sola vez el abono corregido. Saldos, cartera e indicadores se calculan con los valores efectivos. Un pago nuevo con saldo requiere otro vencimiento. Una corrección que conserva el estado pendiente mantiene el vencimiento vigente. Si la corrección liquida la venta, se cierra el vencimiento. Si la corrección reabre el saldo, se captura una fecha de cobro para programarlo. Guardar el pago o corrección y el cambio de vencimiento en una sola transacción cuando corresponda.
- **Ajustes.** Verificar que el nuevo total cubra lo efectivamente cobrado. Registrar el ajuste y actualizar el total vigente dentro de la misma transacción. Con saldo cero, cerrar el vencimiento vigente. Si una venta liquidada vuelve a tener saldo por un ajuste, exigir una fecha nueva y crear el vencimiento en la misma operación.
- **Concurrencia.** Activar `PRAGMA foreign_keys = ON` en cada conexión. Los casos de uso adquieren la transacción de escritura antes de consultar saldos o lotes para decidir una mutación. Comparan la clave de operación y reutilizan el resultado registrado al reintentar. Las restricciones `CHECK`, `UNIQUE` y claves foráneas cubren integridad local. El caso de uso valida reglas que abarcan varias filas dentro de la misma transacción.

## Fechas y consultas

- Guardar fechas de negocio y vencimientos como `YYYY-MM-DD` en America/Mexico_City. Guardar instantes de auditoría en UTC. Inyectar el reloj para sugerencias dependientes del día actual.
- Indexar ventas por `sold_on`, compras y gastos por `paid_on`, correcciones por abono y revisión, movimientos por producto y lotes por producto y orden FIFO. La cartera usa el vencimiento vigente y el saldo efectivo.
- Aplicar las fechas de [Indicadores](spec.md#indicadores). Los eventos compensatorios afectan su propio periodo.
- Leer las operaciones de estadísticas en una sola transacción para que resumen y detalle reflejen los mismos datos. Multiplicar cantidad por costo y sumar los importes en Python con centavos enteros. Así se conserva la precisión cuando un acumulado supera el rango entero de SQLite.
- Existencia visible = máximo entre cero y la suma de movimientos. Faltante visible = máximo entre cero y el opuesto de esa suma.

## Migraciones y respaldo

- Reservar `PRAGMA application_id` para identificar una base Alessa y `PRAGMA user_version` para la versión. La primera migración crea el esquema v1. Ejecutar migraciones ordenadas en transacciones y avanzar la versión solo al completar cada migración.
- La migración v2 añade compras, partidas, gastos y claves de operación. Los lotes de apertura conservan su costo y dejan nula la referencia a la partida de compra. Las referencias a la venta y a sus partidas se incorporan en T-008, cuando existan las tablas de ventas.
- La migración v3 añade ventas, partidas, asignaciones de costo, pagos iniciales y vencimientos. Vincula las compras provisionales y los movimientos con la venta que los originó. Cada asignación guarda su costo unitario en centavos, incluso cuando se confirma o corrige la partida provisional. Los vencimientos vigentes corresponden a ventas con saldo.
- La migración v4 añade correcciones de pagos, la vista de abonos efectivos y ajustes de venta. Los pagos y vencimientos de v3 siguen vigentes al abrir la base migrada.
- La migración v5 añade revisiones y eventos. Identifica asignaciones legadas no elegibles y recupera costos ya confirmados cuando su lote es elegible y tiene unidades que no fueron costeadas por otra venta.
- Para abrir un respaldo, validar identificador, esquema e integridad, migrar una copia temporal y conservar la base actual ante cualquier fallo.
- La restauración compara los objetos del esquema con los creados por las migraciones de la versión declarada. Antes del reemplazo guarda `alessa-restauracion-previa.sqlite3` en almacenamiento privado. Usa una transacción de la API de respaldo de SQLite para copiar la base validada sobre la activa.

## Casos verificables

| Caso | Resultado esperado |
| --- | --- |
| Lotes de dos unidades a $80 y dos a $100, venta de tres | Costo FIFO $260, una unidad disponible del segundo lote. |
| Venta de dos unidades a $150, una disponible a $90 | Costo real $90 y una unidad pendiente. Una compra vinculada y elegible de $120 lleva el costo a $210. |
| Faltante de una unidad y compra habitual de $110 | La entrada puede dejar la existencia en cero. Su pago aporta $110 al flujo. El costo sigue pendiente hasta identificar una compra real elegible vinculada. |
| Venta de $500, abono de $200 corregido a $100 con cambio de fecha | Un solo cobro efectivo de $100 en la fecha corregida, saldo de $400 e historial con los valores originales. |
| Venta liquidada de $500 ajustada a $600 | Saldo $100 y un vencimiento nuevo. Si falla el registro del vencimiento, la venta sigue liquidada y el ajuste se revierte. |

La cancelación de venta añade una compensación por partida, cierra vencimientos y guarda el importe del reembolso en una sola transacción. La devolución efectiva puede registrarse en esa transacción o después. Las compras con ventas, asignaciones, faltantes cubiertos o envío requieren resolver [las preguntas abiertas](spec.md#preguntas-abiertas) antes de ampliar el flujo reversible.
