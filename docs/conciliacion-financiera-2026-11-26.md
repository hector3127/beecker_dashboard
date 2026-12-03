# Revisión financiera de Nemak, GPO, PepsiCo y Mas Seguros

Revisión autorizada por Héctor el 26/11/2026, después de la conciliación de
Flor. Periodos inclusivos: 01/01–30/09 y 01/01–31/10/2026. Se usaron los
registros y hojas guardados de esta instalación, con HTTP bloqueado.

## Cambios aplicados

- Las personas de CrossMargen conservan la tarifa del mes y, si falta, la
  última registrada de esa hoja, como confirmó Héctor. Una persona presente
  en esa hoja sin tarifa válida no cae a banda.
- Para quienes no aparecen en CrossMargen, ahora se obtiene la banda del
  **mes trabajado**, con respaldo sólo en meses anteriores del mismo año
  que tengan tarifa positiva. No se usa la banda de noviembre para enero.
  Sin evidencia histórica se conservan las horas como pendientes de tarifa.
- El detalle por registro conserva fecha, banda, mes de origen, tarifa y
  fuente (CrossMargen o Bandas/rol). El agregado muestra las bandas usadas,
  Varios meses cuando corresponde y tarifa promedio ponderada por horas.
- Los IDs legados SP# sin proyecto Clockify con el ID completo quedan
  pendientes de vínculo. No se presume que SP3 sea S3 ni se asigna el total
  del proyecto padre. Un proyecto dedicado con el ID SP# completo conserva
  sus propias horas.
- Claves de costos, snapshot financiero y versión de oportunidades
  renovadas para preparar los resultados con estas reglas. El texto de la
  pantalla deja de presentar una sola banda actual como tarifa de todo el año.

## Resultados enero–octubre, USD

Los valores de Antes corresponden al código local con CrossMargen previo
a esta corrección; no al Excel antiguo de Flor, que usaba otra versión.

| Proyecto | Antes | Después | Comprobación |
| --- | ---: | ---: | --- |
| AER.NEM.003 | 22,085.40 | 22,085.40 | 1,345 h; falta revenue bajo ese ID en DataRevenue. |
| GPO.006, ambas grafías | 7,387.64 | 5,506.87 | 503.25 h; corrección de banda histórica. El costo se cuenta una vez en la consolidación. |
| AER.PIM.020 / PIM.020 | 7,872.62 | 7,872.62 | 772 h; ambos recuperan los mismos registros. El costo se cuenta una vez. |
| RAS.001_SP3 | 25,860.55 | Pendiente | El costo anterior correspondía al padre RAS.001; no a un SP3 identificado. |

En enero–septiembre, GPO.006 pasa de 5,875.38 a 4,501.02. La reducción se
aplica una vez, aunque aparezca el mismo detalle bajo dos nombres.

### GPO y PepsiCo: duplicación comprobada en detalle, sin doble cargo global

- GPO.006_Bolsa de horas y GPO.006_Bolsa Horas comparten 623 de 623 IDs
  de registro en enero–octubre (517 de 517 en enero–septiembre).
- AER.PIM.020 y PIM.020 comparten 192 de 192 IDs en ambos periodos.
- Los importes por ID coinciden entre cada par. El costo consolidado usa
  la unión de IDs, no la suma de renglones de proyectos. No se descontaron
  otra vez 7.4k/7.6k de los totales.
- Se probaron consolidación de costos, rentabilidad mensual y total de
  cuenta con estos nombres de proyecto. No se cambian ingresos ni IDs
  comerciales sólo por compartir registros de horas.

### Mas Seguros: alcance incorrecto del ID legado

Las 2,472 entradas que suman 2,462.96 h están guardadas con proyecto
Clockify RAS.001, ID `6986096d2401ad93ad8011c1`, entre 09/02 y 30/10/2026.
Sus tareas son S1, S2, S4, CR1 o sin tarea. No hay tareas SP3 ni S3.
Azure contiene S1, S2, S4, S5 y CR1; tampoco acredita ese SP3.

El parser financiero sólo reconoce S# y CR#. El matcher general quitaba el
sufijo desconocido SP3 y encontraba el padre; al no haber una partición SP3,
se devolvía todo el padre. Se añadió una validación previa que impide esa
caída para IDs legados SP# sin coincidencia completa.

Las horas originales no se borraron. Permanecen disponibles bajo RAS.001 y
sus bloques identificados, con la deduplicación vigente. DataRevenue trae
2,970 USD bajo RAS.001_SP3 en enero–octubre; se conservan, con costo y margen
pendientes hasta confirmar el vínculo real. No se interpreta el cero del PA
como prueba de costo cero.

Comprobación adicional de la consolidación corregida: las 2,472 entradas
siguen cubiertas exactamente una vez por RAS.001 (1,966), RAS.001_S2 (406)
y RAS.001_S4 (100), con 25,860.55 USD únicos. No quedaron horas huérfanas.
Retirar la atribución incorrecta a SP3 no implica descontar ese costo legítimo
del total de la cuenta por segunda vez.

### Nemak: falta de fuente para reasignar ingresos

DataRevenue guardado no tiene ninguna fila con AER.NEM.003 ni NEM.003.
En enero–octubre sí contiene AER.NEM.001, oportunidad NEM-MX-AER-008:
15,528 USD Invoiced y 33,512 USD Collected. También TYM.NEM.001, oportunidad
NEM-MX-IXB-012-X, con 36,398.15 USD Collected.

Finanzas debe confirmar si el ingreso de aproximadamente 33k señalado en
el PA corresponde a AER.NEM.003 o si existe un cruce de IDs. No se copia ni
se suma otra vez el ingreso de AER.NEM.001. Para corregir la fuente faltan
la fila/identificador de oportunidad, el ID correcto y las fechas e importes
exactos reconocidos por Finanzas.

## Evidencia y límites

- `tmp/financial-reconciliation-before-20261126.json`: lectura del código
  anterior, dos periodos, sin escribir cachés del dashboard.
- `tmp/backups/financial-reconciliation-before-sp-guard-20261126.json`:
  conserva las tareas/proyecto de origen del caso SP3 antes de impedir la caída.
- `tmp/financial-reconciliation-after-20261126.json`: resultados corregidos
  y error explícito de vínculo SP3; sin inventar costo cero.
- `tmp/financial-local-refresh-20261126.json`: preparación de los tres cortes
  locales (anual, enero–septiembre y enero–octubre), con pendientes explícitos.

Se conservaron horas, fechas, tags, Billable y las hojas de origen. No se
publicaron cambios en Sheets/Clockify ni se incorporaron ingresos del PA
aproximados. La diferencia global de 6.3 pp debe medirse con el mismo
universo de servicios, ingresos y costos del PA; no se obtiene sumando costos
repetidos de las filas del detalle.

La preparación local terminó para el corte anual y ambos periodos de
comparación. Los tres conservan siete vínculos pendientes: (No value),
RAAS.ROC.001, RAS.001_SP3, ROC.FECM.001, ROC.MIT.002, TBD y Viáticos.
Los resultados permanecen parciales y visibles. Se verificaron sin cambios
548,375 registros Clockify y 1,984,114,997 segundos en toda la base, además
de los hashes de DataRevenue, Bandas/rol, CrossMargen y Master rates.

Validación dirigida: 82 pruebas backend y cuatro E2E de costos/márgenes
aprobadas, más Ruff, sintaxis JS y check de Django. La suite ampliada de
rendimiento contiene tres fallos de fixtures que consultan DB sin permiso
de pytest; no se modificaron esos fixtures ni se afirma suite completa.
