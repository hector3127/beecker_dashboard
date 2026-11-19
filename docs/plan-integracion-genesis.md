# Plan de integración de Dashboard Management en Genesis

Actualizado: 05/11/2026. **Documento de entrada y traspaso.** Quien continúe el
trabajo empieza aquí: lee «Cómo usar este documento», revisa el registro de
traspaso al final y toma la siguiente tarea libre de la tabla de fases.

No autoriza despliegues, cambios de reglas de negocio, uso de datos de
producción ni push sin petición expresa del usuario.

## 1. Objetivo y orden de trabajo vigente

**Prioridad acordada con Héctor el 05/11/2026:** integrar cada pantalla con las mismas
funciones, los mismos cálculos y un diseño lo más parecido posible al Dashboard Management
original. Portar los servicios o aprobar pruebas de API no significa terminar una pantalla.
Esta sección reemplaza el orden de ejecución anterior. Los registros de fases y pruebas se
conservan como evidencia histórica, no como aprobación visual del producto.

### Qué significa terminar una pantalla

1. **Funcionalidad:** inventario comparado de filtros, botones, enlaces, diálogos, exportaciones,
   estados de carga/error/vacío y acciones de escritura. Deben funcionar de extremo a extremo.
   No sustituir un control por texto ni mostrar acciones sin conexión real.
2. **Cálculos:** mismos datos y periodo, misma población y fórmulas, mismas cifras, redondeos,
   marcas de parcial y motivos pendientes. Comparar también un periodo distinto del inicial.
   Toda diferencia se investiga; no se cambian fórmulas ni se fuerzan fixtures para ocultarla.
3. **Diseño:** conservar jerarquía, distribución, tamaños, densidad de tablas, iconos, logos,
   colores y gráficos del original. En Genesis se conserva el shell de la plataforma y se
   adapta nuestro diseño a claro y oscuro con tokens propios; no se rediseñan ai_hub ni Lin.
4. **Validación:** cotejo con datos reales, pruebas pertinentes y capturas de ambos productos
   en 1450, 1000, 768 y 390 px; claro y oscuro en Genesis. Comprobar teclado, diálogo modal,
   contraste, ausencia de desborde global y rutas. El scroll de una tabla ancha debe quedar
   dentro de su contenedor. No declarar completa una matriz que no se ejecutó.
5. **Cierre:** registrar qué coincide, qué falta y la evidencia. Pantalla en `revisión` hasta
   que Héctor revise el resultado. Las limitaciones externas permanecen visibles.

### Secuencia de integración por pantalla

| Orden | Pantalla | Estado real | Próximo resultado exigido |
|---|---|---|---|
| 1 | Business Overview | revisión; G14a/G14b reabierto | Quitar portada duplicada, navegación compacta, tarjetas y rankings fieles; recuperar periodos, fuentes, pendientes, captura y acuerdos; cotejar funcionamiento y cifras |
| 2 | KPIs DM | revisión pendiente | Comparación completa de controles, históricos, filtros globales y curva C con capturas persistidas; no reconstruir meses cerrados |
| 3 | Operativa | controles migrados, en revisión | Cotejar el corte con el historial de Azure asociado y completar la revisión visual |
| 4 | EVA 1, EVA 3 y EVA 4 | pendiente de paridad integral | Revisar cada informe por separado: filtros, tablas, conteos, exportaciones y parciales |
| 5 | Costos, Márgenes, Financiera y Comercial | pendiente de paridad integral | Replicar flujos completos y verificar fechas, monedas, bandas y límites de cobertura |
| 6 | Capacidad, Facturabilidad e Inversión | pendiente de paridad integral | Conservar agrupaciones, filtros, gráficos y navegación original |
| 7 | Cuentas y proyectos, pestaña por pestaña | ficha de cuenta en revisión | Cotejar consumo y diseño de la ficha, márgenes y horas. Revisar las pestañas de proyecto por separado |

**Business Overview: aceptación concreta.** Una sola portada propia; accesos principales
Business Overview/Operativa/Comercial; otras vistas accesibles sin saturar la cabecera;
periodo editable de año/trimestre/mes/rango que afecte cifras, operaciones y ranking;
tres tarjetas equilibradas, miniindicadores y barras; detalle de costos y presupuestos
pendientes; fuentes; gráfico mensual; ranking compacto con logos; decisiones y seguimiento
persistidos; descarga PNG y mensajes de error. La importación de logos/acuerdos del origen
es explícita e idempotente y no sobrescribe ediciones nuevas de Genesis.

**Diferencia comercial conocida:** 107.63M/8.16M en el corte preparado original frente a
19.63M/5.76M en una consulta Genesis sin cotización válida. No se consideran cifras iguales.
La regla de fecha de cotización se conserva y su aviso permanece visible. Investigar y
validar la misma cotización antes de cerrar la paridad; modificar esa regla requiere acuerdo.

**Controles de Business Overview en Genesis.** Se recuperaron el calendario doble con
atajos, el glosario por área, el panel lateral de fuentes y el diccionario de 23 conceptos.
El calendario comparte el rango aplicado con las consultas de Finanzas y Operaciones.
Se revisó el diccionario en claro y oscuro a 390, 768, 1000 y 1450 px. Se comprobó el
calendario y el panel de fuentes en escritorio oscuro. Falta completar la revisión visual
del glosario y del calendario y panel en los demás tamaños y temas.
Pasaron 983 pruebas del frontend, las tres comprobaciones de rutas y el build local.

**Ficha de cuenta en Genesis.** El enlace del ranking abre la ficha de la cuenta con
indicadores, gráficos, proyectos paginados, oportunidades y acuerdos de esa cuenta.
La ficha conserva el periodo de origen para finanzas y márgenes. Las horas por mes
mantienen sus propios filtros y exportación CSV. Se leen copias guardadas de las fuentes.
Heineken Mexico coincide con la referencia en 19 proyectos, NPS 80 sobre 12 proyectos,
24 procesos ROC activos, facturación de 488K USD, margen bruto de 53.31% parcial y
cobranza de 45.2%. El consumo guardado suma 18,337.41 h frente a 4,165.1 h de la captura.
Dos proyectos AER aportan 14,189.32 h en Genesis y aparecen en cero en la captura.
La comparación de margen coincide en 39 oportunidades, 10 con costos completos y
29 pendientes. El promedio vendido es 52.62%, el real 48.88% y la desviación −2.39 pp.
Queda pendiente cotejar esa diferencia y la revisión visual en navegador.
Pasaron 1424 pruebas del módulo backend y 984 pruebas del frontend. También pasaron
la verificación de rutas, Ruff, mypy, ESLint y la compilación local.

### Trabajo técnico pendiente después de la paridad

G13 conserva las mejoras medidas y no vuelve a desplazar la revisión de pantallas. G8
(sincronizaciones y cuentas de servicio), roles G6b/P1, UAT G11/P2 y PR G12 siguen abiertos.
No activar automatismos de cierre ni nuevas políticas de acceso durante el trabajo visual.
No autoriza despliegues ni push. Una tarea implementada se entrega con pruebas y documentación;
una tarea bloqueada debe señalar exactamente la dependencia externa.

## 2. Estado al 05/11/2026

| Tema | Estado comprobado |
|---|---|
| Dashboard | `C:/beecker_dashboard`, rama `main`. Referencia funcional estable; limpieza de plantillas/JS sin uso en `4ef6d75` y `5b3d7f5` |
| Pruebas del dashboard | Servidor: 3,450 pruebas de tests sin E2E en una corrida (04/11, sin cobertura); Node 473 y E2E 742 son corridas previas, no repetidas en G10e5b |
| Genesis | `C:/Genesis/genesis`, rama `Integracion_Dashboard_Management` subida a `origin` en `a71d186` (05/11; nunca se ha subido a `UAT` ni a `main`). Regla de Héctor: solo se sube a esa rama y nunca el dashboard (`main`, que lleva commits locales sin subir) |
| Avance | 26 de 30 bloques tienen código portado; este conteo no representa aceptación funcional ni visual. La secuencia vigente está en la sección 1. Faltan G8 (sincronizaciones), G11 (carga en UAT) y G12 (PR); G6b (permisos) quedó aplazado al final por decisión del equipo; G10e tiene cotejos parciales documentados y faltan el cierre integral, G10a4 y G10f. Todo exige superusuario y calcula en cada consulta, sin caché |
| Pruebas de Genesis | Última suite del módulo: 1,423 pruebas backend en una corrida sin cobertura; frontend: 974 pruebas en una corrida. Ruff y mypy (252 archivos) válidos. Gates globales con límites de formato/Windows documentados en el traspaso; no se declaran en verde |
| Trabajo previo en Genesis | El commit visual `e28ec5d` (estructura y temas sin datos) lo retiró el usuario con un reset. Solo existe en el reflog local; **no recuperarlo**. La estructura se rehace en G2/G3 |
| Base local de Genesis | `Genesis/db.sqlite3` es solo de desarrollo y está atrasado (37 migraciones de `lin` pendientes). No es referencia de esquema (confirmado por Ulises) |
| Fuente de verdad del esquema Genesis | Sus migraciones (`ai_hub/migrations/`, `lin/migrations/`) y la PostgreSQL de UAT en solo lectura |
| Acceso y roles | Decisión del 05/11: por ahora todo con superusuario; filtros y roles los implementa el equipo después de que prueben la integración completa. Ver sección 6 |
| Preguntas al equipo Genesis | Enviadas a Ulises el 02/11. Ver sección 6 |

## 3. Decisiones de arquitectura

Las marcadas *propuesta* se registran como ADR en Genesis (G2) y pasan por revisión del equipo.

| # | Decisión | Estado |
|---|---|---|
| A1 | Dashboard Management es **un módulo dentro de Genesis**, no un sistema externo. No lee ni escribe tablas de `ai_hub` ni `lin`; usa usuarios y sesión de Genesis | Comunicada a Ulises |
| A2 | Una sola app Django nueva `dashboard_management` en `Genesis/dashboard_management/`, como Lin (ADR 0026). Tablas `management_*` (`db_table` de cada modelo, migración `0003`) en la misma base | *propuesta* |
| A3 | Las 15 apps actuales (`apps/*`, `core/`) se consolidan en subpaquetes de esa app. Migraciones nuevas desde cero; no se copian las 18 actuales | *propuesta* |
| A4 | API bajo `/api/management/`; SPA bajo `/management/...`. Evita chocar con «Dashboard» (`/`) y «Proyectos» (`/proyectos`) de Genesis | *propuesta* |
| A5 | Pantallas reescritas en React dentro de `frontend/src/components/views/management/`. Los cálculos puros de nuestros `model.js` se portan casi tal cual; el render se rehace | *propuesta* |
| A6 | Servicio de frontend `frontend/src/services/managementService.js` sobre `apiClient.js` (sesión, CSRF, `ApiError`) | *propuesta* |
| A7 | Las sincronizaciones (Clockify, Azure DevOps, Sheets, extracción EVA, KPI DM) pasan a **tipos de job** del runner de Genesis (`ai_hub/jobs/`). Los periódicos se reencolan solos con su próxima fecha. Sin hilos en el proceso web | *propuesta* |
| A8 | La caché en archivos (`.cache`) se sustituye por tablas precalculadas propias, creadas con migraciones (el disco del App Service es efímero y hay varios workers) | *propuesta* |
| A9 | El histórico se carga con un comando de importación desde un export verificable, no con una migración ni copiando el SQLite | *propuesta* |
| A10 | Piloto: **KPI DM**. Datos pequeños y ya persistidos (10 periodos, 43 métricas), sin llamadas externas al consultar | *propuesta* |
| A11 | IA: cuando se porten las pestañas de IA, pasar por `ai_hub/llm/`. El proveedor es global (`LLM_PROVIDER`, Gemini); no cambiarlo para el módulo sin acuerdo | Diferido al final |
| A12 | Bandas de costo y tarifas (Sheets) **no** se mezclan con las bandas de carrera de Lin (A1/B2 por puesto) | Firme |

## 4. Normas de Genesis que aplican al módulo

Fuente: `AGENTS.md`, `GOLDEN_PATH.md`, `docs/sdd.md`, `docs/norma/` de Genesis. Checklist para cada PR:

- [ ] **Cero comentarios** en Python y JS propios (lo exige `ai_hub/tests/test_layout.py` y la regla `no-comments` de ESLint). Docstrings y JSDoc solo para API pública.
- [ ] **Cero supresiones**: ni `noqa`, `type: ignore`, `eslint-disable`, `pragma` ni `fmt: off`.
- [ ] `mypy --strict` sobre la app completa (agregarla a `Genesis/Makefile` y a `pyproject.toml`).
- [ ] Cobertura del backend ≥ 80 % combinado (`fail_under`); el piso del frontend no baja.
- [ ] Ruff con las reglas de Genesis (`E F I UP B SIM C4 RUF RET PIE ASYNC T20 DJ`); sin `print`.
- [ ] Logs con `logging.getLogger(__name__)`, evento como mensaje y datos en `extra`; errores al cliente con `error_id` (`exception_handler.py`).
- [ ] Llamadas externas envueltas en `medir_operacion`.
- [ ] Cada endpoint en `docs/reference/openapi.yaml` (regenerar con `scripts/generar-openapi.sh`; `make verify` lo compara).
- [ ] Cada ruta del SPA en `frontend/docs/reference/mapa-de-features.md` (`pnpm verify` lo compara).
- [ ] Migraciones compatibles con el código anterior (el pipeline migra antes de repuntar).
- [ ] Permiso explícito en cada vista (el default de DRF en Genesis es `AllowAny`).
- [ ] Tests herméticos con `--disable-socket`; lo que use locks o `skip_locked`, probado con el marcador `postgres`.
- [ ] Conventional Commits, un concern por commit, tests y documentación en el mismo commit.
- [ ] Dependencias nuevas solo con `uv add` / `pnpm add` y lockfile actualizado.
- [ ] Gates mostrados: `make gate`, `make verify`, `pnpm gate`, `pnpm verify`. Nunca afirmar verde sin correrlos.

Comandos:

```bash
cd /c/Genesis/genesis/Genesis && uv sync --locked && uv run python manage.py migrate
make -C /c/Genesis/genesis/Genesis gate
make -C /c/Genesis/genesis/Genesis verify
cd /c/Genesis/genesis/frontend && pnpm gate && pnpm verify
```

## 5. Brechas del dashboard frente a Genesis

| Tema | Dashboard hoy | Trabajo |
|---|---|---|
| Tamaño | 15 apps, ~77 mil líneas Python, 285 módulos JS | Consolidar en una app (A2/A3) |
| Comentarios y supresiones | 366 líneas `#`, 49 `noqa`/`type: ignore`, 507 líneas `//` en JS | Quitar al portar; el porqué va a nombres, tests o docs |
| Tipado | `mypy` estricto solo en `apps/portal/pages.py` | Tipar estricto lo que se porte (D4) |
| Frontend | Plantillas Django + módulos JS sin compilación, CSP con nonce | React/JSX con Tailwind y Recharts (A5). La CSP la da el Static Web App, no Django |
| Rutas | `/`, `/proyectos/`, `/operativa/`… | Prefijo `/management` (A4) |
| API | 100 endpoints `/api/v1/` con `{data, meta}` | Documentarlos en OpenAPI; mantener contrato |
| Caché | Archivos en `.cache` | Tablas precalculadas (A8) |
| Trabajo largo | Extracción EVA ~68 s; hilos en `apps/portal/services/executive_refresh.py`, `core/utils/parallel.py`, `apps/gmail/services/thread_finder.py` | Jobs del runner (A7). `GUNICORN_TIMEOUT` es 60 s |
| Usuarios y permisos | `apps/access` (capacidades y alcance) | Mapear a grupos de Django o roles de Lin (pregunta P1) |
| Credenciales | `.env`, `key.json`, PAT personal, OAuth de Gmail | Cuentas de servicio en app settings (pregunta P3) |
| Dependencias | `google-api-python-client`, `google-auth`, `Pillow` no están en Genesis | `uv add` con aprobación del equipo |
| Datos | SQLite ~4.22 GB | Export + import verificado (A9, D3, G7) |

## 6. Preguntas abiertas y bloqueos

Enviadas a Ulises (infraestructura) el 02/11. La de permisos va a quien defina el negocio.

| ID | Pregunta | Bloquea | Respuesta |
|---|---|---|---|
| P1 | Quién ve finanzas, todo el portafolio o solo sus proyectos; roles de Lin o grupos nuevos; cómo ligar usuario de Genesis con nombre de DM en Azure | G5 (permisos reales), G9 | Pendiente |
| P2 | ¿~5 GB por entorno en `psql-flx-genesis` (B1ms compartido) o subir de tier? ¿Quién carga el histórico en UAT/PROD y en qué ventana? | G10 | Pendiente |
| P3 | Quién crea cuentas de servicio de Azure DevOps, Clockify y Google, y quién las carga como app settings en UAT/PROD | G8 | Pendiente |
| P4 | Lectura sobre `rg-genesis` y rol PostgreSQL de solo lectura en `genesis_uat_db` | Validar esquema real y app settings (no bloquea el trabajo local) | Ya no hace falta para avanzar (05/11): se trabaja local y los pipelines publican; ver abajo |
| P5 | Dashboard Management son plantillas Django con JS sin compilar (unas 29 mil líneas de dibujo de pantallas). ¿Confirman que se porta como componentes React del SPA de Genesis, reutilizando cálculos y backend, o prefieren embeberlo de otra forma? | Decisión A5 y toda la Fase 5 | Pendiente |

Ya respondido por el código o por Ulises (no volver a preguntar):

- La base local de Genesis no es referencia; mandan las migraciones y UAT.
- UAT tiene `RUN_JOBS_WORKER=true` y `JOBS_RUNNERS=2`; el runner admite reprogramar un job.
- No hay VNet ni restricción de salida en el App Service.
- Los secretos van como app settings (sin Key Vault).
- Existe Blob (`media`, `media-uat`) para archivos como logos.
- La base de Genesis es pequeña (respaldo PROD de 22.4 MB en septiembre).

Sesión de alineación LIN del 05/11/2026 (Héctor con Enrique Badillo y Christian Samano):

- **P4 deja de bloquear.** Enrique (quien conectó la base de LIN) no pidió acceso a la base para ver
  tablas: copió la estructura de Genesis, trabajó local y subió su rama. Al abrir el pull request,
  los pipelines del equipo de Martín publican las migraciones y dan de alta los accesos. Nosotros
  solo escribimos migraciones y modelos en la rama; no hay que leer `psql-flx-genesis` para avanzar.
- **PostgreSQL local, no SQLite.** Su recomendación: trabajar contra PostgreSQL local (licencia
  gratuita) para no hacer después una transferencia de SQLite. Coincide con el paso 1 de G13 (medir
  en PostgreSQL) y con `settings_test_postgres.py` que ya existe en Genesis.
- **La base de LIN no tiene datos útiles para nosotros**: solo nombres de personas y recursos, casi
  nada de proyectos. No hay nada que cruzar con ella por ahora.
- **El código debe pasar los pipelines** (ya están hechos). Ajustar a lo que exigen, sin romperlos.
- **Ramas:** cada quien trabaja en su rama; `features` es la que se publica en UAT. Nuestra rama
  `Integracion_Dashboard_Management` ya parte de `features` y `features` no tiene nada que no esté
  en ella (0 commits detrás, verificado el 05/11).
- **Decisión del equipo (Héctor, 05/11/2026): los roles y filtros por usuario van al final.** Por ahora
  no se toca nada de roles: todo sigue con el alcance provisional de superusuario. Primero se
  termina la integración completa, la prueban y confirman que todo se ve y funciona; después el
  equipo implementa filtros y roles. G6b y P1 quedan aplazados hasta entonces, y no hay que
  construir ni proponer permisos nuevos antes. La integración debe conservar las vistas, URLs
  (prefijo `/management`, A4) y comportamiento del dashboard tal cual.
- **Pendiente con Martín y Andrés Arenas** (los cuatro que meten código a Genesis): una sesión para
  alinear pipelines y cómo se asignan los tipos de usuario.
- **Usuarios y roles, lo que ya se ve en el código** (sin preguntar): Genesis usa el `User` y los
  `Group` estándar de Django. Lin tiene aparte `Integrante.rol` (talento, am, dm, lider_operativo,
  coo, admin; ADR 0023), independiente de los grupos y válido solo para Lin. Las capacidades del
  dashboard (`apps/access/models.py`) ya se registran como permisos de Django asignables a grupos,
  así que G6b puede hacerse con permisos de Django sin esperar a Lin. Falta decidir P1: quién ve
  finanzas y cómo se liga el usuario con el nombre del DM en Azure.

## 7. Fases y tareas

Las tareas D se hacen en el dashboard y las G en Genesis (rama local, sin push hasta que el usuario lo pida).

### Fase 1 — Preparar el dashboard (no bloqueada)

