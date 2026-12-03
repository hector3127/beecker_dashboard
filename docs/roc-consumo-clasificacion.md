# Consumo ROC — acuerdo del 26/11/2026

Héctor autorizó aplicar estas reglas después de revisar las capturas, el
detalle de Diana y la transcripción de Capacidad ROC. Esta autorización
es específica de ROC; no cambia EVA 1 ni los cierres de KPI DM.

## Población y capacidad

- Fuente de horas: base persistida del grupo ROC de Clockify, incluida la
  persona adicional previamente confirmada. No se borran registros originales.
- Se excluyen Comida y residentes. Las horas que el propio equipo ROC dedica
  a otras áreas sí cuentan como consumo de ese equipo.
- Se conservan los recursos, días, jornada y capacidad mensual de
  `RocMonthlyCapacity`, según la tabla confirmada. No se reconstruyen altas y
  bajas ni se resta capacidad a partir de personas observadas en los registros.
- Actualización confirmada por Héctor el 26/11: noviembre de 2026 tiene
  16 recursos, 21 días y 8 h diarias, es decir, 2,688 h mensuales. Los demás
  meses conservan su referencia anterior.
- Para excluir residentes se usan las seis personas identificadas como tales
  en el detalle compartido y las bandas R/Residente del mes en Bandas/rol.
  Una banda posterior válida permite contar a una persona que dejó de ser
  residente; BAJA o un vacío no convierten su residencia anterior en otra banda.
  La coincidencia usa ID Clockify cuando está disponible y nombre normalizado.

## Clasificación exclusiva

Cada registro se cuenta una sola vez. Se suman segundos y se convierten a horas
al terminar, manteniendo la precisión original.

1. Etiquetas internas explícitas: Improvement, No facturables, Vacaciones,
   Pre-Venta, Internos, Sin Asignación y Administrativas. Continuous/Continuos
   Improvement e Internal Improvement se reúnen en Improvement.
2. Los nombres de proyectos internos presentes en el detalle funcionan como
   equivalencias: Administrative Activities, Continuous Improvement Training,
   Onboarding Training, Mandatory Training, Ausencia, Beecker Academy e
   Incidentes de servicios. No se buscan categorías en la descripción libre.
3. Las etiquetas TYM/T&M y Garantía identifican apoyo del equipo ROC a esas
   áreas y prevalecen sobre el servicio del proyecto para ese registro.
   TYM también se reconoce por el prefijo exacto `TYM.` del proyecto, como
   en Facturabilidad. No requiere una etiqueta TYM cuando las etiquetas
   describen la actividad (Monitoreo, Documentación, Hora extra) o están vacías.
   Las categorías internas conservan precedencia.
4. Los demás registros asignados por Servicios a SaaS, AER ROC, ROC o RaaS
   componen Operación ROC. Se usa la relación de proyecto exacta existente,
   sin inferir el servicio por prefijo.
5. Dev es el resto, después de excluir las categorías anteriores.
6. Etiquetas incompatibles o servicios contradictorios quedan en Por revisar,
   conservados en el total y consultables. Nunca se duplican ni se fuerzan a Dev.

Billable sigue siendo una dimensión independiente. La etiqueta No facturables
no se sustituye por todos los registros con Billable desmarcado.

## Servicios y Budget

Servicios sólo identifica a qué servicio pertenece el proyecto. Sus columnas
mensuales no alimentan horas contratadas, Budget, ETC ni FTE requeridos.
Esos valores permanecen pendientes hasta confirmar su fuente autorizada. La
referencia manual antigua no se promueve a presupuesto calculado.

## Presentación y comprobación

- Operativa ROC muestra Operación ROC, Carga operativa y Apoyo a otras áreas;
  cada actividad abre la matriz filtrada y conserva el filtro en el CSV.
- La matriz ROC incluye Actividad ROC; las vistas del equipo general conservan
  sus columnas y reglas. La selección por actividad filtra filas, no altera el
  calendario mensual de referencia.
- Facturabilidad ROC y su auditoría usan la misma exclusión de residentes y
  Comida; la condición Billable conserva su significado.
- Fuente local verificada, corte 25/11/2026: 2,221.941389 h de operación,
  145.178056 h de carga operativa y 649.166667 h de apoyo, total
  3,016.286111 h y 5,620 registros; capacidad mensual 2,520 h. Lectura sin
  escrituras ni sincronización. No representa el corte a una hora específica.

## Evidencia

- Pruebas de servicio: clasificación, precisión, conflictos, cambio de banda
  R a A1, exclusión de residentes sin borrar fuentes, independencia de Billable,
  catálogo sin Budget, filtro/API/CSV y conciliación con facturabilidad.
