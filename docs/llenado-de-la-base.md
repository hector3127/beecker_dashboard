# Cómo se llena la base de datos

## Fuentes propias de Rentabilidad de cuentas

La hoja `Clientes` pertenece al módulo nuevo EVA Account Profitability.
Se guarda en sus tablas `profitability_*`, con versión e identidades propias;
no alimenta el catálogo operativo ni invalida los informes existentes.
Para actualizar sólo ese módulo:

```powershell
.\.venv\Scripts\python.exe manage.py sync_profitability_sources
```

La sincronización general también la incluye, conservando esta separación.
Un error de `Clientes` se informa en Rentabilidad y no impide guardar las
hojas existentes. Los nombres no sustituyen los IDs oficiales de cuenta ni
confirman automáticamente su correspondencia con los proyectos actuales.

### Alcance de Planilla Máster y tarifas (08/12/2026)

Héctor establece el **01/01/2026** como inicio de los cálculos de la nueva
integración de Planilla Máster y tarifas, incluyendo los ejercicios siguientes.
La importación de la Planilla está aplicada en la base local desde el
08/12/2026. Su conexión con los cálculos existentes requiere una fase posterior.

- Incluir a las personas con un periodo laboral que coincida con 2026 o un
  ejercicio posterior, aunque su fecha de alta sea anterior.
- Conservar altas, bajas, reingresos y cambios anteriores como antecedentes
  para establecer la banda y situación vigentes al inicio de 2026. Una banda
  actual no acredita por sí sola la banda de un periodo anterior.
- Valorar las horas desde 2026 con la banda vigente en su fecha y la tarifa
  confirmada para ese ejercicio. Conservar las tarifas de cada año al agregar
  las del siguiente; una tarifa faltante permanece pendiente.
- Este alcance corresponde a la integración nueva. Los registros históricos
  existentes y las reglas de los informes actuales se conservan.

### Importar y actualizar Planilla Máster

Configurar `PLANILLA_MASTER_SPREADSHEET_ID` con el archivo de RH compartido
con la cuenta técnica en modo lector. Es una fuente distinta del Panel Scrum;
no sustituye `GOOGLE_SPREADSHEET_ID`.

```powershell
.\.venv\Scripts\python.exe manage.py migrate profitability
.\.venv\Scripts\python.exe manage.py sync_workforce --dry-run
.\.venv\Scripts\python.exe manage.py sync_workforce
```

El comando usa exclusivamente lectura de Google Sheets. Publica las cuatro
pestañas juntas en una revisión propia de `profitability_sourcesnapshot` y las
normaliza en `WorkforcePerson`, `EmploymentPeriod` y `WorkforceChange`.
Guarda pestaña/fila de origen, conserva reingresos y antecedentes, y distingue
cambios fechados de solicitudes en pausa, canceladas o en proceso. Si falla la
lectura o validación, conserva la última publicación válida y registra el error.
Las filas retiradas de la fuente quedan como evidencia con `present=False`.

Los nombres completos se normalizan y cruzan con los registros Clockify
locales desde 2026 y con las identidades/alias existentes. Sólo se asigna un ID
cuando la coincidencia es única y no se comparte entre nombres distintos de
esta importación. Los vínculos ambiguos quedan pendientes. No escribe en el
catálogo original de personas ni en `Bandas/rol` o `Master rates`.

`sync_dashboard` incluye esta importación cuando el ID está configurado, antes
de la preparación final. El comando independiente no reconstruye los reportes
anteriores ni cambia su revisión. `sync_datastore` y
`sync_profitability_sources` conservan su alcance previo; para RH se usa
`sync_workforce` o la ejecución general `sync_dashboard`.

Comprobación real inicial: 63 vigentes, 142 periodos de baja y 116 cambios
(111 fechados y 5 no ejecutados). Los 114 nombres con algún periodo laboral
que coincide con 2026 en adelante tienen un vínculo único con Clockify,
incluidos los 63 vigentes. Se conservan dos discrepancias entre banda vigente
e histórico y dos movimientos con datos de puesto incompletos. Una segunda
importación mantuvo revisión 1 y los mismos conteos, sin duplicados.

### Estimación operativa por Planilla en Rentabilidad

El detalle de proyecto del módulo nuevo consulta
`/api/v1/profitability/project-workforce/` con cuenta, Project ID y periodo.
Requiere el permiso de costos y pertenencia exacta del proyecto a la cuenta
autorizada. Usa registros Clockify locales, los alcances existentes de
proyecto/tarea/fecha/país, y las bandas documentadas en Planilla para cada
fecha desde 2026. No convierte la banda vigente de hoy en banda histórica.

Para conservar las tarifas estándar de un ejercicio confirmado, después de
sincronizar `Master rates`:

```powershell
.\.venv\Scripts\python.exe manage.py import_workforce_rates --year 2026
```

El año es obligatorio. `AnnualRateSchedule` conserva las revisiones de cada
ejercicio; repetir una captura idéntica no genera otra. Al preparar 2027 se
debe indicar 2027 y sus tarifas confirmadas, conservando las de 2026. Si Flor
completa bandas del ejercicio 2026, repetir el comando con ese año registra
una revisión nueva. La sincronización nocturna de RH no supone que una hoja
sin columna de año corresponda automáticamente al nuevo ejercicio.

La tarjeta y tabla de **Costo operativo estimado** usan esta fuente, con año,
revisión de tarifa y fila de origen de la banda. El estado de resultados y
el GM acumulado conservan la referencia financiera anterior; esta estimación
no se presenta como costo contable ni sustituye su margen. La API conserva
el desglose por ID de registro para auditoría y deduplica esos IDs.

