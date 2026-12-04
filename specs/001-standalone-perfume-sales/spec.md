# SPEC-001: Control standalone de ventas e inventario

- Estado: Draft
- Fecha: 2026-12-04
- Nombre de la app: Alessa, inspirado en Alejandra.
- Plataformas: Android e iOS
- Cliente: Flet / Python
- Persistencia: SQLite local
- Moneda inicial: MXN
- Zona horaria por defecto: America/Mexico_City; configurable en diseño, sin opción visible de cambio en las primeras versiones.

## Objetivo

Permitir a vendedoras independientes controlar productos, compras pagadas, gastos, inventario, ventas, cobros y resultados desde una app móvil offline. El catálogo no se limita a perfumes.

## Historias de usuario

- Registrar cualquier producto por nombre y sus dos precios habituales.
- Capturar costo de compra y gasto de envío por separado.
- Registrar una venta aunque el inventario previo esté incompleto.
- Identificar clientes por nombre y teléfono.
- Ver cuentas pendientes y próximos cobros en orden de fecha.
- Registrar pagos parciales y cambiar fechas esperadas.
- Consultar y exportar datos e indicadores del negocio.

## Requisitos funcionales

### Productos e inventario

- FR-001: Crear y editar productos genéricos identificados por nombre.
- FR-002: Guardar precio predeterminado de contado y precio predeterminado en abonos.
- FR-003: Permitir modificar el precio aplicado por operación, sin cambiar los valores predeterminados del producto.
- FR-004: Permitir captura opcional de inventario inicial.
- FR-005: No bloquear ventas cuando la existencia sea insuficiente; advertir y reflejar la diferencia o saldo negativo.
- FR-006: Guardar costo de compra por partida/lote para costeo posterior. El envío no se integra al costo unitario.
- FR-007: Consultar movimientos y existencia registrada.

### Compras y gastos

- FR-008: Registrar compra recibida con fecha, partidas, producto, cantidad y costo unitario.
- FR-009: Toda compra se considera pagada en el MVP; no se llevan cuentas por pagar.
- FR-010: Registrar envío como gasto separado, vinculado opcionalmente con una compra. Envío gratis equivale a cero.
- FR-011: Registrar otros gastos por fecha, categoría, importe y nota opcional.
- FR-012: Mantener compra y gasto como conceptos distintos para no duplicar el envío.

### Clientes, ventas y pagos

- FR-013: Registrar clientes con nombre y número de teléfono.
- FR-014: Registrar venta con cliente, fecha, una o más partidas, cantidades, precio aplicado y costo asociado como snapshot.
- FR-015: Guardar modalidad contado/abonos y precio total acordado. El precio predeterminado correspondiente puede modificarse durante la venta.
- FR-016: Venta de contado admite pago total, parcial o pendiente. Si queda saldo, guardar fecha esperada; sugerir fecha hasta tres días después de la venta y permitir editarla.
- FR-017: Venta en abonos registra pago inicial con fecha; el importe puede ser cero.
- FR-018: Venta en abonos requiere fecha del próximo abono. El monto esperado es opcional e informativo.
- FR-019: Registrar cada pago con fecha real e importe. Puede diferir del monto esperado.
- FR-020: Si un pago no liquida la cuenta, solicitar una nueva fecha esperada; preservar las fechas anteriores.
- FR-021: Rechazar pagos mayores al saldo vigente. Si una venta de contado se demora, la vendedora puede acordar el precio en abonos y actualizar el saldo. El cambio es un ajuste auditable, no un pago.
- FR-022: Al llegar el saldo a cero, marcar liquidada y retirar de cartera pendiente.
- FR-023: Preservar historial de pagos, cambios de fecha y ajustes de precio.

### Inicio y cartera

- FR-024: Mostrar pagos de contado pendientes/parciales y abonos próximos de ventas abiertas.
- FR-025: Ordenar por fecha esperada ascendente; vencidos primero.
- FR-026: Mostrar cliente, tipo, fecha, saldo y monto esperado cuando exista.
- FR-027: Distinguir fecha esperada de fecha real de pago.

### Estadísticas y exportación

- FR-028: Seleccionar periodo para estadísticas.
- FR-029: Propuesta de indicadores: ventas acordadas, dinero cobrado, saldo por cobrar, compras, gastos, costo de mercancía vendida y utilidad estimada.
- FR-030: Separar flujo de efectivo de ventas realizadas.
- FR-031: Permitir explorar operaciones que componen cada total.
- FR-032: Exportar información seleccionada a archivo descargable CSV o Excel (XLSX).
- FR-033: Usar America/Mexico_City al inicio; permitir cambio de zona horaria en una versión futura.

