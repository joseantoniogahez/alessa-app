# Instrucciones del repositorio para Codex

## Producto y colaboración

- Lee `README.md`, `docs/product-brief.md` y la especificación del cambio antes de editar.
- Este proyecto usa Spec-Driven Development. No implementes cambios sin especificación aprobada.
- El usuario es responsable de producto: pregunta ante reglas ambiguas que afecten dinero, inventario o estados.
- No conviertas una sugerencia de Codex en una decisión aprobada sin confirmación explícita del usuario.
- Mantén documentos y código en español salvo nombres de código, comandos y términos técnicos establecidos en inglés.
- Explica supuestos, riesgos y alcance en el plan antes de cambios amplios.
- Divide el trabajo en cambios pequeños. No mezcles refactors ajenos a la especificación.
- No agregues dependencias sin justificar por qué son necesarias.

## Reglas de datos y dinero

- Maneja importes en MXN como enteros de centavos o decimal exacto; nunca uses `float` para operaciones monetarias.
- Conserva el historial de movimientos: no sobrescribas abonos ni pagos ya registrados.
- Antes de modificar o revertir una operación financiera, define cómo quedará la auditoría y el inventario.
- Almacena fechas como fechas locales de negocio y tiempos de creación de forma consistente; define zona horaria antes de implementar recordatorios.
- No elimines ni reemplaces datos de usuario sin instrucción explícita.

## Calidad

- Cada regla financiera debe tener ejemplos y pruebas automatizadas definidos por la especificación.
- No declares una tarea terminada sin ejecutar las verificaciones que su especificación exige.
- Revisa el diff final y actualiza documentación si cambió el comportamiento.
- No agregues CI, publicación, telemetría ni acceso de red sin especificación aprobada.
