# SPEC-001: Control standalone de ventas e inventario

- Estado: Approved
- Avance del MVP: desarrollo en pausa durante el piloto Android. La validación completa de iOS sin conexión está aplazada. [Tareas](tasks.md#validación-móvil-y-piloto)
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
- FR-009: Las compras registradas como recibidas se consideran pagadas. Al guardar una venta con unidades faltantes, crear automáticamente una compra vinculada a la venta, con los productos y cantidades faltantes y un costo unitario provisional igual al precio unitario aplicado. En la pantalla de compras, mostrar «Por confirmar» y permitir confirmar el costo propuesto o modificarlo antes de confirmar. Registrar la recepción y el pago efectivo con el flujo habitual de compras. Confirmar la compra conserva el costo registrado en la venta original. Si se registra una compra habitual del mismo producto, conservarla separada de la compra provisional. Confirmar la provisional solo si corresponde a otra compra real. El MVP no lleva cuentas por pagar.
- FR-010: Registrar envío como gasto separado, vinculado opcionalmente con una compra. Envío gratis equivale a cero.
- FR-011: Registrar otros gastos con nombre e importe, sin categorías. Conservar la fecha de pago para los reportes.
- FR-012: Mantener compra y gasto como conceptos distintos para no duplicar el envío.

### Clientes, ventas y pagos

- FR-013: Registrar clientes con nombre y teléfono opcional.
- FR-014: Registrar venta con cliente, fecha, una o más partidas, cantidades, precio aplicado y costo asociado por asignación FIFO cuando esté disponible.
- FR-015: Guardar modalidad contado/abonos y precio total acordado. El precio predeterminado correspondiente puede modificarse durante la venta.
- FR-016: Venta de contado admite pago total, parcial o pendiente. Si queda saldo, guardar fecha esperada; sugerir el mismo día de la venta y permitir editarla.
- FR-017: Venta en abonos registra pago inicial con fecha; el importe puede ser cero.
- FR-018: Venta en abonos requiere fecha del próximo abono. El monto esperado es opcional e informativo.
- FR-019: Registrar cada pago con fecha real e importe. Puede diferir del monto esperado.
- FR-020: Si un pago no liquida la cuenta, solicitar una nueva fecha esperada; preservar las fechas anteriores.
- FR-021: Rechazar pagos mayores al saldo vigente. Si una venta de contado se demora, la vendedora puede aplicar el nuevo precio en abonos al total de la venta. Conservar los pagos y recalcular el saldo. La vendedora puede reducir el precio durante la captura y también después de recibir pagos. Cada cambio posterior al registro se guarda como ajuste auditable. Rechazar un total menor a lo efectivamente cobrado. Para ajustar si hay un abono mal capturado, primero corregir el abono y conservar su historial. La corrección permite cambiar el importe y, cuando corresponda, la fecha de recepción. Recalcular el saldo y los reportes con el importe y la fecha corregidos, contando el abono una sola vez.
- FR-022: Al llegar el saldo a cero, marcar liquidada y retirar de cartera pendiente. Si un ajuste al total vuelve a dejar saldo en una venta liquidada, solicitar una nueva fecha de cobro y reincorporar la venta a cartera.
- FR-023: Preservar historial de pagos, cambios de fecha y ajustes de precio.

### Inicio y cartera

- FR-024: Mostrar pagos de contado pendientes/parciales y abonos próximos de ventas abiertas.
- FR-025: Ordenar por fecha esperada ascendente; vencidos primero.
- FR-026: Mostrar cliente, tipo, fecha, saldo y monto esperado cuando exista.
- FR-027: Distinguir fecha esperada de fecha real de pago.

### Estadísticas y exportación

- FR-028: Seleccionar periodo para estadísticas. Sugerir como fecha inicial la más antigua entre los registros de ventas, compras y gastos.
- FR-029: Calcular los indicadores según las fórmulas de la sección Indicadores.
- FR-030: Separar flujo de efectivo de ventas realizadas.
- FR-031: Permitir explorar operaciones que componen cada total.
- FR-032: Exportar reportes descargables en Excel (XLSX) con una hoja de resumen que incluya el periodo y los siete indicadores y una hoja de detalle que permita comprobar los totales. Incluir fecha, tipo, referencia e importes, identificar el envío y los costos provisionales, y omitir el teléfono del cliente.
- FR-033: Usar America/Mexico_City al inicio; permitir cambio de zona horaria en una versión futura.

- FR-034: Crear respaldos descargables en SQLite con los datos, historiales y versión de esquema. Validar el archivo antes de restaurar, conservar una copia de los datos actuales y pedir confirmación antes de reemplazarlos. La restauración funciona sin conexión.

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
- BR-004: Las compras recibidas se consideran pagadas. Una compra «Por confirmar» identifica una estimación de costo asociada al faltante. Su creación, por sí sola, no acredita recepción de unidades ni un pago efectivo.
- BR-005: Los precios de contado y abonos son sugerencias por producto y pueden variar por venta.
- BR-006: Ventas de contado admiten parcialidades; se sugiere el día de la venta y se puede editar.
- BR-007: El pago inicial de crédito tiene fecha y puede ser cero.
- BR-008: Monto esperado no restringe el importe del abono; el saldo sí.
- BR-009: El cambio por demora sustituye el total acordado. El saldo se recalcula restando al total vigente todos los pagos recibidos.
- BR-010: Pagos, ajustes y reprogramaciones deben conservar historial.
- BR-011: Asignar primero las unidades compradas primero (FIFO), conservando el costo de cada lote. Registrar las unidades de apertura con su costo unitario.
- BR-012: Zona horaria inicial America/Mexico_City, fija para las primeras versiones.
- BR-013: Aplicar las fórmulas y bases de fecha de la sección Indicadores.

## Indicadores

| Indicador | Cálculo |
| --- | --- |
| Ventas del periodo | Suma del total vigente de las ventas registradas durante el periodo. |
| Cobrado | Suma de los pagos efectivamente recibidos durante el periodo, aunque la venta se haya registrado antes. |
| Por cobrar | Suma de los saldos pendientes de todas las ventas abiertas, independientemente del periodo seleccionado. |
| Gastos | Compras y otros gastos pagados durante el periodo, con el envío desglosado. |
| Costo de productos vendidos | Suma del costo asignado por FIFO a las unidades vendidas durante el periodo, incluido el costo provisional de las unidades faltantes. |
| Ganancia bruta estimada | Ventas del periodo menos costo de productos vendidos. |
| Ganancia después de gastos | Ganancia bruta estimada menos los gastos del negocio del periodo. |

Las estadísticas se recalculan con los datos vigentes. Un ajuste al total de una venta cambia las ventas y las ganancias del periodo de la venta original. Los cobros siguen en el periodo de recepción de cada pago.

Ejemplos en MXN:

- Una venta de $500 con $200 pagados pasa a un total de $600 en abonos. Se registra un ajuste de +$100 y quedan $400 por cobrar. Si después se reduce el total a $550, se registra un ajuste de −$50 y quedan $350 por cobrar. Los cobros siguen sumando $200.
- Una venta con $200 efectivamente cobrados rechaza un ajuste a $150. Si el abono registrado de $200 fue un error y se corrige a $100 de forma auditable, se puede aplicar el total de $150 y quedan $50 pendientes. Si una venta liquidada de $500 sube a $600, quedan $100 pendientes y se solicita otra fecha de cobro.
- Se venden dos unidades a $150 cada una. Hay una unidad en inventario con costo de $90. Para la unidad faltante se crea una compra «Por confirmar» con costo provisional de $150. El costo estimado de las dos unidades es $240 y la ganancia bruta estimada es $60. Si se confirma la compra provisional con un costo de $120, el costo de la venta sigue siendo $240. Si primero se registra una compra habitual de una unidad por $110, esa entrada deja el inventario en cero y registra $110 de gasto. La provisional sigue «Por confirmar» y solo se confirma si se realiza otra compra.
- Una venta registrada el 10 de noviembre pasa de $500 a $600 por un ajuste en diciembre. Al consultar noviembre, la venta aporta $600 a ventas del periodo. Si el registro más antiguo es una compra del 3 de noviembre, se sugiere el 3 de noviembre como inicio.
- Se compran dos unidades a $80 y después dos a $100. Al vender tres, el costo FIFO es $260 y queda una unidad de $100.
- En un periodo con $600 en ventas, $200 cobrados, $260 de costo de productos vendidos, $360 de compras pagadas, $30 de envío y $20 de otros gastos, los gastos suman $410, la ganancia bruta estimada es $340 y la ganancia después de gastos es −$70. Si la venta tiene $400 pendientes y otra venta anterior tiene $50 pendientes, por cobrar es $450. La ganancia después de gastos usa el total de gastos definido arriba, incluidas las compras pagadas.

## Criterios de aceptación

1. Se pueden registrar productos de distintas presentaciones con nombres diferentes. Se rechaza un nombre duplicado aunque solo cambien las mayúsculas y se puede omitir el inventario inicial. Si se capturan unidades de apertura, se exige su costo unitario.
2. Vender más unidades que la existencia guarda la operación, advierte y registra el faltante. Con saldo negativo muestra 0 disponibles y la cantidad faltante. Crea una compra «Por confirmar» para las unidades faltantes con el costo provisional del ejemplo. La pantalla de compras la identifica como «Por confirmar» y permite confirmar o modificar su costo. La recepción y el pago se registran como en una compra habitual. Una compra habitual del mismo producto se guarda por separado y la provisional sigue «Por confirmar» hasta que corresponda a otra compra real. Confirmarla conserva el costo original de la venta.
3. Compra registra costo unitario y se considera pagada; envío no se suma al producto.
4. Envío aparece separado. Se puede registrar un gasto con nombre e importe, y un cliente con nombre y sin teléfono.
5. Cambiar el precio de una venta no cambia los valores predeterminados del producto.
6. Venta de contado permite pagos parciales y conserva saldo e historial. Cuando queda saldo al registrar la venta, sugiere como fecha de cobro el mismo día y permite editarla.
7. Crédito acepta pago inicial cero, pagos variables y reprogramación de fecha.
8. Se puede reducir el precio antes de guardar la venta y tras recibir pagos. El cambio por demora y las reducciones posteriores al registro conservan el historial y recalculan el saldo como en los ejemplos. Se rechaza un total por debajo de lo cobrado y se solicita fecha de cobro si la venta liquidada vuelve a tener saldo.
9. Se rechaza pago mayor que el saldo acordado. Si se corrige un abono de $200 del 30 de noviembre a $100 del 1 de diciembre, el saldo reconoce un solo abono de $100, el cobro corregido figura en diciembre y el historial conserva los valores originales.
10. Cartera ordena vencidos y próximos por fecha esperada.
11. Los indicadores reproducen el ejemplo del periodo y el costo FIFO del ejemplo de lotes. El inicio sugerido usa la fecha del registro más antiguo y el ajuste posterior recalcula el periodo de la venta original.
12. Se puede abrir un reporte exportado en Excel con resumen y detalle, y restaurar un respaldo que recupere datos e historiales.
13. La información sigue disponible después de reiniciar la app.

## Fuera de alcance

Servidor, sincronización, SaaS, cuentas de usuarios, multiusuario, cuentas por pagar, pagos electrónicos, facturación, contabilidad fiscal, notificaciones push, devoluciones, cancelaciones y reembolsos.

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
