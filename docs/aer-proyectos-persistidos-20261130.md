# AER/T&M: resultados persistidos y guardados manuales

Fecha: 30/11/2026. Implementado en el dashboard local, rama `codex/hector`.
Sin push ni despliegue. No representa el cierre de la integración en Genesis.

## Alcance terminado

Con `OPERATIONAL_PREPARED_ENABLED`, estas operaciones conservan los servicios
nativos y usan las fuentes sincronizadas en la base:

| Operación | Lectura |
|---|---|
| `getDashboardAERTYMProyecto` | Panorama, planeación, esfuerzo, recursos y cliente del proyecto |
| `getRiesgosAERProyecto` | Riesgos del proyecto y deduplicación nativa |
| `getAccionesAERProyecto` | Acciones del proyecto y deduplicación nativa |
| `getRegistrosClockifyAERRango` | Mismo proyecto y rango solicitado, con horas locales |

Las selecciones preparadas usan el tipo `project_aer` en
`OperationalPreparation`, documentos compartidos existentes, revisión de
fuentes, fecha de consulta y huella de las hojas manuales. No se crearon tablas
ni migraciones. Una selección no preparada se calcula con las fuentes locales;
la consulta no publica una preparación nueva.

`prepare_known_periods`, utilizado por la preparación final de las
sincronizaciones, renueva los proyectos AER/T&M vigentes y las selecciones
previamente registradas. Comando específico:

```powershell
.\.venv\Scripts\python.exe manage.py prepare_aer_projects --apply
```

Sin `--apply` no publica. `--proyecto AER.NEM.003` permite elegir un ID exacto;
puede repetirse. El job no crea hojas remotas ni elimina duplicados en Sheets.

## Guardados y efectos originales de lectura

Las API y funciones registradas de AER siguen ejecutando las altas, cambios y
bajas nativos de planeación, riesgos, acciones, vacaciones, evaluaciones,
contactos, información del cliente, gobierno y documentos. Se conserva el
permiso de edición, el alcance completo cuando corresponde, CSRF y la prioridad
del ID de la ruta sobre el cuerpo enviado.

El comportamiento original también permite que una lectura cree hojas o
complete encabezados y elimine duplicados de riesgos/acciones. **Ese contrato
no se retiró ni se sustituyó por un escritor que ignore operaciones.** La
preparación simula los efectos sobre una copia descartable y guarda un marcador.
Si una consulta necesita esos efectos, ejecuta el servicio original sobre
Sheets bajo el bloqueo compartido `hojas`, confirma leyendo la fuente real,
actualiza la copia local y calcula el resultado con esa copia. Por tanto, esa
consulta particular todavía necesita acceso a Sheets; no afirmar que todas las
lecturas AER son exclusivamente locales.

Toda mutación manual marca la hoja como pendiente **antes** de enviarla a
Google. Después se lee y guarda su contenido real, sin reconstruir filas desde
el cuerpo recibido. No se reintentan altas. Si falla la confirmación local, se
conserva la última copia válida, se devuelve una advertencia y se impide mostrar
el dashboard antiguo como vigente. La sincronización de esas hojas elimina el
marcador pendiente cuando se importan correctamente, incluida una ausencia
legítima confirmada en el catálogo.

Las nueve hojas `AER_*` manuales están incluidas en la lista normal de
sincronización. Sus cambios inmediatos invalidan mediante huella de contenido
los resultados AER y los contextos de Operativa/DM que contienen riesgos.
No cambian la revisión global de horas: editar una actividad no deja de nuevo
pendientes los cortes preparados de Facturabilidad o Finanzas. Una sincronización
completa conserva su invalidación global normal.

## Evidencia y pruebas

- Base real: revisión `111:13494`; 549,151 registros Clockify y 1,987,156,105
  segundos. Preparados 17 proyectos y 51 resultados completos en 1.455 segundos.
- Doce cotejos completos de dashboard/riesgos/acciones para `AER.NEM.003`,
  `AER.ANP.001`, `TYM.INA.003` y `AER.MCC.005` coinciden con los constructores
  originales sobre los mismos datos. Red, escritor remoto y caché compartida
  bloqueados durante la validación.
- Fuentes, horas, cierres, correcciones y KPI DM conservan sus huellas. Sólo se
  publicaron resultados derivados. Evidencia:
  `outputs/aer-project-prepared-20261130/validation.json`.
- La copia actual carece de `AER_Evaluaciones`: los doce resultados cotejados
  tienen mantenimiento pendiente de esquema. No se creó esa hoja durante el
  job. La creación real al consultar está cubierta con un proveedor de prueba.
- 413 pruebas backend nativas/API aprobadas en una corrida. En otra corrida,
  152 pruebas dirigidas de preparación, sincronización, permisos, CSRF,
  aislamiento de Facturabilidad y recuperación tras fallo de confirmación.
  Son alcances separados; no representan la suite completa del repositorio.
- 17 E2E aprobados para AER preparado, planeación, recursos y riesgos. Incluyen
  guardar una actividad, verla tras recargar, escritorio/móvil, CSP y ausencia
  de desborde. Los guardados usan un doble de Sheets; no modificaron Google.
- Ruff dirigido, mypy de los dos servicios nuevos con imports silenciosos,
  Django check, coherencia de migraciones y `git diff --check` correctos.

No se modificaron fórmulas, fechas, clasificación de horas, deduplicación,
redondeos, interfaz, cierres aprobados, `.env` ni controles de acceso.

## Lo que sigue

1. Pestañas manuales IXB/RaaS: planeación, recursos y cliente, conservando sus
   efectos reales y permisos, con la misma disciplina de confirmación.
2. Paneles y acciones Azure, y servicios de IA AER/IXS que todavía tienen
   lectores/cachés propios; este bloque no migra `apps/aer/ai_rpc.py`.
3. Inventario final de consumidores heredados y validación integral. Mantener
   los caminos antiguos mientras existan consumidores; no borrar cachés o
   registros por encontrar referencias en el código.
4. Integración Genesis: PostgreSQL, pruebas de concurrencia del bloqueo allí,
   runner de jobs, retención y paridad de cada pantalla. Es trabajo separado y
   sigue sin autorización de despliegue.
