# Resumen de producto: Alessa

**Nombre:** Alessa, inspirado en Alejandra.

## Problema y visión

Vendedoras independientes necesitan llevar productos, costo de compra, gastos, existencias, ventas, cobros y abonos. Algunas ventas se pagan días después o en varios abonos. La app inicia con perfumes, pero debe permitir administrar otros productos y operar sin internet.

## Usuarios

MVP para una vendedora desde su teléfono. Enfoque inicial: vendedoras independientes. No se incluye multiusuario.

## Alcance del MVP

- Catálogo genérico por nombre único, con la presentación en el nombre cuando varíe. Precios predeterminados de contado y en abonos.
- Inventario inicial opcional con costo unitario requerido al capturarlo, y movimientos por compras/ventas.
- No bloquear ventas por inventario insuficiente; advertir y, si el saldo es negativo, mostrar 0 disponibles y el faltante registrado. Registrar las unidades faltantes con costo pendiente. Al vincular una compra real con recepción elegible, actualizar el costo y conservar el historial.
- Compras recibidas y pagadas, con costo unitario por lote y asignación FIFO a las ventas.
- Gastos con nombre e importe, con envío separado del costo unitario y desglosado en los reportes.
- Clientes con nombre y teléfono opcional.
- Ventas de contado pagadas, pendientes o parcialmente pagadas. Sugerir hoy en la zona horaria del negocio y admitir cualquier fecha de cobro.
- Ventas en abonos, pago inicial fechado (puede ser cero), abonos variables y reprogramación del siguiente cobro.
- Ajuste auditable del total cuando una venta de contado se retrasa y pasa al precio en abonos. Reducciones de precio antes de cerrar la venta y después de recibir pagos.
- Inicio muestra Próximos cobros ordenados por fecha. El menú inferior se adapta al ancho de pantalla y agrupa los demás accesos bajo `…` cuando hace falta espacio.
- Estadísticas por periodo con rentabilidad, flujo de efectivo y fórmulas visibles. La cartera muestra el saldo global de ventas abiertas.
- Cancelaciones de ventas con reversión de existencias, cierre de cobros y reembolso auditable, y cancelación reversible de compras sin dependencias.
- Reportes descargables en Excel con resumen y detalle, respaldo y restauración.
- Persistencia SQLite local y operación offline.

## Fuera de alcance inicial

Servidor, SaaS, cuentas, sincronización, multiusuario, cuentas por pagar, pagos electrónicos, facturación fiscal, notificaciones push, contabilidad fiscal completa y devoluciones parciales. La preventa pagada por adelantado y la cancelación de compras con dependencias siguen abiertas en [SPEC-001](../specs/001-standalone-sales/spec.md#preguntas-abiertas).

## Éxito

La usuaria registra compras/gastos, vende, cobra, consulta existencias y cartera, revisa indicadores y exporta sus datos sin depender de internet.

## Privacidad

El código está en un repo público, pero nunca se subirán datos reales de clientes, operaciones, exportaciones ni secretos. La información comercial reside en el dispositivo.
