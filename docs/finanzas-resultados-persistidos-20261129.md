# Finanzas, Costos y Márgenes: resultados persistidos

Continuación autorizada por Héctor, aplicada al dashboard local entre el 28 y el 29 de noviembre de 2026. No se modificó el repositorio de Genesis, no se hizo push y no se desplegó.

## Qué cambió

La migración `portal.0013_prepared_financial_results` agrega dos tablas:

- `FinancialPreparation`: periodo, modalidad explícita/predeterminada, fecha de cálculo, versión de fuentes, marca de completo y referencia al resultado preparado.
- `FinancialProjectCost`: proyecto del corte, error pendiente y referencia a su evidencia completa de costos. Conserva importes por ID de registro, mes, tarifa, banda, persona, tarea, mercado y desglose por sprint.

El contenido se guarda comprimido mediante `EvidenceDocument`, con recuperación y huella verificadas. No se sustituyen las horas originales, los ingresos de DataRevenue, las bandas ni los cierres aprobados. La deduplicación sigue usando los IDs Clockify originales; no se reemplaza por una suma de subtotales.

Las funciones públicas existentes se conservan: `cached_financial_snapshot`, `warm_financial`, `cached_project_cost`, resúmenes, detalle y API. Con el modo persistido leen resultados válidos de la base. La selección por cuenta y los permisos siguen aplicándose al responder, sin compartir resultados ya recortados entre usuarios.

También se prepara la auditoría global y por cuenta durante el job. Se guarda dentro del documento del corte como `_cost_audits`, un campo interno que no se expone en el contrato financiero público. Así Costos no reconstruye la auditoría en cada consulta. La actualización de versión 1 a 2 sólo añade esas auditorías y reutiliza evidencia de costos validada cuando coinciden todos los parámetros y la generación; una versión futura no hereda esa excepción.

## Actualización y publicación

La identidad incluye fechas, si el rango es explícito, día de cálculo, versión de cálculo y `DataRevision` con los modos de fuente. Los importadores autorizados incrementan esa revisión al publicar cambios. No se reutiliza un costo anterior después de una actualización de fuentes ni al cambiar el periodo o día. Una escritura SQL manual que omita la revisión requiere mantenimiento explícito.

Los alcances predeterminado y explícito se guardan separados: el cálculo vigente tiene diferencias de fechas entre ambos y esta tarea no modifica esa regla. Cambiar de filtros no mezcla costos de otro rango.

Durante la preparación se usan fuentes locales de Sheets, catálogo/tareas Clockify y horas sincronizadas. El cargador conserva los filtros originales de fechas, S#/CR#, meses y tareas. No descarga información si falta cobertura: registra el pendiente. Los intermediarios en memoria duran sólo lo que dura el job y no son un backend compartido de caché.

Un candado en base evita duplicar el mismo job entre procesos. Los resultados se calculan fuera de la transacción de escritura; al terminar se comprueba que la versión de fuentes no cambió y se publican el corte y todos sus proyectos atómicamente. Si falla, no aparece una preparación a medias. Un reintento parcial no reemplaza un corte completo de las mismas fuentes.

La consulta de Costos con un corte parcial ya preparado conserva sus errores y no vuelve a lanzar cálculos sólo porque hay vínculos pendientes. Los filtros, detalles, navegación y manejo de errores permanecen disponibles.

## Operación

El modo se habilita por defecto cuando están activos los almacenes de Clockify, Azure y Sheets. `FINANCIAL_PREPARED_ENABLED=0` conserva la ruta anterior para instalaciones que aún no usan esas fuentes persistidas. Las pruebas del mecanismo nuevo lo habilitan expresamente; las pruebas de compatibilidad mantienen la ruta anterior.

```powershell
# Inspección sin preparar
.venv/Scripts/python manage.py prepare_financial_results

# Ejercicio predeterminado
.venv/Scripts/python manage.py prepare_financial_results --apply

# Rango explícito
.venv/Scripts/python manage.py prepare_financial_results --apply --desde 2026-01-01 --hasta 2026-09-30

# Predeterminado y rangos ya utilizados
.venv/Scripts/python manage.py prepare_financial_results --apply --all-known
```

