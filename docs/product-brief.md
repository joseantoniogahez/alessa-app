# Resumen de producto: Nenia (nombre provisional)

**Frase propuesta:** “Nenia — tu negocio en orden.”

## Problema y visión

Vendedoras independientes necesitan llevar productos, costo de compra, gastos, existencias, ventas, cobros y abonos. Algunas ventas se pagan días después o en varios abonos. La app inicia con perfumes, pero debe permitir administrar otros productos y operar sin internet.

## Usuarios

MVP para una vendedora desde su teléfono. Enfoque inicial: las llamadas “Nenis”. No se incluye multiusuario.

## Alcance del MVP

- Catálogo genérico por nombre, con precios predeterminados de contado y en abonos.
- Inventario inicial opcional y movimientos por compras/ventas.
- No bloquear ventas por inventario insuficiente; mostrar advertencia y diferencia.
- Compras recibidas y pagadas, con costo unitario por producto.
- Envío y otros gastos registrados por separado del costo unitario.
- Clientes con nombre y teléfono.
- Ventas de contado pagadas, pendientes o parcialmente pagadas.
- Ventas en abonos, pago inicial fechado (puede ser cero), abonos variables y reprogramación del siguiente cobro.
- Ajuste auditable del precio acordado cuando una venta de contado se retrasa y pasa al precio en abonos.
- Inicio con cobros ordenados por fecha.
- Estadísticas por periodo con fórmulas visibles.
- Exportación descargable CSV o Excel.
- Persistencia SQLite local y operación offline.

## Fuera de alcance inicial

Servidor, SaaS, cuentas, sincronización, multiusuario, cuentas por pagar, pagos electrónicos, facturación fiscal, notificaciones push y contabilidad fiscal completa.

## Éxito

La usuaria registra compras/gastos, vende, cobra, consulta existencias y cartera, revisa indicadores y exporta sus datos sin depender de internet.

## Privacidad

El código está en un repo público, pero nunca se subirán datos reales de clientes, operaciones, exportaciones ni secretos. La información comercial reside en el dispositivo.
