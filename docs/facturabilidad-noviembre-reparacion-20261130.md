# Facturabilidad de noviembre tras sincronizar ROC

**Seguimiento:** una recurrencia posterior reveló configuraciones de corte
distintas entre procesos. La preparación ROC por sí sola no cubría renovar
todos esos cortes. La causa adicional y su corrección están en
[cortes conocidos](facturabilidad-cortes-conocidos-20261130.md).

## Causa comprobada

La importación ROC al 27/11 terminó correctamente: importación 8 con 82,437
observaciones. Al publicarse, las revisiones de fuentes pasaron de
`111:13459` a `111:13462`. Las proyecciones de Facturabilidad seguían ligadas
a la primera generación; la lectura estricta no las reutilizó y devolvió
«Facturabilidad pendiente de preparar». No faltaban horas de noviembre.

El comando independiente `sync_roc_clockify` preparaba sus resúmenes ROC,
pero no renovaba los demás resultados invalidados por la revisión compartida.
El resumen de Operativa podía calcular noviembre con los hechos locales,
mientras las tres vistas de Facturabilidad exigían la proyección vigente.

Además, la captura usa `2026-11-27T23:00:00-06:00`, pero el `.env` local
conserva `2026-11-25T23:00:00-06:00`. Esas configuraciones deben tener
resultados distintos; no se elimina el corte de su identidad ni se cambia
la configuración del usuario para hacerlas coincidir.

## Corrección

`prepared_refresh.refresh` comparte la preparación final ya existente de
`sync_datastore` con el comando independiente ROC: Finanzas, Operativa
(incluidos detalles mensuales), Comercial. Se ejecuta después de publicar
la fuente, sin mantener la transacción de importación abierta durante los
cálculos. No descarga proveedores ni cambia reglas de negocio.

Cada fase informa inicio, pendientes originales y terminación. Si una fase
falla, las independientes continúan y se devuelve el error. El comando ROC
explica que el corte fuente quedó guardado aunque faltó preparar resultados;
no confunde ambos estados ni elimina la importación. Los datos parciales
conservan sus causas, igual que en el flujo de sincronización previo.

## Recuperación local

Se regeneró primero el mes faltante y después los cortes conocidos. También
se prepararon y compararon las fuentes mensuales para el corte del 27/11 de
la captura mediante una configuración temporal del proceso, sin editar `.env`.
Las lecturas publicadas se comprobaron bloqueando el cálculo de respaldo.

Resultados de noviembre en los contextos reales de las tres vistas:

| Corte | Global | Plantilla operativa | Capacidad |
| --- | ---: | ---: | ---: |
| 25/11 a las 23:00 | 88.57% | 40 personas | 5,360 h |
| 27/11 a las 23:00 | 84.17% | 40 personas | 6,000 h |

El 84.17% se muestra como 84%, igual que el resumen de la captura. Los
contextos por área y recurso tienen datos y no tienen error mensual. No se
aplicaron ceros, cambios de denominador, nuevas reglas de categorías o cierres.

La actualización debe ejecutarse con el mismo corte/configuración que el
servidor web. Un resultado de corte 25 no sustituye uno de corte 27. Esta
reparación deja ambas configuraciones preparadas para la generación actual;
no introduce una política de preparar combinaciones arbitrarias desde el GET.

## Pruebas y alcance

108 pruebas backend dirigidas aprobadas en una corrida: renovación posterior
a cambio de generación, orden de jobs, continuación ante fallos, error claro
tras guardar ROC, lecturas mensuales, cierres, proyecciones y sincronización.
Cuatro E2E aprobados: navegación por las tres vistas de noviembre tras
sincronización simulada en 1450/390, CSP, sin error de página ni desborde,
más filtro por rol de la vista preparada existente. El cálculo mensual queda
bloqueado durante las lecturas del navegador. No se afirma suite completa.

Ruff dirigido, mypy del servicio nuevo con imports silenciosos, Django check
y diff-check. Evidencia local en
`outputs/november-billability-repair-20261130/`: `validation.json` y
`view-contexts.json`. La validación compara fuentes, totales y huellas de
hojas/cierres/correcciones/KPI; la preparación escribe sólo resultados
derivados. Sin modificación de fuentes remotas, `.env`, permisos, cierres
automáticos, push ni despliegue.
