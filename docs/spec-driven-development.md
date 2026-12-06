# Cómo trabajaremos con Spec-Driven Development y Codex

## Regla principal

La especificación acordada es la fuente de verdad del comportamiento. Codex puede proponer alternativas, pero las reglas de negocio que afectan precio, deuda, inventario o ganancia requieren decisión del usuario.

## Ciclo por funcionalidad

### 1. Descubrimiento

Describir el problema, usuario, contexto y resultado esperado. Usar datos ficticios para documentar situaciones representativas. Identificar ambigüedades. No diseñar pantallas o tablas antes de entender las reglas.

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

## Correcciones y cambios de alcance

- **Corrección.** Si la implementación se aparta de un requisito o criterio de aceptación vigente, corrígela dentro de ese alcance y verifica el caso que falló. La aprobación de la regla vigente cubre la corrección.
- **Cambio en una funcionalidad existente.** Si cambia el comportamiento acordado dentro del mismo alcance, actualiza la especificación vigente. Identifica los requisitos y criterios afectados, registra la decisión y ajusta el modelo, el plan y las tareas según el impacto. Si el cambio requiere una decisión de negocio, obtén la aprobación antes de implementar esa parte.
- **Nueva especificación.** Abre una especificación numerada cuando el objetivo o el alcance sea independiente, o cuando la propuesta sustituya el alcance de una especificación completa. Enlaza las especificaciones relacionadas e identifica qué requisitos se sustituyen. Marca una especificación como `Superseded` cuando se haya aprobado su reemplazo completo.

## Retiro de funcionalidades

Documenta qué requisito se retira, qué podrá seguir haciendo la vendedora independiente con sus registros previos y qué pantallas, reportes o flujos dependen de ellos. Acuerda el retiro y sus efectos antes de implementarlo. En la especificación, identifica el requisito retirado y conserva la referencia a la decisión.

Preserva los datos existentes y el historial de operaciones. Si el retiro afecta la persistencia, define cómo se actualizarán las bases instaladas, qué respaldos se podrán restaurar y cómo se recuperarán los datos ante un fallo. Antes de cerrar la tarea, comprueba con datos ficticios de una versión anterior la actualización, la restauración de un respaldo compatible y la consulta del historial en los flujos que lo usen. Aplica la [matriz de validación](technical-rules.md#validación-según-el-cambio) según el impacto.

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
