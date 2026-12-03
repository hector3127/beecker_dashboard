# Pendientes de DataRevenue para la conciliación con Florencia

Fecha de revisión: 27/11/2026.

Este documento reúne lo que se debe agregar, corregir y confirmar en
DataRevenue. Los ingresos existentes deben corregirse en su misma fila para
conservarlos una sola vez. Los importes están expresados en USD.

## 1. Agregar Nemak: AER.NEM.003

Florencia confirmó que la oportunidad NEM-MX-AER-009 se cerró ganada el
31/12/2025 por $57,017.72 a doce meses. En HubSpot se vendió como Specialized
Service, pero Operaciones decidió administrarla como AER / RPA Cells.

La copia local revisada de DataRevenue no contiene la oportunidad ni el
proyecto. Estos son los datos para incorporarla:

| Columna de DataRevenue | Qué colocar |
| --- | --- |
| Status | Estado real de cada mensualidad según Finanzas: facturada, cobrada, etc. Falta confirmarlo usando los valores admitidos por la hoja. |
| Cliente | Nemak |
| Nombre de la oportunidad | NEM-MX-AER-009 |
| Service Type | RPA Cells, como clasificación operativa confirmada por Florencia. Conservar como referencia la clasificación comercial original Specialized Service. |
| Project ID | AER.NEM.003 |
| Horas vendidas | Horas comerciales confirmadas. No usar automáticamente las 2,286 horas del presupuesto operativo. |
| Fecha Revenue Ajustado | Fecha de reconocimiento de cada mensualidad según el calendario del PA. |
| USD Global Adj | $4,751.48 por mensualidad, con ajuste final de centavos para respetar el total contractual de $57,017.72. |
| Gross Margin Comercial | Margen vendido de la oportunidad en HubSpot. Falta obtenerlo. |

Registrar una mensualidad por fila. No agregar además otra fila por los
$57,017.72 completos porque duplicaría el ingreso.

Doce mensualidades redondeadas de $4,751.48 suman $57,017.76. Finanzas debe
confirmar dónde aplicar el ajuste de $0.04.

### Información que falta confirmar

- Los doce meses exactos de reconocimiento del ingreso.
- El estado de cada mensualidad.
- Las horas comerciales vendidas.
- El margen comercial original.

El inventario operativo sitúa el inicio en 01/04/2026 y el fin en 01/04/2027.
La fecha de cierre comercial de 31/12/2025 no determina por sí sola el primer
mes de reconocimiento. No elegir enero o abril sin confirmar el calendario
con Florencia.

## 2. Corregir Mas Seguros: RAS.001_SP3

La venta ya existe. Buscarla por la oportunidad MAS-MX-RAAS-001.003_CR:

| Campo | Valor actual |
| --- | --- |
| Cliente | MAS Seguros |
| Nombre de la oportunidad | MAS-MX-RAAS-001.003_CR |
| Service Type | RaaS |
| Project ID | RAS.001_SP3 |
| Horas vendidas | 90 |
| Fecha Revenue Ajustado | 18/08/2026 |
| USD Global Adj | $2,970.00 |
| Status | Collected |
| Gross Margin Comercial | 62.78% |

Sustituir RAS.001_SP3 por el proyecto o bloque real que cubre esa venta.
Florencia debe confirmar cuál es. El nombre .003_CR no basta para asignarlo
automáticamente a CR1.

Conservar el ingreso, la fecha y los demás datos confirmados. No agregar
nuevamente los $2,970 ni crear un proyecto SP3.

### Estado de los costos

El código actual bloquea que SP3 herede todas las horas del padre RAS.001.
Las particiones reales de enero–octubre suman 2,462.96 horas una sola vez:

| Proyecto | Horas | Costo USD |
| --- | ---: | ---: |
| RAS.001, incluyendo S1, CR1 y general | 1,934.30 | 20,480.26 |
| RAS.001_S2 | 420.91 | 4,059.20 |
| RAS.001_S4 | 107.75 | 1,321.08 |
| RAS.001_SP3 | No se incorpora | No se incorpora |

No descontar otra vez los $27,035 del extracto anterior. El duplicado ya no
se incorpora en el cálculo actual.

La cuenta también incluye estos costos de enero–octubre, cuyo alcance en el
PA debe confirmarse:

| Concepto | Horas | Costo USD |
| --- | ---: | ---: |
| RAAS.RAS.001 | 920.45 | 10,990.06 |
| RAS.000, inversión | 335.13 | 3,071.84 |

El costo agregado de Mas Seguros es $39,922.45 en enero–octubre, calculado
antes del redondeo individual de proyectos. RAAS.RAS.001 es un proyecto
distinto en el catálogo local. No asumir que es otro alias de RAS.001.

## 3. Resolver Posadas: clasificación y vínculo

Estas oportunidades aparecen actualmente como RPA Bots y necesitan
confirmación:

