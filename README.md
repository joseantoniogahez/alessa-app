# Alessa

Alessa es una app móvil dirigida inicialmente a vendedoras independientes, con soporte para perfumes y otros productos.

## MVP

App Android/iOS con Flet y Python, standalone y offline. SQLite local almacena productos, clientes, inventario, compras pagadas, gastos, ventas de contado o en abonos, pagos, cartera e indicadores. El envío se registra como gasto separado del costo unitario.

Los precios predeterminados de contado y en abonos se pueden modificar al registrar la venta. También podrá actualizarse el importe acordado si una venta de contado se retrasa y debe pasar al precio en abonos. El historial de pagos y ajustes se conserva.

## Documentación

- [Reglas técnicas de desarrollo](docs/technical-rules.md)
- [Resumen de producto](docs/product-brief.md)
- [Proceso Spec-Driven Development](docs/spec-driven-development.md)
- [SPEC-001](specs/001-standalone-sales/spec.md)
- [Modelo de datos](specs/001-standalone-sales/data-model.md)
- [Plan](specs/001-standalone-sales/plan.md)
- [Tareas](specs/001-standalone-sales/tasks.md)
- [Instrucciones para Codex](AGENTS.md)

## Entorno de desarrollo

Consulta [T-014](specs/001-standalone-sales/plan.md#entorno-reproducible--t-014) para instalar las dependencias bloqueadas y activar los hooks de Git. Abre la app local con `uv run --locked flet run src/main.py`.

## Excel y respaldos

Abre **Estadísticas** o **Respaldos** desde el menú inferior. Si la sección está oculta, búscala en `…`.

- En **Estadísticas**, aplica las fechas con **Consultar periodo** y selecciona **Exportar periodo a Excel**. El archivo incluye **Resumen** con los siete indicadores y **Detalle** con las operaciones que componen cada total.
- En **Respaldos**, selecciona **Guardar respaldo SQLite** para guardar una copia de los datos e historiales. Para recuperarla, elige el archivo con **Elegir respaldo para restaurar**. Cuando Alessa valide la copia, confirma con **Restaurar**.
- Después de restaurar, **Guardar copia anterior** permite exportar los datos que estaban en el dispositivo antes del reemplazo. Guarda los respaldos en una ubicación privada.

## Trabajo con GenAI y Codex

El usuario dirige el producto y aprueba las reglas de negocio. Codex propone, implementa y revisa cambios con base en especificaciones versionadas. Cada cambio sigue descubrimiento, especificación, revisión, aprobación, planificación, implementación y verificación. No se inventan reglas financieras para resolver ambigüedades.

## Privacidad

El repositorio es público. No incluir datos reales de clientes, ventas, respaldos ni secretos en Git. En el MVP, los datos del negocio se guardan en el dispositivo. La app debe incluir reportes descargables en Excel, respaldo y restauración antes de considerarse lista para uso real.

## Estado

SPEC-001, el diseño SQLite y el plan técnico están aprobados. El esqueleto Flet está disponible y las funciones del MVP siguen en implementación.
