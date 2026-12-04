# SPEC-001: Control standalone de ventas de perfumes

- Estado: Draft
- Fecha: 2026-12-04
- Plataforma objetivo: Android y iOS
- Cliente: Flet / Python
- Persistencia MVP: SQLite local
- Moneda de negocio inicial: MXN

## 1. Objetivo

Permitir a una vendedora administrar productos, compras, existencias, ventas, cobros y resultados financieros desde una app móvil que funciona sin conexión.

## 2. Personas e historias de usuario

- Como vendedora, quiero registrar perfumes y sus precios para preparar ventas.
- Como vendedora, quiero registrar cada compra y el envío para conocer el costo real del inventario.
- Como vendedora, quiero saber qué productos tengo disponibles antes de vender.
- Como vendedora, quiero registrar ventas de contado que a veces se pagan días después.
- Como vendedora, quiero vender a crédito y registrar pagos de importes variables hasta liquidar el saldo.
- Como vendedora, quiero ver primero los cobros más próximos.
- Como vendedora, quiero revisar gastos, ventas y ganancias por periodo.

## 3. Requisitos funcionales

### Productos e inventario

- **FR-001** La app permite crear y editar productos con nombre, descripción opcional, presentación/variante opcional, estado activo y notas.
- **FR-002** La app permite definir dos precios por producto: contado y crédito.
- **FR-003** La app mantiene existencias por producto y alerta/impide vender más que la existencia disponible, según la decisión abierta sobre inventario negativo.
- **FR-004** La app conserva el costo asociado a cada lote recibido para calcular costo de venta, aun cuando el costo de compra cambie en pedidos posteriores.
- **FR-005** La app permite consultar movimientos de inventario vinculados con compra, venta y corrección autorizada.

### Compras

- **FR-006** La app permite registrar un pedido recibido con fecha, proveedor opcional, envío total, estado y notas.
- **FR-007** Cada pedido incluye una o más partidas con producto, cantidad y costo unitario de compra.
- **FR-008** La app calcula el importe de mercancía y el costo puesto en inventario. El envío gratis se registra como cero.
- **FR-009** El costo de envío se distribuye entre unidades de las partidas. Se debe definir política de redondeo y distribución.
- **FR-010** La compra recibida incrementa existencias y crea lotes con costo unitario asignado.

### Ventas de contado

- **FR-011** La app permite registrar una venta con uno o más productos, cantidad y precio unitario aplicado.
- **FR-012** La venta puede ser de contado y pagarse en el momento o quedar pendiente de pago.
- **FR-013** Para una venta pendiente de contado se registra cuándo se espera recibir el pago; monto esperado es el saldo pendiente de la venta.
- **FR-014** Al recibir el pago, la venta se marca pagada y se registra fecha, monto y forma opcional. Si el pago es parcial, se requiere definir si la venta permanece pendiente.
- **FR-015** El precio aplicado queda guardado como snapshot y no cambia si luego se editan los precios del producto.

### Ventas a crédito y abonos

- **FR-016** La app permite registrar venta a crédito con precio de crédito congelado en la operación.
- **FR-017** Se registra pago inicial opcional; su importe se considera pago y reduce saldo.
- **FR-018** Se registra fecha del siguiente abono. El monto esperado puede omitirse; si se captura, se considera referencia y no límite del pago recibido.
- **FR-019** Cada abono conserva importe y fecha. El monto puede ser menor, igual o mayor que el importe esperado, siempre que no exceda el saldo pendiente.
- **FR-020** Después de registrar un abono, si el saldo permanece mayor que cero, la app solicita fecha del siguiente abono.
- **FR-021** Si el saldo llega a cero, la venta se marca liquidada y deja de aparecer en cobros pendientes.
- **FR-022** El historial de pagos iniciales y abonos no se sobrescribe.

### Inicio y cartera

- **FR-023** La pantalla inicial muestra ventas de contado pendientes y próximos abonos de créditos no liquidados.
- **FR-024** La lista se ordena por fecha esperada ascendente (más próxima primero), mostrando vencidos antes de los futuros.
- **FR-025** Cada elemento muestra nombre del cliente (si se define/usa), tipo de cobro, fecha, saldo pendiente y referencia opcional de monto esperado.
- **FR-026** La app distingue claramente fecha acordada/esperada de fecha real de pago.

### Estadísticas

- **FR-027** La app permite seleccionar un periodo y muestra ventas, pagos recibidos, gastos de compra/envío, costo de productos vendidos, ganancia bruta y saldos por cobrar.
- **FR-028** La app distingue flujo de efectivo (dinero recibido/pagado dentro del periodo) de ventas reconocidas y ganancias para evitar mezclar métricas.
- **FR-029** La app permite explorar las operaciones que componen cada total.