| ID | Tarea | Depende | Estado | Responsable | Terminado cuando |
|---|---|---|---|---|---|
| D1 | **Congelar contratos de API**: por cada endpoint del piloto y de cada bloque, guardar respuesta JSON con datos fijos (`tests/contracts/<pantalla>/*.json`) y un test que la compare | — | terminado | Héctor (con Claude) | Solo KPI DM por ahora: `tests/contracts/test_kpis_dm_contract.py` guarda 7 respuestas completas en `tests/contracts/kpis_dm/` (5 consultas y 2 errores); alterar una cifra del JSON hace fallar la prueba. Falta repetir el patrón en las demás pantallas al portarlas |
| D2 | **Separar servicios puros**: que los cálculos de cada pantalla se llamen sin request, caché ni vistas (entrada → salida tipada) | — | terminado | Héctor (con Claude) | Solo KPI DM: `apps/portal/services/kpi_screen.py` (`build_kpi_context`) no usa request, reloj, base ni DRF; `views.kpi_context` es un adaptador. Los 7 contratos de D1 no cambiaron, 20 pruebas nuevas sin cliente HTTP, 2955 de servidor y 28 e2e de KPIs en verde |
| D3 | **Comando de exportación** `export_for_genesis`: tablas propias a JSONL por tabla, con conteos y SHA-256 en un manifiesto | — | terminado | Héctor (con Claude) | `manage.py export_for_genesis --group kpi --out tmp/...` y `--verify`: JSONL por tabla con manifiesto (filas, columnas, llaves foráneas y SHA-256); rechaza destinos dentro del repo (salvo `tmp/`) y tablas excluidas; 28 pruebas. Corrida real sobre el grupo `kpi`: 17 extracciones, 10 periodos, 10 observaciones y 43 métricas, verificado. Los grupos `clockify`, `azure`, `catalogos`, `eva`, `hojas` y `acuerdos` existen y están probados con datos de prueba, pero no se han exportado de la base real (la de Clockify y Azure es grande) |
| D4 | **Tipado estricto y sin supresiones** en los servicios que se portan (empezar por KPI DM) | D2 | terminado | Héctor (con Claude) | Solo KPI DM: `kpi_screen.py` pasa `mypy` estricto, sin `noqa` ni `type: ignore`. Los módulos de los que depende (`kpi_eva`, `kpi_history`, `kpi_quarterly`, `kpi_dm_store`) no se revisaron en estricto |
| D5 | **Sincronizaciones como funciones idempotentes** sin hilos: `sync(rango, cursor) -> resultado` reutilizable por un handler de job | D2 | pendiente | — | Tests de reintento e idempotencia; sin `threading` en la ruta |
| D6 | **Inventario de colores** por pantalla (literales de `pages/*.css`) → lista de tokens del módulo para claro y oscuro | — | terminado | Héctor (con Claude) | [diseno-modo-oscuro.md](diseno-modo-oscuro.md): 5,885 usos y 3,339 valores agrupados en 14 funciones; 30 tokens `--mg-*` con valor claro y oscuro y tabla de traducción |

### Fase 2 — Esqueleto en Genesis (no bloqueada, local)

| ID | Tarea | Depende | Estado | Responsable | Terminado cuando |
|---|---|---|---|---|---|
| G1 | Sincronizar la rama local con `origin/UAT`; `uv sync --locked`, `migrate`, `pnpm install --frozen-lockfile` | — | terminado | Héctor (con Claude) | Rama al día con `origin/UAT`; `uv sync --locked`, `migrate` y `pnpm install --frozen-lockfile` sin errores |
| G2 | App `dashboard_management`: `apps.py`, `urls.py` en `/api/management/`, `INSTALLED_APPS`, Makefile/pyproject (mypy, cobertura), ADR nuevo, fila en `structure-deviations.md`, endpoint `ping` con permiso de sesión | G1 | terminado | Héctor (con Claude) | `c2170d0`: app, `ping/` autenticado, ADR 0030, desvío, OpenAPI; 3 + 2 pruebas nuevas, mypy estricto limpio, 91.6 % de cobertura |
| G3 | Módulo SPA: ruta `/management` con `PrivateRoute`, ítem en `navigation.js`, layout propio, tokens del módulo claro/oscuro enlazados a `theme.css`, mapa de features | G1, D6 | terminado | Héctor (con Claude) | `a471580`: ruta, menú y vista; 6 pruebas Vitest; verificado en claro, oscuro, sistema y 390 px (ver `odd/tasks/dashboard-management.md` en Genesis) |
| G4 | Servicio `managementService.js` sobre `apiClient.js` y manejo de carga, vacío, error con `error_id` y reintento | G3 | terminado | Héctor (con Claude) | `070ab65`: `managementService` (ping y lectura con parámetros), hook `useConsulta` y `EstadoDeConsulta` (cargando, vacío, error con `error_id` y reintento; descarta respuestas tardías); 27 pruebas Vitest, cobertura y build en verde |

### Fase 3 — Piloto KPI DM

| ID | Tarea | Depende | Estado | Responsable | Terminado cuando |
|---|---|---|---|---|---|
| G5 | Modelos `DmKpiPeriod/Observation/Metric` en la app, comando de importación desde D3 y endpoint de lectura con el mismo contrato que D1 | G2, D1, D3, D4 | terminado | Héctor (con Claude) | Genesis `e32c1f0` y el commit de G5: modelos y migración, lectura de capturas, cálculo, `GET /api/management/kpis-dm/` e `importar_kpis_dm` (verifica SHA-256 sin distinguir CRLF, carga atómica, llaves conservadas). Paridad: 6 respuestas del dashboard sobre el mismo escenario coinciden campo por campo (`tests/contracts/kpis_dm_db/` aquí y `dashboard_management/tests/datos/` allá). 95 pruebas del módulo y 99 % de cobertura. Permisos aún solo de sesión (P1). Con datos reales: el paquete de `tmp/genesis-export-kpi` importado en una base desechable de Genesis devolvió lo mismo que el dashboard en 3 consultas, sin diferencias |
| G6 | Pantalla KPI DM en React: año único, mes, multiselección de DMs, tablas, tendencia y glosario; claro y oscuro | G4, G5 | terminado | Héctor (con Claude) | Genesis, commit de G6: filtros (mes, año y selector global de DMs), tarjetas, tabla por DM, gráfica, históricos mensual y trimestral y glosario, con estado en la URL. 633 pruebas de Vitest, lint, cobertura y build en verde. Comprobada en el navegador con los datos reales importados (corte 29/10/2026: C 66.7 %, TP 9) en claro y oscuro y a 390 px. Pendiente: contraste AA sin medir, DMs sin enlace al detalle (esa pantalla no existe en Genesis) y permisos (G6b) |
| G6b | Permisos reales del piloto | G6, P1 | aplazado al final por decisión del equipo (05/11) | — | Pruebas sin sesión, sin permiso y con permiso |

### Fase 4 — Fuentes y trabajos

| ID | Tarea | Depende | Estado | Responsable | Terminado cuando |
|---|---|---|---|---|---|
| G7 | Modelos de datos base (clientes, personas, proyectos, Clockify, Azure) e importación por lotes desde D3 | G5 | terminado | Héctor (con Claude) | Genesis, commit de G7: 23 modelos (migración `0002`), `importar_datos_dm` por subconjuntos y por lotes, y 110 pruebas del módulo. Con datos reales (catálogos, hojas, EVA y Clockify, 2.4 GB) en SQLite: 202 s de carga y diferencias cero en 536,344 entradas, 4,498 grupos mes x proyecto, 1,939,720,091 segundos y los demás conteos. Azure con datos reales también idéntico (227,782 work items, 781,913 revisiones; el exportador perdía los microsegundos y se corrigió). Pendiente: medir en PostgreSQL (P2), acuerdos y logos |
| G8 | Tipos de job de sync (Clockify, Azure DevOps, Sheets) con D5, reencolado periódico y candados | G7, D5, P3 | bloqueado | — | Reintento, idempotencia, lease y reinicio probados con marcador `postgres` |

### Fase 5 — Resto de pantallas

Orden recomendado; cada bloque repite: contrato D1 → servicio portado → endpoint → pantalla React → ambos temas → evidencia.

| ID | Bloque | Depende | Estado |
|---|---|---|---|
| G9 | EVA1 y Summary (inventario, cortes, iteraciones) | G7 | terminado (G9a-G9e), con paridad con datos reales en SQLite |
| G10a | Operativa, capacidad, facturabilidad, inversión | G7 | en curso, ver el desglose |
| G10a0 | Motor GSE (horas del mes por área, persona y categoría desde Bandas/rol, CatalagoProyectos y las horas guardadas de Clockify) | G7 | terminado: paridad con el contrato; sin endpoint |
| G10a1 | Facturabilidad general, por especialidad y por recurso (mes y año sobre GSE) | G10a0 | implementado localmente; general coincide en 12 periodos y Especialidad/Recurso en 9 consultas sobre el mismo GSE real. Roles y estado de plantilla conservados; revisión visual clara/oscura a 1440, 390 y 320 px; gates completos pendientes |
| G10a2 | Inversión (etiquetas de inversión y proyectos EVA sobre las horas guardadas) | G10a0 | piloto local con desglose por recurso/proyecto, búsqueda, orden, páginas, CSV y regreso desde el proyecto. Resumen y desglose coinciden en tres escenarios sobre los mismos registros; probado en ambos temas a 1440, 390 y 320 px. 25 de 186 proyectos sin cobertura histórica completa; paridad de extracción y gates completos pendientes |
| G10a3 | Capacidad (diaria y por proyecto) | G7 | implementado localmente; paridad completa en septiembre, octubre y noviembre 2026; gates completos pendientes |
| G10a4 | Centro Operativa (EVA, facturabilidad, capacidad e inversión) | G10a1-G10a3 | Composición, cartera/salud, gráfica/meta, inversión por DM y G10a4e1 detalle base conectados. Filtros conservados y cargas independientes sin repetir portada. G10a4e2a inversión específica DM conectada bajo demanda, incluidos suspendidos. 1,268 backend/93.22 %, 864 frontend y build. Catorce escenarios de inversión sin errores/desborde. Cuatro DM/121 proyectos ro: un DM completo y tres pendientes por cobertura. G10a4e2b riesgos activos conectado bajo demanda, fuentes Azure/AER separadas y cobertura explícita. 1,278 backend/93.26 %, 869 frontend. G10a4e3a cálculo de presupuesto mensual con siete contratos originales y cotejo de 187 proyectos sin diferencias. G10a4e3b selección histórica local validada, cuatro DM/38 candidatos sin diferencias con el original. G10a4e3c horas locales de seis meses y presupuesto compuestos con cobertura. G10a4e3d API/UI del histórico conectadas bajo demanda: gráfica, resumen y desglose. 1,307 backend/93.23 %, 876 frontend. Catorce escenarios visuales sin errores/desborde. G10a4f1 revisión integral: salud del detalle DM conectada sin nuevas consultas y matriz de remanentes registrada. Frontend 881. G10a4f2a filtros/CSV visibles conectados sin nuevas consultas, frontend 888. G10a4f2b inversión/riesgos compartidos con tabla y CSV de quince campos, sin consultas duplicadas; frontend 895. G10a4f2c1 cuenta enlazada por catálogo único/alias, iniciales y navegación verificadas. Backend 1,313/93.25 %, frontend 900. Logos reales pendientes del catálogo/activos de G7. G10a4f3 controles/CSV mensual terminados: búsqueda, servicio, orden y páginas de diez; totales/porcentaje/CSV del mes completo. Frontend 909, ocho escenarios visuales y diez cotejos originales sin diferencias. G10a4f4 comparación de presupuesto/consumo y controles horas/%/rango conectados, con selección del desglose sin red adicional. Frontend 915; diez escenarios de navegador y diez cotejos originales sin diferencias. G10a4f5 recorrido conjunto validado; corregida pérdida del histórico al filtrar cartera y restauradas señales visuales de avance/ETC/días. Frontend 919 y doce escenarios conjuntos sin errores/desborde. G10a4f6 cotejo integral local completado: 24 DMs/187 proyectos, ocho selecciones y 144 meses-DM sin diferencias en campos verificados contra originales. Inversión completa en 12 DMs; 172 bloques Azure pendientes porque no se configuró identidad de historial, y doce inversiones pendientes por meses 2024/rangos. Parcial por logos G7, identidad/cobertura G8 y validación PostgreSQL/UAT/permisos. Siguiente trabajo implementable: revisión y remanentes G10e. Gates globales con límites ajenos documentados |
| G10b | EVA2/EVA3/EVA4 | G7 | terminado: EVA2 cubierta por EVA 1 (misma población al corte de hoy); EVA-04 y EVA 3 con paridad con datos reales |
| G10c | Business Overview, financiera, costos, márgenes, comercial | G7 (P1 solo decide quién ve cada pantalla; mientras tanto, superusuario como en los pilotos) | terminado en su alcance local; sin caché ni permisos reales |
| G10c0 | Motor de costos por proyecto (`revenue_costs`: IDs de DataRevenue y MPB, banda vigente por persona con Master rates, horas de Clockify por tarifa, AER/ROC por mes) | G10a0 | terminado: 152 de 152 IDs idénticos con datos reales, CR compartidos incluidos |
| G10c1 | Costos por cuenta y proyecto (`costos_revenue`, ingreso por proyecto) | G10c0 | terminado: endpoint con paridad y pantalla, sin caché |
| G10c2 | Márgenes por oportunidad (`margins_screen`, `opportunity_profitability`) | G10c1 | terminado: 173 oportunidades idénticas con datos reales, endpoint y pantalla |
| G10c3 | Financiera (`financial_cache`, bandas del mes o la última válida del año) | G10c0 | terminado: ingreso, rentabilidad mensual y 42 cuentas idénticas con datos reales, endpoint y pantalla |
| G10c4 | Comercial (`commercial*`, `executive_commercial`) | G10c3 | terminado: 1589 oportunidades idénticas con datos reales, endpoint y pantalla; sin tipo de cambio externo |
| G10c5a | Business Overview: finanzas, rentabilidad mensual, comercial y cuentas | G10c1-G10c4 | terminado: endpoint y pantalla, con operaciones en null |
| G10c5b | Business Overview: operaciones (población 2026, consumo, avance, ETC, FTE y facturabilidad global) | G10c5a | terminado en su alcance local, ver G10c5b1–G10c5b3 |
| G10c5b1 | Fuentes de KPI: MPB AER/T&M y bloques de Historico_Proyectos A:J (`kpi_sources`), periodo operativo desde Discovery OP (`ixb_history`, reglas de estado y fechas de `ixb_rules`) y población anual (`executive_population`) | G10c5a | terminado: 110 proyectos del ejercicio idénticos con datos reales; sin endpoint |
| G10c5b2 | Consumo por proyecto con las reglas de nomenclatura IXB/RaaS/SaaS (`calculate_exact_burn`, `project_nomenclature`, `belongs_to_nomenclature`) y horas de inversión operativa | G10c5b1, G10c0 | terminado: 110 proyectos con el mismo consumo con datos reales; sin endpoint |
| G10c5b3 | Resumen de operaciones (presupuesto, avance, ETC, FTE, facturabilidad por horas) y facturabilidad global por capacidad (reutiliza G10a1) | G10c5b2 | terminado: resumen idéntico con datos reales, endpoint y bloque en Business Overview |
| G10d | Cuenta y Horas por mes (CSV, regreso a cuenta) | G7 | piloto local para superusuarios; Horas por mes coincide en 53 IDs y sus celdas en 3 cuentas (sep–oct 2026); navegación Cuenta → Proyecto → pestañas → Cuenta verificada en claro y oscuro a 1440, 390 y 320 px; permisos P1 y gates completos pendientes |
| G10e | Detalle de proyecto y pestañas (AER/IXS, RAID, Azure, recursos) | G7, G8 | piloto local de lectura para superusuarios, con API/pantallas y fuentes manuales ya copiadas. Cotejos reales: Acciones/Cliente/Comunicación 176 proyectos; Planeación 176 y RAID AER 15; Ejecutivo AER 12 completos y muestra IXS 15; Recursos IXS 15 casos/4,993 registros, más 160/78 asignaciones. Esfuerzo ampliado a 260 cortes/periodos sin diferencias (G10e6c). G10e7a añade lector de evaluaciones AER existentes con siete contratos originales; G10e7b conecta API/pantalla Recursos AER, sin alterar IXS; copia de AER_Evaluaciones todavía ausente. Siguen pendientes escrituras, importación de evaluaciones por plantilla oficial, paridad integral del detalle y permisos por rol |
| G10e1 | Planeación manual AER/IXS en la pestaña del proyecto | G7 | lectura implementada: actividades, hitos, métricas, compromisos y vacaciones. Cuatro contratos y revisión visual clara/oscura; fuentes copiadas y cotejo real de 176 proyectos sin diferencias en G10e5f. No modifica iteraciones Azure ni fuentes. Escrituras y permisos por rol pendientes |
| G10e2 | Gestión RAID por servicio | G7 | lectura implementada: IXS Risk/Issue/Opportunity y AER_Riesgos, sin escribir fuentes. Contratos y cotejo IXS de 12 proyectos/61 registros; AER_Riesgos copiada y 15 proyectos cotejados sin diferencias en G10e5f. Paridad integral G10e y escrituras pendientes |
| G10e3 | Panel Azure general | G7, G10e2 | implementado localmente: copia completa compartida con RAID, avance Dev/QA, To Be/CR, seguimiento, filtros y agrupaciones; cuatro contratos idénticos al dashboard. Con datos reales coinciden 12 proyectos y 1,554 Work Items. Solo lectura y superusuario; claro/oscuro a cuatro tamaños. Resumen ejecutivo y paridad integral del detalle pendientes |
| G10e4a | Motor del Resumen Ejecutivo AER/T&M | G7 | terminado como motor puro: KPIs de horas, tiempo, salud y alertas idénticos al original en 13 escenarios; 15 pruebas nuevas, suite de módulo 533 y cobertura 90.57 %. No conectado a endpoint/pantalla ni cotejado con horas reales; lectores y fuentes siguen en G10e4b |
| G10e4b | Fuentes y pantalla del Resumen Ejecutivo | G10e4a, G10e1, G10e2 | lectura conectada por familia con disponibilidad explícita. AER: doce resúmenes/9,159 entradas idénticos al original; tres fuentes incompletas diagnosticadas en G10e5g. IXS: quince muestras sin diferencias; 139/160 completos, diez presupuestos y once paneles Azure pendientes. Resto del detalle y G8 siguen pendientes; no usar Burn EVA como sustituto |
| G10e4b1 | Lectura local de horas y tarifas del Ejecutivo | G10e4a | terminado como dependencia: conversión original de Clockify, zona México, tarifas Banda salarial/Master rates y cobertura mensual completa; sin endpoint/UI. Exige proveedor y rango ya resueltos; CR bloqueado hasta conectar su selección de tareas |
| G10e4b2 | Ficha Proyectos/MPB y rango original del Ejecutivo | G10e4b1 | terminado como dependencia: prioridad Proyectos, respaldo MPB por servicio, presupuesto unido, fechas extremas, aviso de faltantes y rango completo con alias AER/TYM o histórico CR. 22 contratos sintéticos originales y 28 pruebas nuevas; no conectado a API/UI ni validado con proyectos reales |
| G10e4b3 | Reporte local resuelto de Clockify y CR compartidos | G10e4b2 | terminado como dependencia: resolución original con vínculos manuales, catálogo único, rango completo, tarifas originales y filtro de tareas CR, con contratos originales; sin API/UI ni cotejo real integral |
| G10e4b4 | Servicio y endpoint del Ejecutivo AER | G10e4b3 | terminado como servicio: ficha, reporte y secciones manuales con disponibilidad explícita; resumen original de acciones, KPIs completos o parciales verificados. Salud/alertas sin confirmar cuando faltan fuentes. Endpoint propio vista=ejecutivo y superusuario; pantalla e IXS pendientes |
| G10e4b5 | Pantalla Ejecutivo AER/T&M | G10e4b4 | implementada localmente: seis indicadores, salud por dimensión, alertas, seguimiento y fuentes desplegables; 10 pruebas nuevas, 785 frontend y build. Claro/oscuro a 1450/1000/768/390/320 px, teclado y fuentes ausentes, sin desborde. Cotejo real e IXS pendientes |
| G10e4c1 | Motor puro de etapas, avance y riesgo IXS | G10e4b5 | implementado con paridad original: lectura de etapas A:I, hitos, reanudaciones, progreso por fechas limitado por WI, ritmo y umbrales de riesgo. 55 contratos originales y 61 pruebas nuevas; sin conectar a endpoint/UI ni cambiar estados actuales |
| G10e4c2 | Fuentes y pantalla del Ejecutivo IXS | G10e4c1 | en curso (Codex): G10e4c2a porta hitos/resumen y G10e4c2b porta detalle de recursos/costos y bandas; G10e4c2c conecta horas locales por nomenclatura y G10e4c2d coordina el detalle con Recursos/bandas; G10e4c2e conecta ficha de respaldo/contexto A:I y G10e4c2f conecta conteos WI locales; G10e4c2g conecta riesgos/pendientes originales y evidencia Azure de suspensión; G10e4c2h ensambla el resumen con disponibilidad/estado Azure actual; G10e4c2i conecta el endpoint protegido; G10e4c2j conecta la pantalla; G10e4c2k coteja 15 resúmenes reales y disponibilidad de 160; la paridad integral de todas las pestañas sigue pendiente. Estado Suspendido actual solo con evidencia Azure vigente; no conectar el histórico legado como sustituto |
| G10e4c2a | Hitos y ensamblador puro del Ejecutivo IXS | G10e4c1 | implementado con paridad original: hitos/historia/adicionales, aislamiento A:I y resumen completo de avance, presupuesto, recursos y riesgos. Sin lecturas de fuentes reales ni cambios a endpoint/pantalla; lectores y disponibilidad siguen pendientes |
| G10e4c2b | Detalle de recursos y costos IXS | G10e4c2a | implementado como dependencia: motor original de asignaciones, horas facturables/no facturables, costos por banda, roles/áreas e insights; lector local de bandas con ausencia explícita. 38 contratos originales y 45 pruebas nuevas; sin conectar fuentes de horas, API ni pantalla |
| G10e4c2c | Horas locales del detalle IXS por nomenclatura | G10e4c2b | implementado: filtro original de tareas/etiquetas por S#/CR#, servicio e ID base; lector local sobre reporte verificado con errores de cobertura explícitos. Sin modificar atribución EVA, API ni pantalla |
| G10e4c2d | Coordinador local del detalle IXS | G10e4c2c | implementado: ficha exacta o respaldo suministrado, Recursos/bandas y reporte local; conserva reporte completo para resumen y detalle filtrado S#/CR#, una sola carga de horas. Copias ausentes propagan indisponibilidad; sin API/UI ni cambios a otras apps |
| G10e4c2e | Ficha de respaldo y contexto histórico IXS | G10e4c2d | implementado: Proyectos primero, MPB unido y fechas del histórico como respaldo original, crudos y filas A:I aisladas; copias ausentes/inválidas explícitas y notas de faltantes, sin inferir estado actual |
| G10e4c2f | Conteos locales de WI del Ejecutivo IXS | G10e4c2e | implementado: selección original por nomenclatura/etapa y servicios, pares cerrados/total y metadatos del panel completo compartido; rechaza copia ausente, incompleta o truncada, sin cambios a EVA ni RAID |
| G10e4c2g | Seguimiento y evidencia de suspensión IXS | G10e4c2f | implementado: Riesgos/Pendientes_Minutas exactos con copia requerida y top cinco original; evidencia RSP/RCP activa por alcance exacto desde panel completo sin truncar. No establece estado global ni infiere suspensión del histórico |
| G10e4c2h | Ensamblador local del resumen IXS | G10e4c2g | implementado: fuentes coordinadas una vez por petición, disponibilidad por sección y resumen parcial explícito; conserva cálculos originales, recalcula salud desde cierre/suspensión Azure por alcance. Sin conexión a API/UI todavía |
| G10e4c2i | Endpoint Ejecutivo IXS | G10e4c2h | implementado: despacho por familia en la ruta existente protegida, proyecto persistido, serialización y secciones parciales explícitas; AER intacto. OpenAPI generado coincide. Pantalla IXS todavía pendiente |
| G10e4c2j | Pantalla Ejecutivo IXS | G10e4c2i | conectada: seis indicadores, avance/consumo, etapas/historial, áreas/recursos y riesgos/pendientes; fuentes parciales y controles accesibles. 11 pruebas nuevas, 796 frontend, lint/build pasan; claro/oscuro a cinco anchos y texto 200 %. Prueba previa actualizada con autorización del usuario. Falta cotejo real integral |
| G10e4c2k | Cotejo real del Ejecutivo IXS | G10e4c2j | validación local de solo lectura: 14 hojas idénticas por SHA-256; 15 resúmenes/detalles y 5,195 entradas coinciden con el original. 160 consultas disponibles, ninguna completa por faltar Pendientes_Minutas; 10 presupuestos sin informar y 11 paneles Azure truncados. Sin modificar datos ni reglas |
| G10e5a | Cotejo de Seguimiento/Cliente y Comunicación original | G10e4c2k | 175 proyectos auditados: 11 hojas declaradas en origen pero sin copia local, por lo que falta cotejo real de contenido. Comunicación restaurada al contrato original (fechas/texto, Importante, ID exacto), con 29 contratos; validación de copia sin datos inventados. Sin actualizar fuentes |
| G10e5b | Preparar copias manuales del dashboard | G10e5a | comando sync_project_sheets: inspección local predeterminada y carga solo con --aplicar/--hoja; 12 fuentes admitidas, validación previa, candado y publicación atómica sin borrado. Flujo habitual intacto. Descarga real pendiente; fusión acotada preparada en G10e5c |
| G10e5c | Fusión de copias manuales por nombre en Genesis | G10e5b | Comando importar_hojas_proyecto_dm preparado: inspección predeterminada, escritura explícita y atómica, protección de fecha/concurrencia, IDs locales y fuentes ajenas intactos. Descarga/importación real y cotejo siguen pendientes |
| G10e5d | Carga local y cotejo de hojas manuales | G10e5c | Doce copias y 18 registros descargados en 13.78 s e importados en SQLite local Genesis. Las 14 fuentes anteriores intactas; 176 proyectos cotejados en Acciones/Cliente/Comunicación sin diferencias; 142 pruebas focalizadas. Revalidar Ejecutivo IXS y resto de G10e |
| G10e5e | Revalidar Ejecutivo IXS con pendientes disponibles | G10e5d | 160 disponibles/139 completos; 10 sin presupuesto y 11 con Azure parcial. Quince resúmenes/5,195 entradas y seguimiento de los 160 coinciden con el original; 225 pruebas focalizadas. Resto de G10e pendiente |
| G10e5f | Cargar y cotejar Planeación/RAID manual | G10e5e | Cuatro fuentes opcionales, 109 registros cargados en 13.29 s; 176 Planeación y 15 RAID AER sin diferencias. Se conservan 26 copias previas. Diez pruebas nuevas por repo; Genesis 1,166/92.31 %. Siguiente: Ejecutivo AER y tres fichas/reportes faltantes |
| G10e5g | Cotejar Ejecutivo AER completo | G10e5f | Doce resúmenes/9,159 entradas sin diferencias en ficha, rango, proveedor, KPIs/salud/alertas y fuentes manuales. Tres pendientes confirmados en origen: CSD.001 sin mayo–julio 2024; CSD.002/.004 sin ficha/rango. Genesis 65 pruebas y dashboard 49 contratos; siguiente Esfuerzo/Recursos |
| G10e6a | Lectura protegida de asignaciones IXS | G10e5g | Brecha detectada: Recursos conserva solo piloto de horas. Nuevo vista=asignaciones conserva contrato original, sin escrituras; 160 proyectos/78 filas idénticas. Seis contratos y doce pruebas nuevas; Genesis 1,178/92.41 %. Frontend pendiente G10e6b |
| G10e6b | Recursos IXS con asignaciones y horas del ID | G10e6a | UI conectada con modelo original, estados parciales y alertas; conserva horas EVA debajo. Quince casos/4,993 registros idénticos; 1,183 backend/92.43 %, 807 frontend, build y diez combinaciones visuales pasan. Siguiente Esfuerzo; AER/evaluaciones y edición pendientes |
| G10e6c | Esfuerzo por corte y periodo MPB | G10e6b | 260 consultas sobre cinco cortes, quince bloques IXS y veintiún IDs AER/T&M sin diferencias con EVA original; 187 disponibles y desgloses coherentes, pendientes explícitos. Diez pruebas nuevas; 1,193/92.94 %. Sin cambios de fórmulas. Siguiente Centro Operativa G10a4 |
| G10e7a | Lectura local de evaluaciones AER existentes | G10e6c | implementado como dependencia: siete contratos originales y doce pruebas nuevas; lector conserva puntaje/categoría, orden, duplicados e ID exacto. 1,325 pruebas/93.37 %, ruff/mypy 230 archivos. Fuente ausente en copia local (608 IDs AER/TYM), sin contenido real cotejable. Sin conectar API/UI; siguiente G10e7b, plantilla y escrituras siguen diferidas |
| G10e7b | API/pantalla Recursos AER/T&M de lectura | G10e7a | implementado localmente: evaluaciones y fuentes de personas, selección, dimensiones, histórico, distribución y tabla, junto a horas previas. Cuatro contratos JS originales; cinco pruebas backend/diez frontend nuevas, anteriores intactas. 1,330/93.38 % backend, 929 frontend, lint/tipos/build/OpenAPI pasan. Dieciséis escenarios claro/oscuro 320–1440 px sin errores/desborde. 608 IDs locales con fuente ausente explícita. Contenido real, edición/importación y permisos por rol siguen pendientes; siguiente revisión conjunta G10e7c |
| G10f | Pestañas de IA vía `ai_hub/llm` | G10e, A11 | parcial. Piloto de análisis agregado validado por el endpoint con proveedor simulado en 16 proyectos locales (G10f1). Pendientes el proveedor real, el historial y los demás flujos originales · 05/11: motor de hechos y validación de "preguntar" portado y con contrato (G10f2, `ia_hechos.py`, `ia_seleccion.py`). **Pausado aquí:** la llamada al modelo no puede quedar idéntica sin tocar `ai_hub/llm` (no permite temperatura 0 ni elegir el modelo; resuelve por rol) y no se modifican otros módulos. Para seguir hace falta que el equipo de `ai_hub` acepte esa opción o autorice otra vía (A11); además el contexto original se arma en el navegador con siete paneles |

