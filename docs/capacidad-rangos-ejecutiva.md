# Capacidad por fechas en Resumen ejecutivo

Cambio solicitado por Héctor el 18/11/2026: cualquier rango inclusivo debe
funcionar sin exigir meses completos.

- La plantilla y los ajustes aprobados siguen siendo los de Capacidad instalada.
- Para cada mes intersectado, la capacidad mensual se distribuye entre sus días
  hábiles (lunes a viernes, descontando el calendario de festivos existente).
  El mes completo conserva su capacidad aprobada, incluidas las exclusiones.
- Los ajustes históricos solo tienen importes mensuales. Si un rango parcial
  requiere distribuir un ajuste sin fechas diarias, la respuesta declara
  `capacity_estimated` y la tarjeta explica la estimación.
- Por instrucción posterior del 18/11, Capacidad instalada es la fuente
  canónica de todos los indicadores de capacidad y de Facturabilidad global.
  Sus filtros vigentes excluyen fines de semana, festivos y el ID de Comida.
  Se conserva exactamente la misma plantilla y los mismos ajustes mensuales.
  Los rangos parciales suman registros diarios reales sin prorratear horas;
  los meses completos conservan los totales y redondeos de Capacidad instalada.
- Las fechas futuras aportan capacidad planeada según la plantilla disponible,
  sin exigir sincronización futura de Clockify. El consumo termina en la menor
  fecha entre Hasta y hoy. La fecha permanece en la respuesta de la API para
  trazabilidad; la leyenda visible de horas registradas se retiró a petición
  del usuario.
- Consumo (%) = horas consumidas / capacidad del rango × 100. Con capacidad
  cero se conservan los consumos y el porcentaje queda sin denominador.
- Falta real de fuente o sincronización continúa siendo pendiente. Un mes
  parcial, por sí solo, ya no constituye un pendiente.

La consulta mensual existente de Capacidad instalada conserva su comportamiento.
Facturabilidad global del Resumen ejecutivo = suma de horas facturables de
Capacidad instalada / suma de su capacidad del rango × 100. No promedia
porcentajes mensuales ni vuelve a consultar GSE para ese indicador. La misma
lectura alimenta facturabilidad, capacidad total y consumo; las versiones de
caché anteriores se dejan de utilizar.

La gráfica mensual de Facturabilidad de Operativa también lee Capacidad
instalada para cada mes. Deja de mezclar los cierres publicados de GSE con
el cálculo del Resumen ejecutivo. Los cierres almacenados y los KPI de DM
permanecen intactos. El mes en curso se identifica como parcial y conserva
la capacidad planeada del mes completo, igual que Capacidad instalada.
El enlace del detalle y la pestaña Operativa conservan el mes seleccionado
en el resumen (el último mes del rango, limitado a hoy), tanto en la gráfica
como en Capacidad del equipo. La gráfica permite cambiar el mes y guarda
la selección en la URL.

Comprobaciones con la base local el 18/11/2026:
01/09–30/09: 6,664 h de capacidad y 7,371.63 h facturables;
facturabilidad 110.62% (111% en la tarjeta, redondeado al entero).
01/10–31/10: 6,456 h de capacidad, 7,084.77 h registradas y 6,082 h
facturables; facturabilidad 94.21%.
01/11–30/11: 6,240 h de capacidad, 3,436.83 h registradas y 2,912.83 h
facturables; facturabilidad 46.68%, con noviembre aún en curso.
Ambos cotejos coinciden exactamente con la pantalla de Capacidad instalada.

Rango anual 2026: capacidad 93,958 h, consumo 113,210 h y horas facturables
79,741.36 h; facturabilidad 84.87%, parcial por incluir fechas futuras.