## Requisitos no funcionales

- NFR-001: Captura y consulta principal sin conexión.
- NFR-002: Persistencia después de cerrar y reabrir.
- NFR-003: Dinero en centavos enteros o decimal exacto; no usar float.
- NFR-004: No transmitir datos locales a servicios externos en el MVP.
- NFR-005: Comprobar el empaquetado Android/iOS con la versión elegida de Flet.
- NFR-006: Incluir exportación y documentar respaldo/recuperación antes del uso con datos reales.
- NFR-007: No almacenar datos reales en el repositorio.

## Reglas de negocio

- BR-001: Los productos se distinguen por nombre; variantes separadas se registran como productos distintos hasta definir otro modelo.
- BR-002: Inventario insuficiente no impide vender; se muestra advertencia y saldo registrado.
- BR-003: Costo unitario proviene de compra; envío es gasto separado.
- BR-004: Compras se consideran pagadas.
- BR-005: Los precios de contado y abonos son sugerencias por producto y pueden variar por venta.
- BR-006: Ventas de contado admiten parcialidades; fecha sugerida hasta tres días después.
- BR-007: El pago inicial de crédito tiene fecha y puede ser cero.
- BR-008: Monto esperado no restringe el importe del abono; el saldo sí.
- BR-009: Un ajuste por demora cambia el acuerdo y no se registra como cobro.
- BR-010: Pagos, ajustes y reprogramaciones deben conservar historial.
- BR-011: El método para asignar costo de compra a productos vendidos queda pendiente.
- BR-012: Zona horaria inicial America/Mexico_City, fija para las primeras versiones.
- BR-013: Indicadores financieros propuestos requieren aprobar fórmulas y ejemplos antes de implementarse.

## Criterios de aceptación

1. Se pueden registrar perfumes u otros productos por nombre.
2. Vender más unidades que la existencia guarda la operación, advierte y refleja la diferencia sin bloquear.
3. Compra registra costo unitario y se considera pagada; envío no se suma al producto.
4. Envío aparece en gastos como concepto separado.
5. Cambiar el precio de una venta no cambia los valores predeterminados del producto.
6. Venta de contado permite pagos parciales y conserva saldo e historial.
7. Crédito acepta pago inicial cero, pagos variables y reprogramación de fecha.
8. Venta demorada permite actualizar acuerdo/precio con ajuste auditable.
9. Se rechaza pago mayor que el saldo acordado.
10. Cartera ordena vencidos y próximos por fecha esperada.
11. Indicadores diferencian ventas de efectivo cobrado.
12. Los datos seleccionados se pueden exportar.
13. La información sigue disponible después de reiniciar la app.

## Fuera de alcance

Servidor, sincronización, SaaS, cuentas de usuarios, multiusuario, cuentas por pagar, pagos electrónicos, facturación, contabilidad fiscal y notificaciones push.

## Preguntas pendientes

1. Nombre definitivo: Alessa (inspirado en Alejandra). Esta decisión ya fue confirmada.
2. ¿Se permiten nombres de producto duplicados? ¿Categoría o código opcional?
3. ¿Método de costeo: FIFO, promedio u otro?
4. Al cambiar precio por demora, ¿el precio nuevo aplica al total o sólo al saldo? Recomendación: conservar pagos y añadir ajuste sólo al saldo pendiente.
5. ¿Cómo afectan devoluciones, cancelaciones y descuentos al saldo, pagos e inventario?
6. Confirmar si se puede registrar cliente sin teléfono.
7. Categorías iniciales de gastos.
8. Exportar CSV, XLSX o ambos y qué datos incluir.
9. Confirmar captura de inventario inicial y presentación de saldos negativos.
10. Periodo inicial y fórmulas de estadísticas.
11. ¿Descuentos separados de la revaloración por demora?
12. ¿La fecha sugerida es exactamente venta + 3 días o cualquier fecha dentro de ese plazo?
13. Respaldo/restauración además de la exportación.

## Decisiones confirmadas por el usuario

La app inicia orientada a Nenis, pero admite otros productos; se identifican productos por nombre; inventario insuficiente no bloquea venta; envío se registra como gasto separado; compras pagadas; cliente con nombre y teléfono; contado puede tener parcialidades; no hay pagos por encima del saldo; los precios predeterminados se pueden ajustar por venta; pago inicial fechado y puede ser cero; se reprograman abonos; contado sugiere fecha límite hasta tres días; incluir descuentos, devoluciones, cancelaciones y gastos, con reglas por especificar; zona horaria México fija al inicio; exportación descargable CSV o Excel.
