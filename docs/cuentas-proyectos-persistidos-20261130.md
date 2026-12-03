# Cuentas, portafolio y dashboard base de proyectos en base

Actualizado: 30/11/2026. Aplicado localmente en `codex/hector`, sin despliegue.

## Lecturas migradas

Se reutiliza `OperationalPreparation` con cuatro tipos: `account`,
`account_opps`, `portfolio` y `project_base`. No se agregan tablas ni
migraciones. Los documentos usan el codec cerrado y el almacén comprimido
existentes, conservando tipos y contenido completo.

`entity_prepared.py` usa los constructores originales de cuenta, oportunidades,
portafolio y dashboard ejecutivo. Las lecturas de Sheets son de sus snapshots
locales; Clockify usa el cargador existente con catálogo/reportes locales y
reutilización temporal dentro del job. El adaptador Azure sólo lee nombres,
iteraciones y work items sincronizados; un faltante no abre una conexión ni
consulta una caché de archivos. No se requieren credenciales para recuperar
esos hechos ya guardados.

Los métodos RPC públicos y los cargadores del portal mantienen sus nombres,
contratos y calculadores. Una combinación nueva, todavía no preparada, se
calcula de forma local y de sólo lectura; abrirla no publica documentos ni
escribe a las fuentes. Los informes se invalidan por generación, configuración
y día. El portafolio incluye además `TIME_ENTRY_SOURCE` en su identidad.

Los buffers de MPB/hoja de oportunidades son temporales y aislados por llamada,
sin compartir objetos mutables entre usuarios. La lista local de pestañas
respeta el orden registrado en `__sheet_ids__` y excluye ese diccionario de
metadatos del conjunto de hojas; no debe interpretarse como una matriz para
buscar encabezados.

Los filtros iniciales de proyecto y el lector predeterminado de Horas por mes
toman también el lector local en modo preparado. La matriz mensual continúa
calculándose desde las filas Clockify en SQL, con las mismas fechas,
deduplicación, filtros de proyectos, pendientes, CSV y regreso a la cuenta.
No se cambia su lógica ni se copia toda la matriz para cada selección.

## Publicación y permisos

El job descubre cuentas del catálogo y proyectos de la población operativa
actual, y conserva las selecciones preparadas anteriormente. Si esa población
todavía no tiene proyección, usa su constructor nativo con las fuentes locales.
Se pueden indicar cuentas o IDs concretos. Publicación atómica, candado DB,
validación de generación desde antes de seleccionar el catálogo y protección
frente al reemplazo de un completo por un parcial con idénticas entradas.

`prepare_known_periods()` ejecuta esta preparación al final, después de sus
insumos, por lo que se actualiza mediante `sync_datastore` y el precalentamiento
existente. Comando explícito:

```powershell
.\.venv\Scripts\python.exe manage.py prepare_entity_results --apply
```

Selección opcional, con argumentos repetibles:

```powershell
.\.venv\Scripts\python.exe manage.py prepare_entity_results --apply --cuenta Aramark --proyecto AMK.008_S5
```

Sin `--apply` no publica. No descarga datos ni modifica las fuentes. Con
`OPERATIONAL_PREPARED_ENABLED=0` siguen disponibles los lectores anteriores.

Las cuentas conservan la comprobación de nombre/alcance antes de cargar datos.
Los endpoints ejecutivos de proyecto siguen exigiendo alcance de portafolio
completo; no se amplían permisos. El plan original y la capacidad de editarlo
se incorporan al responder desde sus tablas y permisos actuales, fuera del
documento preparado del proyecto. Un cambio manual de fechas no queda oculto
por esa preparación.

## Validación local

En `outputs/entities-prepared-20261130/validation.json` coinciden todos los
campos de tres cuentas y sus oportunidades (Aramark, Nemak y Heineken México)
y cuatro proyectos: AMK.008_S5, AMK.009_S3, GPO.004_S3 y AER.NEM.003.
La comparación usa los constructores nativos y los mismos hechos locales;
HTTP y caché compartida están bloqueados. Lecturas de esos resultados:
0.0011–0.0019 s. No son tiempos completos de página ni una prueba de
concurrencia PostgreSQL.

La preparación ampliada dejó 231 cuentas y sus 231 listas de oportunidades,
un portafolio de 175 proyectos y 119 dashboards base, de los cuales 118 están
disponibles. El portafolio se cotejó independientemente con el proveedor y
constructor originales, sobre los mismos registros locales, sin excluir
campos. Inventario y comprobaciones en `current-cuts.json`.

Un caso permanece pendiente: `NSC.001_S1`. En la extracción Summary 33 existen
diez coincidencias de ese ID, de fuentes `NSC.001.V...` y `NSC.001.G...`. La
regla vigente de `summary_project_row` exige una sola; por eso el constructor
devuelve su error original de ficha no encontrada. No se eligió una fuente,
se combinaron bloques ni se modificó el inventario. El detalle está en
`source-issue.json`; requiere resolver la identidad, no forzar un cero o
reutilizar un proyecto hermano.

Generación validada `111:13356`: 549,151 registros Clockify y 1,987,156,105
segundos conservados. Las huellas de cierres/correcciones de Facturabilidad y
las tres tablas KPI DM coinciden antes/después. quick_check ok y ninguna
violación FK. La preparación sólo agrega o renueva documentos derivados.

208 pruebas backend dirigidas aprobadas en una corrida, sin exclusiones:
paridad, aislamiento de lecturas, publicación atómica, cambio de fuentes,
descubrimiento, permisos, plan original vivo, contratos previos y Horas por
mes/CSV. Una expectativa antigua del API se ajustó a los campos de plan original
ya presentes antes de esta tarea; sin cambiar reglas ni referencias congeladas.

Cuatro E2E dirigidos: dos nuevos para resumen de cuenta publicado en 1450/390,
búsqueda y enlace a horas mensuales con CSP/sin desborde/errores, y dos existentes
para entrada/refresco de proyecto. En los nuevos se aíslan consumo por lotes y
finanzas, fuera del resumen migrado; los E2E de proyecto usan sus respuestas
controladas existentes. La lectura real del dashboard base preparado se prueba
en backend y en el cotejo local, sin afirmar una matriz visual integral.

Ruff dirigido, mypy de tres módulos propios, Django check, coherencia de
migraciones y diff-check aprobados. No se afirma suite completa.

## Pendiente

La etapa posterior de
[consumos por lotes y oportunidades](consumos-cuenta-persistidos-20261130.md)
ya retira su caché compartida, conservando el guardado de horas de proyectos
finalizados en BL de MPB. No se sustituye por un escritor nulo ni se ejecuta
desde la preparación. Otros servicios de las pestañas de proyecto, lectores
comerciales y vistas cerradas legadas permanecen pendientes.

Faltan resolver la ambigüedad indicada, retirar los consumidores restantes
antes de cambiar el backend general, optimizar SQL mensual ROC y validar el
portado/jobs/concurrencia/retención en Genesis. No se purgan archivos, fuentes,
históricos ni respaldos, y no se activan permisos forzados, cierres EVA o KPI
automáticos. Sin push, cambios de `.env` ni despliegue.