Si no existe evidencia financiera preparada del alcance, se reutiliza el
selector establecido en un borrador local en memoria, sin publicar informes,
sin tarifas heredadas y sin llamadas HTTP. Los registros sin banda, tarifa,
periodo laboral o asignación fiable quedan pendientes. Costo desconocido no
equivale a cero. Si cambia una revisión durante la consulta, no se devuelve
una mezcla de fuentes. Los reportes actuales conservan sus cálculos.

Este documento explica, paso por paso, **qué consulta `sync_datastore` a Google
Sheets, Clockify y Azure DevOps, y en qué tabla guarda cada cosa**. Se escribió
leyendo el código de `apps/datastore/` (no es una propuesta: describe lo que hay
en la rama `main`) y los conteos salen de la base local del 2026-10-20.

Para programar las ejecuciones ver [ejecucion-programada.md](ejecucion-programada.md);
para su destino en Genesis, [plan-integracion-genesis.md](plan-integracion-genesis.md).


## Instalación con históricos aprobados (12/11/2026)

Después de configurar `.env` y `key.json`, ejecutar:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py sync_datastore --desde 2024-08
```

El comando completo comienza por `historicos`: instala los cierres publicados
 de Facturabilidad, los diez meses cerrados de KPI DM y la capacidad de referencia
 por persona de enero a septiembre de 2026 desde
`apps/datastore/data/approved_history.json`. No necesita el Excel original.
Después sincroniza las fuentes actuales. No contiene credenciales ni horas crudas
 de Clockify; esas horas se descargan con las conexiones autorizadas.

Si un mes/vista de Facturabilidad, un periodo KPI o un mes de capacidad ya existe,
se conserva completo. No publica revisiones sobre datos existentes. Las revisiones
aprobadas posteriores requieren una actualización explícita del conjunto inicial
o su migración correspondiente. Repetir el comando no duplica registros.

Para instalar únicamente los históricos sin consultar servicios externos:

```powershell
.\.venv\Scripts\python.exe manage.py sync_datastore --pasos historicos
```

`--pasos` selecciona exactamente los pasos indicados; incluir `historicos` si se
utiliza una selección manual. El comando normal sin `--pasos` sí lo incluye.

---

## 1. Resumen en una tabla

| Paso (`--pasos`) | Fuente | Qué consulta | Tablas que llena | Frecuencia recomendada |
|---|---|---|---|---|
| `hojas` | Google Sheets | 1 consulta de metadatos + 1 lectura por lotes (`batchGet`) de 12 hojas | `SheetSnapshot` | cada hora |
| `azure` | Azure DevOps | Por cada Team Project: work items, RAID, campos de Risk e iteraciones | `AzureProject`, `AzureWorkItem`, `AzureIteration` | cada hora |
| `clockify` | Clockify | Un reporte detallado de **todo el workspace** por mes, más el bloqueo y los totales por mes | `ClockifyTimeEntry`, `ClockifyMonthSync` | cada día |
| `catalogos` | **Ninguna** (usa las hojas ya guardadas y las horas ya guardadas) | — | `Client`, `ClientAlias`, `Person`, `PersonAlias`, `Project` | con `hojas` y con `clockify` |
| (siempre) | — | — | `SyncRun` (bitácora de Clockify), `SyncLock` (candados) | — |

Orden de ejecución dentro de una corrida: **hojas → azure → clockify → catálogos**
(`STEPS` en `sync_datastore.py`).

```bash
# cada hora
python manage.py sync_datastore --pasos hojas,azure,catalogos
# cada día
python manage.py sync_datastore --pasos clockify,catalogos
# carga inicial (tarda cerca de una hora) y recargas puntuales
python manage.py sync_datastore --desde 2024-08
python manage.py sync_datastore --mes 2026-10
```

---

## 2. Cómo se dispara una corrida

`apps/datastore/management/commands/sync_datastore.py`

1. Se eligen los pasos (`--pasos`, `--solo-hojas`, `--solo-azure`, `--sin-hojas`,
   `--sin-azure`, `--sin-catalogos`; sin opciones corre todos).
2. **Cada paso toma un candado** en la tabla `SyncLock` (restricción `UNIQUE`,
   igual en SQLite y PostgreSQL). Si otra ejecución lo tiene, el paso se omite
   con un aviso. Si un proceso muere sin soltarlo, el candado vence solo:

   | Paso | Vence a los |
   |---|---|
   | hojas | 15 min |
   | azure | 30 min |
   | clockify | 3 h (la carga inicial tarda cerca de una hora) |
   | catálogos | 15 min |

3. Cada paso guarda **en una transacción**: las pantallas siguen viendo los
   datos anteriores hasta que termina y después ven los nuevos, nunca una
   mezcla.
4. Si algún paso falla, el comando termina con error (`CommandError`) al final,
   después de haber intentado los demás.

---

## 3. Clockify → `ClockifyTimeEntry` y `ClockifyMonthSync`

Código: `clockify_sync.py` (descarga y guardado), `change_detection.py`
(qué meses descargar), `retry.py` (reintentos).

### 3.1 Qué se pregunta a Clockify

| # | Llamada | Para qué | Cuántas |
|---|---|---|---|
| 1 | `GET https://api.clockify.me/api/v1/workspaces/{id}` | Leer `workspaceSettings.lockTimeEntries` (fecha hasta la que Clockify tiene bloqueados los registros) | 1 por corrida diaria |
| 2 | `POST https://reports.api.clockify.me/v1/workspaces/{id}/reports/summary` agrupado por `PROJECT` | Verificar que el total de cada mes guardado (registros y segundos) siga coincidiendo con Clockify | 1 por mes guardado que no se va a descargar de todos modos (hoy 27 meses) |
| 3 | `POST https://reports.api.clockify.me/v1/workspaces/{id}/reports/detailed` | Descargar los registros de un mes completo | 1 por página de 1,000 registros, por mes a descargar |

