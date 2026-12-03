# Cambios de la revisión con Finanzas — 1 de diciembre de 2026

Implementados en el dashboard original, rama `codex/hector`. Sin push,
despliegue ni cambios en Genesis/UAT. La transcripción sirve de referencia;
las decisiones pendientes no se convierten en reglas automáticas.

## Cambios aplicados

- **Revenue por servicio:** el resumen, el gráfico mensual, las cuentas y
  el ranking utilizan ingresos Confirmed, Invoiced y Collected, incluidos
  sus registros de factoraje, por fecha G de DataRevenue. No se suman otra
  vez los registros cobrados. La facturación permanece como dato separado.
- **Cobranza:** conserva cobrado / facturado; el revenue confirmado no se
  añade a ese denominador. Margen bruto = (revenue − costo) / revenue.
  El periodo elegido se mantiene; elegir el año entero puede incluir
  ingresos futuros de ese año. Para conciliar Ene–Oct se debe elegir ese
  rango, sin mezclarlo con la proyección anual.
- **Tarifas:** CrossMargen utiliza el valor del mes trabajado. Cuando ese
  mes no tiene dato, se utiliza la banda histórica con Master rates.
  Un valor presente pero inválido no se sustituye silenciosamente por otra
  tarifa. Se conserva la búsqueda de la última banda válida anterior del
  mismo año cuando falta la banda del mes. No se usa una tarifa real de un
  mes posterior para valorar meses sin información real.
- **Finanzas / Dirección:** capacidad nueva `review_finance`. Dirección ve
  importes y marcas de provisional; los diagnósticos internos se filtran en
  servidor. Finanzas puede consultar y documentar excepciones por cuenta,
  oportunidad, proyecto y periodo. No cambia el costo ni la cobertura.
- **Notas y validaciones:** registro en base con actor, fecha, estado y
  huella de la evidencia. Historial acumulativo; una modificación del costo,
  revenue, alcance o diagnóstico obliga a revisar nuevamente. La API
  comprueba permisos, alcance de cuenta y pertenencia del proyecto.
  Mantiene CSRF y muestra notas como texto, sin ejecutar HTML.
- **Nestlé y Arca:** consolidación configurada en tablas propias, conservando
  cada cuenta individual. Revenue sumado y costos por ID único de registro
  de Clockify; margen calculado sobre el total, sin promediar porcentajes.
  Sólo puede consultarse un grupo si se tiene alcance sobre todos sus miembros.
  Nuevos miembros se agregan a la configuración; no se unen por prefijo de nombre.
- **Nestlé MX:** alias manual vinculado a Nestle Mexico en el catálogo.
  Lecturas financieras/operativas utilizan ese vínculo sin reescribir las
  copias originales de Sheets. Las preparaciones reconocen cambios de alias.
- **Cuenta:** filtro Desde/Hasta dentro de la ficha y conservación del
  periodo al ir a sus detalles financieros. Horas por mes conserva su flujo.
- **Proyecto:** horas planificadas, consumidas y saldo en el panorama.
  Retirados porcentaje de desviación de horas y tarjeta monetaria del
  panorama IXB/RaaS/SaaS; en AER/T&M se muestran horas en lugar de costo real
  y porcentaje de presupuesto consumido. Retirado el bloque financiero
  genérico IXB/RaaS/SaaS hasta definir el vínculo venta / CR / bolsa.
  El desglose de costo continúa como consulta voluntaria, sin descarga
  automática de costos al entrar.
- **Exceso de horas IXB/RaaS/SaaS:** alerta de exceso menos inversiones
  operativa y comercial registradas. Cuando no se conocen las inversiones,
  indica revisión pendiente, sin asumir que son cero. No se reclasifican
  registros ni se modifica el indicador operativo Billable.
- Etiqueta de inversión corregida a **`.000`**. Explicaciones técnicas de la
  comparativa trasladadas al glosario al final. Redondeo de porcentajes
  visibles en cuentas/comparativa; las operaciones conservan su precisión.

## Configuración y datos locales

- Migraciones `portal.0019_finance_review` y `access.0003_finance_review`
  aplicadas. Tres tablas: grupos, miembros y revisiones.
- Grupo **Finanzas** preparado con `view_costs`, `view_executive` y
  `review_finance`, sin asignar personas ni activar `ACCESS_ENFORCED`.
  Falta identificar las cuentas de Flor y Shira para asignarles el grupo.
  Un superusuario puede probar la revisión. La API de notas exige sesión y
  permiso incluso cuando el resto del portal tiene accesos desactivados.
- Los grupos se administran en Django Admin. Configuración inicial de
  Nestlé: Brasil, Chile, Colombia, Ecuador, México, Panamá y Venezuela;
  Arca Continental: México y Perú. Corresponde a los nombres presentes en
  DataRevenue al momento de la revisión; nuevos países no se incorporan solos.
- Nuevo grupo de exportación `revision_financiera` para llevar las tablas
  a Genesis mediante su importación futura; no se transfirieron todavía.
- Regenerados los cortes financieros conocidos y los costos preparados por
  proyecto desde la base local. Permanecen pendientes los vínculos y tarifas
  que realmente faltan; una preparación parcial no equivale a conciliación
  aprobada por Finanzas. No se descargaron ni reescribieron ventas u horas.
- Evidencia en `outputs/finance-review-20261201/`: configuración anterior,
  validación real, logs de preparación, capturas y XML de pruebas.

## Lo que sigue del lado de Finanzas / Operaciones

1. Flor vinculará CrossMargen con su archivo maestro para que el costo real
   del mes cerrado llegue por la siguiente sincronización.
2. Revisar venta/contrato de Skychain, CR y bolsas de Aramark —incluidos 008
   y 009—, el T&M de Oxxo y el ID de FEMSA/ROC. No se adivinó ninguno.
3. Documentar qué CR pertenece a una bolsa ya vendida y cuál tiene ingreso
   adicional. No se excluyen todos los T&M de RaaS mediante una regla global.
4. Acordar cómo conservar el corte de horas aprobado por Gera. Este cambio
   no congela automáticamente meses ni activa cierres EVA/KPI.
5. Validar las capturas, los títulos y las cifras del mismo periodo antes
   de autorizar la integración/despliegue.

## No implementado por estar pendiente de acuerdo

- Reclasificación automática del exceso como inversión operativa.
- Tope de horas facturables a horas vendidas, solicitado para una segunda versión.
- Selector libre de columnas, también propuesto para después.
- Migración del registro financiero a Clockify y presupuesto por cada CR
  sin vínculo comercial confirmado.
- Declarar estos resultados como sustituto del informe financiero cerrado.

## Validación y límites

La evidencia automatizada final se registra en `validation.json` y los XML
de esa carpeta. Las pruebas dirigidas cubren criterios de tarifa/revenue,
permisos, CSRF, historial, grupos con costo compartido, alias sin alterar
fuentes y navegación/diálogos en navegador. No se declara suite global verde.

El chequeo mypy completo de `pages.py` siguiendo todas sus dependencias
encontró 264 errores en 38 archivos. El chequeo dirigido con imports
silenciosos de los cinco archivos del bloque sí pasó. La corrida Node de
los modelos ejecutivos informó dos diferencias del contrato histórico IXS
relacionadas con formato y decimales, sin regenerar sus referencias congeladas.
Esos resultados no se ocultan ni se usan para cambiar fórmulas.

Las capturas reales de Resumen ejecutivo, Márgenes y consolidado Nestlé se
revisaron a 1450, 1000 y 390 px: HTTP 200, sin errores JS ni desborde global.
La tabla ancha conserva desplazamiento dentro de su contenedor.