- Pruebas de navegador: 1450/1000/768/390 px, enlaces al detalle por actividad,
  cambio de filtro, residentes excluidos, CSP y ausencia de desborde global.
- Capturas locales: `tmp/roc-consumption/`. No son una nueva línea base aprobada.

## Auditoría de No facturables solicitada el 26/11/2026

Héctor cuestionó el cero de esta fila. Lectura directa de Clockify del 1 al
25/11, grupo ROC más la persona adicional confirmada, usando la población
del dashboard y excluyendo Comida/residentes: 213 registros con Billable
desmarcado, 241.678056 h. La copia local de la importación 6 tiene 210
registros y 238.261389 h para esa condición. No se sincronizó ni modificó.

La causa del cero es el criterio de la categoría, no la importación del
booleano: `category()` sólo busca el alias literal No facturable(s) en
etiquetas o proyecto. El reporte consultado no trae esa etiqueta. Los registros
con Billable desmarcado ya se distribuyen en Improvement, Administrativas,
Sin Asignación, Pre-Venta, Dev o RaaS. Por tanto ese cero no representa las
horas no facturables reales. La interpretación anterior queda cuestionada;
esta auditoría no autoriza sustituir silenciosamente la regla de distribución.

Se cotejaron 5,612 registros coincidentes entre Clockify y la base: ninguna
diferencia de Billable ni etiquetas; dos duraciones facturables cambiaron.
También hay 17 registros remotos nuevos para las personas conocidas y ocho
IDs locales ausentes del reporte actual. Son diferencias de frescura aparte
del criterio que produce el cero. Evidencia: `tmp/roc-nonbillable-audit-20261126.json`.

Al corregir la presentación hay que distinguir condición Billable de actividad
operativa. Sumar de nuevo todas las horas no facturables junto con sus
categorías internas duplicaría el consumo. Pendiente acordar cómo representarlo.

## Auditoría de todas las categorías (26/11/2026)

Se volvió a consultar Clockify del 1 al 25/11, con persona adicional y la
misma población sin Comida/residentes. Evidencias sin escrituras de fuentes:
`tmp/roc-live-records-20261126.json` y `tmp/roc-categories-audit-20261126.json`.
El histórico contrastado corresponde a la importación local 6, enero–25/11.

| Categoría | Resultado |
| --- | --- |
| Vacaciones | Noviembre: cero registros de Vacaciones/Ausencia. En el histórico, ambos proyectos sí se reconocen. Las menciones de vacaciones en descripciones son solicitudes o trabajo sobre comprobantes del cliente; no acreditan vacaciones de la persona. |
| Improvement | Noviembre: 71.344722 h, Onboarding Training 65.666667 y Mandatory Training 5.678056. No hay registros estructurados con nombre Continuous/Internal Improvement en ese mes; los aliases están unidos. Continuous Improvement Training sí se reconoce en meses anteriores. |
| No facturables | Cero por etiqueta literal, frente a 241.678056 h con Billable desmarcado. Error de interpretación documentado arriba; no sumar de nuevo sobre la distribución de actividades. |
| Pre-Venta | 1.5 h de Pre-Ventas, correctamente reconocidas por nombre del proyecto. |
| Sin Asignación | Reporte actual: 41.034722 h = Incidentes de servicios 26.868056 + Sin asignación 14.166667. El alias Incidentes → Sin Asignación consta en el texto compartido por el usuario. La base anterior conserva 37.868056 h por diferencia de frescura. |
| Administrativas | 34.465278 h = Administrative Activities 32.465278 + 2 h etiquetadas Administrativo en AER.MCC.005/ROC.MCC.001. |
| Internos | Cero en noviembre: sin Internos/Beecker Academy. Innovación y Desarrollo 33 h y SAAS.INTERNAL_COORDINATION 8.75 h caen en Dev residual. Sus nombres no bastan para decidir si son Internos, operación SaaS o apoyo a otra área; requiere definición. |
| TYM | 265.5 h de TYM.EST.002, reconocidas por prefijo; etiquetas de actividad no impiden el match. |
| Garantía | Noviembre: cero, sin evidencia estructurada ni descripciones de garantía. Fallo histórico: de 130.333333 h del proyecto Garantía, sólo 6 h entran por etiqueta; 124.333333 h se envían a Dev por no reconocer el nombre del proyecto. |
| Feriados | 27 h van a Dev: No Laborable / Feriado 19 h y AER.CFC.003 con etiqueta Festivo 8 h. Necesitan tratamiento explícito; no se equiparan automáticamente a vacaciones. |

Operación sigue la relación de Servicios: SaaS 289.15 h, AER ROC 71 h,
ROC 1,198.333333 h y RaaS 671.791389 h en el reporte actual. Dev es residual
(383.666667 h), no evidencia por sí mismo de desarrollo: puede contener horas
sin otra coincidencia, incluidos los feriados anteriores. No se modificaron
clasificación, fórmulas, capacidad ni registros durante la revisión.

