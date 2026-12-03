# Facturabilidad, inversión e históricos preparados en base

Fecha local: 29/11/2026. Continuación autorizada del retiro gradual de caché
de archivos. Aplicación local, sin push ni despliegue en Genesis.

## Qué cambió

Se reutiliza `OperationalPreparation` de la etapa anterior; no se agregan
tablas ni migraciones. Sus documentos comprimidos conservan:

- Fuentes mensuales de facturabilidad: el resultado completo de GSE,
  plantilla, avisos, detalle y correcciones. Se reconstruye el mismo
  `MonthSources` al consultar, sin recorrer los registros de Clockify.
- Inversión por etiquetas: misma población EVA 1/EVA 3, deduplicación por
  registro, ámbitos S#/CR#, categorías, detalle y series mensuales.
- Históricos mensuales de los Delivery Managers: mismo calendario de seis
  meses, proyectos actuales/cerrados y prorrateo original del presupuesto.

Las identidades de inversión e históricos incluyen la población exacta,
metadatos, presupuesto, fechas y rango. Una selección limitada no reutiliza
el resultado de una selección más amplia. Las combinaciones aún no preparadas
conservan el cálculo nativo sobre fuentes locales, sin escribir resultados
desde la petición, usar archivos compartidos ni hacer llamadas externas.

El resumen mensual de facturabilidad de Operativa se arma con los indicadores
persistidos existentes y los cierres aprobados, en lugar de guardar otra copia
en archivos. El conteo de riesgos AER lee directamente la copia local de su
hoja. Las reglas y la presentación permanecen iguales.

## Correcciones manuales y fuentes pendientes

La identidad del mes también verifica el contenido ordenado de sus
`FacturabilityCorrection`. Cambiar una corrección invalida sólo ese mes,
aunque no se ejecute una nueva sincronización de fuentes.

El endpoint de correcciones conserva sus permisos y validaciones. Guarda el
cambio, la revisión de cierre que corresponda y la proyección mensual en una
misma transacción. Si no puede preparar el mes corregido, revierte la operación
completa. No modifica las versiones anteriores de los cierres. En la ruta
persistida no necesita borrar claves de caché de archivos.

Un mes sin descarga local se informa como pendiente; no se descarga de
Clockify durante la consulta ni se convierte en cero. Se conservan los ajustes
mensuales previos y el histórico válido de Sheets con su fecha original.
No se han activado los cierres EVA ni la actualización automática de KPI DM.

## Ejecución

`sync_datastore` prepara estos detalles después de actualizar las fuentes y
los demás informes operativos. Incluye los meses sincronizados del año actual
y los meses preparados previamente. La publicación usa candado de base,
verificación de generación y transacción, como el bloque anterior.

Preparación manual con las fuentes locales ya guardadas:

```powershell
.venv/Scripts/python manage.py prepare_operational_details --apply
```

Para un mes concreto:

```powershell
.venv/Scripts/python manage.py prepare_operational_details --apply --month 2026-10
```

Sin `--apply` es sólo lectura. El comando no sincroniza datos externos.

## Evidencia y límites

`outputs/operational-details-20261129/validation.json` compara el camino
anterior y el nuevo con las mismas fuentes locales. Coinciden los once meses
enero–noviembre 2026, la inversión global, los históricos de los cuatro DM y
el resumen de facturabilidad. No se omitieron cifras o tipos en ese cotejo.

La preparación y las lecturas nuevas se ejecutaron con HTTP y caché compartida
bloqueados. Clockify conserva 548,759 registros y 1,985,612,992 segundos; la
generación sigue `111:12428`. También coinciden las huellas completas de las
tablas de cierres y correcciones de facturabilidad y las tres tablas de KPI DM.

Mediciones de servicios locales:

| Lectura | Tiempo |
|---|---:|
| Once fuentes mensuales de facturabilidad, camino anterior | 7.41 s |
| Once fuentes mensuales preparadas | 0.214 s |
| Inversión global preparada | 0.007 s |
| Cuatro históricos DM preparados | 0.023 s |
| Resumen mensual de facturabilidad | 0.009 s |

La preparación inicial del conjunto tardó 14.55 s. No son tiempos completos
de pantalla ni una prueba concurrente sobre PostgreSQL de Genesis.

Quedaron vigentes once fuentes mensuales, nueve proyecciones de inversión
(global, por DM y de soporte a sus históricos) y cuatro históricos DM. Una
ejecución posterior con `only_stale` reutilizó el conjunto en 0.368 s, con
HTTP y caché compartida bloqueados. `quick_check` devuelve `ok` y no hay
violaciones de claves foráneas; el inventario y DDL sin registros están en
`current-cuts.json` y `schema.sql` del mismo directorio de evidencia.

Pasaron 137 pruebas backend dirigidas en una sola corrida, sin exclusiones,
y dos E2E nuevos de escritorio/móvil con CSP, lectura preparada y filtro de
roles en la vista por recurso. Se ajustaron pruebas antiguas al contrato
vigente: acceso a DB para correcciones, auditoría ROC separada de la general y
desglose de categorías de capacidad. No se modificaron referencias congeladas
de cálculos. Ruff de archivos intervenidos, Django check, coherencia de
migraciones y mypy de los módulos de preparación aprobados.

## Pendiente para continuar

Quedan el contexto completo y la orquestación de Operativa, los estados de
refresco y las etapas de la ficha DM, las vistas cerradas legadas, y servicios
de cuentas/proyectos que todavía usan caché. Se conservan sus interfaces y el
registro RPC. El módulo legado de facturabilidad importada, sin consumidores
actuales encontrados, tampoco se elimina en esta tarea.

Antes de sustituir la infraestructura de Genesis falta portar estos bloques,
configurar sus jobs, medir concurrencia PostgreSQL y acordar retención de
proyecciones derivadas. No se borran fuentes, respaldos ni `.cache` como parte
de esta etapa.
