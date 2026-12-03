# Seguimiento de excepciones financieras y actualización de DataRevenue

Actualizado: 30/11/2026. Horarios de Ciudad de México.

La actualización de DataRevenue está verificada: las 4,578 filas que Google
entregó a las 12:17 coinciden exactamente con la base local, sincronizada a
las 11:59. El nuevo reporte coincide con las 38 cuentas de enero–septiembre
y las 39 de enero–octubre del dashboard. La causa del desfase observado antes
de actualizar no quedó determinada; no se registra como un bug de importación
corregido.

Existen cinco excepciones particulares de clasificación, equivalencia y
exclusión escritas directamente en el código financiero. No contienen ingresos,
horas ni tarifas inventados, pero sí afectan qué ingresos y costos entran al
resultado. Su definición debe quedar validada por negocio y su implementación
sigue siendo responsabilidad técnica mientras permanezcan en código.

## Registro de excepciones

Las responsabilidades siguientes identifican la función que debe resolver o
validar cada asunto. La aceptación y los responsables nominales quedan por
confirmar; este registro no constituye una asignación acordada de tareas.

| ID | Regla aplicada actualmente | Efecto | Validación de negocio | Pendiente para cerrar |
| --- | --- | --- | --- | --- |
| EF-01 | `AER.NEM.003` con oportunidad `NEM-MX-AER-009`, o sin oportunidad informada, se trata como **RPA Cells**. | Incluye en Operaciones una venta cuyo servicio comercial de origen es Specialized Service. Conserva los importes fuente. | Finanzas y Operaciones. Aclaración de Florencia recogida en la revisión del 27/11. | Registrar por separado servicio comercial y operativo, aprobación y vigencia. No modificar el servicio comercial únicamente para eliminar la excepción. |
| EF-02 | `GPO.006` y sus derivados se tratan como **SaaS**. | Excluye sus ingresos y costos del margen operativo. | Finanzas y Operaciones. Criterio de Posadas comunicado por Florencia. | Completar la clasificación persistente en la fuente. El 30/11 DataRevenue todavía informa RPA Bots para esos registros. |
| EF-03 | `GPO.007` y sus derivados se tratan como **RPA Bots**. | Conserva ese proyecto dentro de Operaciones, separado de GPO.006. | Finanzas y Operaciones. Mismo criterio de Posadas. | Incorporar la clasificación y su vigencia al registro de configuración. Retirar el código sólo después de comprobar la paridad. |
| EF-04 | La identidad de costo `ROC.AMK.004` se consulta mediante `ROC.AMK.001`, incluidos los sufijos separados por punto. | Usa la identidad histórica de Clockify sin reemplazar el ID comercial de la venta. | Operaciones. La documentación del 19/11 registra confirmación de Héctor. | Guardar el vínculo explícito con IDs reales de Clockify, referencia de la confirmación y vigencia. Validar que no se dupliquen registros al consolidar. |
| EF-05 | Todo ID de proyecto que, normalizado, sea `Viáticos` se excluye del margen operativo. | Excluye el reembolso. El código no limita esta condición a un cliente. | Finanzas. El caso comunicado es el de PepsiCo. | Retirar la fila de la fórmula como se indicó y confirmar si la exclusión debe ser global o sólo para ese concepto/cliente. Registrar ese alcance antes de sustituir la regla. |

EF-01, EF-02, EF-03 y EF-05 están en
[financial_service_classification.py](../apps/portal/services/financial_service_classification.py).
EF-04 está en [financial_identity.py](../apps/portal/services/financial_identity.py).
La inclusión y exclusión financiera se aplica desde
[opportunity_profitability.py](../apps/portal/services/opportunity_profitability.py).

Ninguna de estas cinco reglas contiene fecha de inicio o fin en su condición.
La vigencia debe documentarse antes de trasladarlas a configuración para no
atribuirles retroactividad por suposición. Este registro cubre estas excepciones
financieras; no es un inventario completo de parámetros de todas las áreas.

## Pendientes y responsabilidades

