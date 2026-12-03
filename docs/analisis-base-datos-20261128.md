# Análisis de la base de datos de Dashboard Management

Revisión del 28 de noviembre de 2026. Base local: `C:/beecker_dashboard/db.sqlite3`.

**Actualización posterior:** las cifras de esta auditoría describen la base antes de optimizarla. Con autorización de Héctor se compartieron evidencias y horas ROC: el archivo pasó de 6.46 a 2.02 GiB, conservando los datos verificados. Hay ahora 50 tablas por los dos almacenes internos nuevos. Ver [implementación y validaciones](almacenamiento-compartido-20261128.md); se conserva este inventario anterior como evidencia del diagnóstico.

La base tiene mecanismos correctos para operar el dashboard local: transacciones, índices, identidades únicas, trazabilidad de sincronización y cierres persistidos. Para Genesis recomiendo PostgreSQL y mejorar la organización de evidencia, vínculos y datos financieros. Migrar el archivo tal como está no corrige por sí mismo el crecimiento ni los problemas de identificación.

## 1. Qué tenemos actualmente

- Motor real: SQLite; aplicación Django 5.2.3; modo WAL y espera de bloqueo de 30 segundos.
- Tamaño: 6.93 GB decimales / 6.46 GiB, como suele mostrarse en Windows.
- 48 tablas: 38 propias de datastore/portal y 10 de Django.
- 1,686,812 filas sumadas entre todas las tablas. Son filas físicas, no entidades de negocio únicas.
- 84 índices contando los automáticos de claves únicas y 30 referencias de clave foránea.
- Horas Clockify: 548,759 registros, en 28 meses entre agosto de 2024 y noviembre de 2026.
- Histórico Azure: 783,793 revisiones de julio de 2021 a noviembre de 2026; 228,682 filas actuales de work items.
- 454 proyectos Azure; 1,625 proyectos de negocio; 297 personas; 254 clientes canónicos.
- 34 copias de hojas Sheets; 28 corridas de extracción, de las que 27 tienen fuentes persistidas.

El inventario completo de tablas, columnas, tipos, nulabilidad, claves, relaciones e índices está en [diccionario-tablas.md](../outputs/database-review-20261128/diccionario-tablas.md). El [schema.sql](../outputs/database-review-20261128/schema.sql) contiene sólo estructura SQLite; no contiene registros ni credenciales.

Relaciones actuales principales, resumidas; las flechas representan referencias entre tablas:

```mermaid
flowchart TD
    Proyecto[Project] --> Cliente[Client]
    Proyecto --> Persona[Person]
    AliasCliente[ClientAlias] --> Cliente
    AliasPersona[PersonAlias] --> Persona
    Mes[ClockifyMonthSync] --> Corrida[SyncRun]
    WI[AzureWorkItem] --> Azure[AzureProject]
    Iteracion[AzureIteration] --> Azure
    Revision[AzureWorkItemRevision] --> Feed[AzureHistoryFeed]
    Fuente[EvaAzureSource] --> Extraccion[EvaExtraction]
    Bloque[EvaScopeSnapshot] --> Fuente
    Corte[AzureHistoricalCut] --> Fuente
    Corte --> Feed
    Metrica[DmKpiMetric] --> Observacion[DmKpiObservation]
    Observacion --> Periodo[DmKpiPeriod]
    Observacion --> Extraccion
    HoraROC[RocClockifyEntry] --> ImportacionROC[RocClockifyImport]
```

ClockifyTimeEntry no tiene claves foráneas al proyecto/persona canónicos: conserva sus IDs externos como texto. Esa distinción importa para interpretar los vínculos pendientes.

## 2. Pruebas de consistencia realizadas

| Revisión | Resultado |
| --- | --- |
| SQLite PRAGMA quick_check | ok |
| Claves foráneas huérfanas | 0 |
| Migraciones pendientes | 0 |
| Tablas de modelos contrastadas por columnas | 47, sin diferencias |
| Duraciones negativas Clockify / ROC | 0 / 0 |
| Horas Clockify sin fecha | 0 |
| Horas en un mes distinto de su fecha | 0 |
| Diferencias entre conteos/segundos mensuales y control de sincronización | 0 en los 28 meses |
| Work items duplicados dentro de proyecto, tipo de lectura e ID externo | 0 grupos |
| Iteraciones duplicadas por proyecto y path | 0 grupos |
| Revisiones con fecha anterior a la revisión precedente | 0 |
| IDs Clockify repetidos entre personas canónicas | 0 grupos |

Las claves foráneas están activas en la conexión Django. Estas comprobaciones validan estructura y consistencia técnica; no certifican que una hora, venta o clasificación sea comercialmente correcta.

