# Capturas de proyecto e IA en la base — 01/12/2026

## Resultado y alcance

Migrados los 149 registros que contenían las 26 colecciones manuales: 131 capturas
de proyecto y 18 artefactos de IA. Importación y activación realizadas en el dashboard
original, sin escribir ni borrar hojas remotas, sin cambiar cálculos o permisos.

El conjunto incluye las capturas auxiliares que los mismos servicios mantienen:
planeación, riesgos, acciones, vacaciones, evaluaciones existentes, contactos,
información/gobierno/documentos del cliente AER; cliente, acciones, partes y planeación
IXS; Comunicados; ocho historiales/configuraciones de IA y acciones Beecker/Cliente.
Se preservaron las cinco evaluaciones que ya estaban guardadas; no se incorporó una
plantilla oficial nueva ni se resolvió la importación de evaluaciones pendiente de RH.

`DataRevenue`, `MPB`, `ROC`, `Servicios`, `Bandas/rol`, `Master rates`, `CrossMargen`,
`Banda salarial`, `Backlog_Proyectos`, `CatalagoProyectos`, `Proyectos`,
`Historico_Proyectos`, `Recursos`, `Riesgos`, `WorkItems_Avance` y `Pendientes_Daily`
siguen como fuentes externas. Las dos últimas son extensiones manuales del panel Azure
y no forman parte de este traslado. Recursos conserva su flujo actual.

## Tablas propias

La migración `portal.0018_project_captures` crea cuatro tablas, no una por pestaña:

| Modelo | Responsabilidad |
| --- | --- |
| `CaptureCollection` | Tipo, esquema compatible, procedencia, fecha/huella original y revisión de cada colección. |
| `ProjectCapture` | Una fila por registro manual, con UUID propio, UID original, proyecto, posición y campos originales. |
| `AiArtifact` | Análisis, resúmenes, memoria, minutas, configuración Drive y acciones IA, por registro/proyecto. |
| `CaptureChange` | Auditoría de altas, cambios y bajas: actor, revisión, identidad y contenido anterior/nuevo. |

UID y proyecto tienen índices. Una restricción evita posiciones repetidas dentro de
cada colección. No se impone unicidad al UID original: la fuente contenía formatos
que admiten duplicados y el servicio conserva su limpieza nativa. Los campos variables
se mantienen en JSON por registro para no descartar columnas o cambiar los contratos;
no se guarda toda la colección como un único resultado de pantalla o caché.

La interfaz de compatibilidad de los servicios conserva los valores, fechas numéricas,
booleanos, celdas vacías, campos adicionales, orden e identificadores. Los UUID de los
registros que sobreviven se conservan al eliminar una fila anterior. Las conversiones
compatibles de fechas/números se aplican a nuevas escrituras, sin ejecutar fórmulas.

## Importación y cambio de propietario

1. `import_project_captures` muestra el inventario sin modificarlo.
2. `import_project_captures --apply` importa las copias locales dentro del candado de
   escritura y una transacción. Verifica cada colección mediante SHA-256 antes de
   confirmar. Una fuente conocida sin descargar o una escritura remota incierta bloquea
   el primer traslado: nunca se interpreta como un historial vacío.
3. Después de verificar se activó `PROJECT_CAPTURES_DATABASE_ENABLED=1` en `.env` local.
   Las credenciales y demás opciones no se modificaron. Un servidor que ya estaba
   corriendo debe reiniciarse para cargar esta opción.

El comando es idempotente: una colección importada no vuelve a tomar valores de Sheets,
aunque después se ejecute otra vez. Las copias originales de `SheetSnapshot` permanecen
como evidencia del corte inicial; las lecturas activas las sustituyen por los registros
propios, sin volver a consultarlas como fuente de verdad.

Respaldo puntual de sólo las 26 fuentes: 127,852 bytes en
`outputs/capture-database-20261201/source-backup.json`, ignorado por Git. No se creó otra
copia completa de SQLite ni una rutina diaria de respaldos. Huellas y conteos en el
manifiesto contiguo; no se imprimieron contenidos de minutas/contactos.

