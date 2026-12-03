# Revisión tras la aclaración de Florencia

Estado posterior: el [seguimiento del 30/11](seguimiento-excepciones-financieras-20261130.md)
registra las excepciones en código, responsables por validar, pendientes de
origen y evidencia de la sincronización. El reporte del 30/11 reemplaza al
del 27/11 para consultar las cifras actuales; esta revisión conserva su fecha
y sus resultados históricos.

## Actualización aplicada después de sincronizar DataRevenue

Héctor autorizó aplicar las aclaraciones y generar nuevamente el reporte.
DataRevenue se leyó directamente y la copia local válida quedó sincronizada
el 27/11/2026 a las 16:52:24 de México. No se escribieron cambios a Google
Sheets, HubSpot ni Clockify. El análisis anterior se conserva más abajo como
registro histórico, no como estado actual.

- **Nemak:** ya existen las doce mensualidades de NEM-MX-AER-009 bajo
  AER.NEM.003, abril 2026–marzo 2027. El origen conserva Specialized Service;
  el modelo aplica exclusivamente a esa oportunidad/proyecto la clasificación
  operativa RPA Cells. Mantiene margen comercial 58.66% y los importes fuente.
  La fuente trae 4,751 USD todos los meses: 28,506 Ene–Sep y 33,257 Ene–Oct,
  7 USD más que el calendario PA redondeado comunicado en ambos cortes.
  Informa 168 horas por fila; confirmar en HubSpot su significado antes de
  tratarlo como presupuesto mensual o total. No se utiliza para el costo real.
- **Mas Seguros:** la venta MAS-MX-RAAS-001.003_CR conserva 2,970 USD y ahora
  viene bajo RAS.001. No quedan filas SP3 en la fuente. Padre/S2/S4 conservan
  2,462.96 horas únicas Ene–Oct, con 25,860.55 USD calculados antes de redondear
  cada partición. El costo de cuenta incluye además RAAS.RAS.001 y RAS.000;
  no se vuelve a descontar el supuesto duplicado de 27,035 USD.
- **Posadas:** GPO.006 y derivados son SaaS; quedan excluidos tanto de revenue
  como de costos agregados por inventario. GPO.007 es RPA Bots. La regla queda
  fija para sobrevivir sincronizaciones mientras termina el cambio en HubSpot.
  Sus dos oportunidades de octubre con importe igual se conservan: tienen
  IDs comerciales distintos; la igualdad no acredita duplicación.
- **Viáticos:** la fila de PepsiCo por 5,069.44 USD de agosto sigue en origen;
  queda fuera de Márgenes operativos conforme a la aclaración. Pendiente que
  Florencia la retire de la fórmula, como informó.
- **Confirmed:** ya estaba incluido en Márgenes; no se cambian indiscriminadamente
  los criterios de facturado/cobrado de otras pantallas.

Resultados publicados y verificados contra `load_margins`, en USD:

| Corte | Cliente | Revenue | Costo | Gross Margin |
| --- | --- | ---: | ---: | ---: |
| Ene–Sep | Nemak | 108,768.15 | 42,091.60 | 61.30% |
| Ene–Oct | Nemak | 118,695.15 | 46,973.91 | 60.42% |
| Ene–Sep | MAS Seguros | 33,768.00 | 37,356.78 | −10.63% |
| Ene–Oct | MAS Seguros | 46,152.00 | 39,922.45 | 13.50% |
| Ene–Sep | Grupo Posadas | 1,750.00 | 6,868.06 | −292.46% |
| Ene–Oct | Grupo Posadas | 30,339.04 | 7,079.62 | 76.66% parcial |

Reporte: `outputs/finanzas-datarevenue-20261127/finanzas-actualizadas-ene-sep-ene-oct-2026.xlsx`.
Contiene ambos cortes por cliente, detalle de proyectos, origen de ingresos,
horas/tarifas AER.SBM.003, escenarios sin inversión y sin inversión/DM, y pendientes.
Los escenarios no cambian el dashboard. El alcance vigente incluye Support Desk
además de RPA Cells/RaaS/RPA Bots; no se presenta como una conciliación cerrada
del PA limitado a tres servicios. DM se identifica con los tres roles actuales
de Bandas/rol; no se inventa un histórico de roles.

Persisten vínculos de costo de RAAS.ROC.001, ROC.FECM.001 y ROC.MIT.002:
son IDs comerciales válidos pero no hay coincidencia exacta en el catálogo
Clockify local ni una hoja de vínculos guardada. TBD y (No value) conservan su
revenue con costo pendiente del alta operativa. No se asignan horas por similitud.
Queda conciliar con el PA la base de costo, inversiones/DM y los IDs de costo
sin revenue señalados por cuenta; no se promete una diferencia menor a 2 pp.