## 3. Qué está bien diseñado

1. **Publicación con transacciones.** Clockify descarga y valida el mes antes de reemplazarlo. Azure reemplaza un proyecto y sus hijos de forma transaccional. Sheets publica las hojas leídas en una transacción. Un fallo no debería exponer medio lote de ese ámbito.
2. **Identidades y restricciones.** Horas por entry_id; revisiones por feed/work_item/revision; fuentes por extracción/proyecto; cierres por mes/vista/versión. Las métricas de DM tienen restricciones de conteos coherentes.
3. **Índices pertinentes.** EXPLAIN QUERY PLAN confirma el uso de índices para Clockify por proyecto/mes, persona/rango y revisiones Azure por feed/proyecto/fecha.
4. **Precisión de horas.** La duración general se conserva en segundos enteros. El redondeo de la presentación no destruye las horas fuente.
5. **Trazabilidad.** Existen corridas, cobertura mensual, fecha de observación, revisión de fuentes y generación para invalidar cachés. Los cierres DM/facturabilidad se separan del dato vigente.
6. **Original y derivado distinguibles.** Conservar JSON fuente facilita reproducir decisiones y soportar campos variables de Azure; no es incorrecto usar JSON por sí mismo.
7. **Base preparada para evolución.** Hay migraciones Django y configuración para DATABASE_URL. No se necesita desechar toda la implementación para llegar a PostgreSQL.

Evidencia principal: apps/datastore/models.py, apps/portal/models.py, services/clockify_sync.py, services/azure_store.py, services/locks.py y core/data_cache.py.

## 4. Dónde está el tamaño y por qué importa

| Tabla / contenido JSON | GB de contenido | GiB de contenido | Equivalente frente al archivo |
| --- | ---: | ---: | ---: |
| `datastore_evaazuresource` | 4.835 GB | 4.503 GiB | 69.7% |
| `datastore_azureworkitem` | 1.095 GB | 1.020 GiB | 15.8% |
| `datastore_azureworkitemrevision` | 0.282 GB | 0.262 GiB | 4.1% |
| `portal_rocclockifyentry` | 0.077 GB | 0.072 GiB | 1.1% |
| `datastore_evascopesnapshot` | 0.041 GB | 0.038 GiB | 0.6% |
| `datastore_sheetsnapshot` | 0.002 GB | 0.002 GiB | 0.0% |

Este cuadro mide bytes del contenido JSON, no la asignación física exacta de cada tabla ni sus índices. La biblioteca SQLite disponible no incluye dbstat; por eso no se presenta un reparto físico inventado.

El principal contenido está en EvaAzureSource.payload: Summary y eva_evidence se vuelven a guardar en cada extracción. Hay 12,186 fuentes para 454 proyectos repartidas entre 27 extracciones. La extracción más reciente contiene 231.6 MB de payload. En la fuente de mayor tamaño, prácticamente todo está dentro de eva_evidence.

Dos extracciones del 26 de noviembre ocupan alrededor de 231.5 MB de payload cada una, con volúmenes casi iguales. Esto demuestra que se guardan evidencias completas por corrida; no demuestra que todos sus valores sean idénticos. Si se conservara una corrida similar por día, sólo esos payloads sumarían aproximadamente 85 GB decimales por año. Es una extrapolación, no una medición del crecimiento futuro real.

La base tiene apenas 117 páginas completamente libres, unos 468 KiB. VACUUM no eliminaría los gigabytes de evidencia válida. Puede reorganizar páginas, pero no sustituye el rediseño de almacenamiento.

**Mejora propuesta:** registrar cada observación y su fecha, pero almacenar una sola versión de evidencia sin cambios mediante identidad/revisión/hash; las observaciones apuntan a esa versión. Los documentos extensos pueden archivarse en almacenamiento de objetos con hash, versión y acceso controlado. No borrar capturas vinculadas a cierres, KPI aprobados o reconstrucciones históricas.

## 5. Hallazgos que conviene corregir

