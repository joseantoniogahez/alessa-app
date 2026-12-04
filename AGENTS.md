# Alessa · Guía para Codex

Lee el [README](README.md), el [producto](docs/product-brief.md), las [reglas técnicas](docs/technical-rules.md) y el [flujo SDD](docs/spec-driven-development.md). Para el MVP parte de [SPEC-001](specs/001-standalone-sales/spec.md), su plan y sus tareas.

## Cómo trabajar

- Identifica la tarea, los requisitos y los criterios de aceptación afectados. Distingue decisiones confirmadas, propuestas y dudas. Implementa el alcance acordado. Si falta una regla que cambia dinero o existencias, documenta la duda y continúa con lo independiente.
- Sigue las convenciones técnicas y los patrones existentes. Conserva cambios ajenos. Evita refactorizaciones y dependencias fuera de alcance.
- Documenta en español. Usa nombres de código en inglés. Llama a las usuarias vendedoras independientes.
- El MVP usa Python, Flet y SQLite local. Mantén las reglas de negocio independientes de los widgets. Preserva el historial de pagos y ajustes. Nunca uses float para dinero ni datos reales en Git.
- Actualiza especificación, modelo, plan y tareas cuando corresponda en el mismo cambio. Registra decisiones duraderas y sus consecuencias. Una propuesta conserva su estado hasta que se acuerde.
- Para reglas financieras incluye ejemplos verificables. Sigue la matriz técnica según el alcance autorizado. Revisa el diff y reporta cambios, comprobaciones realizadas, pendientes y decisiones abiertas. No marques como verificado lo que no ejecutaste.
