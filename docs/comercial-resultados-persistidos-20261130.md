# Resumen comercial de Business Overview sin caché de archivos

Actualizado: 30/11/2026. Aplicación local; sin despliegue en Genesis.

## Alcance terminado

La portada `pages.executive` ya era una plantilla que consulta la API. No se
agrega una copia persistida de su HTML ni otro contexto de página. Las
dependencias restantes de este bloque estaban en `executive_commercial` y
la cotización usada por el cálculo comercial.

El resumen usa `OperationalPreparation`, tipo `commercial`, y el codec
existente. Conserva la selección de periodo y los mismos dos recorridos del
constructor comercial: ventas del periodo y oportunidades abiertas únicas.
Mantiene las reglas de cierre, deduplicación, conversión y revenue futuro
Confirmed de DataRevenue G/H. Se amplía el constructor únicamente para admitir
un lector local explícito; no se sustituyen sus fórmulas.

`FinancialPreparation` conserva su documento de ingresos/costos sin copiarlo
o reescribirlo para añadir Comercial. Su lector incorpora el resumen publicado
del mismo periodo al contrato público. Una copia comercial antigua embebida
en un documento no se ofrece como vigente. Si falta el resumen válido, el
bloque queda pendiente y usa el flujo de preparación existente.

En modo DB completo, el refresco forzado ya no invalida archivos de hojas o
catálogos que esas preparaciones no consultan. Se conserva la invalidación
anterior en instalaciones que aún usan los otros lectores. Las interfaces de
refresco, precalentamiento y RPC permanecen disponibles.

## Cotización como fuente explícita

La migración portal `0016_commercial_rate_source`, aplicada localmente,
incorpora `CommercialRateSnapshot`: una observación por día con instante,
URL de origen y referencia al payload íntegro en `EvidenceDocument`. Es una
fuente pequeña compartida, independiente de los resultados por periodo.
El exportador Genesis la excluye para sincronizar una cotización vigente en
el destino.

Se conserva el proveedor y la validación actuales de `commercial_rates`:
base USD, fecha del mes actual, no futura y tasas positivas finitas. También
se conserva la vigencia de una hora. No se introduce tipo de cambio fijo,
histórico o tomado de otro mes. La cotización del mes actual se aplica a los
periodos como ya lo hacía el cálculo original.

Las peticiones leen la cotización guardada; no descargan una nueva ni escriben
desde la pantalla. El resumen incorpora la huella de esa fuente a su identidad,
además de periodo, día y generación de hojas. Renovación o vencimiento invalida
únicamente sus proyecciones comerciales. La preparación comprueba entradas,
usa candado en base y publica atómicamente; el mecanismo existente protege un
completo contra un reemplazo parcial con la misma identidad.

Si falta la cotización, se conservan los importes evaluables y las marcas de
pendiente del cálculo nativo. Si falta DataRevenue, se conservan las ventas con
el error de revenue futuro. Si falta Backlog, no se publica un falso cero.

## Actualización

`sync_datastore` sincroniza la cotización en su paso `lecturas` y prepara los
periodos comerciales conocidos después de las actualizaciones locales. Los
periodos proceden de los cortes financieros y de los resúmenes comerciales
ya solicitados, más la selección actual. El precalentamiento comercial y el
refresco ejecutivo usan el mismo preparador.

Comandos explícitos en PowerShell:

```powershell
.\.venv\Scripts\python.exe manage.py sync_commercial_rates --apply
.\.venv\Scripts\python.exe manage.py prepare_commercial_results --apply
```

El primero descarga sólo la cotización pública; no envía datos de clientes,
proyectos u oportunidades. El segundo usa exclusivamente fuentes locales.
Sin `--apply`, ambos son de sólo lectura. La coordinación periódica definitiva
se debe configurar en el runner de Genesis; este cambio no activa tareas
Windows ni despliega servicios. Sin `FINANCIAL_PREPARED_ENABLED`, se conserva
el funcionamiento anterior.

## Evidencia

Se obtuvo y validó la cotización pública del 30/11/2026. La primera consulta
falló por la restricción de red del entorno; se verificó y sincronizó mediante
la ejecución con acceso de red autorizado, sin desactivar validación TLS ni
enviar información empresarial.

`outputs/commercial-prepared-20261130/validation.json` coteja los resultados
completos, sin excluir campos, en cinco selecciones: enero–septiembre,
enero–octubre, anual implícita, anual explícita y noviembre. Se usa exactamente
la misma cotización en el cálculo nativo y en el preparado; los cinco coinciden
y quedan completos. Lecturas locales del resumen: 0.0019–0.0021 s. No son
tiempos de pantalla completa ni una medición de concurrencia PostgreSQL.

La base ya había recibido otra actualización de fuentes desde la validación
anterior. La comparación toma su generación actual `111:13355`: 549,151
registros Clockify y 1,987,156,105 segundos, iguales antes y después del ensayo.
También permanecen idénticos los documentos financieros, las proyecciones
operativas ajenas a Comercial y las huellas de cierres/correcciones de
Facturabilidad y las tres tablas KPI DM. quick_check ok y cero violaciones FK.
La nueva cotización se agrega como fuente; no modifica esas horas o cierres.

Pasaron 166 pruebas backend dirigidas en una corrida, sin exclusiones, y dos
E2E nuevos en 1450/390 px. El navegador consume el resumen publicado con el
cálculo bloqueado, cambia de anual a noviembre y conserva cifras, CSP y
ausencia de desborde/errores. Las pruebas backend cubren errores, cotización
vencida, separación de periodos y generaciones, sincronización y compatibilidad
anterior. Dos expectativas antiguas se alinean con contratos ya vigentes:
resumen operativo de sólo lectura e importación inicial de históricos aprobados.
No se modifican referencias congeladas de cálculo ni reglas de negocio.

Ruff dirigido, mypy de módulos de preparación, Django check, coherencia de
migraciones y diff-check verificados. No se afirma suite completa.

## Siguiente alcance

Persisten cachés de cuentas/proyectos, vistas cerradas legadas y otros lectores
comerciales fuera de este resumen. Se debe inventariar y migrar sus consumidores
antes de sustituir el backend general de caché. También faltan la optimización
SQL mensual ROC y el portado, jobs, concurrencia PostgreSQL y retención de
derivados en Genesis. No se borran `.cache`, fuentes, históricos ni respaldos.

Sin push, despliegue, modificación de `.env` o activación de permisos forzados,
cierres EVA y actualización automática de KPI.