Desglose de G9 (EVA1). G8 solo hace falta para actualizar datos; EVA1 lee cortes guardados, así que puede avanzar con G7.

| ID | Paso | Estado |
|---|---|---|
| G9a | `apps/portal/services/eva1_screen.py` (`build_eva1_screen(cut, manager, service)`): el contexto de la página sin petición ni plantilla; `views.eva1` solo lee `corte`, `manager` y `service` y lo pinta. 387 pruebas de EVA, acceso y refresco en verde, ruff y mypy limpios | terminado |
| G9b | Escenario sintético de EVA1 y contrato JSON: `tests/contracts/test_eva1_contract.py` guarda en `tests/contracts/eva1_db/` cinco cuerpos (corte por omisión, con DM, con servicio, DM sin proyectos y corte anterior) y el paquete de exportación (`EvaExtraction`, `EvaAzureSource`, `EvaScopeSnapshot`). Seis fuentes: cuatro abiertas (horas repartidas entre sprint y CR con una entrada automática, sin Clockify, suspendida), una cerrada y confirmada, una AER y una posterior al corte; las tres últimas no deben aparecer. Verificado: S1 con 120 h de 200 (60 %), CR1 con 50 h de 40 (125 %, 5 días tarde), T 75 % y C 25 %. Nota: un alcance sin etapa Discovery no tiene fecha de inicio y queda fuera, por regla (Start = Discovery). 1,809 pruebas de contratos y portal en verde | terminado |
| G9c | Portar a `dashboard_management` los cálculos que alimentan el contexto, sin cambiar reglas (sección 9). G9c1 terminado: `eva_iteraciones`, `eva_horas` y `eva_totales`. G9c2: `eva_vista`. G9c3: `eva_clockify`, `eva_metricas`, `eva_inventario` y `eva_pantalla`, con paridad en los cinco cuerpos de `eva1_db/`. G9c4: `eva_motor` y `eva_historia` (`build_row`, `metric_rows`, `attach_history` con su caché); `test_eva1_historia_contract.py` suma un flujo de 15 revisiones y tres cuerpos con historia, idénticos en Genesis; 222 pruebas del módulo. Pendiente de G9d: variable de entorno con la identidad del flujo y `EVA_MONTHLY_CLOSES_ENABLED` | terminado |
| G9d | `GET /api/management/eva1/` con `corte`, `manager` y `service`; paridad con el contrato de G9b y G9c4. Terminado: la API devuelve los seis cuerpos del contrato (por omisión, con DM, con servicio, DM sin proyectos, corte anterior y con historia); variables `EVA_MONTHLY_CLOSES_ENABLED` y `EVA_AZURE_FEED_IDENTITY`; OpenAPI y referencias al día; 17 pruebas de la API | terminado |
| G9e | Pantalla React de EVA 1 en `components/views/management/eva/`: filtros (corte, DM, servicio), tarjetas TP, Suspendidos, T y C, pivotes por DM, tabla de 27 columnas con orden, búsqueda y CSV, claro y oscuro. Verificada en el navegador (AA en 231 textos por tema, sin desborde a 390 px) y con 659 pruebas de Vitest. No están los menús de filtro por columna ni el filtro de fechas del dashboard | terminado |

### Fase 6 — UAT

| ID | Tarea | Depende | Estado |
|---|---|---|---|
| G13 | Reestructura de datos del módulo (ver plan G13 abajo): medir, agregar y tipar solo lo que lo justifique | G10 y PostgreSQL local para la medición. Agregados sujetos a G8/P3 | en curso; lecturas y procesamiento local optimizados y cotejados |
| G14 | Paridad visual de las pantallas con el dashboard (claro primero, luego oscuro), por pantalla y con capturas lado a lado | G10 | propuesto (05/11) |
| G11 | Importación completa en UAT con respaldo y reversión; cierres KPI intactos | G9–G10, P2 | bloqueado |
| G12 | PR de `Integracion_Dashboard_Management` a UAT con gates y evidencia; revisores Talin y Ulises | G11 | pendiente |

### Plan G13 — datos del módulo (en curso, 05/11/2026)

Objetivo: que las pantallas pesadas carguen rápido sin cambiar ningún cálculo. Se hace **después de
terminar G10 y antes de G11**, porque un cambio de tablas obliga a reimportar y a repetir cotejos.

Lo medido (SQLite local, una llamada): Financiera 10.6 s, Costos 9.8 s, Operaciones 9.3 s,
Capacidad 6.8 s, Facturabilidad 5.3 s, EVA1 5.0 s, EVA-04 4.0 s. En Costos el perfil muestra que el
tiempo está en leer horas de Clockify por proyecto y mes (unas 1 560 consultas y 150 000 filas
convertidas una a una) y en releer hojas completas guardadas como JSON (305 lecturas). El índice
`(project_id, month)` de `ClockifyTimeEntry` ya existe, así que el problema es el número de
consultas y la conversión, no la falta de índice. Leer cada hoja una sola vez por petición ganó
apenas 1 s de 10 y se descartó.

Pasos, cada uno con su propio cotejo de 0 diferencias antes y después:
1. **Medir en PostgreSQL local**: primera muestra ejecutada. Costos 10.85 s y Financiera 11.55 s,
   cada una con 1,563 lecturas de entradas Clockify. Operaciones 8.41 s. Un `EXPLAIN` de la lectura
   por proyecto y mes usa el índice. Estos tiempos son locales y corresponden a un pase por vista.
2. **Agrupar las horas por pantalla y acotar el tamaño de cada consulta.** En Costos, Márgenes y
   Financiera la lectura se comparte durante la petición. Los lotes de hasta 400 pares proyecto-mes
   respetan los meses sincronizados y reutilizan el catálogo de Clockify y la lista de CR históricos.
   En el cotejo local de Costos y Financiera, las consultas de entradas bajaron de 1,563 a 4 en ambas
   vistas. En PostgreSQL, Costos pasó de 10.85 a 3.52 s y Financiera de 11.55 a 4.49 s. Las diez
   respuestas cotejadas conservaron su contenido en cada motor. Operaciones también usa los lotes:
   pasó de 555 a 23 lecturas de Clockify y de 977 a 118 consultas totales. En PostgreSQL local pasó
   de 8.41 a 7.73 s. Las diez respuestas volvieron a coincidir en cada motor. Falta medir los
   siguientes consumidores y el tiempo restante de plantilla y hojas. EVA1 ya comparte las lecturas
   de su inventario: pasó de 778 a 2 consultas de entradas Clockify. Cartera y detalle DM pasaron de
   896 a 120 cada uno. Las diez respuestas cotejadas por motor conservaron su contenido. Los tiempos
   de PostgreSQL local fueron 4.65 s para EVA1, 4.22 s para Cartera y 4.50 s para detalle DM. Falta
   perfilar el procesamiento de horas y las lecturas restantes. El perfil encontró clasificación
   repetida en el acumulador mensual GSE. Al reutilizarla dentro de cada cálculo mensual, Operaciones
   tardó 5.65 s en PostgreSQL local. Las diez respuestas volvieron a coincidir por motor. Queda medir
   la lectura selectiva de evidencia JSON del inventario. Ya se leen estado, iteraciones y fecha de
   observación por proyecciones JSON. La evidencia de horas se carga cuando falta cobertura local
   y la captura es válida para el corte; el gancho histórico conserva acceso al payload completo.
   EVA1 tardó 3.91 s, Cartera 3.59 s y detalle DM 3.01 s en PostgreSQL local. Las diez respuestas
   volvieron a coincidir por motor. El consumo de la población EVA3 también se agrupa: Cartera y
   detalle DM pasaron de 120 a 3 consultas Clockify y de 152/156 a 14/18 consultas totales. Las diez
   respuestas cotejadas por motor conservan el contenido. Los tiempos de PostgreSQL de esta muestra
   fueron 3.26 s y 3.32 s; la mejora principal demostrada es reducir consultas. La atribución de horas
   reutiliza elegibilidad por día dentro de cada llamada y la recalcula si hay callback. En la última
   muestra, EVA1 tardó 3.38 s, Cartera 2.79 s y detalle DM 2.96 s; las diez respuestas por motor
   conservaron el contenido. Este paso no requiere migración.
3. **Agregados mensuales** (horas por proyecto, mes, persona y categoría) que se rellenan al
   sincronizar, para que Costos, Financiera, Operaciones y Capacidad no recorran entradas sueltas.
   Se invalidan con la sincronización (depende de G8/P3).
4. **Hojas calientes a tablas tipadas** (DataRevenue, MPB, bandas, tarifas, Backlog_Proyectos,
   Historico_Proyectos): hoy cada hoja es un JSON completo. Solo las que el perfil muestre como
   costosas y siempre conservando la hoja original para cotejo.
5. **Relaciones**: enlazar horas con proyecto y persona por clave (hoy son textos sin FK) solo si el
   paso 1 muestra que ayuda; el costo es una migración sobre 536 000 filas.

Qué NO hacer: caché por tiempo (puede mostrar cifras viejas tras una sincronización) ni cambiar
reglas de negocio. Primero se mide el conjunto en PostgreSQL local. La verificación de UAT sigue su propia etapa.

### Ruta hasta la entrega (05/11/2026)

1. **Validación local:** el cotejo del piloto IA quedó registrado en G10f1. Completar los cotejos
   disponibles de G10a4 y G10e. La carga PostgreSQL local y la primera muestra de paridad ya pasaron.
2. **Con cuentas de servicio (P3):** G8, sincronizaciones y jobs; después se decide cómo cerrar el mes
   de KPI DM.
3. **Medir y mejorar datos:** G13, solo después de medir en PostgreSQL.
4. **Entrega:** G11 (carga en UAT) y G12 (PR a UAT con gates; revisores Talin y Ulises). El equipo prueba
   que todo se vea y funcione con superusuario.
5. **Después, por el equipo de Genesis:** filtros y roles (G6b y P1).

Mientras tanto el acceso sigue siendo el de superusuario de los pilotos; no se agregan permisos nuevos.


#### Preparar la prueba en PostgreSQL local

Desde `C:/Genesis/genesis/Genesis`, con las dependencias fijadas por `uv`. Usar una instancia
local y una base nueva de prueba llamada `genesis_dm_local`. El usuario local debe poder
aplicar migraciones en esa base. El directorio del paquete puede cambiar según el equipo.

```powershell
$dmPaquete = 'C:/beecker_dashboard/tmp/genesis-export-real'
uv run python manage.py importar_datos_dm $dmPaquete --solo-verificar --settings=Genesis.settings_test
```

Tras verificar el paquete y con la instancia levantada, configurar estas variables en
PowerShell 7. Ejecutar los pasos en orden y detenerse si uno devuelve error.

```powershell
$env:DEBUG = 'False'
$env:POSTGRES_HOST = '127.0.0.1'
$env:POSTGRES_PORT = '5432'
$env:POSTGRES_DB = 'genesis_dm_local'
$env:POSTGRES_USER = Read-Host 'Usuario PostgreSQL local'
$env:POSTGRES_PASSWORD = Read-Host 'Contraseña PostgreSQL local' -MaskInput
uv run python manage.py migrate --settings=Genesis.settings_test_postgres
uv run python manage.py importar_datos_dm $dmPaquete --settings=Genesis.settings_test_postgres
```

Desactivar DEBUG evita que Django retenga el SQL completo de cada lote en memoria.
El importador verifica huellas y carga en una transacción. En una base de prueba vacía se
usa el comando anterior sin `--reemplazar`. Verificar después los conteos importados y cotejar
los mismos cortes de Operativa, proyectos y KPIs antes de medir G13. Para validar el runner
con una base de pruebas aparte, Genesis ya documenta el marcador `postgres` en su pipeline.

