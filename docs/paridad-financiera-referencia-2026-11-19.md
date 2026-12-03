# Funcionalidad financiera de la referencia RAR

Implementación local en `codex/hector`, 19/11/2026. Referencia:
`C:/Users/hecto/Downloads/beecker_dashboard-main.rar`.

Héctor solicitó trasladar la funcionalidad de márgenes y proyectos de
Financiera, conservando el diseño actual. Se compararon servicios, API,
plantillas, módulos JS y pruebas. No se trasladaron hojas de estilos del RAR.

## Resultado

| Función | Comportamiento integrado |
|---|---|
| Oportunidades / proyectos | Selector de vista con cuenta, fechas y regreso conservados |
| Tabla de proyectos | Bookings, revenue operado, facturado, cobrado, costos, margen vendido, margen real y desviación |
| Ordenamiento y CSV | Nuevas columnas ordenables y exportables; valores exactos en ayudas de importes |
| Oportunidades | Ordenamiento por columna con cuentas y paneles de detalle unidos |
| IDs compartidos | Costos exclusivos por mes cuando existe evidencia; superposiciones pendientes, sin copiar el total a cada oportunidad |
| Desglose | Personas, bandas, tarifas y horas del mismo subconjunto que la oportunidad |
| ROC entre países | Asignación por BOT/tarea y país/mercado del catálogo ROC; registros ambiguos pendientes |
| Inversión 00/000 | Identificación por prefijo de cuenta único; comparación con/sin inversión en la ficha de cuenta |
| Totales de cuenta en márgenes | Tarjetas y tabla usan los mismos totales; margen vendido ponderado por ingresos |
| Consulta y actualización | Se conserva el periodo tanto al preparar como al consultar el estado de la actualización |

El diseño utiliza los componentes actuales. Las adiciones CSS se limitan a
conservar los colores existentes del margen sin estilos en línea, dar formato
de encabezado a los botones de orden y conservar el enlace actual de la cuenta.

## Decisiones confirmadas y reglas conservadas

1. **Rango seleccionado:** Héctor confirmó conservarlo, incluyendo noviembre.
   No se portó el corte automático del RAR al último mes cerrado.
   Bookings conserva todo el rango; revenue operado distingue las fechas ya
   transcurridas. Una oportunidad futura no recibe costos de otra oportunidad
   solo por compartir el ID.
2. **Equivalencia Aramark:** Héctor confirmó consultar `ROC.AMK.004` mediante
   `ROC.AMK.001` de Clockify. Se conserva el ID comercial y se muestra el ID
   consultado en el desglose. La equivalencia incluye los sufijos mensuales.
3. **Reglas actuales:** se conservaron las tarifas individuales, incluida la
   de Rodolfo, la caída a la última banda válida, los criterios actuales de
   fechas Azure/Sheets y la confirmación de costo cero para AER sin horas.
   No se retiraron estas mejoras al trasladar los servicios del RAR.
4. **Margen de cuenta:** tras la aclaración de Héctor, se aplica la misma
   consolidación que el RAR: margen, costo, inversión y parcial de la cuenta
   proceden del total de sus oportunidades. Las cifras de facturación y cobranza
   mantienen sus campos propios. Esto reemplaza la separación inicial que dejó
   el margen anterior de Financiera junto a la comparativa nueva.

Los costos base siguen siendo horas × tarifa. La asignación exclusiva cambia
qué registros corresponden a una oportunidad, sin prorratearlos. El total de
la cuenta deduplica por ID real del registro de Clockify.

Se agregaron metadatos internos por registro (mes, persona, horas, tarea, tags,
banda y tarifa) para reconstruir el mismo detalle. No se exponen los mapas de
registros internos en la API de detalle. Se versionaron las claves de caché
financiera para preparar este nuevo formato.

## Comprobación local

La preparación con las fuentes locales produjo 216 proyectos, 179 oportunidades
y 72 cuentas. `ROC.AMK.004` quedó completo: consulta `ROC.AMK.001`, 1,268.89 h y
10,665.21 USD en el corte anual disponible al 19/11/2026.

Cinco IDs permanecen pendientes de coincidencia única en Clockify:
`RAAS.ROC.001`, `ROC.FECM.001`, `ROC.MIT.002`, `TBD` y `Viáticos`.
Se conserva el aviso de parcial; no se inventaron equivalencias para ellos.

Validación focalizada:

- 89 pruebas backend en una corrida: oportunidades, fuentes financieras,
  rangos, proyectos, caché, tarifas, ROC, detalle exclusivo y permisos existentes.
- 42 pruebas de navegador de Costos, Márgenes y Cuenta: navegación, orden,
  filtros, CSV, desgloses, comparación de inversión y tamaños de pantalla.
- 480 pruebas frontend Node aprobadas.
- Ruff de archivos editados, `manage.py check`, migraciones y sintaxis JS.

## Límites de las comprobaciones globales

No se declara una suite global aprobada. La comparación congelada
`test_costos_leidos_de_las_tablas_coinciden_con_el_contrato` no se regeneró:

- Ejecutando los servicios de HEAD en memoria, ya falla por diferencias en
  las cuentas del ranking (`ejecutiva/accounts`, `financiera/accounts/accounts`
  y `financiera/accounts/unhealthy`). La comprobación fue aislada en el proceso
  de pruebas; no se modificó el código de trabajo para medir la base.
- El traslado añade campos de inversión/metadatos y cambia el reparto de IDs
  compartidos según la funcionalidad solicitada. Estas diferencias quedaron
  investigadas, sin sobrescribir el JSON aprobado.
- `mypy apps/portal/pages.py` conserva 88 errores en 13 archivos existentes de
  capacidad/facturabilidad. Los errores nuevos de los servicios trasladados se
  corrigieron; la comprobación global todavía no está en verde.

Solo código y caché locales. Sin importación de la base del RAR, push,
integración en main ni despliegue.
