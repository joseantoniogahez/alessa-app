# Reglas técnicas de Alessa

Estas convenciones orientan el desarrollo del MVP. El [plan técnico de T-014](../specs/001-standalone-sales/plan.md#entorno-reproducible--t-014) documenta la instalación de herramientas y los hooks de Git.

## Organización y dependencias

- Entrega cambios pequeños por funcionalidad. Una venta puede requerir cambios coordinados en pantalla, caso de uso y persistencia. Mantén juntos los cambios que cumplen el mismo criterio de aceptación.
- Flet presenta datos, captura entradas y muestra errores recuperables. Los controles delegan las operaciones a casos de uso de Python. Evita SQL, cálculos de saldo y decisiones de precio en callbacks.
- El dominio calcula importes y valida transiciones sin importar Flet ni SQLite. Los casos de uso coordinan el dominio y el almacenamiento. Aísla las consultas SQLite en repositorios. Introduce interfaces cuando haya una necesidad concreta.
- El MVP funciona sin red. Una futura API tendrá su propia especificación. Evita dependencias de servidor en el paquete móvil.
- Mantén la interfaz en español, con importes MXN, etiquetas accesibles y estados distinguibles sin depender únicamente del color. Conserva la captura si falla el guardado. Evita bloquear la interfaz durante exportaciones.

## Python y entorno reproducible

Trabaja desde la raíz. En VS Code selecciona el intérprete de `.venv`. Usa `.\.venv\Scripts\python.exe` en PowerShell o `./.venv/bin/python` en Linux y macOS. Invoca herramientas con `uv run --locked` o con ese intérprete y `-m` cuando la herramienta lo admita. Si falta el entorno, informa qué falta en vez de usar paquetes globales por accidente.

Al preparar el proyecto, documenta las versiones de Python y Flet que se puedan empaquetar en ambos destinos. Declara dependencias en pyproject.toml, separa las de desarrollo y versiona la resolución reproducible. Antes de añadir una dependencia, explica su necesidad y revisa su compatibilidad móvil, especialmente si contiene extensiones nativas.

Usa identificadores en inglés, tipos explícitos en interfaces y funciones públicas, imports absolutos y excepciones específicas. Adopta las convenciones del template para Ruff (120 columnas, complejidad máxima 10 y familias B, C90, E4, E7, E9, F, I, N, SIM, TID, UP). Justifica excepciones localmente. Evita desactivar reglas para todo el proyecto.

## Integridad local

- Persiste dinero en centavos enteros. Convierte entradas decimales de forma exacta. Documenta redondeo y ejemplos antes de repartir descuentos. Diferencia importe desconocido y cero.
- Mantén separadas la modalidad de precio y la liquidación. Calcula el saldo a partir del total original, ajustes firmados y cobros efectivos. Una promesa de abono nunca reduce saldo. Un costo desconocido debe quedar identificado al reportar ganancias.
- Guarda en una sola transacción cada operación y sus efectos. Por ejemplo, registra el pago, cierra el vencimiento anterior y crea el siguiente si queda saldo. Ante error revierte todo. Evita duplicar movimientos por doble toque o reintento.
- Usa consultas parametrizadas, claves foráneas activas por conexión y migraciones ordenadas con versión de esquema. Conserva datos existentes al actualizar. Documenta recuperación antes de cambios destructivos.
- Centraliza la zona de negocio en America/Mexico_City. Guarda vencimientos como fechas locales y marcas de auditoría como instantes UTC. Inyecta el reloj donde se dependa de hoy.
- Guarda la base en almacenamiento persistente de la app. Exporta sólo a petición de la usuaria. Usa datos ficticios en ejemplos. Excluye bases, respaldos, datos personales, secretos y claves de firma de Git y de los logs.

## Validación según el cambio

La matriz indica la evidencia esperada según el cambio. El plan registra los comandos de las herramientas configuradas. Ejecuta sólo las verificaciones solicitadas o acordadas y distingue resultados obtenidos de pendientes.

| Cambio | Evidencia esperada |
| --- | --- |
| Documentación | Enlaces relativos vigentes y coherencia entre especificación, plan y tareas |
| Python | Ruff check y format --check, mypy sobre los módulos afectados |
| Dominio | pytest con ejemplos de la especificación, límites y errores. Cobertura del 100 % de líneas y ramas para las reglas financieras con pytest-cov |
| Persistencia | SQLite temporal, migración con datos previos, rollback y reapertura |
| Interfaz y empaquetado | Registrar plataforma y dispositivo comprobados, navegación, persistencia y flujo sin conexión |
| Dependencias o distribución | Revisar bloqueo de versiones, auditoría de dependencias y paquetes móviles |

Al configurar pre-commit, reserva formato, lint y detección de secretos para commit. Deja tipado, análisis con Bandit, auditoría y cobertura para pre-push o CI según el plan aprobado. Evita copiar exclusiones de cobertura o versiones de otros proyectos. El umbral obligatorio se limita al dominio financiero porque las pantallas también necesitan comprobación en dispositivo.
