# IXB/RaaS/SaaS: pestañas manuales preparadas en la base

Fecha: 30/11/2026. Dashboard local, rama `codex/hector`. Continúa el bloque
[AER/T&M](aer-proyectos-persistidos-20261130.md); no es un despliegue en Genesis.

## Resultado implementado

Con `OPERATIONAL_PREPARED_ENABLED`, las API y el registro interno de funciones
conservan los servicios nativos de IXS y leen resultados `project_ixs` de
`OperationalPreparation`:

| Sección | Operaciones de lectura |
|---|---|
| Cliente y acciones | `ixsClienteAccionesLeer`, `ixsGetAccionesProyecto` |
| Pendientes del cliente | `ixsListarAccionesPartes` |
| Asignaciones | `ixsRecursosLeer` |
| Vacaciones y compromisos | `ixsPlanLeer` |
| Comunicados globales | `beeComListar` |

Se preparan los IDs vigentes, los conocidos por las fichas/horas de proyecto y
las selecciones IXS anteriores. Una selección nueva calcula con las copias
locales, sin publicar un resultado durante GET. Los comunicados conservan su
alcance global; la interfaz mantiene el filtro por proyecto.

Los resultados manuales IXS no dependen del corte de horas: cambiar entre los
cortes del 25 y 27 de noviembre no los invalida. Siguen dependiendo del día,
la revisión de fuentes y la huella de las hojas que los alimentan. Las demás
preparaciones conservan su política de corte anterior.

La preparación final de las sincronizaciones incluye este bloque. Para
prepararlo de forma independiente:

```powershell
.\.venv\Scripts\python.exe manage.py prepare_ixs_projects --apply
```

Sin `--apply` no publica; acepta `--proyecto <ID>` repetible. No hay tablas ni
migraciones nuevas, ni cambios de interfaz, fórmulas, fechas o clasificación.

## Guardados y mantenimiento de fuentes

Se conservan altas, cambios y bajas de cliente, gobierno, documentos, acciones,
pendientes, recursos, vacaciones, compromisos y comunicados. Incluye guardar una
acción revisada desde IA; no incluye generar respuestas del modelo. Los
servicios conservan validaciones, UID, fechas, reglas de deduplicación y
permisos/CSRF. Las variantes AER siguen usando sus propios servicios.

El nuevo puente usa el bloqueo compartido `hojas` antes de llamar al servicio
nativo. Marca la hoja pendiente antes de mutar Google, lee de vuelta el
contenido real y actualiza la copia local. No reconstruye filas desde el
formulario ni reintenta altas. Si falta confirmación, retiene la copia anterior
como evidencia y bloquea las lecturas afectadas hasta una sincronización
correcta. Las pestañas sin esa dependencia siguen disponibles. La sincronización
limpia los marcadores de las hojas importadas o cuya ausencia fue confirmada.

**Se conservan los efectos originales de lectura:** Planeación y Comunicados
pueden crear/completar encabezados; Recursos puede añadir `Estado`, trasladar
`IXS_Recursos_Asignados` a `Recursos` y borrar la hoja antigua. El job sólo
simula esos efectos sobre una copia descartable. Si un GET los necesita, ejecuta
la operación nativa real y confirma su contenido antes de responder. Ese caso
todavía necesita Google; no se sustituyó por un escritor que ignore operaciones.

Las hojas IXS y Comunicados entran en la sincronización normal. Una hoja
presente en el catálogo pero aún no importada produce un aviso explícito;
no se presenta como una lista vacía.

## Recursos y resultados dependientes

`Recursos` también alimenta fichas, portafolio y otras vistas. Sus cambios
confirmados o pendientes invalidan las preparaciones dependientes por contenido,
incluido AER. Las lecturas locales y la capa de snapshots rechazan una copia
de Recursos pendiente de confirmar. Editar estas asignaciones no cambia la
revisión global de horas ni invalida los cortes de Facturabilidad.