El 05/11 se probó PostgreSQL 16.15 en loopback, puerto 55436. Las migraciones y la carga
confirmaron las 26 tablas y 1,572,514 filas. La importación tardó 551.95 s con verificación y
la base ocupó 1.58 GB. Se limitó el tamaño de los lotes del importador tras detectar lotes
Azure de hasta 492.5 MiB y presión de memoria. El clúster temporal se detuvo al concluir.

Diez respuestas de API coincidieron con la SQLite de trabajo al fijar la fecha y excluir
las marcas de generación de EVA-04. El paquete probado contiene 14 copias de hojas y 1,184
cortes Azure. La SQLite de trabajo contenía además 16 copias manuales de proyectos y 985
cortes. Las 16 copias ya se exportaron al complemento `tmp/genesis-hojas-manuales-20261105`
y se fusionaron selectivamente en PostgreSQL local. Las 14 anteriores quedaron íntegras y
las fechas de origen e IDs locales se conservaron. El destino ahora tiene 30 snapshots y
1,572,530 filas del módulo. Reaplicar el complemento conserva las copias y sus IDs.

Se cotejaron 176 proyectos en Acciones, Cliente, Comunicación y Planeación, más RAID AER
en 15 proyectos. Las 719 respuestas de API dieron HTTP 200 y coincidieron con SQLite.
Las diez respuestas generales del cotejo también conservaron el contenido tras la carga.
Para un destino nuevo se carga el paquete principal y después el complemento con
`importar_hojas_proyecto_dm`; los comandos están en `docs/copias-proyecto-genesis.md`.
Los 985 cortes Azure adicionales ya se revisaron y reprodujeron en PostgreSQL local. Son
resultados materializados, con reglas versión 6. Sus métricas y cobertura coinciden por flujo,
fuente y corte. De ellos, 735 son históricos completos y 250 son capturas parciales del
03/11/2026, reproducidas en el contexto de su observación original. La API conserva la protección
de cobertura para no aplicarlas como histórico completo en una consulta posterior. El destino
local quedó con 2,169 cortes y 1,573,515 filas del módulo.

Los dos flujos Azure, las 781,913 revisiones y los 10,863 bloques Summary coinciden por SHA-256
con el paquete principal en ambos motores. Se conservaron los 1,184 cortes anteriores y los
conteos de las demás tablas. La historia de cortes cubiertos se reconstruye con las revisiones
guardadas. G8/P3 sigue abierto para actualizar la cobertura del flujo.

El cotejo histórico detectó 41 fuentes adicionales seleccionadas en PostgreSQL por fechas JSON
nulas. La preselección ahora exige inicio presente y distinto de null y vacío, como el filtro
final, conservando los bloques hermanos de una fuente con inicio válido. Las ocho respuestas
históricas coinciden entre motores, incluidas dos comprobaciones de cobertura parcial. Las diez
respuestas generales mantienen su contenido. P2 sigue abierto para UAT.

### Plan G14 — evidencia previa y brechas de paridad (05/11/2026)

La secuencia y los criterios obligatorios están en la sección 1. Este registro explica
los hallazgos previos y no debe usarse para dar una pantalla por aprobada.

Hallazgo de Héctor con capturas del 05/11: lo que hay en Genesis no se parece al dashboard local.
Es cierto. Hasta ahora se portaron **datos, cálculos y comportamiento** con cotejos de cero
diferencias, pero las pantallas se dibujaron de forma básica (tarjetas y tablas con `mg-kpi` y
`mg-table`). Contradice la regla de la sección 8 ("el diseño claro actual del dashboard es la
referencia") y la nota de diseño idéntico. Ejemplo, Business Overview: el original tiene barra
superior con «Datos al…» y «Descargar captura», banner degradado con selector de periodo,
glosario, tres tarjetas con icono (Financiera, Operaciones, Comercial) con sus botones «Ver
detalle», rentabilidad mensual y ranking de cuentas sanas y no sanas; Genesis muestra cifras y
una tabla.

Lo que no se puede igualar (es del shell de Genesis y no se toca): barra lateral, cabecera y
modo oscuro de la plataforma. Lo que sí: todo lo que se dibuja dentro del módulo.

Cómo: por pantalla, con estilos aislados bajo una clase raíz `mg-*` y tokens `--mg-*`; mismo
marcado y mismas clases visuales que el original; capturar original y nueva con los mismos datos
y comparar lado a lado antes de darla por hecha (claro, luego oscuro; 1450, 1000, 768 y 390 px).
Sin tocar cálculos ni otros módulos.

Orden propuesto: 1) Business Overview (la portada), 2) KPIs DM, 3) Operativa y EVA, 4) Costos,
Márgenes, Financiera y Comercial, 5) Capacidad, Facturabilidad e Inversión, 6) Cuentas y
Proyectos. Una pantalla por commit.

#### G14 — hallazgos de la revisión de Operativa y EVA (05/11/2026)

- **Reevaluación vigente:** Business Overview (G14a/G14b) reabierto y en curso; KPIs DM (G14c) pendiente de revisión integral. Las afirmaciones previas de cierre fueron insuficientes: estructura y pruebas de datos no prueban paridad de funciones ni de estilo.
- **Operativa**: lejos del original. El original (`tmp/design/operativa-reference/operativa-1450.png`)
  tiene banner con filtros de servicio y cuenta, «Resumen» con cinco tarjetas con icono (proyectos
  en ejecución, suspendidos, en tiempo, inversión operativa y comercial), «Salud del portafolio» con
  dona y tablas por estado y por servicio, tarjetas por Delivery Manager con barra de salud,
  bloque EVA con tres tarjetas (EVA 1, EVA 3, EVA 4) y «Ver proyectos», Facturabilidad con tarjeta
  global, barras por mes con meta y accesos laterales, y Capacidad del equipo con saldo, uso y
  detalle. Genesis tiene «Centro Operativa» (cuatro tarjetas de texto) y la cartera con tablas.
  Los datos ya existen (cartera: `summary`, `managers`, `service_distribution`; EVA, facturabilidad,
  capacidad e inversión); falta dibujarlos.
- **EVA 1**: la captura anterior de Genesis (`tmp/genesis-management-ui/eva1-Claro-1450.png`) ya tenía
  banner propio, tarjetas con icono y filtros; falta compararla con datos reales y el estado actual.
- **Portada por sección**: el original tiene un banner propio por pantalla (icono, rótulo, título,
  subtítulo y filtros); Genesis muestra la misma portada del módulo en todas.

Orden propuesto para Operativa, un commit por tramo, con el mismo cotejo visual: 1) banner con
filtros y Resumen de cinco tarjetas; 2) Salud del portafolio y tarjetas por DM; 3) bloque EVA;
4) Facturabilidad; 5) Capacidad del equipo.

#### G14 — comparación en vivo con datos reales (05/11/2026, Genesis en `localhost:5173`, dashboard en `localhost:8001`)

**Business Overview, cifra por cifra.** Coinciden Facturación 2.08M, Margen 55 %* (parcial con 946K de
costos), Cobranza 77 %, ETC 7,479 h*, FTE 1.73, Avance 90 %*, Facturabilidad 75 %*, Inversión
operativa 4,110 h, Trabajo por entregar 329K, las doce barras de la gráfica con sus márgenes y los
dos rankings de cuentas (Heineken, PepsiCo, Oxxo, Farmacias del Ahorro, Nemak; Nestlé Venezuela,
Colombia, Ecuador y Brasil, Femsa Salud Ecuador), con sus parciales.

**Diferencias encontradas y qué se hizo.**
- Ventas cerradas (19.63M frente a 107.63M) y Previas al cierre (5.76M frente a 8.16M): Genesis no
  convertía otras monedas porque no consultaba el tipo de cambio. Se porta `comercial_cambio.py` con
  la misma fuente (`open.er-api.com`), validación y caché de una hora (commit `2428770`). Detalle a
  conservar: la validación exige que la fecha de la cotización no sea posterior a «hoy», y la API
  fecha en UTC, así que **después de las 18:00 de México** (medianoche UTC) la cotización se rechaza
  y aparece el aviso de cotización no válida, igual que en el dashboard; el dashboard muestra su
  corte ya preparado a las 17:22. Genesis calcula en cada consulta, así que lo mostraría con aviso.
  Pendiente decidir con el equipo si se corrige esa ventana de validación en ambos lados.
- Faltan en Genesis: el botón «N costos pendientes» y la marca «3 sin presupuesto» (diálogos de
  pendientes), el texto «Última consulta … · 143 de 152 proyectos con costos consultados», «Decisiones
  y seguimiento» (acuerdos de dirección, con alta de acuerdos) y «Descargar captura».
- Modo de la sesión: el dashboard sigue autenticado sin pedir nada; en Genesis la sesión expira y
  hay que volver a iniciar sesión (comportamiento de la plataforma, no del módulo).

**Operativa (dashboard).** Con datos reales muestra 23 proyectos en ejecución, 0 suspendidos y deja
En tiempo, salud y las inversiones en «—» hasta completar la cobertura, con la distribución por
servicio ya visible. Los filtros de servicio y cuenta están dentro del banner.

**Operativa con datos reales (05/11/2026): causa de la diferencia más grande.** El dashboard muestra 23
proyectos en ejecución (EVA 1: 8, EVA 3: 15), 15 en tiempo (65 %), 8 críticos, inversión de 852 h
operativas y 8 h comerciales, EVA 4 con 128 activos y 12 por renovar, y facturabilidad de octubre de
88.83 % (↑ 18.8 puntos sobre la meta). Genesis mostraba 187 proyectos, salud y inversión pendientes.
Mismo extracto de datos en ambas bases (extracción 21, 7 201 fuentes), mismo código de inventario;
la diferencia es que en Genesis las 172 filas de EVA 1 salen con `azure_pending=True` y 164 con
«cerrado sin confirmar», porque el flujo de historia de Azure no se adjunta: **falta
`EVA_AZURE_FEED_IDENTITY` en `Genesis/.env` (junto a `manage.py`; `BASE_DIR` de `settings.py`)** (el valor completo es el hash de 64 caracteres
que calcula `feed_identity()` del dashboard; en la base se ve recortado a 40). EVA 3 sí coincide
(15 proyectos, 46.5 d, 73 %) porque no depende de esa historia.
Riesgo detectado: sin esa variable Genesis no avisa; `history_attacher` sigue sin flujo y la cartera
muestra 187 proyectos como si fueran los vigentes. Pendiente: que el módulo avise cuando falte la
identidad (aviso visible en Operativa, EVA y KPIs) y que quien despliegue sepa que debe definirla en
UAT/PROD. No se escribió el valor desde el agente por contener un secreto derivado.
Mientras no se defina, no se pueden comparar Operativa, EVA 1 ni KPIs DM de Genesis con los del
dashboard.

**Otras diferencias de Operativa ya vistas en el dashboard**: filtros de servicio y cuenta dentro del
banner, «Corte calculado al …» con «Actualizar datos» y «Descargar captura», carrusel de tarjetas de
Delivery Manager con flechas, dona de salud con tabla de estados y barras por servicio.

**Operativa en Genesis, 06/11/2026.** La portada incluye los filtros y permite abrir la ficha de
una cuenta resuelta por el catálogo. El resumen puede releer las fuentes locales y descargar PNG.
La salud y la distribución por servicio comparten un panel. Los Delivery Managers se recorren
en un carrusel y la tabla queda plegada. Facturabilidad muestra la gráfica compacta con acceso
al detalle y permite mostrar 3, 6, 9 o todos los meses sin repetir la consulta. Capacidad conserva el mes explícito en
la URL y lo pasa a capacidad instalada. Facturabilidad por área queda pendiente de portar.
Cartera e inversión inician primero. EVA, facturabilidad y capacidad esperan la respuesta de
cartera. En SQLite local, con siete rutas concurrentes, cartera tardó 37.76 s y la última ruta
44.67 s. Al medir solo cartera e inversión concurrentes, cartera tardó 5.76 s e inversión 8.86 s.
La medición corresponde al backend local y no incluye el navegador.
El original mostraba 23 proyectos y Genesis 187 antes de la revisión. La configuración de Genesis
tenía una identidad de historial sin correspondencia con los flujos guardados. Operativa avisa
cuando un inventario anterior queda provisional por esa configuración. El valor del entorno se
debe alinear con el flujo del dashboard original antes de cerrar la paridad de cifras.
Una consulta de verificación con el flujo correcto en memoria confirmó 23 proyectos, 15 en
tiempo (65%), 8 críticos y 0 suspendidos en Genesis. Quedó pendiente la revisión de la interfaz
final en navegador porque caducó la sesión local.

Para esta copia local verificada, el flujo es el registro 1 de `AzureHistoryFeed`. Desde
`C:/Genesis/genesis/Genesis`, el responsable de la configuración puede actualizar solo la
variable local sin imprimir su valor. Después debe reiniciar el backend de Genesis.

```powershell
uv run python manage.py shell -c 'from django.db import connection; from dotenv import set_key; from dashboard_management.models import AzureHistoryFeed; assert connection.vendor == "sqlite"; feed = AzureHistoryFeed.objects.get(pk=1); assert feed.complete_through; set_key(".env", "EVA_AZURE_FEED_IDENTITY", feed.identity)'
```

## 8. Diseño y modo oscuro

Cómo funciona en Genesis: `ThemeProvider` (`frontend/src/context/ThemeContext.jsx`) guarda `light`, `dark` o `system` en `genesis-theme`, pone la clase `.dark` y `data-theme` en `<html>`, y `frontend/src/styles/theme.css` define las variables (`--background`, `--surface`, `--foreground`, `--border`, `--primary`, `--chart-1..5`…) para `:root` y `.dark`, expuestas a Tailwind con `@custom-variant dark`.

Reglas del módulo:

- El diseño claro actual del dashboard es la referencia: organización, jerarquía, tamaños, tarjetas, tablas, filtros y gráficas.
- Usar el `ThemeToggle` y el `ThemeProvider` de Genesis. No crear otro selector ni otra preferencia.
- Tokens propios con prefijo `--mg-*`, definidos bajo la clase raíz del módulo y redefinidos bajo `.dark`. Donde el significado coincide, apuntan a los de Genesis (`--mg-surface: var(--surface)`).
- Conservar el significado de los colores de riesgo, cumplimiento, suspensión y sobrecosto; ajustar solo el tono para contraste. No invertir colores en bloque.
- Cubrir gráficas (ejes, leyendas, tooltips), tablas con encabezado fijo, formularios, diálogos y estados de carga, vacío, error, hover y foco.
- Estilos aislados en el módulo: no tocar el tema ni los componentes de Lin u otras pantallas.
- No hace falta agregar modo oscuro al dashboard independiente: se hace al portar cada pantalla.
- Tokens, valores claro/oscuro y tabla de traducción: [diseno-modo-oscuro.md](diseno-modo-oscuro.md).

Aceptación por pantalla: claro igual al diseño aprobado; oscuro y sistema legibles (contraste AA en texto); cambiar de tema no reinicia filtros ni cambia cifras; cuatro anchos (1450, 1000, 768, 390) sin desborde horizontal.

## 9. Reglas funcionales que se conservan

- EVA1 activo usa inventario Summary Azure/Clockify local, con bloques S#/CR# independientes. Fechas desde iteraciones; Finish usa la última etapa fechada.
- Etapas activas por rango inclusivo al corte. Suspendido solo con evidencia Azure explícita (RSP activo o RCP con situación Suspended); nunca inferirlo de huecos.
- Burn: horas facturables atribuidas al bloque. ETC = Budget − Burn; Desv. Hrs = min(ETC, 0); avance = Burn / Budget × 100 con faltantes explícitos.
- Horas sin tarea/tag de alcance: una sola vez al bloque que inició primero entre los elegibles; empate pendiente; nota visible.
- T de EVA1/KPI: desviación ≤ 0 / TP. **C de KPI DM es cumplimiento** (avance ≤ 100 / TP). Las tarjetas EVA conservan su propia regla; verificar el contrato de cada C.
- KPI DM lee sus tablas, no recalcula al consultar. Enero–septiembre 2026 importados del reporte aprobado; octubre cerrado con la captura del 29/10 (TP 9, T 100 %, C 66.7 %). No reconstruir esos meses con Azure actual.
- Automatización KPI y cierres EVA siguen desactivados hasta acordarlo en Genesis.
- EVA4 excluye AER; paquete no aplicable es N/A, nunca horas inventadas.
- Bandas financieras: si falta la del mes, la última válida con tarifa positiva de meses anteriores del mismo año; sin banda válida queda pendiente.
- Capacidad: base = personas × días hábiles × jornada; concepto por ID en Azure/MPB (Proyecto), nomenclatura NYB (Interno) o nombre de Clockify.
- Conservar Horas por mes, exportaciones CSV, regreso a cuenta y alcance limitado.

Detalle: [EVA vigente](eva-inventario-activo.md), [histórico Azure](historico-azure.md), [fuentes persistentes](fuentes-persistentes.md), [KPIs persistidos](kpis-dm-persistidos.md), [reglas KPI](kpis-dm-reglas.md), [inventario de páginas y API](inventario-integracion-genesis.md).

## 10. Datos y fuentes

Medición de solo lectura del 02/11/2026 en `C:/beecker_dashboard/db.sqlite3` (~4.22 GB; 31 tablas propias):

| Grupo | Datos |
|---|---|
| Catálogos | 250 clientes, 293 personas, 1,614 proyectos |
| Clockify | 536,344 entradas; meses 2024-08 a 2026-11 |
| Azure | 451 proyectos, 227,782 WI, 781,913 revisiones |
| Sheets | 14 copias locales |
| KPI DM | 10 periodos, 10 observaciones, 43 métricas |

Fuentes externas que siguen vivas: Azure DevOps, Clockify, Google Sheets (DataRevenue, bandas/tarifas, MPB, ROC), Google Drive y Gmail para funciones IA/correo.

Reglas de importación: respaldo consistente previo; base de prueba aislada; lotes preservando IDs, fechas y JSON; comparar conteos, duplicados, integridad y horas por mes/proyecto; conservar periodos KPI cerrados; reversión definida antes de UAT; nunca importar usuarios, sesiones ni secretos. Nunca copiar SQLite, `.env`, `key.json`, caché ni respaldos al repo de Genesis.

## 11. Cómo trabajar sin pisarse

- Dashboard: commits pequeños directo en `main`; no push sin petición; no tocar `tools/migracion/*`, `shots_tmp/`, `logos.json` ni `tests/e2e/test_zz_*.py` (cambios locales ajenos).
- Genesis: trabajar en `Integracion_Dashboard_Management`; nunca push a `UAT`/`main` ni `--force`; no tocar `ai_hub` ni `lin` salvo lo mínimo para registrar la app (settings, urls, navegación, test_layout).
- Una persona por archivo de settings, rutas o migraciones a la vez. Antes de empezar: `git status`, `git log -5` y este registro.
- No correr dos pytest con base al mismo tiempo. No activar sincronizaciones reales en pruebas.

## 12. Registro de traspaso

Agregar una fila por sesión de trabajo, la más reciente arriba.

