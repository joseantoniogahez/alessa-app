# Modelo de datos propuesto

Estado: Draft; refleja respuestas del usuario y requiere decisiones finales antes de implementación.

## Principios

- Importes en centavos enteros.
- Preservar historial de pagos y ajustes.
- El envío no forma parte del costo unitario: se registra como gasto.
- Productos genéricos por nombre.
- Guardado de cada operación financiera e inventario dentro de transacciones SQLite.
- Diseñar IDs que no impidan futura sincronización.

## Entidades

### Product

id UUID, name, active, default_cash_price_minor, default_installment_price_minor, created_at, updated_at. Nombre único. Conservar la escritura original. Comparar en minúsculas para exigir unicidad. La presentación forma parte del nombre cuando varía.

### Customer

id UUID, name, phone, notes opcionales, created_at, updated_at. El campo phone es opcional.

### Purchase

id UUID, supplier opcional, received_on, paid_at, status (paid o pending_confirmation), notes opcionales. La compra provisional se vincula con la venta y sus partidas faltantes. Se crea automáticamente al guardar la venta. La pantalla de compras muestra su estado y permite confirmar o modificar el costo propuesto. Las fechas de recepción y pago efectivos quedan sin valor hasta que se registran mediante el flujo habitual de compras.

### PurchaseLine / InventoryLot

id, purchase_id, product_id, quantity_received, unit_purchase_cost_minor, quantity_remaining. Conserva costo por partida para calcular costo de venta. Asignar unidades por FIFO, desde la compra más antigua con unidades disponibles. Conservar las asignaciones de lote, cantidad y costo por partida de venta. Para unidades faltantes, guardar la cantidad cubierta por la compra provisional y el costo inicial igual al precio unitario aplicado.

### Expense

id, name, amount_minor, incurred_on, purchase_id opcional, description opcional, paid_at. Identificar el envío para desglosarlo en reportes y permitir vincularlo a una compra. Conservar el envío fuera del costo unitario.

### InventoryMovement

id, product_id, movement_type (opening_balance, purchase, sale, adjustment), quantity_delta, reference_id, occurred_at, note. Puede producir saldo negativo porque la venta se guarda aunque falten unidades. El inventario de apertura requiere un costo unitario por lote de apertura.

### Sale

id, customer_id, sold_at, price_mode (cash/installments), status, agreed_total_minor, created_at.

### SaleLine

id, sale_id, product_id, quantity, applied_unit_price_minor, cost_basis_minor. Conservar el precio aplicado y el detalle de las asignaciones a lotes FIFO, incluido el costo provisional al registrar el faltante. Confirmar la compra provisional conserva ese costo en la venta original.

### Payment

id, sale_id, amount_minor, received_at, payment_type (cash_payment, installment_initial, installment), note. El pago inicial puede ser cero. Conservar el historial de correcciones de importe y fecha de recepción. Usar una sola versión vigente por abono para saldo y estadísticas. Queda por decidir si se guarda un registro de importe cero.

### ReceivableSchedule

id, sale_id, due_on, expected_amount_minor nullable, schedule_type (cash_balance/installment), created_at, superseded_at. Al registrar una venta de contado con saldo, se propone el día de la venta como fecha editable. Reprogramar crea nueva programación sin borrar la anterior.

### SaleAdjustment

id, sale_id, amount_delta_minor, reason, occurred_at, previous_agreed_total_minor, new_agreed_total_minor. Los cambios por demora y las reducciones después de registrar la venta se guardan como ajustes firmados. Los pagos conservan sus importes y fechas en el historial. Validar que el nuevo total cubra lo efectivamente cobrado. Si la venta estaba liquidada y vuelve a tener saldo, crear una nueva programación de cobro en la misma transacción.

## Cálculos

Saldo pendiente = importe original acordado + suma de ajustes con signo − pagos recibidos. Si se usa el total vigente, ya incluye los ajustes. Por ejemplo, una venta de $500 con ajuste de +$100 y pagos de $200 deja $400 pendientes.

Inventario registrado = suma de movimientos. Disponibles = máximo entre cero e inventario registrado. Faltante = máximo entre cero y el opuesto del inventario registrado.

Costo de mercancía vendida = cantidades vendidas por el costo unitario asignado por FIFO. Los gastos de envío se reportan aparte. Las fechas de venta y pago alimentan los indicadores definidos en la [especificación](spec.md#indicadores).

## Decisiones pendientes de modelo

Representación del historial de correcciones de abonos y persistencia del pago inicial de cero.