Cuerpo del reporte detallado (`build_month_payload`): rango del primer al último
día del mes en la zona `America/Mexico_City`, `pageSize: 1000` (el máximo de
Clockify), `sortColumn: ID`, sin redondeo, `amountShown: HIDE_AMOUNT`. Se
descarga **un solo reporte para todo el workspace por mes**, en vez de uno por
proyecto como hacía el modo en vivo.

Protecciones de la descarga (`download_month`):

- pausa de 0.25 s entre páginas;
- máximo 200 páginas por mes;
- si una página se repite, falta el campo `timeentries` o un registro no trae ID,
  **no se guarda el mes** (nunca se guarda un mes incompleto);
- `403` → error "La API key no tiene permiso para el reporte del workspace";
- fallas de conexión se reintentan 3 veces con espera de 5 s y 20 s; un código
  HTTP de error (403, 500…) no se reintenta;
- si la verificación de totales falla 3 veces seguidas por conexión, se omite el
  resto de la verificación hasta la siguiente corrida (es opcional).

### 3.2 Qué meses se descargan (corrida diaria, `plan_daily`)

Clockify bloquea los registros con más de 8 días, pero un administrador puede
desbloquear y editar meses antiguos. Por eso cada día se revisan dos cosas:

1. **La fecha de bloqueo** (`lockTimeEntries`):
   - sin lectura posible → solo la ventana abierta;
   - sin bloqueo (`""`) → se revisan **todos** los meses guardados;
   - con bloqueo anterior a la ventana → desde el mes del bloqueo hasta hoy;
   - si no, la **ventana abierta**: los meses de los últimos 10 días (el actual
     y, a principios de mes, el anterior).
2. **Los totales por mes**: se compara cada mes guardado contra el reporte
   resumido (registros y segundos). El mes que no cuadra se vuelve a descargar.
   Cubre ediciones hechas mientras el mes estuvo desbloqueado y que se
   bloquearon de nuevo antes de la siguiente corrida.

Otras corridas: `--mes AAAA-MM` (recarga un mes, tipo `manual_month`) y
`--desde AAAA-MM [--hasta AAAA-MM]` (carga inicial, tipo `backfill`).
`--sin-verificar` omite la comparación de totales.

### 3.3 Cómo se guarda (`save_month`)

Por mes, en una transacción: se **borran** los registros de ese mes
(`ClockifyTimeEntry.month = mes`), se insertan los nuevos en lotes de 2,000 y se
actualiza `ClockifyMonthSync`. Un registro cuyo inicio cae en otro mes se deja
para ese mes. Un mes que falla no borra a los demás.

#### Campo por campo: reporte de Clockify → `ClockifyTimeEntry`

| Columna | De dónde sale en el JSON del reporte |
|---|---|
| `entry_id` (llave primaria) | `_id` o `id` |
| `project_id` | `projectId` / `project.id` |
| `project_name` | `projectName` / `project.name` |
| `task_id`, `task_name` | `read_task_id` / `read_task_name` (campos de tarea del reporte) |
| `user_id`, `user_name` | `userId` / `user.id`, `userName` / `user.name` |
| `tags` | nombres de las etiquetas (`read_tag_names`) |
| `description` | `description` |
| `billable` | `billable` |
| `start`, `end` | `timeInterval.start` y `.end`, tal cual (ISO 8601) |
| `entry_date` | día local (México) de `timeInterval.start` |
| `month` | primer día del mes de `entry_date` |
| `duration_seconds` | `timeInterval.duration` convertido a horas y luego `round(horas × 3600)` |

Índices: `(project_id, month)`, `(user_id, entry_date)` y `(month)`. Restricción:
`duration_seconds >= 0`.

#### `ClockifyMonthSync` (una fila por mes guardado)

`month` (único), `entries_count`, `total_seconds`, `synced_at` y la corrida
(`run`) que lo guardó. Es la referencia contra la que se compara el reporte
resumido, y la lista de meses que las pantallas pueden leer de la base: **un mes
que no está aquí se sigue leyendo de Clockify en vivo**.

#### `SyncRun` (bitácora)

Una fila por corrida de Clockify: `kind` (`daily`, `backfill`, `manual_month`),
`status` (`running`, `ok`, `failed`), inicio y fin, `months`, `entries`,
`requests`, `error`, la `lock_seen` (fecha de bloqueo vista) y `notes` (por qué
se eligieron esos meses).

---

## 4. Google Sheets → `SheetSnapshot`

Código: `sheet_sync.py`. Lee siempre de Google (`build_sheet_repository(use_store=False)`),
nunca de la base.

### 4.1 Qué se pregunta a Google

1. Los **metadatos del Spreadsheet** (nombres e IDs de las pestañas), para saber
   qué hojas existen.
2. **Una lectura por lotes** (`values.batchGet`, `valueRenderOption=UNFORMATTED_VALUE`,
   `dateTimeRenderOption=SERIAL_NUMBER`) con las hojas que existen de la lista
   de abajo.

### 4.2 Las 12 hojas guardadas (`STORED_SHEETS`)

