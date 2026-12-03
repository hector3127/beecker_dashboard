# Azure y RAID por proyecto: resultados preparados

Fecha: 30/11/2026. Rama local `codex/hector`. Continúa el bloque
[IXB/RaaS manual](ixs-proyectos-persistidos-20261130.md).
Sin push, despliegue ni activación de automatismos.

## Alcance implementado

En modo `OPERATIONAL_PREPARED_ENABLED`, tres lecturas conservan sus
constructores nativos y usan resultados `project_azure` en
`OperationalPreparation`:

| Lectura | Fuente local y reglas conservadas |
|---|---|
| Panel Azure de Planeación/Azure DevOps | Payload completo `PANEL`, selección del ID y S#/CR#/QA#, avance manual, estados y días sin seguimiento |
| Registro Gestión RAID | Mismo panel completo, campos por tipo, relaciones, severidad y estados |
| RAID del resumen ejecutivo | Fuente `RAID`, definición de campos de Risk, orden y top cinco originales, pendientes de `Pendientes_Daily` |

Las API y el registro interno de funciones mantienen nombres, respuestas,
filtros, permisos, CSRF y presentación. Las selecciones nuevas calculan sólo
con las fuentes locales y no publican una preparación durante GET. Una copia
faltante/incompleta no recurre al gateway ni a una caché de archivos. Un corte
válido sin filas sigue siendo distinto de una fuente sin sincronizar.

El tipo nuevo reutiliza tablas y documentos existentes; no hay migraciones
ni tablas nuevas. Identidad por revisión, día, configuración, huella de hojas
manuales, proyecto activo y marcadores de publicación del panel. Estas
lecturas no dependen del corte de horas de Facturabilidad.

La preparación final de las sincronizaciones renueva las selecciones vigentes
y conocidas. Comando específico:

```powershell
.\.venv\Scripts\python.exe manage.py prepare_project_azure --apply
```

Acepta `--proyecto <ID>` repetible. Sin `--apply` no publica. El job no descarga
Azure, no modifica Sheets ni crea registros RAID.

## Sincronización explícita y escrituras

Los controles “Actualizar Azure” y “Sincronizar” conservan su descarga real.
Se usan los mismos clientes, selección, límite de 750 y reglas de error. Ante
un fallo temporal puede mostrarse la última copia confirmada, con su fecha,
dentro de seis horas; se toma de la base y se reutiliza únicamente dentro de
esa petición. Sin copia elegible se devuelve error. Un 401/403 no se convierte
en una respuesta válida antigua. Un lote incompleto conserva el corte anterior.

Una actualización puntual del payload `PANEL` cambia su marcador de publicación
e invalida sólo las preparaciones Azure dependientes. No cambia la revisión
global de horas ni deja pendientes los cortes de Facturabilidad. El importador
general conserva la invalidación global que ya tenía. Crear un RAID sigue
invalidando panel y campos RAID como antes: se requiere sincronizar las fuentes
para volver a publicar el corte completo; no se sirve como vigente la copia
previa al alta.

Los formularios de alta mantienen consultas reales de campos y opciones del
proceso de Azure y el mismo envío nativo, sin reintentar automáticamente altas.
Los comentarios conservan el envío nativo y su fecha. Este bloque no convierte
esas escrituras externas en ediciones locales ficticias.

`WorkItems_Avance` y las altas/cambios/bajas de `Pendientes_Daily` usan un puente
con bloqueo compartido `hojas`, marcador pendiente previo a mutar, lectura de
confirmación y actualización de la copia local. Un fallo de confirmación
retiene evidencia pero bloquea la lectura afectada hasta sincronizar. Editar
avance o pendientes no invalida Facturabilidad.

El GET original del panel puede crear/completar `WorkItems_Avance`. Se conserva
ese efecto: el job lo simula sobre una copia privada; una consulta que lo
necesite ejecuta el escritor real y confirma la hoja. No afirmar cero red en
ese mantenimiento puntual.

## Selector de proyecto y fuentes incorporadas