| Fecha | Quién | Tareas | Repo / commit | Evidencia | Siguiente paso / bloqueos |
|---|---|---|---|---|---|
| 05/11/2026 | Héctor (con Codex) | Historia Azure y paridad de fechas JSON | Genesis `ddc1315` local; datos ignorados | 985 resultados reproducidos y cotejados: 735 completos y 250 parciales del 03/11. SHA de dos flujos, 781,913 revisiones y 10,863 bloques idénticos al paquete. Preselección corregida para fechas null/vacías. Ocho respuestas históricas y diez generales por motor conservan el contenido. 1,352 pruebas SQLite y 11 PostgreSQL pasan, además de tipos, Ruff, formato y documentación. | Revisar cierre del alcance disponible de G13 y preparar validación del equipo. G8/P3 para cobertura del flujo, P2 para UAT y gate completo en entorno compatible siguen pendientes. |
| 05/11/2026 | Héctor (con Codex) | Copias manuales en PostgreSQL local | Genesis `0b12587` local; datos ignorados | Complemento verificado de 30 snapshots; fusión de 16 copias/127 registros con preservación de las 14 anteriores. Reaplicación idempotente. 719 respuestas HTTP 200 para 176 proyectos y diez respuestas generales sin diferencias de contenido. 48 pruebas del importador selectivo pasan. | Revisar los 985 cortes Azure adicionales y el alcance medido de G13. P2/P3 y gate completo siguen pendientes. |
| 05/11/2026 | Héctor (con Codex) | G13: elegibilidad diaria de atribución | Genesis `96c6dbc` local | Elegibilidad compartida por día dentro de la llamada, con recálculo al usar callback. EVA1 3.38 s, Cartera 2.79 s y detalle DM 2.96 s en PostgreSQL local. Diez respuestas por motor conservan el contenido. 1,349 pruebas, tipos, Ruff, formato y gate documental pasan. make sigue ausente. | Revisar alcance medido de G13 e incorporar las 16 copias manuales al paquete. Agregados persistidos sujetos a G8/P3. |
| 05/11/2026 | Héctor (con Codex) | G13: consumo agrupado de EVA3 | Genesis `1e36c78` local | Cartera y detalle DM pasan de 120 a 3 consultas Clockify. Diez respuestas por motor conservan el contenido. 1,347 pruebas del módulo, tipos, Ruff, formato y gate documental pasan. make sigue ausente. | Perfilar atribución de horas y cerrar alcance de optimizaciones disponibles de G13. G8/P3 y las 16 copias manuales siguen pendientes. |
| 05/11/2026 | Héctor (con Codex) | G13: evidencia selectiva del inventario | Genesis `4164391` local | EVA1 3.91 s, Cartera 3.59 s y detalle DM 3.01 s en PostgreSQL local. Diez respuestas por motor conservan el contenido. 1,344 pruebas del módulo, tipos, Ruff, formato y gate documental pasan. make sigue ausente. | Medir las 120 consultas restantes de Cartera/EVA3 y el procesamiento de atribución. G8/P3 e incorporación de las 16 copias manuales siguen pendientes. |
| 05/11/2026 | Héctor (con Codex) | G13: perfil y clasificación mensual | Genesis `8fef082` local | Clasificación de proyecto, tarea y etiquetas reutilizada dentro de cada cálculo mensual. Operaciones tarda 5.65 s en PostgreSQL local. Diez respuestas por motor conservan el contenido. 30 pruebas funcionales, Ruff, formato, tipos del módulo y gate documental pasan. make sigue ausente. | Medir lectura selectiva de la evidencia JSON del inventario, preservando grupos sin cobertura local y ganchos de historia. |
| 05/11/2026 | Héctor (con Codex) | G13: lotes del inventario EVA1 y Cartera | Genesis `163934d` local | EVA1 pasa de 778 a 2 consultas Clockify. Cartera y detalle DM pasan de 896 a 120. Diez respuestas por motor conservan su contenido. 1,339 pruebas del módulo, tipos, Ruff, formato, OpenAPI y gate documental pasan. make sigue ausente en Windows. | Perfilar procesamiento de horas y lecturas restantes antes de ampliar G13. |
| 05/11/2026 | Héctor (con Codex) | G13: lotes de Clockify para Operaciones | Genesis `af2e495` local | Operaciones pasa de 555 a 23 lecturas Clockify y tarda 7.73 s en PostgreSQL local. Diez respuestas cotejadas por motor conservan el contenido. 18 pruebas de Operaciones, Ruff, formato, tipos del módulo y gate documental pasan. El gate completo sigue pendiente por el entorno Windows. | Medir siguientes consumidores y el tiempo de plantilla y hojas. G8/P3 sigue pendiente para agregados persistidos. |
| 05/11/2026 | Héctor (con Codex) | G13: lotes de Clockify para finanzas | Genesis `3da0b93` local | Costos y Financiera pasan de 1,563 lecturas a 4 cada una. Diez respuestas conservan el contenido en PostgreSQL y SQLite. 1,333 pruebas de Dashboard Management, Ruff, tipos del módulo y OpenAPI pasan. | G13: agrupar Operaciones, que conserva 555 lecturas de Clockify. |
| 05/11/2026 | Héctor (con Codex) | Validación local PostgreSQL y lotes acotados | Genesis `aaf9aa2` local | 26 tablas y 1,572,514 filas en 551.95 s. Diez respuestas cotejadas sin diferencias de contenido. 36 pruebas de importación, ruff y mypy. Costos 1,563 lecturas de Clockify con índice confirmado | G13: agrupar lecturas y repetir el cotejo. Integrar 16 copias manuales ausentes del paquete y validar cobertura Azure. P2 y P3 siguen abiertos. |
| 05/11/2026 | Héctor (con Codex) | G10f1 y preparación de PostgreSQL local | Genesis `39fc874` local | Piloto IA cotejado con 16 proyectos y proveedor simulado. Diez análisis y seis respuestas por falta de indicadores. Doce pruebas frontend, una API, lint y build directo pasan. Gate de formato conserva 165 avisos ajenos y verify pasa rutas antes del fallo POSIX en Windows. Paquete de 26 tablas verificado | Levantar PostgreSQL local para migrar y cargar. G10f parcial por proveedor real, historial y otros flujos. G13 empieza por medir localmente. |
| 05/11/2026 | Héctor (con Claude) | Revisión de los 12 commits de Codex (rendimiento por lotes, PostgreSQL local, fuentes históricas sin fecha) | Genesis `ddc1315` local (12 commits sobre lo subido `a71d186`) | Todo dentro del módulo. 1,352 pruebas del módulo, 367 de frontend en management, ruff, formato y mypy limpios. Repetí mis cotejos con datos reales contra el dashboard después de sus cambios: costos 0 de 152, financiera, capacidad, facturabilidad, comercial, consumo 0 de 110, población y resumen de operaciones, todos con 0 diferencias. Tiempos (una llamada, SQLite): Costos 3.8 s (antes 10), Financiera 4.5 s (antes 10), Operaciones 6.0 s (antes 9), EVA-04 4.7 s | Codex dejó pendientes G8/P3 y P2, y `make gate`/`make verify` (no hay `make` en Windows). **Sin subir:** esos 12 commits siguen locales; subir solo a `Integracion_Dashboard_Management` cuando Héctor lo pida |
| 05/11/2026 | Héctor (con Claude) | Revisión del trabajo de Codex, pestañas AER (G10e7c), EVA-04 medido y plan G13 | Genesis `a71d186` subido; locales `423ad26` (EVA-04); dashboard locales `2b792d7`, `ceaec59`, `5ebf763` | Revisé los ~40 commits nuevos de Genesis: 490 pruebas de management en frontend, backend sin fallas, ruff y mypy limpios, sin cambios fuera del módulo. AER usa ahora sus 8 pestañas del dashboard; IXS ya coincidía. EVA-04 tarda ~4 s. Probé leer cada hoja una vez por petición: ganaba ~1 s de 10 y se descartó | **Qué sigue.** (1) Cotejar G10f (IA) y G10a4. (2) Probar con PostgreSQL local (recomendación de Enrique). (3) G8 cuando haya cuentas de servicio (P3). (4) Dejar guía y comando de carga para que el equipo pruebe. (5) G13 después de medir en PostgreSQL. **No hacer:** roles, permisos ni filtros por usuario (decisión del 05/11); no subir a otra rama que no sea `Integracion_Dashboard_Management`; no subir el dashboard. Las URLs: se interpreta "tal cual" como mismas vistas y comportamiento, bajo `/management` (A4), no direcciones idénticas; confirmar con quien lo pidió si era literal |
| 05/11/2026 | Héctor (con Codex) | G10e7b: API/pestaña Recursos AER/T&M | Genesis `bff77f5`, local | Cinco pruebas backend/diez frontend nuevas, anteriores intactas. Suites 1,330/93.38 % y 929/93 archivos; ruff/mypy 231/lint/formato/build/OpenAPI pasan. Dieciséis escenarios sintéticos claro/oscuro 320–1440 px sin errores/desborde, parcial/vacío/fallo/reintento. Auditoría ro 608 IDs mantiene fuente ausente sin puntajes inventados | G10e7c revisión conjunta entre pestañas/fuentes. Falta copia real AER_Evaluaciones para cotejo de contenido; plantilla, escrituras, roles e IA real siguen pendientes. G10e parcial. Gates globales conservan límites ajenos. Sin otras apps, datos reales, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10e7a: lector de evaluaciones AER existentes | Genesis `0289fd7`, local; Dashboard `3b6ff63` contrato | Siete escenarios originales idénticos; doce pruebas nuevas, anteriores intactas. Suite de módulo 1,325/93.37 %, ruff/formato/mypy 230 archivos. Lectura ro de 608 IDs AER/TYM: AER_Evaluaciones no importada, se conserva no disponible. Sin cambios API/UI ni frontend repetido | G10e7b endpoint/pantalla Recursos AER con disponibilidad explícita. Falta fuente para cotejo real; importación por plantilla y escrituras siguen pendientes. G10e parcial. Sin otras apps, datos reales, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10a4f6: cotejo integral local de todos los DMs | Genesis `4d745e3`, local | Auditoría ro/red bloqueada: 24 DMs/187 proyectos, ocho selecciones; cero diferencias verificadas en cartera/detalle, 24 poblaciones históricas y 144 meses-DM/350 filas. Quince contratos originales pasan. Duración 352.624 s secuencial; no benchmark HTTP/PostgreSQL. Sin código modificado ni suites de producto repetidas | Retomar revisión integral G10e. G10a4 parcial: logos G7, identidad Azure no configurada (dos flujos; no elegir arbitrariamente), cobertura Clockify previa a agosto 2024/rangos, PostgreSQL/UAT/permisos. Sin otras apps, datos reales, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10a4f5: recorrido conjunto de Operativa/DM | Genesis `e0aa625`, local | Corregida pérdida del histórico al filtrar cartera; conserva mes/búsqueda y una consulta mensual. Señales visuales originales de avance/ETC/días. Cuatro pruebas nuevas, anteriores intactas; frontend 919/92 archivos y lint/formato/build. Doce escenarios conjuntos más cuatro revisiones de señales claro/oscuro sin errores/desborde. Backend/API sin cambios | Cotejo integral local del conjunto y matriz final; logos reales pendientes de G7. G10a4 parcial. Luego remanentes G10e. Gates globales con límites ajenos. Sin otras apps, datos reales, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10a4f4: gráfica mensual presupuesto/consumo | Genesis `3983e7d`, local | Frontend 915/91 archivos, lint/formato/build pasan. Seis pruebas nuevas, anteriores intactas; diez cotejos de importes/escala original y diez escenarios claro/oscuro 320–1440 px, selección por teclado, una consulta y cero errores/desborde. Backend/API sin cambios | G10a4f5 revisión conjunta de Operativa y detalle DM; logos reales pendientes de G7. G10a4 parcial. Gates globales mantienen límites ajenos. Sin otras apps, datos reales, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10a4f3: controles y CSV del desglose mensual DM | Genesis `6f291d5`, local | Frontend 909/90 archivos, lint/formato/build pasan. Nueve pruebas nuevas, anteriores intactas. Diez cotejos de filtro/orden y CSV de 23 proyectos idénticos al original. Ocho escenarios claro/oscuro 320–1440 px, descarga real y una consulta mensual. Backend/API sin cambios | G10a4f4 gráfica presupuesto/horas/%/rango y revisión integral. Logos reales pendientes de G7; G10a4 parcial. Gates globales mantienen límites ajenos. Sin otras apps, datos reales, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10a4f2c1: cuenta verificada y navegación DM | Genesis `13682b4`, local | Backend 1,313/93.25 %, frontend 900; ruff/mypy/lint/build/OpenAPI pasan. Seis pruebas backend/cinco React nuevas, anteriores intactas. Ocho escenarios claro/oscuro 320–1440 px, teclado/regreso con filtros. Auditoría ro: 115 de 121 filas con ID Client verificado, seis sin enlace inferido | G10a4f3 controles/CSV mensual; logos reales pendientes de G7, respaldo actual de iniciales. Después f4 gráfica y revisión integral. Gates globales mantienen límites ajenos. Sin otras apps, datos reales, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10a4f2b: inversión/riesgos en tabla y CSV del DM | Genesis `9d44c4d`, local | Frontend 895/88 archivos, lint/formato/build pasan. Siete pruebas nuevas; doce escenarios claro/oscuro 320–1440 px con CSV real de quince campos, precisión, pendientes/reintento y una petición por bloque. Respuesta vieja descartada. Solo comprobaciones previas de columnas/orden actualizadas con autorización | G10a4f2c cuenta enlazada/logos y navegación; después f3/f4 histórico. Backend sin cambios, última suite 1,307/93.23 %. Gates globales mantienen límites ajenos. Sin otras apps, datos reales, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10a4f2a: filtros y CSV visibles de proyectos DM | Genesis `f7e5ec9`, local | Frontend 888/87 archivos, lint/formato/build pasan. Siete pruebas nuevas, anteriores intactas. Ocho escenarios claro/oscuro 320–1440 px con descarga CSV real, precisión/fórmulas y filtros URL; sin errores/desborde ni consultas extra. Backend/API sin cambios | G10a4f2b inversión/riesgos en tabla/CSV y enlaces de cuenta; CSV actual de trece campos visibles, dos inversiones aún separadas. Después histórico f3/f4. Gates globales conservan límites ajenos. Sin otras apps, datos reales, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10a4f1: revisión integral y salud del detalle DM | Genesis `1419c3d`, local | Frontend 881/86 archivos, lint/formato/build pasan. Cinco pruebas nuevas, anteriores intactas; doce escenarios claro/oscuro 320–1440 px sin errores/desborde. Conteos y proporciones del servidor, cobertura parcial oculta, cero confirmado y ninguna nueva petición. Backend sin cambios: última suite 1,307/93.23 % | G10a4f2 filtros/CSV y remanentes documentados en matriz del tracker; después detalle/gráfica mensual. Gates globales con límites ajenos. G10a4 sigue parcial. Sin otras apps, datos reales, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10a4e3d: API/UI del histórico mensual DM | Genesis `22ab02d`, local | Backend 1,307/93.23 %, frontend 876/85 archivos; ruff/mypy/lint/build/OpenAPI pasan. Catorce escenarios claro/oscuro 320–1440 px sin errores/desborde. Auditoría ro cuatro DM/160 proyectos, seis meses coherentes; 4.16–5.09 s. Gráfica/resumen/desglose y reintento independientes. Única comprobación anterior actualizada con autorización del usuario | Revisión integral de Centro Operativa/detalle antes de cerrar G10a4. Histórico completo DM independiente de filtros de cartera, explicado en UI. Gates globales conservan límites ajenos. Sin otras apps, datos reales modificados, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10a4e3c: horas mensuales históricas DM | Genesis `483b831`, local; Dashboard: tres contratos originales | Backend 1,303/93.23 %, ruff/mypy 225 archivos. Nueve pruebas nuevas; categorías, marcas S#/CR#, deduplicación y presupuesto coinciden con contratos. Auditoría ro cuatro DM/38 proyectos con seis meses completos y sumas coherentes; 1.27–1.88 s. Sin pruebas previas reescritas | G10a4e3d endpoint y UI del histórico bajo demanda, con alcance/cobertura claros. make ausente; sin cambios frontend, otras apps, datos reales, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10a4e3b: selección histórica del DM | Genesis `0706e3c`, local; Dashboard: cuatro contratos originales | Backend 1,294/93.30 %, ruff/mypy 223 archivos. Siete pruebas nuevas y cuatro DM/38 candidatos locales sin diferencias con el original; diez proyectos añadidos al histórico frente a la entrada vigente. Lectura ro sin red/escritura, cobertura explícita, pruebas previas intactas | G10a4e3c horas Clockify de seis meses, presupuesto y cobertura; después API/UI. make ausente. Sin otras apps, datos reales modificados, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10a4e3a: motor de presupuesto mensual del detalle DM | Genesis `455d1e1`, local; Dashboard: siete contratos originales | Backend 1,287/93.12 %, ruff/mypy 220 archivos. Nueve pruebas nuevas; siete escenarios idénticos y 187 proyectos/seis meses/162 filas proyecto-mes sin diferencias sobre copia previamente guardada. Motor puro sin ORM ni mutación. Sin cambios API/UI; última suite frontend 869 | G10a4e3b selección histórica por DM y cobertura, después horas Clockify/API/UI. Histórico aún no disponible en pantalla. make ausente; sin otras apps, datos reales modificados, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10a4e2b: riesgos activos del detalle DM | Genesis `a56276a`, local; Dashboard: contrato original de riesgos AER | Backend 1,278/93.26 %, frontend 869; ruff/mypy/lint/build/OpenAPI pasan. Catorce escenarios claro/oscuro 320–1440 px sin errores/desborde. Auditoría ro cuatro DM/121 proyectos: quince conteos Azure verificables, restantes pendientes por fuente; totales no afirmados. Deduplicación y cero confirmados, pruebas previas intactas | G10a4e3 horas mensuales con población actual/cerrada del original. Gates globales conservan límites ajenos. Sin otras apps, datos reales modificados, push o despliegue |
| 05/11/2026 | Héctor (con Codex) | G10a4e2a: inversión específica del detalle DM | Genesis `7b9b0b9`, local; Dashboard: dos contratos de población original | Backend 1,268/93.22 %, frontend 864; ruff/mypy/lint/build/OpenAPI pasan. Catorce escenarios claro/oscuro 320–1440 px sin errores/desborde. Lectura ro cuatro DM/121 proyectos: uno completo y tres pendientes por meses/rangos faltantes; 3.33–3.68 s. Consulta diferida, filtros, ceros y reintento independientes; pruebas previas intactas | G10a4e2b riesgos AER y cobertura; después horas mensuales. Gates globales conservan límites ajenos. Sin otras apps, datos reales modificados, push o despliegue |
| 04/11/2026 | Héctor (con Codex) | G10a4e1: detalle base DM desde Operativa | Genesis `6909400`, local; Dashboard: siete contratos originales | Suite backend 1,259/93.19 %, frontend 859; ruff/mypy/lint/build/OpenAPI pasan. Dieciséis escenarios claro/oscuro 320–1440 px sin errores/desborde. Cuatro DM/121 proyectos ro sin diferencias de fechas/horas; quince métricas pendientes. Filtros/foco y precisión conservados, pruebas previas intactas | G10a4e2 inversión específica DM y riesgos de impacto, después horas mensuales. Detalle base parcial: inversión DM incluye suspendidos y no usa el total de portada. Gates globales mantienen límites ajenos. Sin otras apps, datos reales modificados, push o despliegue |
| 04/11/2026 | Héctor (con Codex) | G10a4d2: inversión DM conectada y filtrada | Genesis `6941397`, local; Dashboard: cinco contratos de scope | Siete pruebas backend y ocho frontend nuevas; suites 1,243/93.14 % y 852. Ruff/mypy/lint/build/OpenAPI pasan. Dieciocho escenarios claro/oscuro 320–1440 px sin pageerror/desborde. Consulta compartida, filtros/reintentos, ceros y cobertura; pruebas previas intactas | Siguiente G10a4e detalle DM. Copia actual incompleta: conserva los 24 pendientes, sin rescatar parciales. Gates globales mantienen bloqueos ajenos. Sin otras apps, datos reales modificados, push o despliegue |
| 04/11/2026 | Héctor (con Codex) | G10a4d1: inversión por DM y cobertura | Genesis `fea0adb`, local; Dashboard: nueve contratos originales | Trece pruebas nuevas; suite 1,236/93.12 %, ruff/mypy 209 archivos y OpenAPI pasan. Lectura ro sin red: 186 proyectos/4,157 registros/24 DM sin diferencias de atribución; 6.42 s. Meses faltantes en 23 casos y seis errores de rango: 24 DM pendientes según regla original | G10a4d2 conectar al front sin duplicar consulta y conservando filtros; después detalle DM. Sin cálculos cambiados, otras apps, datos reales modificados, push o despliegue. make ausente; frontend no cambiado |
| 04/11/2026 | Héctor (con Codex) | G10a4c2: meta y brecha del servidor | Genesis `96193df`, local; Dashboard: contrato original nuevo | Siete valores sintéticos y diez meses locales coinciden. Suites backend 1,223/93.06 % y frontend 844; ruff/mypy/lint/build/OpenAPI pasan. Doce escenarios visuales sin pageerror/desborde. Sin nuevas peticiones ni cálculo JS de brecha | Siguiente G10a4d inversión por DM y detalle. Gates globales siguen bloqueados por make ausente, formatos ajenos y POSIX Windows. Sin pruebas previas reescritas, otras apps, datos reales modificados, push o despliegue |
| 04/11/2026 | Héctor (con Codex) | G10a4c: gráfica mensual en Operativa | Genesis `5840471`, local | Nueve pruebas nuevas; suite 840/79 archivos, lint/formato/build pasan. Doce escenarios claro/oscuro 320–1440 px, pendientes/ceros/156.78 %, teclado y reintento; cero pageerror/desborde. Misma petición de la tarjeta; selección/rango locales | Siguiente contrato servidor meta/brecha y remanentes inversión/detalle DM. Sin cambios de cálculos/backend, dependencias, pruebas previas u otras apps. Gates globales mantienen bloqueos ajenos. Sin datos reales, push o despliegue |
| 04/11/2026 | Héctor (con Codex) | G10a4b3: cartera/salud/DM en Operativa | Genesis `bb6ed83`, local | Trece pruebas nuevas, 831 frontend/78 archivos, lint/formato/build pasan. Dieciséis escenarios sintéticos claro/oscuro 320–1440 px sin desborde/pageerror; filtros URL, carga/reintento independientes, pendientes y ceros. Sin cambios de fórmulas/backend ni pruebas previas | Siguiente G10a4c gráfica mensual; después remanentes inversión/detalle por DM. Gates globales: 165 formatos ajenos y sintaxis POSIX Windows. Sin otras apps, datos reales, push o despliegue |
| 04/11/2026 | Héctor (con Codex) | G10a4b2: lector local y API de cartera | Genesis `e233c1e`, local | Diecisiete pruebas nuevas; suite 1,218/93.05 %, ruff/mypy 205 archivos, OpenAPI y documentación pasan. Cotejo ro sin red: 187 filas, 33 IDs pendientes; ocho consultas/309 presentaciones verificables sin diferencias y 66 pendientes explícitas. Mediana local 2.69 s, máximo 3.24 s | G10a4b3: conectar cartera/salud/DM y filtros en el front con carga independiente; luego gráfica. make gate/verify bloqueados por make ausente. No se modifica frontend, otras apps, datos reales o KPI cerrados. Sin push/despliegue |
| 04/11/2026 | Héctor (con Codex) | G10a4b1: motor puro de cartera/salud Operativa | Genesis `642e4b3`, local; Dashboard: ocho contratos originales | Ocho escenarios idénticos campo por campo, fixture SHA igual; 1,201 backend/93.00 %, ruff y mypy 203 archivos pasan. Sin I/O ni reloj global en el motor; conserva salud, DM, filtros y redondeos originales | G10a4b2: lector de población EVA vigente con cobertura; cotejo real y endpoint antes de UI. No usar población anual de Business Overview. make ausente. Sin otras apps, datos reales, push o despliegue |
| 04/11/2026 | Héctor (con Codex) | G10a4a: validar composición de Centro Operativa | Genesis `ca005c8`, local | Once pruebas nuevas; suite frontend 818/77 archivos, lint y build pasan. Diez escenarios claro/oscuro 320–1440 px, carga parcial y teclado; sin desborde/errores JS. Avisos banda/especialidad y causa de inversión incompleta conservados; cifras largas separadas | G10a4b: cartera/salud, filtros y gráfica de portada original. Este cotejo es sintético, sin nueva auditoría real. Gates globales: 165 formatos ajenos y sintaxis POSIX Windows. Sin cambios en otras apps/datos, push o despliegue |
| 04/11/2026 | Héctor (con Codex) | G10e6c: Esfuerzo por corte y periodo | Genesis `61800b3`, local | 260 consultas/cinco cortes sin diferencias; 187 disponibles con sumas correctas. Cien Burn de MPB y seis conciliaciones conservados. Diez pruebas nuevas; suite 1,193/92.94 %. Sin modificar cálculos | Siguiente G10a4 Centro Operativa. Resumen del plan actualizado para retirar faltantes ya resueltos. Evaluaciones/escrituras y permisos pendientes; sin tocar KPI cerrados, otras apps, push o despliegue |
| 04/11/2026 | Héctor (con Codex) | G10e6b: Recursos IXS conectado | Genesis `a587f74`, local | Quince casos/4,993 registros sin diferencias; 1,183 backend/92.43 %, 807 frontend. Claro/oscuro a 1440/768/390/320 y parcial, sin desborde/errores. Horas EVA y pruebas previas conservadas | Siguiente cotejo Esfuerzo por corte/periodo. AER/evaluaciones y edición siguen pendientes. Gates globales: 165 formatos ajenos, script POSIX Windows y make ausente. Sin otras apps, push ni despliegue |
| 04/11/2026 | Héctor (con Codex) | G10e6a: asignaciones originales de Recursos | Genesis `92a857f`, local; Dashboard: seis contratos sintéticos | 160 proyectos/78 asignaciones sin diferencias. Doce pruebas nuevas Genesis, suite 1,178/92.41 %. API protegida y OpenAPI verificado; ruff/mypy pasan. Sin cambios de datos | Siguiente G10e6b: UI Recursos conservando piloto, normalización/alertas originales; después cotejar Esfuerzo por periodo. Evaluaciones siguen diferidas. Sin otras apps, push ni despliegue |
| 04/11/2026 | Héctor (con Codex) | G10e5g: Ejecutivo AER y diagnóstico de fuentes | Genesis `998e11e`, local | Doce resúmenes/9,159 entradas idénticos al original; SQLite ro y red bloqueada. Genesis 65 pruebas; dashboard 49 contratos pasan. Sin cambios funcionales | CSD.001 carece de mayo–julio 2024 en ambas bases; CSD.002/.004 sin ficha/rango. No se rellenan. Siguiente cotejo Esfuerzo/Recursos; G10e integral pendiente. Sin otras apps, push/despliegue |
| 04/11/2026 | Héctor (con Codex) | G10e5f: fuentes de Planeación y RAID | Genesis `8390649`, local; Dashboard: carga selectiva ampliada | Cuatro fuentes opcionales/109 registros en 13.29 s; 26 copias previas intactas. 176 Planeación y 15 RAID AER sin diferencias. Dashboard 224 pruebas; Genesis 1,166 y 92.31 % | Doce de 15 ejecutivos AER completos; tres requieren ficha/reporte. Siguiente cotejo integral AER. No cambia el alcance predeterminado ni la sincronización habitual. Sin otras apps, push o despliegue |
| 04/11/2026 | Héctor (con Codex) | G10e5e: Ejecutivo IXS con Pendientes_Minutas | Genesis `c07a21f`, local | 160 disponibles, 139 completos. Quince casos/5,195 entradas sin diferencias y seguimiento idéntico para los 160; 225 pruebas focalizadas. Cotejo ro y sin red | Diez presupuestos ausentes y once paneles Azure parciales conservados. Siguiente: auditar fuentes de Planeación/RAID y resto de G10e. Sin cambios de código ni otras apps, sin push/despliegue |
| 04/11/2026 | Héctor (con Codex) | G10e5d: carga real en bases locales y cotejo de hojas | Genesis `d015866`, local; Dashboard: guía actualizada | Doce hojas/18 registros en 13.78 s; export SHA verificado y respaldos previos. Genesis conserva 14 snapshots anteriores. 176 × 3 lectores sin diferencias, 142 pruebas focalizadas pasan. Solo lectura Google; cotejo sin red y SQLite ro | Siguiente: Ejecutivo IXS con Pendientes_Minutas disponible y resto de G10e; cotejo Cliente con contexto DM/cliente vacío en ambos lados. No se cierra G10e integral. Sin push/UAT/PROD ni cambios en otras apps |
| 04/11/2026 | Héctor (con Codex) | G10e5c: fusión de hojas manuales por nombre y fecha | Genesis `722375c`, local | 48 pruebas nuevas; suite completa del módulo 1,156 y cobertura 92.29 %, ruff/formato/mypy pasan; comando registrado y documentación validada. Inspección predeterminada, IDs locales y fecha original conservados, control de concurrencia y rollback | Siguiente: carga real acordada y cotejo de Seguimiento/Cliente/Comunicación; no se descargó ni importó. make ausente; guardia ajena de registro de jobs falla por redactar_entregables (reproducida aislada), sin tocar ai_hub/Lin. Sin push ni despliegue |
| 04/11/2026 | Héctor (con Codex) | G10e5b: carga explícita de copias manuales preparada | Dashboard `e2f9763`; Genesis `c3c8046`, locales | 36 pruebas nuevas; 204 datastore/repositorio y suite servidor completa sin E2E 3,450 pasan; ruff/formato/mypy propios pasan. Inspección real ro/sin red confirma 12 copias pendientes. No se ejecutó descarga | Siguiente: fusión de hojas por nombre en Genesis con control de fecha para evitar reemplazar la tabla entera; después carga real acordada y cotejo. Flujo habitual y otras apps intactos, sin push |
| 04/11/2026 | Héctor (con Codex) | G10e5a: Seguimiento/Cliente y paridad Comunicación | Genesis `caa69a8` local; dashboard: contrato Comunicados | 175 proyectos auditados sin red/writes; 11 hojas declaradas pero sin copia porque STORED_SHEETS no las incluye. Comunicación: 29 contratos originales, 38 pruebas nuevas, suite completa 1,108 y cobertura 92.20 %, ruff/formato/mypy pasan. OpenAPI idéntico; make no disponible | Siguiente: ampliar explícitamente el flujo de copias manuales con pruebas/G8 antes del cotejo real; no se cambió la lista ni se sincronizó. Conversión y filtro de Comunicados restaurados al original; otras apps intactas, sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4c2k: cotejo real del Ejecutivo IXS | Genesis `36717d0` local | Solo lectura y sin red: 14 hojas idénticas; 15 resúmenes/detalles/rangos/conteos disponibles y 5,195 entradas sin diferencias frente al original. 160 proyectos consultados: mediana 108.95 ms, máximo 258.2 ms; 0 completos por fuentes faltantes | Pendientes_Minutas ausente en 160, 10 presupuestos sin informar y 11 paneles truncados. Fuentes de hojas del 02/11, no descarga nueva. Cotejar otras pestañas; no marcar G10e integral terminado ni rellenar datos. Sin cambios funcionales, sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4c2j: pantalla Ejecutivo IXS conectada | Genesis `13d243a` local | 11 pruebas nuevas y una previa actualizada con autorización explícita; 796 frontend con cobertura, lint/formato propio/build pasan. Revisión en ambos temas a 1450/1000/768/390/320 px, parcial y texto 200 %, sin desborde/errores JS. Gates globales pendientes por 165 formatos ajenos y script POSIX en Windows | Siguiente: cotejo integral real de G10e y fuentes ausentes; pantalla conectada al cliente compartido, sin cambios backend, AER ni otras apps. Sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4c2i: endpoint Ejecutivo IXS conectado | Genesis `476a802` local | 10 pruebas nuevas, 29 con regresión AER; suite completa 1,070 pruebas, cobertura 92.13 %, ruff/formato/mypy y cero comentarios pasan. OpenAPI regenerado idéntico; make gate/verify no disponibles | Siguiente: componente Ejecutivo IXS y conexión en Proyectos.jsx mediante managementService/useConsulta; revisión visual claro/oscuro/responsiva y cotejo integral. Frontend aún con resumen básico IXS; otras apps intactas, sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4c2h: ensamblador verificado del resumen IXS | Genesis `fe68a9e` local | 52 pruebas nuevas; suite completa 1,060 pruebas, cobertura 92.09 %, ruff/formato/mypy y cero comentarios pasan. make gate/verify no disponibles | Siguiente: conexión al endpoint de Ejecutivo protegido y UI IXS con estados parciales; conservar AER y pruebas sin datos. Otras apps intactas, sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4c2g: seguimiento original y evidencia de suspensión IXS | Genesis `3c02026` local; dashboard: contrato seguimiento | 12 contratos originales y 42 pruebas nuevas; suite completa de módulo 1,008 pruebas, cobertura 91.98 %, ruff/formato/mypy y cero comentarios pasan. make gate/verify no disponibles | Siguiente: ensamblador completo con disponibilidad por sección y estado actual Azure antes de API/UI. Fuente real Pendientes_Minutas (plural); no usar salud histórica como estado confirmado. Otras apps intactas, sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4c2e/f: ficha de respaldo, contexto A:I y conteos WI IXS | Genesis `ecca203` local; dashboard: contratos de ficha y conteos | 54 contratos originales y 86 pruebas nuevas; suite completa de módulo 966 pruebas, cobertura 91.93 %, ruff/formato/mypy y cero comentarios pasan. make gate/verify no disponibles | Siguiente: coordinar Riesgos/Pendientes_Minuta y evidencia Azure de suspensión antes de resumen completo/API/UI; conservar ambas selecciones de horas. Otras apps intactas, sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4c2d: coordinador local del detalle IXS | Genesis `5a1dacb` local; dashboard: contrato de fuentes IXS | 25 contratos originales, 36 pruebas nuevas; 880 pruebas del módulo en una corrida, cobertura 91.82 %, ruff/formato/mypy y cero comentarios pasan. make gate/verify no disponibles | Siguiente: ficha de respaldo MPB/Histórico y fuentes de histórico/WI/RAID para resumen completo antes de endpoint/UI. Reporte completo y detalle filtrado separados; otras apps intactas, sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4c2c: horas locales IXS por nomenclatura | Genesis `0aaa59d` local; dashboard: contrato de horas IXS | 49 contratos originales, 56 pruebas nuevas; 844 pruebas del módulo en una corrida, cobertura 91.80 %, ruff/formato/mypy pasan. Gates globales pendientes | Siguiente: lectores/coordinador de fuentes IXS, preservando reporte de presupuesto y detalle filtrado por separado, antes de endpoint/UI. EVA y otras apps intactos, sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4c2b: recursos/costos y bandas IXS | Genesis `93b9eff` local; dashboard: contrato de recursos | 38 contratos originales, 45 pruebas nuevas; 788 pruebas del módulo en una corrida, cobertura 91.73 %, ruff/formato/mypy pasan. Gates globales pendientes | Siguiente: horas por nomenclatura S#/CR# y lectores/coordinador IXS antes de endpoint/UI. Duplicados originales documentados; otras apps intactas y sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4c2a: hitos y motor completo IXS | Genesis `486310e` local; dashboard: contrato resumen IXS | 37 contratos originales, 41 pruebas nuevas; 743 pruebas del módulo en una corrida, cobertura 91.50 %, ruff/formato/mypy pasan. Gates globales pendientes | Siguiente: lectores/coordinador IXS y detalle original de recursos/costos antes de endpoint/UI. Motor puro sin modificar estados/EVA ni otras apps; sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4c1: motor puro IXS por etapas | Genesis `ed05dee` local; dashboard: contrato IXS | 55 contratos originales y 61 pruebas nuevas; 702 pruebas del módulo, cobertura 91.30 %, ruff/formato/mypy pasan. Gates globales pendientes | Siguiente: hitos originales/adicionales y fuentes completas IXS antes de endpoint/UI. Suspensión actual requiere Azure; estado/EVA/otras apps intactos y sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4b5: pantalla Ejecutivo AER | Genesis `deb0b8d` local | 10 pruebas nuevas, 785 frontend con cobertura, lint/build/formato propios pasan; revisión claro/oscuro a cinco anchos, teclado y datos faltantes sin errores/desborde | Cotejo real completo y Ejecutivo IXS pendientes. Gates globales: formato ajeno y script POSIX en Windows; otras apps intactas, sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4b4: servicio y endpoint Ejecutivo AER | Genesis `ef68ea7` local; dashboard: contrato combinado | 5 contratos originales; 19 pruebas nuevas; 641 pruebas del módulo y cobertura 91.02 %, ruff/formato/mypy pasan; OpenAPI reproducible. Gates globales pendientes | Siguiente: pantalla AER y cotejo real completo; luego motor/pantalla IXS. Sin cambios a otras apps, sin frontend ni push |
| 04/11/2026 | Héctor (con Codex) | G10e4b3: reporte local Clockify y CR del Ejecutivo | Genesis `fc5f993` local; dashboard: contrato proveedor/CR | 19 contratos originales; 31 pruebas nuevas; 622 pruebas del módulo y cobertura 90.92 %, ruff/formato/mypy pasan; make no disponible | Pendiente coordinación de ficha/Planeación/RAID, endpoint/UI e IXS. Sin cotejo real de este reporte; otras apps intactas y sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4b2: ficha y rangos del Ejecutivo AER | Genesis `7970ff8` local; dashboard: contrato de ficha/rangos | 22 contratos originales; 28 pruebas nuevas; 591 pruebas del módulo y cobertura 90.81 %, ruff/formato/mypy pasan; make no disponible | Pendiente proveedor, selección de tareas CR, coordinación de fuentes y endpoint/UI; luego IXS. Otras apps intactas, sin datos reales ni push |
| 04/11/2026 | Héctor (con Codex) | G10e4b1: entradas y tarifas locales del Ejecutivo AER | Genesis `90a8a01` local; dashboard: contrato Clockify ejecutivo | 12 contratos originales; 30 pruebas nuevas; 563 pruebas del módulo y cobertura 90.75 %, ruff/formato/mypy pasan. make no disponible | Pendiente ficha MPB/Proyectos, rango/proveedor y selección CR; después endpoint/UI e IXS. Solo datos de pruebas; otras apps intactas y sin push |
| 04/11/2026 | Héctor (con Codex) | G10e4a: motor ejecutivo AER/T&M | Genesis `1b1f7e7` local; dashboard: contrato ejecutivo AER | 13 contratos originales, 15 pruebas nuevas y 533 del módulo; cobertura 90.57 %, ruff/mypy/formato pasan | G10e4b: fichas/rangos/tarifas y lectores de horas, fuente disponible explícita; pantalla e IXS pendientes. Sin cambios de UI, API global ni otras apps; sin push |
| 04/11/2026 | Héctor (con Codex) | G10e3: panel Azure general y lector compartido con RAID | Genesis `edb9854` local; dashboard: contrato del panel | 4 contratos; 12 proyectos/1,554 WI reales idénticos; 518 pruebas backend (90.17 %), 775 frontend y build | Continuar el resumen Ejecutivo del detalle. Sin cambios en ai_hub/Lin, sin escrituras ni push; P1, G8 y gates globales pendientes |
| 04/11/2026 | Héctor (con Codex) | G10e2: Gestión RAID AER/IXS, sin modificar ai_hub ni Lin | Genesis `4f5005a` local; dashboard: contratos RAID | 6 contratos; 12 proyectos/61 registros reales iguales; 510 pruebas backend (90.33 %) y 771 frontend | Cotejar Azure general. Falta AER_Riesgos real; permanecen P1, G8 y gates globales. Sin push ni despliegue |
| 04/11/2026 | Héctor (con Codex) | Revisión de Claude y continuación G10e1: Planeación manual | Base Genesis `34629ae` (G10c5b3), continuación `b8a4f46` local; dashboard `4958517` | 4 contratos idénticos; 500 pruebas del módulo (90.26 %), 767 frontend y build; 8 combinaciones visuales | RAID/Azure siguen sin cotejo. Hojas de Planeación ausentes. G6b/G8/G11/G12 y gates globales pendientes; no desplegar ni hacer push |
| 04/11/2026 | Héctor (con Claude) | G10c0-G10c5b3: costos, márgenes, financiera, comercial y Business Overview completo (con operaciones); revisión de G10a1/G10a2/G10a3/G10d y corrección de Inversión | Dashboard `8cee24c` (contratos `test_costos_contract.py`, `test_comercial_contract.py`, `test_operaciones_contract.py`); Genesis `34629ae` (módulos `costos*`, `margenes`, `financiera`, `comercial`, `ejecutiva`, `operaciones_*`, `historia_periodo`; endpoints `costos/`, `margenes/`, `financiera/`, `comercial/`, `ejecutiva/`, `operaciones/`; secciones React Costos, Márgenes, Financiera, Comercial, Business Overview) | Con la base local importada: 152/152 costos, 173 oportunidades de margen, 42 cuentas, 1589 oportunidades comerciales, 110 proyectos de operaciones (consumo y resumen) y horas por cuenta de 250 clientes, todo con 0 diferencias frente al dashboard. Inversión tenía un error (no adjuntaba la historia de Azure) y ya está corregido. Navegador en claro, oscuro y 390 px con AA | **Qué sigue.** (1) Sin bloqueo: cotejar contra el dashboard los pilotos G10a4 (Operativa), G10e (pestañas de proyecto) y G10f (IA), y el catálogo de proyectos; poner caché o un botón de preparar costos (el resumen completo tarda unos 10 s con datos reales en SQLite, medido el 04/11); usar `shared_range` de `costos_horas.py` en EVA 3. (2) Para la sesión de la base: confirmar P4 (lectura en `psql-flx-genesis`), P2 (tamaño del histórico y quién lo carga en UAT) y P1 (quién ve finanzas, porque hoy todo es superusuario); con eso salen G6b, G11 y G12. (3) G8 espera las cuentas de servicio de P3. **Cómo correr:** backend `cd C:/Genesis/genesis/Genesis; .venv/Scripts/Activate.ps1; python manage.py runserver`; frontend `cd C:/Genesis/genesis/frontend; pnpm dev`; para ver finanzas y operaciones hace falta una sesión de superusuario y la base local con datos (`importar_datos_dm`). La variable `EVA_AZURE_FEED_IDENTITY` va en `Genesis/.env` (junto a `manage.py`; `BASE_DIR` de `settings.py`) (identidad del feed 1 de AzureHistoryFeed). No subir a `UAT`/`main` ni usar `--force`. Límites conocidos: sin tipo de cambio externo en Comercial (los importes en otra moneda salen pendientes); `operations` del resumen sale de las hojas guardadas, no de una precarga |
| 03/11/2026 | Héctor (con Claude) | G10a0: motor GSE en Genesis con paridad | Dashboard: `tests/contracts/test_gse_contract.py` y `gse_db/`; Genesis, commit de G10a0 (`gse_base.py`, `gse_catalogo.py`, `gse_equipo.py`, `gse_mes.py`) | 11 casos idénticos al dashboard, 98 % de cobertura del módulo, mypy y ruff limpios; sin endpoint ni pantalla | Seguir con G10a1 (Facturabilidad: mes y año sobre el motor, endpoint y pantalla). Aún sin push |
| 03/11/2026 | Héctor (con Claude) | G10b-EVA3: EVA 3 en Genesis con paridad con datos reales | Dashboard: `tests/contracts/test_eva3_contract.py` y `eva3_db/`; Genesis, commit de EVA 3 (`mpb.py`, `eva3_consumo.py`, `eva3.py`, endpoint `eva3/`, sección EVA 3) | Cuerpo real idéntico (15 en progreso, 40 finalizados, 0 diferencias); 702 pruebas de Vitest; navegador con AA en claro, oscuro y 390 px | Seguir con Operativa (G10a: capacidad, facturabilidad, inversión) o con Cuenta y Horas por mes (G10d, regla 3 de AGENTS); G10c y G10e esperan P1 y G8. Aún sin push |
| 03/11/2026 | Héctor (con Claude) | G10b-EVA4: EVA-04 en Genesis con paridad con datos reales | Dashboard: `tests/contracts/test_eva4_contract.py` y `eva4_db/`; Genesis, commit de EVA-04 (`eva4*.py`, `texto.py`, `fechas.py`, `hojas.py`, endpoint `eva4/`, sección EVA-04) | 5 de 5 meses reales idénticos al dashboard; 682 pruebas de Vitest; navegador con AA en claro, oscuro y 390 px | EVA 3 (AER y T&M, hoja MPB): contrato en el dashboard, `build_aer_tym_summary` y consumo de Clockify en Genesis; después Operativa (G10a) y Cuenta y Horas por mes (G10d). Aún sin push |
| 03/11/2026 | Héctor (con Claude) | Tablas `management_` y datos reales en la base local de Genesis; paridad de EVA 1 con datos reales | Genesis, commit de la migración `0003` y los `db_table`; dashboard: plan | Importación real de 26 tablas en `Genesis/db.sqlite3` (7 min 33 s) y 9 de 9 consultas de EVA 1 idénticas al dashboard | Probar la pantalla en el navegador con esos datos y seguir con EVA 2-4 (G10b) u Operativa (G10a); la carga en PostgreSQL y los permisos (P1, P2) esperan acceso. El paquete `tmp/genesis-export-real` (3.9 GB, ignorado) sirve para cargarlo a Postgres |
| 03/11/2026 | Héctor (con Claude) | G9e: pantalla React de EVA 1 en Genesis | Genesis, commit de G9e (`eva/`, `managementService.leerEva1`, `management.css`) | 659 pruebas de Vitest, lint, formato, cobertura y build; navegador en claro, oscuro y 390 px con AA | Comparar EVA 1 con datos reales (importar el paquete de Azure y EVA en una base desechable y cotejar cortes contra el dashboard); luego EVA2-4 (G10b) o Operativa (G10a); medir en PostgreSQL (P2) cuando haya acceso |
| 03/11/2026 | Héctor (con Claude) | G9d: endpoint `/api/management/eva1/` en Genesis | Genesis, commit de G9d (`views.py`, `urls.py`, `settings.py`, OpenAPI y docs de referencia) | El endpoint devuelve los cuerpos del contrato del dashboard; 305 pruebas, 97.6 % de cobertura | G9e: pantalla React de EVA 1 en `components/views/management/eva/` (tarjetas TP, Suspendidos, T y C; pivotes por DM; tabla de 27 columnas con filtros, orden y CSV; selector de corte), claro y oscuro, con `managementService.leerEva1` |
| 03/11/2026 | Héctor (con Claude) | G9c4: motor de métricas e historia de Azure en Genesis | Dashboard: `test_eva1_historia_contract.py` y `eva1_db/export_historia/`; Genesis, commit de G9c4 (`eva_motor`, `eva_historia`) | Tres cuerpos con historia idénticos a los del dashboard; 222 pruebas del módulo, 97 % de cobertura | G9d: endpoint `GET /api/management/eva1/` (corte, manager, service), variables de entorno (identidad del flujo y cierres), OpenAPI y permisos de sesión; luego G9e (pantalla React) |
| 03/11/2026 | Héctor (con Claude) | G9c3: lectura del inventario guardado y pantalla EVA 1 en Genesis, con paridad | Genesis, commit de G9c3 (`eva_clockify`, `eva_metricas`, `eva_inventario`, `eva_pantalla`, `plano`) | 5 cuerpos idénticos a los del dashboard; 192 pruebas del módulo, 97 % de cobertura, ruff y mypy estricto | G9c4: motor de métricas de Azure para cortes pasados (`build_row`, `attach_history`) y escenario con revisiones; luego G9d (endpoint `/api/management/eva1/` y variable `EVA_MONTHLY_CLOSES_ENABLED`) |
| 03/11/2026 | Héctor (con Claude) | G9c1-G9c2: iteraciones, horas, totales y vista de EVA en Genesis | Genesis, dos commits locales (`eva_*.py`) | Pruebas del módulo en verde, ruff y mypy estricto; los cuatro módulos nuevos con cobertura completa | G9c3: leer el inventario guardado y `at_cut`; luego G9c4 (motor de métricas de Azure) y G9c5 (paridad con `eva1_db/`) |
| 03/11/2026 | Héctor (con Claude) | G9b: contrato JSON de EVA1 | Dashboard: `tests/contracts/test_eva1_contract.py` y `eva1_db/` | Cinco cuerpos y paquete de exportación congelados; 1,809 pruebas de contratos y portal | G9c: portar a `dashboard_management` `summary_iterations`, `at_cut` y la atribución de horas, `azure_history`, `dm_totals`, `eva2` y `select_view`, y comprobar contra `eva1_db/` copiado a `tests/datos/` de Genesis |
| 03/11/2026 | Héctor (con Claude) | G9a: contexto de EVA1 sin petición ni plantilla | Dashboard: `eva1_screen.py` y `views.eva1` | 387 pruebas de EVA, acceso y refresco; ruff y mypy | G9b: escenario sintético y contrato JSON de EVA1 (hay que armar fuentes, alcances y horas de Clockify). Luego G9c (portar cálculos) |
| 03/11/2026 | Héctor (con Claude) | G7 cerrado con Azure real; contraste AA de KPIs | Dashboard: exportador con microsegundos; Genesis: `management.css` (pestaña activa y degradado del encabezado) | Azure y EVA reales idénticos (conteos, JSON y campos); 536 textos por tema cumplen AA | Medir la carga en PostgreSQL (P2); G8 (espera P3) o G9 (EVA1); decidir si el encabezado conserva el degradado |
| 02/11/2026 | Héctor (con Claude) | G7: datos base en Genesis | Genesis, commit de G7 (local, sin push); Dashboard `852bd80` | Paridad con datos reales de Clockify y catálogos; 110 pruebas del módulo | Importar el grupo de Azure con datos reales y medir en PostgreSQL; luego G8 (trabajos de sincronización, espera P3 para credenciales) o G9 (EVA1) |
| 02/11/2026 | Héctor (con Claude) | G6: pantalla de KPIs de DM en React | Genesis, commit de G6 (local, sin push) | 633 pruebas de Vitest, cobertura y build; navegador con datos reales en claro, oscuro y 390 px | G6b (permisos, espera P1), medir contraste AA, y decidir el siguiente bloque (EVA1 o Capacidad). Antes de UAT: exportar e importar los demás grupos de tablas |
| 02/11/2026 | Héctor (con Claude) | G5: backend de KPI DM en Genesis | Genesis `e32c1f0` y commits siguientes (locales, sin push); Dashboard `bbd90e7`, `fc840ef` | Paridad con el dashboard en 6 consultas; 95 pruebas y 99 % de cobertura del módulo; suite de Genesis sin nuevas fallas (ver `odd/tasks/dashboard-management.md`) | G6: pantalla KPI DM en React; antes, importar `tmp/genesis-export-kpi` a una base local de Genesis para probar con datos reales |
| 02/11/2026 | Héctor (con Claude) | D3: comando de exportación | Dashboard, commit del comando `export_for_genesis` | Export real del grupo `kpi` verificado; 139 pruebas de datastore | D5 y G5 (modelos e importación de KPI DM en Genesis desde `tmp/genesis-export-kpi`, que no se sube a Git) |
| 02/11/2026 | Héctor (con Claude) | G4 en Genesis; D1, D2 y D4 de KPI DM en el dashboard | Genesis `070ab65` (local, sin push); Dashboard `d8242ee`, `f139547` | Servicio, hook y estados con 27 pruebas Vitest, build y cobertura en verde; contratos y refactor de KPI DM con 2955 pruebas de servidor, 473 de Node y 28 e2e de KPIs | D3 (comando de exportación), D5 (sincronizaciones sin hilos) y G5; el piloto necesita el export y P1 para sus permisos |
| 02/11/2026 | Héctor (con Claude) | G1–G3: rama al día, app `dashboard_management` y módulo `/management` con modo oscuro | Genesis `c2170d0`, `a471580`, `9b1afe7` (locales, sin push) | Vista comprobada en 3 temas y 390 px; backend 5250 pruebas y frontend 11 relacionadas en verde; límites de Windows documentados en `odd/tasks/dashboard-management.md` | G4 (servicio y estados) y D1–D5; esperar P1–P4. Decisión pendiente: el gradiente del encabezado choca con la regla 3 del sistema de diseño de Genesis |
| 02/11/2026 | Héctor (con Claude) | D6 terminado: tokens de modo oscuro | Dashboard, commit de `diseno-modo-oscuro.md` | Medición de colores por hoja (sección Diagnóstico) | Seguir con G1–G3 |
| 02/11/2026 | Héctor (con Claude) | Limpieza previa: 62 documentos históricos, transporte RPC de pruebas, fotos JSON del diseño y herramienta de carga | Dashboard `1f2759e`, `915bbfd`, `7499608` | Servidor 2928; Node 473; e2e 691 + 3 corregidas tras la corrida (33 en sus archivos) | Empezar D1/D3/D6 y G1–G3 |
| 02/11/2026 | Héctor (con Claude) | Revisión completa de Genesis, limpieza del dashboard, preguntas P1–P4, este plan | Dashboard `5b3d7f5` + commit de este plan | Node 473, servidor 1937, e2e capacidad 18 | Empezar D1/D3/D6 y G1–G3; esperar P1–P4 |


