# Plan técnico inicial

Estado: borrador; se detallará tras resolver decisiones de dominio.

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

1. Resolver preguntas pendientes de SPEC-001.
2. Verificar la versión de Flet y la ruta de empaquetado para Android/iOS.
3. Aprobar método de costeo, esquema y reglas financieras.
4. Crear estructura de app, entorno y migraciones.
5. Implementar productos genéricos, clientes e inventario de apertura.
6. Implementar compras pagadas y gastos separados.
7. Implementar ventas de contado y en abonos, con precios ajustables.
8. Implementar pagos parciales, reprogramaciones y ajustes auditables.
9. Implementar cartera ordenada por vencimiento.
10. Implementar indicadores con fórmulas acordadas.
11. Implementar exportación, respaldo y restauración.
12. Verificar flujo de trabajo en Android e iOS.

## Bloqueos antes de implementación

Costeo, ajustes por mora, devoluciones/cancelaciones/descuentos, fórmulas financieras, reglas de clientes y alcance de exportación/respaldo.