| Hoja | Filas hoy | Para qué la usa el portal (resumen) |
|---|---|---|
| `Proyectos` | 176 | Detalle de proyectos (cliente, scrum master, servicio) |
| `Historico_Proyectos` | 1,381 | Línea de tiempo de etapas (A:J operativo; L:… ID exacto y cliente) |
| `MPB` | 821 | Contratos/presupuesto y burn por proyecto |
| `ROC` | 228 | Procesos ROC activos |
| `DataRevenue` | 4,587 | Facturación/ingresos por proyecto y fecha |
| `Recursos` | 90 | Asignación de personas a proyectos |
| `Riesgos` | 12 | Riesgos capturados |
| `Bandas/rol` | 247 | Banda y rol por persona, con su ID de Clockify |
| `Master rates` | 11 | Tarifas por banda |
| `Banda salarial` | 239 | Salarios por banda y persona |
| `Backlog_Proyectos` | 1,590 | Oportunidades comerciales |
| `CatalagoProyectos` | 507 | Catálogo de proyectos con cliente y servicio |

No entran las hojas grandes de Clockify: esas horas viven en `ClockifyTimeEntry`.

### 4.3 Cómo se guarda

Cada hoja es **una fila** de `SheetSnapshot`: `name` (único), `rows` (la matriz
completa como JSON), `row_count` y `synced_at`. Se guardan todas en **una sola
transacción**. Una hoja que ya no existe en el Spreadsheet se omite y **su copia
anterior se borra**. Además se guarda una fila especial `__sheet_ids__` con el
diccionario nombre → ID de pestaña.

Una hoja que no está en esta lista **se sigue leyendo de Google**, con la caché
normal (por ejemplo `Clockify_Vinculos`).

---

## 5. Azure DevOps → `AzureProject`, `AzureWorkItem`, `AzureIteration`

Código: `azure_sync.py` (lectura) y `azure_store.py` (guardado). Las llamadas
HTTP corren en hilos (hasta 4 a la vez, `MAX_PARALLEL_REQUESTS`) y **solo el hilo
principal escribe** en la base.

### 5.1 Qué se pregunta a Azure DevOps (API 7.1)

| Llamada | Para qué |
|---|---|
| `GET {org}/_apis/projects` (hasta 500) | Lista de Team Projects |
| `POST {proyecto}/_apis/wit/wiql` con `SELECT [System.Id] … ORDER BY [System.ChangedDate] DESC` | IDs de los work items del proyecto (se toman los **1,000 más recientes**) |
| `GET {proyecto}/_apis/wit/workitems?ids=…` en lotes de **180** | Detalle de esos work items |
| `POST {proyecto}/_apis/wit/wiql` filtrado a `Risk`/`Opportunity` en estado `Active`/`Proposed` | IDs del RAID |
| `GET {proyecto}/_apis/wit/workitems?ids=…&$expand=fields` en lotes de 180 | Detalle del RAID con todos sus campos (un lote fallido se omite) |
| `GET {proyecto}/_apis/wit/workitemtypes/Risk/fields` | Campos del tipo Risk (si falla, el proyecto se guarda con `risk_fields_ok = false`) |
| `GET {proyecto}/_apis/wit/classificationnodes/iterations?$depth=15` | Árbol de iteraciones/sprints |

Autenticación: token personal (PAT) en cabecera Basic.

### 5.2 Cómo se guarda (`save_project`)

Por proyecto, en una transacción, se **reemplaza todo lo suyo**:

- `AzureProject` (`name` único): `position` (lugar en la lista de Azure),
  `risk_fields`, `risk_fields_ok`, `raid_version` (versión del RAID en la caché
  cuando se guardó) y `synced_at`.
- `AzureWorkItem`: `kind` = `latest` (los 1,000 más recientes) o `raid`;
  columnas de consulta (`work_item_id`, `item_type`, `state`, `title`,
  `iteration_path`, `assigned_to`, `changed_at`) **y `payload`**, que es la
  respuesta de Azure sin tocar. Por eso lo que lee el gateway de la base es
  idéntico a lo que leería en vivo.
- `AzureIteration`: `name`, `path`, `start_date`, `finish_date` y su `payload`.

Reglas de seguridad:

- un proyecto que **falla conserva su copia anterior** (se avisa en la salida);
- los proyectos que ya no existen en la organización **se borran** (solo en
  corridas completas, no con `only=`);
- si no se pudo leer ningún proyecto, la corrida marca error;
- si Azure no está configurado (`AzureDevOpsConfigurationError`) el paso se
  omite con aviso y no es un error.

---

## 6. Catálogos con alias → `Client`, `ClientAlias`, `Person`, `PersonAlias`, `Project`

Código: `catalogs.py`. **No consulta Google ni Clockify**: se arma con las filas
de `SheetSnapshot` ya guardadas y con los usuarios de `ClockifyTimeEntry`. Si no
hay hojas guardadas, el paso solo avisa.

Cada cliente, persona y proyecto se guarda **una sola vez**. Las hojas lo
escriben distinto (acentos, mayúsculas, espacios dobles, `GPO.001_ CR`); el
catálogo agrupa esas variantes por su forma normalizada y guarda cada una como
alias. Una variante se une a otro registro cambiando su alias en el admin: queda
como **manual** y las siguientes sincronizaciones la respetan.

Cada lectura de columna verifica el **encabezado esperado**: si ya no está en esa
columna, se omite y se avisa (en lugar de leer otra columna).

### 6.1 Clientes (`Client`, `ClientAlias`)

| Hoja | Columna (base 0) | Encabezado esperado |
|---|---|---|
| Proyectos | 2 | Cliente |
| Historico_Proyectos | 1 y 11 | Account / Client |
| MPB | 1 | CLIENTE |
| ROC | 0 | Client |
| DataRevenue | 1 | Cliente |
| Backlog_Proyectos | 0 | Account Name |
| CatalagoProyectos | 7 | Cliente |