### Traspaso 05/11/2026 — prioridad de paridad y corrección de Business Overview

Héctor pidió reescribir el enfoque: mismas funciones, mismos cálculos y estilo lo más
parecido posible al original. La sección 1 es ahora el orden vigente y exige aceptación
por pantalla; se retiró la afirmación de Business Overview/KPI DM visualmente terminados.

En Genesis se eliminó la portada duplicada de Business Overview y se compactó su navegación.
Se restauraron selector y API de periodo, fuentes, detalle de costos/presupuestos pendientes,
minigráficas, barras, ranking compacto, logos y seguimiento con alta/edición/cambio de estado.
El PNG usa la misma biblioteca local del dashboard. La migración solo crea tablas propias;
el complemento copió 42 logos y cero acuerdos sin sobrescribir datos ni modificar el origen.

Validación local: 1,423 pruebas backend en una corrida, Ruff, mypy (252 archivos) y checks de
Django. Suite frontend final: 974 pruebas en una corrida. Los mocks anteriores se ampliaron con autorización de Héctor. Build local válido.
Matriz de Genesis: claro/oscuro a 1450, 1000, 768 y 390 px, sin desborde horizontal global.
Capturas locales en `tmp/design/business-overview-parity/` (no versionadas).

Se probó la consulta real de mayo y su URL. En el original ese mes no tenía corte preparado;
no se afirma una conciliación mensual completa. La diferencia comercial por cotización
permanece visible y pendiente, con las reglas intactas. La última recarga caducó la sesión;
la aprobación visual final y los últimos retoques quedan sujetos a revisión del usuario.
No llamar esta pantalla terminada ni avanzar a otra como si ya estuviera aprobada.

