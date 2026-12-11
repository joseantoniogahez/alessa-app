# Alessa

Alessa es una app móvil dirigida inicialmente a vendedoras independientes, con soporte para perfumes y otros productos.

## MVP

App Android/iOS con Flet y Python, standalone y offline. SQLite local almacena productos, clientes, inventario, compras pagadas, gastos, ventas de contado o en abonos, pagos, cartera e indicadores. El envío se registra como gasto separado del costo unitario.

Los precios predeterminados de contado y en abonos se pueden modificar al registrar la venta. En una venta ya guardada, cada ajuste queda junto al precio original y al historial de pagos. Cuando queda saldo de contado, la fecha de cobro sugerida es hoy en America/Mexico_City y se puede editar.

## Documentación

- [Manual de usuario ilustrado](docs/manual/index.html)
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

- En **Estadísticas**, elige las fechas con **Consultar periodo** y selecciona **Exportar periodo a Excel**. Las hojas **Resumen** y **Detalle** muestran rentabilidad, efectivo y cartera, con los precios originales, ajustes, costos pendientes, cancelaciones y reembolsos que explican las cifras. El saldo **Por cobrar** abarca todas las ventas abiertas.
- En **Respaldos**, selecciona **Guardar respaldo SQLite** para guardar una copia de los datos e historiales. Para recuperarla, elige el archivo con **Elegir respaldo para restaurar**. Cuando Alessa valide la copia, confirma con **Restaurar**. Las copias compatibles de esquemas anteriores se actualizan antes de reemplazar la base. El respaldo conserva costos, ajustes, pagos, reembolsos y cambios de estado.
- Después de restaurar, **Guardar copia anterior** permite exportar los datos que estaban en el dispositivo antes del reemplazo. Alessa dispone de un solo espacio para esa copia. Si quieres conservarla, expórtala antes de intentar otra restauración.

## Costos y cancelaciones

- En una venta con faltantes, las unidades sin lote elegible quedan con **Costo pendiente**. Confirma la compra real en **Compras**, o vincula un lote ya registrado desde **Detalle de venta**. Solo una recepción en la fecha de venta o antes aporta costo a esa venta.
- Desde **Detalle de venta**, usa **Cancelar venta** para cerrar los cobros y revertir la salida. Si ya devolviste el dinero, registra el reembolso al cancelar. También puedes registrarlo después, con la fecha en que lo devolviste.
- Desde **Compras**, puedes cancelar y restaurar registros sin dependencias. En una compra pagada, confirma que su desembolso se anuló o se recuperó al cancelar, o que volvió a quedar pagado al restaurar. Las compras con unidades vendidas, costeadas, aplicadas a faltantes o con envío asociado quedan pendientes de la regla de producto.

## Trabajo con GenAI y Codex

El usuario dirige el producto y aprueba las reglas de negocio. Codex propone, implementa y revisa cambios con base en especificaciones versionadas. Cada cambio sigue descubrimiento, especificación, revisión, aprobación, planificación, implementación y verificación. No se inventan reglas financieras para resolver ambigüedades.

## Privacidad

El repositorio es público. Los datos del negocio se guardan en el dispositivo. Guarda los XLSX y los respaldos en una ubicación privada. Los respaldos incluyen los historiales y los datos del catálogo y de la clientela. Reporta incidencias con ejemplos ficticios o anonimizados, sin subir archivos con datos reales a Git.

## Estado

La evidencia del piloto anterior y la de la revisión financiera se registran en el plan. El recorrido completo de iOS sin conexión sigue pendiente. [Plan y evidencia](specs/001-standalone-sales/plan.md#revisión-financiera-y-cancelaciones)

El APK de depuración para el piloto se genera en `build/pilot-android/app-debug.apk` para teléfonos Android con `arm64-v8a`. Antes de capturar datos reales, prueba la instalación, el guardado y la restauración con un registro ficticio en el teléfono. Guarda una copia SQLite fuera del dispositivo antes de desinstalar la app o borrar su almacenamiento. El XLSX sirve para consultar las cifras. Para recuperar los datos de Alessa usa el archivo SQLite. [Compilación y verificación del APK](specs/001-standalone-sales/plan.md#preparación-del-piloto-android)