### 6.2 Personas (`Person`, `PersonAlias`)

| Hoja | Columna | Rol que se anota |
|---|---|---|
| Proyectos | 4 (Scrum_Master) | `scrum_master` |
| Historico_Proyectos | 0 y 10 (Delivery Manager) | `delivery_manager` |
| MPB | 20 (Delivery Manager) | `delivery_manager` |
| ROC | 10 (Account Manager) / 11 (Delivery Manager) | `account_manager` / `delivery_manager` |
| Backlog_Proyectos | 2 (Delivery Manager) | `delivery_manager` |
| Recursos | 2 (Nombre del recurso) | `recurso` |
| Bandas/rol | 0 (Nombre) | `recurso` |
| Banda salarial | 0 (Nombre) | `recurso` |

Además: el **ID de Clockify** de cada persona sale de `Bandas/rol` (columna 2,
"ID Clockify"), y los usuarios distintos que registraron horas en
`ClockifyTimeEntry` se agregan con el rol `usuario_clockify` (si la persona no
tiene ID en `Bandas/rol`, se usa el de Clockify).

### 6.3 Proyectos (`Project`)

Clave: `internal_id` (único); `base_id` es el ID sin sufijos `S#`, `CR#` o `QA#`.
Solo se aceptan IDs con forma `AMK.008`, `ROC.AIN.001`, `AIN.001_S1`; conceptos
como `TBD` o `Viaticos` se descartan (se cuentan en `skipped_ids`). **El orden
manda: la primera hoja que trae un dato (nombre, servicio, cliente, manager) lo
fija.**

| Orden | Hoja | ID | Nombre | Servicio | Cliente | Manager |
|---|---|---|---|---|---|---|
| 1 | Proyectos | 0 | 1 | 3 | 2 | — |
| 2 | Historico_Proyectos | 2 | 4 | 3 | 1 | 0 |
| 3 | MPB | 2 | 4 | 5 | 1 | 20 |
| 4 | ROC | 3 (ROC ID) | — | 5 | 0 | 11 |
| 5 | ROC | 4 (BOT ID) | — | 5 | 0 | 11 |
| 6 | DataRevenue | 4 | — | 3 | 1 | — |
| 7 | CatalagoProyectos | 3 | — | 8 | 7 | — |

`sources` guarda en qué hojas apareció el proyecto y `spellings` cómo se escribió.
Los proyectos que ya no aparecen en ninguna hoja **se borran**.

---

## 7. Qué NO llena la base (sigue en vivo)

- **Azure DevOps de Daily e IXS**: esos módulos consultan Azure directamente.
- **Lista de proyectos y tareas de Clockify** (`GET /projects`, `GET /tasks`): no
  se guardan.
- **Hojas que no están en `STORED_SHEETS`**, como `Clockify_Vinculos`.
- **Tipo de cambio (FX)**: sigue consultando la API externa.
- **Escrituras a Sheets** (por ejemplo, llenar el Burn en MPB): siempre van a
  Google.
- Las **tablas normalizadas por hoja** (`project_stage`, `mpb_contract`,
  `roc_process`, `revenue_line`) **no se construyeron**: hoy cada hoja se guarda
  completa en una fila de `SheetSnapshot`.

---

## 8. Quién lee cada tabla

| Tabla | La lee | Bandera |
|---|---|---|
| `ClockifyTimeEntry` / `ClockifyMonthSync` | `time_entry_loader` (`_stored_month`), `stored_base` (base de horas de GSE, Facturabilidad), `eva4_index` | `CLOCKIFY_STORE_ENABLED=1` |
| `SheetSnapshot` | `StoredSheetReadCache`, que usa `build_sheet_repository` | `SHEETS_STORE_ENABLED=1` |
| `AzureProject` / `AzureWorkItem` / `AzureIteration` | `AzureDevOpsGateway` (`stored_*`) | `AZURE_STORE_ENABLED=1` |
| `Client`, `Person`, `Project` y sus alias | Admin de Django y el resto de la base; las pantallas aún no dependen de ellos | — |

Las banderas se leen con `== "1"`: **solo vale `1`**; `true`, `yes` o la variable
vacía la dejan apagada sin avisar. Un mes de Clockify que no está en
`ClockifyMonthSync` se sigue leyendo de Clockify.

Frescura: `python manage.py check_datastore` falla si las hojas o Azure pasan de
3 h sin sincronizarse, o si el mes actual de Clockify pasa de 30 h
(`--hojas-horas`, `--azure-horas`, `--clockify-horas`).

---

## 9. Para qué sirve cada tabla: qué muestra la interfaz y cómo lo obtiene

La relación tabla → pantalla sale de **qué módulos leen cada dato**
(`apps/portal/services/`, `apps/ejecutivo/`, `apps/capacidad/`,
`apps/gse/`, `apps/azure_devops/`) y de las rutas de `apps/portal/urls.py`. No se
verificó pantalla por pantalla con la aplicación corriendo.

### 9.1 Los tres caminos de lectura

