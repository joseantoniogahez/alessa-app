# Tareas de SPEC-001

Estado: descubrimiento; implementación no iniciada.

## Descubrimiento

- [x] D-001 Enfocar inicialmente en vendedoras independientes y permitir otros productos.
- [x] D-002 Distinguir productos por nombre.
- [x] D-003 No bloquear ventas por inventario insuficiente.
- [x] D-004 Separar envío del costo unitario y registrarlo como gasto.
- [x] D-005 Marcar compras como pagadas; sin cuentas por pagar.
- [x] D-006 Identificar clientes por nombre y teléfono.
- [x] D-007 Permitir pagos parciales de contado.
- [x] D-008 No permitir pagos mayores al saldo; cambio por demora va como ajuste de precio.
- [x] D-009 Precios de producto son predeterminados y editables por venta.
- [x] D-010 Pago inicial con fecha y posibilidad de cero; abonos reprogramables.
- [x] D-011 Sugerir fecha de cobro de contado hasta tres días después.
- [x] D-012 Incluir gastos, descuentos, devoluciones y cancelaciones en alcance, reglas pendientes.
- [x] D-013 Zona horaria México fija al inicio, con opción futura de configuración.
- [x] D-014 Incluir exportación descargable CSV o Excel.
- [x] D-015 Nombre confirmado: Alessa.
- [ ] D-016 Definir regla de costo de venta.
- [ ] D-017 Definir aplicación del cambio de precio por demora.
- [ ] D-018 Especificar descuentos, devoluciones y cancelaciones.
- [ ] D-019 Aprobar categorías de gastos y obligatoriedad de teléfono.
- [ ] D-020 Definir indicadores y fórmulas.
- [ ] D-021 Elegir CSV, XLSX o ambos, contenidos y respaldo/restauración.
- [ ] D-022 Definir inventario inicial, stock negativo visible y nombres duplicados.
- [ ] D-023 Confirmar regla exacta de fecha sugerida para cobro de contado.

## Diseño técnico

- [x] Documentar las [reglas técnicas](../../docs/technical-rules.md) y el flujo para Codex.
- [ ] T-014 Configurar entorno reproducible, Ruff, mypy, pytest, cobertura y hooks según el plan. Documentar comandos y acordar umbrales.

- [ ] T-001 Validar Flet y empaquetado Android/iOS.
- [ ] T-002 Aprobar arquitectura SQLite, migraciones, costeo y fechas.
- [ ] T-003 Aprobar plan y verificaciones.

## Implementación después de aprobar la especificación

- [ ] T-004 Crear esqueleto Flet.
- [ ] T-005 Implementar dinero, fechas y dominio con pruebas.
- [ ] T-006 Implementar productos, clientes, inventario y movimientos.
- [ ] T-007 Implementar compras pagadas y gastos.
- [ ] T-008 Implementar ventas de contado y en abonos.
- [ ] T-009 Implementar pagos, reprogramaciones y ajustes de precio.
- [ ] T-010 Implementar cartera ordenada.
- [ ] T-011 Implementar estadísticas aprobadas.
- [ ] T-012 Implementar exportación y respaldo.
- [ ] T-013 Verificar en Android e iOS.