## Análisis anual antes de implementar — indicación del usuario

Héctor aclaró que primero requiere el análisis de proyectos/tareas/etiquetas
de todos los meses. Se retiraron los cambios adelantados de Garantía/Feriados
y sus pruebas, restaurando las categorías anteriores. No se reemplazó la base
ROC ni se guardaron nuevas clasificaciones. El borrador temporal de cálculo
quedó identificado como retirado. La revisión de caché se invalidó para no
conservar respuestas del borrador.

Confirmación de Héctor: **Innovación y Desarrollo corresponde a Continuos
Improvement**. Esto se conserva como definición para la propuesta; todavía
no se aplicó al dashboard. SAAS.INTERNAL_COORDINATION sigue por definir.

Lectura directa del grupo ROC más la persona adicional confirmada, del
01/01/2026 al 25/11/2026: 81,933 IDs únicos descargados, 8,528 excluidos por
Comida/residencia y 73,405 aceptados. Cero personas/meses desconocidos frente
a la población del histórico. Se revisaron 104 proyectos y 53 etiquetas.
Evidencias: `tmp/roc-year-analysis-20261126/{records,analysis,summary}.json`.
Diciembre aún no tiene corte; no representa un cero de consumo.

Las categorías solicitadas no son equivalentes a las etiquetas de Clockify:
no existen etiquetas literales No facturables, Internal Improvement,
Vacaciones, TYM o Dev en la descarga anual. Sólo Garantía y Administrativo
aparecen como señales literales de esas categorías. Se necesitan las
identidades de proyecto y, en algunos casos, tarea/cliente/Billable.

| Proyecto o fuente real | Horas enero–25/11 | Evidencia |
| --- | ---: | --- |
| Vacaciones + Ausencia | 950.55 | Stopper, Permiso y Festivo; tareas vacías. |
| Continuous Improvement Training | 593.04 | Capacitación, Curso y otras etiquetas; también tareas Curso/Taller/Webinar. |
| Onboarding Training | 194.58 | Capacitación, Curso, Knowledge Transfer y otras; tareas vacías. |
| Mandatory Training | 385.61 | Capacitación y Knowledge Transfer. |
| Innovación y Desarrollo | 659.84 | Desarrollo/Gestión de equipos; tareas Bee/Genesis - Desarrollo. Confirmado como Continuous Improvement por Héctor. |
| Administrative Activities | 796.97 | Muchas etiquetas compartidas, incluida Desarrollo: no usar esa etiqueta sola para enviar horas a Dev. Otras 2 h llevan Administrativo en proyectos de clientes. |
| Sin asignación | 624.83 | Stopper, Documentación y Seguimiento. |
| Incidentes de servicios | 211.42 | Principalmente Stopper; referencia compartida los ubica en Sin Asignación. |
| Pre-Ventas | 64.75 | Varias etiquetas o vacías; 30.75 h tienen Billable activado. |
| Garantía | 130.33 | Predominan Ajustes/Monitoreo/Atención a cliente; sólo 6 h del propio proyecto llevan la etiqueta Garantía. Otras 9.5 h de otros proyectos sí llevan esa etiqueta. |
| No Laborable / Feriado | 457.25 | Stopper/Festivo. Además hay 8 h con Festivo en Ausencia y 8 h en AER.CFC.003. |
| SAAS.INTERNAL_COORDINATION | 16.00 | Septiembre 2 h, octubre 5.25, noviembre 8.75. Cliente guardado Beecker, reuniones de producto, Billable activado. Propuesta sustentada: coordinación interna; no aplicada. |

No hay registros elegibles cuyo proyecto se llame Internal Improvement o
Beecker Academy/Internos. La ausencia de ese nombre no significa que falten
horas de mejora: Innovación y Desarrollo tiene otra identidad y 659.84 h.

| Mes | Vacaciones/Ausencia por proyecto | Capacitaciones + Innovación por proyecto | Billable desmarcado, dimensión independiente |
| --- | ---: | ---: | ---: |
| Enero | 31.50 | 186.36 | 719.43 |
| Febrero | 6.02 | 98.28 | 531.11 |
| Marzo | 65.50 | 130.54 | 365.82 |
| Abril | 168.00 | 209.72 | 671.79 |
| Mayo | 151.00 | 271.71 | 657.42 |
| Junio | 135.45 | 127.85 | 443.76 |
| Julio | 65.00 | 321.50 | 536.10 |
| Agosto | 72.08 | 254.86 | 458.07 |
| Septiembre | 209.00 | 98.90 | 421.61 |
| Octubre | 47.00 | 28.99 | 158.78 |
| Noviembre al 25 | 0.00 | 104.34 | 241.68 |
| Diciembre | Sin corte | Sin corte | Sin corte |

