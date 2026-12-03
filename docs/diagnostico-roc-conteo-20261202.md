# Diagnóstico del conteo ROC de noviembre

Fecha de revisión: 02/12/2026. Dashboard original. Consultas de solo lectura
a Clockify y a la base local; no se ejecutó una nueva importación.

## Error reportado

`Reporte incompleto en 2026-11: 6664/6663.`

El descargador recibió 6,664 registros con IDs únicos, pero el total anunciado
por la primera página era 6,663. Ese control se ejecuta antes del reemplazo
transaccional de ROC. Por tanto, el error no procede de insertar registros en
la base ni de una duplicación causada por Sheets.

## Evidencia obtenida

- Se descargó noviembre dos veces, con los mismos filtros ROC, zona horaria,
  orden por ID y tamaño de página del sincronizador.
- Ambas lecturas devolvieron siete páginas: seis de 1,000 y una de 678.
  Todas las páginas anunciaron 6,678 registros y 12,600,556 segundos.
- Los 6,678 IDs son únicos y están ordenados. Las dos lecturas tienen los
  mismos IDs, intervalos y marcas de facturabilidad.
- El reporte resumido independiente coincide: 6,678 y 12,600,556 segundos.
- Todos son registros REGULAR. Los dos registros con duración cero están
  incluidos en el conteo remoto; ninguno está abierto. No explican el desfase.
- Comparación con el reporte original guardado en la importación del
  01/12/2026 a las 17:15:43 UTC (11:15:43 de Ciudad de México), con corte al
  01/12: noviembre contenía 6,510 registros remotos. Actualmente hay 184 IDs
  nuevos, faltan 16 anteriores y un ID compartido tiene un intervalo distinto.
  Los nuevos corresponden a trabajo del 25, 26, 27 y 30 de noviembre.
  La comparación excluye inclusiones locales adicionales al grupo remoto.

## Conclusión y límite de la investigación

Se comprobó que noviembre ha cambiado en la fuente incluso después de terminar
el mes. La discrepancia original es compatible con una modificación durante
la paginación: el conteo inicial y el conjunto final pertenecen a momentos
distintos. Las lecturas actuales son coherentes, por lo que el desfase de un
registro no se reproduce ahora.

No se conservaron las respuestas por página del intento fallido; no es posible
demostrar qué ID concreto cambió durante aquel intento, ni distinguir una
edición concurrente de un desfase temporal interno de Clockify. No se atribuye
la modificación a una persona.

El ajuste previo reintenta el mes completo y descarta cada intento rechazado.
Exige consistencia del total entre páginas y del conteo final; no elimina un
registro para forzar la igualdad. Si no cuadra en tres intentos, conserva el
corte ROC anterior. Sus 21 pruebas y lint se validaron en el trabajo anterior;
esta investigación añade comprobación real de lectura, sin modificar cálculos.

Los avisos de hojas ausentes corresponden a la sincronización de Sheets y no
son el origen de este error de conteo en el reporte ROC.

## Nueva ejecución aportada por Héctor

La ejecución con ROC hasta 01/12 y datastore desde noviembre hasta diciembre
guardó 83,142 registros ROC (45,409.03 horas); noviembre reportó 6,682 y
diciembre 197 antes de las inclusiones locales. La descarga general guardó
13,152 registros de noviembre y 553 de diciembre. El fallo de conteo no se
repitió en esa ejecución; no demuestra por sí solo que haya ocurrido un reintento.

El comando general terminó con dos errores independientes:

- DataRevenue: error de fórmula en el primer encabezado; la transacción de
  Sheets conserva el conjunto anterior. La comprobación directa posterior de
  DataRevenue!A1 devuelve `Status` y confirma que la celda usa `IMPORTRANGE`.
  El error ya no se reproduce en esa celda. No se dispone del código o mensaje
  original de Google para distinguir la causa interna de la fórmula.
- Tasks 6afde29d9b78e957fadeb7e0 corresponde a AEC.003 en el catálogo local.
  Se consultaron directamente el proyecto y sus tareas con la clave configurada:
  ambos responden HTTP 403. Hay una restricción de acceso vigente; la consulta
  no identifica qué configuración de permisos concreta la produce.

Estas comprobaciones fueron de solo lectura. No se reimportaron las hojas ni
se modificaron los permisos. Finanzas y Operativa continúan con sus pendientes
de vínculos, tarifas y fuentes incompletas descritos en la salida.