Gates globales con límites: `pnpm gate` se detiene en formato de 164 archivos ajenos;
`pnpm verify` pasa tres pruebas de rutas y falla en la asignación POSIX de entorno en
Windows. `make` no está disponible. No se modificaron archivos ajenos para ocultar esos
resultados. Sin push ni despliegue. Siguiente paso: revisión de Business Overview por Héctor,
resolver las diferencias verificadas y seguir la secuencia de la sección 1.

El cierre de esta corrección también resolvió los enlaces del ranking mediante IDs y alias del
catálogo local (sin enviar slugs a una API numérica), y mantuvo el periodo al pasar al detalle
financiero y a su desglose. Se probaron ambos flujos sin cambiar fórmulas.

### Revisión de proyectos y retiro de portada duplicada (09/11/2026)

Se retira el banner genérico «Dashboard Management / Portal de Delivery» y se reduce la
navegación general a las vistas principales y la sección contextual. La ficha de proyecto
se abre sin ese menú: cabecera propia con ID, nombre, servicio, etapa disponible, metadatos,
actualización de la copia local y pestañas con iconos. La cabecera y el Ejecutivo comparten
una sola lectura; la actualización recarga el contenido activo. Los enlaces desde otras
vistas conservan la URL de origen para regresar con sus filtros.

El Ejecutivo IXS recupera seis tarjetas, resumen y atención ejecutiva, cronograma Gantt/lista
con plan/ejecución/suspensiones/eventos y distribución de horas por área. Se portan las
funciones de presentación del original sin modificar sus fórmulas. Las fuentes faltantes
siguen visibles; AER conserva su propio resumen y contrato. Los paneles existentes de las
demás pestañas conservan sus consultas y acciones, con cabecera y estilos comunes.

Validación: 83 pruebas en 14 archivos de proyectos/navegación, tres pruebas de rutas,
ESLint y formato propios correctos; compilación local válida. Chrome aislado con datos
de prueba en claro/oscuro a 1450, 1000, 768 y 390 px: sin desborde global ni errores JS,
Gantt/lista y navegación de pestañas comprobados. Capturas en
`C:/beecker_dashboard/tmp/design/proyectos-genesis/`, no versionadas.
No equivale a cotejo de cifras reales ni aprobación visual de todas las pestañas.

`pnpm gate` pasa instalación congelada y ESLint, pero se detiene en formato global
(168 avisos en esa corrida, incluidos dos archivos propios formateados posteriormente;
el formato final propio pasa). `pnpm verify` pasa las tres pruebas de rutas y se detiene
en la asignación POSIX de variables de entorno en Windows. La compilación local con
la variable de API definida en PowerShell pasa. No se cambiaron esas limitaciones ajenas.
Sin cambios backend, ai_hub o Lin, sin push ni despliegue. Proyecto en revisión visual.

### KPIs DM, rango y comparación mensual (11/11/2026)

Por indicación de Héctor, esta entrega vive primero en Dashboard Management local.
El histórico mensual muestra tres meses por defecto y permite elegir Desde mes / Hasta mes
dentro del año del histórico. El rango recorta la tabla y determina las tarjetas de rachas.
La gráfica y la tabla trimestral conservan el año completo. La comparación de C y TP consulta
el mes inmediatamente anterior al mes de consulta, con los mismos DMs seleccionados y usando
las capturas persistidas. C muestra diferencia en puntos porcentuales y TP variación porcentual.
Sin captura anterior no se inventa una comparación. Enero consulta diciembre del año previo.

Mejor racha cuenta los meses con C = 100%; peor racha cuenta los meses con C entre 0 y 50%.
Se excluyen del conteo los meses sin dato y los meses sin proyectos. En empate se ordena por
la proporción de meses que cumplen el criterio y después por nombre. Las frecuencias
pueden corresponder a meses no consecutivos, como en la referencia de Gerardo.
La copia de estos cambios adelantada en Genesis fue retirada a petición de Héctor.

### Facturabilidad local con Billable y capacidad inicial (11/11/2026)

Autorizado por Héctor. Se usa Billable ($) de cada registro de Clockify en el cargador
de Facturabilidad. GseContext recibe una opción explícita; el resto de consumidores
mantiene el criterio de catálogo. Se cuentan todas las personas con banda vigente del mes
para capacidad inicial, incluso sin registros. Sin columna del mes no se inventa plantilla.
R, P y NMK continúan como bandas existentes; no hay evidencia para reinterpretarlas.

Horas mensuales aprobadas por persona, enero–octubre 2026:
168, 152, 168, 164, 160, 176, 176, 168, 168, 176.
Noviembre, diciembre y otros años conservan el calendario disponible.
Las bajas confirmadas siguen usando el último registro local. Abril y julio muestran
aviso provisional para bajas porque faltan las fechas de los descansos internos.
No se infieren altas a partir del primer registro de Clockify.

Comparación de octubre con las copias locales y áreas predeterminadas:
antes 52 personas, 9,152 h capacidad, 4,528.07 h AER, 3,890.58 h variable, 91.99%;
ahora 68 personas, 11,968 h capacidad, 4,521.82 h AER, 4,719.62 h variable, 77.22%.
Medición de solo lectura: 0.64 s y 0.57 s respectivamente. No constituye conciliación
con el reporte de Gerardo ni representa una descarga actual de Clockify.
Validación: corrida focalizada de 39 casos de Facturabilidad/páginas y corrida de
80 casos GSE/plantilla/bajas. Genesis queda pendiente de portar estas reglas.

### Capacidad cero y facturables de servicios (11/11/2026)

Nueva instrucción de Héctor a partir de la aclaración de Gerardo. Facturabilidad conserva
las horas Billable de una persona fuera de la plantilla elegible, con capacidad cero,
en lugar de descartarlas. Se mantienen los filtros de áreas seleccionadas.
Los tipos explícitos Becario/Residente o departamento Producto, si vienen en Bandas/rol,
asignan capacidad cero conservando las horas. Se corrigió N/A normalizado como "n a":
ya no cuenta como banda vigente.

Consulta de solo lectura a Bandas/rol actual: encabezados Nombre/ROL/ID Clockify/Enero–Octubre;
sin campos de tipo, ingreso o traslado. Colores hallados: rojo, morado, amarillo y verde,
sin azul. No se asignó semántica a esos colores ni a R/P/NMK sin confirmación.
No se infiere una fecha de traslado a Producto ni un alta con registros de horas.

Copias locales y áreas predeterminadas: septiembre 11,808 h de capacidad,
4,583.17 h AER, 4,541.85 h variable, 77.28%; octubre 11,968 h de capacidad,
4,521.82 h AER, 4,801.52 h variable, 77.90%. Septiembre conserva tres personas
con horas facturables y capacidad cero; octubre una.
Validación focalizada 23 pruebas, Ruff. Falta identificar la fuente marcada en azul
para conciliar la población y las fechas de traslados con Gerardo.

### Conciliación de Facturabilidad y Capacidad con GSE de Gerardo (11/11/2026)

Héctor autorizó usar el Excel aportado como referencia. Se añadió el comando manual
import_capacity_reference y la copia separada Capacidad_Mensual_Referencia en SheetSnapshot.
La importación conserva origen y SHA256, es transaccional y repetible. Respaldo previo
before-capacity-reference-20261111T164319.sqlite3 en tmp/backups.

Solo agosto y septiembre 2026 se importaron: son los meses cuya capacidad del detalle
coincide con el resumen (7,168 y 6,664 h). Los demás meses presentan discrepancias
internas en el Excel y conservan el cálculo de plantilla/calendario.
Comando ejecutado:
.venv/Scripts/python.exe manage.py import_capacity_reference "C:/Users/hecto/Downloads/Copia de (Interno) GSE_OP_25-26 (1).xlsx" --year 2026 --from-month 8 --through 9

Facturabilidad y Capacidad instalada comparten la capacidad por persona de esa copia.
Personas ajenas a la referencia aportan cero capacidad en los meses importados;
sus registros se conservan para consumo y para facturación si son elegibles.
Para meses ordinarios, Capacidad instalada aplica el prorrateo de bajas confirmado
que ya usa Facturabilidad. Se actualizó la prueba de exclusión que descartaba toda
la baja: ahora valida 16 horas de capacidad y conserva sus registros.

Para seguir el desglose del Excel, Facturabilidad usa Billable en AER/TYM/IXB/SaaS/RaaS.
ROC, Soporte y servicios sin identificar quedan fuera de ese indicador. Capacidad
instalada conserva el consumo completo. Se muestra el alcance en la cabecera local.
No se copian los totales de horas del Excel a Clockify ni se fuerza el 99.48%.

Verificación con datos locales y áreas predeterminadas:
agosto capacidad 7,168 h, AER 4,009.50 h, variable 2,347.13 h, 88.68%;
septiembre capacidad 6,664 h, AER 4,583.17 h, variable 1,801.89 h, 95.81%.
Capacidad instalada devolvió las mismas capacidades de ambos meses.
La referencia de septiembre informa AER 5,213 y variable 1,416, con diferencias
también contra su propio detalle. Pendiente conciliar horas por persona/proyecto.
55 pruebas focalizadas aprobadas y Ruff. Cambios solo en Dashboard Management local.


### Facturabilidad histórica hasta septiembre 2026 (11/11/2026)

Héctor confirmó que hasta septiembre de 2026 inclusive todas las horas de los IDs
de proyecto cuentan como facturables, sin exigir Billable. Desde octubre se conserva
Billable. La excepción es exclusiva del cargador de Facturabilidad; no modifica
Clockify, EVA, capacidad, filtros de áreas ni los cinco servicios incluidos.
Se invalidó la caché con prefijo v14 y se aclaró el criterio en las tres pantallas.
Con las copias locales y áreas predeterminadas, septiembre arroja AER 4,584.17 h,
variable 1,924.81 h y global 97.67% sobre 6,664 h. Frente a Gera 99.48%,
faltan 1.81 puntos porcentuales. No se fuerzan las cifras del Excel.
Validación focalizada: 46 pruebas aprobadas. No se modificó Genesis.


### Alcance confirmado de Gera: sin SaaS ni ROC (11/11/2026)