| ID | Pendiente comprobado | Responsabilidad de resolución | Estado al 30/11 |
| --- | --- | --- | --- |
| PF-01 | Persistir la clasificación de Posadas en la fuente que alimenta DataRevenue. | Finanzas y responsable de HubSpot; Operaciones valida el alcance. | Abierto. El modelo aplica EF-02 y EF-03. No se comprobó directamente el estado de HubSpot. |
| PF-02 | Retirar `PEP-MX-AER-168 (Viáticos)` de la fórmula de origen. | Finanzas. Florencia indicó que lo retiraría. | Abierto: todavía llegan 5,069.44 USD de agosto. El dashboard los excluye. |
| PF-03 | Confirmar los movimientos de ingresos de Oxxo, Heineken y Posadas respecto al reporte del viernes. | Finanzas. | Por validar. En Ene–Oct: Oxxo −39,258.82 USD, Heineken −20,763.29 USD y Posadas −9,794.52 USD. Ya no aparece `GPO-MX-IXB-011`; no se supone que su retiro sea un error ni una deduplicación confirmada. |
| PF-04 | Acordar la comparación con el PA: costo real de nómina o tarifa estándar, servicios incluidos, inversión .000 y Delivery Managers. | Finanzas y Operaciones. El equipo técnico documenta y aplica el criterio acordado. | Abierto. El dashboard conserva su base actual; no se fuerza una coincidencia con el PA. |
| PF-05 | Confirmar si las 168 horas de cada mensualidad de `NEM-MX-AER-009` son mensuales o repetición del presupuesto total. | Responsable comercial de HubSpot y Operaciones, con validación de Finanzas si afectan la venta. | Abierto. No bloquea los ingresos incorporados ni el costo real de Clockify. |
| PT-01 | Vincular `RAAS.ROC.001`, `ROC.FECM.001` y `ROC.MIT.002` con sus proyectos reales de Clockify. | Operaciones identifica los proyectos; el equipo técnico registra y verifica el vínculo. | Abierto. Son IDs comerciales válidos. No se pide a Finanzas sustituirlos por aproximaciones. `Clockify_Vinculos` no existe en la hoja consultada. |
| PT-02 | Completar el ID operativo de ventas con `TBD` o `(No value)`. | Operaciones y responsable comercial; el equipo técnico verifica el enlace posterior. | Abierto. Los ingresos se conservan y el costo permanece pendiente o parcial. |
| PT-03 | Trasladar EF-01 a EF-05 a configuración auditable. | Equipo técnico implementa; Finanzas y Operaciones validan las reglas y su vigencia. | Propuesto, no implementado en esta revisión. No se retiraron ni cambiaron reglas de negocio. |
| PT-04 | Conservar un resultado por ejecución de Sheets con origen, hora, filas/huella y resultado de preparación. | Equipo técnico. | Propuesto. La evidencia puntual del 30/11 existe, pero no permite reconstruir por sí sola cada ejecución anterior. |

Nemak ya tiene sus doce mensualidades en la fuente y el modelo incorpora
la venta. Mas Seguros ya trae `MAS-MX-RAAS-001.003_CR` bajo `RAS.001`, por
2,970 USD; no se solicita agregar nuevamente ese ingreso ni descontar otra
vez el costo atribuido anteriormente a SP3.

## Estado de la sincronización

El flujo actual es:

1. La pestaña **Data** del archivo de Finanzas alimenta mediante
   `IMPORTRANGE` la pestaña **DataRevenue** de Panel Scrum Master.
2. `sync_datastore` descarga esa pestaña y guarda sus valores en la base local.
3. Al terminar la sincronización se preparan los resultados financieros y las
   demás vistas dependientes.

El comando de Héctor **sí incluye las hojas**:

```powershell
$env:OPERATIONS_CAPACITY_CUTOFF = '2026-11-27T23:00:00-06:00'
.\.venv\Scripts\python.exe manage.py sync_datastore --mes 2026-11
```

`--mes` selecciona el mes de horas de Clockify; no restringe DataRevenue a
noviembre. La variable de corte no reconstruye una versión histórica de
Sheets ni de HubSpot: se guardan los valores que Google entrega al ejecutar.
`sync_roc_clockify --hasta 2026-11-27` actualiza la fuente de horas de ROC y
sus resultados dependientes; no descarga las hojas de Google.

### Evidencia del 30 de noviembre

- La salida compartida por Héctor contiene `Hojas: 15 guardadas en 19 s` y
  preparación financiera posterior. Esa ejecución no omitió las hojas.
- La actualización ejecutada durante la revisión guardó las hojas a las
  11:51 y preparó los resultados. Otra actualización local quedó registrada
  a las 11:59; no se atribuye su ejecución a un actor sin evidencia.
- A las 12:17 se compararon las 4,578 filas importadas de Google contra la
  copia local de las 11:59: coincidencia exacta, incluidos orden y valores.
