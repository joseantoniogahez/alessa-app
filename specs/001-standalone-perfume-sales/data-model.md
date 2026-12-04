# Modelo de datos propuesto

Estado: Propuesta para revisión. No implementar hasta aprobar la especificación.

## Objetivos del modelo

- Conservar historial financiero y costo por compra.
- Soportar datos locales SQLite inicialmente y una posible sincronización futura.
- Evitar que cambios a precio o costo maestro alteren operaciones previas.
- Distinguir venta, deuda/saldo y pagos recibidos.

## Entidades propuestas

### Product

- id UUID
- name
- description nullable
- variant nullable
- active
- cash_price_minor
- credit_price_minor
- created_at, updated_at

### Purchase

Cabecera de un pedido recibido: id UUID, supplier_name nullable, received_on, shipping_cost_minor, notes, status, created_at.

### PurchaseLine / InventoryLot

Producto, cantidad recibida, costo unitario de compra, porción de envío asignada, costo unitario puesto en inventario, cantidad disponible, referencia a compra. Mantener lote para FIFO y trazabilidad.

### Sale

Cabecera de venta: id UUID, customer_name/phone opcionales según decisión, sold_at, payment_mode (cash/credit), status, notes.

### SaleLine

Producto y cantidad, precio unitario acordado como snapshot, costo unitario consumido como snapshot, descuento aprobado si se incluye.

### ReceivableSchedule

Para contado pendiente o crédito: sale_id, kind, due_on, expected_amount_minor nullable, state.

Cada nuevo vencimiento después de un abono agrega o versiona un hito sin borrar el anterior. Determinar representación final en el diseño aprobado.

### Payment

Pago inicial, cobro de contado o abono: id UUID, sale_id, amount_minor positivo, received_on, payment_type, note, created_at. Los pagos son inmutables; correcciones se representan con reversa/ajuste auditado.

## Notas

- Dinero almacenado en centavos enteros (ejemplo: MXN 123.45 => 12345).
- En SQLite usar transacciones al guardar compra, venta o pago y ajustar inventario.
- Para ventas, se recomienda asignación FIFO de lotes; pendiente de decisión.
- No se decidió si ventas de contado con pago parcial comparten modelo de cuentas por cobrar de crédito.
- El modelo es una propuesta, no representa decisiones aprobadas.