## Lecturas, guardados y sincronización

- La interfaz conserva sus rutas, filtros, validaciones, alcance por proyecto y CSRF.
  AER/IXS ejecutan las mutaciones locales por lote dentro de una transacción. Un error
  o una respuesta de validación negativa revierte registros y auditoría juntos.
- Se bloquea y verifica la revisión de la colección. Una edición hecha sobre una copia
  anterior se rechaza; no pisa un cambio confirmado por otro usuario. Las lecturas
  reconstruyen datos coherentes bajo una transacción; no recurren a Google si falta la
  importación de una colección ya declarada local.
- La auditoría de peticiones identifica al usuario por su ID interno, sin guardar tokens
  o sesiones. Los procesos de sistema y la importación se identifican aparte.
- Las nuevas revisiones invalidan sólo las proyecciones dependientes. Guardar una minuta
  no invalida Facturabilidad, capacidad, EVA 3 o el resumen de Operativa. No se modifican
  tarifas, importes, horas ni cierres mensuales aprobados.
- `sync_datastore --pasos hojas` y `sync_dashboard` dejan de descargar las 26 colecciones
  migradas. En el archivo actual quedan 16 hojas externas presentes por sincronizar;
  las opcionales ausentes siguen sin contarse. Una sincronización no sobrescribe
  capturas locales ni elimina sus copias iniciales.
- El importador histórico de hojas de proyecto bloquea un intento de volver a cargar
  las colecciones migradas. Los lectores antiguos reciben la misma forma de respuesta
  mediante el adaptador, pero los datos vienen de las tablas propias.
- Drive conserva los archivos originales: lo trasladado es su configuración y los
  historiales guardados. Consultar archivos o generar un análisis sigue requiriendo
  los accesos externos respectivos; guardar el resultado ya no escribe en Sheets.

## Verificación y límites

- Importación real: 26/26 huellas exactas, 149 registros, copias iniciales intactas.
- Cinco comparaciones sobre los proyectos presentes en esas fuentes reales: salidas
  AER/IXS idénticas antes/después. Guardado real por la API comprobado y revertido dentro
  de una transacción, sin dejar una captura de prueba y sin llamadas a Google.
- Paridad sintética adicional: las 65 operaciones AER y las operaciones IXS de cliente,
  acciones, documentos y planeación conservan su comportamiento anterior. Sin regenerar
  los contratos congelados para aprobar diferencias.
- Corrida dirigida de 329 pruebas aprobada; incluye importación exacta, duplicados,
  concurrencia optimista, rollback, auditoría, permisos/CSRF, alcance al borrar,
  independencia de Sheets y protección ante reimportación. Ruff y mypy dirigido de
  cinco servicios con dependencias silenciosas correctos. Django check y migraciones
  dry-run sin cambios pendientes.
- La corrida general registró 4,074 aprobadas y 61 fallos en contratos anteriores,
  pantallas, cálculos y pruebas sin acceso a DB habilitado. No se declara suite global
  aprobada; no se cambiaron esas fórmulas, plantillas o referencias en este traslado.

La regeneración local de proyecciones y su resultado se registran en
`outputs/capture-database-20261201/prepared-validation.json` cuando termina el job.

## Traslado a Genesis y conservación

El exportador reconoce el grupo `capturas`, con las cuatro tablas y sus relaciones.
Genesis todavía necesita portar este modelo, sus lectores y la importación antes de
consumirlo. No se modificó la rama Genesis, UAT ni producción en este trabajo.

Después de guardar capturas nuevas no basta desactivar la opción para volver a Sheets:
esas hojas son el respaldo inicial y no contienen los cambios posteriores. Cualquier
reversión exige exportar/conciliar los registros y su auditoría. No borrar las tablas,
su evidencia o las fuentes originales como si fueran caché.
