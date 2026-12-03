# Contextos de Operativa y fichas DM preparados en base

Actualizado: 30/11/2026. Continuación local de la sustitución de caché de
archivos por resultados preparados. No implica despliegue en Genesis.

## Alcance aplicado

Se reutiliza `OperationalPreparation` y el almacén comprimido de documentos;
esta etapa no agrega tablas ni migraciones. Se incorporan tres tipos:

- `ops_page`: contexto de Operativa general y por servicio.
- `manager_base`: base de la ficha de Delivery Manager.
- `manager_extra`: inversión y datos adicionales de la ficha.

El histórico mensual DM continúa usando `manager_history`, preparado en la
etapa anterior. Se conservan los servicios públicos de las vistas, la API,
sus bloques progresivos, filtros, CSV, permisos y presentación.

`operational_pages.py` compone los contextos con los constructores nativos de
`views.py`. Su contenedor `Memory` sólo ensambla bloques dentro de una
invocación: copia los valores y se descarta al terminar, también ante errores.
No es una caché compartida entre peticiones ni conserva usuarios o requests.

La preparación publica las siete selecciones habituales: general, ROC, AER,
TYM, IXB, RAAS y SAAS, además de las cuatro fichas DM visibles del inventario.
Un filtro de cuenta/proyecto o alcance de permisos no preparado se compone
desde datos locales, sin publicar documentos desde la petición. Las claves
incluyen servicio, cuenta, proyectos ordenados y firma exacta de visibilidad;
no se concatenan filtros con separadores ambiguos.

La API conserva la ocultación de tarjetas globales ante permisos limitados y
el 404 de un DM sin proyectos visibles. El indicador interno de disponibilidad
de facturabilidad conserva el contrato nativo aun cuando la API oculta sus
cifras al usuario limitado.

El codec JSON restaura únicamente una lista cerrada de dataclasses del esquema
del portal y tipos de valor conocidos. No usa pickle, imports dinámicos ni
ejecución de nombres guardados en documentos. Los documentos anteriores
conservan su compatibilidad.

## Preparación y actualización

Los documentos mantienen la identidad de periodo, día, generación de fuentes,
configuración y alcance. Se comprueba la generación antes de publicar, con
candado en base y publicación atómica; un error no se presenta como completo.
No se sirve un documento anterior como si perteneciera a una fuente nueva.

`prepare_known_periods()` prepara estos contextos después de sus entradas de
capacidad, EVA, inversión y facturabilidad. Lo ejecuta la sincronización local
de fuentes y ahora también `warm_portal`. El precalentamiento DM consulta los
resultados de sus etapas sin exigir que existan claves en archivos.

Preparación explícita de contextos desde las fuentes ya disponibles:

```powershell
.venv/Scripts/python manage.py prepare_operational_pages --apply
```

Sin `--apply`, el comando sólo informa y no escribe. Para preparar también los
insumos de todos los periodos conocidos se conserva:

```powershell
.venv/Scripts/python manage.py prepare_operational_results --apply --all-known
```

Estos comandos no descargan datos externos. `OPERATIONAL_PREPARED_ENABLED=0`
conserva la ruta anterior para instalaciones que todavía no adoptan el modo DB.

## Comprobación de resultados

El cotejo real del 29/11 está en
`outputs/operational-pages-20261129/validation.json`. Coinciden los cuerpos
serializados de Operativa general, ROC, AER, cuenta Aramark y alcance limitado,
además de las cuatro fichas DM. Sólo se excluyen del cotejo las marcas de
ejecución `loaded_at` y `generated_at`; no se excluyen cifras o tipos.

Tiempos locales del servicio nuevo con HTTP y caché compartida bloqueados:

| Selección | Tiempo |
|---|---:|
| Operativa general | 0.103 s |
| ROC | 2.381 s |
| AER | 0.083 s |
| Cuenta Aramark, composición no preparada | 0.354 s |
| Alcance limitado, composición no preparada | 0.232 s |
| Ficha individual DM | 0.005–0.019 s |

La preparación de contextos de ese ensayo tardó 1.99 s, con sus insumos ya
disponibles. El camino de comparación anterior tarda 9–14 s porque incluye
la preparación nativa por bloques y desactiva también las proyecciones de
etapas previas. No se atribuye toda esa diferencia a este módulo. No son
tiempos completos del navegador ni mediciones de concurrencia en PostgreSQL.
ROC conserva una consulta SQL mensual de facturabilidad que explica buena
parte de su tiempo restante; su cálculo no se modifica en esta etapa.

Pasaron 132 pruebas backend dirigidas en una sola corrida y cuatro E2E nuevos
en 1450 y 390 px: selección de servicio, ficha DM, meses, descarga CSV, CSP,
ausencia de errores de página y ausencia de desborde global. Se comprueban
también scopes, aislamiento de contenedores, parcial ante nueva generación,
lecturas sin archivos, comandos y compatibilidad de precalentamiento.
Ruff dirigido, mypy de los dos módulos nuevos, Django check y coherencia de
migraciones aprobados. No se afirma suite completa.

Las comprobaciones de integridad conservan 548,759 registros Clockify y
1,985,612,992 segundos, generación `111:12428`, y las mismas huellas de cierres
y correcciones de Facturabilidad y las tres tablas KPI DM. `quick_check=ok`
y ninguna violación de claves foráneas. La evidencia del día 29 se conserva;
la preparación del día 30 tiene su directorio separado
`outputs/operational-pages-20261130/`.

## Pendientes reales

- Estados y coordinación de refrescos, incluido `executive_refresh`, todavía
  dependen de caché compartida. No se eliminan sus interfaces ni el registro RPC.
- Vistas cerradas legadas y servicios de cuentas/proyectos requieren revisar
  sus lectores restantes. El lector legado de facturabilidad importada, sin
  consumidores actuales encontrados, permanece.
- Optimización de la consulta mensual ROC, sin alterar sus reglas.
- Portado a Genesis, runner de jobs, permisos, concurrencia PostgreSQL y
  política de retención de proyecciones derivadas.

No se modifican fuentes, cálculos, cierres o diseño. No se activan permisos
forzados, cierres EVA ni actualización automática de KPI. No se borran fuentes,
respaldos ni `.cache`. No hubo push ni despliegue.
