# ADR-002 · Persistencia local del MVP

Estado · Accepted
Fecha · 2026-12-04

## Contexto

El MVP opera sin conexión y debe conservar existencias, costos históricos y abonos corregidos. T-002 revisó el [modelo de datos](../../specs/001-standalone-sales/data-model.md), y T-003 aprobó el [plan y sus verificaciones](../../specs/001-standalone-sales/plan.md).

## Decisión y consecuencias

- Versionar el esquema SQLite y ejecutar cada migración en una transacción. Usar el identificador de aplicación y la versión del esquema para validar respaldos antes de restaurarlos.
- Conservar asignaciones y estimaciones históricas. Usar una vista de costo vigente que identifique costos pendientes y referencias a compras elegibles.
- Guardar los pagos originales y sus correcciones como filas vinculadas. La última revisión alimenta saldos y reportes. Registrar el pago inicial de cero para conservar su fecha.
- Guardar en una sola transacción los efectos de ventas, abonos, ajustes y vencimientos. Usar una clave de operación para evitar efectos duplicados por reintentos.
- Guardar fechas de negocio en America/Mexico_City e instantes de auditoría en UTC.

- Añadir eventos de cancelación, reembolso y restauración y movimientos compensatorios. La migración v5 preserva las filas originales y distingue estimaciones y asignaciones legadas no elegibles. Cuando la confirmación previa tiene un lote elegible, recupera el costo real con la fecha de confirmación registrada.