| Prioridad | Hallazgo comprobado | Implicación y propuesta |
| --- | --- | --- |
| Antes del despliegue | SQLite local con fallback si falta DATABASE_URL | Genesis debe exigir su PostgreSQL configurado. Fallar explícitamente si falta la configuración de producción; no crear un SQLite nuevo en silencio. |
| Antes del despliegue | ACCESS_ENFORCED=False y cero usuarios locales | Es el modo local actual, no una auditoría del servidor. Configurar identidad, roles y alcance de Genesis y probarlos antes de activar controles. No encender la bandera dejando accesos sin configurar. |
| Alta | Evidencia completa repetida por extracción | Separar observación, versión fuente y resultados derivados. Retención según dependencias de cierres; no purga ciega de histórico. |
| Alta | Revenue y tarifas se consumen desde matrices JSON de Sheets; no hay tablas propias de reconocimiento de ingresos o tarifas históricas | Añadir filas tipadas, fechas efectivas, moneda, fuente y versión. Guardar el original para auditoría. El dato cerrado debe poder reproducirse aunque cambie la hoja. |
| Alta | La identidad del feed histórico incluye el valor del PAT en su hash | Rotar la credencial puede abrir otro feed y dejar el histórico previo fuera de la selección activa. Usar identidad estable de organización/alcance y separar la credencial del identificador histórico. Hoy las revisiones están en un solo feed; no se comprobó duplicación por rotación. |
| Media | 82,180 registros ROC coinciden por ID y duración con la tabla general de horas | Se mantiene una copia adicional, además del raw. Compartir el hecho de horas y guardar por separado pertenencia ROC, clasificación, importación y vigencia; preservar los cortes distintos cuando sus fuentes difieran. |
| Media | Los registros generales de horas guardan project_id/user_id externos como texto, sin FK al catálogo canónico | Es razonable para no perder una fila fuente sin catálogo, pero falta un vínculo validado adicional con estado pendiente/resuelto, vigencia y auditoría. No imponer matches por nombre ni eliminar filas sin relación. |
| Media | 5 proyectos canónicos sin cliente; 1,255 sin DM; 15 variantes sin proyecto base registrado | Son huecos de catálogo, no necesariamente errores en proyectos activos: el inventario incluye proyectos históricos. Validar cobertura por proyectos vigentes y fuente, sin inferir responsables. |
| Media | AzureWorkItem y AzureIteration no tienen unicidad de la identidad lógica en el modelo | Hoy no hay duplicados. Tras confirmar semántica, proteger project/kind/work_item_id y project/path con restricciones y pruebas de concurrencia. |
| Media | ROC no declara el CHECK de duración no negativa que sí tiene Clockify general; el plan original valida sus fechas en el servicio | Añadir defensas de BD para invariantes ya aprobadas, además de la validación del formulario. No imponer reglas nuevas de negocio. |
| Media | Parte del cálculo monetario usa float y resultados financieros viven en caché de archivos | Persistir importes/tarifas como NUMERIC/Decimal y cierres reproducibles. Verificar paridad antes de cambiar la implementación; esta revisión no demuestra un error monetario de redondeo. |
| Operación | La caché actual es de archivos y los respaldos grandes se acumularon sin retención automática | Para varios workers/servidores usar almacenamiento compartido adecuado o resultados precalculados. Respaldos fuera de la carpeta de la app, con retención, monitoreo y restauraciones probadas. |

La publicación es atómica por mes/proyecto/hojas, no por todas las fuentes a la vez. Para un corte financiero cerrado conviene un manifiesto que identifique versiones de Sheets, horas y Azure, fecha de corte y versión de reglas. Las marcas de frescura actuales son útiles, pero no equivalen a un cierre financiero inmutable.

Una búsqueda exploratoria de horas por project_name produce SCAN. Las lecturas normales por ID/mes sí usan su índice. No agregaría índices a todas las columnas: medir las consultas reales en PostgreSQL, con EXPLAIN (ANALYZE, BUFFERS), antes de elegir índices compuestos o índices JSON.

## 6. Motor y arquitectura que recomiendo para Genesis

**PostgreSQL como base relacional principal, con el ORM y migraciones de Django.** El motivo es la combinación de usuarios web, sincronizaciones que escriben, históricos, relaciones y reportes financieros; no que un archivo de 6.5 GiB sea por sí solo inválido para SQLite.

