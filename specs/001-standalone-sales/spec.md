# SPEC-001: Control standalone de ventas e inventario

- Estado: Approved
- Avance del MVP: [revisión financiera y cancelaciones](tasks.md#revisión-financiera-y-cancelaciones).
- Fecha: 2026-12-04
- Nombre de la app: Alessa, inspirado en Alejandra.
- Plataformas: Android e iOS
- Cliente: Flet / Python
- Persistencia: SQLite local
- Moneda inicial: MXN
- Zona horaria por defecto: America/Mexico_City; configurable en diseño, sin opción visible de cambio en las primeras versiones.

## Objetivo

Permitir a vendedoras independientes controlar productos, compras pagadas, gastos, inventario, ventas, cobros y resultados desde una app móvil offline. El catálogo no se limita a perfumes.

## Historias de usuario

- Registrar cualquier producto por nombre y sus dos precios habituales.
- Capturar costo de compra y gasto de envío por separado.
- Registrar una venta aunque el inventario previo esté incompleto.
- Registrar clientes por nombre, con teléfono opcional.
- Ver cuentas pendientes y próximos cobros en orden de fecha.
- Registrar pagos parciales y cambiar fechas esperadas.
- Consultar y exportar datos e indicadores del negocio.

## Requisitos funcionales

### Productos e inventario

- FR-001: Crear y editar productos genéricos con nombre único, comparado en minúsculas y mostrado con su escritura original, sin categoría ni código de producto en el MVP. Incluir la presentación en el nombre cuando varíe.
- FR-002: Guardar precio predeterminado de contado y precio predeterminado en abonos.
- FR-003: Permitir modificar el precio aplicado por operación, sin cambiar los valores predeterminados del producto.
- FR-004: Permitir captura opcional de inventario inicial y exigir costo unitario cuando se registren unidades de apertura.
- FR-005: No bloquear ventas cuando la existencia sea insuficiente; advertir y registrar el faltante. Si el saldo registrado es negativo, mostrar 0 disponibles y el faltante cuando se consulte o se necesite para vender.
- FR-006: Guardar costo de compra por partida/lote para asignar costo mediante FIFO. El envío no se integra al costo unitario.
- FR-007: Consultar movimientos y existencia registrada.

### Compras y gastos

- FR-008: Registrar compra recibida con fecha, partidas, producto, cantidad y costo unitario.
- FR-009: Las compras recibidas se consideran pagadas. La venta con faltantes genera un registro «Por confirmar», sin recepción ni desembolso. Compras permite registrar el costo, la recepción y el pago efectivos cuando se confirma una compra real. Desde el detalle de venta también se puede vincular un costo pendiente con lotes de compras elegibles ya registradas. El MVP carece de cuentas por pagar.
- FR-010: Registrar envío como gasto separado, vinculado opcionalmente con una compra. Envío gratis equivale a cero.
- FR-011: Registrar otros gastos con nombre e importe, sin categorías. Conservar la fecha de pago para los reportes.
- FR-012: Mantener compra y gasto como conceptos distintos para no duplicar el envío.

### Clientes, ventas y pagos

- FR-013: Registrar clientes con nombre y teléfono opcional.
- FR-014: Registrar venta con cliente, fecha, partidas, cantidades, precio y costo FIFO de lotes recibidos a más tardar el día de la venta. Si faltan lotes elegibles, registrar la venta y señalar las unidades con costo pendiente.
- FR-015: Guardar modalidad contado/abonos y precio total acordado. El precio predeterminado correspondiente puede modificarse durante la venta.
- FR-016: Contado admite pago total, parcial o pendiente. Cuando queda saldo, prellenar la fecha de cobro con hoy en la zona horaria del negocio. Admitir cualquier fecha, sin límite máximo, regla de mora ni cargo automático.
- FR-017: Venta en abonos registra pago inicial con fecha; el importe puede ser cero.
- FR-018: Venta en abonos requiere fecha del próximo abono. El monto esperado es opcional e informativo.
- FR-019: Registrar cada pago con fecha real e importe. Puede diferir del monto esperado.
- FR-020: Si un pago no liquida la cuenta, solicitar una nueva fecha esperada; preservar las fechas anteriores.
- FR-021: Rechazar pagos mayores al saldo vigente. Si una venta de contado se demora, la vendedora puede aplicar el nuevo precio en abonos al total de la venta. Conservar los pagos y recalcular el saldo. La vendedora puede reducir el precio durante la captura y también después de recibir pagos. Cada cambio posterior al registro se guarda como ajuste auditable. Rechazar un total menor a lo efectivamente cobrado. Para ajustar si hay un abono mal capturado, primero corregir el abono y conservar su historial. La corrección permite cambiar el importe y, cuando corresponda, la fecha de recepción. Recalcular el saldo y los reportes con el importe y la fecha corregidos, contando el abono una sola vez.
- FR-022: Al llegar el saldo a cero, marcar liquidada y retirar de cartera pendiente. Si un ajuste al total vuelve a dejar saldo en una venta liquidada, solicitar una nueva fecha de cobro y reincorporar la venta a cartera.
- FR-023: Preservar precio original, pagos, cambios de fecha y todos los ajustes posteriores al precio. Cada ajuste guarda fecha, precio anterior, nuevo, delta y motivo.

### Inicio y cartera

- FR-024: Mostrar pagos de contado pendientes/parciales y abonos próximos de ventas abiertas.
- FR-025: Ordenar por fecha esperada ascendente; vencidos primero.
- FR-026: Mostrar cliente, tipo, fecha, saldo y monto esperado cuando exista.
- FR-027: Distinguir fecha esperada de fecha real de pago.

### Estadísticas y exportación

- FR-028: Seleccionar periodo para estadísticas. Sugerir como inicio la fecha más antigua de las operaciones y sus eventos efectivos.
- FR-029: Calcular los indicadores según las fórmulas de la sección Indicadores.
- FR-030: Separar flujo de efectivo de ventas realizadas.
- FR-031: Permitir explorar operaciones que componen cada total.
- FR-032: Exportar a XLSX el periodo, los indicadores y las operaciones que los componen. Identificar precio original, ajustes, cancelaciones, reembolsos, envío y el historial de costos estimados, pendientes y reales. Omitir teléfonos.
- FR-033: Usar America/Mexico_City al inicio; permitir cambio de zona horaria en una versión futura.

- FR-034: Respaldar SQLite con datos, historiales y versión de esquema. Validar, migrar copias compatibles, conservar una copia de los datos actuales y pedir confirmación antes de reemplazarlos. Funciona sin conexión.
- FR-037: Cancelar una venta con fecha y motivo, detener cobros y vencimientos, y compensar su salida de inventario. Conservar los pagos y registrar en una sola devolución el total cobrado cuando se devuelva, al cancelar o posteriormente. Mientras se concreta, mostrar el reembolso pendiente sin registrarlo en el flujo.
- FR-038: Cancelar y restaurar lógicamente compras con fecha, motivo e historial. En compras pagadas sin dependencias se revierte la entrada y el importe en la fecha de cancelación y se restablecen al restaurar. La vendedora confirma que el dinero se recuperó o se anuló el desembolso al cancelar y que volvió a quedar pagado al restaurar. Consultar las preguntas abiertas para compras con dependencias.

## Requisitos no funcionales

- NFR-001: Captura y consulta principal sin conexión.
- NFR-002: Persistencia después de cerrar y reabrir.
- NFR-003: Dinero en centavos enteros o decimal exacto; no usar float.
- NFR-004: No transmitir datos locales a servicios externos en el MVP.
- NFR-005: Comprobar el empaquetado Android/iOS con la versión elegida de Flet.
- NFR-006: Incluir exportación, respaldo y restauración, y documentar su uso antes del uso con datos reales.
- NFR-007: No almacenar datos reales en el repositorio.

## Reglas de negocio

- BR-001: Cada producto tiene un nombre único. Si cambia la presentación, debe figurar en el nombre.
- BR-002: Inventario insuficiente no impide vender; se muestra advertencia y, si el saldo es negativo, 0 disponibles y la cantidad faltante.
- BR-003: Costo unitario proviene de compra; envío es gasto separado.
- BR-004: Una compra «Por confirmar» carece de recepción y pago. El costo queda pendiente, sin tomar el precio de venta. Al confirmar la compra real vinculada, reconocer su costo si su recepción ocurrió a más tardar el día de la venta. Conservar el valor anterior. Una entrada posterior puede compensar el faltante físico y deja pendiente el costo original.
- BR-005: Los precios de contado y abonos son sugerencias por producto y pueden variar por venta.
- BR-006: Aplicar la sugerencia editable de FR-016 a las ventas de contado.
- BR-007: El pago inicial de crédito tiene fecha y puede ser cero.
- BR-008: Monto esperado no restringe el importe del abono; el saldo sí.
- BR-009: El saldo de una venta abierta equivale al total vigente menos los pagos efectivos.
- BR-010: Pagos, ajustes y reprogramaciones deben conservar historial.
- BR-011: FIFO toma primero los lotes elegibles más antiguos. Las unidades de apertura conservan su costo unitario.
- BR-012: Zona horaria inicial America/Mexico_City, fija para las primeras versiones.
- BR-013: Aplicar las fórmulas y bases de fecha de la sección Indicadores.

## Indicadores

| Indicador | Cálculo |
| --- | --- |
| Ventas del periodo | Precio original más ajustes por fecha de venta, menos el total vigente de cada venta cancelada por fecha de cancelación. |
| Cobrado | Pagos efectivos por fecha de recepción. |
| Reembolsos | Pagos devueltos por fecha de reembolso. |
| Por cobrar | Saldos actuales de todas las ventas abiertas, de cualquier periodo. |
| Compras pagadas netas | Compras por fecha de pago, menos cancelaciones más restauraciones por fecha de evento. |
| Gastos operativos | Envío y otros gastos operativos por fecha de pago. |
| Costo de productos vendidos | Costo real por fecha de venta, con reversión por fecha de cancelación. Mostrar aparte el costo pendiente y el historial de costos estimados. |
| Ganancia bruta | Ventas menos costo de productos vendidos. Parcial mientras queden costos pendientes en el periodo. |
| Ganancia operativa | Ganancia bruta menos gastos operativos. Parcial mientras queden costos pendientes en el periodo. |
| Flujo neto de efectivo | Cobrado menos reembolsos, compras pagadas netas y gastos operativos pagados. |

Los ajustes de precio y las revisiones de costo recalculan el periodo original de venta. El resumen y el XLSX agrupan los indicadores por rentabilidad, efectivo y cartera. Las reversas se registran por fecha de evento. Los costos legados y sus revisiones quedan en el detalle.

Ejemplos en MXN.

- Una venta de $500 con $200 pagados cambia a $600 y luego a $550. Se registran +$100 y −$50 y quedan $350. Una reducción por debajo del cobro requiere antes corregir un pago que se haya capturado mal. Una venta liquidada de $500 ajustada a $600 requiere nueva fecha para el saldo de $100.
- Dos unidades a $150 cada una, una con costo de $90 y la otra pendiente, dan costo confirmado de $90 y ganancia bruta parcial de $210. Una compra real vinculada con recepción elegible y costo de $120 ajusta el costo a $210 y la ganancia a $90. Una recepción posterior deja el costo pendiente.
- Dos lotes de dos unidades a $80 y $100 dan costo FIFO de $260 al vender tres y dejan una unidad de $100.
- Con $600 de ventas, $260 de costo vendido, $200 cobrados, $360 de compras, $30 de envío y $20 de otros gastos, la ganancia bruta es $340, la operativa $290 y el flujo −$210. Con $400 de esa venta y $50 de otra por cobrar, el saldo global es $450.
- Una venta de $500, costo de $300 y $200 cobrados en noviembre se cancela en diciembre y se reembolsa en enero. Noviembre conserva sus cifras. Diciembre registra −$500 de ventas y −$300 de costo, y enero $200 de reembolso. La cartera deja de incluir la venta al cancelar.

## Criterios de aceptación

1. Se pueden registrar productos de distintas presentaciones con nombres diferentes. Se rechaza un nombre duplicado aunque solo cambien las mayúsculas y se puede omitir el inventario inicial. Si se capturan unidades de apertura, se exige su costo unitario.
2. Vender con faltantes registra la operación, advierte y deja costo pendiente, sin compra pagada ni inventario recibido. Una compra real vinculada y elegible actualiza el costo con historial. Una recepción posterior deja el costo pendiente.
3. Compra registra costo unitario y se considera pagada; envío no se suma al producto.
4. Envío aparece separado. Se puede registrar un gasto con nombre e importe, y un cliente con nombre y sin teléfono.
5. Cambiar el precio de una venta no cambia los valores predeterminados del producto.
6. Una venta retroactiva de contado con saldo propone hoy en America/Mexico_City. Acepta cualquier fecha elegida, incluso lejana.
7. Crédito acepta pago inicial cero, pagos variables y reprogramación de fecha.
8. Se puede reducir el precio antes de guardar la venta y tras recibir pagos. El cambio por demora y las reducciones posteriores al registro conservan el historial y recalculan el saldo como en los ejemplos. Se rechaza un total por debajo de lo cobrado y se solicita fecha de cobro si la venta liquidada vuelve a tener saldo.
9. Se rechaza pago mayor que el saldo acordado. Si se corrige un abono de $200 del 30 de noviembre a $100 del 1 de diciembre, el saldo reconoce un solo abono de $100, el cobro corregido figura en diciembre y el historial conserva los valores originales.
10. Cartera ordena vencidos y próximos por fecha esperada.
11. Resumen, detalle y XLSX reproducen los ejemplos, distinguen los costos pendientes y muestran el precio original y cada ajuste. Por cobrar sigue siendo global.
12. Se puede abrir un reporte exportado en Excel con resumen y detalle, y restaurar un respaldo que recupere datos e historiales.
13. La información sigue disponible después de reiniciar.
14. Cancelar la venta cierra sus vencimientos, revierte la salida y conserva pagos. Cancelación y reembolso aportan efectos separados si ocurren en meses distintos.
15. Cancelar y restaurar una compra sin dependencias conserva la compra y sus eventos. Los movimientos y el flujo de cada periodo se pueden comprobar.

## Fuera de alcance

Servidor, sincronización, SaaS, cuentas de usuarios, multiusuario, cuentas por pagar, pagos electrónicos, facturación, contabilidad fiscal, notificaciones push y devoluciones parciales.

## Menú inferior e Inicio

La vendedora independiente puede entrar a las secciones del negocio desde el menú inferior y consultar sus próximos cobros al abrir Inicio. Esta revisión corresponde a la navegación de SPEC-001.

### Requisitos de navegación

- **FR-035.** El menú inferior ofrece, de izquierda a derecha, **Inicio, Productos, Ventas, Clientes, Compras, Gastos, Estadísticas y Respaldos**. Si caben todos, se muestran directamente. Si el ancho disponible es insuficiente, se reserva el último lugar para `…`, con etiqueta accesible «Más opciones». Se muestran los primeros destinos que quepan con sus etiquetas legibles y se agrupan los demás en un menú que conserva el mismo orden. Si solo cabe un control, `…` da acceso a todos los destinos.
- **FR-036.** El contenido de **Inicio** es **Próximos cobros**, con su lista y su estado vacío cuando corresponda. Los accesos a Ventas, Estadísticas y Respaldos pasan del contenido de Inicio al menú inferior. Cada cobro sigue abriendo su detalle.

### Comportamiento al navegar

Al elegir una opción dentro de `…`, se cierra el menú y se abre la sección elegida. El menú inferior indica la sección activa, mediante su destino directo si está visible o mediante `…` si está dentro del menú. Al cambiar el ancho, se recalculan los destinos visibles sin cambiar de sección ni volver a cargar el contenido actual.

### Criterios de aceptación de navegación

1. Con ancho suficiente aparecen los ocho destinos en el orden indicado y cada uno abre su sección. El botón `…` se oculta.
2. Con ancho reducido el menú ocupa una sola fila, conserva el orden y mantiene etiquetas legibles. El botón `…` queda al final y abre solo los destinos restantes, en su orden original. Cada opción abre su sección y queda indicada como activa.
3. Al estrechar y volver a ensanchar la ventana o al girar el dispositivo, la sección abierta se conserva y su indicador se actualiza. Si una sección pasa al menú de `…`, sigue disponible allí.
4. Al abrir o volver a Inicio se ve Próximos cobros. Con cobros pendientes se puede abrir un detalle y regresar a la lista. Con la lista vacía se muestra «No hay cobros pendientes.». Los accesos a Ventas, Estadísticas y Respaldos están en el menú inferior.

## Diseño de respaldo

El [plan de respaldo y restauración](plan.md#respaldo-y-restauración) documenta el formato y el flujo aprobados.

Las respuestas confirmadas se registran en las [tareas](tasks.md) y en el [registro de decisiones del MVP](../../docs/adr/001-reglas-del-mvp.md).

## Preguntas abiertas

- **Preventa pagada por adelantado.** El pago inicial exige una venta. Al registrar una entrega se puede indicar la fecha anterior en que se recibió el pago. Mientras la entrega siga pendiente, registrar el anticipo mediante una venta normal crea una salida de inventario en la fecha de venta capturada. Queda por decidir si el MVP necesita un pedido separado que registre el anticipo sin salida y reconozca venta y costo al entregar, o si ese flujo se aplaza.
- **Compra con dependencias.** Para unidades vendidas, costeadas o aplicadas a faltantes, elegir entre impedir la cancelación o permitir una reversión con tratamiento explícito del costo y del stock. Para envío asociado, elegir entre conservar el gasto pagado o registrar su devolución con fecha e importe cuando ocurra. Mientras se decide, el flujo reversible cubre compras sin esos vínculos.
