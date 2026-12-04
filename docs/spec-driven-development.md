# Cómo trabajaremos con Spec-Driven Development y Codex

## Regla principal

La especificación acordada es la fuente de verdad del comportamiento. Codex puede proponer alternativas, pero las reglas de negocio que afectan precio, deuda, inventario o ganancia requieren decisión del usuario.

## Ciclo por funcionalidad

### 1. Descubrimiento

Describir el problema, usuario, contexto, resultado esperado y ejemplos reales. Identificar ambigüedades. No diseñar pantallas o tablas antes de entender las reglas.

### 2. Especificación

Crear una carpeta numerada bajo `specs/` que incluya:

- Objetivo y alcance.
- Historias de usuario.
- Requisitos funcionales y no funcionales.
- Reglas de negocio.
- Criterios de aceptación observables.
- Casos límite y errores.
- Preguntas abiertas.

Los ejemplos deben usar MXN y escenarios concretos.

### 3. Revisión y aprobación

Codex presenta la especificación para que el usuario corrija y apruebe. Un “me parece” sobre una idea exploratoria no implica aprobación de todas sus consecuencias.

### 4. Decisiones

Registrar decisiones que afecten arquitectura o reglas duraderas en `docs/adr/`, con contexto, opciones, decisión y consecuencias. No registrar como aprobado lo que sigue pendiente.

### 5. Planificación

Desglosar implementación en tareas verticales, pequeñas y comprobables. Cada tarea referencia requisitos y explica cómo verificarla.

### 6. Implementación

Codex implementa sólo las tareas acordadas, actualiza tests y documentos, y reporta archivos, decisiones y límites. No ejecuta pruebas costosas o externas si el usuario no lo pidió; sí sigue las verificaciones exigidas por una tarea ya aprobada.

### 7. Revisión

Inspeccionar el diff, correr verificaciones especificadas y comparar comportamiento con criterios de aceptación. Resolver discrepancias antes de marcar una especificación completa.

## Cómo pedir trabajo a Codex

Un prompt útil señala:

1. ID de la especificación.
2. Tarea concreta.
3. Resultado esperado.
4. Límites o archivos que no se deben tocar.
5. Comando o criterio para verificar.

Ejemplo:

> Revisa T-001 en [las tareas de SPEC-001](../specs/001-standalone-sales/tasks.md). Consulta la especificación y las [reglas técnicas](technical-rules.md). Propón cómo validar el empaquetado de Alessa en Android e iOS. Identifica dependencias y decisiones pendientes sin implementar todavía.

## Estados sugeridos

- Spec: `Draft`, `In review`, `Approved`, `Implemented`, `Superseded`.
- Tarea: `Todo`, `In progress`, `Blocked`, `Done`.
- ADR: `Proposed`, `Accepted`, `Rejected`, `Superseded`.

## Diseño para cambios futuros

Cuando el proyecto pase de standalone a cliente-servidor, crear una especificación nueva para sincronización, identidad, conflictos, seguridad, migración y respaldo. No asumir que una base local se puede sincronizar sin reglas adicionales.
