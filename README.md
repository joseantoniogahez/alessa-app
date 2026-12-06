# Alessa

Alessa es una app móvil dirigida inicialmente a vendedoras independientes, con soporte para perfumes y otros productos.

## MVP

App Android/iOS con Flet y Python, standalone y offline. SQLite local almacena productos, clientes, inventario, compras pagadas, gastos, ventas de contado o en abonos, pagos, cartera e indicadores. El envío se registra como gasto separado del costo unitario.

Los precios predeterminados de contado y en abonos se pueden modificar al registrar la venta. También se puede actualizar el importe acordado si una venta de contado se retrasa y debe pasar al precio en abonos. El historial de pagos y ajustes se conserva.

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
- Después de restaurar, **Guardar copia anterior** permite exportar los datos que estaban en el dispositivo antes del reemplazo. Alessa dispone de un solo espacio para esa copia. Si quieres conservarla, expórtala antes de intentar otra restauración.

## Trabajo con GenAI y Codex

El usuario dirige el producto y aprueba las reglas de negocio. Codex propone, implementa y revisa cambios con base en especificaciones versionadas. Cada cambio sigue descubrimiento, especificación, revisión, aprobación, planificación, implementación y verificación. No se inventan reglas financieras para resolver ambigüedades.

## Privacidad

El repositorio es público. Los datos del negocio se guardan en el dispositivo. Guarda los XLSX y los respaldos en una ubicación privada. Los respaldos incluyen los historiales y los datos del catálogo y de la clientela. Reporta incidencias con ejemplos ficticios o anonimizados, sin subir archivos con datos reales a Git.

## Estado

El desarrollo del MVP queda en pausa durante las pruebas con vendedoras independientes. Android se verificó sin conexión en emulador y es el destino del piloto en teléfonos. En iOS se comprobaron el arranque y la persistencia en simulador. El recorrido completo en iOS con desconexión total queda aplazado hasta disponer de un entorno de prueba adecuado. [Plan y evidencia](specs/001-standalone-sales/plan.md#circuito-móvil-sin-conexión--t-013)

El APK de depuración para el piloto se genera en `build/pilot-android/app-debug.apk` para teléfonos Android con `arm64-v8a`. Antes de capturar datos reales, prueba la instalación, el guardado y la restauración con un registro ficticio en el teléfono. Guarda una copia SQLite fuera del dispositivo antes de desinstalar la app o borrar su almacenamiento. El XLSX sirve para consultar las cifras. Para recuperar los datos de Alessa usa el archivo SQLite. [Compilación y verificación del APK](specs/001-standalone-sales/plan.md#preparación-del-piloto-android)
