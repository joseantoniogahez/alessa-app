# Nenia

**Nenia — tu negocio en orden.** Nombre provisional para una app móvil dirigida inicialmente a vendedoras independientes (“nenis”), con soporte para perfumes y otros productos.

## MVP

App Android/iOS con Flet y Python, standalone y offline. SQLite local almacena productos, clientes, inventario, compras pagadas, gastos, ventas de contado o en abonos, pagos, cartera e indicadores. El envío se registra como gasto separado del costo unitario.

Los precios predeterminados de contado y en abonos se pueden modificar al registrar la venta. También podrá actualizarse el importe acordado si una venta de contado se retrasa y debe pasar al precio en abonos. El historial de pagos y ajustes se conserva.

## Documentación

- Resumen de producto: docs/product-brief.md
- Proceso Spec-Driven Development: docs/spec-driven-development.md
- SPEC-001: specs/001-standalone-perfume-sales/spec.md
- Modelo de datos: specs/001-standalone-perfume-sales/data-model.md
- Plan: specs/001-standalone-perfume-sales/plan.md
- Tareas: specs/001-standalone-perfume-sales/tasks.md
- Instrucciones para Codex: AGENTS.md

## Trabajo con GenAI y Codex

El usuario dirige el producto y aprueba las reglas de negocio. Codex propone, implementa y revisa cambios con base en especificaciones versionadas. Cada cambio sigue descubrimiento, especificación, revisión, aprobación, planificación, implementación y verificación. No se inventan reglas financieras para resolver ambigüedades.

## Privacidad

El repositorio es público. No incluir datos reales de clientes, ventas, respaldos ni secretos en Git. En el MVP, los datos del negocio se guardan en el dispositivo. La app debe incluir exportación descargable antes de considerarse lista para uso real.

## Estado

La documentación está en descubrimiento. SPEC-001 sigue en borrador; quedan por definir costeo de ventas, ajustes por demora, devoluciones/cancelaciones/descuentos y fórmulas estadísticas.
