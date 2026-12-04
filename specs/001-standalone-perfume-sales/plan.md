# Plan técnico inicial (borrador)

Estado: bloqueado hasta aprobar SPEC-001 y resolver decisiones de modelo.

## Direcciones candidatas

- Flet para UI móvil con Python.
- Arquitectura por capas: presentación Flet, casos de uso/servicios de dominio, repositorios SQLite.
- SQLite con migraciones versionadas.
- Dinero representado en centavos enteros.
- Identificadores UUID para facilitar una migración futura.
- Pruebas de dominio y persistencia aisladas de widgets.

## Secuencia propuesta

1. Aprobación del modelo de negocio y criterios financieros.
2. Validar plantilla y empaquetado Flet Android/iOS en herramientas actuales del proyecto.
3. Definir estructura del proyecto y configuración de desarrollo.
4. Modelo de datos, migraciones y repositorios.
5. Catálogo e inventario por lotes.
6. Registro de compras y prorrateo del envío.
7. Registro de ventas de contado y crédito.
8. Pagos, abonos, saldo y próximos vencimientos.
9. Inicio con cartera ordenada.
10. Estadísticas reconciliables.
11. Exportación/respaldo y restauración.
12. Revisión de flujos completos en dispositivo/emulador.

## Dependencias por resolver

- Confirmar si app realmente operará en Android y iOS desde el primer release.
- Confirmar versión y soporte de Flet y empaquetado nativo.
- Decidir FIFO/otro método de costeo.
- Decidir reglas para pagos parciales y sobrepagos.
- Definir estrategia de respaldo en app standalone.
- Definir fecha local de negocio y zona horaria.
