# ADR-002 · Persistencia local del MVP

Estado · Accepted
Fecha · 2026-12-04

## Contexto

El MVP opera sin conexión y debe conservar existencias, costos históricos y abonos corregidos. T-002 revisó el [modelo de datos](../../specs/001-standalone-sales/data-model.md), y T-003 aprobó el [plan y sus verificaciones](../../specs/001-standalone-sales/plan.md).

## Decisión y consecuencias

- Versionar el esquema SQLite y ejecutar cada migración en una transacción. Usar el identificador de aplicación y la versión del esquema para validar respaldos antes de restaurarlos.
- Conservar asignaciones de costo FIFO por partida de venta, incluidos los costos provisionales históricos. Las compras reales ajustan la disponibilidad al recibir unidades y se registran por separado de las compras provisionales que siguen pendientes.
- Guardar los pagos originales y sus correcciones como filas vinculadas. La última revisión alimenta saldos y reportes. Registrar el pago inicial de cero para conservar su fecha.
- Guardar en una sola transacción los efectos de ventas, abonos, ajustes y vencimientos. Usar una clave de operación para evitar efectos duplicados por reintentos.
- Guardar fechas de negocio en America/Mexico_City e instantes de auditoría en UTC.
