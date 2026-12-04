# Resumen de producto: Perfume Sales Manager

## Problema

La persona que vende perfumes necesita saber qué productos compró, cuánto le costaron realmente, qué inventario conserva, cuánto ha vendido y qué dinero debe cobrar. Las ventas pueden pagarse de contado unos días después o liquidarse mediante abonos flexibles.

## Usuarios

MVP de una sola persona que administra un negocio desde su teléfono. No se ha definido si otras personas de la familia compartirán acceso.

## Visión

Una app móvil simple que permita capturar operaciones cotidianas con rapidez y consultar la situación de cobros, existencias y resultados sin conexión a internet.

## Alcance del primer MVP

- Catálogo de perfumes y variantes necesarias para distinguir presentaciones.
- Registro de pedidos de compra y sus partidas.
- Registro de costo de producto y envío.
- Existencias disponibles.
- Precios vigentes de contado y crédito.
- Registro de ventas y sus artículos.
- Venta de contado con pago inmediato o pendiente.
- Venta a crédito con pago inicial opcional, abonos de cualquier monto y siguiente fecha esperada de cobro.
- Cartera ordenada por fecha: ventas de contado pendientes y abonos próximos.
- Resumen financiero por periodo.
- Persistencia local en SQLite.

## Fuera de alcance inicial

- Backend, SaaS, inicio de sesión y sincronización entre dispositivos.
- Multiusuario, roles y permisos.
- Compras en línea o integración con proveedores.
- Cobros con tarjeta, pagos electrónicos o comprobantes fiscales.
- Notificaciones remotas.
- Multi-moneda.
- Contabilidad fiscal completa.

## Métricas de utilidad

- El usuario puede registrar una compra y conocer el costo unitario con envío.
- El usuario puede registrar una venta y ver existencias reducidas.
- La pantalla inicial identifica los cobros pendientes y su fecha.
- El saldo de una venta a crédito coincide con precio acordado menos los pagos registrados.
- Las estadísticas pueden reconciliar ventas, pagos recibidos, costo de ventas y gastos.

## Criterio de éxito

El usuario puede operar un ciclo completo —compra, inventario, venta de contado o crédito, cobro y consulta de resultados— en el dispositivo, sin hoja de cálculo paralela para los movimientos cubiertos por el MVP.