El proyecto activo del Daily ahora se guarda en la base mediante
`__azure_active_project__`, manteniendo el respaldo al proyecto configurado.
Sólo contiene el nombre seleccionado: organización y PAT siguen en la
configuración, no se guardan en este registro. Se respeta selección, reinicio
y desconexión. El bootstrap local conservó la selección anterior cuando
existía, leyendo la clave heredada una sola vez; las lecturas nuevas no usan
esa clave de archivos.

Se detectó `Pendientes_Daily` en el catálogo de Google sin snapshot local y se
incorporaron sus dos filas, encabezado y un pendiente, sin modificar Google.
Quedó incluida en la sincronización normal. Fuente conocida sin importar y
fuente con escritura incierta producen mensajes explícitos; no se presentan
como listas vacías.

## Validación ejecutada

- Preparados **369 resultados vigentes para 123 IDs**. **193 permanecen
  parciales/con aviso**, conservando las condiciones del origen: 57 IDs sin
  vínculo Azure (tres lecturas cada uno) y 11 selecciones cuyo panel excede
  750 work items (panel y registro RAID). No se modificaron vínculos ni se
  ocultaron límites para completar el contador.
- **12 cotejos completos** con constructores nativos para `AMK.008`, `RAS.001`,
  `GPO.007` y `PIM.020`: panel, registro RAID y RAID ejecutivo. Los avisos y
  resultados coinciden, con red, escritor de Sheets y caché compartida
  bloqueados durante la preparación/lectura validada.
- Revisión `111:13494`, 549,151 registros Clockify y 1,987,156,105 segundos
  conservados. Tras la incorporación explícita de la fuente faltante, el
  cotejo no cambió fuentes, campos/cobertura Azure, cierres, correcciones
  ni KPI DM. Sólo publicó resultados derivados.
- Tres HTTP reales al puerto local 8001 devolvieron 200 y datos idénticos
  a la preparación: Azure, Gestión RAID y RAID ejecutivo de `GPO.007`.
- **382 pruebas backend dirigidas aprobadas en una corrida**: paridad Daily,
  panel/RAID, contratos, errores temporales y permisos, cobertura incompleta,
  refresco real, avance y pendientes con confirmación, fallos de confirmación,
  aislamiento de Facturabilidad, cambio de fuentes durante preparación,
  selector persistido, API, fuentes y resultados AER/IXS/Operativa existentes.
- **22 E2E aprobados en una corrida** para lectura preparada/guardar avance/recargar en
  1450/390 px, CSP y ausencia de desborde, transporte Azure y formularios de
  alta RAID, filtros y detalle de Gestión RAID. Guardados con dobles, sin
  enviar pruebas a Azure o Google.
- La revisión adicional de `test_ixs_raid.py` detectó una expectativa antigua
  de una sola consulta inicial: Ejecutivo ya solicita el registro para su
  resumen antes de entrar a Gestión RAID. Se ajustó esa expectativa de
  transporte para permitir esas lecturas no forzadas y exigir exactamente
  una consulta forzada adicional al pulsar Sincronizar; sin tocar frontend
  ni referencias congeladas de cálculos.
- Ruff dirigido, mypy de los tres servicios nuevos con imports silenciosos,
  Django check, coherencia de migraciones y `git diff --check` correctos.
  No se declara suite completa del repositorio.

Evidencia en `outputs/project-azure-prepared-20261130/`: `validation.json`,
`http-validation.json` y `source-bootstrap.json`.

## Siguiente alcance

1. IA AER/IXS y Drive: historial, minutas, configuración y reutilización de
   respuestas generadas, conservando las acciones explícitas del usuario.
2. Lectores heredados del Daily, ranking de riesgos global y otras rutas de
   gateway/caché aún utilizadas. Mantener los caminos de compatibilidad hasta
   completar el inventario y su validación; no borrar registros ni respaldos.
3. Validación integral y traslado a Genesis: PostgreSQL, concurrencia real de
   bloqueos, runner, retención y paridad por pantalla. Sin autorización de
   despliegue, push, cierres automáticos ni cambios de permisos.
