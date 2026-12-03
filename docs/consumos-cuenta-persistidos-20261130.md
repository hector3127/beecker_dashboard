# Consumos por lotes y altas de oportunidades sin caché de archivos

Continuación del 30/11/2026, aplicada sólo al dashboard local en
`codex/hector`. Complementa
[Cuentas y proyectos](cuentas-proyectos-persistidos-20261130.md).
No cambia fórmulas, permisos, interfaz ni el contrato de los lotes.

## Lectura y preparación

`account_batch_results` guarda el resultado nativo por proyecto de cada cuenta
en `OperationalPreparation`, tipo `account_burns`. Reutiliza
`EvidenceDocument`; no agrega tablas ni duplica registros de horas. La
identidad incluye cuenta, día, generación de fuentes y configuración vigente.

Se conserva la población MPB/histórico, selección por IDs pendientes,
offset/límite, fechas, cálculo de horas y tratamiento de errores de
`account_actions`. El consumo MPB sigue sumando las horas originales del
rango, incluidas no facturables; el histórico mantiene su regla específica.
Un dato faltante conserva su error y `burn=None`, sin sustituirlo por cero.

La preparación descubre cuentas del catálogo y selecciones ya conocidas de
cuentas/oportunidades/consumos. Usa fuentes locales, candado compartido y
publicación atómica con comprobación de generación. Se integra en
`prepare_known_periods`, tras entidades, y por tanto en sincronización y
precalentamiento existentes. Una consulta nueva sin preparación conserva el
cálculo nativo con hechos locales; no publica desde la petición.

```powershell
.\.venv\Scripts\python.exe manage.py prepare_account_consumption --apply
```

`--cuenta` permite agregar selecciones; también se conservan las conocidas.
Sin `--apply` sólo informa. Preparar consumos no abre un escritor ni guarda
horas en MPB. No descarga datos ni completa vínculos por suposición.

## Escrituras que se conservan

La consulta de consumo ya guardaba las horas de proyectos cerrados en BL de
MPB. Ese comportamiento se conserva al abrir el lote, incluso si el cálculo
se leyó de la proyección. No se reemplaza por un escritor nulo. La preparación
no ejecuta ese efecto lateral.

`account_source_actions` obtiene el repositorio real con `use_store=False`,
sin caché compartida, y usa el candado DB `hojas`, el mismo paso que la
sincronización. Dentro mantiene el candado nativo y comprueba generación,
fila, ID, fechas y estado con una lectura actual de la fuente antes de
guardar. Una fila movida o cambiada se omite. Se conserva el encabezado BL,
la condición nativa de no sobrescribir un valor no negativo y el registro
de fallos sin perder las horas calculadas.

Tras escribir se vuelve a leer MPB y se actualiza su snapshot local sólo si
cambió. Se incrementa la generación para no servir proyecciones anteriores.
Si la escritura o el espejo falla, se conserva la copia válida y se registra
el fallo; no se afirma que se guardó lo que no pudo confirmarse.

Las altas de oportunidades mantienen validación, protección contra fórmulas,
selección nativa de hoja, append y lectura posterior. El escritor sigue siendo
real. El espejo local se actualiza desde lo que realmente devuelve la hoja.
Si el alta terminó pero el espejo falló, se añade una advertencia a la
respuesta. No se reintenta automáticamente el append, para evitar duplicados.

Google Sheets y la base no forman una transacción distribuida. El candado
coordina estos escritores y la sincronización, no bloquea ediciones manuales
externas. El efecto lateral histórico en la lectura GET queda como deuda
técnica; separarlo en una escritura explícita exige tratar su contrato, no
ocultarlo durante esta migración.

## Validación

Evidencia en
`outputs/account-batches-prepared-20261130/validation.json`:

- 231 cuentas, 324 resultados por proyecto; 229 cuentas completas y dos
  parciales. Los errores se conservan también al publicar.
- Doce comparaciones completas del lote nativo y preparado para Aramark,
  Nemak y Heineken México: distintos offsets, límites, IDs y dato inexistente.
  Lecturas 0.116–0.181 s; no son tiempos completos de página ni una medición
  de concurrencia PostgreSQL. Se bloqueó recalcular horas para verificar la
  lectura preparada; la población del lote se sigue construyendo localmente.
- HTTP, caché compartida y apertura de escritor de Sheets bloqueados durante
  la comprobación real. Se publicó únicamente información derivada en base.
  No se ejecutaron altas ni cambios reales a Sheets como prueba.
- Generación `111:13356`, 549,151 registros Clockify y 1,987,156,105 segundos
  intactos. Huellas de todos los snapshots de hojas, cierres/correcciones de
  Facturabilidad y tres tablas KPI DM iguales antes/después. `quick_check=ok`
  y ninguna violación FK.
- 156 pruebas backend dirigidas aprobadas en una corrida: paridad congelada
  de respuestas y escrituras, lotes, invalidación, publicación, guardados,
  fallos, oportunidades, contratos previos, permisos, Horas por mes/CSV y jobs.
- Cinco E2E aprobados: dos nuevos con el endpoint real de lotes y escritor de
  fuente simulado en 1450/390, dos del resumen preparado y uno existente de
  actualización por lotes. CSP, sin desborde ni errores de página en los
  nuevos. Los nuevos comprueban BL y espejo local; no sólo simulan el API.
- Ruff dirigido, mypy de los dos módulos nuevos con
  `--follow-imports=silent`, Django check, migraciones sin cambios y
  diff-check aprobados. El mypy sin aislar imports sigue encontrando 281
  errores en 37 dependencias ajenas a este bloque; no se afirma tipado global
  ni suite completa. No se modifican referencias congeladas.

## Datos pendientes y siguiente alcance

Beecker conserva tres IDs sin coincidencia única en Clockify:
`T&M.NYB.001`, `T&M.NYB.002`, `T&M.NYB.003`. SODIMAC conserva
`AER.CSD.001` sin cobertura local suficiente. No se asignan a otro proyecto
ni se inventan horas. Requieren resolver vínculos o sincronizar cobertura.

Continúan pendientes otros lectores de pestañas de proyecto, comerciales y
cerrados legados, antes de retirar el backend general de caché de archivos.
También SQL mensual ROC y portado, jobs, concurrencia y retención en Genesis.
La ambigüedad anterior de `NSC.001_S1` no se altera con este bloque.
Sin push, despliegue, purga, cambios de `.env` ni activación de permisos,
cierres EVA o actualización automática de KPI.