`sync_datastore` prepara al terminar los rangos conocidos. Los pendientes financieros se informan como corte parcial, sin convertirlos en costos cero ni hacer fallar por sí solos una sincronización válida de fuentes. Un fallo de publicación sí se informa como error. No se crearon tareas programadas nuevas ni se activaron cierres automáticos.

Al portar a Genesis, el comando y la preparación son los puntos de entrada para sus jobs. La orquestación local de refresco, sus estados y los bloques ajenos a Finanzas aún conservan mecanismos de caché; esta tarea no afirma haber eliminado toda la carpeta `.cache` ni los hilos del dashboard local.

## Paridad y velocidad

Se ejecutó el cálculo anterior con sus propios intermediarios aislados en memoria y las mismas fuentes locales, y se comparó con el resultado persistido. Coinciden todos los datos del corte y de cada proyecto, incluidas las entradas originales y los errores; sólo se excluyó de la comparación la hora de preparación.

| Alcance | Cálculo anterior | Lectura del corte preparado | Proyectos con evidencia |
| --- | ---: | ---: | ---: |
| Enero–septiembre explícito | 23.809 s | 0.0044 s | 174 |
| Enero–octubre explícito | 27.720 s | 0.0055 s | 175 |
| Anual explícito | 29.067 s | 0.0065 s | 179 |
| Predeterminado | 32.884 s | 0.0056 s | 179 |

La tabla anterior registra la medición inicial del corte financiero, antes de incorporar la auditoría. La validación final con auditorías incluidas registró lecturas de Finanzas de **0.04–0.06 s**, Márgenes de **0.04–0.07 s** y el resumen global de Costos de **0.04–0.08 s**, conservando sus contratos anteriores. Antes de preparar también la auditoría, el resumen de Costos aún tardaba aproximadamente 2.5–2.7 s.

Son tiempos locales de los servicios, no del tiempo total de una pantalla. La preparación se traslada al job en lugar de repetirla al navegar. No se hicieron llamadas externas durante el cotejo ni llamadas a la caché compartida en la ruta preparada.

Persisten los seis vínculos ya pendientes: `(No value)`, `RAAS.ROC.001`, `ROC.FECM.001`, `ROC.MIT.002`, `TBD` y `Viáticos`. El resumen financiero y la auditoría de Costos conservan sus contratos anteriores. En la auditoría, el servicio existente vuelve a marcar como pendientes proyectos verificados sin horas cuando no hay desglose preparado: dos en el predeterminado (`AER.MCC.001`, `AER.PIM.000`), cuatro en los cortes enero–septiembre y enero–octubre. Ese comportamiento anterior se documenta, no se cambia en esta tarea. La validación compara cada vista contra su propia referencia, no fuerza igualdad de contadores entre vistas diferentes.

## Validaciones y seguimiento

- 122 pruebas backend dirigidas aprobadas: persistencia, aislamiento de rangos/día/fuentes, errores, reversión, candado, deduplicación, sincronización, API de Costos sin caché/red, alcance por cuenta y regresiones financieras.
- 35 E2E dirigidas aprobadas de Costos y Márgenes. Incluyen dos recorridos nuevos de Márgenes persistido en escritorio/móvil, CSP y búsqueda, bloqueando el recálculo para comprobar la lectura del corte.
- Ruff dirigido, Mypy de modelos y los dos módulos nuevos, `manage.py check` y coherencia de migraciones aprobados. No se afirma suite completa del repositorio. Advertencia existente: directorio `staticfiles` sin generar en el entorno de pruebas.
- Evidencia previa por rangos en [validation.json](../outputs/financial-prepared-20261128/validation.json); cotejo predeterminado y validación vigente en [outputs/financial-prepared-20261129](../outputs/financial-prepared-20261129/).

La migración es aditiva y reversible a `portal.0012_prepared_roc_months`: se pierden sólo los resultados derivados financieros. Detener aplicación y jobs y usar código compatible antes de revertir; los almacenes de fuentes y los cierres no forman parte de esa reversión.

Quedan para Genesis la adaptación a su runner, las pruebas de concurrencia en PostgreSQL, permisos de destino y una política explícita de retención de resultados derivados por periodo/versión. No se purgaron fuentes, cierres ni respaldos para implementar esta mejora.
