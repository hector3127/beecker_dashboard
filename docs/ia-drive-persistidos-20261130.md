# IA, Drive y lectores heredados sin caché de archivos

Estado: implementado y validado en el dashboard local el 30/11/2026.
No se ha portado este bloque ni desplegado en Genesis.

## Alcance cerrado

- Los asistentes IXB/RaaS/SaaS y AER/T&M conservan los prompts personalizados
  y las respuestas temporales en `portal.ServiceResult`. Se mantienen las
  claves por modelo, el vencimiento original, la opción de forzar y los
  contratos RPC existentes, incluidas las marcas históricas `cache`/`origen`.
- Daily, formularios globales de riesgos y gateway Azure usan ese mismo
  almacenamiento con espacios separados. No cambia qué llamadas explícitas
  al proveedor deben ejecutarse. La generación de fuentes y el modo
  almacenado/forzado siguen separando los resultados que antes dependían de
  `core.data_cache.make_key`.
- Los lectores compartidos de Sheets que requieren reutilización temporal
  usan base de datos en este modo. Los repositorios con `use_store=False`
  continúan sin reutilización compartida para confirmar la fuente real.
- Historiales, memoria, minutas y configuración de carpetas leen las copias
  sincronizadas en `SheetSnapshot`. No se llama al modelo para restaurarlas.
  Una hoja conocida en catálogo que falta importar produce un aviso, no un
  historial vacío.

El cambio aplica cuando `OPERATIONAL_PREPARED_ENABLED=True`, configuración
vigente en la base validada. El modo compatible desactivado conserva su
backend anterior. No se modificó globalmente `CACHES`, sesiones o permisos.
No se borraron archivos de `.cache`, respaldos ni fuentes.

## Fuente y guardados

La sincronización normal incorpora estas nueve hojas:

| Hoja | Filas importadas, sin encabezado |
|---|---:|
| IXS_IA_Analisis | 2 |
| IXS_IA_Memoria | 2 |
| IXS_IA_Minutas | 2 |
| IXS_IA_Carpetas | 1 |
| AER_IA_Analisis | 1 |
| AER_IA_Resumenes | 5 |
| AER_IA_Minutas | 2 |
| AER_IA_Minutas_Config | 1 |
| AER_Acciones_BeeckerCliente | 2 |

Las acciones de usuario conservan la escritura real en Sheets. Cada mutación
usa el bloqueo compartido de fuentes, marca el estado pendiente antes de
escribir y confirma leyendo de nuevo valores y catálogo. Si falla esa
confirmación, la copia afectada queda bloqueada y se solicita sincronizar;
no se repite automáticamente un alta. Se conservan los efectos nativos de
crear hojas/encabezados cuando la lectura original los requiere.

Drive continúa consultando los archivos solicitados con la cuenta y permisos
existentes. No se añadió una descarga masiva ni una copia del contenido de
Drive a `ServiceResult`. El cliente Google conserva `cache_discovery=False`.
No se afirma que todas las acciones de Drive sean consultas sin red.

La confirmación puntual refleja sólo las hojas afectadas y conserva la
revisión global de horas. No invalida de nuevo Facturabilidad por editar una
minuta o una carpeta. La sincronización general mantiene su invalidación
normal de fuentes.

## Migración aplicada localmente

Nueva migración `portal.0017_service_results`: una tabla de resultados con
clave opaca de instalación/espacio/identidad, valor JSON tipado y expiración.
Conserva fechas, decimales y contenedores sin deserializar pickle. Una lectura
no renueva su vencimiento. Los prompts permanentes no expiran; las respuestas
caducadas dejan de estar disponibles.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py import_ai_prompts --apply
.\.venv\Scripts\python.exe manage.py sync_ai_sources --apply
```

Los dos comandos adicionales son de incorporación inicial o recuperación.
`import_ai_prompts` revisa únicamente las tres claves conocidas; no sobrescribe
ediciones nuevas y registra que ya se hizo la importación para evitar
resucitar prompts restablecidos. Resultado local: cero prompts personalizados
anteriores encontrados. No imprime sus contenidos ni borra el backend viejo.

`sync_ai_sources` sólo lee Google y guarda las copias locales, sin crear hojas
remotas ni llamar a Gemini. Se ejecutó con nueve hojas guardadas, cero ausentes
y cero pendientes. Después, `sync_datastore` ya las incluye normalmente.

## Validación

- Una corrida dirigida: **702 pruebas backend aprobadas**, que incluye
  servicios nativos Daily/AER/Azure, API IA, fuentes, repositorios, vencimiento,
  importación, confirmación y bloqueo de copias inciertas.
- Otra corrida: **43 pruebas E2E aprobadas**. Restauración del análisis desde
  la base tras recargar a 1450/390 px con caché de archivos y llamadas al modelo
  bloqueadas; guardados y flujos anteriores AER/IXS conservados. Captura móvil
  inspeccionada, sin desborde global.
- Datos locales: **78 lecturas completas idénticas al servicio nativo** sobre
  dos proyectos con historial IXS y 14 AER/T&M, con red/caché de archivos y
  cualquier escritor real bloqueados. Incluye análisis, memoria, minutas,
  carpetas, resúmenes y acciones vinculadas.
- Revisión antes/después `111:13494`; siguen **549,151 registros Clockify** y
  **1,987,156,105 segundos**. Ninguna escritura externa durante importación o
  cotejo; no se recalcularon ni cambiaron reglas financieras.
- Ruff dirigido, Django check, coherencia de migraciones y diff-check válidos.
  Mypy de los dos servicios nuevos con `--follow-imports=silent` aprobado.
  La corrida siguiendo todas las importaciones informa 263 errores en 37
  módulos ajenos a este bloque; no se declara tipado global aprobado.
- Se actualizó una expectativa desfasada de `test_project_sheets`: once hojas
  manuales ya entraban en la sincronización normal desde bloques anteriores.
  No se tocaron referencias de cálculos congeladas.

Evidencia local: `outputs/ai-database-20261130/validation.json`, script de
cotejo de sólo lectura y capturas `ia-1450.png`/`ia-390.png`.
No equivale a una corrida completa de toda la suite.

## Pendiente de integración

Portar/aplicar la migración y estos adaptadores en Genesis; validar con su
PostgreSQL, runner y concurrencia entre procesos. Los bloqueos actuales cubren
cada mutación y confirmación; no se afirma una transacción distribuida de
toda la generación IA con Google. Acordar la retención y limpieza de resultados
expirados: hoy no se sirven, pero no se añadió un purgado automático.

También sigue pendiente configurar una clave Gemini autorizada en el
dashboard y validar una consulta real. Esta tarea no copió claves de Genesis,
no cambió `.env` y no hizo peticiones al modelo. Sin push ni despliegue.
