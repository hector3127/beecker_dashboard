# Sincronización nocturna del dashboard original — 01/12/2026

## Correcciones

- Los cargadores locales usan el corte manual o la fecha cubierta por la última
  sincronización mensual y su observación. Pasar de medianoche no invalida por sí
  solo las proyecciones. La identidad financiera diferencia los cortes manuales.
- La preparación automática de facturabilidad llega al mes del corte disponible.
  Consultar explícitamente un mes sin descargar conserva su pendiente. Un resumen
  anual puede seguir marcando meses futuros como parciales; no se rellenan con ceros.
- EVA 3 prepara los consumos AER/T&M antes del resumen que los consulta. Antes,
  éste buscaba resultados de la nueva revisión que todavía no se habían creado.
- El catálogo publica los IDs reales observados en horas cuando tienen un solo
  nombre. Las tareas recuperan esas identidades en un catálogo existente. No se
  crean relaciones por cliente o importe; las ambigüedades siguen pendientes.
- Lecturas y cotización se intentan independientemente. La última cotización válida
  del mes del corte se conserva entre ejecuciones; no vence una hora después del
  job. Una cotización de otro mes continúa siendo inválida para ese corte.
- Los avisos iguales se consolidan y el cierre distingue resultados con pendientes.
  El contador financiero muestra el periodo y costos «por calcular», no errores.

Se quitó únicamente la fecha fija del 25/11 en la variable local
`OPERATIONS_CAPACITY_CUTOFF`; credenciales intactas. Un corte manual exportado en
PowerShell sigue teniendo prioridad. Para volver al modo automático en esa consola:

```powershell
Remove-Item Env:OPERATIONS_CAPACITY_CUTOFF -ErrorAction SilentlyContinue
```

## Ejecución

```powershell
.\.venv\Scripts\python.exe manage.py sync_dashboard
```

Guarda fuentes generales, después ROC y finalmente prepara las tres áreas una vez.
Los comandos individuales conservan su comportamiento; `--sin-preparar` permite
coordinarlos. El bloqueo del job evita solaparlo consigo mismo; conserva los bloqueos
de cada fuente. No borra datos descargados si después falla una preparación.

El horario solicitado está preparado en `scripts/schedule_dashboard_nightly.ps1`:
lunes a viernes a las 23:00, zona local del equipo. Sin argumentos sólo muestra una
vista previa. `-Install` registra únicamente `Beecker-Dashboard-Nocturno`. No modifica
otras tareas ni activa cierres mensuales o actualización automática KPI. Aquí se
ejecutó sólo la vista previa: no se instaló una tarea ni se desplegó en Genesis.

## Verificación

- 107 pruebas dirigidas aprobadas en una sola corrida (`targeted.xml`): cambio de
  mes, fin de semana, mes sin descargar, cortes separados, orden de preparación,
  recuperación no ambigua, vigencia de cotización y continuidad ante fallos.
- Ruff/formato de archivos propios, mypy de seis servicios con dependencias
  silenciosas, Django check y migraciones dry-run correctos. Sin nuevas tablas.
- Corrida ampliada: 375 aprobadas y un fallo previo del contrato de exportación a
  Genesis, que detecta `portal.ServiceResult` sin clasificar. No se modificó ese
  contrato ni se declara una suite global aprobada.
- Preparación real inicial al 30/11: 16 consumos AER/T&M sin errores y `load_eva1`
  sin error, conservando la revisión de fuentes. El resumen anual conserva diciembre
  como capacidad pendiente; noviembre no se sustituye por cero.
- APIs verificadas sobre la base real mediante Django Client: Facturabilidad y su
  vista por recurso de noviembre, y Operativa ROC responden 200. Facturabilidad sin
  errores y 40 filas de recursos. Esto no requiere iniciar otro servidor web.
- Regeneración completa local terminada sin excepciones de preparación. Conservados
  549,765 registros y 1,989,916,763 segundos de Clockify. Consumos AER/T&M sin errores
  y Comercial sin el aviso de cotización. Los pendientes de vínculos se conservan.
- AEC.003 ya se resuelve en el catálogo. La API real rechaza sus tareas con HTTP 403;
  no se inventó una lista vacía ni se modificaron permisos. El job informa esta
  restricción, conserva datos válidos y continúa actualizando fuentes independientes.

Evidencia y regeneración local en `outputs/nightly-sync-20261201/`, ignorado por Git.
Horas, importes y reglas de bandas sin cambios. Los vínculos financieros sin evidencia
siguen pendientes. El puerto 8001 no estaba escuchando; no se declara una comprobación
HTTP del servidor en ejecución. Portar este ajuste a Genesis queda pendiente.