| Dato | Camino cuando la bandera está en `1` | Si la bandera está apagada o el dato no está |
|---|---|---|
| **Hojas** | Pantalla → servicio → `build_sheet_repository()` → `StoredSheetReadCache.get_values(hoja)` → `SheetSnapshot.rows` | Se lee de Google con la caché normal |
| **Horas** | Pantalla → servicio → `build_clockify_loader()` → `ClockifyTimeEntryLoader._stored_month(proyecto, mes)` → `ClockifyTimeEntry` filtrado por proyecto y mes. Solo si el mes está en `ClockifyMonthSync` | Reporte de Clockify en vivo, proyecto por proyecto |
| **Horas para GSE y EVA-4** | `stored_base` agrega `ClockifyTimeEntry` por mes, persona, tarea y etiquetas (sustituye a la hoja «08.Base Clockify AAAA», de 164,000 filas que se recorrían celda por celda) | Esa hoja de Sheets |
| **Azure** | Pantalla → servicio → `AzureDevOpsGateway.stored_*()` → `AzureWorkItem`/`AzureIteration`; devuelve el `payload` sin tocar | API de Azure en vivo |

En todos los casos la pantalla recibe **la misma estructura** que recibiría de
la fuente original; la base solo cambia de dónde sale.

### 9.2 `SheetSnapshot`: una fila por hoja

| Hoja | Qué datos aporta | Dónde se ve |
|---|---|---|
| `Proyectos` | Registro de cada proyecto: cliente, scrum master, servicio, estado, fechas y presupuesto | Pantalla de **Proyecto**, **Delivery Manager**, KPIs de Delivery Managers y la precarga de costos |
| `Historico_Proyectos` | Etapas de cada proyecto y fechas (línea de tiempo A:J; ID y cliente exactos en L:M) | **Proyecto**, **Cuenta**, KPIs históricos por mes y trimestre, población de proyectos de Operations (ETC) y el inventario de costos |
| `MPB` | Contratos y presupuesto de horas, burn guardado, fechas de inicio y fin | **EVA 3** (proyectos AER y T&M), **Cuenta**, ETC/FTE de **Business Overview**, **Capacidad instalada** |
| `ROC` | Procesos ROC: estado, inicio y fin, bot asociado, Account/Delivery Manager | **EVA-04** (automatización, renovaciones y procesos), **Cuenta** (proyectos ROC), **Capacidad instalada** |
| `DataRevenue` | Facturación por cliente, proyecto, estado y fecha (columnas G y H) | **Business Overview** (facturación, cobranza, rentabilidad mensual, ranking 70/30), **Todas las cuentas**, **Detalle de costos**, **Cuenta** |
| `Recursos` | Asignación de personas a proyectos | **Capacidad instalada**, **Facturabilidad**, costos |
| `Riesgos` | Riesgos capturados por proyecto | Pantalla de **Proyecto** y KPIs |
| `Bandas/rol` | Banda y rol de cada persona por mes y su ID de Clockify | **Costos** (para saber la tarifa), **Capacidad instalada**, **Facturabilidad** |
| `Master rates` | Tarifa por banda | **Costos**: horas × tarifa |
| `Banda salarial` | Salarios por banda y persona | **Costos** y KPIs |
| `Backlog_Proyectos` | Oportunidades comerciales (ganadas y abiertas) | **Comercial** y el bloque comercial de **Business Overview** (booking y oportunidades abiertas, en USD con el tipo de cambio) |
| `CatalagoProyectos` | Catálogo de proyectos con cliente y servicio | Refresco de GSE y construcción de los catálogos |

### 9.3 `ClockifyTimeEntry` y `ClockifyMonthSync`: las horas

Cada fila es un registro de tiempo (quién, qué proyecto, qué tarea, qué día,
cuántos segundos, etiquetas, facturable). Con ellas se calculan:

- **Costos** de Business Overview, Todas las cuentas y Detalle de costos: horas
  del periodo × tarifa de la banda de la persona, sin duplicar el ID de registro.
- **Consumo (burn) y avance** de cada proyecto en **EVA 1, 2 y 3**, **Proyecto**,
  **Delivery Manager** y **Cuenta**.
- **ETC y FTE** de Business Overview: presupuesto de horas menos horas consumidas.
- **Facturabilidad** (global, por especialidad y por recurso) y **Capacidad
  instalada**: horas facturables frente a la capacidad del equipo.
- **Inversión operativa y comercial**: horas por categoría, según las etiquetas
  del registro.
- **EVA-04**: consumo por tarea y mes.

`ClockifyMonthSync` no se muestra: es el control. Dice qué meses puede servir la
base (los que no están se piden a Clockify en vivo) y su sello entra en las
llaves de la caché para que una sincronización invalide las páginas guardadas
con la base anterior.

### 9.4 `AzureProject`, `AzureWorkItem` y `AzureIteration`

- **EVA 2** (proyectos IXB y RaaS): el avance sale de los work items y de las
  iteraciones; se combina con el histórico de etapas y las horas de Clockify.
- **Proyecto**: etapas, work items, sprints y riesgos/oportunidades (RAID) del
  Team Project que corresponde al proyecto (se resuelve por nombre normalizado).
- **Delivery Manager** y la tarjeta de Operations de Business Overview: avance y
  consumo de sus proyectos IXB/RaaS.
- El RAID se lee con la versión (`raid_version`) que tenía la caché al guardarlo,
  para no mostrar un RAID anterior a una limpieza.

### 9.5 Catálogos, bitácora y candados

- `Client`, `Person`, `Project` y sus alias: **hoy ninguna pantalla los lee**
  (solo importan `apps.datastore` el gateway de Azure, el cargador de Clockify,
  la base de horas de GSE y el índice de EVA-04). Sirven para unificar nombres
  y se administran en el admin de Django.
- `SyncRun`, `SyncLock`: control interno y revisión con `check_datastore`; no se
  muestran en el portal.

### 9.6 Lo que la interfaz sigue leyendo de Google aunque las banderas estén en `1`