Héctor confirmó la exclusión de SaaS y ROC del indicador de Facturabilidad.
AER es fijo; variables solo TYM, IXB y RaaS. ROC ya estaba excluido.
Se conserva el histórico hasta septiembre sin exigir Billable y desde octubre
se exige esa marca. No se borran registros ni se altera Capacidad instalada.
Caché v15 y leyendas actualizadas. Septiembre local con áreas predeterminadas:
4,584.17 h AER + 1,836.60 h variables / 6,664 h = 96.35%,
3.13 puntos porcentuales debajo del 99.48% de Gera.


### Conciliación anual de capacidad por persona (11/11/2026)

Héctor pidió conciliar todo el año contra la GSE. Se generaron reportes de solo
lectura en outputs/conciliacion-anual-2026: capacidad-por-persona.csv y
capacidad-resumen.csv. Separan Bandas calculada de la referencia importada
activa (agosto-septiembre); no se sustituyeron datos de enero-julio.
Enero: Bandas incluye 103 personas con capacidad positiva (16,880 h), el
detalle GSE 45 (7,560 h), y el resumen aprobado 11,749 h. Enero-julio
presentan 262 combinaciones persona/mes solo en Bandas y 141 con capacidad
distinta; no son conteos de personas únicas. Hay roles distintos entre fuentes.
El archivo no permite conciliar automáticamente el detalle individual con
los totales aprobados. Importarlo sin resolver esa diferencia inventaría una
población oficial. Faltan la plantilla histórica que produce esos totales o
el origen válido de los presupuestos externos, varios guardados con #REF!.


### Aplicación del archivo GSE completo (11/11/2026)

Héctor autorizó aplicar todo salvo los ajustes manuales de julio. Se importaron
855 capacidades mensuales, enero-septiembre 2026, desde [Interno] GSE_OP_25-26.xlsx,
con SHA256 y respaldo SQLite previo en tmp/backups/before-full-gse-reference-*.
Totales por persona: 11,749; 9,880; 10,444; 10,024; 9,285; 7,862; 8,186; 7,168;
6,664 h. Julio conserva detalle sin -144 h; no se añaden 96 h a AER.
El aviso de referencia de julio señala ambos ajustes pendientes. Se admite año
numérico exportado como 2026.0 en el importador. Según las fórmulas completas,
SaaS se incluye hasta agosto 2026; se excluye desde septiembre. ROC excluido.
Se conserva la regla de todas las horas hasta septiembre, Billable desde octubre.
Caché v16 y leyendas ajustadas; datos Clockify sin sobrescritura.
Validación: 55 pruebas focalizadas aprobadas. Genesis sin cambios.


### Corrección de fuente operativa: Clockify y Bandas/rol (11/11/2026)

Héctor aclaró que los datos de Gera son referencia de validación, no fuente
operativa. Se retiró la prioridad de Capacidad_Mensual_Referencia tanto en
Facturabilidad como en Capacidad instalada. La copia importada se conserva
solo para auditoría, sin consumidores operativos ni borrado de datos.
Capacidad vuelve a Bandas/rol + calendario + bajas reconocidas con Clockify;
consumos vienen de registros Clockify. Caché Facturabilidad v17.
Se conserva el criterio temporal de servicios/Billable ya acordado, sin
aplicar ajustes manuales de julio. No afirmar conciliación con Gera: faltan
resolver población histórica y horas distintas de las fuentes.
Prueba de regresión demuestra que una referencia Excel de 80 h y 0 h no
sustituye las dos bandas activas de 176 h ni altera las horas Clockify.
55 pruebas focalizadas aprobadas y Ruff; Genesis sin cambios.


### Exclusión de personal ROC (11/11/2026)

Héctor confirmó que ninguna persona con rol ROC aporta al indicador: ni
capacidad ni horas. Se retiró ROC de OPERATIONAL_ROLES (plantilla compartida
con Capacidad instalada) y se excluye también del agregador de Facturabilidad
aunque se soliciten todas las áreas. No confundir servicio de proyecto ROC
(ya excluido) con rol de la persona. Los registros Clockify se conservan.
Caché v18. Regresiones cubren persona ROC con banda y con horas en AER: no
cuenta como capacidad ni facturable, sin afectar personas operativas.
Mediciones posteriores en outputs/conciliacion-anual-2026/sin-personal-roc.


### Bandas R y P con capacidad cero (11/11/2026)

Héctor confirmó excluir R y P de capacidad. Se reconocen sin distinguir
mayúsculas/minúsculas en excluded_capacity_rows. Se conserva la persona con
capacidad cero para que sus horas Clockify no se borren ni se pierdan del
consumo/facturabilidad de servicios si cumplen el alcance vigente. Aplica
a Facturabilidad y Capacidad instalada mediante attach_month_roster.
Caché v19. NMK no se modifica. Regresiones comprueban R/p, bandas ordinarias
y consumo 20 h y facturables 10 h con capacidad cero. 39 pruebas focalizadas
aprobadas. No hay importación de cifras del Excel ni cambios en Genesis.


### Ajustes de septiembre confirmados por Héctor (11/11/2026)

Se añaden ajustes mensuales explícitos en capacity_adjustments.py, sobre
Bandas/rol, sin importar cifras del Excel: septiembre cero capacidad para
Claudia Ximena Mazon Vera, Enrique Yael Badillo Gutierrez, Luis Enrique Garcia
Rivera, Diego Ovadid Acevedo Cruz y Heidy Cabieles Martinez. Alvaro Andres
Quintero Diaz 80 h; Lidio Gonzalez Gabriel y Miguel Angel Reyes Gonzalez
96 h; Jhoan Ahumada Rivera y Johan Ortiz Hernandez DEV.
Ajustes limitados a septiembre; las horas Clockify se conservan. Compartidos
por Facturabilidad y Capacidad instalada. Caché v20.
Verificación real: 95/95 personas coinciden con la tabla aportada, total
6,664 h y sin personas adicionales con capacidad positiva.
Agosto pendiente: tabla GSE 7,168 h, dashboard 7,552 h, 10 diferencias en
personas de la tabla y 3 adicionales; reporte agosto-tabla-usuario.csv.
24 pruebas focalizadas aprobadas. Genesis sin cambios.


### Exclusiones permanentes y revisión de agosto (11/11/2026)

Héctor confirmó que Claudia Ximena Mazon Vera, Enrique Yael Badillo Gutierrez
y Luis Enrique Garcia Rivera no aportan capacidad en ningún mes. Se aplican
como ajustes permanentes, conservando registros y horas. Al pedir revisar
los cambios de septiembre sobre agosto, se corrigió también el alcance de
Jhoan Ahumada Rivera y Johan Ortiz Hernandez como DEV para todos los meses.
Importes y ausencias de septiembre no se trasladan a agosto. Caché v21.
Verificación agosto: 7,384 h frente a 7,168 GSE (+216 h), sin adicionales
y 8 diferencias individuales pendientes. Septiembre permanece en 6,664 h.
25 pruebas focalizadas aprobadas y Ruff.


### Ajustes de agosto y sincronización de Ángel (11/11/2026)

Héctor confirmó Alfredo 168 h; Alvaro, Daniel y Nicolas 152 h; Sofia
160 h en agosto únicamente. Se aplican sobre Bandas/rol sin cambiar horas
Clockify. Se sincronizó solo Bandas/rol desde Google: Angel Maximiliano
Arenas Muñiz ya tiene A1 en agosto y aporta 168 h por la regla ordinaria.
Caché v22. Agosto: 93/95 personas coinciden, total dashboard 7,504 h frente
a 7,168 GSE; quedan Diego Ovadid y Heidy con 168 h cada uno, contra 0 GSE.
No se extendieron ausencias/exclusiones de septiembre a agosto sin confirmar.
26 pruebas focalizadas aprobadas y Ruff. Genesis sin cambios.


### Cierre de conciliación de capacidad de agosto (11/11/2026)

Héctor confirmó Diego Ovadid Acevedo Cruz y Heidy Cabieles Martinez con
capacidad cero también en agosto. Ajuste mensual, sin alterar julio ni
horas Clockify. Caché v23. Agosto: 95/95 personas coinciden, sin adicionales,
capacidad 7,168 h igual a la tabla GSE. Esto concilia capacidad, no afirma
igualdad de horas facturables ni porcentajes globales. 27 pruebas focalizadas
aprobadas y Ruff. Genesis sin cambios.


### Histórico GSE de capacidad y exclusiones

Se usa el detalle por persona de la referencia GSE para enero a septiembre
de 2026. Desde octubre se aplica Bandas/rol y las reglas vigentes. La vista
de Facturabilidad muestra las personas sin capacidad del periodo elegido.
Las horas de proyectos se siguen leyendo de Clockify. Julio conserva las
8,186 h del detalle. Las marcas azules del Excel señalan nombres y no fechas,
por lo que falta confirmar el mes efectivo de salida de esos casos.

### Cierres de Facturabilidad general y por especialidad (12/11/2026)

La vista general lee enero–septiembre de 2026 del bloque Resumen 2026
de «2. Capacity & Demand». La vista por especialidad lee diciembre de
2025–septiembre de 2026 de «Indicadores PPT C-suite». Ambas consultan
octubre desde el cierre conciliado de Clockify y Bandas/rol. Las versiones
publicadas se conservan en `FacturabilityClose`.

Para recuperar el histórico en una base nueva, aplica las migraciones y
ejecuta `python manage.py import_facturability_closes "<ruta al Excel GSE>"`.
Para publicar un nuevo mes, confirma la cobertura de ambas fuentes tras
el fin de mes y ejecuta
`python manage.py publish_facturability_close AAAA-MM --fuentes-completas`.
La publicación comprueba el mes, la sincronización de Clockify y la
plantilla. Una corrección confirmada se publica con `--revision "motivo"`.
Puedes añadir `--csv "<ruta.csv>"` para exportar el desglose al conciliar.

Por especialidad, QA agrupa TT & CR. Lab IA aporta cero desde agosto de
2026. Los divisores completos de Q1, Q2 y Q3 de 2026 son 488, 488 y 480
horas. La comparación AER de septiembre y octubre usa los registros
Billable de Clockify con prefijo AER. y se muestra junto al resumen general.


### Traspaso: paridad local y Genesis — 12/11/2026, segunda revisión

Se portaron el calendario Desde–Hasta, ETC y avance sobre capacidad, los motivos de salud
con modal En riesgo/Críticos, la consulta de cierres publicados, trimestre/rango por especialidad
y ROC opcional desactivado inicialmente, sin incorporar R&D al elegir solo ROC.

Los históricos aprobados ahora están en `dashboard_management/data/approved_history.json`.
`instalar_historicos_dm` y el paso `historicos` de sincronización instalan únicamente meses
faltantes de Facturabilidad, KPI DM y capacidad de referencia. No necesitan el Excel y no
sobrescriben meses existentes. La migración 0009 aplica la revisión aprobada de octubre.
Este registro sustituye el pendiente anterior sobre consulta trimestral y migración 0007.

Se respaldó SQLite antes de importar los grupos de Management del dashboard local. Las 26
tablas importadas coinciden fila por fila por SHA-256 normalizado: 540,132 registros Clockify,
228,086 work items y 782,304 revisiones Azure, entre otras. Los 21 cierres vigentes de
Facturabilidad coinciden por contenido; octubre general: capacidad 6,456 h y 92.20%.
Se conservaron las revisiones existentes del destino, sin sustituir usuarios, sesiones, ai_hub o Lin.
Evidencia local: `C:/beecker_dashboard/tmp/genesis-data-parity-20261112.json` y
`C:/beecker_dashboard/tmp/genesis-close-parity-20261112.json`.

Validación: suite completa `uv run pytest dashboard_management/tests -q --no-cov` exit 0;
8 pruebas de paridad/históricos/ROC y 15 de filtros/calendario/modal/tablas aprobadas.
`ruff check . ../scripts` y eslint completos pasan; mypy de los cuatro archivos propios
verificados pasa. OpenAPI regenerado y `generar-openapi.sh --check` pasa, igual que
`check_docs_commands.py`. Compilación Vite y tres comprobaciones de rutas SPA pasan.

Límites del gate: no existe make en Windows; pnpm gate se detiene por formato de 166 archivos
preexistentes, sin reformatear el repositorio. pnpm verify pasa rutas pero su asignación POSIX
de variable falla en Windows; compilación equivalente con variable PowerShell pasa.
Mypy global reporta diez errores en cuatro archivos (incluye señales POSIX en ai_hub y código
anterior de Management). La corrida frontend completa inicial dio 432 aprobadas/32 fallidas;
se corrigieron los casos del calendario/filtros de este cambio, pero no se declara esa suite
global verde. Verify backend dio 489 aprobadas, dos omitidas y cuatro fallidas en ai_hub:
una de llamadas y tres de reproducibilidad OpenAPI (lectura de subprocess en Windows).
La revisión visual quedó bloqueada por la política de acceso del navegador. No se modificó
ai_hub/Lin ni se hizo push o despliegue.


### Unión de ramas de Héctor y Christian — 13/11/2026

El usuario pidió unir ambas ramas, publicar main y dejar codex/hector y
codex/christian en la misma revisión. Se conserva Christian en Capacidad del
equipo, Operativa y Business Overview; Héctor conserva el calendario Desde–Hasta,
los históricos instalables por sync_datastore y la documentación correspondiente.
La capacidad instalada y ETC/avance del resumen usan las métricas de capacidad
del equipo de Christian. Facturabilidad conserva sus vistas y cierres.

Se corrigieron errores de integración sin sustituir las reglas de Christian:
reader sin definir en project_metadata, pérdida de project_details/distribución
al refrescar EVA3 con caché y compatibilidad del modelo de capacidad con respuestas
sin jornada explícita. La lista de roles especiales coincide por evaluación con
la rama original de Christian. Las pruebas sintéticas se adaptaron a la nueva
plantilla y a la exclusión de fines de semana.

Validación inicial: 143 pruebas focalizadas backend y 474 frontend aprobadas;
Ruff de archivos integrados sin errores. El merge no incluye outputs, SQLite,
.env, key.json ni credenciales. Genesis no se modifica en esta unión.


Pruebas de navegador de integración: 12 aprobadas (rango de fechas, filtro de
servicio y navegación atrás, salud del portafolio y toda Capacidad diaria,
incluyendo anchos 1450/900/390 y CSP). Se instaló Chromium headless de Playwright
que faltaba en el equipo. La corrida amplia de las tres pantallas se interrumpió;
no se presenta como suite completa aprobada. Ruff de los archivos integrados
pasa; Ruff global conserva dos avisos de longitud previos en kpis_dm.py y
test_kpi_rango_mensual.py, fuera de esta unión.


### Detalle emergente de críticos — 13/11/2026

Críticos comparte el detalle emergente de En riesgo, con enlace a cada proyecto
y motivo. Se muestra con mouse y foco del teclado. Azure/Clockify conservan las
mismas reglas de clasificación; se exponen los motivos de vencimiento y exceso
de presupuesto que ya determinaban Crítica. Caché de Operativa y versión JS
renovadas para no servir motivos anteriores. Cuatro pruebas backend y una de
navegador aprobadas. Trabajo local en codex/hector, sin push.


### Consulta de personas y proyectos de Facturabilidad — 13/11/2026

En especialidad, «Consultar personas y proyectos» abre dos pestañas siguiendo
las hojas del reporte de octubre: persona/rol/capacidad/horas por servicio y
detalle por persona/proyecto/servicio. Permite elegir un mes del periodo y
buscar. API con permiso view_operations y alcance completo. Lee el detalle
local de Clockify mediante el clasificador GSE y Bandas/rol; no modifica datos
ni cierres. Excluye Comida y separa los ajustes aprobados de las horas
registradas. Advierte que el detalle actual puede diferir del cierre publicado,
identifica su revisión y fecha de sincronización, y avisa nombres sin vínculo.
No reconstruye un desglose histórico de personas desde un cierre agregado.
Tres pruebas backend, una de navegador y Ruff de archivos propios aprobados.
Solo Dashboard local; pendiente trasladar a Genesis. Sin push.

Corrección del modal: apiGet recibe los parámetros directamente como segundo
argumento. La prueba de navegador valida mes en la URL para impedir
params=[object Object] y el error 400.

El modal incorpora filtros por columna en ambas pestañas, limpieza de filtros y total filtrado fijo al pie. Sumas sin redondeo intermedio; presentación a dos decimales y aviso cuando faltan capacidades. Prueba de navegador de filtros y totales aprobada.

Corrección de ubicación: el botón vive exclusivamente en Facturabilidad general. Comparación lee FacturabilityClose general, misma revisión del resumen, y muestra capacidad/AER/variables/libres/global publicados. El detalle actual separa servicios facturables de horas registradas totales y señala diferencia por conciliar; no se inventa el reparto individual de un cierre que solo guarda agregados. Filtros personalizados de áreas no muestran referencia publicada global. Tres pruebas backend y una de navegador aprobadas.

Modal de Facturabilidad: oculta únicamente filas con todas sus horas en cero (conserva capacidad positiva aunque no haya consumo). Filtros por columna con buscador, selección múltiple, seleccionar todo visible y Aceptar/Cancelar. Selecciones independientes por pestaña; totales siguen filas filtradas. Prueba de navegador de selección simple/múltiple y filas cero aprobada.

Conciliación del modal octubre: reutiliza _detail_rows del cálculo general para elegibilidad de servicios y Billable. Solo muestra horas consideradas, no consumo ajeno al indicador. AER incorpora los ajustes aprobados; columna de ajustes informativa sin doble suma. Excluye Diego (164 h ROC.NSC.001 + 12 h RAAS.SAC.001 clasificado ROC RaaS). Verificado contra base local: 38 personas, capacidad 6456, AER 4673.4, TYM 514.75, IXB 166.5666667, RaaS 514.7833333, SaaS 0, Otros 83; total facturable 5952.5. No se modifican reglas del resumen ni cierres. Cuatro pruebas backend y una de navegador aprobadas.


### 17/11/2026 · Revisión de Dirección en Dashboard Management local

Por indicación expresa de Héctor, esta revisión se aplica primero al local,
rama codex/hector. Genesis queda fuera de este bloque. Se simplifican el
glosario y el resumen ejecutivo, se unifican nombres/unidades de Finanzas,
Comercial y capacidad, y se explicita la cobertura de costos sin modificar
sus importes ni cierres. Se retiran los controles de actualización manual y
captura del resumen; se conserva la espera de preparación del periodo.

Detalle, criterios, pendientes de fuente y verificaciones en
[Revisión de Finanzas del 17/11](revision-finanzas-2026-11-17.md).
95 pruebas backend, 475 Node y 71 de navegador en sus respectivos alcances;
Ruff de archivos Python editados aprobado. No se afirma suite global.
La auditoría de solo lectura encuentra 15 registros monetarios de 2026 sin
proyecto concreto en la copia del 09/11: requieren validación contable, no
una asignación automática de costos. Sin push, despliegue ni cambios de base.

17/11/2026: por petición de Héctor se retiran los tres botones de información
de las tarjetas de Finanzas, Operaciones y Comercial del Resumen ejecutivo.
Se conserva el enlace al Glosario de indicadores.

17/11/2026 · Moneda, ilustraciones y exportación PNG: Importes en USD junto
al título de Finanzas y Comercial; K/M/B debajo de las tres tarjetas. Nuevos
iconos decorativos de ventas, ingresos futuros y oportunidades, y porcentaje
para margen. Por petición posterior del usuario se recupera Descargar
captura al final del resumen. La copia exportada elimina filtros/ayudas
flotantes y conserva los iconos y barras, sin cambiar datos ni abrir controles
en la página. Se comprueban también píxeles reales de los iconos del PNG.
47 pruebas de navegador (resumen y exportador compartido, incluidos PNG reales
en 1450/390 px con CSP) y 475 Node aprobadas. Sin push ni cambios de base.

17/11/2026: encabezados de las tres tarjetas con iconos centrados, medidas
uniformes y espacio reservado para las ilustraciones. Avisos de Operaciones
bajo su descripción para evitar cruces. Margen bruto usa una calculadora
decorativa en lugar del círculo de porcentaje. Se conserva el cálculo.

### 19/11/2026 · Integración local de los cambios de Dirección

Héctor autoriza comitear el trabajo de `codex/hector` e integrarlo en `main`.
Se incluyen la revisión visual del resumen y Operativa, renovaciones y FTE T&M,
la tarifa individual solicitada, y la unificación de Facturabilidad global
con Capacidad instalada. La gráfica mensual deja de mezclar cierres GSE con
el resumen, conserva el mes al navegar y no modifica los cierres almacenados
ni los KPI DM. Los históricos de AER/T&M conservan sus asignaciones originales.

Alcance y validación en [Revisión del 19/11](revision-dashboard-2026-11-19.md).
107 pruebas backend focalizadas, 85 de navegador y 480 Node aprobadas en sus
respectivas corridas. Ruff de los archivos editados aprobado; se documentan
los fallos de las comprobaciones globales. No se regeneran contratos congelados.
Integración local; sin push ni despliegue de Genesis, UAT o producción.