Validación: 62 pruebas backend dirigidas y 22 E2E de Márgenes aprobadas,
Ruff/Django check/sintaxis/diff-check aprobados; fórmulas y vistas del Excel
revisadas. Los dos cortes coinciden cuenta por cuenta con el servicio de pantalla,
incluidas marcas de parcial. Recalculado también el corte anual. Se conservan
548,759 registros Clockify y 1,985,612,992 segundos, sin alteraciones. Sin push
ni despliegue. Evidencia en `outputs/finanzas-datarevenue-20261127/validacion*.json`
y `tmp/financial-post-source-final-refresh-20261127.log`.

## Análisis previo a la actualización

Revisión del código y fuentes locales del 27/11/2026. No se cambian reglas
financieras ni se incorporan importes nuevos en esta revisión. Se recalculan
costos por proyecto desde los registros guardados, con HTTP bloqueado y SQLite
en modo de sólo lectura. Las cachés de costos derivados pueden renovarse; no
se publica un nuevo reporte financiero consolidado.

## Nemak

Florencia identifica NEM-MX-AER-009 como la oportunidad de AER.NEM.003:
57,017.72 USD / 12 meses; importe mensual comunicado de 4,751.48 USD. Confirma
que el servicio comercial es Specialized Service y el alcance operativo AER.

- La copia local de DataRevenue no contiene ni NEM-MX-AER-009 ni AER.NEM.003.
  Cambiar sólo la exclusión de Specialized Service no incorporaría la fila.
- Falta importar la oportunidad y su calendario de revenue de la fuente
  aprobada. Registrar la excepción por oportunidad/proyecto, preservando tanto
  la clasificación comercial como la operativa; no incluir todos los servicios
  especializados en Operaciones.
- MPB/Proyectos sitúan el inicio operativo en 01/04/2026 y el fin en 01/04/2027.
  Se necesita confirmar el primer mes de reconocimiento; el cierre comercial
  del 31/12/2025 no determina por sí mismo el periodo de ingresos.
- Costo recalculado de AER.NEM.003: enero–septiembre 19,469.88 USD / 1,169 h;
  enero–octubre 22,085.40 USD / 1,345 h. Se conserva mientras se vincula revenue.

## Mas Seguros

El código actual ya rechaza SP3 sin proyecto propio en Clockify; no hereda el
padre. La aclaración de Florencia confirma que no hay que buscar un SP3 nuevo.

Costos recalculados enero–octubre:

| ID | Horas | Costo USD |
| --- | ---: | ---: |
| RAS.001 (S1, CR1 y general) | 1,934.30 | 20,480.26 |
| RAS.001_S2 | 420.91 | 4,059.20 |
| RAS.001_S4 | 107.75 | 1,321.08 |
| RAS.001_SP3 | No se incorpora | No se incorpora |

Las tres particiones reales suman 2,462.96 h, una vez. El catálogo local de
RAS.001 contiene tareas S1, S2, CR1 y S4; ninguna S3/SP3.

Pendientes:

- Sustituir el aviso de vínculo inexistente por el tratamiento de ID comercial
  duplicado/alias confirmado, sin crear un costo independiente ni declarar
  costo operativo cero de un proyecto supuesto.
- DataRevenue conserva 2,970 USD, Collected el 18/08/2026, oportunidad
  MAS-MX-RAAS-001.003_CR, bajo RAS.001_SP3. Confirmar el vínculo correcto de esa
  venta, conservando su ingreso una sola vez.
- El catálogo también contiene RAAS.RAS.001, con 920.45 h / 10,990.06 USD en
  enero–octubre, y la cuenta incluye inversión RAS.000, 335.13 h / 3,071.84 USD.
  Confirmar si ambos están en el alcance del PA. No corresponden al SP3 bloqueado.
- Costo de cuenta recalculado con IDs de registro únicos: 37,356.78 USD en
  enero–septiembre y 39,922.45 USD en enero–octubre. Los totales se obtienen antes
  del redondeo individual de proyectos.

## Otros pendientes que la aclaración no cierra

- Posadas: alcance comercial de las bolsas, clasificación SaaS/RPA Bots y vínculo.
- Atlas, Sigma, MITec y Arca: conciliar horas, tarifa histórica y alcance con el PA.
- Generar otro reporte consolidado sólo después de integrar las decisiones y
  preparar de nuevo los mismos cortes; no descontar 27,035 USD a la versión actual.

## Evidencia

- `tmp/costs-florencia-current-20261127.json`: resultados por periodo/proyecto.
- `tmp/costs-florencia-current-20261127.log`: desglose de tareas y consultas locales.
- `tmp/review-florencia-20261127.log`: fuentes y reporte anterior contrastados.
- 18 pruebas de tarifas históricas/deduplicación financiera aprobadas, incluidas
  las que impiden a SP3 heredar el padre. No se afirma suite completa.
