# Desglose de costo consumido por proyecto

Solicitud de Héctor: consultar de dónde sale el importe de la tarjeta sin
añadir otra tarjeta al panorama. Implementado localmente el 30/11/2026.

## Consulta

Al pulsar el importe de **Costo consumido** se abre un diálogo de lectura con:

- Persona y mes trabajado.
- Horas facturables y no facturables por separado.
- Tarifa de costo aplicada en USD/h, fuente y banda/mes cuando existen.
- Subtotal por fila, total calculado, corte y horas sin valorar.
- Botón **Ver** para desplegar los registros Clockify de esa fila: ID,
  fecha/inicio, actividad, descripción, etiquetas, tipo, horas y costo.

El recorte horario queda indicado en los registros que cruzan el corte. No se
añadieron enlaces inventados al sitio de Clockify: los registros considerados
se consultan dentro del diálogo. No se escribe en Clockify, Sheets ni Azure.

Se conserva la presentación de números enteros y separadores de miles. Los
subtotales se calculan con la precisión original; la suma visual de números
redondeados puede diferir del total. Un registro sin fecha, ID o tarifa conserva
el motivo y costo pendiente, sin convertirlo en cero. La tarifa de costo se
aplica igual a horas facturables y no facturables; no es tarifa de venta.

## Cálculo y persistencia

`CostBreakdown` recoge la evidencia dentro de `price_entries`, después de sus
mismos filtros, deduplicación, corte y resolución de tarifas. No elige tarifas
ni cambia el cálculo total. Si la tarifa/fuente cambia dentro de un mes, se
conservan filas separadas para evitar mostrar un promedio como tarifa exacta.
Las bandas y la política CrossMargen son las existentes de Finanzas.

Se conserva `OperationalPreparation` de tipo `project_cost`: contiene resumen
y evidencia de detalle en el mismo documento, misma generación y mismo corte.
Sólo la identidad de este tipo incorpora la versión del desglose; no invalida
Facturabilidad ni otras proyecciones. No se crean tablas o migraciones.

La API del resumen omite los registros. El nuevo GET
`/api/v1/screens/proyectos/<ID>/costo-consumido/detalle/` devuelve la evidencia
solamente al solicitar el diálogo y hereda los mismos permisos de proyecto,
Operativa y `view_costs`. El frontend utiliza el cliente compartido `apiGet`.
Los datos se construyen con `el`, no `innerHTML`; el diálogo tiene foco,
cierre con Escape, reintento y retorno al importe. Una respuesta tardía no
reabre un diálogo cerrado ni sustituye otro proyecto.

El job de proyectos ya prepara el mismo documento. Se añadió
`prepare_project_clockify --apply --solo-costos` para renovar exclusivamente
los costos desde las fuentes locales, sin descargar datos. El modo habitual
del comando y el final de las sincronizaciones conservan todas sus secciones.

En móvil el resumen pasa a dos columnas por persona y los registros tienen su
propio desplazamiento horizontal. Las tablas de este diálogo declaran un
diseño propio para que el decorador general no les imponga ancho de escritorio.
Las demás tablas conservan el decorador existente. Se corrigió además que una
ayuda pudiera reabrirse al restaurar el foco después de Escape en móvil.

## Verificación

- 67 backend dirigidos: cálculo/evidencia, no facturables, bandas históricas,
  CrossMargen, duplicados, corte, faltantes, permisos, lectura persistida y
  regresiones de presupuesto/proyecto.
- 19 E2E en una corrida: detalle a demanda, filas/registro, contenido seguro,
  errores/reintento, cierre/respuestas tardías, ayudas y navegación por teclado;
  escritorio 1450/1000 y móvil 390. Capturas inspeccionadas.
- 30 Node de cliente y modelo de panorama; referencias congeladas intactas.
- Ruff dirigido, mypy de los dos servicios de costo, Django check y coherencia
  de migraciones; sin afirmar suite completa.

Datos locales: revisión `111:13494`. Preparados 119 proyectos para cada corte
conocido (sin corte, 25/11 y 27/11 a las 23:00). En cada uno hay 117 resultados
calculables, siete parciales entre éstos y dos errores de origen conservados.
Las 234 comparaciones con los totales previos del 25/27 coinciden exactamente.
Horas, tarifas, snapshots y revisión de fuentes intactos. Se comprobó por HTTP
en el puerto 8001 el bloque `AMK.004_CR`: resumen/detalle 200, mismo total y corte,
29 filas de desglose y 147 registros, sin incluir registros en el resumen.

Evidencia: `outputs/project-cost-breakdown-20261130/validation.json` y capturas
en esa carpeta. No se activaron accesos, cierres o automatismos. Sin push ni
despliegue en Genesis.
