# Tareas de SPEC-001

Estado · Revisión financiera y cancelaciones. Se conserva la evidencia del piloto anterior.

## Descubrimiento

- [x] D-001 Enfocar inicialmente en vendedoras independientes y permitir otros productos.
- [x] D-002 Distinguir productos por nombre.
- [x] D-003 No bloquear ventas por inventario insuficiente.
- [x] D-004 Separar envío del costo unitario y registrarlo como gasto.
- [x] D-005 Marcar compras como pagadas; sin cuentas por pagar.
- [x] D-006 Identificar clientes por nombre, con teléfono opcional según D-019.
- [x] D-007 Permitir pagos parciales de contado.
- [x] D-008 No permitir pagos mayores al saldo; cambio por demora va como ajuste de precio.
- [x] D-009 Precios de producto son predeterminados y editables por venta.
- [x] D-010 Pago inicial con fecha y posibilidad de cero; abonos reprogramables.
- [x] D-011 Sugerir una fecha editable de contado según D-041.
- [x] D-012 Incluir gastos y reducciones de precio según D-018 y D-019.
- [x] D-013 Zona horaria México fija al inicio, con opción futura de configuración.
- [x] D-014 Incluir reportes descargables en Excel según D-021.
- [x] D-015 Nombre confirmado: Alessa.
- [x] D-016 Asignar costo por FIFO, usando primero las unidades compradas primero.
- [x] D-017 Aplicar el nuevo precio en abonos al total y conservar los pagos recibidos.
- [x] D-018 Permitir reducciones durante la captura y después de recibir pagos.
- [x] D-019 Registrar gastos con nombre e importe, sin categorías. El teléfono del cliente es opcional.
- [x] D-020 Decisión histórica sustituida por D-038.
- [x] D-021 Exportar reportes en Excel e incluir respaldo y restauración. El formato se confirma en D-035.
- [x] D-022 Permitir omitir inventario inicial. Mostrar 0 disponibles y el faltante cuando el saldo sea negativo. Exigir nombres únicos con la presentación en el nombre cuando varíe.
- [x] D-023 Decisión histórica sustituida por D-041.

- [x] D-024 Mantener el catálogo sin categoría ni código de producto en el MVP.
- [x] D-025 Decisión histórica sustituida por D-039.
- [x] D-026 Aplicar las reducciones al total de la venta. Aplicar la validación y reapertura de cartera de D-032.
- [x] D-027 Recalcular estadísticas con los datos vigentes y sugerir la fecha más antigua de las operaciones y sus eventos efectivos.
- [x] D-028 Incluir una hoja de resumen y otra de detalle en Excel según FR-032.
- [x] D-029 Comparar nombres en minúsculas y conservar la escritura original.
- [x] D-030 Exigir costo unitario al capturar inventario inicial.
- [x] D-031 Decisión histórica sustituida por D-039.
- [x] D-032 Rechazar un total menor a lo cobrado. Corregir primero cualquier abono mal registrado. Solicitar nueva fecha de cobro si el ajuste reabre el saldo de una venta liquidada.

