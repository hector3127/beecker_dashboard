# Operativa y EVA: proyecciones persistidas

Fecha local: 29/11/2026. Trabajo local autorizado como continuación de la
migración de almacenamiento para Genesis. No autoriza push ni despliegue.

## Alcance aplicado

La migración `portal/0014` agrega `OperationalPreparation`. Una identidad
incluye versión del cálculo, generación de fuentes, fecha de consulta,
parámetros del informe y, para el resumen ejecutivo, rango y selección
explícita del periodo. También se aíslan los cambios de workspace de
Clockify, archivo de Sheets, feed histórico de Azure, corte de capacidad y
bandera de cierres. Las identidades guardan huellas, no credenciales.

Sus bloques usan `EvidenceDocument`, comprimido y verificado por contenido:

- Resumen ejecutivo de Operations, población y evidencia del Burn por
  registro. El resumen pequeño se guarda por separado para no descomprimir
  el detalle de registros al pintar las tarjetas.
- Equipo mensual completo con sus series diarias y resumen de capacidad de
  Operativa. El rango solicitado sigue aplicando el prorrateo y las reglas
  nativas a esos datos, sin volver a leer Clockify.
- EVA 1: filas proyectadas del inventario y referencia a la extracción
  original. La construcción de la vista, filtros, totales, permisos y fechas
  de observación conservan su camino existente. Un corte aún no preparado
  mantiene la lectura nativa del inventario local.
- EVA 3: resumen MPB y consumos nativos por proyecto. Se conservan los lotes
  de dos IDs y las fórmulas originales de la vista. No se sustituye el Burn
  registrado en MPB por un criterio diferente.
- EVA 4: informe mensual con los tipos originales de fechas, decimales y
  contenedores. El alcance del usuario se aplica después de cargarlo, antes
  de contar o serializar. La preparación de meses comparte el índice anual
  sólo durante el job.

`OPERATIONAL_PREPARED_ENABLED` se habilita por defecto cuando están activos
los tres almacenes locales; las pruebas legadas conservan el modo anterior.
El nuevo camino de preparación usa las mismas fuentes locales y los mismos
calculadores nativos. No cambia el frontend ni las reglas de negocio.

## Preparación y sincronización

Después de los pasos de `sync_datastore`, se preparan las proyecciones del
periodo actual y los periodos/cortes consultados anteriormente. EVA 4 incluye
los meses sincronizados de Clockify para conservar consultas históricas.
Las hojas opcionales de límites declaradas en el catálogo también se guardan
cuando se sincroniza ROC. Si existe una hoja pero falta su copia local, el
informe queda pendiente; no se omite silenciosamente su límite.

Comando manual, usando las fuentes ya sincronizadas:

```powershell
.venv/Scripts/python manage.py prepare_operational_results --apply --all-known
```

Un mes/corte concreto:

```powershell
.venv/Scripts/python manage.py prepare_operational_results --apply --month 2026-10 --cut 2026-10-31
```

Sin `--apply` es sólo lectura. El comando no descarga fuentes ni crea cierres
mensuales. Los jobs se coordinan con candados de base; la publicación es
atómica y rechaza un cambio de fuentes durante el trabajo. Un resultado
parcial no reemplaza uno completo de la misma identidad. Los parciales
preparados siguen anunciándose como tales en ejecuciones `only_stale`.

No se ofrece una generación anterior como si fuera la vigente. Un informe
faltante conserva su estado pendiente. Permanecen deshabilitados
`EVA_MONTHLY_CLOSES_ENABLED` y `KPI_DM_AUTO_UPDATE_ENABLED`.

## Validación local

Evidencia reproducible en `outputs/operational-prepared-20261129/` y script
local `tmp/verify_operational_prepared_20261129.py` (opción `--october`).
Se compararon los resultados anteriores contra los persistidos con los
mismos datos: predeterminado anual y rango 01–31/10/2026; EVA 1 al 29/11 y
31/10; EVA 4 y capacidad de noviembre y octubre. Coinciden los campos de
negocio, tipos y estados parciales de los cinco bloques. Se excluye únicamente
`loaded_at` del cotejo porque mide el instante de ejecución.

Las lecturas y preparación nuevas se ejecutaron con HTTP y `cache.get/set/delete`
compartidos bloqueados. Clockify conserva 548,759 registros y 1,985,612,992
segundos; la generación de las fuentes permanece `111:12428` en el ensayo.

Las mediciones son de servicios locales, no del tiempo completo de pantalla
ni de una prueba de carga de Genesis. Los JSON registran los tiempos exactos.

Al cierre quedaron disponibles los 28 meses sincronizados de EVA 4 y los
dos periodos/cortes del ensayo. La preparación de los cortes conocidos con
las nuevas identidades tardó 51.02 s, con HTTP y caché compartida bloqueados;
todos terminaron completos. `PRAGMA quick_check` devuelve `ok` y no hay
violaciones de claves foráneas. El DDL sin registros y el inventario de
proyecciones están en `schema.sql` y `current-cuts.json` de la evidencia.

En el corte predeterminado, la lectura preparada del resumen ejecutivo tardó
0.002 s; EVA 1, 0.005 s; EVA 3, 0.040 s; EVA 4, 0.006 s; capacidad, 0.002 s.
La preparación completa de ese ensayo tardó 13.48 s y se ejecuta fuera de la
lectura de la pantalla. Como referencia, los servicios anteriores de EVA 1
y EVA 4 necesitaron 4.52 y 4.12 s respectivamente.

Pasaron 204 pruebas backend dirigidas en una sola corrida y cuatro recorridos
E2E nuevos en 1450/390 px: datos preparados, filtros de columnas de EVA 4,
CSV de EVA 1, ausencia de desborde y CSP. Una prueba anterior que espera
porcentajes con decimales se excluyó expresamente del alcance: no se cambió
esa referencia para hacerla pasar. Ruff de archivos intervenidos, Django
check y coherencia de migraciones aprobados; mypy con imports silenciosos
aprueba los dos módulos nuevos. El chequeo amplio de mypy sigue mostrando
errores previos en módulos de otras tareas.

## Trabajo que continúa pendiente

Este bloque no elimina toda la caché del proyecto. Aún quedan, entre otros:

- Orquestación/estado de refresco y contexto completo de Operativa.
- Resumen general de facturabilidad no ROC y algunas lecturas de capacidad.
- Inversión por etiquetas, históricos por DM y vistas cerradas legadas.
- Servicios de cuentas/proyectos y otras pantallas aún no migradas.

Conservar el registro RPC y los servicios de compatibilidad mientras tengan
consumidores. No se han eliminado `.cache`, respaldos ni cierres aprobados.
La ejecución de jobs y la concurrencia sobre PostgreSQL se validarán en
Genesis antes de sustituir su infraestructura. Este cambio local no es un
despliegue ni una aprobación de paridad completa de todas las pantallas.
