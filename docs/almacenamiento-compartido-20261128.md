# Almacenamiento compartido de evidencia y horas

Aplicado el 28 de noviembre de 2026 a la base local de `codex/hector`, con autorización de Héctor. No se modificaron cálculos, fuentes externas, permisos ni diseño. No se hizo push ni despliegue.

## Resultado medido

| Medida | Antes | Después |
| --- | ---: | ---: |
| Archivo SQLite | 6,934,212,608 bytes (6.46 GiB) | 2,173,177,856 bytes (2.02 GiB) |
| Evidencias Azure observadas | 12,186 | 12,186 |
| Observaciones ROC | 82,180 | 82,180 |
| Registros generales Clockify | 548,759 | 548,759 |
| Tablas físicas | 48 | 50 |

Reducción del archivo: **4,761,034,752 bytes (68.66%)** después de `VACUUM`. Se agregan dos tablas internas para compartir contenido y conservar excepciones; reducir el número de tablas no era el objetivo.

Las 12,186 evidencias apuntan a 7,928 documentos únicos Azure. El almacén tiene 7,929 documentos contando el reporte ROC original, con 204,599,413 bytes comprimidos. Las 82,180 observaciones ROC coinciden en todos los campos compartidos con Clockify general y ahora lo referencian. No se eliminaron observaciones ni extracciones históricas.

## Funcionamiento

- `datastore.EvidenceDocument` conserva JSON canónico comprimido con zlib, identificado por SHA-256. Al leerlo se verifican formato, longitud y huella. Las fuentes conservan sus IDs, fechas, métricas y extracción.
- `EvaAzureSource.resolved_payload()` devuelve el contenido original, tanto para registros antiguos con JSON directo como para referencias comprimidas. Usar este método y `select_related("payload_document")`; el campo físico `payload` puede estar vacío en filas compactadas.
- `portal.RocClockifyEntry` conserva clasificación y pertenencia a la importación. Referencia una hora general idéntica o una `RocTimeEntrySnapshot` independiente cuando falta o difiere. Una restricción exige exactamente una de esas referencias.
- Al sincronizar un mes mediante `clockify_sync.save_month`, se preserva primero la observación ROC anterior. Después se vuelven a compartir los registros idénticos. Las diferencias permanecen como versiones independientes; no se altera el corte ROC por actualizar Clockify general.
- Borrados directos de horas referenciadas quedan protegidos. Ediciones ORM de campos compartidos deben usar el escritor mensual para preservar la versión ROC.
- Los campos de horas ROC siguen disponibles mediante su administrador ORM. `raw` recupera la fila original de un documento comprimido por importación. Consultas SQL externas deben adaptarse a las relaciones nuevas; ya no existen las columnas repetidas en la tabla ROC.
- El exportador Genesis V1 expande el payload y conserva sus columnas y contenido anteriores. La exportación específica ROC y de planes sigue pendiente; esta tarea no implementa su transferencia ni migra a PostgreSQL.

Migraciones: `datastore.0017_evidence_documents` y `portal.0011_shared_roc_hours`.

## Operación posterior

Las nuevas extracciones Azure ya escriben referencias compartidas. Para convertir JSON directo que vuelva a ingresar desde herramientas antiguas:

```powershell
.venv/Scripts/python manage.py compact_source_storage
.venv/Scripts/python manage.py compact_source_storage --apply --batch-size 64
```

El primer comando sólo cuenta pendientes. El segundo verifica la recuperación del JSON antes de retirar su copia directa, trabaja por lotes transaccionales y puede reanudarse. No borra cortes ni documentos históricos. La compactación física del archivo no se ejecuta automáticamente: programarla como mantenimiento con respaldo y sin sincronizaciones concurrentes.

## Recuperación

Se creó una copia consistente antes de migrar y se validó el CRC de su ZIP:

`C:/beecker_dashboard/tmp/backups/storage-before-dedup-20261128.sqlite3.zip`

Tamaño comprimido: 533,170,122 bytes. Contiene `db.sqlite3` anterior de 6,934,212,608 bytes. **Conservarlo como punto de recuperación de esta migración.** La copia de ensayo sin comprimir y sus archivos auxiliares ya se retiraron; los demás respaldos permanecen intactos.

La migración ROC no admite reversión automática: no puede reconstruir columnas obligatorias vacías. Para volver atrás, detener aplicación y sincronizaciones, conservar aparte la base posterior si tiene cambios nuevos, y restaurar conjuntamente el respaldo anterior y el código/esquema anterior. El respaldo no incluye cambios hechos después de su creación. No sustituir una base abierta ni mezclar archivos WAL de otra versión.

## Validación y límites

- Ensayo completo sobre copia antes de aplicar a la base principal.
- Comparación íntegra antes/después y después de `VACUUM`: mismos hashes de las 12,186 evidencias completas y las 82,180 filas ROC, incluido su registro original. Iguales conteos y segundos de Clockify en los 28 meses.
- SQLite `quick_check=ok`, cero violaciones de claves foráneas y cero páginas libres tras compactar.
- **177 pruebas backend aprobadas, una excluida**, en una corrida dirigida de evidencia, sincronización, ROC, inventario, histórico, cierres y exportación. La excluida espera textos decimales anteriores al redondeo ya aprobado; no se modificó esa regla para esta tarea.
- **12 E2E aprobadas**: horas compartidas, faltantes/diferentes, consultas, CSV e inventario en escritorio y móvil. Advertencia existente: no está generado el directorio `staticfiles` en el entorno de pruebas.
- Mypy sin errores en cinco archivos propios de modelos/almacenamiento. No se afirma que la suite o el tipado de todo el repositorio estén aprobados: las corridas amplias encontraron expectativas anteriores de agenda, presentación ROC y contrato EVA, además de errores de tipado fuera del alcance. No se regeneraron contratos congelados.
- Consulta local de los doce meses ROC: 6.179 segundos y cero peticiones de red. Es una medición puntual, no una prueba de concurrencia para producción.

Evidencia reproducible de esta intervención: [validation.json](../outputs/storage-optimization-20261128/validation.json), [logical-equality.json](../outputs/storage-optimization-20261128/logical-equality.json), [schema.sql](../outputs/storage-optimization-20261128/schema.sql), [cleanup.json](../outputs/storage-optimization-20261128/cleanup.json) y [roc-timing.json](../outputs/storage-optimization-20261128/roc-timing.json). El DDL contiene estructura, no registros.

Siguen pendientes los temas de la auditoría ajenos a almacenamiento: vínculos financieros, historial de identidad Azure ligado al PAT, permisos, pruebas de carga y transferencia a PostgreSQL de Genesis.
