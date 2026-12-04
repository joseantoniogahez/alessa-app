# Plan técnico inicial

Estado: borrador; incorpora las decisiones confirmadas hasta D-036.

Aplicar las [reglas técnicas](../../docs/technical-rules.md). Al preparar el entorno, registrar versiones compatibles, comandos de instalación y validación, dependencias bloqueadas y alcance de cobertura en T-014.

## Direcciones técnicas candidatas

- Flet para Android/iOS, con Python.
- Separación entre UI, lógica de negocio y acceso a datos SQLite.
- Migraciones SQLite versionadas.
- Dinero en centavos enteros.
- Movimientos de inventario y ledger de pagos/ajustes con historial.
- Zona horaria inicial America/Mexico_City.
- No versionar bases de datos, archivos exportados ni datos reales.
- Diseñar el dominio local con posibilidad de sumar una API en etapa posterior, sin incluir servidor en el MVP.

## Secuencia propuesta

1. Revisar SPEC-001 y vincular las preguntas pendientes con las tareas que dependen de ellas.
2. Verificar la versión de Flet y la ruta de empaquetado para Android/iOS.
3. Diseñar el esquema local para FIFO, faltantes y ajustes auditables con las reglas aprobadas.
4. Crear estructura de app, entorno y migraciones.
5. Implementar productos genéricos, clientes e inventario de apertura opcional con costo unitario requerido y visualización de faltantes.
6. Implementar compras pagadas por lote y gastos con nombre e importe, con envío separado.
7. Implementar ventas de contado y en abonos, con precios ajustables, costo FIFO, compra provisional para faltantes y sugerencia editable de cobro de contado el mismo día.
8. Implementar pagos parciales, correcciones auditables de abonos, reprogramaciones y ajustes con validación del total y nueva fecha de cobro al reabrir saldo.
9. Implementar cartera ordenada por vencimiento.
10. Implementar indicadores con fórmulas acordadas, fecha mínima entre registros y recálculo del periodo original ante ajustes.
11. Implementar reportes en Excel con resumen y detalle aprobados, respaldo y restauración. Generar el respaldo en SQLite y verificar la recuperación de datos e historiales.
12. Verificar flujo de trabajo en Android e iOS.

## Respaldo y restauración

Estado · Aprobado.

- Crear un archivo SQLite descargable, por ejemplo `alessa-respaldo-2026-12-04.sqlite3`, mediante la API de respaldo de SQLite. La copia incluye los datos locales, los historiales y la versión del esquema. [API de respaldo de SQLite](https://www.sqlite.org/backup.html)
- Restaurar desde un archivo elegido por la vendedora. Verificar en una copia temporal que sea una base de Alessa, que su esquema sea compatible y que pasen las comprobaciones de integridad y claves foráneas. Aplicar las migraciones necesarias a esa copia. [Comprobaciones de SQLite](https://www.sqlite.org/pragma.html#pragma_integrity_check)
- Pedir confirmación antes de reemplazar los datos locales, conservar una copia previa y mantener la base actual si la restauración falla. El flujo funciona sin conexión.

## Pendientes de diseño

Resolver en las tareas correspondientes las [decisiones pendientes del modelo](data-model.md#decisiones-pendientes-de-modelo).
