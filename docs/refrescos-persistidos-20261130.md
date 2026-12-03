# Estados de refresco compartidos en base

Actualizado: 30/11/2026. Aplicado únicamente en el dashboard local.

## Cambio realizado

La migración portal `0015_database_refresh_state` agrega `DashboardRefresh`:
una fila por clave de periodo, con identificador de ejecución, estado,
indicador de parcial, vencimiento e instante de actualización. Es coordinación
transitoria y no un cierre de negocio, una copia de las horas o un resultado
financiero. El exportador Genesis la excluye expresamente.

`refresh_state.py` sustituye las lecturas/escrituras de estado en archivos
cuando está activo el modo preparado financiero u operativo. Sin ambos modos
se conserva la ruta anterior. Los contratos de `refresh_status`,
`request_refresh`, los endpoints y el frontend permanecen iguales:
`idle`, `queued`, `running`, `ready`, `failed` y respuesta de admisión `busy`.
El identificador interno nunca se incluye en la respuesta pública.

La admisión usa un candado breve en base y transacción para agrupar solicitudes
del mismo periodo y limitar a dos trabajos activos entre procesos. No depende
del conjunto `_pending` de un servidor. Cada ejecución lleva un UUID: sólo
puede pasar de queued a running y de running a ready; failed admite ambos
estados activos. Un trabajo vencido o sustituido no puede actualizar el estado
de la nueva ejecución. El vencimiento se conserva en una hora y se renueva al
cambiar de estado. Las lecturas no escriben ni consultan fuentes externas.

Se conservan los periodos, el contexto de forzar fuentes y los controles de
acceso/CSRF/no-store. Un error del executor o del trabajo publica failed sin
modificar los resultados válidos mediante esta capa de coordinación.

## Límites que permanecen

El executor local continúa ejecutando el trabajo; la tabla no es una cola
durable que vuelva a ejecutar tareas después de un reinicio. Un trabajo
abandonado vence y la siguiente solicitud puede reintentar. No se trasladan
estos hilos como solución final de jobs de Genesis ni se afirma que exista un
heartbeat durante cálculos prolongados.

Sólo se migró el estado/admisión compartidos de refresco. La preparación
subyacente conserva sus servicios nativos. El contexto completo de Business
Overview, su resumen comercial, vistas cerradas legadas y servicios de
cuentas/proyectos todavía requieren revisar sus cachés. Tampoco se cambia el
backend general de Django a uno sin archivos antes de migrar sus consumidores.

## Validación

99 pruebas backend dirigidas en una sola corrida: estado nuevo, compatibilidad
anterior, API ejecutiva, permisos, CSRF, precalentamiento, Operativa y exportador.
Dos E2E existentes comprueban el contrato visual de carga/ready y de fallo con
conservación de cifras; usan respuestas controladas y no son una prueba de
concurrencia del nuevo almacén.

El ensayo adicional de `outputs/refresh-state-20261130/validation.json` usa
procesos Python independientes sobre una SQLite aislada: de dos peticiones
simultáneas a la misma clave sólo una obtiene ejecución; de seis peticiones
a periodos nuevos sólo una más se admite y las restantes reciben busy, dado
que la primera sigue activa. No es una medición de PostgreSQL ni de carga de
producción.

La prueba de ciclo completo contra la base local se revierte en su transacción,
sin dejar trabajos ficticios. Generación `111:12428`, 548,759 registros Clockify
y 1,985,612,992 segundos conservados. Huellas de cierres/correcciones de
Facturabilidad y las tres tablas KPI DM idénticas. quick_check ok y cero
violaciones FK. Ruff dirigido, mypy de dos módulos, Django check y coherencia
de migraciones aprobados. No se afirma suite completa.

## Comandos y alcance del corte solicitado

En PowerShell, desde `C:\beecker_dashboard`, para renovar las fuentes locales
y aplicar el corte horario existente a capacidad/facturabilidad general:

```powershell
$env:OPERATIONS_CAPACITY_CUTOFF = '2026-11-27T23:00:00-06:00'
.\.venv\Scripts\python.exe manage.py sync_datastore --mes 2026-11
```

Para que el servidor también mantenga ese corte, el mismo valor debe quedar
en `OPERATIONS_CAPACITY_CUTOFF` de su configuración `.env` y debe reiniciarse
el proceso web. La asignación `$env:` sólo dura en esa sesión y sus hijos.

`sync_datastore` descarga el mes y conserva sus registros; ese ajuste limita
las vistas que ya admiten corte, no reescribe todas las fuentes al pasado.
Azure y Sheets reflejan el momento de sincronización, no una foto histórica
del viernes. ROC conserva su corte propio por día; su comando actual es
`sync_roc_clockify --hasta 2026-11-27`, que incluye el día completo y no puede
presentarse como las 23:00. Un corte horario global requeriría otro alcance.

No se ejecutó ninguna sincronización externa en esta etapa. No se modificó
`.env`, no hubo push ni despliegue, y no se activaron permisos forzados,
cierres EVA o actualización automática de KPI.
