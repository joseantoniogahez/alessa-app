# Plan técnico inicial

Estado · Plan inicial aprobado en T-003. T-005 a T-013 recogen evidencia de la versión anterior. La ejecución actual sigue la [revisión financiera](#revisión-financiera-y-cancelaciones).

Aplicar las [reglas técnicas](../../docs/technical-rules.md). T-014 documenta las versiones, los comandos, el bloqueo de dependencias y el umbral de cobertura.

## Direcciones técnicas

- Flet para Android/iOS, con Python.
- Separación entre UI, lógica de negocio y acceso a datos SQLite.
- Migraciones SQLite versionadas.
- Dinero en centavos enteros.
- Movimientos de inventario y ledger de pagos/ajustes con historial.
- Zona horaria inicial America/Mexico_City.
- No versionar bases de datos, archivos exportados ni datos reales.
- Diseñar el dominio local con posibilidad de sumar una API en etapa posterior, sin incluir servidor en el MVP.

## Secuencia aprobada

1. Revisar SPEC-001 y vincular las preguntas pendientes con las tareas que dependen de ellas.
2. Validar el empaquetado en Android (T-001A) e iOS (T-001B). Las dos pruebas de empaquetado en emulador y simulador están registradas abajo.
3. Diseño de SQLite aprobado en T-002 con la regla confirmada para compras habituales y provisionales. [Modelo de datos](data-model.md)
4. Crear estructura de app, entorno y migraciones.
5. Implementar productos genéricos, clientes e inventario de apertura opcional con costo unitario requerido y visualización de faltantes.
6. Implementar compras pagadas por lote y gastos con nombre e importe, con envío separado.
7. Implementar ventas de contado y en abonos, con precios ajustables, costo FIFO, compra provisional para faltantes y sugerencia editable de cobro de contado el mismo día.
8. Implementar pagos parciales, correcciones auditables de abonos, reprogramaciones y ajustes con validación del total y nueva fecha de cobro al reabrir saldo.
9. Implementar cartera ordenada por vencimiento.
10. Implementar indicadores con fórmulas acordadas, fecha mínima entre registros y recálculo del periodo original ante ajustes.
11. Implementar reportes en Excel con resumen y detalle aprobados, respaldo y restauración. Generar el respaldo en SQLite y verificar la recuperación de datos e historiales.
12. Adaptar el menú inferior y concentrar Inicio en Próximos cobros (T-015).
13. Verificar el flujo sin conexión en Android (T-013A) y el empaquetado, arranque y persistencia en simulador iOS (T-013B), con la navegación de T-015.
14. Completar el circuito en iOS con desconexión total (T-013C). Queda aplazado durante el piloto en Android por falta de un iPhone o un simulador con red aislada.

## Menú inferior adaptable · T-015

[Cambio de navegación aprobado](spec.md#menú-inferior-e-inicio). T-015 precede a la validación móvil.

- Mantener una lista ordenada de destinos en la interfaz Flet y calcular cuáles quedan a la vista a partir del ancho disponible. Conectar cada destino con su pantalla actual y conservar la sección activa al recalcular el menú.
- Actualizar Inicio para mostrar Próximos cobros y reutilizar el flujo actual de detalle y regreso. Actualizar en el README las rutas para exportar reportes y gestionar respaldos cuando se implemente el cambio.
- Verificar con datos ficticios los ocho destinos, el menú reducido, la selección directa e indirecta, el cambio de ancho sin perder la pantalla activa y los estados de Inicio con lista y sin cobros. Registrar la verificación de escritorio en T-015 y repetir los recorridos del menú en Android (T-013A) e iOS (T-013C).

En Flet para Windows se comprobó que una ventana de 980 unidades lógicas muestra los ocho destinos y una de 450 muestra Inicio, Productos, Ventas y `…`. Con los eventos de Flet se recorrieron las ocho secciones, se eligió Respaldos desde `…` y se comprobó que permanece abierta al ensanchar la ventana. Con una base temporal se verificaron el estado vacío de Próximos cobros, la apertura del detalle de una venta de $500 con $300 pendientes y el regreso a la lista. Pytest cubre los límites de ancho y la selección al cambiar el tamaño.

## Validación de empaquetado · T-001

Comprobación del 4 de diciembre de 2026 en Windows x64. En un entorno virtual temporal, Python 3.12.7 instaló Flet y su CLI 1.1.4. `pip check` pasó, la CLI indicó Flutter 3.47.9 y una consulta en memoria devolvió SQLite 3.45.3. Esto verifica el entorno Windows. El Python incluido en cada paquete móvil se comprueba al ejecutarlo en su destino.

La prueba usa una app mínima Flet con `main.py` y `requirements.txt` con `flet==1.1.4`. La pantalla muestra la versión de SQLite y un contador de aperturas. El contador inserta una fila por inicio en una base dentro de `FLET_APP_STORAGE_DATA`. En Windows se ejecutó dos veces la lógica de inicio contra el mismo archivo y se comprobaron los valores 1 y 2. La comprobación móvil instala la app, detiene el proceso y comprueba que el contador aumenta al reabrir. Las condiciones de red de cada prueba se detallan abajo. T-014 fija las versiones de desarrollo del repositorio.

| Destino | Ruta de validación |
| --- | --- |
| Android | En Windows, ejecutar `flet build apk` con el entorno de prueba. La prueba usó JDK 17, Android SDK 36 y Python 3.12 como versión empaquetada (`--python-version 3.12`). En PowerShell, la ejecución de prueba usó `$env:PYTHONUTF8 = "1"` y `$env:PYTHONIOENCODING = "utf-8"` para evitar un error de consola con CP1252, y `$env:FLUTTER_WINDOWS = "false"` para desactivar los plugins de escritorio durante la compilación de Android. Instalar el APK en emulador o dispositivo y ejecutar la comprobación sin red. Usar `flet build aab` si se valida la entrega a Google Play. [Guía de Android](https://flet.dev/docs/publish/android/) |
| iOS | En macOS con Xcode y CocoaPods, ejecutar `flet build ios-simulator` para la prueba sin firma. La generación de IPA firmada para dispositivo requiere configurar el identificador, el certificado y el perfil. [Guía de iOS](https://flet.dev/docs/publish/ios/) |

**T-001A · Android verificado.** `flet build apk` terminó con código 0 y produjo `alessa_t001.apk`. ADB instaló el APK en un emulador Android 15 (API 35, x86_64). Con modo avión activo y sin red predeterminada, ambas aperturas en frío mostraron SQLite 3.45.3. El contador persistió y pasó de 1 a 2 tras detener el proceso. SHA-256 del APK: `d44833028db24a28d70e4f5c6e3ebc22f08459a99b29afe5134744bfaeccfb0c`.

**T-001B · iOS verificado en simulador.** GitHub Actions ejecutó `flet build ios-simulator --yes --python-version 3.12` con Flet 1.1.4 en `macos-26` y Xcode 26.6. El runner instaló la app sin firma en un iPhone 17 Pro simulado y comprobó en SQLite los valores 1 y 2 tras detener y volver a lanzar la app. La prueba impidió conexiones externas desde Python y permitió la comunicación local. El arranque del MVP se verificó en T-013B. El recorrido completo con desconexión total corresponde a T-013C. [Ejecución exitosa](https://github.com/joseantoniogahez/alessa-app/actions/runs/47451715589)

El primer intento, con Xcode 16.4, falló al compilar `device_info_plus` 13.3.0 porque el SDK no reconocía `isiOSAppOnVision`. El cambio a Xcode 26.6 resolvió el fallo observado. [Primer intento](https://github.com/joseantoniogahez/alessa-app/actions/runs/47450971073) · [Código de la prueba](https://github.com/joseantoniogahez/alessa-app/tree/verify/t001b-ios/verification/t001b)

## Respaldo y restauración

El flujo acepta respaldos compatibles de v1 a v5. Las comprobaciones de la revisión actual se registran en T-024.

- Crear un archivo SQLite descargable, por ejemplo `alessa-respaldo-2026-12-04.sqlite3`, mediante la API de respaldo de SQLite. La copia incluye los datos locales, los historiales y la versión del esquema. [API de respaldo de SQLite](https://www.sqlite.org/backup.html)
- Restaurar desde un archivo elegido por la vendedora. Verificar en una copia temporal que sea una base de Alessa, que su esquema sea compatible y que pasen las comprobaciones de integridad y claves foráneas. Aplicar las migraciones necesarias a esa copia. [Comprobaciones de SQLite](https://www.sqlite.org/pragma.html#pragma_integrity_check)
- Pedir confirmación antes de reemplazar los datos locales, conservar una copia previa y mantener la base actual si la restauración falla. El flujo funciona sin conexión.

## Entorno reproducible · T-014

El entorno usa Python 3.12, Flet 1.1.4 y Flutter 3.47.9, la combinación validada en T-001A y T-001B. Se verificó la instalación de desarrollo en Windows con Python 3.12.7 y uv 0.13.13. `pyproject.toml` separa dependencias de ejecución y desarrollo. `uv.lock` fija la resolución de ambas. `tzdata` aporta la zona America/Mexico_City en equipos sin la base de datos de zonas del sistema. La CLI y el cliente de escritorio de Flet quedan en el grupo de desarrollo. El cliente permite ejecutar la pantalla localmente en Windows desde T-004.

Con Python 3.12 y uv disponibles en el PATH, ejecutar desde la raíz. [Instalación de uv](https://docs.astral.sh/uv/getting-started/installation/)

```text
uv sync --locked
uv lock --check
uv run --locked python -m pre_commit install
uv run --locked flet --version
```

`uv sync --locked --no-dev` instala solo las dependencias de ejecución. Para VS Code, seleccionar el Python de `.venv`.

| Momento | Verificaciones |
| --- | --- |
| Commit | Ruff lint y formato en archivos Python. Detección de secretos en archivos de texto. |
| Push | mypy en `src/` y `tests/` cuando cambian archivos Python, Bandit en `src/`, auditoría del entorno local sincronizado con el bloqueo y pytest con cobertura cuando cambian archivos Python en `src/` o `tests/`, el script de cobertura o `pyproject.toml`. La auditoría consulta el servicio de avisos por red. |

Para ejecutar los hooks manualmente desde la raíz:

```text
uv run --locked python -m pre_commit run --all-files --hook-stage pre-commit
uv run --locked python -m pre_commit run --all-files --hook-stage pre-push
uv run --locked python scripts/check_coverage.py
```

La cobertura reporta líneas y ramas de `src/`. El hook de pre-push exige 100 % para las reglas financieras de `src/alessa/domain/finance/`, donde T-005 incorporó las primeras reglas. El script verifica que todos los módulos financieros estén cubiertos y devuelve un error si quedan líneas o ramas sin probar.

En T-014 se comprobaron dos instalaciones en Windows desde el bloqueo, una de desarrollo y otra solo de ejecución. Se verificaron Flet y la zona horaria, Ruff, detección de secretos, mypy, Bandit, auditoría sin vulnerabilidades conocidas y pytest con cobertura sobre una prueba temporal. La comprobación del umbral rechazó una rama financiera sin cubrir y un módulo financiero sin importar. Aceptó la cobertura financiera completa con código de interfaz ficticio sin cubrir.

## Esqueleto Flet · T-004

Desde la raíz, ejecutar `uv sync --locked` y luego `uv run --locked flet run src/main.py`. La configuración de Flet toma `src/` como raíz para el empaquetado. La pantalla inicial muestra «Próximos cobros» con un estado vacío en español. El dominio y SQLite se incorporan en las tareas siguientes.

Se abrió y se inspeccionó visualmente la pantalla en Windows con Flet 1.1.4. Pasaron Ruff, mypy, Bandit y la auditoría de dependencias. La detección del encabezado mediante Windows UI Automation no se pudo confirmar. La evidencia posterior está en la [validación móvil](#circuito-móvil-sin-conexión--t-013).

## Dominio base · T-005

Las conversiones de MXN a centavos aceptan texto decimal y valores `Decimal` exactos. Un valor con fracciones de centavo se rechaza. Las funciones de saldo reciben el total vigente y la suma de los pagos efectivos en centavos. Impiden cobros por encima del saldo y totales inferiores a lo cobrado. Un total de $500 con $200 cobrados deja $300 pendientes. Ajustarlo a $600 deja $400 pendientes y conserva los $200 cobrados.

El dominio distingue la fecha de negocio en America/Mexico_City de los instantes de auditoría en UTC. La fecha sugerida de cobro de contado es la de venta y acepta una fecha editada. T-008 y T-009 conectan las reglas de saldo a Flet y SQLite.

Pasaron 31 casos de pytest y se comprobó 100 % de líneas y ramas en `src/alessa/domain/finance/` con `uv run --locked python scripts/check_coverage.py`.

## Catálogo e inventario inicial · T-006

La aplicación abre la base SQLite local desde el almacenamiento persistente de Flet. La primera migración crea productos, clientes, lotes y movimientos, y registra el identificador y la versión de la base. La creación de un producto con inventario inicial guarda el producto, el lote con costo y el movimiento en una sola transacción.

En Windows se abrió la app con una base temporal. Desde Productos se comprobó que el formulario conserva los datos al detectar que falta el costo. Después se guardó un producto ficticio con tres unidades a $80.10 y se consultó el movimiento de apertura. Desde Clientes se registró un cliente ficticio sin teléfono. La reapertura, la unicidad de nombres, el saldo negativo visible y el rollback se comprobaron con pytest. La prueba del faltante partió de un movimiento ficticio en SQLite. El flujo real de venta se incorpora en T-008.

## Compras y gastos · T-007

Compras permite registrar varias partidas, capturar las fechas de recepción y pago efectivas y añadir el envío pagado como gasto vinculado. Gastos permite registrar un nombre, importe y fecha de pago, e identificar un envío independiente. Con envío gratis o sin importe de envío, la compra aporta cero a ese desglose. Para una compra «Por confirmar», el formulario conserva productos y cantidades y permite confirmar o corregir sus costos.

La migración v2 conserva los lotes de apertura y añade compras, partidas, gastos y claves de operación. En Windows, con una base temporal, se confirmó una compra provisional ficticia de $150 a $120 con $30 de envío. También se guardó una compra habitual de dos unidades a $110 cada una. Se comprobó en SQLite que los dos lotes conservan sus costos unitarios y el único registro de envío es de $30.

Pytest cubre la migración v1 a v2 con datos previos, la reapertura, los gastos con y sin vínculo, el rollback y el reintento concurrente. El escenario de una unidad faltante registra primero el lote habitual de $110 y deja pendiente la provisional. Al confirmar esta última como otra compra real por $120, queda una unidad disponible y el desembolso de ambas compras suma $230. La prueba de T-007 partió de una venta simulada en SQLite.

## Registro de ventas · T-008

Desde el menú inferior se abre Ventas. La captura propone el precio por modalidad y permite modificarlo en cada partida. Si hay faltantes, muestra las unidades disponibles y advierte que se creará una compra provisional. Para contado con saldo, se toma la fecha de la venta si la vendedora deja en blanco la fecha de cobro. En abonos se conserva el pago inicial fechado, incluido el de cero. Las ventas en abonos con saldo requieren fecha del próximo abono y admiten un importe esperado informativo.

El caso de uso guarda en una transacción la venta, sus partidas, los movimientos, las asignaciones FIFO, la compra provisional cuando corresponde, el pago inicial y el vencimiento. Pytest comprobó la migración v2 a v3 con datos previos, el costo FIFO de $260 para tres unidades, el rollback y el reintento concurrente. También comprobó que una venta con costo de $240 conserva ese costo después de confirmar la compra provisional a $120. Una venta posterior usa el lote confirmado cuando quedan unidades disponibles.

En Flet para Windows se registró una venta ficticia de contado de $300 con una unidad en inventario a $90 y otra faltante. Se verificaron el aviso, el vencimiento en la fecha de la venta y la compra «Por confirmar» con costo provisional de $150. Se ejercitó también la captura en abonos mediante los eventos de Flet, con cambio de precio, fecha de próximo abono y navegación a Compras. Los pagos posteriores y los ajustes corresponden a T-009.

La revisión comprobó que el precio editado se conserva al alternar entre contado y abonos, incluso si coincide con el precio predeterminado de la otra modalidad. Con dos ventas concurrentes de un producto con una unidad disponible, solo una recibió el costo del lote y la otra generó una compra provisional.

## Cobros y ajustes · T-009

Desde Ventas se abre el detalle de cada operación con saldo, historial y acciones para registrar o corregir pagos, reprogramar la fecha de cobro y ajustar el total. Un pago parcial exige otra fecha de cobro. Cuando un ajuste o una corrección deja saldo en una venta liquidada, la fecha de cobro se captura para programar ese saldo en la misma operación. Cada corrección agrega una revisión. La fecha y el importe de la última revisión alimentan la vista de abonos efectivos.

Pytest comprobó que cambiar a abonos una venta de $500 con $200 cobrados deja $400 pendientes cuando el nuevo total es $600. Corrigió un pago de $200 del 30 de noviembre a $100 del 1 de diciembre, y comprobó que un nuevo total de $150 solo se acepta después de la corrección. También verificó el cierre y la reapertura del saldo, la migración v3 a v4, la reapertura de la base, la reversión ante un error de vencimiento y la validación de dos pagos concurrentes sobre el mismo saldo.

En la prueba de escritorio de Windows se abrió el detalle de venta y se liquidó una venta de $500 con un segundo pago de $300. Al reabrir la base temporal se comprobaron los dos pagos y el cierre del vencimiento. Mediante eventos de Flet se registró un pago parcial, se reprogramó el cobro, se corrigió el importe y la fecha del pago, se bloqueó un ajuste por debajo de lo cobrado y se guardó un ajuste que reabrió el saldo. La cartera de Inicio corresponde a T-010.

La revisión comprobó que una reprogramación sin cambios conserva el historial y que al cambiar un pago parcial a liquidación se puede guardar aunque haya quedado una fecha incompleta en el formulario.

## Cartera en Inicio · T-010

Inicio lista los cobros de contado y en abonos con saldo pendiente. Ordena por fecha esperada ascendente y, cuando coinciden fechas, por fecha de venta e identificador. Muestra cliente, modalidad, saldo y el importe esperado de los cobros que lo tienen registrado. Señala los cobros vencidos y los que vencen hoy con la fecha de negocio de Ciudad de México. Al abrir un cobro, el detalle distingue la fecha esperada de las fechas en que se recibieron pagos. Al volver a Inicio se consultan de nuevo los vencimientos vigentes y los abonos efectivos.

Pytest comprobó el orden de los cobros vencidos, de hoy y futuros, la exclusión de ventas liquidadas, la reprogramación, una corrección que recalculó el saldo y el regreso a cartera al reabrir una venta. En la app de Windows se verificó que el cobro vencido aparece antes de uno futuro, que la lista muestra el importe esperado y que se puede abrir el detalle y volver a cobros. Mediante eventos de Flet también se verificó el estado vacío y la actualización de la lista después de liquidar una venta.

## Estadísticas por periodo · T-011

En Estadísticas, accesible desde el menú inferior, se pueden editar ambas fechas y abrir el cálculo de cada indicador con sus operaciones. El inicio se sugiere con la fecha más antigua de venta, compra o gasto. El fin sugerido es hoy, o la fecha inicial si todos los registros tienen fecha futura. Los gastos se desglosan en compras pagadas, envío y otros gastos. El costo vendido identifica las asignaciones provisionales que quedaron registradas en la venta. Por cobrar incluye todas las ventas abiertas.

Pytest reprodujo el ejemplo del periodo con ventas de $600, cobros de $200, $450 por cobrar, gastos de $410, costo vendido de $260, ganancia bruta de $340 y resultado después de gastos de −$70. También verificó el recálculo del periodo original tras un ajuste en diciembre, una corrección de pago que cambió el mes del cobro, la conservación del costo provisional y los importes acumulados por encima del rango entero de SQLite.

En la app de escritorio de Windows se abrió Estadísticas, se visualizó el periodo sugerido y se consultó el detalle del cobro de $200. Mediante eventos de Flet se verificaron el desglose de envío, la marca de costo provisional, el rechazo de fechas invertidas y el recálculo al seleccionar un solo día.

## Excel y respaldos · T-012

En la versión inicial, la exportación usa los datos del periodo mostrado en Estadísticas. **Resumen** incluye las fechas y los siete indicadores con su cálculo. **Detalle** incluye fecha, tipo, referencia, descripción e importes. Al filtrar por indicador, la suma de su importe aplicado corresponde al total de Resumen. El desglose identifica el envío y los costos provisionales. Los importes que superan la precisión numérica de Excel se guardan como texto decimal exacto. La dependencia de ejecución XlsxWriter 3.3.5 se fija en `uv.lock` y se distribuye como un paquete Python sin extensiones nativas. [Distribución de XlsxWriter](https://pypi.org/project/xlsxwriter/3.3.5/#files)

En Respaldos, accesible desde el menú inferior, se puede guardar una copia, elegir un archivo para restaurar y descargar la copia anterior. El selector móvil recibe el contenido del archivo. En escritorio se elige la carpeta y se conserva cualquier archivo con el mismo nombre mediante un sufijo en la nueva descarga. La validación y la copia SQLite se ejecutan fuera del hilo de interfaz. [Selector de archivos de Flet](https://flet.dev/docs/services/filepicker/)

En Windows se abrió el archivo generado en Microsoft Excel y se comprobaron las dos hojas y los importes de $500 en ventas y $200 cobrados. En la app de escritorio se eligió un respaldo desde el selector nativo, se confirmó el reemplazo y se reabrieron la base restaurada y la copia anterior. Mediante eventos de Flet se comprobó también que cancelar conserva los datos. Pytest verificó el cuadre de cada indicador con su detalle, la omisión del teléfono, la migración de una copia v1, la recuperación de historiales, el rechazo de archivos incompatibles y la conservación de la base ante un bloqueo de escritura.

Durante T-012, la preparación de dependencias de Android incluyó XlsxWriter en las tres arquitecturas y el intento de empaquetado quedó sin APK. T-013A generó el APK de emulador y verificó estos flujos sin conexión. La verificación de exportación y restauración en iOS corresponde a T-013C.

## Circuito móvil sin conexión · T-013

Evidencia y circuito histórico de la versión previa a la revisión financiera.

Instalar una compilación del MVP que incluya T-015 en un dispositivo de prueba con datos ficticios. Registrar plataforma, versión de sistema, dispositivo o simulador y referencia de la compilación. Antes de abrir Alessa, desconectar Wi‑Fi y datos móviles. En Android, comprobar que no hay red predeterminada. En un simulador que comparte la red del equipo, verificar también el aislamiento de esa red. Mantener la desconexión durante la captura, el reinicio, la exportación y la restauración.

1. Abrir Inicio con la base vacía. Comprobar el estado de Próximos cobros y recorrer los destinos del menú, incluidos los que queden en `…`. Cambiar de orientación cuando el dispositivo lo permita y comprobar que se conserva la sección activa.
2. Desde Productos, dar de alta un producto con dos unidades iniciales de $80 cada una. Crear una clienta sin teléfono. Registrar una compra pagada de dos unidades a $100 cada una, con $30 de envío, y un gasto adicional de $20. Comprobar cuatro unidades disponibles.
3. Registrar una venta de contado por tres unidades a $200 cada una y recibir $200. Comprobar $400 pendientes en Inicio, una unidad disponible y $260 de costo FIFO en Estadísticas. En un periodo que incluya todos los registros, comprobar $600 en ventas, $200 cobrados, $400 por cobrar, $250 de gastos, $340 de ganancia bruta y $90 después de gastos.
4. Abrir la venta desde Inicio, reprogramar el cobro, ajustar el total a $650 al pasar a abonos y registrar $50 más. Comprobar $400 pendientes y el historial con los dos pagos y el ajuste. Desde Ventas, registrar otra venta por dos unidades a $200 cada una. Comprobar que se muestra 0 disponible, un faltante y una compra «Por confirmar» con costo provisional de $200. Confirmarla con un costo de $120 y comprobar que el costo registrado en la venta permanece en $300.
5. Exportar un XLSX y comprobar las hojas Resumen y Detalle, el desglose de envío y la marca de costo provisional. Guardar un respaldo SQLite. Cerrar por completo y reabrir la app para comprobar persistencia. Crear un registro adicional, intentar importar un archivo incompatible y cancelar una restauración válida. Comprobar en cada caso que el registro sigue ahí. Restaurar el respaldo y comprobar que el registro adicional desaparece, el historial se recupera y la copia anterior se puede guardar. Usar una ubicación de archivos local durante toda la prueba.

En Windows se verificaron con una base temporal los importes del circuito, los costos FIFO y provisional, el historial de pagos y ajustes, el XLSX y la restauración.

### Android · T-013A

Se compiló e instaló un APK de depuración del MVP con Python 3.12 en el emulador Android 15 (API 35, x86_64). El emulador tenía modo avión activo y ADB informó `Active default network: none`. Con la interfaz se verificaron Próximos cobros vacío, el menú `…`, el destino Ventas y los accesos visibles con dos anchos. Se registraron un producto con dos unidades iniciales, una clienta sin teléfono y una venta de contado de $200 con $50 iniciales. Inicio mostró el saldo esperado de $150.

El reinicio conservó la venta y su saldo. El XLSX guardado mediante el selector nativo tiene Resumen y Detalle con $200 en ventas, $50 cobrados y $150 por cobrar. También se guardó un respaldo, se rechazó el XLSX como archivo incompatible y se comprobó que cancelar conservaba una clienta agregada después. Confirmar la restauración recuperó la venta y el pago, retiró ese registro adicional de la base activa y permitió exportar la copia anterior. Ambas copias pasaron `PRAGMA quick_check`.

También se reprogramó el cobro, se pasó la venta a abonos con un total de $220 y se registró otro pago de $20. El historial mostró $70 cobrados y $150 pendientes. Se registró una compra de dos unidades a $100 con envío de $30, un gasto de $20 y una venta de cuatro unidades de $200 con un faltante. Compras mostró una unidad provisional a $200 y permitió confirmarla a $120. En orientación horizontal aparecieron los ocho destinos y Estadísticas siguió abierta.

Al perder la conexión ADB con el primer emulador, se reprodujeron los movimientos posteriores al primer respaldo en una copia de escritorio y se restauró esa base ficticia en un segundo arranque del emulador sin red. El XLSX de ese arranque mostró $1,020 en ventas, $70 cobrados, $950 por cobrar, $370 en gastos, $560 de costo vendido, $460 de ganancia bruta y $90 de ganancia después de gastos. El detalle mostró los $30 de envío por separado y el costo provisional original de $200. El SHA-256 del APK fue `fa66f6f7ff19726190f67d896b1cf0d2f3f0599ed67e67ff2351b508fc34a35a`.

### Compilación y arranque en iOS · T-013B

La rama temporal `verify/t013-ios` compiló el MVP, lo instaló en un iPhone 17 Pro simulado y realizó dos arranques en frío. La base SQLite llegó al esquema 4, pasó `PRAGMA quick_check` y conservó un registro ficticio insertado entre arranques. La captura mostró Próximos cobros y el menú inferior con `…`. Esta ejecución mantuvo la red del entorno de simulación disponible. [Ejecución y capturas](https://github.com/joseantoniogahez/alessa-app/actions/runs/47590504241)

### Recorrido sin conexión en iOS · T-013C

Aplazado durante el piloto en Android. El proyecto carece por ahora de acceso a un iPhone o a un entorno iOS con la red aislada. Este recorrido incluye los selectores nativos de exportación y restauración, además del resto del circuito descrito arriba. Antes de probar con datos reales en iOS, queda por comprobar la exclusión de la base de los respaldos automáticos del sistema.

## Preparación del piloto Android

El APK de T-013A contiene únicamente `x86_64`. Para el piloto se genera `build/pilot-android/app-debug.apk` con `arm64-v8a`, identificador `com.flet.alessa`, versión `0.1.0` y Android API 24 como mínimo. La configuración de Flet declara `allowBackup = false` y `fullBackupContent = false` para excluir a Alessa de las copias automáticas de Android en la nube. El respaldo manual de la app usa SQLite. [Configuración de manifiesto en Flet](https://flet.dev/docs/publish/android/#application-attributes) · [Respaldo automático en Android](https://developer.android.com/identity/data/autobackup#EnablingAutoBackup)

Se comprobó la firma de depuración con `apksigner` y se verificaron ambos atributos en el manifiesto del APK final con `aapt`. El SHA-256 del archivo generado es `fae8d8fc52240ab6531d8cf9f8f503780cad0900047b6ee1814808105fe49654`. La instalación y el recorrido en un teléfono físico quedan para el piloto.

Con el entorno Android descrito en T-001A, se puede reproducir el APK de depuración desde la raíz:

```text
uv run --locked flet build apk --yes --python-version 3.12 --arch arm64-v8a --flutter-build-args=--debug --output build/pilot-android
```

## Observaciones de revisión para la siguiente etapa

- **Respaldo anterior.** En una prueba con una base temporal, un bloqueo impidió restaurar y se conservaron los datos activos. El intento sí sustituyó la copia anterior interna con una nueva captura de la base activa. Si se necesita conservar la copia de una restauración previa, exportarla antes de intentar otra restauración.
- **Captura retroactiva y FIFO.** En la versión del piloto, una venta fechada el 4 de diciembre usó una unidad de $90 de una compra fechada el 5 de diciembre. T-017 aplica D-039 y limita el costeo a lotes recibidos a más tardar el día de la venta.

## Verificación de persistencia · T-002

Una prueba aislada en SQLite 3.45.3 confirmó que las claves foráneas rechazan vencimientos huérfanos, un índice parcial único rechaza un segundo vencimiento vigente y un rollback revierte la escritura y el cambio de versión al reabrir. Otra prueba aislada verificó que dos compras independientes suman $230 y dejan una unidad disponible tras cubrir un faltante. También comprobó que la última corrección es el único abono efectivo y que el valor original sigue disponible. Ambas pruebas usaron tablas mínimas ficticias. Las verificaciones del esquema completo quedan para la implementación.

- Usar una base temporal para comprobar claves foráneas por conexión, restricciones de unicidad, rollback de ventas y ajustes, y reapertura de la base.
- Probar reintentos con la misma clave de operación y dos conexiones que intenten consumir el mismo lote o registrar un pago sobre el mismo saldo.
- Al incorporar la segunda versión de esquema, migrar una base de la versión anterior con ventas, compras y abonos ficticios. Comprobar la conservación de historiales y el rollback ante error. Ejercitar la restauración con una copia válida e incompatible según T-012.
- Reproducir los [casos del modelo](data-model.md#casos-verificables) cuando se implementen los flujos correspondientes.

## Revisión financiera y cancelaciones

| Tarea | Discrepancia e impacto | Aceptación y verificación |
| --- | --- | --- |
| T-016 | Ventas y fechas de dominio sugerían la fecha de venta. | Venta retroactiva sugiere hoy en zona de negocio y acepta una fecha lejana. |
| T-017 | FIFO omitía la fecha. Compras y Estadísticas conservaban el costo provisional igual al precio. | Comprobar faltante, compra real elegible, lote posterior, reapertura y migración v4. |
| T-018 | Sales.adjust_total conservaba el historial. Detalle y XLSX omitían parte de su presentación. | Probar dos ajustes con fecha, delta, saldo e historial en los reportes. |
| T-019 | Ventas, Inicio, catálogo y reportes carecían de cancelaciones. | Probar cierre, stock, reembolso por fecha, rollback y reintento. |
| T-020 | Compras y estadísticas solo distinguían pagadas y provisionales. | Cancelar y restaurar una compra independiente con stock, flujo e historial. Detectar dependencias. |
| T-021 | Estadísticas y XLSX descontaban compras pagadas de la ganancia. | Validar fórmulas, detalle, costos pendientes, precio original y reversas. |
| T-022 | Una compra vinculada puede cambiar costo, stock o envío. | Bloqueada por decisión de producto. |
| T-023 | No existe entidad ni flujo de pedido anticipado. | Pendiente de decisión de producto. |
| T-024 | La evidencia móvil previa corresponde a la versión anterior. | Ejecutar matriz técnica y registrar escritorio, restauración y plataformas pendientes. |

Probar migración y restauración con datos ficticios v4 y v5.

### Archivos y comprobaciones

- [Sales](../../src/alessa/sales.py), [captura](../../src/alessa/sales_view.py) y [detalle](../../src/alessa/sale_detail_view.py). Comprobar el vencimiento, los cambios de precio, la cartera y la reversión con [ventas](../../tests/test_sales.py), [cobros](../../tests/test_sale_collections.py) y [eventos Flet](../../tests/test_sales_view.py).
- [Purchases](../../src/alessa/purchases.py), [inventario](../../src/alessa/inventory.py) y [Compras](../../src/alessa/purchases_view.py). Comprobar confirmación, restauración, dependencias, rollback y reintento con [compras](../../tests/test_purchases.py) y [revisión financiera](../../tests/test_financial_revision.py).
- [Statistics](../../src/alessa/statistics.py), [fórmulas](../../src/alessa/domain/finance/statistics.py), [Estadísticas](../../src/alessa/statistics_view.py) y [Excel](../../src/alessa/excel.py). Contrastar importes en [estadísticas](../../tests/test_statistics.py) y verificar hojas, fórmulas e historiales en [Excel](../../tests/test_excel.py).
- Las [migraciones](../../src/alessa/database.py) y [validación de respaldos](../../src/alessa/backups.py). Comprobar migración v4, fallo transaccional y restauración v5 con [revisión financiera](../../tests/test_financial_revision.py) y [respaldos](../../tests/test_backups.py).

### Recorrido de la revisión

1. Abrir una base ficticia anterior o restaurar su respaldo. Revisar las fechas, abonos y ajustes migrados. Comprobar el costo anterior y el costo vigente de una compra elegible.
2. Capturar una venta retroactiva de contado. Comprobar fecha de cobro sugerida, edición de fecha y costo pendiente si el único lote se recibió después. Registrar o vincular una compra elegible y revisar que el importe acordado y los pagos se conservan.
3. Ajustar el total dos veces y abrir el detalle de venta y el XLSX. Revisar original, deltas, motivos y las fórmulas de rentabilidad y efectivo.
4. Cancelar la venta. Comprobar la salida compensada, vencimientos cerrados e historial de pagos. Registrar un reembolso en otro periodo y verificar su salida de efectivo.
5. Cancelar y restaurar una compra independiente. Verificar su historial, movimiento de stock y efectivo por periodo. Comprobar el estado de una compra con envío vinculado.
6. Guardar y restaurar un respaldo. Reiniciar la app y revisar el historial recuperado. Registrar las comprobaciones ejecutadas y la plataforma.

### Evidencia de la revisión

- En Windows con Python 3.12.7 pasaron 108 pruebas. El hook de cobertura confirmó 100 % de líneas y ramas en el dominio financiero. También pasaron los hooks de Ruff, detección de secretos, mypy, Bandit y auditoría de dependencias, ejecutados con los comandos de T-014. Las pruebas usaron bases ficticias temporales y verificaron migración v4, rollback, restauración v5 y el rechazo de un cambio de estado anterior a la creación de una compra por confirmar. Se ejercitaron también los eventos Flet de cancelación y restauración de una compra en Windows, con historial y cambios de existencia.
- En un emulador Android 15 (API 35, x86_64) se instaló la compilación de depuración, se activó el modo avión y se comprobó que el sistema carecía de red predeterminada. Desde Respaldos se restauró una base v4 ficticia. En la interfaz se registraron el segundo ajuste, la cancelación y el reembolso en días distintos. Después de reiniciar el emulador se verificaron la cartera vacía, los dos ajustes, el cobro corregido, los costos legados y reales y los dos movimientos compensatorios en la base v5. El SHA-256 del APK fue 9c8c6c70ef379fbf238732c85ea7a294b877dafcfbaf44f7225a408c06754b8d.
- Desde el emulador se guardaron el XLSX y un respaldo SQLite usando el selector local. Se inspeccionaron las hojas, las fórmulas y la integridad del respaldo v5. La pérdida recurrente de conexión con el emulador dejó pendiente el recorrido interactivo completo de captura retroactiva y cambios de estado de compras en Android. Esos casos se cubrieron en Windows con pytest y eventos Flet.
- iOS y dispositivos físicos quedan pendientes para esta revisión.