## 4. Requisitos no funcionales

- **NFR-001** Las funciones principales de lectura y captura operan offline.
- **NFR-002** La información se conserva después de cerrar y volver a abrir la app.
- **NFR-003** Los cálculos monetarios evitan errores de coma flotante.
- **NFR-004** Los datos locales no se envían a servicios externos en el MVP.
- **NFR-005** La interfaz móvil debe poder operarse en Android y iOS; empaquetado/distribución queda sujeto a comprobar requisitos de Flet en la versión seleccionada.
- **NFR-006** La app debe contar con mecanismo de exportación/importación o respaldo antes de considerarse lista para datos reales. Alcance por aprobar.

## 5. Reglas de negocio iniciales

- **BR-001** Cada compra registra el costo unitario de cada partida; no se reutiliza un costo global editable para el producto.
- **BR-002** El costo del envío se incorpora al valor del inventario, salvo que el usuario elija otra política.
- **BR-003** Los precios de contado y crédito se capturan por producto, pero cada línea de venta conserva el precio efectivamente acordado.
- **BR-004** Una venta de contado puede quedar pendiente hasta 3 días según la práctica observada; la política exacta y fecha predeterminada deben confirmarse.
- **BR-005** Una cuenta a crédito permanece abierta mientras su saldo sea mayor que cero.
- **BR-006** Un abono mayor al monto esperado está permitido, pero no debe sobrepagar el saldo sin regla aprobada.
- **BR-007** Ganancia bruta por línea = ingreso acordado de la línea menos costo del inventario consumido, antes de otros gastos operativos.

## 6. Criterios de aceptación de alto nivel

1. Una compra con envío gratis conserva costo unitario igual al costo de compra.
2. Una compra con envío pagado asigna el costo distribuido a los productos y deja trazable la regla usada.
3. Una venta reduce inventario y conserva precio/costo usados en la operación.
4. Una venta de contado impaga aparece en inicio ordenada por fecha; al marcarla pagada desaparece y el pago queda en historial.
5. Una venta a crédito resta pago inicial del saldo; cada abono se acumula al historial; el saldo sólo se liquida al llegar a cero.
6. Un abono que no liquida exige nueva fecha esperada de cobro.
7. Las estadísticas de periodo separan ventas, dinero efectivamente cobrado, gastos, costo de ventas y ganancia bruta.
8. Tras reiniciar la app, los datos siguen disponibles localmente.

## 7. Fuera de alcance

- Cuenta, sincronización, servidor, SaaS, multiusuario.
- Integración con pagos y facturación.
- Notificaciones push.
- Contabilidad fiscal.
- Reposición automática y gestión de proveedores completa.

## 8. Preguntas abiertas antes de aprobar

1. ¿Qué nombre público tendrá la app/proyecto? ¿Usamos provisionalmente `Perfume Sales Manager`?
2. ¿El repositorio nuevo `perfume-sales-manager` corresponde a un proyecto diferente del “Sistema de punto de venta” ya planeado, o es la continuación?
3. ¿Se venden variantes/SKU del mismo perfume y cómo se identifica cada unidad?
4. ¿Se permitirá existencia negativa o se bloqueará una venta sin suficiente inventario?
5. ¿El envío se distribuye por unidad, costo de mercancía o peso/volumen? ¿Hay casos con productos distintos?
6. Cuando se compra un pedido, ¿se registra como pagado al proveedor o también hay cuentas por pagar?
7. ¿La venta es al cliente identificado? ¿Se requiere registrar nombre/teléfono o basta con nota?
8. ¿Venta de contado puede tener abonos parciales o sólo un pago que liquida toda la venta?
9. ¿Se permiten pagos que exceden el saldo? ¿Qué significa un sobrepago?
10. En crédito, ¿el precio total acordado es el precio de crédito del producto o puede modificarse al crear la venta?
11. ¿La fecha del próximo abono es obligatoria al crear el crédito? ¿El pago inicial debe tener fecha y puede ser cero?
12. ¿Al crear una venta pendiente de contado se elige fecha límite o sugerimos fecha predeterminada de hasta 3 días?
13. ¿Se permitirán descuentos, devoluciones, cancelaciones, gastos operativos y ajustes de inventario en el MVP?
14. ¿Qué zona horaria y calendario se usan para fechas de cobro?
15. ¿El respaldo/exportación debe estar en el MVP? Se recomienda definirlo antes de operar con datos reales.
16. ¿Qué cifras y definiciones financieras necesita ver el usuario (por ejemplo, utilidad por venta, flujo cobrado, margen, deuda pendiente)?