Hojas que usa el código pero **no** están en `STORED_SHEETS` (lista completa
en `core/sheets/sheet_names.py`):

| Hoja | Quién la lee |
|---|---|
| `Sprints`, `Dashboard_Historico_KPIs` | La carga del portafolio (`DASHBOARD_SHEETS`) que alimenta la página de **Proyecto** |
| `Clockify_Vinculos` | El cargador de Clockify, para ligar un ID de proyecto con su proyecto de Clockify (afecta a todo lo que pide horas) |
| `Minutas` | El módulo de minutas y el dashboard ejecutivo de proyecto (`project_orchestrator`) |

Por eso la página de **Proyecto**, el emparejamiento de proyectos con Clockify
y las minutas **siguen dependiendo de Google** y de su caché, aunque las tres
banderas estén en `1`. Para quitar esa dependencia hay que agregar esas hojas a
`STORED_SHEETS`.

---

## 10. Tamaño actual de la base local (2026-10-20)

| Tabla | Filas |
|---|---|
| `ClockifyTimeEntry` | 529,837 |
| `ClockifyMonthSync` | 27 (2024-08 a 2026-10) |
| `SheetSnapshot` | 13 (12 hojas + `__sheet_ids__`) |
| `AzureProject` | 111 |
| `AzureWorkItem` | 39,114 (39,097 `latest` + 17 `raid`) |
| `AzureIteration` | 760 |
| `Client` / `ClientAlias` | 257 / 257 |
| `Person` / `PersonAlias` | 293 / 293 |
| `Project` | 1,790 |
| `SyncRun` | 5 |

Tiempos medidos en esta máquina: corrida horaria (hojas + Azure) ≈ 57 s; corrida
diaria de Clockify ≈ 161 s. La carga inicial de Clockify (≈ 530 mil registros en
27 meses, unas 530 páginas de 1,000) tarda cerca de una hora. Los números
dependen de la red y de la API de reportes de Clockify, que tiene picos
intermitentes.

## 11. Límites conocidos

- Con PostgreSQL aún no se probó el llenado completo (solo SQLite).
- PostgreSQL no admite el carácter NUL en textos: se buscó en los datos y hay 0
  casos, pero una captura futura con ese carácter haría fallar el guardado.
- Si un administrador edita Clockify sin desbloquear ni cambiar totales
  (por ejemplo, intercambiar horas entre dos registros del mismo mes), la
  comparación por totales no lo detecta; se corrige en la siguiente recarga del
  mes.

## 12. Concentrado de estimación operativa (08/12/2026)

`Estimacion_operativa` en Panel Scrum enlaza `Resumen!A3:AJ` de la Guía de
Control de Proyectos mediante IMPORTRANGE. No escribir ni corregir los datos
importados a mano en esa pestaña. Si la conexión devuelve un error en los
encabezados, resolverlo en Sheets; se conserva la última copia válida con
su aviso de error y no se presenta como vigente.

La sincronización normal de hojas incluye esta fuente. Para actualizar sólo
las fuentes propias de Rentabilidad:

```powershell
.\.venv\Scripts\python.exe manage.py sync_profitability_sources
```

Este comando también actualiza Clientes. No prepara ni modifica los informes
financieros/operativos originales. La nueva fuente usa SourceSnapshot y las
tablas OperationalEstimateImport/Row, migración profitability.0004.
Cada revisión conserva sus filas originales y su lectura tipada; repetir una
lectura idéntica no crea otra observación.

| Columna de origen | Dato en Rentabilidad |
| --- | --- |
| Project ID / Client | Relación exacta con proyecto y cuenta; sin deducir país ni bloque padre |
| Budget | Presupuesto en horas registrado en el concentrado |
| Burn | Consumo registrado en el concentrado, separado del Clockify actual |
| .000 Ops / Com / PRD | Horas de inversión operativa, comercial y de producto |
| ETC | Valor original de la hoja, sin recalcular ni asumir forecast |
| Plan Start / Finish | Fechas planeadas de esta revisión |
| Actual Start / Finish | Fechas reales reportadas; un error permanece pendiente |
| Versión Calculadora / Delivery Manager / Stage | Contexto de la fila importada |

El presupuesto y las inversiones son totales de proyecto, no importes USD
ni cantidades que se prorrateen por el filtro mensual. No se suman de nuevo
a los costos actuales. KO original, aprobación y proyección al cierre siguen
por validar; ninguna revisión importada se etiqueta como línea base aprobada.

Se conservan todas las filas como evidencia. Las consultas muestran las que
tienen fechas de 2026 en adelante; las fechas insuficientes o con error quedan
visibles para revisión. Un Project ID repetido no toma la última versión ni
suma filas: su valor consolidado queda pendiente hasta confirmar la fila
oficial. Los errores en otras columnas no borran un Budget válido.

La API `profitability/operational-estimates/` exige `view_costs` y alcance de
cuenta. La vista de cuenta/proyecto añade el bloque Estimación operativa con
fila, revisión y enlace de origen. Usa sólo la copia local, sin consultar
Sheets al navegar ni invalidar la revisión de los informes originales.

## 13. Referencia comercial disponible: DataRevenue (08/12/2026)

Héctor confirma que DataRevenue es el único extracto del archivo comercial
disponible. No hay conexión directa al CRM completo ni se interpreta esta
fuente como calculadora comercial original aprobada.

```powershell
.\.venv\Scripts\python.exe manage.py sync_profitability_commercial
```