| Oportunidad | Project ID actual | Qué revisar |
| --- | --- | --- |
| GPO-MX-SaaS-Isa-001.02 | GPO.006_CR | Confirmar si pertenece a SaaS. |
| GPO-MX-SaaS-Isa-001.04 | GPO.006_CR | Confirmar si pertenece a SaaS. |
| GPO-MX-CR-010 | GPO.006_Bolsa de horas / GPO.006_Bolsa Horas | Confirmar servicio y proyecto o tareas que cubren la bolsa. |

Si pertenecen a SaaS, corregir esa clasificación en las filas correspondientes.
No reclasificar todo GPO.006 porque Florencia también identifica ingresos de
RPA Bots desde octubre.

Las bolsas sin vínculo propio ya no heredan automáticamente todas las horas
del padre. Todavía se necesita identificar el alcance real de cada venta.

## 4. Completar los demás vínculos pendientes

Todos estos ingresos ya están en DataRevenue. Falta identificar su destino
correcto. No agregar otra vez sus importes.

| Cliente | Oportunidad | Project ID actual | Corrección necesaria |
| --- | --- | --- | --- |
| Aramark | ARA-CHL-RAAS-009 | TBD | ID real del proyecto. |
| Aramark | ARA-CH-T&M-004 | RAAS.ROC.001 | ID real en Clockify y servicio correcto. |
| MITec | MIT-MX-RAAS-001-X | ROC.MIT.002 | ID que corresponde a sus horas. |
| Femsa Salud Ecuador | FEM-CH-TYM-001 | ROC.FECM.001 | Vínculo real con Clockify. |
| PepsiCo | PEP-MX-AER-168 (Viáticos) | Viáticos | Confirmar tratamiento de reembolso y proyecto asociado. |
| Heineken | HEI-MX-AER-107.2 | (No value) | ID real del proyecto. |
| Heineken | HEI-MX-AER-107.7 | (No value) | ID real del proyecto. |
| Grupo Posadas | GPO-MX-AMS-001 | (No value) | ID real y servicio correcto. |
| Grupo Posadas | GPO-MX-AMS-002 | (No value) | ID real y servicio correcto. |
| Estafeta | EST-MX-AMS-009 | (No value) | ID real del proyecto. |

Los registros de noviembre y diciembre deben conservar sus fechas. No
moverlos a septiembre para cuadrar ese corte.

## 5. Pendientes fuera de DataRevenue

- Mas Seguros: confirmar si el PA incluye RAAS.RAS.001 y la inversión RAS.000.
- Atlas, Arca, Sigma y MITec: comparar horas y tarifas mensuales del PA con el
  dashboard usando los mismos proyectos y periodos.
- Proyectos compartidos entre varias oportunidades: confirmar cómo se
  distribuye su costo cuando coinciden en el mismo mes. Compartir un Project
  ID no demuestra por sí solo que el ingreso esté duplicado.

Estos puntos no se resuelven agregando ingresos ni modificando tarifas para
forzar una coincidencia de margen.

## 6. Datos que se deben pedir a Florencia

1. Calendario de reconocimiento de NEM-MX-AER-009: mes, importe y estado de
   cada mensualidad, además de horas vendidas y margen comercial.
2. Proyecto o bloque real correspondiente a MAS-MX-RAAS-001.003_CR.
3. Clasificación y alcance contractual de las oportunidades de Posadas.
4. IDs reales de las oportunidades con TBD, (No value) u otros vínculos
   pendientes de la tabla anterior.
5. Confirmación del alcance de RAAS.RAS.001 y RAS.000 en el PA.
6. Detalle comparable de horas y tarifas por mes para Atlas, Arca, Sigma y
   MITec.

## 7. Después de corregir la hoja

1. Sincronizar DataRevenue a la base local.
2. Preparar nuevamente los cortes enero–septiembre y enero–octubre de 2026.
3. Verificar que cada ingreso se incorpore una sola vez y que los costos
   mantengan sus vínculos y la deduplicación por registro de Clockify.
4. Comparar Cliente, Revenue, Costo, Gross Profit y Gross Margin contra el PA
   con el mismo alcance de servicios, periodos e inversiones.
5. Exportar el reporte actualizado y enumerar cualquier diferencia restante.

La incorporación nueva confirmada es Nemak. Los demás casos requieren
corregir vínculos, clasificaciones o alcance. Completar estos datos permite
medir la diferencia restante; no garantiza por sí solo que todos los márgenes
coincidan.

## Fuentes y estado de esta revisión

- Aclaraciones de Florencia compartidas por Héctor en este chat.
- Columnas y registros de la copia local de DataRevenue revisada el 27/11/2026.
- Inventario local MPB/Proyectos para las fechas operativas de AER.NEM.003.
- Revisión local de costos del 27/11/2026, documentada en
  [Revisión de Florencia](revision-florencia-2026-11-27.md).

Este documento no modifica DataRevenue, Clockify ni las reglas del dashboard.