- El reporte del 30/11 se cotejó contra el servicio de Márgenes: coincidencia
  de ingresos, costos, margen y marcas de parcial para las 38 y 39 cuentas.
- El archivo final conserva las siete pestañas, fórmulas y totales verificados,
  sin errores de celda detectados. No se cambió la fórmula de sincronización
  de Sheets ni se modificaron los datos remotos para obtener esa coincidencia.

**Estado: actualizado y verificado. Causa del desfase histórico: no determinada.**
La indicación anterior de que faltaba ejecutar el paso de hojas fue incorrecta
para el comando que utiliza Héctor. No hay evidencia de un bug vigente que
impida actualizar DataRevenue con ese comando. Tampoco corresponde declarar
una corrección de causa raíz que no se reprodujo.

Los errores de coincidencia con Clockify y las marcas de costo parcial son
pendientes de PT-01/PT-02 u otra información de costo; no demuestran que la
descarga de DataRevenue haya fallado. La falta de acceso directo de la cuenta
técnica al archivo de Finanzas impide comparar automáticamente el original
contra la importación, pero no impide que `IMPORTRANGE` funcione.

El bug que dejaba Facturabilidad sin preparar después de sincronizar sólo
ROC es otro incidente. Su corrección y pruebas están registradas en
[la reparación de noviembre](facturabilidad-noviembre-reparacion-20261130.md).
No se utiliza esa corrección como prueba de un fallo de importación de Sheets.

## Control para sustituir las excepciones de código

### Riesgos adicionales de tarifas identificados para Finanzas

La revisión del código del 30/11 para la nota a Florencia confirmó que
`crossmargin_rates.crossmargin_rate` aplica sólo a 2026. Si la persona figura
en CrossMargen y falta el mes trabajado, devuelve la tarifa del último mes
disponible de esa persona en la hoja, incluso si es posterior. Este respaldo
es distinto del de Bandas/rol, que conserva el último mes anterior del mismo
año. Debe validarse con Finanzas; aquí se reporta sin cambiar la regla.

Master rates no contiene vigencias históricas: actualizar su catálogo puede
alterar costos de periodos anteriores al reprocesarlos. La transición a 2027
y el criterio de fecha G para ingreso operado también requieren confirmación.
Estos son criterios generales adicionales, no otras cinco excepciones por ID.

La nota lista para compartir con Florencia está en
`outputs/finanzas-excepciones-20261130/excepciones-financieras-y-riesgos-genesis-20261130.docx`.
Conserva la separación entre validación de negocio e implementación técnica;
no declara que la paridad global cierre las diferencias por cliente.

### Sustitución propuesta

El registro configurable deberá conservar tipo de regla, proyecto y oportunidad
de origen, clasificación o proyecto destino, fecha de vigencia, motivo,
referencia de aprobación, persona que valida y persona que registra el cambio.
Un cambio de clasificación debe conservar el servicio comercial original.

Para cerrar PT-03 se requiere validar las cinco reglas, definir sus vigencias,
registrarlas en configuración y comparar los mismos cortes antes y después,
incluyendo costos únicos por ID Clockify y marcas de parcial. Sólo entonces
se retirarán las condiciones específicas de código. La definición de negocio
queda con sus responsables y el equipo técnico conserva la responsabilidad
de aplicación, trazabilidad y pruebas.

## Fuentes y evidencia

- La [card de costo consumido](proyecto-costo-consumido-20261130.md) comparte el criterio de tarifas de Finanzas. No agrega importes ni equivalencias por proyecto al código; conserva las excepciones anteriores y muestra sus pendientes.
- [Revisión financiera del 27/11](revision-florencia-2026-11-27.md): aclaraciones de Nemak, Posadas, Mas Seguros y Viáticos.
- [Decisiones del 19/11](paridad-financiera-referencia-2026-11-19.md): equivalencia histórica de Aramark.
- [Comparación Google y base local](../outputs/finance-pending-review-20261130/current-sync-check.json).
- [Comparación del reporte con Márgenes](../outputs/finanzas-actualizadas-20261130/validacion-dashboard.json).
- [Validación del archivo exportado](../outputs/finanzas-actualizadas-20261130/validacion-archivo.json).
- [Cambios frente al reporte del viernes](../outputs/finanzas-actualizadas-20261130/cambios-frente-viernes.json).
- [Reporte financiero actualizado](../outputs/finanzas-actualizadas-20261130/finanzas-actualizadas-ene-sep-ene-oct-2026-20261130.xlsx).
