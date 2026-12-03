# Lecturas Clockify del proyecto preparadas en base

Continuación local del 30/11/2026 en `codex/hector`. Se conserva la interfaz,
los permisos, las respuestas y las reglas de los servicios originales.

## Alcance

Cuatro lecturas pasan a `OperationalPreparation`/`EvidenceDocument` existentes:

| Servicio | Tipo preparado |
| --- | --- |
| Rango de fechas Clockify | `project_clockify_range` |
| Etapas, suspensiones e histórico | `project_clockify_stages` |
| Registros detallados | `project_clockify_entries` |
| Resumen de tareas y etiquetas | `project_clockify_tasks` |

La API conserva sus endpoints, `{data, meta}`, permiso `view_operations` y
alcance completo. Los cuatro registros internos RPC usan el mismo lector.
Los diagnósticos y escrituras de conexión no se sustituyen ni se declaran
migrados. No se agrega una tabla o migración por pestaña.

Se reutilizan `project_rpc` y `project_views` con proveedor explícito de
fuentes locales. La inyección del cargador conserva el comportamiento anterior
cuando no se usa. No se reescriben deduplicación, filtros S#/CR#, tareas activas,
etiquetas de inversión, redondeos ni fechas. Los registros conservan su
precisión interna; el redondeo visual vigente permanece en el frontend.

Registros y tareas mantienen el rango del Summary Azure cuando existe, y su
error cuando faltan fechas. El helper histórico de rango/etapas conserva su
contrato propio de MPB/Histórico; no se agrega una nueva prioridad de fechas.
Esta migración no reconstruye un plan original ni sustituye datos faltantes.

## Preparación y consultas

Identidad por ID exacto, sección, día, generación de fuentes y configuración.
La preparación descubre la población vigente y los dashboards/selecciones ya
conocidos, usa un candado DB y publica atómicamente tras comprobar que las
fuentes siguen siendo las mismas. Los cuerpos parciales se publican como
parciales; no se reutiliza una generación anterior.

La sincronización y el precalentamiento invocan la preparación al final de
`prepare_known_periods`, después de entidades y consumos de cuenta. Selecciones
nuevas calculan sólo con hechos locales, sin publicar desde la petición.
Forzar un refresco no permite HTTP ni caché compartida desde estos lectores:
descargar fuentes y preparar resultados son pasos separados.

```powershell
.\.venv\Scripts\python.exe manage.py prepare_project_clockify --apply
```

`--proyecto` es repetible y añade selecciones; se conservan las conocidas.
Sin `--apply` no publica. El comando no descarga ni modifica horas o fuentes.

## Tareas Clockify fuera de las pantallas

La comprobación inicial encontró todos los catálogos locales de tareas sin
sincronizar. El servicio anterior podía descargarlos bajo demanda; eliminarlos
sin mover esa descarga podía dejar el desglose por fase incompleto.

`sync_datastore`, en modo operativo DB, ahora pide
`sync_read_sources --tasks-conocidos`. Se resuelven los IDs internos con el
matcher nativo y se consultan una sola vez los proyectos Clockify resultantes,
con máximo cuatro clientes HTTP independientes. No se descargan las tareas de
todos los proyectos del workspace ni se inventan vínculos.

La publicación mantiene las tablas de catálogo existentes. Una lista vacía
confirmada es distinta de una tarea sin sincronizar. Se valida la respuesta
completa antes de reemplazar tareas. Las descargas fallidas conservan las
copias válidas y su fecha original, y el job informa el fallo. Para este flujo,
refrescar el catálogo de proyectos no borra la vigencia de las tareas antes
de intentar descargarlas. El modo anterior de `sync_catalog` conserva su
comportamiento por defecto.

Sincronización independiente, usando sólo el catálogo local de proyectos:

```powershell
.\.venv\Scripts\python.exe manage.py sync_project_tasks --apply
.\.venv\Scripts\python.exe manage.py prepare_project_clockify --apply
```

Sin `--apply`, `sync_project_tasks` sólo resuelve IDs locales, sin red ni
escrituras. Sus sincronizaciones cambian la generación: después deben renovarse
también los demás resultados conocidos. El flujo completo `sync_datastore`
ya hace esa renovación. El comando independiente no afirma reconstruirlos.

El servicio nativo de tareas captura un fallo de metadatos y puede devolver
`ok=True` con tareas vacías. Se conserva exactamente ese cuerpo para no cambiar
su contrato, pero la preparación marca `complete=False` si faltó el catálogo.
Un rango con fechas nulas también queda parcial, sin inventarlas.

## Validación local