Los cuatro proyectos de capacitación/mejora/Innovación suman 1,833.065 h;
esto es evidencia agrupada para revisar la propuesta, no una modificación
de categorías. Billable desmarcado suma 5,205.57 h y se cruza con esas
actividades: no debe sumarse otra vez como si fuera un grupo disjunto.
También hay actividades internas con Billable activado (Onboarding,
Administrativas, Innovación, Pre-Ventas y coordinación interna).

Etiquetas reutilizadas que impiden una clasificación global por texto:
Stopper aparece en Vacaciones/Ausencia/Feriado/Sin asignación/Incidentes;
Gestión de equipos, en 60 proyectos internos y de clientes; Desarrollo, en
Innovación, Administrativas y proyectos de clientes; Capacitación también
aparece fuera de los proyectos internos de formación. Los matches propuestos
deben conservar la identidad y el contexto, sin buscar palabras sueltas en
descripciones de trabajo como «comprobantes de vacaciones».

## Aplicación del desglose GSE — 26/11/2026

Héctor pidió continuar con la división por categorías del archivo
`[Interno] GSE_ROC_01 (2).xlsx`, dejando la corrección de los registros a sus
responsables. Se aplica a todos los meses guardados de 2026, sin reemplazar
horas de Clockify por las cifras del Excel.

- El detalle del archivo (`03.26Detalle Recursos`, D/E/F) obtiene Operaciones
  y Tipo de Proyecto por el ID de `04.Catalogo`. El dashboard ya sincroniza
  ese catálogo como `CatalagoProyectos`; ahora lo lee para clasificar ROC.
  La hoja Servicios sigue asignando servicios, sin aportar presupuesto.
- No facturables usa **Tipo de Proyecto** del catálogo para proyectos sin
  actividad interna propia. No equivale a Billable desmarcado. Por ejemplo,
  ROC.NYB.001 conserva Internos aunque su tipo sea No Facturables. El booleano
  original queda intacto y sigue disponible en el detalle y facturabilidad.
- Innovación y Desarrollo se reúne en Improvement por indicación explícita
  de Héctor, que prevalece sobre Internos en el archivo. También se mantienen
  Continuous/Continuos/Internal Improvement y los proyectos de formación.
- No Laborable / Feriado y Quality Assurance corresponden a Administrativas
  en el catálogo. Incapacidad corresponde a Vacaciones; Commercial Activities
  a Pre-Venta; Internal Tools and Support a Sin Asignación. No se clasifica
  por palabras de la descripción ni por etiquetas genéricas como Stopper.
- Garantía también se reconoce como nombre de proyecto; no exige la etiqueta
  Garantía en cada registro. TYM conserva etiqueta/prefijo. Los demás servicios
  y el Dev residual conservan su regla. SAAS.INTERNAL_COORDINATION no recibe
  una equivalencia interna inventada: sigue su servicio si lo tiene y el resto
  residual si no existe otra clasificación estructurada.
- Coincidencia de ID completa, conservando puntos y sufijos. Filas duplicadas
  equivalentes no duplican horas. Clasificaciones contradictorias o categorías
  de catálogo sin equivalencia quedan consultables en Por revisar.
- Resumen, matriz instalada, filtro de actividad y CSV comparten la misma
  lectura. Actualizar el catálogo permite reclasificar horas ya guardadas sin
  reimportarlas ni editar proyectos/tags en Clockify.

Capacidad: el nuevo archivo confirma enero en 2,560 h (15 × 22 × 8 − 80 de
ajuste explícito en `01.Resumen!Q8`) y mayo en 2,688 h (16 × 21 × 8,
`01.Resumen!U6:U8`). Migración 0007 actualiza únicamente las referencias
anteriores de esos meses. Noviembre conserva la confirmación posterior de
Héctor: 16 × 21 × 8 = 2,688 h, aunque el archivo muestre 15 recursos.

Conciliación local de enero a noviembre: consumo, segundos, registros y
Billable originales sin cambios; suma de grupos y categorías igual al total
en los once meses. Diciembre permanece sin consumo disponible. Noviembre
al corte guardado del 25/11: Improvement 104.344722 h, No facturables
13.916667 h, Internos 8.416667 h, Administrativas 53.465278 h, TYM 265.5 h;
total ROC 3,016.286111 h. El cero de Vacaciones en noviembre se conserva.

Respaldo previo: `tmp/backups/roc-before-reference-categories-20261126.json`.
Evidencia por mes: `tmp/roc-reference-verification-20261126.json`. Se guardan
las equivalencias derivadas, no se modifican registros originales ni KPI DM.
