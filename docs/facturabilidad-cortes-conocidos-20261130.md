# Noviembre pendiente por diferencia de corte entre procesos

## Causa de esta recurrencia

En `http://127.0.0.1:8001/operativa/facturabilidad/recurso/?periodo=mes&mes=2026-11`
se reprodujo la respuesta con cero filas y «Facturabilidad pendiente de
preparar». La fuente actual era `111:13494`. Había una proyección completa
para el corte 25/11/2026 a las 23:00, pero no para el 27/11 a las 23:00.

La recuperación anterior había preparado ambos cortes sobre `111:13478`.
Al actualizar las fuentes, la preparación final renovó el corte configurado
en su proceso. Las firmas diferenciaban el corte, pero las filas no guardaban
su valor como metadato recuperable; `prepare_known_periods` no podía descubrir
y renovar la configuración del otro proceso. La corrección anterior del
comando ROC era necesaria, pero no cubría este caso de configuraciones distintas.

No faltaban horas y no se eliminó el corte de la identidad para hacer pasar
una proyección anterior como vigente. La consulta HTTP dejó de fallar al
publicar el corte 27 sobre la generación actual: confirma el vínculo entre
la configuración faltante y el aviso de la instancia reportada.

## Corrección

- Facturabilidad registra `capacity_cutoff` en los parámetros persistidos.
  La firma sigue calculándose con el mismo corte que antes: las firmas
  heredadas válidas se conservan. Ese metadato no se usa para cambiar el corte
  de una consulta ni para permitir que un corte suplante a otro.
- La preparación final renueva los pares mes/corte conocidos, además del
  flujo del proceso actual, después de cada publicación de fuentes.
- Un contexto de cálculo local al job aplica cada corte sin modificar `.env`
  ni la configuración global del servidor. Cada corte usa un Draft separado
  para no reutilizar índices de otro corte; los errores parciales se conservan.
- El GET sigue leyendo resultados preparados. No inicia jobs, descarga
  proveedores, escribe proyecciones ni sustituye faltantes por cero.

No cambia la fórmula de facturabilidad, la plantilla, categorías, fechas de
negocio, permisos ni cierres. No hay migraciones ni tabla nueva. Para un corte
nunca preparado, sigue siendo necesario prepararlo primero; después queda
registrado para futuras sincronizaciones. Los dos cortes observados se
registraron durante esta recuperación, sin fijarlos en el código del servicio.

## Recuperación y comprobación

Se prepararon enero–noviembre para los cortes 25 y 27, con el mismo constructor
nativo y sin red ni caché compartida. La copia de noviembre coincide con el
cálculo original en ambos casos. Las huellas de Sheets, cierres, correcciones,
KPI DM y los 549,151 registros Clockify / 1,987,156,105 segundos permanecen
idénticos; la revisión de fuentes sigue en `111:13494`.

Se comprobó por HTTP la instancia real del puerto 8001 después de recuperar:

| Vista de noviembre | HTTP | Aviso pendiente | Filas de personas |
| --- | --- | --- | --- |
| General | 200 | No | No aplica |
| Por área | 200 | No | No aplica |
| Por recurso | 200 | No | 40 |

Evidencia: `outputs/november-billability-known-cuts-20261130/validation.json`.
El conjunto fuente incluye personas fuera del alcance operativo; su conteo
bruto no debe confundirse con las 40 personas de la vista operativa filtrada.

Pruebas de regresión de cortes distintos, restauración del contexto, aislamiento
por hilo, metadatos heredados, cambio de generación, fuente parcial y publicación
fallida. Cuatro E2E aprobadas: ambas configuraciones tras sincronización, las
tres vistas, tamaños 1450/390 y CSP, con cálculo bloqueado durante la lectura.
Ruff dirigido, mypy de los dos servicios y Django check aprobados.
No se afirma suite completa. Sin push, despliegue o cambio de fuentes remotas.
