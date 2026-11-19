# Cambios de Dirección e integración local — 19/11/2026

Héctor autorizó guardar todos los cambios de su rama `codex/hector` e
integrarlos en `main`. El punto de partida de ambas era `30f5f41` y la copia
de trabajo de `main` estaba limpia. Esta petición no incluye publicación remota
ni despliegues de Genesis, UAT o producción.

## Cambios incluidos

- Resumen ejecutivo: jerarquía de Facturabilidad global, colores e iconos
  pasteles, flama de sobreconsumo, formato de horas y retiro de las leyendas
  indicadas. El glosario queda debajo del encabezado y se retira la captura
  automática en todas las pantallas.
- Capacidad y Facturabilidad global: una sola fuente, Capacidad instalada,
  tanto en el resumen por fechas como en la gráfica mensual de Operativa.
  Misma población, horas elegibles y capacidad mensual. Los rangos parciales
  utilizan las horas de los días seleccionados y declaran las estimaciones
  de capacidad cuando los ajustes no tienen fechas diarias.
- Al navegar desde el resumen a Operativa se conserva el mes seleccionado
  en Facturabilidad y Capacidad del equipo. La gráfica guarda su mes en la URL.
- Operativa: filtro de proyectos retirado, encabezado simplificado, resumen
  con proyectos/renovaciones/FTE/Budget/Burn/ETC, avance ponderado y tabla de
  renovaciones. Tarjetas de DM con ejecución, renovaciones e inversiones
  según el servicio seleccionado.
- T&M: fórmula aprobada por Héctor el 18/11, horas por terminar redondeadas
  a entero / 168 y resultado a una decimal. Fin anterior a hoy implica cero.
  AER conserva la asignación existente. Sin datos necesarios, pendiente.
- Bandas financieras: tarifa individual de Rodolfo Hernández Figueroa de
  27.51, solicitada expresamente. Se renuevan las versiones de caché afectadas.
- Cuentas: paleta pastel para estados y gráficas por servicio; eliminación
  de los controles de captura de las pantallas.

Detalle funcional en [Capacidad por fechas](capacidad-rangos-ejecutiva.md)
y [Renovaciones de Operativa](operativa-renovaciones.md).

## Validación

- 107 pruebas focalizadas de backend aprobadas en una corrida.
- 85 pruebas de navegador aprobadas en una corrida: Resumen ejecutivo,
  Operativa, renovaciones y FTE T&M. Incluyen navegación del mes, filtros,
  controles retirados y tamaños de pantalla.
- 480 pruebas Node aprobadas en una corrida.
- Ruff de los archivos Python editados y `git diff --check` aprobados.
- Ruff global conserva dos avisos de longitud en archivos sin cambios:
  `kpis_dm.py` y `test_kpi_rango_mensual.py`.
- Backend completo sin E2E: 3,511 aprobadas y 38 fallidas. Las 38 también
  fallan en la copia de `30f5f41`; esa referencia tiene 3,469 aprobadas y
  51 fallidas. No quedan fallos adicionales frente a esa referencia.
- Mypy de `pages.py`: 88 errores en 13 archivos, con los mismos mensajes de
  error en la referencia y en la rama actual; no se declara aprobado.

La comparación amplia usa una copia del código de `30f5f41`, sin sus datos
ni credenciales. Esa referencia ya presenta fallos de contratos, fuentes y
pruebas que acceden a la base sin habilitarla. No se afirma que la suite
global esté en verde.

El contrato de EVA 3 mantiene el JSON original. La prueba verifica explícitamente
los nuevos FTE y totales aprobados, comparando sin cambios el resto del cuerpo
y el histórico. No se regeneraron los JSON congelados.

Los cierres de Facturabilidad y los KPI DM persistidos no se reescriben. Los
datos locales, las credenciales, la caché y los registros de ejecución quedan
fuera del commit.