- [x] D-033 Crear automáticamente la compra provisional a partir de la venta y permitir confirmar o modificar su costo en Compras.
- [x] D-034 Corregir importe y, si corresponde, fecha de recepción de un abono. Conservar el historial y recalcular saldo e indicadores.
- [x] D-035 Respaldar y restaurar con un archivo SQLite según el [flujo aprobado](plan.md#respaldo-y-restauración).
- [x] D-036 Decisión histórica sustituida por D-039.

- [x] D-037 Decisión histórica sustituida por D-039.

## Diseño técnico

- [x] Documentar las [reglas técnicas](../../docs/technical-rules.md) y el flujo para Codex.
- [x] T-014 Configurar entorno reproducible, Ruff, mypy, pytest, cobertura y hooks. Umbral financiero de 100 % aprobado y comprobado con casos temporales. [Configuración y evidencia](plan.md#entorno-reproducible--t-014)

- [x] T-001A Validar Flet y empaquetado en Android (NFR-005). APK instalado y persistencia sin conexión comprobada en emulador. [Evidencia](plan.md#validación-de-empaquetado--t-001)
- [x] T-001B Validar empaquetado en iOS (NFR-005). App sin firma instalada en simulador y persistencia comprobada con conexiones externas restringidas en Python. [Evidencia](plan.md#validación-de-empaquetado--t-001)
- [x] T-002 Aprobar el [diseño SQLite](data-model.md) de migraciones, fechas, lotes FIFO, compras provisionales y pagos auditables.
- [x] T-003 Aprobar [SPEC-001](spec.md), el [plan técnico y sus verificaciones](plan.md).

## Implementación

- [x] T-004 Crear y ejecutar el esqueleto Flet. [Comando y evidencia](plan.md#esqueleto-flet--t-004)
- [x] T-005 Implementar dinero, fechas y reglas base de saldo con pruebas (NFR-003, FR-016, FR-019, FR-021 a FR-023 y FR-033). Dominio financiero al 100 % de líneas y ramas. [Evidencia](plan.md#dominio-base--t-005)
- [x] T-006 Implementar productos, teléfono opcional, inventario inicial opcional con costo requerido y visualización de movimientos y faltantes (FR-001, FR-002, FR-004, FR-007 y FR-013). La venta con faltantes corresponde a T-008. [Evidencia](plan.md#catálogo-e-inventario-inicial--t-006)
- [x] T-007 Implementar compras pagadas con lotes y gastos con nombre e importe, con envío separado, e indicador y confirmación de costo en Compras (FR-006, FR-008 a FR-012). [Evidencia](plan.md#compras-y-gastos--t-007)
- [x] T-008 Registro de ventas inicial, revisado en T-016 y T-017. [Evidencia histórica](plan.md#registro-de-ventas--t-008)
- [x] T-009 Implementar pagos, reprogramaciones y ajustes auditables que recalculan el saldo (FR-019 a FR-023). Verificar el rechazo por debajo de lo cobrado, la corrección previa de importe y fecha de abonos y la solicitud de fecha al reabrir saldo. [Evidencia](plan.md#cobros-y-ajustes--t-009)
- [x] T-010 Implementar cartera ordenada por fecha esperada en Inicio (FR-024 a FR-027). [Evidencia](plan.md#cartera-en-inicio--t-010)
- [x] T-011 Indicadores iniciales, revisados en T-021. [Evidencia histórica](plan.md#estadísticas-por-periodo--t-011)
- [x] T-012 Implementar reportes XLSX con resumen y detalle, respaldo y restauración (FR-032, FR-034). Verificar apertura del Excel, recuperación de datos e historiales desde SQLite y conservación de los datos actuales si la restauración falla. [Evidencia](plan.md#excel-y-respaldos--t-012)
- [x] T-015 Adaptar el menú inferior al ancho disponible y dejar Próximos cobros como contenido de Inicio (FR-035 y FR-036). Verificar el orden, los destinos bajo `…`, la selección al cambiar el ancho y el acceso al detalle de cobro. [Especificación](spec.md#menú-inferior-e-inicio) · [Evidencia](plan.md#menú-inferior-adaptable--t-015)

## Validación móvil y piloto

- [x] T-013A Verificar el circuito del MVP en emulador Android sin conexión después de T-015. [Evidencia](plan.md#android--t-013a)
- [x] T-013B Compilar e instalar el MVP en simulador iOS, comprobar Inicio y verificar que SQLite conserva los datos tras reiniciar. [Evidencia](plan.md#compilación-y-arranque-en-ios--t-013b)
- [ ] T-013C Completar el recorrido interactivo del MVP en iOS con desconexión total, incluidos los selectores de exportación y restauración. Aplazada hasta contar con un iPhone o un simulador con la red aislada. [Circuito de verificación](plan.md#circuito-móvil-sin-conexión--t-013)

## Revisión financiera y cancelaciones

D-038 a D-043 confirmadas en [ADR-001](../../docs/adr/001-reglas-del-mvp.md). Criterios en el [plan](plan.md#revisión-financiera-y-cancelaciones).

- [x] T-016 · Fecha de cobro de contado.
- [x] T-017 · Costos pendientes, compra real y migración.
- [x] T-018 · Original y ajustes completos en reportes.
- [x] T-019 · Cancelación y reembolso de ventas.
- [x] T-020 · Cancelación reversible de compras sin dependencias.
- [x] T-021 · Rentabilidad, efectivo, detalle y XLSX.
- [ ] T-022 · Bloqueada. Compras con dependencias.
- [ ] T-023 · Pendiente de decisión. Preventa pagada por adelantado.
- [ ] T-024 · Windows verificado. Android con evidencia parcial en emulador. El recorrido completo en Android, iOS y los dispositivos físicos quedan pendientes. [Evidencia](plan.md#evidencia-de-la-revisión)