El marcador técnico `@resources` recuerda que hubo una escritura manual de
Recursos para mantener esa invalidación después de confirmar el guardado.
No es una asignación ni una regla de negocio. Se conservan las firmas anteriores
de otras vistas mientras no haya una escritura manual de Recursos.

## Corrección de transporte encontrada

La API de eliminar acciones enviaba sólo UID a IXS, que exige `(uid, proyecto)`;
esa firma sí era suficiente para AER. Ahora IXS recibe el proyecto autorizado en
la ruta. Se probó que un UID ajeno no puede borrarse desde otra ficha y que el
propio sí se elimina. El permiso de portafolio completo permanece intacto.

## Comprobaciones ejecutadas

- Se detectó `IXS_Acciones_Partes` en el catálogo de Google sin snapshot local.
  Se leyó de la fuente y se importaron sus tres filas, encabezado más dos
  pendientes, sin modificar Google. Esta incorporación afecta la huella IXS;
  conservó la revisión global `111:13494`. El importador normal ya incluye la
  hoja para las siguientes sincronizaciones.
- Después de esa incorporación se prepararon **493 resultados vigentes para
  123 IDs conocidos**, sin parciales, en aproximadamente cuatro segundos.
  Los documentos derivados de firmas anteriores se conservan; el conteo no
  los presenta como resultados vigentes.
- **17 cotejos completos** contra los servicios originales sobre la misma
  copia local, todos leídos de preparaciones, para `AMK.008`, `RAS.001`,
  `GPO.007`, `PIM.020` y Comunicados. Sin mantenimiento pendiente en esos
  casos. Durante este cotejo se bloquearon red, escritor remoto y caché
  compartida. Fuentes, 549,151 registros Clockify, 1,987,156,105 segundos,
  cierres, correcciones y KPI DM conservaron su evidencia.
- Cuatro consultas HTTP reales al servidor local `127.0.0.1:8001` devolvieron
  200 y contenido idéntico a las preparaciones para Cliente, Recursos,
  Planeación y Comunicados.
- **567 pruebas backend dirigidas aprobadas en una corrida:** paridad nativa
  IXS, API de fichas/cliente/acciones/IA/comunicados, preparación AER e IXS,
  snapshots y sincronización, fichas persistidas, Operativa y permisos.
  Incluyen la secuencia completa del fixture nativo, migración de recursos,
  fallos parciales y de confirmación, falta de importación, cambio de fuentes
  durante preparación, CSRF y cortes de horas distintos. No es la suite
  completa del repositorio.
- **14 E2E aprobados** para pestañas preparadas, Planeación, Cliente/Acciones
  y Comunicados. El flujo nuevo prueba guardar hito y contacto y recuperarlos
  al recargar en 1450/390 px, CSP y ausencia de desborde. Los guardados usan un
  doble de Sheets; no se escribieron datos de prueba en Google.
- Ruff dirigido, mypy de los dos servicios nuevos con imports silenciosos,
  Django check, coherencia de migraciones y `git diff --check` correctos.

Evidencia: `outputs/ixs-project-prepared-20261130/validation.json`,
`http-validation.json` y `manual-source-bootstrap.json`.

## Pendientes de la migración

1. Paneles, RAID y acciones Azure: revisar su uso de copias válidas y caché sin
   cambiar sus permisos, escrituras ni reglas de estado.
2. IA AER/IXS y Drive: separar historial persistido, configuración, generación
   solicitada por el usuario y reutilización de respuestas. Este bloque sólo
   enruta el guardado manual de una acción desde IA.
3. Inventario final de consumidores heredados, conservación de caminos aún
   utilizados y validación integral. No borrar cachés ni respaldos como limpieza.
4. PostgreSQL, concurrencia de bloqueos, runner, retención y paridad funcional
   y visual en Genesis. No se activaron automatismos, permisos, push ni despliegue.
