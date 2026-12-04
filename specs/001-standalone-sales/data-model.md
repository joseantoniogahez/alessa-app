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

id UUID, name, category opcional, active, default_cash_price_minor, default_installment_price_minor, created_at, updated_at. Unicidad del nombre pendiente.

### Customer

id UUID, name, phone, notes opcionales, created_at, updated_at. Si phone puede faltar está por confirmar.

### Purchase

id UUID, supplier opcional, received_on, paid_at, status=paid, notes opcionales.

### PurchaseLine / InventoryLot

id, purchase_id, product_id, quantity_received, unit_purchase_cost_minor, quantity_remaining. Conserva costo por partida para calcular costo de venta. Método de asignación de lotes pendiente.

### Expense

id, category, amount_minor, incurred_on, purchase_id opcional, description opcional, paid_at. Envío es categoría separada y puede vincularse a una compra; no se distribuye al costo de mercancía.

### InventoryMovement

id, product_id, movement_type (opening_balance, purchase, sale, return, adjustment), quantity_delta, reference_id, occurred_at, note. Puede producir saldo negativo porque venta no se bloquea por existencia insuficiente.

### Sale

id, customer_id, sold_at, price_mode (cash/installments), status, agreed_total_minor, created_at.

### SaleLine

id, sale_id, product_id, quantity, applied_unit_price_minor, cost_basis_minor. El precio es snapshot de la operación.

### Payment

id, sale_id, amount_minor, received_at, payment_type (cash_payment, installment_initial, installment), note. El pago inicial puede ser cero; decidir si se guarda un registro de importe cero para reflejarlo en historial.

### ReceivableSchedule

id, sale_id, due_on, expected_amount_minor nullable, schedule_type (cash_balance/installment), created_at, superseded_at. Reprogramar crea nueva programación sin borrar la anterior.

### SaleAdjustment

id, sale_id, amount_delta_minor, reason, occurred_at, previous_agreed_total_minor, new_agreed_total_minor. Cambios por demora son ajustes y no pagos.

## Cálculos

Saldo pendiente = importe original acordado + suma de ajustes con signo − pagos recibidos. Si se usa el total vigente, ya incluye los ajustes. Por ejemplo, una venta de $500 con ajuste de +$100 y pagos de $200 deja $400 pendientes.

Inventario registrado = suma de movimientos.

Costo de mercancía vendida = cantidades vendidas por el costo unitario asignado según método pendiente. Los gastos de envío se reportan aparte.

## Decisiones pendientes de modelo

Método de costeo; aplicación del ajuste de mora al total o sólo saldo; política de nombres duplicados; costo de apertura; devoluciones, cancelaciones y descuentos; configuración y retención de archivos exportados; reversa auditada de errores de captura.