Lee la copia **local ya sincronizada** de DataRevenue; este comando no
descarga Sheets. `sync_dashboard` lo ejecuta después de sync_datastore,
antes de ROC y la preparación. Un fallo queda reportado y no omite los
otros trabajos. No se modifican tareas programadas de Windows.

La migración profitability.0005 agrega CommercialImport y CommercialRow.
La fuente propia `Comercial:DataRevenue` conserva revisiones y coordenadas,
sin apropiarse de la hoja original ni incrementar la revisión compartida.
La fecha de origen es la sincronización de DataRevenue, no la hora de
importación. Si la copia original se actualiza antes de capturarla, la API
deja la referencia pendiente hasta actualizar su propia revisión.

| Campo disponible | Uso en el módulo nuevo |
| --- | --- |
| Status | Estados reconocidos de la fuente; cancelados no acreditan venta |
| Cliente / Nombre de la oportunidad / Project ID | Vínculo exacto por cuenta y bloque; no crea IDs oficiales de CRM |
| Service Type | Contexto original, sin reclasificar la venta |
| Horas vendidas | Valores reportados, sin sumarlos por mensualidad ni atribuirles alcance total |
| Fecha Revenue Ajustado | Cobertura desde 2026; no se presenta como fecha de cierre comercial |
| USD Global Adj | Revenue reportado, nunca precio original de venta ni presupuesto comercial |
| Gross Margin Comercial | Porcentaje reportado; se conserva su traza por fila |

`profitability/commercial/` exige costos y alcance de cuenta. La cuenta y el
proyecto muestran Referencia comercial, filas/revisión y pendientes. Sólo
un margen consistente, de una oportunidad vinculada únicamente al proyecto
y sin vínculos/fechas faltantes, puede aparecer en Vendido (DataRevenue),
siempre como referencia parcial. No se promedian márgenes contradictorios
ni oportunidades distintas; no se reparte una venta entre varios proyectos.
Los márgenes negativos son válidos; los superiores a 100% se señalan para
revisión, conservando su valor original en la evidencia.

Precio y moneda originales, costo comercial, descuentos, IDs oficiales,
alcance de horas y línea base aprobada siguen pendientes. No se calculan
a partir del margen ni de las mensualidades. AMK.015 no tiene coincidencia
exacta en el extracto actual: se conserva ese aviso, aunque sí tenga
presupuesto operativo y horas de ejecución.

## 14. Control preparado de presupuesto y consumo (08/12/2026)

> Retirado el 23/12/2026 junto con Portafolio de cuentas: el comando y las lecturas
> `profitability/*` ya no existen. La tabla `ControlSnapshot` se conserva.

```powershell
.\.venv\Scripts\python.exe manage.py prepare_profitability_control
```

La migración `profitability.0006` incorpora `ControlSnapshot`. Este comando
lee las fuentes locales y prepara únicamente el control de Rentabilidad.
No descarga archivos ni publica resultados financieros u operativos de las
pantallas anteriores. `sync_dashboard` lo ejecuta tras la preparación general,
con bloqueo propio y reporte independiente de fallos. No habilita tareas
Windows ni cierres automáticos.

La firma incluye revisión compartida, fuentes propias, tarifas por ejercicio,
inventario Azure publicado y corte de Clockify. Una combinación idéntica se
reutiliza; si cambia una fuente se exige una nueva preparación. Una mezcla
de generaciones se descarta. La lectura `profitability/control/` aplica los
permisos de costos y cuenta antes de consolidar; no entrega los registros
personales del libro de cálculo interno.

- Cruce por cuenta exacta o alias registrado y Project ID exacto, conservando
  S#/CR#. La presencia en una fuente no acredita una línea base aprobada.
- Budget vigente en horas frente al consumo de esos mismos proyectos desde
  2026 hasta el corte. Son totales de alcance; no se prorratean con el filtro
  financiero mensual ni se presentan como forecast.
- Porcentaje = horas / Budget; saldo = Budget menos horas; exceso = diferencia
  positiva del consumo sobre Budget. Se presentan sólo con cobertura completa.
  Proyectos anteriores a 2026, fechas inciertas o meses sin sincronizar dejan
  la comparación pendiente. Cero confirmado se conserva; faltante no es cero.
- Los presupuestos repetidos o con padre y bloque superpuestos se excluyen
  del subtotal hasta validar su alcance. No se elige la última fila.
- Cada ID de registro Clockify cuenta una sola vez. Cantidades contradictorias
  quedan pendientes. El costo de las horas observadas usa Planilla histórica
  y tarifas anuales, separado del costo financiero publicado. Un costo parcial
  se marca incluso cuando las horas permiten calcular el saldo.

Fuentes y pendientes incorpora búsqueda por proyecto, fuente y responsable,
filas de origen y acceso al proyecto. Identifica excesos, vínculos, bandas,
tarifas y presupuestos ambiguos. La estimación por persona permite desplegar
fecha, ID Clockify, tarea, duración y origen de tarifa, sin cambiar el cálculo.
Un proyecto respaldado por una fuente propia puede consultarse aunque no
tenga fila financiera; los importes financieros ausentes siguen pendientes.

Control real: 201 relaciones cuenta/proyecto; 44 con presupuesto consolidable,
14 excesos confirmados y 6 IDs con posible solapamiento de alcance. AMK.015:
1006 h de presupuesto, 275.493333 h registradas, saldo 730.506667 h; costo
disponible USD 2755.84, parcial por 7 h sin banda histórica acreditada. La UI
redondea la presentación, manteniendo el detalle original en la base.

KO inicial aprobado, cambios autorizados, costo presupuestado por recurso,
campos comerciales ausentes, SOW/ODC y forecast al cierre siguen pendientes.