SQLite es adecuado para desarrollo, uso local o cargas limitadas. Su documentación indica que admite un escritor por archivo a la vez y recomienda valorar un motor cliente/servidor cuando hay muchos escritores o varios servidores. WAL mejora la convivencia de lectores y escritor, pero no elimina esa limitación. [SQLite](https://www.sqlite.org/whentouse.html), [WAL](https://www.sqlite.org/wal.html).

En PostgreSQL conservaría columnas tipadas para IDs, fechas, estados, relaciones, cantidades e importes; JSONB para los campos variables que lo justifiquen. JSONB puede indexarse, pero no conviene convertir cada documento completo en la unidad principal de consulta. [JSON de PostgreSQL](https://www.postgresql.org/docs/16/datatype-json.html).

Para dinero y tarifas usaría NUMERIC con la escala acordada con Finanzas; horas en segundos y conversiones precisas. NUMERIC es exacto; real/double precision son aproximados. [Tipos numéricos](https://www.postgresql.org/docs/16/datatype-numeric.html).

Propuesta de capas dentro del módulo, sin exigir varios servidores ni microservicios:

```mermaid
flowchart LR
    A[Clockify Azure Sheets HubSpot] --> B[Sincronizaciones y cobertura]
    B --> C[Fuentes originales versionadas]
    C --> D[Datos tipados y vínculos validados]
    D --> E[Resúmenes mensuales y cierres]
    E --> F[API y dashboard]
    C --> G[Archivo de evidencia extensa]
```

| Entidad a mantener o añadir | Contenido clave |
| --- | --- |
| Cliente, persona, proyecto | ID interno estable; alias y proveedores separados. Reutilizar las tablas actuales cuando sirvan. |
| Vínculo externo | Sistema, workspace/organización, ID externo, proyecto/persona internos, estado, vigencia, autor y motivo. |
| Registro de horas | ID fuente único, fecha, segundos, persona/proyecto externos y vínculos internos opcionales. Una referencia de negocio por registro. |
| Pertenencia y clasificación ROC | Persona/grupo/servicio con vigencia y evidencia, independiente de la copia física de horas. |
| Tarifa histórica | Persona/banda, inicio/fin efectivo, importe exacto, moneda y fuente. |
| Revenue reconocido | Oportunidad, proyecto, periodo, fecha de reconocimiento, importe, moneda, estado y servicio comercial/operativo separados. |
| Evidencia versionada | Revisión/hash/contenido y referencia del origen. Cada observación conserva su fecha sin duplicar todo el contenido. |
| Cierre financiero | Periodo y alcance, versiones de fuentes y reglas, revenue/costo/margen, parciales, autor y fecha de publicación. |

No recomendaría MongoDB como reemplazo principal, ni introducir ahora un data lake, Kafka o un almacén analítico separado sólo por el número de filas. El modelo combina relaciones y reportes que encajan en SQL. Tampoco particionaría todas las tablas desde el inicio: primero medir en la PostgreSQL de la versión aprobada de Genesis. La documentación de PostgreSQL advierte que los beneficios de particionado dependen del volumen y patrón de uso. [Particionado](https://www.postgresql.org/docs/16/ddl-partitioning.html).

## 7. Orden propuesto de trabajo

1. Acordar con el responsable de Genesis versión/motor, límites de almacenamiento, roles, alcance financiero y requisitos de recuperación. Respaldos regulares fuera de la app y restauración de prueba; PostgreSQL permite dumps, respaldos físicos y recuperación por WAL. Elegir con el equipo el mecanismo y retención. [Respaldo y restauración](https://www.postgresql.org/docs/16/backup.html).
2. Migrar una copia de validación con migraciones e importador verificable. Comparar conteos, segundos por mes, vínculos, KPI cerrados y reportes financieros. No conectar producción durante esta fase.
3. Resolver versiones de evidencia y manifiestos de corte antes de aumentar la frecuencia de extracciones. Conservar lo necesario para auditoría y cierres.
4. Añadir vínculos externos e historial de tarifas/revenue tipados sin alterar los cálculos vigentes. Validar con Finanzas y mantener paridad.
5. Incorporar resúmenes mensuales y trabajos de sincronización de Genesis. Medir consultas, memoria, tiempos y concurrencia; después decidir índices, archivado o particionado.

## 8. Alcance de esta revisión

Se ejecutaron lecturas de esquema, conteos, PRAGMA quick_check, foreign_key_check, comprobaciones agregadas y planes EXPLAIN sobre el SQLite local. Se contrastaron modelos y migraciones. No se modificó la base, no se ejecutó VACUUM, no se eliminaron datos, no se cambiaron cálculos y no se realizó un despliegue.

No se midió carga concurrente real en PostgreSQL ni se inspeccionaron credenciales, cifrado, roles o respaldos del servidor de Genesis. No se certifica aquí la exactitud comercial de ingresos/horas ni la configuración de producción. La ausencia de cierres EVA y planes originales en esta copia no demuestra pérdida: son tablas con cero filas y hay funcionalidades deshabilitadas o aún no capturadas.

Archivos de evidencia: outputs/database-review-20261128/inventory.json, payload-analysis.json, snapshot-analysis.json, additional-checks.json y model-parity.json. Los exportables contienen estructura/agregados; no incluyen filas con datos de empleados ni ventas.

El DDL exportado se ejecutó en una base SQLite en memoria y recreó las 48 tablas sin registros. Es una comprobación del export de estructura, no una prueba de migración ni de carga en PostgreSQL.