Se consultó Clockify con GET y se guardaron 410 tareas de 103 proyectos en
las tablas de catálogo existentes. Se usó el acceso de red autorizado tras
fallar la resolución DNS en el entorno restringido. Un ID interno quedó
pendiente de coincidencia: `AEC.003_S1`. No se modificaron horas, proyectos,
tareas ni otros datos en Clockify, Sheets o Azure.

Los resultados conocidos se renovaron tras ese cambio de generación. La
renovación amplia llevó aproximadamente 4 min 50 s (Finanzas 134 s,
Operativa 155 s y Comercial 1 s); es preparación de todos los cortes conocidos,
no tiempo de carga de una pantalla. Conservó avisos parciales de origen.
La cotización comercial anterior había vencido: se sincronizó la misma fuente
pública y se prepararon de nuevo cinco selecciones comerciales, las cinco
completas, sin modificar la política de vigencia ni tipos de cambio fijos.

Evidencia: `outputs/project-clockify-prepared-20261130/validation.json`,
`before-tasks-validation.json`, `repreparation.json` y
`commercial-refresh.json`.

| Bloque | Completo | Parcial |
| --- | ---: | ---: |
| Rango histórico/MPB | 82 | 37 |
| Etapas históricas | 26 | 93 |
| Registros Clockify | 117 | 2 |
| Resumen de tareas | 116 | 3 |

Son 476 bloques de 119 proyectos, con 56,326 filas de registros en los cuerpos
de presentación. No representan registros únicos nuevos de Clockify. La
ausencia de etapas históricas no implica que un proyecto no tenga horas o
calendario Azure; se conserva el contrato específico de cada helper.

Veinte comparaciones de cuerpo completo con las funciones RPC nativas,
inyectando el mismo proveedor local, coinciden: cuatro secciones para
`AMK.008_S5`, `AMK.009_S3`, `AMK.004_CR`, `GPO.004_S3` y `AER.NEM.003`.
El recálculo de respaldo se bloqueó al comprobar las lecturas publicadas.
Tiempos 0.0012–0.0043 s, sin afirmar tiempos de página, PostgreSQL o carga
concurrente. La comparación posterior utiliza los metadatos de tareas ya
sincronizados, no el estado inicial incompleto.

Generación final `111:13459`, antes de descargar tareas `111:13356`. Se
conservan exactamente los 549,151 registros y 1,987,156,105 segundos Clockify,
las huellas de todos los snapshots de hojas y las de cierres/correcciones de
Facturabilidad y las tres tablas KPI DM, incluso frente a la evidencia anterior
a sincronizar tareas. `quick_check=ok` y cero violaciones FK. El cotejo y la
renovación derivada bloquean HTTP y métodos de caché compartida; sólo los
comandos de fuente realizaron las descargas explícitas indicadas.

274 pruebas backend dirigidas aprobadas en una corrida: paridad congelada,
API/RPC, alcance, errores, publicación, cambio de generación, tareas vacías,
metadatos faltantes, fallos de descarga, contexto de refresco y jobs. Siete
E2E aprobados en una corrida: dos nuevos en 1450/390 con lectura preparada real,
filtro de registros y CSP sin errores/desborde; tres de rango/entrada/refresco
y dos de error de registros existentes. Se actualizó una expectativa antigua
de `49.86 h` a `50 h` para respetar el redondeo visual ya aprobado; no cambió
código de interfaz ni cálculos. No se regeneraron referencias congeladas.

Ruff dirigido, mypy de cuatro módulos propios con `--follow-imports=silent`,
Django check, migraciones sin cambios y diff-check aprobados. No se afirma
suite completa, aceptación visual integral o validación de Genesis.

## Límites

No se alteran los bloqueos funcionales de origen: `AER.MCC.005` sigue sin
fechas del bloque en Azure; `NSC.001_S1` sigue sin rango histórico y con la
ambigüedad de Summary ya documentada. Otros proyectos sin histórico conservan
el error del helper de etapas, aunque sus registros tengan un rango Azure
válido. Los AER/T&M no requieren que se inventen etapas históricas.

Quedan otros lectores AER/T&M, planeación/recursos manuales, paneles/acciones
Azure, comerciales y vistas cerradas legadas antes de retirar el backend
general de archivos. Continúan pendientes SQL mensual ROC y el portado,
runner de jobs, concurrencia y retención en Genesis. Sin cambios de `.env`,
push, despliegue, purga, permisos forzados ni automatismos de cierre/KPI.

El siguiente bloque AER necesita tratar primero su efecto lateral vigente:
`AerStore.ensure_sheets` puede crear hojas y completar encabezados incluso al
leer el dashboard. No sustituir su escritor por uno nulo ni permitir escrituras
desde la preparación sin resolver explícitamente ese contrato, junto con la
actualización local posterior a las acciones manuales.
