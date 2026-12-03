# Primer bloque de resultados preparados: ROC

Implementado y aplicado localmente el 28/11/2026 en `codex/hector`, por autorización de Héctor. No se modificó el repositorio de Genesis ni se desplegó. Este trabajo inicia la sustitución de resultados temporales por lecturas preparadas en base de datos; **no elimina todavía la caché del resto del dashboard**.

## Resultado y alcance

`RocMonthlyHours` conserva los segundos totales/facturables, registros, personas, servicios y desglose de categorías de cada mes e importación. Hay once meses preparados en la base real (enero–noviembre de 2026). Diciembre conserva la ausencia de cobertura: no se convierte en consumo cero.

`monthly_summary()` lee estos datos preparados y combina la capacidad mensual vigente. Lo usan el resumen y comparativo ROC, la API de capacidad ROC y otros consumidores del resumen mensual. Detalle, búsqueda, filtros, población por permisos y CSV continúan leyendo los registros originales. Las consultas de facturabilidad por proyecto/persona y las otras pantallas no se han sustituido íntegramente.

Medición de doce consultas mensuales, sobre los mismos datos locales:

| Ruta | Tiempo | Consultas a registros ROC |
| --- | ---: | ---: |
| Cálculo original | 6.945 s | 44 |
| Lectura preparada | 0.062 s | 0 |
| Segunda lectura preparada | 0.065 s | 0 |

Los doce resultados coinciden íntegramente, incluyendo categorías, servicios, capacidad, parcialidad y corte. Cero llamadas de red y cero llamadas al backend de caché durante el cotejo. Es una medición del servicio mensual, no del tiempo total de una pantalla ni de concurrencia en PostgreSQL.

## Actualización y consistencia

- Migración `portal.0012_prepared_roc_months`: tabla derivada y `hours_revision` en la importación ROC. No cambia registros fuente ni cierres KPI/EVA.
- `sync_roc()` prepara los meses antes de publicar la transacción. Si falla la preparación, se conserva la importación anterior completa.
- `sync_sheets()` prepara de nuevo cuando se solicitan Servicios, CatalagoProyectos o Bandas/rol. El conjunto de hojas y los resultados se publican en la misma transacción. No se consulta Google adicionalmente para calcularlos.
- La firma contiene importación, revisión de observaciones, cobertura, versión del cálculo y hash del contenido de esas tres hojas. Se detectan cambios incluso si una escritura ORM conserva la fecha anterior de la hoja.
- Los escritores públicos ROC (`save`, `delete`, `bulk_create`, actualizaciones/borrados de su queryset) incrementan la revisión en la misma transacción. Los cambios invalidan también la generación de respuestas temporales locales. SQL manual y administradores privados requieren mantenimiento explícito: no son escritores de sincronización soportados.
- Cuando falta un resultado preparado válido, se usa el cálculo original de los datos vigentes. No se sirve el resultado anterior ni se escribe automáticamente durante la consulta. La siguiente sincronización o preparación explícita restaura la ruta rápida.
- Capacidad y presupuestos permanecen en sus tablas actuales: corregir un plan se refleja sin recalcular las horas. Una actualización general Clockify sigue preservando la observación independiente ROC mediante el almacenamiento compartido existente.
- No hay vencimiento por minutos, ficheros `.cache`, hilos web ni consultas externas en este mecanismo. La versión `CALCULATION_VERSION` debe incrementarse si una modificación autorizada cambia las entradas o el resultado del cálculo.

## Mantenimiento

```powershell
.venv/Scripts/python manage.py prepare_roc_months
.venv/Scripts/python manage.py prepare_roc_months --apply
.venv/Scripts/python manage.py prepare_roc_months --apply --month 2026-11
```

Sin `--apply` sólo inspecciona. La preparación es idempotente; `--force` permite reconstruir observaciones de la importación vigente. El comando trabaja sobre fuentes locales y sirve como punto de entrada para un job de Genesis al portar el módulo.

Esta migración es aditiva y reversible al estado `portal.0011_shared_roc_hours`: al revertir se eliminan sólo los resúmenes derivados y su contador de revisión. Hacerlo con aplicación/sincronizadores detenidos y código compatible. La recuperación de la refactorización de almacenamiento anterior conserva su procedimiento y respaldo específicos.

## Evidencia y pendientes

- Comparación completa de los doce cuerpos mensuales y de los conteos/segundos por mes de Clockify general y ROC. SQLite `quick_check=ok`, cero violaciones FK.
- Pruebas de dependencia de hojas, escrituras/borrados, clasificación, residentes, edición de capacidad, meses vacíos/no cubiertos, idempotencia, reversión transaccional y publicación fallida.
- 140 pruebas backend dirigidas y seis E2E aprobadas en las corridas finales. Ruff dirigido, Mypy de los tres archivos de modelos/almacenamiento/preparación, `manage.py check` y coherencia de migraciones aprobados. Advertencia existente del entorno de pruebas: falta generar `staticfiles`.
- Pruebas de navegador de capacidad ROC en escritorio/móvil, con fuentes compartidas, distintas o ausentes, navegación al detalle y CSV; el cálculo de respaldo falla deliberadamente si se ejecuta durante el recorrido para comprobar que se leen los datos preparados.
- Evidencia real y tiempos en [validation.json](../outputs/roc-prepared-20261128/validation.json); script de cotejo local en `tmp/measure_roc_prepared_20261128.py`. No se afirma aprobación de la suite completa del repositorio.

Siguiente bloque: perfilar y preparar lecturas de horas y costos para Costos, Financiera y Márgenes. Deben conservarse la deduplicación por registro, las bandas del mes, los alcances S#/CR#, los periodos, las marcas de parcial y los cierres aprobados. No basta con sumar horas por proyecto para reemplazar esos cálculos. La adaptación a los jobs/migraciones de Genesis y las pruebas de carga en su PostgreSQL continúan pendientes.
