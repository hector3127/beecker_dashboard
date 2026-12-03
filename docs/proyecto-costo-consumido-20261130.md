# Costo consumido en el ejecutivo del proyecto

Actualizado: 30/11/2026. Cambio solicitado por Héctor: una sola tarjeta nueva
en el panorama ejecutivo IXB/RaaS/SaaS, conservando las seis existentes.

## Comportamiento

La tarjeta **Costo consumido** muestra USD sin decimales en pantalla. Usa las
horas facturables y no facturables del bloque seleccionado, incluidos sus
colaboradores anteriores. Cuenta cada ID Clockify una vez y respeta las tareas
y etiquetas S#/CR# del lector de proyecto existente. El importe es costo de
mano de obra a las tarifas del modelo financiero, no una medición de nómina
real ni un porcentaje de presupuesto monetario.

El icono de información explica las fuentes, el alcance y el corte. Sin datos
suficientes muestra «Costo pendiente»; con costo conocido incompleto muestra
«Costo parcial» y advertencia ámbar. Un registro sin fecha, identificador o
tarifa no se convierte en costo cero. Un bloque sin horas verificadas sí puede
mostrar cero. La carga tiene su propio estado y una respuesta tardía no
reemplaza el proyecto o la pestaña activa.

## Fuentes y cálculo

- Horas: lector Clockify local existente y rango del bloque en Azure o el
  histórico que utiliza ese lector. Se conserva su criterio de selección.
- Tarifas: la misma función de selección de Finanzas. Prioriza CrossMargen
  mensual de 2026; para personas fuera de esa hoja usa la banda del mes y año
  trabajado en Bandas/rol y la tarifa de Master rates. Mantiene el respaldo
  vigente a la última banda válida anterior del mismo año.
- Corte: OPERATIONS_CAPACITY_CUTOFF cuando corresponde al mes actual; en otro
  caso, el instante actual. Se recorta también la duración que cruza la hora
  del corte, usando el mismo auxiliar de capacidad.
- Moneda: USD. Se suman los importes antes de redondear el total a centavos;
  la presentación muestra enteros y separadores de miles.

La selección de tarifa se extrajo a `revenue_costs.resolve_entry_rate` y se
comparte con el cálculo financiero existente. No se cambió su prioridad,
respaldo o fórmula. No se usa la tarifa actual de la persona en lugar de la
banda del mes trabajado. Master rates conserva su catálogo vigente; este
cambio no incorpora un histórico de vigencias de tarifas que esa fuente no
contiene.

El rango de la tarjeta es el del proyecto y su corte operativo. No se presenta
como si fuera necesariamente el mismo importe de un reporte financiero de
enero–septiembre u otro periodo distinto.

## Lectura y preparación

`GET /api/v1/screens/proyectos/<id>/costo-consumido/` exige los permisos de
proyecto y `view_costs`, conservando el alcance total requerido por ese lector.
No descarga proveedores ni publica fuentes al consultar. Se pinta mediante
el cliente compartido apiGet y los constructores de texto existentes.

El resultado se guarda como `project_cost` en OperationalPreparation, sin
tabla ni migración nueva. La identidad conserva revisión, día y corte. El job
de secciones Clockify prepara también este resultado al terminar una
sincronización; una selección todavía no preparada puede calcularse con las
fuentes locales, sin escribir al navegar. Los resultados conocidos se leen
sin recalcular. La caché de tarifas durante el job dura sólo ese cálculo.

Se prepararon 119 proyectos para cada corte ya utilizado del 25 y 27 de
noviembre a las 23:00, sin editar .env ni cambiar las fuentes. En ambos cortes
quedan nueve resultados parciales o no disponibles por sus datos de origen;
no se sustituyeron por importes inventados.

## Verificación

- 172 pruebas backend dirigidas aprobadas en una corrida: cálculo, bandas por
  mes, CrossMargen, deduplicación, no facturables, recorte horario, bloque S#,
  información faltante, permisos y preparación, más regresiones financieras,
  de capacidad y API de proyecto.
- Siete E2E dirigidas aprobadas: card única, costo parcial y pendiente, lectura
  del tooltip por teclado y Escape, panorama con siete tarjetas, escritorio
  de 1450/1000 px y móvil de 390 px, sin desborde global.
- 27 pruebas Node de los tres archivos de panorama/entrada seleccionados
  aprobadas. El archivo adicional `ixs_executive.test.mjs` conserva dos fallos
  previos de expectativas de texto decimal frente al redondeo entero ya
  aprobado. No se modificaron referencias congeladas ni se cambió el modelo
  para ocultarlos. No se declara suite completa.
- Ruff dirigido, mypy del servicio nuevo y Django check aprobados.
- Los cortes financieros siguen coincidiendo con el reporte del 30/11:
  38 cuentas Ene–Sep y 39 Ene–Oct, incluidos costos y marcas de parcial.
- Se verificaron ejemplos reales y lectura persistida sin red, caché
  compartida ni recálculo. La revisión de fuentes no cambió durante la
  publicación de las tarjetas.

Evidencia: [validación con datos reales](../outputs/project-consumed-cost-20261130/real-data-validation.json)
y capturas en `outputs/project-consumed-cost-20261130/`.
Sin cambios de reglas de salud, presupuesto de horas, márgenes, datos remotos,
permisos activados, cierres, push ni despliegue.
