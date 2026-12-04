# Perfume Sales Manager

Aplicación privada para registrar inventario, compras, ventas de contado y a crédito, abonos y estadísticas de un negocio de venta de perfumes.

El MVP será una aplicación móvil Android/iOS construida con **Flet** y **Python**, en modo **standalone/offline-first**. Los datos se guardan localmente en SQLite. No habrá cuenta, servidor ni sincronización en esta primera etapa.

## Estado

Estamos en etapa de descubrimiento/documentación. La especificación inicial está en `specs/001-standalone-perfume-sales/`.

## Objetivos del MVP

- Registrar productos y existencias.
- Registrar pedidos de compra, costo de productos y envío.
- Calcular costo unitario puesto en inventario, incluyendo el envío distribuido.
- Definir precio de contado y precio de crédito por producto.
- Registrar ventas de contado con pago pendiente o pagado.
- Registrar ventas a crédito, pago inicial, abonos variables y fecha del siguiente cobro.
- Mostrar pagos de contado pendientes y abonos por cobrar ordenados por fecha.
- Consultar estadísticas de ventas, gastos, costo de ventas y ganancias.

## Principios de trabajo con GenAI y Codex

El usuario dirige el producto y toma decisiones. Codex propone, implementa y revisa cambios a partir de instrucciones explícitas y del contexto versionado en el repositorio.

- No implementar funcionalidades sin una especificación aprobada para el cambio.
- Mantener requisitos, decisiones, plan y tareas junto al código.
- Trabajar en cambios pequeños y revisables.
- Codex debe explicar supuestos y dudas; no inventar reglas de negocio.
- Toda regla financiera debe tener ejemplos y pruebas automatizadas antes de usarse.
- Las decisiones aprobadas se registran como ADR.
- El usuario revisa el diff y decide sobre cada cambio.

## Flujo Spec-Driven Development

1. Aclarar el problema y el resultado esperado.
2. Crear o actualizar una especificación en `specs/`.
3. Revisar criterios de aceptación y preguntas abiertas con el usuario.
4. Registrar decisiones técnicas o de dominio en `docs/adr/`.
5. Crear un plan de implementación con tareas pequeñas y verificables.
6. Implementar sólo el alcance aprobado.
7. Ejecutar las verificaciones definidas en la especificación.
8. Revisar el diff, actualizar documentación y cerrar la tarea.

## Estructura prevista

```
.
├── AGENTS.md
├── README.md
├── docs/
│   ├── product-brief.md
│   ├── spec-driven-development.md
│   └── adr/
└── specs/
    └── 001-standalone-perfume-sales/
        ├── spec.md
        ├── data-model.md
        ├── plan.md
        └── tasks.md
```

## Primeros pasos

- Revisar la especificación inicial y responder las preguntas abiertas.
- Aprobar el modelo de inventario, precios, cartera y costo de envío.
- Después crear el plan técnico detallado y comenzar la implementación.

## Privacidad y datos

El repositorio es público. No incluir datos comerciales reales, respaldos ni secretos en Git. Los datos de la app se guardarán en el dispositivo durante esta etapa. Exportación, respaldo y restauración se definirán antes de usar la app con información real.
