# Correcciones de alcance financiero del 27/11/2026

Héctor pidió corregir el dashboard antes de volver a exportar el reporte.
Se mantienen las fórmulas y las fuentes originales. No se introducen importes
aproximados del PA ni se reasignan ingresos entre proyectos sin evidencia.

## Corregido en el producto

- La vista de Márgenes excluía revenue SaaS, pero su consolidación agregaba
  costos de proyectos SaaS encontrados en el inventario operativo. El inventario
  conserva ahora el servicio y la consolidación respeta la exclusión también
  para esos costos adicionales. DataRevenue del periodo prevalece cuando declara
  el servicio del ID. El inventario general conserva los proyectos SaaS para
  las pantallas cuyo alcance sí los incluye.
- Los IDs legados «Bolsa Horas» y «Bolsa de horas», al igual que SP#, ya no
  heredan todas las horas del padre por el matcher general. Un proyecto dedicado
  con el ID completo conserva sus horas; sin esa evidencia queda pendiente.
- Los costos operativos de proyectos sin ID en DataRevenue se muestran como
  revenue por vincular. Se conserva el costo disponible; margen y desviación
  se señalan como provisionales. Nemak identifica AER.NEM.003 en la pantalla.
- La preparación financiera retiene la evidencia de costos en un contexto
  compartido con sus trabajadores hasta terminar la consolidación. La limpieza
  de la caché de archivos durante el proceso no puede omitir costos recién
  calculados. El contexto termina después de preparar el corte.
- Versiones: costos AER v7 / resto v17, oportunidades v13 y snapshot v27.

## Comprobación con la base actual

Se prepararon el ejercicio anual, enero–septiembre y enero–octubre desde las
fuentes guardadas. Los tres conservan nueve vínculos pendientes. Las horas
originales no cambiaron: 548,759 registros / 1,985,612,992 segundos. Evidencia:
`tmp/financial-scope-refresh-20261127.json`.

En enero–septiembre:

| Cuenta | Costo disponible antes | Después | Estado |
| --- | ---: | ---: | --- |
| Arca Continental México | 26,568.46 | 17,071.24 | Se excluye el costo adicional de SBM.019 / SBM.020, ambos SaaS. |
| Grupo Posadas | 11,369.08 | 8,872.52 | Provisional; las bolsas permanecen pendientes de vínculo propio. |
| Nemak | 42,091.60 | 42,091.60 | Revenue de AER.NEM.003 sin identificar; ahora visible como provisional. |
| MAS Seguros | 37,356.78 | 37,356.78 | SP3 pendiente; no se elimina el costo legítimo del padre de la cuenta. |

El cambio de Posadas no acredita un nuevo margen definitivo: el importe
disponible excluye atribuciones del padre no demostradas. DataRevenue sigue
identificando GPO.006_CR y las bolsas como RPA Bots; no se transformó esa
clasificación comercial en SaaS sin confirmar el contrato y periodo exactos.

## Información necesaria para cerrar la conciliación

- Nemak: fila/oportunidad, fechas e ingreso exacto por mes de AER.NEM.003.
  La fuente actual no contiene ese ID; los porcentajes y «aproximadamente 31k»
  no bastan para registrar revenue.
- Mas Seguros: proyecto/tarea y alcance reales de RAS.001_SP3.
- Posadas: vínculo de la bolsa y clasificación comercial acordada por contrato.
- Atlas, Sigma, MITec y Arca: horas y tarifas del PA con el mismo periodo y
  proyectos. AER.SBM.003 tiene 508 registros, 1,532 h y 14,657.55 USD; el
  reporte conserva el detalle. Una diferencia con el PA no demuestra que deba
  reducirse una tarifa válida o eliminarse una hora.

## Validación y reporte

49 pruebas backend dirigidas y los 22 E2E de Márgenes aprobados. Ruff, sintaxis
JS y diff-check aprobados. No se ejecutó la suite completa.

El servicio usado por la pantalla devuelve el corte preparado con
`preparing=false`. La exportación posterior valida el revenue y costo de
cada una de las 38 cuentas contra ese snapshot. El Excel conserva fórmulas
GP/GM verificadas, escenarios, detalle por proyecto, horas/tarifas y fuentes.
Salida: `outputs/finanzas-dashboard-corregido-20261127/`.

No se hizo commit, push, despliegue ni escritura en Sheets o Clockify.
