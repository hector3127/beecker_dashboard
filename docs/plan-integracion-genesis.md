# Plan de integración de Dashboard Management en Genesis

### Resumen ejecutivo — portada vigente del local

- La ruta de Genesis conserva su identificador de enlace por compatibilidad,
  pero muestra «Resumen ejecutivo», sin subtítulo en el encabezado. La portada
  vigente usa ResumenEjecutivo; el export anterior conserva compatibilidad para
  consumidores anteriores. No se borran ni reescriben pruebas existentes.
- Finanzas usa revenue.revenue o revenue.total, incluidos Confirmed, para Revenue
  y margen; nunca sustituye esa base por invoiced. Cobranza conserva el porcentaje
  del servicio. USD, importes en miles, parcialidad y pendientes como el local.
- Operaciones muestra facturabilidad global, capacidad total/consumida, consumo
  porcentual e inversiones operativa/comercial. La nueva opción explícita
  capacidad=instalada usa la plantilla y horas de Capacidad instalada por rango.
  Conserva días hábiles, festivos, vigencias, ajustes mensuales históricos y sus
  estimaciones en rangos parciales. Las horas se filtran por día, no se prorratean.
  Inversiones deduplicadas por registro y clasificadas por etiquetas existentes.
- El lector de Operaciones anterior y los cierres de Facturabilidad quedan
  intactos. Nuevo lector exclusivamente de lectura; sin migraciones ni escrituras
  en fuentes, bases habituales o históricos. Se amplía el contrato OpenAPI.
- Comercial usa los nombres locales: ventas ganadas (booking), ingresos
  confirmados futuros e importe de oportunidades abiertas, con fuentes vigentes.
- Se conservan periodo, glosario, detalles financiero/operativo/comercial,
  pendientes, gráfica mensual, ranking y acuerdos. Operaciones transmite el mes
  del local; regresos al resumen con el nombre actual. La portada nueva no muestra
  captura, CSV, actualización manual ni el glosario desplegable añadido antes.
  Ranking reutiliza orden/cálculos y usa Revenue y formato USD; no altera la
  lógica de clasificación. Definiciones del nuevo contexto acordes a las fuentes.
- Ocho pruebas nuevas de frontend y seis de backend. Frontend Management + API:
  663/663, 117 archivos, una corrida final en serie. Backend de resumen local,
  Ejecutivo y paridad operativa: 35/35. Sin modificar fixtures congelados.
- Lint, formato y tipos propios, diff --check y OpenAPI --check aprobados.
  Build aprobado. Tras el ajuste final de textos del glosario, 9/9 pruebas
  enfocadas adicionales; no se agregan al conteo de la suite completa anterior. Gate global detenido por formato de 252 archivos
  ajenos; make no disponible. No se declara gate global aprobado.
- Navegador integrado comprobado: Genesis redirige a /login. Queda pendiente
  la validación visual con sesión y datos reales; no se declara igualdad visual
  ni se infiere un porcentaje de paridad a partir de estas pruebas.
- Evidencia: outputs/genesis-parity-20261218/resumen-local-resultados.md.
  Sin commit, push ni despliegue. El módulo Rentabilidad continúa al final.


### Comercial — filtros y exportaciones

- El año del pipeline se restaura desde la URL y se conserva al recargar.
  Cambiarlo mantiene los otros filtros del enlace y sus parámetros ajenos;
  evita la opción duplicada del año predeterminado. No se incorporan controles
  globales ocultos ni se cambian las reglas comerciales de filtrado.
- Se conservan las vistas Año/Mes y el desglose por servicio/cuenta del local.
  Detalle añade los datos A–U ya disponibles en el DTO, búsqueda por palabras
  sin acentos y limpieza local. No modifica los totales del corte.
- CSV nuevos por solicitud: resumen con cifras originales y avisos, grupos
  completos incluso los de Ver más, tablas mensuales/anuales incluyendo cuentas
  contraídas, oportunidades filtradas con A–U y carga del mes o año seleccionado.
  Conservan nulos/ceros, precisión, moneda original y probabilidades ficticias;
  comparten la protección CSV existente. No realizan nuevas lecturas de datos.
- Las descargas del corte anterior desaparecen al cambiar año y no se muestran
  si la fuente falla. No se modifican backend, fórmulas, conversiones ni cierres.
- Diez pruebas nuevas. Frontend Management + API: 655/655, 116 archivos, una
  corrida final con un worker. Una corrida previa con dos workers falló en la
  importación de apiClient/credenciales y en la inicialización asíncrona del
  resolver de una prueba de Ejecutivo. No se modifican tiempos, aserciones,
  cliente, runner, pruebas existentes ni fixtures congelados para resolverlo.
- Backend comercial/resumen/API/conversión/paridad con local: 28/28.
  Lint/formato propios, diff --check, OpenAPI --check y build aprobados
  (aviso de tamaño de chunks existente). Gate global detenido por formato de 253 archivos
  ajenos; make no está disponible. No se declara gate global aprobado.
- Evidencia: outputs/genesis-parity-20261218/comercial-filtros-resultados.md.
  Sin revisión visual en vivo, cambios de fuentes/bases habituales/históricos,
  commit, push o despliegue. Rentabilidad continúa al final.


### Ejecutivo — filtros y exportaciones

- Búsqueda, criterio y sentido de orden del ranking existente se guardan en la
  URL como en el local. Se restauran al recargar y se conservan al cambiar periodo;
  buscar/ordenar no vuelve a consultar las fuentes ni cambia la fórmula del ranking.
- Periodo conserva el selector de rango vigente: cancelar/Escape restaura el
  corte aplicado; fechas históricas y año bisiesto verificados sin alterar reglas.
- CSV nuevos por solicitud: resumen con los valores mostrados, detalle mensual
  con importes originales y ranking con los grupos/filas visibles y su orden.
  Usan las respuestas ya recibidas, incluyen contexto y conservan ceros, vacíos,
  parcialidad y validaciones. Resumen espera la lectura de Operaciones; no exporta
  el corte anterior al cambiar periodo. Reutilizan la protección CSV compartida.
- Diez pruebas nuevas; ninguna prueba existente ni fixture congelado modificados.
  Frontend Management + API: 645/645, 115 archivos, una corrida final con dos workers.
  Backend de Ejecutivo/lecturas/unidades/paridad: 28/28. Lint y formato propios y
  OpenAPI --check y build aprobados (aviso de tamaño de chunks existente).
- Gate global detenido por formato en 253 archivos ajenos; make no disponible.
  No se declara gate global ni comparación visual en vivo aprobados.
- Evidencia: outputs/genesis-parity-20261218/ejecutivo-filtros-resultados.md.
  Sin cambios de backend, cálculos, fuentes, bases habituales, cierres, API,
  commit, push o despliegue. Módulo Rentabilidad continúa al final.


### Cartera — filtros y exportaciones

- Servicio/cuenta y aplicación automática conservados. Limpieza conjunta visible
  solo con filtros activos; conserva parámetros de URL ajenos a Cartera.
- Seleccionar/quitar proyectos visibles conserva selecciones ocultas y no duplica
  IDs. Selección vacía mantiene el significado vigente de mostrar todos.
- CSV de cartera seleccionada y distribución usa las filas ya recibidas. Salud
  y renovaciones añaden búsqueda local y CSV sin recalcular el resumen global.
  Se conservan avisos de detalle pendiente, ceros, faltantes y datos parciales.
- Detalle de DM y su CSV ya conservan la paridad; se verifican sin cambios.
  Sin modificaciones de backend, fórmulas, API, históricos o pruebas existentes.
- Frontend Management + API: 635/635, 114 archivos, una corrida completa con dos
  workers y mismos límites/aserciones. Dos corridas previas con paralelismo por
  defecto presentaron timeout al importar apiClient y fallo posterior de
  credenciales; cliente aislado 34/34. No se cambia el cliente ni el runner.
- Backend de cartera/lecturas/paridad de portadas: 30/30. ESLint/Prettier propios,
  diff --check, build y OpenAPI --check aprobados. Gate global detenido por
  formato en 254 archivos; make no disponible. Sin revisión visual en vivo.
- Evidencia: outputs/genesis-parity-20261218/cartera-filtros-resultados.md.
  Sin cambios de bases habituales, fuentes, cierres, commit, push o despliegue.
  Rentabilidad continúa al final.


### EVA — filtros y exportaciones al nivel del local

- EVA1 y EVA3/histórico: columnas con selección, texto/números/fechas/intervalos,
  orden y limpieza. Color reutiliza las alertas existentes. CSV de todas las filas
  filtradas, sin limitarse a la página, conservando pendientes y ceros.
- EVA4: columnas en clientes/renovaciones/procesos y búsqueda sin acentos por
  palabras. El CSV de clientes filtrados no mezcla el total del equipo completo.
  Tarjetas y totales originales conservados, sin recalcular por filtros locales.
- EVA2/KPI: CSV del corte por DM e históricos mensual/trimestral, sobre valores
  persistidos y filtros globales existentes; no reconstruye capturas ni promedios.
- Controles compartidos con intervalos y comparación numérica que conserva el
  signo. Estilos nuevos limitados a EVA para conservar Capacidad y ROC.
- Frontend Management + cliente API: 628/628, 113 archivos, una corrida completa.
  Backend de paridad EVA/historia/API y KPI/cálculo/API: 68/68. Diez pruebas nuevas;
  no se modifican pruebas existentes ni fixtures congelados en este paso.
- ESLint/Prettier propios, diff --check, build final y OpenAPI --check aprobados.
  Gate global detenido por formato de 254 archivos; make no disponible. No se
  declara gate global ni revisión visual en vivo aprobados.
- Evidencia: outputs/genesis-parity-20261218/eva-filtros-resultados.md.
  Sin cambios de motores de cálculo, fuentes, bases habituales, cierres, API,
  commit, push o despliegue. Rentabilidad continúa al final.


### Facturabilidad — filtros y exportaciones al nivel del local

- Recurso añade filtros de columna, valores/condiciones numéricas/orden y CSV
  de toda la selección. Conserva los promedios del servidor al filtrar.
- Vista de horas bajo demanda: una solicitud de hasta doce meses. Mismo lector
  Billable del local, sin Comida y con corte explícito; distingue fuente ausente
  de cero confirmado. No modifica porcentajes, cierres ni reglas históricas.
- CSV de resumen, especialidad por periodo/trimestre y desglose filtrado por
  personas/proyectos. Cifras originales, vacíos y protección de fórmulas.
  Por área conserva los CSV del portado existente, sin tocar su modelo.
- ROC exclusivo en áreas; permisos conservados. Menú compartido con condiciones
  numéricas opcionales y valores montados solo al abrirlo, sin duplicar tablas.
- Frontend Management + cliente API: 618/618, 112 archivos, una corrida.
  Backend de horas/Facturabilidad/detalle/cierres/trimestres/vivo/desglose: 28/28.
  Sin modificar pruebas existentes ni fixtures congelados. Lint/formato/tipos
  propios, build y comprobación oficial OpenAPI aprobados.
- Gate global detenido en formato de 254 archivos; make no disponible. No se
  declara gate global ni revisión visual en vivo aprobados.
- Evidencia: outputs/genesis-parity-20261218/facturabilidad-filtros-resultados.md.
  Sin cambios de bases habituales, fuentes, tarifas, históricos, commit, push
  o despliegue. Rentabilidad continúa al final.


### ROC — filtros y exportaciones al nivel del local

- Matriz diaria con metadatos y filtros de columna por valores, condiciones y
  orden. Búsqueda/rol/banda/columnas/vista se conservan al cambiar mes o actividad
  y al actualizar. Jornada confirmada visible y sin edición.
- Exportar CSV descarga toda la matriz filtrada, no solo la página. Registros CSV
  reutiliza el lector vigente con selección exacta recurso/proyecto/tipo/actividad
  validada en servidor. Vacíos y selecciones ajenas no amplían la descarga.
- Se conservan permisos administrativos, sesión/CSRF, calendario, clasificaciones,
  indicadores globales y fórmulas. GET existentes conservan comportamiento; no se
  modifican pruebas existentes, fixtures congelados, bases habituales ni cierres.
- Frontend Management y cliente API: 610/610 (111 archivos), una corrida.
  Backend ROC/clasificación/exportación: 33/33. Lint/formato/tipos propios,
  build y comprobación oficial OpenAPI aprobados.
- pnpm gate sigue detenido por formato de 254 archivos; make no disponible.
  No se declara gate global ni revisión visual en vivo aprobados.
- Evidencia: outputs/genesis-parity-20261218/roc-filtros-resultados.md.
  Sin commit, push ni despliegue. Rentabilidad continúa al final.


### 19/12/2026 — Capacidad: filtros y exportaciones en Genesis

- Selección de recurso por ID, categorías, rol/banda y búsqueda. Columnas con
  selección de valores, condiciones de texto/fecha y orden; filtros conservados
  entre vistas e inicialización desde enlaces persona/categoría.
- Matriz CSV de toda la selección, sin límite de página. Registros CSV por
  selección validada en servidor contra la matriz autorizada, con sesión y CSRF.
  Selección vacía/ajena devuelve solo encabezados; respeta plantilla, vigencias
  y corte actual sin modificar duraciones originales ni indicadores globales.
- Frontend Management + cliente API: 605/605. Descarga POST/CSRF y rutas: 4/4
  adicionales en corrida separada. Backend de Capacidad y contratos: 25/25.
  Lint/formato/tipos propios, build y comprobación OpenAPI aprobados.
- pnpm gate bloqueado en formato de 254 archivos; make no disponible.
  No se declara gate global ni revisión visual en vivo aprobados.
- Sin cambios de fórmulas, cierres, bases habituales o fixtures congelados.
  Sin commit, push ni despliegue. Rentabilidad continúa al final.
  Evidencia: outputs/genesis-parity-20261218/capacidad-filtros-resultados.md.


### 19/12/2026 — Puestos y bandas de Planilla Máster en Esfuerzo

- IXS muestra Rol y referencia con puesto/banda/fecha/procedencia ya recibidos,
  sin sustituir rol del proyecto ni banda financiera. AER/T&M reutiliza el componente
  en Esfuerzo y el listado por recurso cuando hay referencia disponible.
- El lector admite IDs de Clockify de las filas agrupadas y la fecha de su último
  registro seleccionado. No completa identidad desconocida por nombre; conserva
  referencias actuales/históricas y pendientes de evidencia o cambios de fuente.
- No se alteran fórmulas ni pruebas existentes de cálculo. Las pruebas nuevas
  exigen igualdad del resultado completo al retirar únicamente la referencia RH.
  Frontend Management: 563/563. Backend de referencias/Esfuerzo/contratos: 112/112.
  Sin fallos, omisiones ni pendientes; lint/formato/tipos y build aprobados.
- OpenAPI aprobado. pnpm gate sigue detenido por formato de 255 archivos ajenos;
  make no disponible. No se declara gate global ni revisión visual en vivo aprobados.
- Evidencia: outputs/genesis-parity-20261218/esfuerzo-planilla-resultados.md.
  Sin cambios de tarifas, fuentes, bases habituales, cierres, permisos, commit,
  push o despliegue. Rentabilidad permanece al final.

### 19/12/2026 — Cierre de validación de las tarjetas de Operativa/EVA

- El usuario autoriza actualizar las nueve expectativas de interfaz en cuatro
  archivos, conservando pruebas de cálculos. Se comprueban work items de Azure,
  renovaciones, FTE por servicio y vacíos de las tarjetas vigentes. No se modifican
  fixtures congelados, motores de cálculo ni código adicional del producto.
- Corrida completa de frontend Management: 552/552 aprobadas, sin pendientes.
  Contratos/cálculos backend: 67/67 aprobadas, sin omisiones. Lint y formato de
  las cuatro pruebas, y diff --check, aprobados. El gate global de formato de
  Genesis continúa siendo un bloqueo ajeno al cambio; no se declara aprobado.
- Evidencia final: outputs/genesis-parity-20261218/operativa-cards-frontend-final.json
  y operativa-cards-backend-final.xml. Rentabilidad sigue al final.
  Sin cambios de fuentes, bases habituales, cierres, commit, push o despliegue.

### 19/12/2026 — Tarjetas e indicadores de Operativa y EVA

- Genesis muestra en el resumen Budget/Burn/ETC, FTE y renovaciones según servicio,
  junto al avance del portafolio y sus renovaciones. Conserva filtros, salud,
  distribución e inversión. El lector solo añade FTE/días de renovación ya cargados.
- EVA 1 presenta work items abiertos del cálculo existente; EVA 3 separa FTE AER/T&M
  y renovaciones; EVA 4 incorpora sobre límite/sin balance con la misma regla local.
  No cambian motores de cálculo ni cierres. Rentabilidad sigue al final.
- Contratos backend y resultados congelados aprobados. Ocho pruebas nuevas pasan.
  Frontend Management: 543/552 pasan; nueve esperan tarjetas anteriores en cuatro
  archivos, que se conservan intactos. Falta autorización según AGENTS.md de Genesis
  para actualizar esas expectativas de interfaz. No se declara gate aprobado.
- Compilación aprobada; lint de archivos propios y tipos del lector aprobados.
  Gate frontend detenido por formato en 255 archivos ajenos; make no disponible.
  Sin nueva certificación visual tras retirarse la herramienta del navegador en
  la actualización de la app. Sin escrituras de fuentes, cierres, push o despliegue.
- Evidencia: outputs/genesis-parity-20261218/operativa-cards-resultados.md.

### 19/12/2026 — Revisión reanudada en navegador integrado

- Se recorren 14 pares de vistas principales de las aplicaciones locales habituales
  (5173/8001). Se confirman diferencias de composición en Operativa, tarjetas EVA,
  expediente Ejecutivo/Esfuerzo y rutas financieras; Capacidad coincide en personas,
  base y horas, pero conserva controles distintos y 19/7 personas sobre jornada.
- Los datos habituales no son iguales: Genesis KPI llega a octubre, local a noviembre;
  el detalle local de Facturabilidad de noviembre/diciembre está pendiente aunque su
  Operativa sí muestra cifras. Comercial coincide en conteos/pipeline, pero difiere en
  importes y Genesis avisa ausencia de tipo de cambio. No se atribuyen todas estas
  diferencias al código ni se alteran cálculos para hacerlas coincidir.
- Se reusan copias aisladas existentes. Ambos backends anuncian arranque; navegador
  agota navegación, aunque la copia local registra después HTTP 200 de EVA 1/logos.
  No se verifica renderizado final de la pareja aislada. Se detienen los procesos de
  comparación creados, conservando servidores habituales y bases del usuario.
- No hay porcentaje global certificado: faltan mismos datos/cortes y recorridos de
  cuenta, Horas por mes, ROC actualizado, inversión, descargas, permisos y resto del
  expediente. No confundir mejoras de latencia o pruebas aprobadas con paridad.
- Evidencia: outputs/genesis-parity-20261218/revision-navegador-20261219.md.
  Sin cambios de producto, fuentes, cierres, commit, push o despliegue. Rentabilidad
  de cuentas continúa al final.

### 18/12/2026 — Ejecutivo: menor trabajo repetido y recorrido posterior

- Se perfila Ejecutivo después del lote anterior. Se repiten la clasificación
  de CR por cada proyecto, el recorrido DataRevenue por cada cuenta ROC y un
  desglose de oportunidades que Ejecutivo no muestra.
- build_financial_snapshot conserva oportunidades por defecto; Ejecutivo pide
  explícitamente omitir solo ese desglose. Los vínculos ROC se preparan una vez
  por consulta, con idénticos alias, mensualidades y pendientes. El uso individual
  de account_scope conserva su camino anterior. Los CR se agrupan una vez por
  origen, manteniendo ventas propias e IDs completos.
- El resumen comercial permite pedir únicamente los totales existentes; los
  filtros y cifras son los mismos y Comercial normal conserva todos sus gráficos.
  Inversión solicita los campos que usa y rechaza temprano filas sin etiquetas
  de inversión; conserva duales, nomenclaturas, cobertura y deduplicación.
- Tres rondas HTTP individuales, misma copia aislada y corte 18/12: Ejecutivo
  mediana 10.511 → 8.039 s (23.5%). Continúa siendo el tramo más lento. Inversión
  2.144 s y Operaciones 3.406 s no muestran una mejora grande. Capacidad 0.286,
  ROC 0.646, recurso mensual 0.134, facturabilidad general 0.555, KPI DM 0.013 y
  Comercial 0.636. Las nueve rutas conservan data por hash y responden HTTP 200.
  No incluye renderizado ni acredita latencia de producción.
- Se ensaya reutilizar normalizaciones de texto en memoria; sin beneficio
  consistente, se retira completo el cambio en ejecutivo_proveedor.py. No se
  introducen cachés persistentes ni archivos de respuesta.
- Una sola corrida final: 219 pruebas dirigidas aprobadas, sin omisiones,
  incluyendo contratos financieros, Comercial y Operaciones. Ruff, formato,
  ty, diff --check y script oficial OpenAPI aprobados. make gate/verify sigue
  no disponible; no se declara gate completo aprobado.
- Evidencia: outputs/genesis-parity-20261218/ejecutivo-lecturas-rendimiento.md.
  Sin nuevas migraciones, escrituras de fuentes/cierres, push o despliegue.
  Rentabilidad de cuentas queda al final; resta reducir el costo de reconstruir
  todo el ejercicio financiero durante la consulta de Ejecutivo.

### 18/12/2026 — EVA 4, Capacidad/ROC y Ejecutivo: lecturas e índices

- EVA 4 comparte el catálogo anual de tareas y proyectos. Reunir las consultas
  por sí solo no mejora la latencia; el plan SQLite estaba recorriendo el índice
  por proyecto para buscar fechas. Se prueban índices en la copia aislada y se
  incorpora 0020_lectura_eva4_indices: cobertura por fecha/proyecto/nombre/tarea
  en Clockify e importación/mes en ROC. Crecimiento medido aproximado de 40 MB;
  no son copias de versiones ni cachés de respuestas.
- Migración aplicada al Genesis local habitual mediante manage.py migrate,
  limitada a esa app y verificando antes la ruta SQLite. Conteos/segundos de
  horas y hashes de cierres/KPI permanecen idénticos. Prueba de aplicación,
  reversión y reaplicación conserva registros y columnas de índices.
- Misma copia aislada, corte 18/12, tres rondas HTTP de cuatro rutas simultáneas:
  EVA 4 mediana 6.605 → 2.189 s. Todas HTTP 200 y data idéntico por hash, salvo
  loaded_at de generación. El conjunto termina antes; en esta carga Cartera y
  EVA 1 pasan de 2.909/2.753 a 3.728/3.594 s. Esa concurrencia sigue por vigilar;
  no se afirma resuelta toda la latencia del módulo ni tiempos de producción.
- Recorrido individual de nueve rutas, tres rondas cada una. Capacidad pasa
  de 7.097 → 0.307 s y Capacidad ROC 7.322 → 0.642: project_metadata consulta
  solo IDs, nombre de fuente y fields, sin documentos completos de Azure.
  Ejecutivo pasa de 25.555 → 10.280 s: el motor cruza BOT/país una sola vez por
  tarea distinta dentro del proyecto y comparte ExecutiveSheets dentro del
  CostContext de esa consulta. No cambia ningún importe ni caso ambiguo.
- Facturabilidad por recurso 0.139 s; general 0.560; KPI DM 0.015; Comercial
  0.661; Inversión 2.311; Operaciones 3.588. Las 27 respuestas por recorrido
  son HTTP 200 y sus data coinciden entre antes y después. Ejecutivo sigue
  siendo el tramo individual más lento. No incluye render del navegador.
- Una corrida conjunta final de 166 pruebas dirigidas aprobadas, sin omisiones,
  incluyendo migración y paridad de cálculos. Ruff, formato y ty de archivos
  propios y script oficial OpenAPI aprobados. make gate/test-migraciones/verify
  no disponible en PowerShell; no se declara gate completo aprobado.
- Evidencia: outputs/genesis-parity-20261218/eva4-y-pantallas-rendimiento.md y
  logs enlazados allí. Un primer ensayo HTTP durante el DDL de prueba se
  descarta por bloqueo de la copia; los tiempos informados se miden después.
  Sin push, despliegue ni trabajo en Rentabilidad de cuentas.

### 18/12/2026 — Cartera y EVA: menor latencia simultánea sin cambiar cifras

- Se acotan las columnas de Clockify para asignación de EVA 1 y consumo de
  EVA 3. Los consumidores de detalle conservan la lectura completa. EVA 4
  agrega únicamente el mes seleccionado, pero mantiene el reconocimiento
  anual de tareas/proyectos; el filtro mensual usa un rango de fechas para
  evitar conversiones por fila en SQLite. No cambian sumas ni redondeos.
- load_inventory_eva y load_eva3 comparten solo ejecuciones coincidentes que
  todavía estén en curso en el mismo proceso. No se guardan respuestas para
  peticiones posteriores ni se crean archivos de caché. Cada consumidor recibe
  una copia independiente; errores liberan la ejecución y permiten reintentar.
  Las transacciones no comparten datos no confirmados. El gancho de historia
  se identifica por flujo, cobertura y día; no se mezclan cortes ni fuentes.
- Mismo arnés HTTP autenticado, misma copia aislada y corte 18/12, cuatro rutas
  simultáneas en tres rondas. Una comprobación final consecutiva reproduce los
  lectores anteriores en memoria y después usa los vigentes, sin tests en paralelo.
  Medianas antes → después: Cartera 11.995 → 2.926 s; EVA 1 10.673 → 2.773;
  EVA 3 5.699 → 1.026; EVA 4 16.556 → 6.729. Las 16
  respuestas por corrida fueron HTTP 200. Hash de data idéntico entre ambas
  corridas, salvo loaded_at de generación EVA 4. No mide render ni producción.
  EVA 4 sigue siendo la ruta más lenta; no se afirma latencia instantánea.
- Una corrida conjunta de 68 pruebas dirigida a concurrencia, lecturas y
  paridad de Cartera/EVA aprobada. Ruff, formato y ty de archivos propios
  aprobados; git diff --check sin errores y script oficial generar-openapi.sh
  --check aprobado. make gate/verify no disponible porque falta make en este
  PowerShell; no se declara gate completo aprobado. No se debilitan controles.
- Evidencia: outputs/genesis-parity-20261218/rendimiento-cartera-eva.md y logs
  enlazados allí. Sin push, despliegue ni cambios de cierres. Rentabilidad sigue
  al final por instrucción de Héctor.

### 18/12/2026 — Capacidad al corte y medición HTTP concurrente

- Héctor autoriza igualar el corte de Capacidad al local. Se replica
  operations_live.report_day/person_capacity: horas hábiles transcurridas dentro
  de la vigencia, festivos, jornada y tope mensual, desde noviembre de 2026.
  capacity_report conserva el comportamiento mensual por defecto; la API pide
  at_cut=True. Se soporta OPERATIONS_CAPACITY_CUTOFF con zona y el mismo recorte
  de entradas que cruzan el instante explícito. El calendario ROC no cambia.
- En navegador Genesis habitual: corte 18/12, 40 personas × 14 días × 8 h,
  base 4,480 h, registradas 4,131.17, facturables 3,141.5, saldo 348.83,
  utilización 92.21%. El corte se muestra en el filtro. No se modifican los
  datos fuente ni se reescriben cierres/KPIs históricos.
- Se completa una medición HTTP real en servidor WSGI temporal autenticado,
  sobre copia aislada, con Cartera y EVA 1/3/4. Una petición individual y tres
  rondas de cuatro peticiones concurrentes. Todas las respuestas HTTP 200;
  cifras data iguales por hash, excluyendo loaded_at variable de EVA 4.
  Medianas concurrentes: Cartera 11.597 s; EVA 1 10.881; EVA 3 5.944;
  EVA 4 16.479. No incluye render ni todo Operativa. La lentitud bajo carga
  sigue pendiente de resolver; no se presenta como un resultado de producción.
- Se ensaya reutilizar conversiones del índice EVA 4; sin mejora medible en
  la segunda corrida, se retira únicamente esa función experimental. Permanece
  el cálculo original. Evidencia en outputs/genesis-parity-20261218/carga-http.md.
- Pruebas backend dirigidas conjuntas: 60 aprobadas, incluyendo capacidad al
  corte, vigencias/jornada, modo mensual original, Planilla, portadas y contratos
  EVA/historia. Ruff y ty de archivos modificados pasan; nueve pruebas frontend
  dirigidas de capacidad pasan. make gate no disponible en este PowerShell.
- Rentabilidad de cuentas sigue al final. Sin push ni despliegue.

### 18/12/2026 — Recurso mensual, Capacidad y ROC en Genesis

- Se recorre el Genesis habitual en el navegador integrado. Al abrir recursos
  se observan primero el encabezado y después los datos; una comprobación los
  encuentra a los 6.6 s del clic, incluyendo sobrecarga de las herramientas.
  No es una medición de TTFB. Posteriormente aparecen HTTP 502 también en
  auth/me; se comprueba backend activo y frontend 5173 apagado (ECONNREFUSED).
  Se vuelve a levantar únicamente el frontend local, oculto, en 5173. No se
  atribuyen esos fallos al cálculo ni se declara resuelta toda la lentitud.
- Recurso mensual: servicio añade serie=mes a la petición de recurso con
  periodo=mes. El backend procesa solo period.months en ese caso; el camino
  anterior conserva enero–mes elegido. La respuesta identifica la serie
  mensual. Las demás vistas y los contratos previos permanecen. Pruebas
  confirman una sola lectura GSE, igual selected y porcentajes del mes iguales
  a la columna correspondiente del acumulado. OpenAPI regenerado: siete líneas.
- La tabla mensual usa esos datos sin recalcular ni confundir cero y ausencia.
  Se corrige el filtro de plantilla: conserva el periodo recibido en meta.
  En navegador diciembre muestra Recurso, Rol, Dic y Promedio.
- Capacidad muestra summary.roster_source en lugar de una etiqueta fija; se
  retira Bandas/rol del subtítulo estático. La base habitual tenía cero personas
  Master y ningún ID configurado. Se usa save_workforce con las cuatro hojas
  de la copia nativa, observadas el 18/12 a las 17:19 UTC. Se importan 212 personas,
  158 vínculos únicos y 54 sin vínculo; sin ambigüedades. Se conserva el timestamp
  original, se configura el ID y diciembre 2026 como primer mes en .env (no Git).
  Un hash de tablas de cierres/KPI antes y después confirma que no cambiaron.
- Comprobación real: Capacidad reconoce Planilla Máster · Operaciones, 40
  personas, 4,131.17 h registradas y 3,141.5 facturables. Aún muestra 7,040 h
  de mes completo: la diferencia con las 4,480 h al corte del local queda
  explícita y no se cambia esa regla de negocio en este lote.
- ROC añade tarjetas con importes existentes y una matriz diaria paginada de
  30 filas, con filtros compartidos, retorno a detalle y ceros conservados.
  Se comprueba página 1 → 2 en navegador y los 31 días de diciembre. Tras
  activar Master: 15 recursos, 2,760 h capacidad, 1,632.55 registradas y
  1,462.49 facturables. Se conserva 23 días × 8 h.
- Validación: 106 archivos / 560 pruebas frontend de Management y servicio
  aprobadas; después, 13 pruebas dirigidas de vistas/rutas aprobadas. Corrida
  backend dirigida de ocho pruebas de recursos, Facturabilidad y Planilla
  aprobada. Build de validación con variable PowerShell compila. Lint frontend
  y Ruff/ty de backend modificados aprobados. pnpm gate falla en formato de
  258 archivos; no se reformatean. make no está disponible en Windows. No se
  declara gate completo ni paridad total de producto.
- Sin push, despliegue, cambios de tarifas o cierres. Rentabilidad de cuentas
  continúa al final. Pendientes: alcance de capacidad al corte vs mes completo,
  pruebas de exportación real y medición HTTP completa de Cartera/EVA bajo carga.

### 18/12/2026 — Lecturas de Cartera y EVA

- Se perfila el backend con la copia aislada de solo lectura, corte 18/12/2026,
  sin proveedores. La primera corrida fría con cProfile de EVA 1 tarda 7.03 s;
  no se compara directamente con corridas calientes para atribuir una mejora.
- EVA materializa una sola vez los IDs de fuentes elegibles, en vez de repetir
  la subconsulta JSON en las lecturas posteriores. La lectura histórica de una
  fuente con payload diferido consulta Summary, sin cargar el resto del documento.
- MonthRows.load admite billable_only=False por defecto. Únicamente el inventario
  EVA 1 pide True: su asignador ya descartaba entradas no facturables. EVA 3 y
  los demás consumidores mantienen la lectura completa. No cambia ninguna regla
  de asignación, importe, tarifa, estado ni cierre.
- Tres corridas alternadas sobre la misma copia: EVA 1 mediana 2.053 → 1.921 s;
  Cartera 2.284 → 2.260 s. Hash de los cuerpos completos idéntico antes/después.
  Estos tiempos excluyen HTTP, render y reconstrucción histórica; no explican
  por sí solos toda la demora observada al navegar. benchmark-final.log conserva
  las corridas. La medición separada de historia no acredita mejora consistente.
- Una corrida dirigida completa: 46 pruebas aprobadas (lectura facturable/general,
  cobertura, lotes, contratos EVA 1/EVA 3, historia, cartera y API). Ruff y ty de
  los tres lectores aprobados. make gate no puede ejecutarse: make no está
  instalado/disponible en PowerShell. No se declara gate completo aprobado.
- Se confirma que el servidor habitual usa SQLite local. Solo se lee su base
  con mode=ro para contrastar el perfil; no se modifica ninguna base real.
- Siguiente: medir el recorrido HTTP en el servidor habitual y continuar
  Facturabilidad por recurso (vista mensual/anual), Capacidad/ROC y restantes
  diferencias de presentación. Rentabilidad de cuentas continúa al final.
- Sin push, despliegue, cambios a los cierres ni regeneración de contratos.

### 18/12/2026 — Prioridad de navegación y carga en Genesis

- Héctor deja las pantallas de Rentabilidad de cuentas para el final y pide
  priorizar las demás vistas y reducir la espera al navegar. Se conserva su
  acceso; no se retira el contenido existente ni se modifican sus cálculos.
- En Genesis, Operativa cargaba EVA, Facturabilidad y Capacidad únicamente
  después de resolver la cartera. Los bloques independientes ahora se montan
  juntos y conservan los filtros y la revisión del botón de actualización.
- managementService comparte exclusivamente lecturas idénticas simultáneas;
  al resolver o fallar elimina la petición. No hay caché de respuestas entre
  visitas; las escrituras se envían por separado.
- Pruebas nuevas comprueban la independencia de los bloques, deduplicación,
  filtros separados, reintentos y escrituras. Se completan las tres respuestas
  simuladas EVA de ManagementHome, sin modificar sus comprobaciones.
- Validación: 103 archivos / 553 pruebas de Management y servicio aprobadas;
  compilación Vite aprobada. En navegador integrado se observaron Capacidad y
  Facturabilidad resueltas mientras cartera/EVA seguían cargando. No se afirma
  una mejora porcentual de tiempo ni resolución de toda la lentitud.
- pnpm gate se detiene en formato de 259 archivos; no se reformatea el repo.
  pnpm verify aprueba tres pruebas de rutas y falla en la asignación POSIX de
  VITE_API_BASE_URL bajo Windows. El build equivalente con variable PowerShell
  sí compila. Los avisos de tamaño de chunks continúan pendientes.
- Sin cambios de backend, bases de datos, cierres, Rentabilidad, push ni
  despliegue. Pendiente medir las respuestas lentas de cartera/EVA y continuar
  la paridad de las otras vistas antes de volver a Rentabilidad.

### 17/12/2026 — Pruebas pendientes de Costos/EVA y frontend

- Héctor solicita resolver los fallos previamente registrados. Se corrige el
  recorrido de imports en la prueba de proyectos: resuelve URLs de módulos con
  query de versión antes de leer el archivo local. Audita el grafo completo.
- IXS, EVA3 y tareas actualizan sólo expectativas de presentación a enteros,
  conservando exactos valores de cálculo, umbrales, orden, fechas y ausencias.
  Los JSON congelados y sus números originales permanecen intactos.
- EVA1 compara completo el contrato anterior y valida aparte eva_insights,
  campo aditivo de la revisión de Operativa. Incluye cortes históricos y DM.
- Costos tenía una referencia anterior a las decisiones del 26/11 y 01/12:
  banda actual aplicada al año completo y revenue sin Confirmed. No se restaura
  ese comportamiento. Se conserva costos.json y su exportación histórica sin
  cambios; el contrato vigente comprueba importes derivados de los insumos,
  bandas por fecha, horas pendientes, suma de personas/bloques, consolidación,
  revenue, facturación, cobranza, meses, cuentas y márgenes. En el escenario
  sólo 1.5 h de octubre tienen banda acreditada: 1.5 × 20.5 = 30.75; las bandas
  futuras no completan horas anteriores. No se regenera ningún fixture.
- Una prueba de oportunidades dependía del día del equipo para distinguir
  diciembre futuro. Se fija el corte del escenario en octubre, sin cambiar
  expectativas ni el comportamiento de producción.
- Validación: suite frontend completa 532 aprobadas; corrida backend dirigida
  de nueve archivos, 54 aprobadas; Ruff de archivos propios y diff-check.
  El barrido adicional de todos los contratos con esas pruebas backend dio
  448 aprobadas/54 fallidas antes de fijar la fecha de oportunidades. Quedan
  53 fallos adicionales en contratos de EVA4, Operativa, cartera y fuentes/
  recursos IXS; no se presentan como suite completa verde ni se modifican
  sus reglas/referencias para ocultarlos. Logs en outputs/*-20261217.log.
- Sin cambios en cálculos de producción, base local, cierres históricos,
  Genesis, commit, push o despliegue.

### 17/12/2026 — Retiro de revisión manual de Finanzas

- Héctor solicita quitar el formulario no solicitado de Revisión de Finanzas.
  Se retiran estado, nota, guardado e historial de la tabla, su módulo JS y
  estilos exclusivos. Se conserva la columna Estado / error y sus avisos de
  cobertura de costos. Sin cambios en cálculos, datos ni cierres históricos.
- Se versiona la entrada JS y la tabla para renovar la presentación. La prueba
  de navegador comprueba que el control no exista con o sin permiso y que la
  pantalla no consulte revisiones. No hay push ni despliegue.

### 16/12/2026 — Validación del lote para push a codex/hector

- Héctor solicita el push de los cambios acumulados. Se revisan y seleccionan
  por nombre 216 archivos de código, pruebas, migraciones, configuración de
  ejemplo y documentación. Quedan fuera .claude/launch.json, _t.py, fuentes
  privadas, SQLite, credenciales y outputs. No hay firmas de credenciales en
  el contenido seleccionado ni archivos protegidos en los commits salientes.
- Pasan 434 pruebas backend de archivos seleccionados y 17 del modelo
  frontend; Ruff sobre todo el Python del lote pasa y makemigrations --check
  --dry-run no detecta migraciones faltantes.
- El barrido amplio de E2E llegó a 102 aprobadas y tres expectativas antiguas
  de presentación fallidas. Se ajustan únicamente los textos esperados de
  porcentajes enteros y los selectores del glosario vigente; la repetición de
  los dos archivos afectados pasa completa: 37 pruebas. La vista nueva de
  Rentabilidad ya tiene su corrida dirigida de nueve E2E aprobadas. Estas
  corridas tienen alcances distintos: no constituyen una suite completa verde.
- El barrido general backend detecta contratos congelados de Costos/EVA1 que
  también fallan en el commit previo 068f081; no se regeneran sus JSON. Tres
  fallos frontend de IXS/lector de rutas también se reproducen en ese commit.
  Ruff global presenta avisos en archivos ajenos al lote. Se conserva esta
  limitación explícita; no se cambian cálculos para hacer pasar contratos.
- La comprobación del commit previo se hizo en una copia temporal de git
  archive, eliminada después; sólo quedan logs en outputs/push-review-20261216.
  El destino autorizado es la rama personal del dashboard, sin merge a main,
  cambios en Genesis, despliegue UAT/producción ni modificaciones a cierres.

### 16/12/2026 — Proyectos desde 2026 en Rentabilidad

- Héctor autoriza avanzar la navegación de cuentas/proyectos sin esperar la
  confirmación de los IDs de SOW. Se añade un catálogo de consulta propio del
  módulo, de sólo lectura: ingresos fechados de DataRevenue, horas Clockify,
  vigencias MPB/Azure y fechas del concentrado operativo desde 01/01/2026.
  Incluye proyectos iniciados antes que tienen actividad posterior y proyectos
  futuros documentados. No hereda evidencia de un padre a S#/CR# ni crea un
  proyecto a partir de una celda con varios IDs.
- Las cuentas con evidencia aparecen en el portafolio; los proyectos de cada
  cuenta incorporan búsqueda y el selector Con actividad desde 2026 / Por
  confirmar fechas. No se descarta silenciosamente una fecha desconocida.
  Proyectos sin cifras publicadas muestran Pendiente y permiten abrir su vista.
- Conserva importes y fórmulas financieros del periodo seleccionado, vínculos
  explícitos de alias y cuentas regionales. Prioriza la propiedad por ID exacto
  ya existente en DataRevenue; no decide cuentas por similitud de nombres. La
  actividad Clockify con propietario ambiguo no acredita una cuenta particular.
  La API propia rechaza periodos anteriores a 2026. Otros endpoints/pantallas
  no cambian. No se importó ni vinculó automáticamente el Excel de SOW.
- Se versionan los módulos JS de esta vista. Se mantiene el diseño aprobado,
  sin subtítulos nuevos, scripts/estilos inline ni cambios de CSP o permisos.
- Validación: 34 pruebas backend dirigidas, siete del modelo frontend y nueve
  E2E (escritorio y móvil, también proyecto futuro sin cifras). Ruff válido.
  Verificación local con SQLite de sólo lectura y sin red: cierres, KPI DM,
  observaciones ROC y fuentes idénticos. Evidencia en
  outputs/profitability-scope-20261216/verification.json y capturas projects-*.
  Sin publicaciones de cierres, commit, push, Genesis/UAT ni despliegue.

### 16/12/2026 — Cuatro IDs confirmados y dos avisos de bandas

- Héctor autoriza resolver los IDs del catálogo de Andrés Zayas Jiménez,
  Carlos Alfonso Sánchez Triviño, Rafael Oviedo Pascuas y Carlos Jair Montiel
  Uribe con los vínculos únicos de Planilla. Los cuatro campos estaban vacíos
  porque el catálogo mezclaba sus cuentas antiguas de Clockify con la cuenta
  confirmada. Se conserva cada ID original en las entradas de horas.
- El catálogo admite el vínculo confirmado de Planilla cuando los otros IDs
  no tienen actividad desde enero de 2026. Un ID contradictorio con actividad
  de ese periodo, incluso sin fecha diaria pero con mes 2026+, sigue pendiente;
  se mantienen los controles de propietarios únicos y alias manuales.
- El aviso current_band_history_mismatch ya no compara como contradicción
  una banda vigente con fecha posterior al último movimiento antiguo. Los
  cambios posteriores o simultáneos contradictorios siguen avisando. Enrique
  Yael Badillo conserva B3 desde 01/02/2025; José Bernabé Ortiz conserva B1
  desde 01/06/2023. Sólo se retiraron sus dos avisos derivados, sin cambiar
  bandas, fechas, movimientos, fuente original ni fecha de sincronización.
- Aplicación local acotada: cuatro campos Person.clockify_user_id y dos
  WorkforcePerson.issues; generación de caché renovada en la misma transacción.
  SQLite bloqueó escrituras a las demás tablas durante la aplicación. Se
  verificaron huellas idénticas en cierres de Facturabilidad (23), KPI DM,
  políticas/cierres EVA y datos ROC (117 observaciones, capacidad y presupuesto).
  Evidencia: outputs/planilla-pendientes-20261216/resolution-applied.json.
- Validación: 69 pruebas dirigidas de catálogo, importación, auditoría y costos;
  Ruff válido. Sin publicaciones de cierres, importaciones remotas, cambios de
  cálculos, commit, push ni despliegue.

### 16/12/2026 — Dependencias, caché y textos de personal

- Héctor pide completar dependencias y aclarar la caché. La instalación sí
  usa caché temporal en archivos (ThrottledCullFileCache, .cache) y resultados
  financieros/operativos preparados en BD. Son mecanismos de consulta;
  Planilla sigue siendo la fuente de personal. No se borra caché, respaldos,
  fuentes ni resultados preparados como parte de esta limpieza.
- sync_sheets por defecto conserva las copias existentes de Bandas/rol y
  Banda salarial al configurar Planilla; no las vuelve a descargar, reemplazar
  ni borrar si desaparecen del libro remoto. Si falta la copia se permite la
  importación inicial histórica. La selección explícita de nombres conserva
  el comportamiento anterior para revisiones deliberadas de esas fuentes.
- Renovación GSE: años históricos conservan sus lecturas; un año mixto no
  descarta la copia de plantilla histórica y uno completamente migrado omite
  también control/base de horas de Sheets. Ejecutiva no invalida Bandas/rol
  al renovar las fuentes actuales con RH configurada. La precarga warm_cache
  de Banda salarial queda sólo en su ruta --legacy ya existente.
- Observaciones ROC nuevas firman catálogo/servicios y Planilla, sin depender
  de Bandas/rol. Históricos mantienen exactamente su firma anterior. El lote
  reutiliza las firmas de dependencias por alcance (histórico/migrado), en vez
  de consultar y serializar las mismas fuentes para cada mes. Conserva el
  control de cambios concurrentes y los cálculos/calendario ROC.
- Capacidad muestra la fuente recibida de la API (Planilla o fuente histórica),
  con etiqueta neutral durante la carga. GSE, desglose, ayuda de costo y
  diccionario usan referencias del periodo; el diccionario indica el corte
  configurado y conserva Bandas/rol como fuente de los meses previos. Se
  versionan los módulos JS modificados; CSP, apiGet y estructura se conservan.
- Verificación local de sólo lectura y sin red: permanecen iguales 23 cierres,
  117 observaciones ROC, 556,357 registros Clockify y las copias de personal.
  Sin sincronizaciones ni publicaciones reales. Evidencia en
  outputs/planilla-dependencias-20261216/verification.json.
- Validación: 82 pruebas backend dirigidas; tras optimizar el lote, 32 de
  dependencias/ROC; 10 de modelos frontend; siete pruebas focalizadas de
  navegador. Ruff válido. Se actualizan las expectativas de fecha del
  diccionario y se espera que termine la navegación antes del teardown E2E.
  No se modifican fixtures numéricos, fórmulas, colores, permisos o despliegues.

### 16/12/2026 — Comando de cierre de Facturabilidad con Planilla

- Héctor autoriza cambiar la fuente sin modificar fórmulas ni cierres.
  publish_facturability_close exige Planilla importada válida desde el mes
  de transición (2026-12); omite toda lectura de Bandas/rol en esa rama.
  Conserva read_gse_month, apply_roster, el alcance de cinco áreas, métricas
  generales/especialidad, Lab IA, redondeos, CSV y controles anteriores.
- Meses previos mantienen su fuente y reglas históricas. Cambiar un cierre
  requiere --revision MOTIVO; se conserva el registro anterior. La publicación
  de general y especialidad continúa siendo atómica e idempotente.
- Validación RH rechaza plantilla parcial, revisión/mes distintos o ausencia
  de evidencia. Un corte configurado anterior al último día del mes no sirve
  para cerrar. Firmas HR/Clockify se comprueban de nuevo bajo transacción antes
  de publicar; un cambio concurrente no produce cierres mezclados.
- Nuevo --dry-run calcula/valida sin llamar al publicador; puede exportar CSV.
  Mantiene --fuentes-completas y el requisito de mes terminado, incluso en
  simulación. No activa cierres automáticos ni tareas Windows/Genesis.
- La lectura RH conserva su protección histórica: si la última importación
  pertenece a otro mes y no acredita el periodo anterior, el comando bloquea
  el cierre hasta conciliar esa evidencia. No usa la plantilla actual para
  reconstruir silenciosamente el mes pasado ni recurre a Bandas/rol.
- Verificación real con DB de sólo lectura y repositorios locales: los 23
  cierres existentes permanecen idénticos. Noviembre se simuló sin publicar;
  diciembre se rechazó por mes abierto. Cero publicaciones reales. Evidencia
  en outputs/planilla-cierre-facturabilidad-20261216/verification.json.
- 53 pruebas dirigidas de cierre/histórico/auditoría/capacidad pasan; Ruff
  válido. El barrido ampliado detecta una expectativa importada anterior que
  aún incluye ROC en el alcance general; no se cambia ese fixture ni el
  alcance vigente para hacerlo pasar. Sin commit, push o despliegue.

### 16/12/2026 — Actualizador de IDs sin escrituras en Bandas/rol

- Héctor autoriza migrar el actualizador. gseObtenerIDsClockify conserva su
  ruta/permisos/CSRF y respuesta, pero vincula identidades al directorio local
  de Planilla. Se elimina el escritor de columnas/celdas de Bandas/rol, también
  en la entrada de compatibilidad write_ids. Sin RH configurada/importada
  devuelve error; no vuelve al escritor anterior. Planilla permanece de lectura.
- La búsqueda conserva la lista completa/paginada de usuarios Clockify y el
  límite de tiempo. Un 403 usa sólo identidades de horas locales del mes;
  el RPC ya no crea repositorio de Sheets, contexto GSE ni BaseWriter.
  No descarga ni guarda horas como efecto lateral de buscar IDs.
- Guarda evidencia persistente en SourceSnapshot independiente, acotada al
  libro de RH. Los nombres completos/alias establecidos aportan candidatos;
  IDs compartidos o contradictorios quedan ambiguos y no sustituyen vínculos
  válidos por otro ID. Se conservan candidatos previos para que una nueva
  importación RH no olvide conflictos. No se utiliza coincidencia aproximada.
- Las vinculaciones cambian la revisión/firma RH sólo cuando hay diferencias.
  Se conserva la fecha de lectura y las filas originales de Planilla, periodos
  laborales, bandas, tarifas y horas. Cambios concurrentes de RH rechazan la
  búsqueda antes de guardar. La interfaz identifica ahora vínculos de Planilla.
- Prueba real sin red: 158 matched/54 unmatched antes y después; cero IDs
  nuevos en los datos locales, revisión RH 1 conservada. Verificados originales
  de RH, empleos, Clockify, Bandas/rol y Master rates sin cambios. Evidencia en
  outputs/planilla-ids-20261216/verification.json. No necesita migración de BD.
- 270 pruebas backend de GSE/Rentabilidad/catálogo/API pasan; una prueba de
  navegador del botón de IDs pasa; Ruff válido. Las pruebas del escritor
  retirado verifican ahora que las hojas no cambien; sus JSON históricos
  no se regeneran. Sin despliegue, commit, push o tareas automáticas nuevas.

### 16/12/2026 — Vista antigua de asignaciones con Planilla Máster

- Héctor autoriza sustituir Bandas/rol conservando cálculos. Desde el mes de
  transición, load_capacity_base usa personal, puestos, áreas, bandas y empleo
  de Planilla importada. Recursos sigue aportando asignaciones, conceptos,
  tipo de recurso y horas; se reutilizan el motor, reglas y CSV actuales.
- Mantiene el alcance completo de personal de esta vista, sin limitarlo a
  las cinco áreas del reporte diario. La capacidad sigue siendo personas
  visibles × días hábiles × jornada, sin introducir prorrateos ni adoptar el
  calendario especial ROC. Meses anteriores conservan la ruta original.
- Cruce por nombre completo único o alias establecido hacia un ID RH único;
  no hace coincidencias aproximadas. Personas sin empleo en el mes se excluyen
  cuando existe evidencia. Referencias ambiguas/desconocidas conservan las
  asignaciones y sus horas, con banda NA y aviso explícito. Datos faltantes de
  RH no se sustituyen con Bandas/rol. Sin importación válida devuelve error.
- El caché mensual incluye revisión de Planilla. Cambios concurrentes rechazan
  la consulta; firma/fecha/procedencia y pendientes acompañan la respuesta.
- Cotejo real sin red y con DB de sólo lectura: 67 personas de referencia
  antiguas frente a 63 de Planilla; 56 asignaciones compartidas conservan
  todos sus campos salvo banda/rol/tecnología. Una asignación sale por vigencia;
  ninguna nueva. Filas totales: 107 → 104, contando las no asignadas.
- Calendario conservado en 22 días × 8 h. La fórmula original cuenta 65
  nombres visibles (incluye dos asignaciones sin vigencia confirmada), 11,440 h
  base. Hay 14 referencias de empleo pendientes en el directorio; no se
  presentan como población confirmada. Caché local de diciembre actualizado.
- 175 pruebas backend dirigidas pasan, incluida la paridad original de
  Capacidad y sus reglas; Ruff válido. Evidencia reproducible en
  outputs/planilla-asignaciones-20261216/. Sin modificaciones en horas,
  asignaciones de origen, calendario ROC, tarifas, cierres o despliegues.
- La prueba de navegador test_capacidad.py no alcanza el lector modificado:
  su URL abre Capacidad diaria y falla en el catálogo GSE porque el Reader
  del fixture no implementa list_sheet_names. Se conserva el fallo visible;
  no se altera el fixture ni el reporte diario para ocultarlo.

### 15/12/2026 — Bandas de costos y márgenes desde Planilla Máster

- Héctor autoriza sustituir la fuente de bandas, conservando tarifas y
  cálculos. Desde PLANILLA_CAPACITY_FROM_MONTH (2026-12), CostContext y el
  costo consumido por proyecto usan la identidad Clockify y banda fechada de
  Planilla. Meses anteriores mantienen Bandas/rol. No se editan los cierres.
- Se conserva CrossMargen mensual con su prioridad y sus valores inválidos
  pendientes, Master rates con el mismo lector y la fórmula horas × tarifa.
  La resolución RH aporta sólo banda/evidencia; ignora las tarifas de
  AnnualRateSchedule para no sustituir la fuente financiera vigente.
  Banda sin tarifa positiva busca la última acreditada del mismo año y empleo.
  Conflictos, vínculos o vigencias desconocidos no recurren a Bandas/rol.
- El adaptador de registros Clockify usa la banda fechada desde el corte;
  conserva la valoración anterior de Banda salarial para registros previos.
  La tabla de tarifas por nombre conserva su contrato legado. Los lectores
  financieros distinguen costo no disponible de cero y conservan las horas.
  Banda/tarifa de referencia del detalle de personas usa la fuente RH actual.
- Firmas financieras, cachés de costos y reportes Clockify incorporan revisión
  de Planilla. Se invalidan los consumidores preparados que muestran costos.
  Ningún worker necesita consultar RH mientras resuelve la banda.
- Cotejo de 114,488 registros publicados, sin red y con DB de sólo lectura:
  110,984 anteriores a diciembre conservan tarifa exacta; diciembre tiene
  3,230 iguales y 274 diferencias atribuibles al cambio de banda/cobertura RH.
  Se publican los costos y márgenes locales con sus faltantes visibles.
  Hay 176 registros de diciembre (384.33 h) pendientes de identidad/vigencia,
  agrupados en 11 casos en pendientes_diciembre.csv. No se completan con cero.
- Resumen y pantallas operativas preparados correctamente. Se actualizaron
  las cuentas/proyectos conocidos; NSC.001_S1 permanece sin ficha en las
  fuentes. Las tarjetas de costo publican su cobertura parcial cuando falta
  información. Cotejo final: los 3,504 registros de diciembre publicados
  coinciden con las tarifas del lector nuevo, sin diferencias.
- Evidencia en outputs/planilla-costos-margenes-20261215/. 158 pruebas backend
  pasan, con una exclusión explícita por fallo previo; siete pruebas de
  navegador de costos/márgenes pasan; Ruff válido. Los fallos de expectativa
  de CrossMargen y de los contratos congelados IXS se reproducen con los
  lectores anteriores recuperados de Git; no se alteran fixtures para ocultar
  diferencias. Sin despliegue, commit, push ni cambios en las tarifas.

### 15/12/2026 — Catálogo e Inversión por especialidad con Planilla

- Continuación autorizada por Héctor: el catálogo con Planilla configurada
  incluye su personal vigente/no vigente importado y los nombres operativos
  y usuarios Clockify. Omite Bandas/rol y Banda salarial como fuentes de
  personas/IDs; no modifica sus lectores financieros. Conserva alias manuales,
  usa el nombre de RH y enlaza variantes por ID confirmado único.
- Homónimos, varios IDs para el mismo nombre o IDs duplicados de RH quedan
  pendientes. No se elige por orden de filas ni se conserva un ID automático
  obsoleto. Fuente ausente/con error/sin personas aborta la publicación sin
  vaciar el catálogo anterior. La importación RH sigue usando Clockify local
  y alias establecidos, sin depender de Bandas/rol para nuevos vínculos.
- Inversión toma el ID del registro Clockify original y la especialidad de
  Planilla. Mantiene la semántica de referencia actual para el acumulado;
  no presenta ese departamento como historial. Para personal no vigente
  exige evidencia en su último empleo. Sin identidad/área queda Sin
  especialidad y conserva todas las horas. Cambios concurrentes de RH
  rechazan la consulta. El pie de fuente indica Planilla cuando se usa.
- El acumulado preparado de horas no cambia ni depende de la revisión RH:
  la especialidad se resuelve al consultar sobre esos mismos registros.
  No se modifican tags, selección de proyectos, horas, costos o tarifas.
- Cotejo local con red bloqueada: 668 registros; 608.67 h operativas y
  621.83 h comerciales, iguales antes/después. Un registro (0.25 h) sin
  especialidad confirmada. Catálogo local publicado con 281 personas,
  195 IDs y cuatro advertencias de identidad; 230 clientes/807 proyectos.
- 131 pruebas backend dirigidas de catálogo, inversión y Rentabilidad pasan;
  11 pruebas de navegador de Inversión pasan y Ruff no reporta errores.
  Evidencia reproducible en outputs/planilla-catalogo-inversion-20261215/.
  Sin Genesis, despliegue, push ni cambios en cierres históricos.

### 15/12/2026 — Plantilla ROC de Planilla con calendario confirmado

- Héctor confirma conservar diciembre ROC en 23 días × 8 horas y sustituir
  sólo la plantilla por Planilla Máster. Desde el mes de transición, población
  con departamento ROC y vigencias RH; incluye personal sin horas. Residentes
  confirmados y Comida continúan excluidos; no se usan bandas R de la hoja
  anterior para decidir la población nueva. Identidad incompleta queda visible.
- Resumen, detalle, CSV y consumidores de capacity_entries(month) comparten
  la selección por ID y fechas de vigencia. Los originales no se borran ni se
  reclasifican. Capacidad mensual = personas RH × calendario ROC, sin adoptar
  días hábiles generales ni prorratear el calendario confirmado. La matriz
  individual mantiene referencia de mes completo, expresada en su ayuda.
- Las observaciones preparadas ROC incluyen firma RH. Pantallas dependientes
  incorporan versión del nuevo consumidor; se conserva el cálculo histórico
  anterior al mes de transición y las filas RocMonthlyCapacity originales.
- Cotejo real sin red, DB de sólo lectura: 15 personas × 23 × 8 = 2,760 h;
  1,360.542222 h registradas y 1,210.233333 h facturables en la importación ROC.
  Personas y matriz concilian con resumen. Sin pendientes de plantilla en ese
  corte. Noviembre conserva 2,688 h y 16 personas; ninguna fila de calendario
  persistido cambió. 73 pruebas backend dirigidas pasan; Ruff válido.

### 15/12/2026 — Lectores anuales por lotes y caché con Planilla

- Héctor autoriza migrar lectores anuales y Capacidad ROC. El lote anual
  clasifica registros desde el mes de transición mediante identidad Clockify,
  vigencia y departamento de RH; los meses previos conservan la ruta anterior.
  Sin evidencia mantiene Por confirmar, sin descartar horas por falta de rol.
- Años enteramente posteriores al corte no requieren Bandas/rol para formar
  la plantilla. Índice de bandas mensual combina referencias anteriores y RH
  sin revalorar costos. Revisión concurrente de RH rechaza el lote.
- Caché anual incorpora firma de Planilla para los años alcanzados. Las claves
  históricas anteriores al alcance conservan su cálculo. El lector por meses
  comparte la implementación GSE mensual ya migrada.
- 110 pruebas GSE pasan; Ruff válido. Sin cambios en datos o cierres.
- Capacidad ROC pendiente de aclaración solicitada a Héctor: diciembre tiene
  calendario confirmado de 23 días × 8 h. Se preguntó si conservarlo y cambiar
  únicamente la plantilla o adoptar días hábiles generales. No se ha modificado
  el calendario, población ni capacidad ROC mientras falta esa respuesta.

### 15/12/2026 — Consulta mensual GSE con Planilla Máster

- Continuación autorizada por Héctor. GSE mensual desde el mes de transición
  usa Clockify local e identidades/vigencias de Planilla. La consulta mensual
  RPC evita contexto remoto: no descarga ni guarda horas en Sheets.
- Conserva las categorías nativas y el alcance GSE (Comida y fines de semana
  incluidos). Horas sin vínculo, sin departamento histórico o fuera de vigencia
  quedan en Por confirmar, con pendientes explícitos. Transferencias del mes
  separan las áreas en detalle sin duplicar horas. Selector de áreas coherente.
- Meses anteriores conservan ruta histórica. No se retira Bandas/rol de las
  consultas anuales por lotes/cachés legadas ni se cambia capacidad ROC.
- Cotejo real local, red bloqueada y DB de sólo lectura: diciembre importado
  suma 6,291.276944 h; áreas y detalle concilian con Clockify. Incluye todo el
  mes importado salvo corte explícito: no equivale al Excel recortado al 15/12.
  15 pendientes visibles. 139 pruebas dirigidas GSE/plantilla/Facturabilidad
  pasan; Ruff válido. Sin despliegues, cambios financieros, cierres o cron.

### 15/12/2026 — Facturabilidad directa con plantilla de Planilla

- Héctor autoriza continuar la integración. El consumidor de Facturabilidad
  desde PLANILLA_CAPACITY_FROM_MONTH usa directamente live_gse y la matriz
  local de Capacidad. Ya no requiere el get_month legado, Bandas/rol ni crear
  una conexión externa antes de sustituir las cinco áreas de ejecución.
- Meses anteriores mantienen la ruta histórica. No se migra GSE independiente
  ni el reporte ROC. Se conservan las reglas de servicios y las correcciones
  explícitas persistidas. Identidad/vigencia/importación pendientes producen
  un estado incompleto, sin presentar la cifra como definitiva.
- Firma de preparación y caché de Facturabilidad versionadas para no servir
  el bloque anterior. Preparación local de diciembre ejecutada sin red.
- Cotejo real sin escrituras: 40 personas, 3,520 h de capacidad al corte,
  3,136.75 h registradas y 2,499.5 h facturables. Coinciden con Capacidad.
  65 pruebas backend dirigidas pasan; Ruff válido. Sin cambios en tarifas,
  costos, cierres publicados, Genesis, tareas programadas, commit ni push.

### 15/12/2026 — Capacidad del equipo usa Planilla Máster desde diciembre

- Tras comparar las plantillas sin modificar datos, Héctor autoriza usar RH
  como fuente de personas/vigencias/departamento/puesto/banda para Capacidad.
  PLANILLA_CAPACITY_FROM_MONTH=2026-12 fija el inicio del consumidor; con una
  fuente configurada, una importación ausente produce pendiente, no respaldo
  silencioso en Bandas/rol. Meses anteriores conservan fuentes y ajustes.
- workforce_capacity alimenta operations_roster para las cinco áreas de
  ejecución existentes. ROC sigue separado; DM, Infrastructure, Quality
  Control y Pre-Sales no se agregan automáticamente a capacidad de ejecución.
  Se conserva la exclusión de capacidad confirmada de Luis Enrique García
  Rivera, aunque su empleo esté vigente. El detalle de fuentes la explica.
- Alta/baja/reingreso y movimientos efectivos delimitan los días elegibles.
  El departamento de Vigente es referencia del mes observado; movimientos
  anteriores con etiqueta general Operaciones no lo sustituyen. Sin evidencia
  de departamento histórico o con periodos superpuestos, queda pendiente.
  No se recalculan meses anteriores a la observación de RH sin conciliación.
- Bandas/tarifas faltantes no eliminan capacidad. IDs ambiguos o ausentes
  conservan la población RH, pero no asignan horas por semejanza de nombre.
  La banda mostrada es referencia RH; los costos financieros no se migran.
- Días elegibles compartidos por matriz, cortes y rangos; exportación de horas
  también respeta vigencias. El consumidor GSE vivo que ya compartía Capacidad
  conserva la misma plantilla de las cinco áreas. Los demás lectores de
  Bandas/rol y los históricos no se retiran en este paso.
- Revisiones RH invalidan preparaciones/cachés de capacidad y resúmenes
  dependientes. Revisión concurrente rechaza el reporte. Fuente, fecha,
  pendientes y exclusiones visibles en instalada; se actualiza la nota del
  resumen de Operativa. Misma jornada/calendario/filtros de consumo anteriores.
- Cotejo real local con red bloqueada: 38 personas conservan exactamente sus
  horas y capacidad. Entran Alberto Pérez Díaz y Octavio Ibarra; salen Joshua
  Nicho (baja 27/11) y Enrique Badillo (DM). 40 personas, 7,040 h de capacidad
  mensual; al 15/12: 3,520 h, 3,136.75 h registradas y 2,499.5 h facturables.
  Evidencia: outputs/planilla-capacidad-20261215/comparacion.json.
- Se publican desde fuentes locales las dos lecturas de Capacidad y se
  preparan Facturabilidad diciembre y Operativa: resultados ok, sin descargas.
  La preparación de páginas/servicios y bases de managers también termina ok.
  Lectura final confirma Capacidad y su resumen con la misma revisión RH,
  más Facturabilidad de diciembre disponible.
- Verificación dirigida final: 105 backend; 8 Node en corrida separada; Ruff
  válido. Navegador dirigido: 5 casos (RH y layout, escritorio/móvil).
  Corrida visual completa: 14 pasan y 1 espera 5.11% en vez del entero vigente
  5%. Corrida backend ampliada anterior: 50 pasan y 3 fallan en
  test_clockify_capacity: dos dobles Reader sin list_sheet_names y una
  expectativa de consumo R/P contraria al filtro existente. No se corrigen
  esos cálculos/expectativas en esta migración ni se declara suite completa.
- Sin cambios en Genesis, despliegues, cron, cierres automáticos, tarifas,
  fuentes remotas, commit ni push. Pendiente: conciliación histórica y alcance
  ROC/otros departamentos antes de ampliar el consumidor de plantilla.

### 15/12/2026 — Referencia de Planilla en AER/T&M y tabla compartida

- Continuación de etapa 2 autorizada por Héctor. El dashboard AER/T&M anota
  detalleRecursos con la misma resolución de identidad de Planilla usada en
  IXB/RaaS/SaaS. Conserva el esquema y los importes originales; no interpreta
  puesto de RH como rol del proyecto. Esfuerzo muestra la referencia en la
  celda de la persona, con banda, fecha y procedencia.
- La tabla genérica de carga por recurso conserva y presenta la referencia;
  su columna financiera se aclara como Banda de costo. El controlador legado
  de asignaciones, retirado de navegación, no se habilita ni se modifica.
- project_aer incorpora revisión, fecha y error de Planilla en la identidad de
  preparación, igual que project_base. Versionado de módulos/CSS para evitar
  mantener la presentación anterior en caché.
- Verificación dirigida: 102 pruebas backend; 22 Node y luego 5 del archivo
  genérico actualizado (incluye una prueba nueva; no sumar corridas solapadas).
  E2E: 6 de Esfuerzo AER y 1 de tabla compartida, en corridas separadas.
  Incluye texto seguro, separación de banda financiera, escritorio/móvil y
  ausencia de desborde. Ruff válido. Sin sincronización remota ni cambios de
  cálculos, capacidad, cierres, Genesis, commit o push.

### 15/12/2026 — Etapa 2 de Planilla: puestos y bandas en proyectos

- Héctor autoriza continuar con la referencia de personal. El detalle compartido
  anota las filas seleccionadas mediante IDs originales de Clockify y la identidad
  única de RH. Asignaciones sin horas admiten nombre completo exacto y único.
  Identidades ambiguas o sin registro original permanecen pendientes.
- Esfuerzo IXB/RaaS/SaaS muestra rol del proyecto, puesto y banda de referencia
  de Planilla, fecha y origen. Búsqueda por persona, rol, puesto y banda. El mismo
  render está disponible en la tabla de equipo existente; no se reemplaza la
  banda/tarifa financiera ni la función del proyecto con el puesto de RH.
- Activos: referencia actual a la fecha observada. Bajas: evidencia al último
  registro del alcance. Conflictos de banda e históricos insuficientes visibles.
  La revisión de Planilla invalida project_base; cambio durante la lectura deja
  la referencia pendiente, conservando los datos numéricos.
- Cotejo local sin red con/sin referencia: CFC.005_S2, 9 puestos/11 bandas en
  11 personas; GPO.007, 7 puestos/9 bandas en 10 personas. Campos numéricos de
  presupuesto, consumo, costos, asignaciones y distribución idénticos. Evidencia
  en outputs/planilla-etapa2-20261215/verificacion-real.json.
- Validación dirigida: 259 backend, 23 Node y 21 E2E de Esfuerzo en corridas
  separadas; Ruff válido. Incluye búsqueda, texto escapado, móvil, scroll y
  ausencia de desborde. Capturas a 1450 y 390 en la carpeta de evidencia.
- La ampliación combinada de Ejecutivo fue interrumpida tras fallos. Una
  reproducción aislada con -x confirma una expectativa previa de 2.5 h frente
  al formato entero vigente de 3 h en inversión. No se declara aprobada esa
  suite ni se modifican sus expectativas como parte de la referencia de RH.
- Sin sincronización remota, migraciones, cambios financieros, commit, push,
  tareas habilitadas ni modificaciones en Genesis. Piloto en revisión; etapa 3
  pendiente de resolver cobertura y acordar clasificación de plantilla.

### 15/12/2026 — Encabezado de Consumo por recurso al desplazar

- Héctor reporta filas visibles sobre el encabezado de Esfuerzo. Reproducido
  en navegador: el encabezado # quedaba 219 px por encima del contenedor al
  desplazar 220 px, por una regla de primera columna con position:static.
- Se elimina esa excepción para conservar el comportamiento sticky del
  encabezado completo. Se mantienen columna de nombres fija y scroll local.
  Versión de CSS actualizada para que el navegador reciba la corrección.
- Regresión con 40 filas, desplazamiento vertical/horizontal y final de tabla
  a 1450, 1000 y 390 px; verificación de geometría y elementos superpuestos.
  Capturas en outputs/effort-scroll-20261215. Sin cambios de datos ni cálculos.

### 15/12/2026 — Etapa 1 de Planilla: cobertura e identidad

- Héctor autoriza iniciar la etapa 1 del plan de migración. Se implementan
  WorkforceDirectory y audit_workforce para diagnóstico local sin escrituras
  de datos ni cambios de fuentes de pantallas. No se crean vínculos por similitud.
- Corte 01/01–15/12/2026: 137 usuarios con horas; 116 vinculados y 21 pendientes.
  Planilla 212 personas, 96 sin consumo. 191100 entradas positivas y 29 de cero;
  cero registros sin fecha o ID. Excepciones de bandas/vigencias y puestos con
  superposición, detalladas en plan-migracion-planilla-master.md y los CSV.
- Evidencia: outputs/planilla-etapa1-20261215/{resumen.md,personas.csv,
  pendientes.csv,auditoria.json}. La consulta distingue puesto actual e histórico,
  banda acreditada y tarifa faltante, y rechaza fuentes que cambian durante el cruce.
- Pruebas dirigidas de importación, costos y auditoría: 53 aprobadas; se cubren
  identidad duplicada, falta de ID, reingreso, vigencias superpuestas, puesto
  anterior/nuevo y banda sin tarifa. Ruff aprobado. No es suite completa.
- Pendiente resolver casos con RH y activar la referencia de Planilla en la
  etapa 2. Sin commit, push, tareas habilitadas ni cambios en Genesis.

### 15/12/2026 — Plan gradual para sustituir Bandas/rol

- Héctor solicita planificar la adopción de Planilla Máster como catálogo
  principal del personal. Plan en [plan-migracion-planilla-master.md](plan-migracion-planilla-master.md).
- La importación y la estimación estándar de Rentabilidad ya existen. Siguiente
  etapa: diagnóstico de vínculos, cobertura y vigencias, seguido de puestos
  visibles, capacidad, facturabilidad/GSE, costos conciliados y retiro de lectores.
- Puesto de RH y función de proyecto son conceptos distintos. La sustitución
  financiera requiere cotejo de fuentes; cierres aprobados conservan evidencia.
- Este turno sólo documenta el plan; no modifica cálculos, datos ni automatismos.

### 15/12/2026 — Roles y presupuesto por persona en Esfuerzo

- A petición de Héctor, el detalle recupera roles del metadata del bloque
  exacto de Azure Summary. Coincidencia normalizada única de al menos dos
  palabras; ambigüedad, roles contradictorios y otros sprints quedan pendientes.
  Recursos conserva prioridad para roles capturados. No se usa el puesto de RH
  para inferir la función de una persona en el proyecto.
- CFC.005_S2: siete roles recuperados para once personas con horas. Burn
  permanece en 790.36 h, no facturables 162.84 h y presupuesto general 700 h.
- Las filas sin asignación se marcan con asignacionPendiente; Esfuerzo presenta
  Pendiente en asignadas y saldo y no acredita excesos individuales sin ese
  presupuesto. Los cálculos numéricos previos quedan intactos; no se reparten
  las horas generales ni se inventan presupuestos a partir de los roles.
- Nueva revisión del esquema project_base para evitar resultados antiguos.
  Las referencias congeladas de cálculo permanecen intactas; la prueba de
  paridad excluye sólo el nuevo indicador de dato pendiente. Se actualizan
  expectativas visuales antiguas para el formato entero vigente y el rol ARQ.
- Sin escrituras a fuentes, sincronización completa, commit, push ni Genesis.

### 15/12/2026 — Consistencia de horas en Esfuerzo

- Héctor autoriza corregir CFC.005_S2: el panorama incluía 48.59 h de S1
  y la tabla las excluía; ambas cargaban sólo hasta el 02/12 desde Histórico.
- El detalle IXB/RaaS/SaaS prioriza las fechas del bloque exacto Summary,
  limitadas al corte de consulta. El panorama aplica la misma nomenclatura
  que el detalle por persona. Se invalida la preparación project_base anterior.
- Verificación local real sin red: consumo y suma facturable por recurso
  coinciden en 790.36 h; no facturables 162.84 h; presupuesto 700 h. Se conserva
  el redondeo existente por registro. No se altera presupuesto ni asignaciones.
- Pruebas dirigidas de Ejecutivo y API; cobertura de exclusión de sprint
  hermano, inclusión no etiquetada, prioridad de Summary y límite del corte.
  Sin sincronización completa, commit, push ni cambios en Genesis.

Actualizado: 30/11/2026. **Documento de entrada y traspaso.** Quien continúe el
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

### 19/11/2026 — Funcionalidad financiera de la referencia RAR

Por petición de Héctor se trasladan navegación entre proyectos y oportunidades,
columnas financieras, ordenamiento/CSV, desglose exclusivo de costos por
oportunidad, reparto ROC por BOT/mercado e inversión 00/000. Se conserva el diseño
actual y las reglas vigentes de tarifas y fechas. Héctor confirmó conservar el
rango seleccionado, incluido noviembre, y la equivalencia ROC.AMK.004 →
ROC.AMK.001. Detalle y límites en
[Paridad financiera](paridad-financiera-referencia-2026-11-19.md).

Validación: 89 backend, 42 navegador y 480 Node en sus corridas respectivas.
Ruff y comprobaciones Django aprobados. El contrato histórico de costos conserva
una discrepancia de base y nuevas diferencias investigadas de asignación; no se
regeneró. Mypy de páginas conserva 88 errores existentes de capacidad y
facturabilidad. La caché local incluye 216 proyectos y cinco IDs sin coincidencia
única pendientes. Sin cambios en main, push ni despliegue.

19/11/2026: Héctor aclara que el margen y la consolidación por cuenta deben
seguir el funcionamiento del RAR. Se elimina la separación inicial de bases:
Financiera toma margen, costo, inversión y parcial de los totales por oportunidad,
igual que la referencia. Se conservan el rango seleccionado y la equivalencia
Aramark confirmados. Se agrega regresión con Confirmed (95% en ambas vistas,
frente al 50% de la base anterior) y se recalcula la caché v23.


### 19/11/2026 — Base Clockify ROC de 2026

A petición de Héctor se descargó exclusivamente el grupo ROC de Clockify,
del 01/01/2026 al 19/11/2026. Nuevas tablas portal_rocclockifyentry y
portal_rocclockifyimport (migración portal 0004). Publicación transaccional
solo tras completar todas las páginas y conciliar el número de registros
por mes; conserva el corte anterior ante errores. Comando explícito:
`python manage.py sync_roc_clockify --hasta 2026-11-19`.

Carga local: 76,795 registros y 149,501,383 segundos (41,528.16 h).
Noviembre: 3,726 registros / 7,564,761 segundos (2,101.32 h), conciliados
con el reporte filtrado del grupo. Se conservan actividades internas,
comida, fechas, usuarios, tareas, etiquetas y facturabilidad; no se guardan
correo ni campos personalizados de personas. Servicios clasifica por ROC ID
único del snapshot Servicios, sin multiplicar por BOT. Los registros sin
coincidencia se conservan explícitamente sin clasificar.

Botón «Ver capacidad ROC» en Asignación y consumo por servicio, con página
`/operativa/capacidad-roc/`: filtro por mes, persona y servicio, resumen por
persona/servicio, detalle paginado y CSV. Requiere view_operations y alcance
completo (también CSV). Sin consultas a fuentes externas al navegar.

La pertenencia al grupo corresponde a Clockify al importar, no reconstruye
altas/bajas históricas. Personas con registros no equivale a plantilla ni
capacidad disponible. No se recupera la lista descartada de 19 personas ni
se modifican las métricas existentes del resumen. Sin push ni cambios en main.

Validación ROC: 11 pruebas backend y 2 de navegador aprobadas (CSP, filtros y
diseño móvil), Ruff y comprobación Django/migraciones aprobados. Se verificaron
las capturas de escritorio y móvil. La base SQLite se conserva local, sin Git.


### 19/11/2026 — Capacidad mensual ROC confirmada por Héctor

Héctor comparte la tabla mensual de recursos, días laborables, jornada y
capacidad de 2026. Se guardan sus 12 meses en RocMonthlyCapacity (portal 0005),
sin inferir personas ni descontar festivos adicionales. Todos los importes de
2026 coinciden con días × recursos × 8; total anual 32,208 h. Noviembre:
15 recursos × 21 días × 8 = 2,520 h; consumo Clockify al 19/11 de 2,101.3225 h;
saldo mensual 418.6775 h. Se compara el mes completo contra consumo parcial,
sin prorratear y sin interpretarlo como eficiencia.

Operativa ROC y su detalle comparten monthly_summary: capacidad y horas reales
de la base ROC persistida, incluido interno/sin clasificar. La tabla por servicio
pasa a usar los reales de esa misma base; asignación continúa como referencia de
Diana y comprometidas como hoja Servicios. Los meses sin importación dejan
consumo/saldo pendientes, no cero. Filtros por persona/servicio no reciben la
capacidad global del equipo. No se modifican financiera, EVA1 ni KPI DM.

El bloque 2025 compartido queda fuera del alcance de la base 2026 y tiene
inconsistencias si se aplica esa fórmula (enero: 1,472 frente a 23×10×8=1,840).
No se corrige ni se importa silenciosamente.

Validación: 16 backend y 3 navegador en sus respectivas corridas; Ruff,
comprobación Django y migraciones sin pendientes. Se verifica captura visual
con la capacidad y el saldo. Cambios locales en codex/hector, sin push/main.


19/11/2026 — Aclaración de la captura de capacidad: el bloque 2025 es el
acumulado anual de 21,564 h; la nueva captura confirma los doce valores
mensuales de 2026 ya cargados. No interpretar el bloque anual 2025 como mes.

### 19/11/2026 — Presentación de Capacidad ROC

Por petición de Héctor se mejora toda la vista de Capacidad ROC conservando
consultas, filtros, permisos y cálculos. Encabezado compacto, corte destacado,
tarjetas en tonos pastel y números agrupados; tablas con encabezados fijos,
listado de personas con altura limitada y detalle paginado con scroll interno.
Las descripciones largas se despliegan por fila. Diseño adaptable y foco visible.
Validación: 16 backend y 3 navegador, incluyendo 61 registros y comprobaciones
sin desborde/CSP; capturas verificadas en escritorio y móvil. Sin push/main.


### 19/11/2026 — Bloque Capacidad ROC en Operativa

Se sustituye Capacidad del equipo por Capacidad ROC cuando Servicio=ROC,
con la misma estructura visual: saldo, barra de uso, facturables/reales y
panel de detalle. Fuente exclusiva: capacidad mensual confirmada y registros
ROC persistidos. Incluye comida/interno, como la base ROC, sin adoptar la
exclusión de comida ni las bandas de la capacidad general.

Selector mensual con apiGet y endpoint existente bloque=capacidad&equipo=ROC,
protegido por capacidad y alcance completo. Cachés frontend separadas por equipo
y mes; el resto de servicios conserva el bloque general. El único botón
Ver capacidad ROC queda en este panel; se retira el duplicado de Asignación.
Sin cambios de fórmulas, estilos en línea ni consultas externas al navegar.


### 19/11/2026 — Detalle ROC con estructura de capacidad instalada

Héctor solicita aplicar también al detalle ROC la vista de capacidad del equipo.
Se adopta encabezado con icono, controles y matriz diaria por recurso/proyecto,
cliente, servicio y tipo de hora. Suma exacta de segundos de la misma base,
25 filas por página y recurso/encabezados fijos al desplazar la tabla. No se
inventan rol/banda ni capacidades individuales. Resúmenes secundarios plegables;
CSV, registros originales, filtros y permisos conservados. Se corrige selección
visual de Sin clasificar para que Todos los servicios coincida con la consulta.

Validación: 18 backend y 3 navegador en corridas respectivas, Ruff aprobado;
capturas revisadas en escritorio y móvil. Sin push/main.


### 19/11/2026 — Resumen ROC independiente de la disponibilidad de EVA 4

La condición temprana report.available reemplazaba todas las tarjetas por
«EVA 4 pendiente de consulta», incluso con capacidad y Clockify persistidos.
Se retira esa dependencia: cuatro tarjetas y comparación por servicio permanecen;
solo procesos, clientes y renovaciones indican EVA 4 pendiente, sin mostrar
ceros ficticios. El serializador resuelve el mes actual cuando no llegó el mes
de EVA 4, con permisos intactos. Una base transitoria sin EVA 4 conserva el reporte
visible del mismo mes y acceso. No se ocultan fallos de fuente ni se recalculan KPI.

Regresiones backend y navegador para EVA 4 no disponible con datos ROC guardados.


### 19/11/2026 — Selección exclusiva de facturabilidad ROC

ROC se ofrece explícitamente en Facturabilidad, como ya se ofrecía en Por
especialidad, desmarcado por defecto. El módulo role-picker desmarca las demás
áreas al elegir ROC y desmarca ROC al elegir otra. El servidor aplica selección
exclusiva ante parámetros mezclados. Registrado en importmap y cache bust de
ambas entradas. Los cálculos y cierres publicados no se modifican.

Conciliación local de noviembre: ambas pantallas coinciden en capacidad 2,240 h,
fijo 64 h, variable 1,130.093333 h y saldo 1,045.906667 h; global 53.31 %.
No equivale al grupo Clockify/Capacidad ROC con 15 recursos × 21 días × 8:
estas pantallas usan rol ROC de Bandas/rol, 14 recursos × 160 h. Diego figura
como DEV y octavio.ibarra como QA; Diana figura como ROC con cero horas.
Detalle en conciliacion-facturabilidad-roc-2026-11.md. No se cambian asignaciones
ni calendarios para forzar coincidencia con la base nueva.

Validación: 14 backend y 22 navegador en sus respectivas corridas. Ruff,
comprobación Django y sintaxis JS aprobados. Sin push/main.


### 19/11/2026 — Facturabilidad ROC unificada con su capacidad confirmada

Héctor autoriza explícitamente sustituir la base por rol de Bandas/rol para la
selección exclusiva ROC. Ambas pantallas (general y especialidad) usan ahora
RocClockifyEntry, solo billable=True, y RocMonthlyCapacity. AER fijo, resto
variable, sin descartar billables sin clasificación. FTE usa días/jornada del
calendario confirmado. Se mantienen cierres y fórmulas del resto de áreas.
Sin fuentes externas al consultar ROC; meses no importados indican pendiente.

Noviembre al 19/11: capacidad 2,520 h, 15 recursos, facturables 1,810.261944 h,
fijo 144.166667 h, variable 1,666.095278 h, saldo facturable 709.738056 h;
global 71.84 %. No confundir este saldo con capacidad menos todas las horas
registradas (418.6775 h). Las dos pantallas comparten el mismo MonthFacturability.
La conciliación anterior de 53.31 % documenta la base sustituida, no la vigente.


### 19/11/2026 — Comida excluida de Capacidad ROC

Héctor indica excluir Comida del consumo de capacidad. Se reutiliza el ID
FOOD_PROJECT_ID de clockify_capacity en capacity_entries(): resumen, detalle,
matriz, servicios y CSV de capacidad ROC comparten la exclusión. Se conserva
cada registro original en la base. No hay Comida con Billable=true en la
importación, por lo que Facturabilidad ROC permanece en 71.84 % en noviembre.

Al 19/11: 105 h de Comida excluidas; consumo 1,996.3225 h; capacidad confirmada
2,520 h; saldo 523.6775 h. 3,620 registros computables de noviembre.

Revisión del bloque general: legacy_capacity usa build_team_capacity, excluye
Comida por ID, fines de semana y festivos (include_nonworking_days=False), y
restringe la población por plantilla/rol. Las marcas «No Afecta Capacidad» de
conceptos no eliminan por sí solas esas horas del total registrado. Para ROC
se conserva el grupo de Clockify y el calendario aprobado de Héctor; no se
aplica sin confirmación el filtro adicional de días no laborables.
Validación: 22 pruebas backend aprobadas, incluida conservación de originales
y coherencia de resumen/detalle/matriz/CSV sin Comida.


### 19/11/2026 — Desglose ROC al pulsar una persona

Nombres enlazados en Horas por persona, matriz diaria y registros. Abren la
misma consulta limitada por ID de Clockify, conservando mes/servicio, limpiando
paginaciones y desplegando los registros originales de esa persona. Encabezado
Desglose de [persona] y regreso al equipo que conserva mes/servicio. CSV y
matriz respetan el filtro; capacidad global no se asigna a una persona. Sin
cambios de cálculos, exclusiones ni permisos. Validación: 12 backend y una
regresión de navegador para clic, aislamiento de registros y regreso.


### 19/11/2026 — Controles y pestañas del detalle ROC

A petición de Héctor se completa la estructura del detalle ROC con pestañas
Matriz diaria, Por recurso y Registros. Filtros compartidos por mes, persona,
servicio, búsqueda en persona/proyecto/cliente/actividad/tarea y tipo de hora;
25/50/100 filas y orden de registros por fecha/persona/proyecto/horas. CSV de
matriz y de registros respetan los mismos filtros. Navegar entre pestañas
conserva la consulta, el clic en persona abre sus registros y Limpiar conserva
el mes. No se inventan bandas/roles ni se habilita una jornada que altere la
capacidad mensual confirmada. Sin cambio de cálculos, permisos ni exclusiones.
Validación: seis pruebas de navegador (pestañas, filtros, persona, móvil) y
pruebas backend focalizadas, incluidas exportaciones y conservación de datos.


### 19/11/2026 — ROC reutiliza los componentes reales de Capacidad instalada

Tras la corrección visual de Héctor, se sustituye el diseño aproximado por
el mismo scaffold, CSS y renderizadores capacity_daily: cinco KPI, barra de
controles con mes/jornada/búsqueda/rol/banda, pestañas Matriz por proyecto y
Capacidad por recurso, columnas completas, tarjetas, CSV y detalle al pulsar
el recurso. La jornada ROC se muestra bloqueada al calendario confirmado.

Nuevo endpoint protegido screens/capacidad/roc adapta únicamente los registros
ROC sin Comida al contrato compartido. Rol/banda se leen del snapshot local de
Bandas/rol como metadatos, sin descartar miembros del grupo. Sin Google al
consultar. DM/nombre del inventario persistido; sin correspondencia se declara
sin confirmar. Conceptos usan las mismas etiquetas, sin cambiar el cómputo.
Capacidad y recursos de los KPI mantienen la tabla mensual confirmada, aunque
haya menos personas con registros. La base individual de tarjetas se presenta
como referencia del mes completo, no como reconstrucción histórica de altas.
Los CSV de registros respetan búsqueda, rol y banda. El resto de Capacidad
instalada conserva su comportamiento mediante opciones exclusivas de ROC.

Validación: 22 backend y seis navegador en corridas respectivas, con captura
revisada de matriz y tarjetas, controles, filtros y detalle. Ruff aprobado.
Sin push ni cambios en main.


### 20/11/2026 — Actualización de la base local a petición de Héctor

Ejecutados sync_datastore pasos hojas/azure/clockify/catalogos/eva para noviembre,
sync_roc_clockify --hasta 2026-11-20, lecturas y warm_cache --portal-only --refresh.
14 hojas activas guardadas; Clockify_Vinculos no existe y se reporta sin crearla.
Azure: 453 proyectos, 115,494 work items y 2,515 iteraciones. Clockify noviembre:
7,775 registros. Catálogo Clockify: 947 proyectos; paneles Azure actualizados.
EVA publicado con corte 20/11: 691 bloques, sin fallos de iteración ni métricas;
los bloques pendientes de horas/evidencia se mantienen como pendientes.

ROC: 76,845 registros de 2026, 3,776 de noviembre, con registros del 20/11.
Sin Comida: noviembre 2,013.812778 h registradas, 1,827.752222 h facturables,
capacidad 2,520 h, saldo 506.187222 h, facturabilidad 72.53 %.
Financiera preparada 20/11 08:27 hora México; conserva cinco IDs sin coincidencia
única (RAAS.ROC.001, ROC.FECM.001, ROC.MIT.002, TBD, Viáticos) y SAC.000 sin banda
/tarifa. El chequeo global de antigüedad sigue avisando por referencias manuales
históricas y copias auxiliares; no se alteran sus fechas para ocultar el aviso.
Se verifican fechas reales de hojas activas/Azure/Clockify/EVA/ROC/Financiera.
Base SQLite local en codex/hector; sin copiar a main, commits ni push.


### 20/11/2026 — Total en el desglose por persona

Se añade el total mensual ya calculado de la persona encima de la tabla de
proyectos del componente compartido de Capacidad instalada y ROC. Conserva
exclusiones y alcance del detalle; no aplica los filtros del listado al total
personal. Etiqueta con el mes y formato de horas. Actualizadas versiones de
módulos y CSS para evitar mostrar la vista anterior por caché.


### 20/11/2026 — Horas completas en el resumen de Operativa

Budget, Burn y ETC muestran horas completas con separador de miles y dos
decimales, igual que el ETC de renovaciones. Se elimina la abreviación
automática desde 1,000 que mezclaba escalas sin indicarlo. Se conserva
ETC = Budget − Burn y los filtros existentes. Versionados los módulos para
renovar la caché del navegador. Validación: dos pruebas Node de renovaciones
y formato aprobadas. Sin commit ni push.

Héctor pidió después quitar los decimales: horas completas redondeadas a
enteros, sin modificar los valores usados en cálculos. Dos pruebas Node
aprobadas y módulos versionados para renovar caché.


### 20/11/2026 — Desglose de facturabilidad ROC

Se habilita Consultar personas y proyectos en el filtro ROC. El mismo modal
consulta exclusivamente RocClockifyEntry y separa Billable de no facturable,
con totales por persona y proyecto conciliables con month_metric. No inventa
capacidad individual ni habilita correcciones del GSE sobre la base ROC.
Se retira el acceso Solo ROC agregado al interpretar mal la petición.
Validación: tres pruebas backend de selección/conciliación/desglose, Ruff
y sintaxis JavaScript aprobados.


### 20/11/2026 — Inclusión confirmada de Jhoan Ahumada en ROC

Héctor confirmó agregar a Jhoan Ahumada Rivera (Clockify
61d6133aa445be6d7176f601), ausente del reporte remoto del grupo ROC.
Se incorporan sus 3,146 registros locales de 2026 hasta el corte vigente,
con procedencia ClockifyTimeEntry e inclusión confirmada en raw; deduplicados
por entry_id. La importación futura incorpora este ID desde la base general
sin inventar membresía remota. Se conserva el rechazo de reportes ROC vacíos.
No cambia la capacidad mensual confirmada. Se conserva Comida en bruto y
se excluye del consumo como antes. Octubre suma 222 h sin Comida y pasa
a 3,448.962778 h registradas, 3,290.183889 facturables, 15 con registros.
Base de octubre 2,640 h y saldo -808.962778 h. Se incrementa DataRevision.
Respaldo de metadatos previo en tmp/backups/jhoan_roc_20261120.json.
Validación: 18 pruebas backend y Ruff aprobados. Sin commit ni push.


### 20/11/2026 — Suspendidos por DM y facturabilidad al día en Operativa

A petición de Héctor tras revisión de Gerardo, las tarjetas DM muestran
Suspendidos (manager.paused) en lugar de Próximos a renovar/No aplica.
La serie de Facturabilidad global en Operativa calcula el mes en curso hasta
hoy, usando días hábiles y festivos del mismo calendario de Capacidad instalada.
Numerador: facturables reales del mismo rango; no se proyectan horas.
Meses anteriores mantienen mes completo. No cambia el servicio de capacidad
del rango seleccionado del Resumen ejecutivo ni cierres publicados.
Etiqueta al día y tooltip explican el denominador transcurrido; caché versionada.
Validación: 39 backend de rango/API, cinco Node de gráfica y Ruff aprobados.
Corte real 20/11: base transcurrida 4,368 h, facturables 3,419.33 h, 78.28 %.
Sin commit ni push.


### 20/11/2026 — Serie ROC exclusiva y restauración de cierres generales

El filtro de servicio ROC en Operativa solicita equipo=ROC para la gráfica;
precarga y caché quedan aisladas de la serie general. Usa month_metric de ROC
y su capacidad mensual confirmada, conciliada con la pantalla de Facturabilidad
ROC. Los enlaces General/Especialidad llevan roles=1&rol=ROC y se ocultan
los accesos que todavía no tienen detalle ROC equivalente. Títulos identifican ROC.
La serie general recupera los cierres publicados de meses anteriores, sin
recalcularlos desde Bandas/rol actual. Enero–septiembre se conservan con
su precisión y octubre revisión 2 conserva 92.2%. Noviembre general sigue
al día (78.28% al 20/11). ROC noviembre da 78.01% sobre capacidad mensual
confirmada; el tooltip y etiqueta distinguen ese alcance. Sin alterar cierres.
Validación: 32 backend, cinco Node de gráfica, sintaxis JS y Ruff; revisión
del resultado real general/ROC y preparación de ambos cortes de caché.
Sin commit ni push.


### 22/11/2026 — Resumen ROC orientado a capacidad, compromiso y consumo

A petición de Héctor se reorganiza el resumen con cinco tarjetas: capacidad
mensual disponible del plan, horas comprometidas (Servicios Panel Scrum),
horas consumidas (base ROC sin Comida), saldo y utilización. Se añade selector
de mes, comparativa por servicio comprometidas/reales/diferencia/diferencia %,
FTE requeridos por compromiso usando días del mes × jornada y FTE del plan.
La tendencia muestra capacidad/compromiso/consumo con trazos diferenciados,
valores accesibles y tabla mensual. Procesos/clientes/renovaciones quedan en
un contexto EVA 4 desplegable. No se incorpora su soporte al consumo Clockify.
Las horas internas/sin clasificar se conservan para conciliar el total.

No se reconstruye plantilla histórica ni se considera definitiva: sigue
pendiente validar altas y bajas. Valores de Servicios inválidos se señalan
como compromiso parcial; no se denomina eficiencia a la diferencia positiva.
Para mes parcial, plan/capacidad son mensuales y consumo real hasta el corte,
con advertencia visible. No se fabrican estimaciones contractuales diarias.
Con filtro de cuenta o acceso limitado no se expone el resumen del equipo.

Cotejo real noviembre (corte Clockify 20/11): capacidad 2,520 h,
comprometidas 2,749.5 h con 23 valores por revisar, consumo 2,155.812778 h,
saldo 364.187222 h, utilización 85.548126%, FTE requeridos provisionales
16.366071 frente a 15 del plan. Servicios reconcilian exactamente el consumo.

Validación: 35 backend (resumen/capacidad/API) aprobados; dos pruebas de
navegador ROC y una adicional de resumen, cambio de mes y móvil aprobadas.
Capturas de tarjetas, comparación/gráfica y móvil inspeccionadas. Ruff y
sintaxis JS aprobados. Sin commit, push, main ni actualización de fuentes.


### 22/11/2026 — Primera tarjeta ROC: Proyectos actuales

Héctor pidió sustituir la primera tarjeta por Proyectos actuales. Usa el
conteo vigente de activos en EVA 4, sin fijar 123 en código ni añadir unidad
de horas. Si EVA 4 no está disponible se mantiene Pendiente, no cero.
Se conserva capacidad del plan en la gráfica/detalle y no cambian cálculos.
Se retira también la tarjeta Horas comprometidas por petición anterior;
resumen queda con cuatro tarjetas. Módulos versionados.


### 22/11/2026 — Limpieza de Facturabilidad y selector de áreas

A petición de Héctor se retira Personas excluidas de la pantalla general y
los accesos Facturabilidad por área de las pestañas, KPIs DM y Operativa;
se conserva el endpoint y la pantalla para enlaces existentes. No cambian
cálculos ni exclusiones reales. Selector compartido en General, Especialidad
y Recurso: barra de controles, panel superpuesto, áreas en dos columnas,
ROC separado, selección exclusiva, indicador de selección, Aplicar y Solo
operativas. Cierra con Escape/clic fuera; no desplaza los indicadores al abrir.
Consultar personas y proyectos queda alineado en la barra general.
CSS/módulos versionados; sin estilos ni scripts en línea.
Validación: cuatro pruebas de navegador de filtros/periodos/pestañas y selector
exclusivo, incluyendo móvil/CSP/sin desborde. Panel completo de escritorio y
móvil inspeccionado; manage.py check y sintaxis JS aprobados.
Sin commit, push ni cambios en main.


### 22/11/2026 — Renovaciones prioritarias en resumen ROC

Héctor pidió quitar la tendencia mensual, hacer Por renovar la segunda
tarjeta y subir su detalle. Se retira la gráfica; tarjeta con el conteo
EVA 4 y tabla visible al inicio del detalle, sin duplicarla en el contexto
desplegable. Muestra todos los contratos del alcance, ordenados por días
restantes, con cliente/proyecto/responsables/país/fin/plazo. Conserva vencidos
y ventana de 90 días de EVA 4. Capacidad real queda tercera y utilización
cuarta. Se quitaron además el aviso de conciliación y texto del corte y se
movió el selector de mes al encabezado, según peticiones previas.
Prueba de navegador de resumen, meses y móvil aprobada; sintaxis JS válida.
Sin cambios de cálculo, commits ni push.


### 22/11/2026 — Soporte y renovaciones reemplazan comparativa de compromiso

Héctor pidió sustituir la tabla Compromiso y consumo por las dos tablas
de EVA 4: Consumo de soporte por servicio y Próximas renovaciones. Se muestran
visibles en dos columnas (una en móvil), sin duplicar renovaciones ni contexto
desplegable. Se retiran notas y FTE dependientes de las horas comprometidas
de esa sección. Las cuatro tarjetas y selector mensual se conservan.
No cambian datos ni fórmulas. Tres pruebas de navegador ROC aprobadas juntas,
con calendario de fixture explícito, cambio de mes y móvil sin desborde.
Captura revisada; sintaxis JS válida. Sin commit ni push.


### 22/11/2026 — Orden y presentación de servicios/renovaciones ROC

Por petición de Héctor, renovaciones queda a la izquierda y soporte a la
derecha; en móvil se apilan en ese orden. Paneles con encabezados alineados,
iconos pastel, contador, cliente bajo ID de renovación y plazos en tonos
semánticos (vencido, ≤30 días y resto). No cambia la ventana de 90 días
ni los conteos. FTE solo recomendado debajo del resumen como equivalentes
de consumo frente al plan, sin reponer requeridos sobre compromisos no
validados. Prueba navegador de resumen/meses/móvil aprobada, captura revisada
y sintaxis JS válida. Sin commit ni push.


### 22/11/2026 — FTE junto a las tarjetas del resumen ROC

Héctor pidió añadir FTE del plan y FTE consumidos al mismo grupo de tarjetas.
FTE consumidos = horas reales sin Comida / (días del mes × jornada). Usa
el calendario confirmado del mes, no 168 fijo, ni número de personas con
registros. Faltantes siguen Pendiente. Seis tarjetas con diseño adaptable;
mes seleccionado recalcula capacidad real/utilización/FTE equivalentes.
Tres pruebas backend y tres de navegador ROC aprobadas; captura revisada.
Sin commit ni push.


### 23/11/2026 — Actualización de fuentes y preparación del dashboard

Por petición de Héctor: sync_datastore hojas/azure/clockify/catalogos/eva,
reintento Clockify/catálogos, sync_roc_clockify --hasta 2026-11-23,
sync_datastore lecturas y warm_cache --portal-only --refresh. El intento
inicial sin red dejó un candado Clockify del PID 1744; se comprobó que el
proceso ya no existía, se marcó solo esa corrida como fallida y se liberó
ese candado antes del reintento. No se omitió la actualización de horas.

14 hojas guardadas 23/11 09:02 México; Clockify_Vinculos ausente se omite.
Azure: 454 proyectos, 115,494 work items, 2,520 iteraciones. EVA publicado
23/11: 454 proyectos, 692 bloques, cero fallos de iteraciones, dos fallos de
métricas Azure tras 503, 226 bloques pendientes de horas y 203 pendientes
Azure conservados. Consultas de paneles renovadas (mantienen su límite 750).
Clockify general noviembre: 8,727 registros sincronizados a las 09:21.
ROC anual: 80,394 registros, incluidos Jhoan y 4,244 de noviembre; última
fecha registrada 23/11. Sin Comida noviembre: 2,469.9 h consumidas,
2,260.266944 h facturables, base 2,520 h, saldo 50.1 h, 16 con registros.
La cantidad con registros no sustituye los 15 recursos del plan mensual.

Lecturas y cachés de Operativa, Ejecutiva, Comercial, Financiera, KPI y
pantallas secundarias renovados. Financiera 09:30 mantiene siete avisos:
AEC.003, RAAS.ROC.001, ROC.FECM.001, ROC.MIT.002, TBD y Viáticos sin
coincidencia única; SAC.000 sin banda/tarifa. No se inventan equivalencias.
Verificados timestamps, último día de horas, métricas y ausencia de candados.

Durante la actualización Héctor consultó IDs vacíos: Octavio, Héctor Israel,
Ulises Reyes y Rodolfo Hernández coinciden por nombre con Clockify; el ID
es prioritario cuando consta en ambas fuentes. No se escribió en Sheets.
Base local en la rama de trabajo; sin copia a main, commits ni push.

### 23/11/2026 — Plantilla operativa y corte solicitado del viernes 20

Héctor corrigió la referencia de 90 a 40 personas y pidió conservar roles y
restricciones. Noviembre deja de usar la lista manual de nombres; conserva
DEV, QA, BA, ARQ y SM, bandas elegibles y exclusiones vigentes. La hoja actual
produce 42 personas con capacidad y horas, no 40; no se fuerza el conteo.
Listado verificable: outputs/plantilla-operativa-corte-2026-11-20.csv.
Ulises inicia el 16/11: 80 h de capacidad del mes y 32 h hasta el corte,
descontando el festivo del 16. Jasiel y Rodolfo se incluyen por su banda.
Octavio actualmente es ROC y no pertenece a esta población operativa.

OPERATIONS_CAPACITY_CUTOFF en la configuración local fija noviembre al
20/11/2026 23:00 México. Se filtran los reportes y se recortan registros que
cruzan esa hora, sin borrar datos posteriores ni alterar cierres históricos.
Capacidad mensual: 6,640 h; consumo al corte: 4,884.33 h, de ellas 4,172.92
facturables. Denominador transcurrido de facturabilidad: 4,624 h (90.24%).
La tarjeta de capacidad mensual conserva el mes completo; facturabilidad usa
los días transcurridos hasta el corte y respeta el alta de Ulises.
Cachés de capacidad y serie de facturabilidad renovadas. Validación focalizada:
54 pruebas de corte/capacidad/API, 8 de plantilla/cierres y 6 de gráfica JS
aprobadas; Ruff de los servicios modificados sin errores. No es una corrida
completa del repositorio. Sin cambios en Sheets, commits ni push.

### 23/11/2026 — Conciliación final de las 40 personas operativas

Héctor confirmó Rodolfo como PM en la hoja y Jhoan Ahumada Rivera como ROC
desde el 16/10. Se releyeron 14 hojas: ambos quedan fuera de Operativa en
noviembre. Se retiró la imposición permanente DEV de Jhoan; en octubre su
capacidad operativa termina el 15/10, junto con sus horas en las vistas de
capacidad, sin reescribir los porcentajes históricos publicados.
Resultado actualizado: 40 personas, capacidad mensual 6,320 h, consumo al
20/11 23:00 de 4,621.08 h, de ellas 3,911.17 facturables; denominador de
facturabilidad al corte 4,400 h y 88.89%. CSV y cachés regenerados.
38 pruebas focalizadas aprobadas y prueba adicional de transición de rol
aprobada. Sin escritura en Sheets, commits ni push.

### 23/11/2026 — Budget, Burn y ETC abreviados en las tarjetas

Por petición de Héctor, las tres tarjetas de Operativa muestran horas / 1,000
con dos decimales y coma decimal, siempre con la misma escala: 57,764 h →
57,76 h; 1,506 h → 1,51 h. Los valores completos siguen en título y etiqueta
accesible. No cambia ningún cálculo, dato ni formato de las tablas.
Verificados los cuatro ejemplos, sintaxis JS y dos pruebas del modelo.

### 23/11/2026 — CrossMargen como tarifa prioritaria de Finanzas

Héctor confirmó CrossMargen del Panel Scrum como costos por hora USD de 2026.
Se aplica a cada registro según su mes, conservando toda la precisión de la
tarifa. Si falta el mes se utiliza la última tarifa válida registrada de la
misma persona; únicamente una persona ausente de CrossMargen usa el costing
rate por banda vigente con la resolución existente. No se utilizan ya las
cuatro tarifas personales fijas para sustituir esa regla. Una persona incluida
sin tarifa válida queda pendiente, no se suple con banda. Otros años no usan
las tarifas de 2026. Los rangos de fechas seleccionados se conservan.

Hoja añadida a la sincronización local: 99 personas, meses 1–9; Luis Daniel
Corral figura sin tarifa válida. Auditoría por entrada conserva la tarifa
aplicada; el agregado por persona muestra promedio ponderado cuando hay
varios meses. Costos y corte financiero cambian de versión de caché para no
reutilizar importes anteriores. 44 pruebas focalizadas aprobadas y Ruff sin
errores. Se sincronizaron 15 hojas y se inició recálculo financiero.
Sin escritura en Google Sheets, commits ni push.

La validación ampliada de contratos/rendimiento no quedó verde: 7 aprobadas
y 4 fallidas (contrato congelado de costos y tres pruebas de rendimiento que
acceden a base sin fixture django_db). No se regeneró el contrato ni se
modificaron esas pruebas para ocultar diferencias; no se afirma suite completa.

Recálculo final terminado 23/11/2026 16:31 México, costo disponible
738,390.28 USD. El corte conserva 14 avisos de consulta/tarifa (no completo):
seis IDs sin coincidencia y ocho proyectos con tarifa pendiente. Personas sin
tarifa en esos proyectos: Jose Patricio Ochoa Garza, Rodolfo Hernandez Figueroa
y octavio.ibarra. No se restituyen tarifas personales fijas ni se inventan
equivalencias para completar el margen. Luis Daniel Corral figura sin tarifa
válida en CrossMargen, aunque no aparece en esos proyectos pendientes.

### 23/11/2026 — Revisión de Gerardo: pestañas de Operativa

Solicitud de Héctor: aplicar solo Operativa y enumerar lo restante de la
transcripción «Revisión cambios Dashboard_Management» del 23/11, sin ejecutar
indicaciones ajenas al alcance (publicación, correos o dashboards de proyecto).

Aplicado:
- Limpieza de subtítulos redundantes, TP, nombres largos de DM y decimales
  de horas; valores y filtros originales conservados. FTE conserva precisión
  funcional, y Budget/Burn/ETC abreviados mantienen la regla ya aprobada.
- EVA 1 del resumen sustituye avance en horas por work items pendientes de
  etapas en rojo (StageCount.alert), con desglose de proyectos y desviación
  promedio por servicio. Azure faltante queda desconocido, no cero.
- EVA 3 del resumen muestra Proyectos y Por renovar, con lista desplegable
  de la misma población de la tarjeta. En su pantalla: Proyectos, FTE AER,
  FTE T&M y Por renovar. Se retiran Sobrecosto/En costo de las tarjetas,
  sin cambiar las fórmulas persistidas o los KPI DM.
- KPIs DM junto a EVA; Facturabilidad conserva una sola entrada desde
  Operativa. Dentro se navega por General/Rol/Recurso. Se renombra
  «especialidad» a «rol», se quitan minigráficas decorativas y la gráfica
  mensual duplicada del detalle. Meta/comparación quedan debajo del mes.
- Noviembre en adelante reutiliza la misma plantilla y registros de capacidad
  instalada para las cinco áreas operativas: Billable, días hábiles, exclusión
  Comida, altas y corte. ROC y cierres enero–octubre permanecen independientes.
  Capacidad del equipo e instalada muestran base transcurrida al mismo corte.
- Detalle de horas clasifica no facturables en Administrativas, Continuous
  improvement, Vacaciones, Preventa, Interno sin asignación y Otros. Consulta
  por recurso, enlaces al desglose y nombres proyecto/ID sin repetición.
- Recurso respeta mes/trimestre, añade últimos tres meses conservando filtros,
  orden ascendente por facturabilidad. Meses con BAJA explícita quedan en
  blanco y una baja del corte no conserva promedio actual. Histórico anterior
  se conserva, sin inferir bajas de ausencia de registros.

Verificación real al corte autorizado 20/11 23:00: ambas facturabilidades
88.89%, capacidad 4,400 h, facturables 3,911.17 h, consumo 4,621.08 h.
Hay 40 personas. Se releyeron 15 hojas. Alberto Perez Diaz sigue con banda
«BAJA» en noviembre: se solicitó fecha y banda de reingreso, no se inventaron.
La revisión automática rechazó vaciar OPERATIONS_CAPACITY_CUTOFF para pasar
al día actual: considera necesaria confirmación explícita que revoque el corte
anterior. Se preguntó a Héctor y se conservó el corte mientras responde.

Validación: 80 pruebas backend focalizadas, 8 JS y 6 de navegador aprobadas;
escritorio 1450 px/móvil 390 px, teclado, tablas, sin desborde ni errores JS.
Capturas revisadas de Operativa/EVA 1/EVA 3. Ruff de archivos propios limpio.
El desglose por persona muestra Total/Facturables/No facturables y se probó
en móvil con apertura directa por enlace y deduplicación de nombre/ID.
No se afirma suite completa ni se regeneraron contratos. Precarga renovada;
el primer intento encontró bloqueo de red, seguido de reintento autorizado.
Sin commit, push ni despliegue.

Pendientes de la sesión:
1. Confirmar día actual frente al corte fijo y alta/banda de Alberto Pérez.
2. Definir y configurar alertas por correo a DMs: destinatarios, condiciones,
   frecuencia y prevención de duplicados; no se enviaron mensajes.
3. Completar y validar ROC con Diana; Gerardo lo dejó para después y no como
   condición para el resto. No equivale a autorización de despliegue.
4. Dashboard de proyecto/Ejecutiva: objetivo, estado y motivos de riesgo,
   avance por Discovery/Development/Deployment, integrantes y asignaciones,
   logros, necesidades, motivos de suspensión/no inicio; revisar con Jimena.
5. Planeación: intervalos de suspensión visibles (franja/diagonal o hitos),
   línea de fin estimado, demos y VoBos, consistencia con fechas reales Azure.
   Nunca deducir suspensión de meses sin horas; evidencia Azure explícita.
6. Esfuerzo/Recursos: Budget/Burn/ETC coherentes, estimado/consumido/saldo por
   recurso y actividad, diagnóstico sustentado por riesgos, alertar sin tarea,
   conservar participantes históricos y baja correcta sin marcar a Sofía por
   falta de asignación. Retirar lectura rápida obvia y vistas duplicadas.
7. Reubicar edición de datos/recursos del proyecto y contactos de cuenta en
   configuración. Evitar captura duplicada con Azure y pantallas vacías.
8. Validar costos y bandas históricas con Finanzas y sustituir dependencia de
   Sheets por datos/plataforma con vigencias, responsables y permisos; no es
   solamente ocultar la hoja. La transcripción requiere revisión con Jimena.

### 24/11/2026 — Actualización de datos al 23/11, 23:00 México

- Petición expresa de Héctor: actualizar la base a ayer a las 23:00. Se fija
  `OPERATIONS_CAPACITY_CUTOFF=2026-11-23T23:00:00-06:00`; sustituye el corte
  anterior del 20/11. No cambia fórmulas, permisos, cierres publicados ni ROC
  mensual confirmado. Sin commit, push, integración en main ni despliegue.
- Respaldo SQLite previo: `tmp/backups/db-before-cut-20261123-2300-20261124-082155.sqlite3`.
  Se descargó noviembre general acotando el reporte y cualquier duración que
  cruzara el instante: 9,177 registros. ROC enero–23/11: 80,557 registros,
  incluida la persona adicional confirmada mediante sus registros locales.
- Se renovaron 15 hojas, Azure (454 proyectos, 115,599 work items y 2,520
  iteraciones), catálogos y lecturas de paneles. La colisión inicial de SQLite
  se resolvió repitiendo las fuentes secuencialmente tras terminar Clockify.
  `Clockify_Vinculos` no existe en Sheets; no se inventó esa hoja.
- EVA extracción 28: 454 proyectos y 692 bloques, sin fallos de consulta de
  iteraciones o métricas Azure. Se conservan 226 bloques con horas pendientes
  y 200 con datos Azure pendientes de relación. La evidencia de Clockify de
  esta extracción se acotó también (4 registros posteriores retirados), usando
  el cálculo existente para actualizar sus snapshots. Fecha de observación
  real Azure/Sheets: 24/11; no se presenta como una foto histórica del 23/11.
- Comprobación real: Operativa y detalle de facturabilidad dan 87.58%,
  4,133.75 h facturables / 4,720 h de capacidad transcurrida, 40 personas.
  No hay registros generales ni ROC posteriores al corte; se comprueban
  inicios/duraciones, incluida la persona ROC copiada desde la base general.
- ROC noviembre: capacidad confirmada 2,520 h y 15 recursos; consumo sin
  Comida 2,551.28 h, 2,334.24 h facturables y 16 personas con registros.
  Se mantiene esa diferencia población/calendario para conciliar, sin cambiar
  el calendario confirmado a partir del número de personas que cargó horas.
- Scripts puntuales y logs bajo `tmp/*20261123*`; auditoría de comprobación
  `outputs/corte-datos-2026-11-23-2300.json`. No son una automatización nueva.
- `warm_cache --portal-only --refresh` terminó con código 0, pero su reporte
  conserva resultados parciales: inversión/consumo mensual de Brandon,
  seis IDs financieros sin coincidencia única (AEC.003, RAAS.ROC.001,
  ROC.FECM.001, ROC.MIT.002, TBD y Viáticos), nueve proyectos sin banda/tarifa
  y AEC.003_S1 en Operations de Ejecutiva. Invalidó resultados parciales y
  conservó fuentes; no se presenta como validación financiera completa.
  Comprobación final del corte y paridad repetida después del precalentamiento;
  sin locks activos. Solo se validan datos reales, no se corrió suite completa
  de pruebas porque esta petición no introdujo código de producto.

### 24/11/2026 — Un proyecto pendiente no oculta las inversiones de Ejecutiva

- Petición de Héctor ante AEC.003_S1 pendiente: conservar indicadores conocidos.
  Inversiones operativa/comercial suman las entradas únicas de los proyectos
  preparados, incluso si otro proyecto sigue pendiente; se exponen como
  parciales con `investment_partial`, asterisco y explicación en title.
  Sin proyectos preparados continúan pendientes, no se inventa cero.
  No se modifican fórmulas de capacidad, facturabilidad, ETC ni asignación CR.
- Catálogo local incorpora identidad ID/nombre exacta de reportes guardados,
  únicamente para el workspace configurado y con store habilitado. Prioridad
  del catálogo oficial; IDs con nombres ambiguos no se incorporan. Evita que
  un proyecto con horas quede invisible solo porque falta en la lista API.
- Consulta puntual AEC.003: API detalle responde 403; el reporte sí contiene
  dos entradas facturables (19 y 23/11, 0.5 h total). La población operativa
  actual tiene AEC.003_S1 del 24/11 al 24/11: esas entradas quedan fuera del
  rango; su consumo preparado válido en ese rango es cero. No se alteraron
  fechas ni se trasladaron horas. Requiere revisar rango fuente si es incorrecto.
- Snapshot ejecutivo v16 recompuesto: sin pending_ids, inversión operativa
  4,284.55 h y comercial 824.89 h, facturabilidad anual 85.98%, capacidad
  94,022 h y consumo 114,567.25 h. Noviembre conserva corte del 23/11 23:00.
- Validación focalizada: 43 pruebas backend y 6 frontend pasan; Ruff limpio.
  Corrida ampliada previa: 49 pasan y 3 de rentabilidad de cuentas fallan por
  acceso a BD sin fixture django_db en test_executive_merge (fuera del cambio);
  no se modificaron para ocultarlo. No es suite completa. Sin commit ni push.

### 24/11/2026 — Revertir cambios de la tarjeta Capacidad del equipo

- Héctor pidió retirar los cambios de esa tarjeta (captura con saldo -200 h).
  Se restaura presentación anterior: consumo actual, horas facturables y base
  del mes en el lateral; sin desglose nuevo de no facturables ni selector de
  recurso del diálogo; precisión anterior y subtítulo mensual restaurados.
- Solo esa tarjeta vuelve a la base mensual y saldo del resumen de equipo,
  retirando su sustitución por base transcurrida. Se mantiene el corte de las
  horas al 23/11 23:00, la plantilla vigente, datos importados, capacidad
  instalada y facturabilidad. No se revierten cambios de otras secciones.
- Se conserva progress nativo para cumplir CSP sin estilos inline. Caché de
  la tarjeta v12 y módulos versionados; dato actual renovado localmente.
- Verificación: 24 pruebas API Operativa y 6 frontend aprobadas.

### 24/11/2026 — Retirar accesos del encabezado EVA

- A petición de Héctor se quitan «Ver análisis EVA» y «KPIs de Delivery
  Managers» del encabezado EVA en Operativa. Se conservan enlaces propios
  de las tarjetas. Integrar KPIs dentro de EVA 1 queda como propuesta de
  presentación, sin implementar ni recalcular KPI persistidos.
- Expectativa E2E actualizada. La corrida focalizada no pudo iniciar Chromium
  porque el ejecutable Playwright no está instalado en el entorno actual;
  no se atribuye ese resultado a una regresión de la pantalla.

### 24/11/2026 — Pestañas EVA 1 / KPIs de Delivery Managers

- Héctor pidió dos vistas navegables debajo del encabezado de EVA 1, como
  Facturabilidad. Partial compartido `eva1_tabs.html` en EVA 1 y KPIs DM:
  mismos estilos `ds .tabs`, vista activa y `aria-current=page`, navegación
  por URLs existentes y conservación del corte explícito al cambiar de vista.
- Se retira del render KPI la antigua navegación de Facturabilidad para no
  duplicar barras. Cada pantalla conserva sus filtros, tablas, periodos y
  permisos. Sin recalcular KPIs guardados ni modificar reglas de negocio.
- Navegación completa EVA 1 → KPI → DM validada con Chromium en 1450 y 390,
  sin desborde horizontal (2 E2E aprobados). Se usó el navegador ya instalado
  fuera del sandbox con plugin puntual en tmp; no se instaló otro navegador.

### 24/11/2026 — Desgloses EVA sobre los indicadores

- Horas por proyecto del popup de inversión operativa/comercial se muestran
  redondeadas sin decimales; datos y sumas originales sin cambios.
- Se retiran «Ver desglose»/«Ver por renovar» como etiquetas separadas.
  Desviación promedio, Work items abiertos y Por renovar de EVA 3/4 abren
  tarjetas flotantes sobre el indicador con el patrón visual de inversiones.
  Conservan detalles y enlaces, foco de teclado, apertura táctil por foco,
  Escape para cerrar y ubicación móvil sin desborde. Sin cálculos nuevos.
- 2 E2E aprobados en 1450/390: hover, foco, Escape, ausencia de etiquetas
  anteriores y sin desborde/errores JS. Captura móvil revisada visualmente.

### 24/11/2026 — Detalle de proyectos presentes solo en Azure Summary

- Héctor pidió corregir el error de SBM.P.012_S1 al abrir su detalle. El
  orquestador consulta el bloque exacto del último inventario Summary
  publicado antes del respaldo MPB/Histórico cuando falta en Proyectos.
  Adapter `summary_project.py`: nombre, cliente, servicio, DM, presupuesto
  y fechas de iteraciones. IDs ambiguos/hermanos no se resuelven por similitud.
- LazyProjectEntries conserva su carga habitual; ante ClockifyProjectError
  usa el rango exacto de ese bloque con authoritative_range, si ambas fechas
  existen. Fechas ausentes siguen como error, sin fabricar horas cero.
  Proyectos/RAID ausentes en Sheets no impiden construir una ficha Azure;
  se conserva el contrato de errores para las fuentes antiguas. DM puede
  leerse de la ficha Azure cuando no hay histórico de hitos en Sheets.
- No se elimina MPB del sistema ni se cambian fórmulas, permisos, cierres
  o asignación de horas por nomenclatura. La pantalla conserva el resto de
  sus fuentes; no es una migración completa de todas las pestañas de proyecto.
- Comprobación real: load_project_dashboard sin error y API ejecutivo HTTP
  200 para SBM.P.012_S1, «Compensaciones intercompany», Brandon Sotelo.
  22 pruebas backend aprobadas, incluidas paridad anterior, ficha sin hojas,
  rango Azure, ausencia de fechas y bloqueo ambiguo. Ruff limpio. Sin push.

### 24/11/2026 — Horas facturables mensuales por recurso y registros

- A petición de Héctor, Facturabilidad por recurso incorpora dos vistas:
  Facturabilidad (%) existente y Horas facturables (`vista=horas`). La segunda
  muestra persona/rol, meses del periodo o ventana de tres meses y total;
  conserva población y filtros de roles. Menús por columna y total filtrado.
- Horas nuevas = registros persistidos Billable=True, excluyendo Comida y
  respetando fecha/hora de OPERATIONS_CAPACITY_CUTOFF. No cambia porcentajes
  ni sus reglas históricas (que pueden considerar otras horas antes de octubre).
  Mes sin ClockifyMonthSync es desconocido, no cero; total parcial lleva *.
- Clic en persona o celda mensual abre dialog con selector de mes, búsqueda,
  fecha/proyecto/tarea/descripción/etiquetas/horas, total filtrado y paginación
  de 50 registros. Escape/cierre devuelve foco; solicitudes se cancelan al
  cambiar de mes o cerrar. Texto por el(), lecturas por apiGet, sin inline CSS.
- Endpoint `screens/facturabilidad/recurso/registros/`: misma exigencia de
  view_operations y alcance total que las vistas de equipo; valida mes/persona
  y diferencia falta de sincronización de un mes disponible sin registros.
- Verificación: 27 backend focalizados y 3 E2E (1450/390, modal, meses,
  búsqueda, Escape, filtros anteriores). Ruff limpio; captura desktop/móvil
  revisada. Comprobación local real: página HTTP 200; Adolfo, noviembre,
  23 registros y 120 h. Sin actualizar datos, modificar cálculos ni push.

### 24/11/2026 — Capacidad del equipo: categorías y corte vigente

- Héctor pidió reemplazar los tres detalles laterales y los tres indicadores
  repetidos centrales por Proyectos, Administrativas, Continuous Improvement,
  Vacaciones, Internal Improvement, Internos y Sin Asignación. Se presentan
  siete celdas bajo el medidor, con nombres/horas de origen en title. Se conserva
  acceso a Capacidad instalada, sin lateral vacío. ROC conserva su vista.
- Agrupación de todas las horas ya consideradas, no solo no facturables;
  conceptos explícitos/nombres de Clockify separan ambos Improvement.
  Internos incluye NYB y otras actividades internas no clasificadas; Proyectos
  usa concepto de proyecto o nomenclatura de ID. No elimina consumo ni Comida
  cambia de criterio: sigue excluida como antes. Clasificación no modifica flags.
- Nueva petición revoca la restauración mensual anterior para el mes actual:
  legacy_capacity usa team_at_report_day solo en el mes actual. Meses anteriores
  conservan base mensual. Noviembre al corte configurado 23/11/2026 23:00:
  base 4,720 h (igual a facturabilidad), consumo 4,920.08 h, saldo -200.08 h.
  Las siete categorías suman ese consumo; no equivale al % de facturabilidad.
- Caché de tarjeta v13 y módulos versionados. 18 backend focalizados, 6 JS
  y 2 E2E escritorio/móvil aprobados; Ruff limpio. Capturas revisadas y
  comprobación real de base/paridad de suma. Sin actualización de fuentes/push.

### 24/11/2026 — Corrección de ubicación de categorías

- Aclaración de Héctor: la lista va a la izquierda; los indicadores centrales
  y los tres detalles de la derecha debían conservarse. Se trasladan las siete
  categorías a la columna Saldo de capacidad y se restauran ambos bloques.
  Se mantiene el corte del 23/11 23:00 y la capacidad transcurrida aprobada.
- Dos E2E escritorio/móvil aprobados, verificando ubicación en columna
  izquierda, tres detalles laterales visibles y ausencia de desbordes.

### 24/11/2026 — Aclaración final: categorías a la derecha

- Héctor corrigió «izquierda» por «derecha»: las siete categorías sustituyen
  Consumo actual, Horas facturables y Capacidad base en Detalle de horas.
  Se retiran de la izquierda; saldo e indicadores centrales se conservan.
  Corte y cálculos sin cambios.

### 24/11/2026 — Capacidad visible e Improvement unificado

- Se muestra Capacidad al corte debajo del saldo, retirando «horas disponibles»
  de ese lugar. Indicador central pasa a Horas no facturables con su valor real
  (consumo menos Billable), sin renombrar incorrectamente el saldo negativo.
- Continuous/Internal Improvement suman en una sola categoría Improvement;
  restantes categorías y suma total conservadas. Caché tarjeta v14 renovada.
- Caso real: capacidad 4,720 h, no facturables 786.33 h, Improvement 320 h.
  Dos pruebas backend y dos E2E escritorio/móvil pasan; Ruff limpio.

### 24/11/2026 — Capacidad instalada: revisión mensual por recurso

- Héctor pidió aplicar la revisión de Gera: entrada por Resumen mensual,
  selector explícito Recurso y proyectos/actividades del mes de esa persona.
  Tabla por recurso con capacidad, registradas, facturables, no facturables y
  saldo; al seleccionar nombre/recurso se muestra su distribución por proyecto,
  DM, concepto, horas y participación. ID/nombre iguales se muestran una vez.
- Matriz diaria y Capacidad por recurso se conservan como vistas secundarias;
  «Ver desglose diario» abre el detalle existente y permite regresar al resumen.
  Enlaces antiguos ?persona siguen abriendo el desglose como antes.
  Indicadores superiores conservan totales de equipo y cálculos originales.
- Selector Recurso filtra vistas y CSV local; Registros CSV traslada persona
  al servidor además de los filtros anteriores. La API de capacidad solo aplica
  team_at_report_day a respuestas ok, evitando 500 al reintentar fuente fallida.
- Sin cambios de fuente, horarios, roster, corte ni cálculos. No se añade la
  pestaña resumen a la vista ROC. Los módulos nuevos son relativos, datos por
  apiGet/el(), progreso nativo sin CSS inline en la vista nueva.
- Validación: 11 E2E de Capacidad instalada aprobados (filtros, CSV, jornadas,
  errores/reintento, paginación de matriz, resumen y desglose en 1450/390),
  4 JS y 3 backend de capacidad/permisos. Ruff limpio. Capturas revisadas en
  tmp/capacity-summary; sin afirmar suite completa ni hacer commit/push.

### 25/11/2026 — Switch porcentajes/horas y registros desde ambos modos

- Héctor pidió sustituir las dos pestañas por un switch: Porcentajes apagado,
  Horas encendido, con consulta del mismo periodo/filtros mediante URLs
  existentes. Control nativo checkbox role=switch, foco visible y teclado.
- Nombres de personas en porcentajes (también bajas) abren el mismo detalle
  propio de registros de Facturabilidad que horas, sin enlace a Capacidad.
  Se conserva mes, búsqueda, paginación y total del modal; json de meses
  compartido por ambos modos. No cambian API, permisos ni cálculos.
- Dos E2E 1450/390 aprobados: abrir persona desde porcentajes sin cambiar URL,
  switch con teclado y registro desde horas, cambio de mes, búsqueda, cierre
  y recuperación de foco. Ruff y diff-check de archivos del cambio limpios.

### 25/11/2026 — Presentación de Facturabilidad por recurso

- Encabezado con título y switch alineados, selector de plantilla compacto,
  contadores en chips e indicaciones de plantilla desplegables. Tabla con
  meses abreviados, números tabulares, ceros discretos y total destacado;
  botones de nombres/cifras sin subrayado permanente, foco y hover visibles.
- Sin cambios de datos, filtros ni cálculos. Dos E2E 1450/390 aprobados con
  capturas del modal y de la tabla, conservando switch/consulta de registros.


### 25/11/2026 — Desglose completo desde Facturabilidad por recurso

- El modal solicita completo=1 y muestra horas Billable y no Billable, sin
  Comida y hasta el corte vigente. La tabla mensual conserva la consulta y
  los cálculos anteriores de facturabilidad.
- Vista inicial por proyecto/día con columnas de Capacidad instalada:
  recurso, rol, banda, DM, ID/proyecto, inicio/fin, concepto, facturable,
  cargabilidad, capacidad disponible, total y días. Metadatos de la misma
  fuente de Capacidad; ausencia se muestra con guion, sin ocultar registros.
- Selector Registros originales conserva tareas, descripciones y etiquetas,
  añadiendo Billable. Total, facturables y no facturables visibles; búsqueda,
  mes, paginación y cierre con recuperación de foco conservados.
- Validación: cuatro pruebas backend y dos E2E 1450/390 aprobadas; Ruff limpio.
  Sin cambios de población, permisos o fórmulas; sin commit/push.


### 25/11/2026 — Semáforo en horas y desglose compacto

- Vista de horas conserva por mes el semáforo del porcentaje correspondiente
  (80% verde, 50–79% amarillo, menos de 50% rojo), también en total según
  promedio; no calcula porcentajes nuevos ni modifica importes.
- Modal por proyecto/día conserva recurso, rol, banda, ID proyecto,
  facturable, total y días. Se retiran DM, nombre de proyecto, inicio/fin,
  concepto, cargabilidad y capacidad disponible a petición de Héctor.


### 25/11/2026 — Limpieza del filtro de plantilla

- Retirados texto histórico junto al periodo y desplegable Sobre la plantilla.
- Barra de plantilla compacta: selector y contadores alineados, separación
  explícita entre cifra/etiqueta y distribución de tres columnas en móvil.
  Se mantiene aplicación automática al seleccionar y todos los filtros/cálculos.


### 25/11/2026 — Ejecutivo IXB/RaaS orientado a decisiones

- Reorganizado Ejecutivo: ficha, indicadores, Resumen/Requiere atención,
  riesgos y contadores RAID, presupuesto/consumo e inversiones, hitos.
- Se retiran del Ejecutivo distribución por área, carga por persona, horas
  por persona/rol y Gantt completo. Accesos a Planeación, Esfuerzo y RAID.
- Tarjeta financiera muestra diferencia respecto al 100% y conserva porcentaje
  consumido como contexto; valores y modelo originales intactos. Colores usan
  las condiciones existentes, sin nuevos umbrales de ritmo ni inferir cierre.
- Inversiones muestran sólo operativa/comercial en Ejecutivo. renderTasks
  conserva su detalle original para Esfuerzo mediante opción summaryOnly.
- Seis E2E aprobados (1450/390, fuentes fallidas/reintento, respuestas tardías,
  escape de texto y navegación) y dos JS de modelo/cálculos aprobados.
  Capturas revisadas en tmp/ixs-executive-refresh. No commit/push/despliegue.


### 25/11/2026 — Corrección visual de Ejecutivo IXB/RaaS

- Ficha superior convertida en línea compacta. Indicadores con jerarquía y
  medidas consistentes; Resumen y riesgos agrupados junto a atención sin
  estiramiento vertical. Quitado panel anidado de hitos y ajustados márgenes,
  tamaños de texto y presentación de presupuesto/inversiones.
- Reglas acotadas al contenedor de Ejecutivo y con especificidad frente al
  CSS legado; no afectan otras pestañas ni cálculos. Seis E2E aprobados antes
  de reforzar especificidad; revisión final escritorio/móvil a continuación.


### 25/11/2026 — Cuatro paneles consistentes en Ejecutivo

- Panorama contiene corte, cinco indicadores y leyenda desplegable. Se eliminan
  la línea de contexto y los textos externos a tarjetas.
- Seguimiento agrupa Resumen, Requiere atención, riesgos y contadores RAID en
  un solo panel con divisiones internas. Presupuesto une horas e inversiones.
- Hitos distribuye únicamente grupos con información; si no hay próximos, se
  muestra una nota dentro del panel sin reservar una columna vacía.
- Consolidado CSS exclusivo de Ejecutivo en lugar de acumular parches de
  distribución. Se conservan helpers compartidos por Esfuerzo y otras vistas.
- Verificación: lectura/error/reintento/seguridad/navegación y capturas móvil y
  escritorio; caso adicional con todas las fases completas y exceso financiero.
  Sin cambios a fuentes, fórmulas o reglas de estado.


### 25/11/2026 — Calendario vigente del detalle IXB/RaaS desde Azure

- Héctor establece Iterations de Azure como fuente de fechas actuales. El
  detalle resuelve Team Project y filtra exactamente S#/CR#, sin usar otro
  bloque si falta. Inicio=Discovery; fin=Deployment; etapa según calendario.
- Fecha de inicio/fin, tiempo transcurrido y alerta temporal usan ese calendario
  cuando Azure está configurado. Falta de fechas queda sin dato; no sustituye
  por fechas de un sprint distinto. Historial y plan anterior se conservan.
- Encabezado y tarjeta Fin de Deployment usan la misma fuente. Se retira la
  etiqueta Salida a PRD en esa tarjeta: fin de iteración no acredita producción.
  Tampoco se infiere cierre del proyecto por vencer una iteración.
- Fechas de iteraciones a medianoche UTC se conservan como días calendario,
  evitando restar un día al convertirlas a hora de México. Pruebas de bloques
  exactos, UTC, ausencia de fechas, prioridad del encabezado y fuentes previas.
- Avance por work items, presupuestos, horas y costos conservan sus fórmulas;
  el denominador temporal usa las fechas vigentes autorizadas.


### 25/11/2026 — Finalización consistente en Ejecutivo IXB/RaaS

- A petición de Héctor, el detalle reconoce cierre explícito del bloque exacto:
  Completed o marca END en la fila Deployment del histórico con fin pasado.
  Una fase con fecha fin sola no cierra; tampoco una iteración vencida de Azure.
  Reanudación posterior o suspensión activa impiden aplicar un END anterior.
- Encabezado y estado general muestran Finalizado con fecha/evidencia de cierre,
  antes de la etapa vigente de Azure. Alerta temporal pasa a No aplica; tarjeta
  temporal muestra Fecha de finalización. Calendario Azure se conserva separado.
- Ritmo y avance no se fuerzan a 1/100%; se presentan como históricos. No se
  emiten alertas de retraso/carga de ejecución para un finalizado. Sobrecosto
  sigue visible como resultado al cierre; riesgos de fuente se conservan.
- Verificado con snapshot local: AMK.004_CR, END, 20/10/2026. Pruebas: 20
  backend (cierre, calendario, paridad), 13 JS y 10 E2E. Ruff y diff-check limpios.
- Cambio acotado al detalle Ejecutivo; no altera inventario EVA ni filtros de
  cartera, presupuesto, horas o porcentajes. Sin commit/push/despliegue.


### 25/11/2026 — Panorama sin etiquetas de fechas

- Retiradas las etiquetas Azure (rango) y Corte del encabezado de Panorama,
  a petición de Héctor. Datos y cálculos se conservan.


### 25/11/2026 — Ayuda contextual en KPIs de Ejecutivo

- Icono de información en esquina derecha de los cinco indicadores, tres
  métricas de horas, inversiones y contadores RAID. Explica referencia,
  fuente y significado sin modificar cifras ni reglas de negocio.
- Ayudas con hover, foco de teclado y toque; Escape cierra. En móvil aparecen
  dentro del viewport. Contenido seguro por el(), sin estilos inline ni datos
  por fetch. Renderizador compartido de otras pestañas no cambia.


### 25/11/2026 — Enrutamiento de bloques exclusivos de Summary

- AMK.008_S5 estaba en Summary como RaaS pero ausente en Proyectos; al faltar
  en filtros se seleccionaba el ejecutivo genérico anterior. La API expone
  servicio del bloque exacto publicado y la entrada reevalúa su vista cuando
  falta clasificación en catálogo. No se infiere servicio por el prefijo AMK.
- Se conserva la vista genérica para servicios no clasificados. Sin cambios de
  cálculos, accesos, catálogo completo o decisiones de negocio.


### 25/11/2026 — Cierre del detalle alineado con inventario Azure

- Corregida prioridad del cierre: con inventario publicado, las métricas de
  épicas del bloque exacto prevalecen sobre Completed/END de Sheets. AMK.009_S3
  tiene Completed 09/11 en histórico, pero General/Development activas y
  Deployment Proposed en Azure; no corresponde mostrarlo Finalizado.
- Se reutilizan closed/closure_confirmed/azure_pending del inventario EVA1;
  ninguna fecha vencida ni una sola épica General cierra el bloque. Sin fecha
  de cierre informada se muestra sin dato, no se reutiliza una fecha antigua.
- Retiradas las dos notas técnicas al pie de EVA1 solicitadas por Héctor.
- Esta prioridad sustituye la regla histórica anterior para bloques presentes
  en el inventario publicado. No cambia cálculos de costos, horas o avance.


### 25/11/2026 — Ayudas de KPI breves

- Reducidas las 13 explicaciones a una o dos frases precisas. Se mantienen
  fuente, interpretación y funcionamiento de las ayudas; sin cambios de cálculo.


### 25/11/2026 — Ejecutivo con ficha y avance desde Azure

- Summary publicado tiene prioridad para nombre, cliente, servicio, DM y budget
  de IXB/RaaS/SaaS, también cuando Proyectos tiene una fila vieja. Sponsor/PM,
  estimaciones por recurso y tarifas se conservan donde no existe equivalente
  publicado en Azure; no se infiere PM a partir de AssignedTo.
- Hitos vigentes desde Iterations; estado de fase por work items cerrados del
  bloque publicado. La estimación por fechas mantiene el límite por avance WI;
  índice de ritmo mantiene avance/tiempo. Sin conteo WI no se inventa avance.
  Histórico se conserva separado como hitosHistoricos/historialCompleto.
- Se retira el aviso de ausencia en Proyectos cuando Summary aporta la ficha.
  Si faltan estimaciones de costo o tarifas, desviación financiera queda
  pendiente en vez de mostrar -100% como ahorro. No se inventan costos Azure.

- Validación: 31 backend, 13 JS y 15 E2E aprobados. Comprobación con snapshots
  locales de AMK.012_S4: avance 33.3%, tiempo 68.8%, ritmo 0.48 al 25/11 12:00.
  Línea base del Gantt mantiene hitosHistoricos; no presenta el calendario
  vigente de Azure como si fuera el plan original. Sin commit/push.


### 25/11/2026 — Margen bruto del proyecto en lugar de ritmo

- KPI Índice de ritmo sustituido por Margen bruto. Lectura diferida por apiGet
  con ID exacto y protección de respuestas tardías. No cambia el cálculo de
  ritmo que otras vistas puedan consultar.
- Reutiliza costos financieros (CrossMargen/bandas y alcance Clockify) y
  add_project_revenue (DataRevenue) del mismo ID y periodo financiero vigente,
  ejercicio 2026 por defecto. No prorratea ingresos del padre entre sprints.
- Sin ingresos/costos: pendiente; margen incompleto o cache antigua: parcial *.
  No usa costing rate × horas del detalle como sustituto del margen financiero.


### 25/11/2026 — Fecha de finalización desde épicas Azure

- Conectada finalizacion.date con la última transición terminal de las épicas
  del bloque publicado. Se leen ClosedDate/ResolvedDate/StateChangeDate;
  System.ChangedDate nunca se usa como fecha de cierre.
- Evidencia publicada como fuente; si falta el campo, se complementa con panel
  local sólo al coincidir ID, estado, iteration path y ChangedDate de la versión.
  Todas las épicas deben tener fecha válida; no se toma otra fase, bloque,
  calendario de iteración ni histórico Sheets para completar una fecha ausente.
- Instantes UTC se muestran en fecha local de México. AMK.008_S4 verificado:
  última transición 10/11 02:02 UTC, fecha local 09/11/2026.


### 25/11/2026 — Restauradas tarjetas de costos en Panorama

- Héctor retira Margen bruto del detalle y solicita las dos tarjetas originales:
  % cumpl. financiero (costo real / estimado ×100) y Presupuesto (hrs), con
  gastado/saldo. Sustituyen margen y desviación; cinco indicadores en total.
- Barras nativas de consumo, ayudas breves y sin inventar estimación cuando
  faltan recursos/tarifas. Los cálculos y los datos fuente se conservan.
- Retirada la consulta financiera diferida, ruta y servicio exclusivos del KPI
  de margen añadido en este trabajo; Finanzas y su margen no se modifican.


### 25/11/2026 — Comparación ejecutiva del presupuesto en horas

- Héctor autoriza usar las horas del Summary como estimación y las horas de
  Clockify como consumo real. KPI Presupuesto consumido = Burn / Budget ×100;
  ya no requiere estimaciones monetarias por recurso ni tarifas de Sheets.
- Resumen y alertas de Ejecutivo usan la misma comparación de horas. El modo
  explícito hoursBudget conserva el contrato monetario anterior del modelo
  compartido para otros consumidores; no se cambian costos de Finanzas.
- Sin presupuesto/consumo disponible: pendiente. Cero consumo confirmado: 0%.
  Ejemplo GPO.004_S3: 274.21 h / 520 h = 52.7%. Ayudas y etiquetas en horas.

### 25/11/2026 — Etapa consistente entre EVA1 y detalle

- La cabecera del proyecto usa la misma etapa publicada que EVA1, antes de
  elegir una por fechas de iteración. Suspensión explícita conserva prioridad;
  sin etapa publicada válida, se conserva el calendario como respaldo.
- El cierre confirmado sigue prevaleciendo. No cambian fechas, avance, Burn,
  presupuesto ni reglas de EVA. AMK.008_S5: Development en el inventario local,
  Discovery con 25/25 work items cerrados; la cabecera deja de decir Discovery.
- Validación: 11 pruebas backend, 15 JS y 21 E2E aprobadas; Ruff aprobado.
  Sin commit, push ni despliegue.

### 25/11/2026 — Planeación IXB/RaaS: fechas y seguimiento

- Panorama compacto con seis indicadores, ayudas breves y estados de carga/error;
  atención, trabajos e hitos ordenados en paneles consistentes con Ejecutivo.
- Gantt en dos grupos: plan original y calendario vigente de Azure, o ejecución
  real registrada cuando no hay calendario Azure. Las fechas de iteraciones no
  se etiquetan como ejecución real; el histórico queda consultable por separado.
- Suspensiones explícitas superpuestas con diagonales; líneas de fin original y
  fin vigente/cierre confirmado. Sin línea base o cierre fechado no se inventa uno.
- Hitos/demos/VoBos visibles y editables desde gráfico, Lista o registro. Un hito
  guardado en Planeación abre su propio UID; conserva el editor histórico para
  eventos históricos. Edición de trabajos, comentarios y vacaciones conservada.
- Gráfico SVG sin estilos en línea; desplazamiento local en móvil. Revisado en
  1450, 1000, 768 y 390 px. Capturas de ejemplo en tmp/ixs-planning-refresh/.
- Validación focalizada: 7 JS, 16 soporte frontend/estáticos y 24 E2E aprobadas;
  Ruff aprobado. La prueba de estáticos usa temporal corto por el límite de rutas
  Windows. No se cambian cálculos, fuentes ni reglas de negocio. Sin commit/push
  ni despliegue; presentación pendiente de revisión de Héctor.

### 25/11/2026 — Presupuesto tercero y desviación con signo

- Héctor solicita recuperar la presentación +52% de desviación cuando el consumo
  es 152%. La tarjeta muestra consumo relativo menos 100 puntos; conserva como
  referencia el porcentaje consumido. No modifica Burn/Budget ni otros cálculos.
- Presupuesto (hrs) pasa a tercera posición, sin Gastado/Resta ni barra. Desviación
  pasa a cuarta. Gastado y saldo siguen en el desglose Presupuesto y consumo.
- Sin base o consumo disponible se conserva pendiente, distinto de cero consumo.
  Validación: 3 JS y 7 E2E focalizadas aprobadas; Ruff aprobado. Sin despliegue.

- Ajuste visual posterior: Ver RAID pasa al encabezado de Seguimiento del
  proyecto, arriba a la derecha. Conserva navegación a Gestión RAID.
  Validación: 2 pruebas E2E de escritorio/móvil y sintaxis JS aprobadas.

### 25/11/2026 — Tarjetas de Panorama con referencia de Esfuerzo

- A petición de Héctor, indicadores como tarjetas individuales: bordes, fondo
  suave, sombra ligera y separación de Esfuerzo. Conserva datos, orden, colores
  e iconos de información. Adaptación a una columna en pantallas estrechas.
- La barra de desviación sólo aparece con presupuesto/consumo disponibles y
  consumo ≤100%. Si se excede, se conserva +desviación y el porcentaje consumido
  sin barra saturada; Presupuesto sigue tercero y sin barra.
- Validación: 25 E2E aprobadas; comprobaciones adicionales de distribución en
  1000/768 px aprobadas. Capturas revisadas en 1450/1000/768/390; Ruff aprobado.
  Sin cambios de cálculos, commit, push ni despliegue.

### 25/11/2026 — Línea de tiempo unificada por fase

- Héctor solicita quitar la separación de plan original/calendario vigente.
  Una fila por fase con morado Discovery, azul Development y verde Deployment;
  referencia original en contorno y calendario/ejecución como barra de color.
- Diagonales recortadas a la intersección entre suspensión registrada y fase
  vigente; no se repiten en periodos ajenos ni cubren huecos entre fases.
  Fechas y datos originales se conservan; no se infieren suspensiones o cierres.
- Una pista de hitos editables, fechas de fin original/vigente y detalle de
  suspensiones e histórico en un solo desplegable. Lista reúne ambas fuentes
  en cada fase. Conserva documentos, comunicaciones y edición existente.
- Validación: 9 pruebas JS y 24 E2E aprobadas, con CSP y edición; Ruff aprobado.
  Capturas revisadas en 1450/1000/768/390 px. Sin commit, push ni despliegue.

- Ajuste posterior solicitado por Héctor: eliminado Cómo leer los indicadores
  y su leyenda de colores en Panorama. Se mantienen las ayudas individuales.
  Sintaxis JS y 2 E2E de escritorio/móvil aprobadas.

### 25/11/2026 — Documentos retirados y detalle histórico renovado

- Héctor elimina Plan de trabajo y documentos de Planeación IXB/RaaS/SaaS,
  incluida su lectura adicional de Cliente. Se conserva el módulo compartido
  y la funcionalidad propia de AER y Cliente.
- Suspensiones e histórico usa encabezado con contadores, paneles diferenciados,
  fechas Inicio/Fin próximas y colores de fase consistentes con el gráfico.
  Tramos históricos activos se identifican como En curso. Detalle adaptable,
  accesible por teclado y con foco visible.
- Validación: 9 JS y 27 E2E focalizadas aprobadas; Ruff aprobado. Capturas del
  detalle revisadas en 1450/1000/768/390 px. Sin commit, push ni despliegue.

### 25/11/2026 — Hitos con su presentación anterior sobre las fases

- Revisión contra HEAD y el render anterior: Agregar hito estaba en la cabecera;
  los marcadores editaban registros existentes con iconos de demo, QA, etc.
- Recuperados iconos por tipo y colocación sobre la fase que contiene la fecha,
  o intervalo vigente más próximo como antes. Se retira la fila inferior cuando
  hay fase disponible. Sin fases, se mantienen los eventos visibles aparte.
- Iconos cercanos se separan con una guía a su fecha, conservando sourceIndex/UID
  y editor correcto. Tooltip explícito Editar hito; sin tooltip genérico del SVG.
- Validación: 11 JS y 24 E2E aprobadas; prueba adicional de QA/Demo cercanos y
  edición exacta aprobada. Ruff aprobado. Sin commit, push ni despliegue.

### 25/11/2026 — Tarjetas de Ejecutivo y Planeación con estilo RAID

- Héctor retira la franja Calendario vigente de Azure / Referencia original de
  la gráfica. Fuentes siguen identificadas en Lista y ayudas de cada intervalo.
- Tarjetas individuales de ambos panoramas con paleta RAID compartida: violeta
  informativo, verde favorable, rojo incidencia y ámbar revisión. Fondos, bordes
  e iconos circulares consistentes. La advertencia usa las alertas/contadores
  existentes; no se cambian cálculos ni umbrales de las alertas.
- Presupuesto conserva tercera posición, desviación con signo y barra sólo
  dentro del presupuesto. Cero pendientes no muestra icono de advertencia.
- Validación: 14 JS y 51 E2E aprobadas; Ruff y diff-check aprobados. Capturas
  revisadas en escritorio, tamaños intermedios y móvil. Sin commit/push/despliegue.

### 25/11/2026 — Recursos integrado en la navegación de Esfuerzo

- Héctor retira la pestaña Recursos de IXB/RaaS/SaaS porque Esfuerzo ya muestra
  el detalle de consumo por persona. Accesos de IA y selección anterior de
  Recursos abren Esfuerzo. AER conserva su navegación independiente.
- Se conservan datos, servicios y controlador de asignaciones; sus pruebas se
  ejecutan directamente, sin volver a añadir la pestaña retirada.
- Validación: 37 pruebas JS y 40 E2E focalizadas aprobadas; Ruff aprobado.
  Sin cambios de cálculos, commit, push ni despliegue.

### 25/11/2026 — Iconos de información más claros

- Ayudas de Ejecutivo y Planeación con SVG de información consistente, botón
  circular de mayor contraste y estado visible al abrir, pasar el cursor o
  enfocar con teclado. Área táctil de 44 px en móvil y espacio para los títulos.
- Se conservan los textos y la interacción existente de las ayudas.
- Validación: 6 E2E focalizadas aprobadas (ratón/teclado, móvil y distribución
  de Planeación); sintaxis JS y diff-check aprobados. Capturas revisadas.
  Sin cambios de cálculos, commit, push ni despliegue.

### 25/11/2026 — Ejecutivo por costo, tiempo y calidad

- Aprobado por Héctor: conservar presupuesto y desviación en horas; sustituir
  la fecha aislada por desviación de tiempo y añadir pendientes de etapas
  vencidas. Presupuesto conserva tercera posición y desviación su signo.
- Calidad reutiliza los conteos y alertas de EVA del bloque exacto publicado,
  con su fecha de corte. Sin conteos o fechas de fases confirmados se muestra
  pendiente, sin convertir falta de datos en cero. No altera el cálculo EVA.
- Tiempo compara el fin original de Planeación con el fin vigente de Azure o
  el cierre confirmado; días naturales con signo. Sin cierre confirmado no
  sustituye por Finish y sin referencia original no inventa una línea base.
- Resumen de los tres pilares y alertas con enlaces al detalle. Lecturas
  diferidas de RAID/Acciones muestran planes, responsables y fechas registrados,
  con protección de proyecto/pestaña. No se atribuye una desviación a un riesgo
  sin relación documentada; la causa queda pendiente de documentar.
- Las ayudas usan una i literal en Ejecutivo y Planeación para evitar iconos
  de respaldo incorrectos. Ajustado espacio de las ayudas táctiles en móvil.
- Validación: 14 pruebas de servidor, 8 JS y 45 E2E focalizadas aprobadas;
  4 E2E repetidas tras el ajuste final de presentación. Capturas revisadas en
  escritorio y móvil. Sin migraciones, commit, push ni despliegue.

### 25/11/2026 — Resumen breve y motivo del estado al consultar

- Héctor solicita conservar sólo títulos de issues/riesgos/acciones en el
  resumen; retirados planes de seguimiento, responsables, fechas y enlaces
  duplicados de ese bloque. El detalle sigue en RAID y Acciones.
- El texto del estado abre su motivo al pasar el cursor, con teclado o al
  tocarlo. Explica el estado informado usando consumo y ritmo; no atribuye la
  causa a un riesgo ni a las nuevas tarjetas de tiempo/calidad. Respeta el
  porcentaje redondeado del servidor y muestra ausencia de motivo si faltan
  datos. No modifica clasificación, avance ni reglas de negocio.
- Ayuda de Avance precisa: menor entre estimación por fechas de fases y
  porcentaje de work items cerrados; es independiente del consumo de horas.
- Validación: 12 JS y 33 E2E focalizadas aprobadas; 2 E2E repetidas tras validar
  el redondeo del motivo. Ruff, sintaxis y diff-check aprobados. Capturas de
  escritorio/móvil revisadas. Sin commit, push ni despliegue.

### 25/11/2026 — Esfuerzo centrado en presupuesto y consumo

- Rediseño solicitado por Héctor con los comentarios de Ximena/Gerardo: arriba
  presupuesto, consumo facturable y saldo del proyecto del mismo objeto que
  Ejecutivo. Se distingue del presupuesto asignado por recurso; no se mezclan
  el saldo del bloque con las estimaciones individuales.
- Una sola tabla de recursos con búsqueda, asignadas, facturables, no facturables,
  saldo y consumo. Facturables usa horasReales directamente (el servidor ya
  entrega Billable); retirada la segunda resta visual de no facturables. Saldo,
  cumplimiento, totales y fórmulas del servidor se conservan. Sin estimación se
  muestra un guion en el porcentaje, sin inventar cumplimiento.
- Eliminados Mix, resumen redundante, Lectura rápida, gráficas duplicadas por
  recurso/rol y la columna Estado repetitiva. Se conservan actividades, tendencia,
  inversión operativa/comercial, horario y registros con filtros/modales/CSV.
- Sin actividad asignada se destaca. La tendencia marca sólo suspensiones
  explícitas que intersectan el mes; nunca infiere suspensión por falta de horas.
- Se retiran tachados por activo=false: indica asignación inactiva, no baja
  laboral confirmada. La búsqueda se conserva al recibir estados tardíos.
- Ayudas i coherentes, tabla con nombre fijo, totales alineados y adaptación móvil.
  Barras de actividad con progress nativo, sin nuevos estilos en línea.
- Validación: 16 JS y 15 E2E de Esfuerzo aprobadas; otra corrida de 15 E2E de
  navegación/revisión (incluye 4 repetidas de Esfuerzo) aprobada; 4 E2E visuales
  repetidas tras priorizar el mes reciente en móvil. Ruff, sintaxis y
  diff-check aprobados. Capturas revisadas en 1450/1000/768/390 px. Sin commit,
  push, despliegue ni cambios a las reglas de negocio.

### 26/11/2026 — Extremos de suspensión en Planeación

- A petición de Héctor, la línea de tiempo identifica cada suspensión con
  una punta descendente al inicio y otra ascendente al fin, en ámbar. Se
  conservan el tramado del intervalo, los colores de fase y el fin original.
- Los extremos usan las fechas originales registradas, una sola vez por
  suspensión aunque atraviese fases; el tramado sigue recortado a cada fase.
  Una suspensión abierta muestra inicio y «En curso», sin inventar un cierre.
- Ayuda al pasar el ratón, enfocar o tocar: inicio, fin y motivo cuando venga
  en los datos. Botones accesibles y cierre con Escape. Sin nuevas lecturas,
  cambios de cálculo ni inferencias por huecos de horas.
- Conservados los hitos con sus iconos, ubicación y editor; el botón de agregar
  hito permanece en la cabecera. Marcadores sin fase tienen un carril de respaldo.
- Validación: 13 pruebas JS y 12 E2E de la vista de Planeación aprobadas;
  revisadas capturas en escritorio y móvil, CSP y ausencia de estilos en línea.
  Ruff y sintaxis JS aprobados. Sin commit, push ni despliegue.

### 26/11/2026 — Cabecera Panorama de esfuerzo

- Añadido contenedor con título e icono «Panorama de esfuerzo» alrededor de
  presupuesto, consumo y saldo, coherente con Ejecutivo y Planeación.
- Se mantienen valores, colores y ayudas de las tres tarjetas. Cambio visual
  sin cálculos ni lecturas nuevas. Cuatro E2E de adaptación aprobadas en
  1450/1000/768/390 px; sintaxis JS y diff-check aprobados.

### 26/11/2026 — Presentación de consumo por recurso

- Resumen en una franja con asignadas, registradas, facturables y no facturables;
  se retira el total de asignadas del texto suelto. En móvil queda en dos columnas.
- Búsqueda con etiqueta visible y espacio propio, contador de recursos filtrados
  y acción de horas fuera de estimación conservada en la cabecera.
- Tabla con mayor tamaño de texto, alineación numérica, saldos legibles y consumo
  excedido en rojo. Nombre fijo al desplazar, totales y estado de asignación
  conservados. Sin cambios de cálculos, datos, filtros, CSV o modales.
- Validación: 15 E2E de Esfuerzo y 4 pruebas JS aprobadas; capturas revisadas en
  escritorio y móvil, sintaxis JS y diff-check aprobados. Sin commit ni push.

### 26/11/2026 — Detalle de registros Clockify

- Filtros de fecha agrupados y compactos, conteo del periodo en cabecera y pie
  con registros mostrados y acceso a la lista completa. Se conserva el rango
  predeterminado, el botón Aplicar y la caché de registros.
- Tabla con ancho definido por columna, descripciones en varias líneas, horas
  alineadas, tipo de registro y alertas con etiquetas. Sin superposición de texto.
  Desplazamiento contenido en móvil, accesible con teclado y con indicación visual.
- El modal conserva sus columnas y todos los registros del rango; sin cambios
  de filtros, agrupaciones ni cálculos. Validación: 15 E2E y 4 JS aprobadas;
  cuatro E2E visuales repetidas tras pulir filtros y desplazamiento. Ruff,
  sintaxis JS y diff-check aprobados. Sin commit, push ni despliegue.

### 26/11/2026 — Clasificación del consumo ROC autorizada

- Héctor confirmó que Apoyo Ops son horas del propio equipo ROC en TYM,
  Dev y Garantía. Residentes excluidos; capacidad según el calendario mensual
  guardado, sin reconstruir altas y bajas. Servicios sólo asigna servicio y
  deja de aportar supuestas horas contratadas. Budget y FTE requeridos quedan
  pendientes de fuente confirmada. Acuerdo completo en
  [roc-consumo-clasificacion.md](roc-consumo-clasificacion.md).
- Clasificación exclusiva: internas, TYM/Garantía explícitos, operación por
  SaaS/AER ROC/ROC/RaaS y Dev residual. Improvement reúne ambas variantes.
  Billable independiente de la etiqueta No facturables. Conflictos visibles
  por revisar, nunca duplicados ni enviados automáticamente a Dev.
- Resumen por tres grupos, actividad enlazada al detalle y nuevo selector;
  matriz/CSV con Actividad ROC. Capacidad y facturabilidad comparten las
  exclusiones; originales conservados. Sin sincronizar ni editar la base real.
- Consulta local sin escrituras al 25/11: grupos suman 3,016.286111 h,
  5,620 registros; capacidad mensual confirmada 2,520 h. No se presume hora
  de corte ni disponibilidad a partir de horas del mes parcial.
- Validación: 46 pruebas ROC de servicio, 24 de contrato Operativa, 6 JS y
  9 E2E dirigidas aprobadas; capturas en 1450/1000/768/390 px. Ruff, sintaxis
  y diff-check. No es una corrida de la suite completa. Sin commit, push,
  despliegue ni activación de tareas automáticas.

### 26/11/2026 — ROC noviembre: 16 recursos confirmados

- Héctor confirmó 16 recursos asignados para noviembre de 2026. Migración
  `0006_roc_november_16_resources` aplicada localmente: conserva 21 días y
  jornada de 8 h; capacidad mensual 2,688 h. Los otros once meses se verificaron
  sin cambios. La cifra no se deriva de contar personas con registros.
- Respaldo previo de la tabla mensual en
  `tmp/backups/roc-capacity-before-nov16-20261126-103204.json`. Se publicó una
  revisión de caché después de guardar la confirmación para renovar lecturas.
- Validación: 12 pruebas de capacidad/facturabilidad ROC, Ruff y verificación
  de la fila real aprobadas. Sin sincronizar fuentes, commit, push ni despliegue.

### 26/11/2026 — TYM conciliado entre Operativa y Facturabilidad ROC

- Héctor detectó 265.50 h TYM en Facturabilidad y cero en Operativa. La causa
  era buscar sólo una etiqueta TYM en Operativa; Facturabilidad usa el código
  de proyecto. Los registros reales de TYM.EST.002 tienen Monitoreo, Hora extra,
  Documentación o ninguna etiqueta, por lo que caían incorrectamente en Dev.
- Corregida la clasificación de Operativa para reconocer el prefijo exacto
  TYM. además de la etiqueta, conservando precedencia de categorías internas
  y Billable como dimensión independiente. El detalle y CSV comparten la regla.
- Verificación local de noviembre: TYM 265.50 h, Dev 383.666667 h, apoyo total
  649.166667 h y consumo total 3,016.286111 h; este último no cambió.
- Validación: 36 pruebas de servicio y 4 E2E de categorías dirigidas aprobadas,
  Ruff y diff-check. Sin sincronización ni cambios de registros originales.

### 26/11/2026 — Formato de tarjetas del resumen ROC

- A petición de Héctor: utilización y FTE sin decimales; capacidad real en
  miles con coma y dos posiciones, como las tarjetas existentes (3,016 h
  se muestra 3,02 h). Por debajo de mil se conservan horas enteras.
- El valor completo permanece en title y aria-label. Sin cambios al dato,
  capacidad, cálculos, desglose ni CSV. Caché estática versionada.
- Prueba E2E del resumen, cambio de mes y móvil aprobada; sintaxis JS,
  Ruff y diff-check aprobados. Sin commit ni push.

### 26/11/2026 — Totales EVA 3 y navegación del detalle de capacidad

- EVA 3: fila «Total filtrado» con FTE, presupuesto, consumo y horas por
  terminar de todos los proyectos filtrados, incluso fuera de la página actual.
  Suma valores originales, conserva saldos negativos y señala totales parciales
  con asterisco si faltan datos. Porcentajes y días de renovación no se suman.
- Operativa: cada categoría de Detalle de horas enlaza al mismo mes en la
  Matriz diaria de Capacidad instalada, con categoría seleccionada y selector
  para cambiarla o limpiarla. La API comparte la clasificación existente del
  resumen; Improvement conserva ambas variantes. Se excluyen filas sin horas
  del enlace por categoría. Sin cambios de población, capacidad o cálculos.
- Menús en las doce columnas descriptivas: ordenar, condición, búsqueda de
  valores, casillas, cancelar, aceptar y limpiar. Se reutiliza el menú de EVA 3;
  selección sobre todos los datos antes de paginar, con foco y desplazamiento
  conservados. La matriz ROC compartida conserva su categoría propia.
- El detalle por persona y los CSV de Capacidad instalada respetan la selección;
  los indicadores superiores siguen mostrando el equipo completo. El CSV de
  registros sólo acota el queryset autorizado; rechaza selecciones malformadas.
- Validación: 20 E2E dirigidas aprobadas (incluyen EVA 3, capacidad, ROC y
  navegación Operativa); otras dos E2E de categorías repetidas tras completar
  el detalle por persona. Seis pruebas JS y 40 pruebas backend/contrato/CSP
  dirigidas aprobadas. Capturas revisadas en 1450 y 390 px, menús con Escape,
  fechas, selección fuera de página, CSV y foco. Ruff y diff-check aprobados.
- La corrida backend ampliada mostró tres fallos fuera del cambio de filtros:
  dos fixtures Reader sin list_sheet_names y una expectativa de horas con
  bandas R/P. No se modificaron reglas para hacerlos pasar. No se afirma suite
  completa. Sin sincronización, cambios en la base real, commit, push o despliegue.

### 26/11/2026 — Vínculos Clockify automáticos en EVA y recuperación AEC.003

- Héctor pidió que la actualización diaria resuelva proyectos nuevos sin
  relacionarlos manualmente. El catálogo local ya incluía identidades de los
  reportes, pero la extracción EVA usaba directamente la lista remota y no
  aprovechaba esa recuperación. AEC.003 faltaba en esa lista, aunque había
  horas en la base; `clockify_mapping.S1` permanecía vacío.
- Unificado el complemento por ID/nombre exactos para catálogo remoto/local.
  EVA también recupera vínculos ausentes al consultar horas guardadas después
  de una actualización diaria. Mismo workspace, precedencia oficial, ámbito
  S#/CR# y fechas; duplicados siguen pendientes. No se cambiaron fórmulas.
- Ante un fallo del detalle remoto, el consumo aprovecha el reporte guardado
  sólo si el mes tiene marca de sincronización. Se registra el respaldo en
  la evidencia; meses incompletos no se convierten en ceros. El reproceso
  local persiste vínculos recuperados sin consultas externas ni cambiar la
  fecha de observación de Azure. Detalle en `eva-inventario-activo.md`.
- Base real: publicado inventario 31 desde el 30 con HTTP bloqueado. Conserva
  454 proyectos, 692 bloques y fecha de observación. AEC.003_S1 quedó vinculado:
  presupuesto 252 h, consumo 1.5 h, ETC 250.5 h, avance 0.595238% y sin pendiente.
  Respaldo previo `tmp/backups/eva-before-automatic-clockify-links-20261126-183608.json`.
  Comparadas las proyecciones de los 11 activos entre 30 y 31 después de la
  corrección: sin diferencias de fechas, estados, WI ni métricas financieras.
- Validación: 62 pruebas dirigidas backend y 12 E2E aprobadas; Ruff, compilación
  y diff-check. Incluyen catálogo ausente/403, corte, no facturables, duplicados,
  workspace ajeno, mes sin sincronizar, actualización sólo de horas y replay
  sin proveedores. Corrida ampliada: dos expectativas antiguas de presentación
  fallan (45.5% y texto «Summary, iteraciones»); no se tocaron cálculos para
  satisfacerlas. No es suite completa. Sin push, despliegue ni activar tareas.

### 26/11/2026 — ROC: análisis anual previo a cambios, alcance corregido

- Héctor aclaró «primero el análisis» de proyectos, tareas y etiquetas de
  todos los meses. Retirados los ajustes adelantados de Garantía, Feriados,
  aliases nuevos y su prueba anual; no quedan reglas de producto nuevas de
  esta revisión. Conservados los 81,922 registros originales de la base y
  sus sumas por mes. Invalidada caché tras restaurar la clasificación anterior.
- Descarga sólo de lectura de enero al 25/11: 81,933 IDs Clockify únicos;
  73,405 elegibles, 8,528 excluidos, sin personas/meses desconocidos. Se
  analizaron 104 proyectos y 53 etiquetas; diciembre sin corte, no cero.
  Evidencias y cuadros por mes en `roc-consumo-clasificacion.md` y
  `tmp/roc-year-analysis-20261126/{records,analysis,summary}.json`.
- Definición confirmada por Héctor para la propuesta: Innovación y Desarrollo
  (659.84 h) es Continuos Improvement. SAAS.INTERNAL_COORDINATION (16 h,
  cliente Beecker y reuniones internas) sigue sin definición final; se propone
  coordinación interna, sin aplicarlo. Billable desmarcado suma 5,205.57 h y
  cruza otras actividades; no se promovió a categoría que duplique consumo.
- El histórico se conserva: no se sincronizó ni reemplazó la base ROC, no se
  recalcularon KPI DM ni capacidad. El siguiente paso es revisar esta evidencia
  y definir el catálogo antes de implementar la división anual. Sin commit,
  push, despliegue ni automatizaciones nuevas.

### 26/11/2026 — ROC: desglose anual con catálogo GSE aplicado

- Héctor autorizó continuar la división de categorías con el archivo
  `[Interno] GSE_ROC_01 (2).xlsx`, priorizando capacidad y clasificación;
  los responsables corregirán cómo registraron horas. Ya no es sólo análisis.
- Operaciones y Tipo de Proyecto se leen del `CatalagoProyectos` local ya
  sincronizado (equivalente a 04.Catalogo del archivo). Resumen, detalle,
  matriz, filtros y CSV comparten la clasificación. No facturables por tipo
  de proyecto, Billable por registro separado. Internos conserva su actividad;
  Innovación va a Improvement por instrucción del usuario. Garantía reconoce
  también el proyecto; feriados van a Administrativas como en el catálogo.
- Sin inferir etiquetas a partir de descripciones. IDs completos; duplicados
  contradictorios o actividades desconocidas quedan en Por revisar. Servicios
  sigue clasificando servicio y no presupuesto. No se altera EVA/KPI DM.
- Aplicada migración local 0007: enero 2,560 h (ajuste explícito −80 del
  archivo), mayo 16 recursos/2,688 h. Noviembre mantiene los 16 confirmados.
  Los otros diez meses no se modificaron. Respaldo anterior y verificación en
  `tmp/backups/roc-before-reference-categories-20261126.json` y
  `tmp/roc-reference-verification-20261126.json`.
- Conciliados los once meses con consumo: registros originales, segundos,
  consumo y Billable sin cambios; grupos y categorías cierran al total.
  Diciembre sin consumo disponible. Noviembre: No facturables 13.916667 h,
  Internos 8.416667 h, Improvement 104.344722 h; total 3,016.286111 h.
  No se sincronizaron ni editaron horas originales en Clockify.
- Validación: 65 pruebas backend dirigidas aprobadas. Ocho E2E ROC aprobadas;
  tras explicitar el ajuste de enero en las notas, dos E2E adicionales
  aprobadas (una nueva de catálogo y una repetida del resumen). Ruff y
  sintaxis JS aprobados. Los E2E usan el Chromium existente con
  PLAYWRIGHT_BROWSERS_PATH explícito; no se instaló navegador. Publicada una
  revisión de caché para mostrar la clasificación vigente. Sin commit, push,
  despliegue ni activación de tareas.

### 26/11/2026 — Conciliación financiera y banda del mes trabajado

- Héctor autorizó revisar Nemak, los pares GPO/PepsiCo y Mas Seguros, y
  corregir el respaldo por banda histórica. No se introducen importes del PA
  aproximados en las fuentes. Detalle en
  [conciliacion-financiera-2026-11-26.md](conciliacion-financiera-2026-11-26.md).
- Fuera de CrossMargen, cada registro usa banda del mes trabajado o la última
  anterior válida del mismo año. No toma una banda futura. CrossMargen conserva
  su prioridad y la regla confirmada de última tarifa registrada cuando falta
  el mes. El detalle guarda la fuente de tarifa y todas las bandas/meses usados;
  la pantalla de costos deja de indicar una sola banda actual para todo el año.
- GPO.006: los dos nombres comparten exactamente 623 IDs en enero–octubre;
  AER.PIM.020/PIM.020 comparten 192. La consolidación ya los cuenta una vez.
  No se descuentan de nuevo sus importes. Con banda histórica, GPO.006 pasa
  de 7,387.64 a 5,506.87 USD en ese periodo (reducción una sola vez).
- RAS.001_SP3 no era un bloque reconocido: el matcher encontraba RAS.001 y
  se asignaban sus 2,462.96 h completas (S1/S2/S4/CR1 y sin tarea). No hay
  SP3/S3 en las tareas guardadas ni en el inventario Azure. Validación general
  para SP# legados exige un proyecto Clockify con ese ID completo; en otro
  caso queda pendiente de vínculo, sin costo cero ni heredar horas del padre.
  Se conservan las horas originales y los 2,970 USD comerciales del SP3.
- Nemak: no existe fila AER.NEM.003/NEM.003 en DataRevenue. AER.NEM.001 trae
  33,512 USD Collected y 15,528 Invoiced en enero–octubre. Falta que Finanzas
  confirme la fila/ID/fechas del PA; no se reasignaron ni duplicaron ingresos.
- Evidencia antes/después en `tmp/financial-reconciliation-*-20261126.json`;
  hashes de hojas y horas originales conservados. Cachés financieras
  versionadas; preparación local sin HTTP y con pendientes explícitos.
- Preparación finalizada de anual, enero–septiembre y enero–octubre. Los
  tres cortes conservan siete vínculos pendientes, incluido SP3; fuentes
  originales sin cambios (548,375 entradas / 1,984,114,997 segundos).
  Las 2,472 entradas de RAS.001 siguen íntegramente cubiertas por el padre,
  S2 y S4: 25,860.55 USD únicos, sin horas huérfanas ni doble descuento.
- Validación: 82 pruebas backend dirigidas y cuatro E2E de costos/márgenes
  aprobadas; Ruff, sintaxis JS, check de Django y diff-check. La corrida
  ampliada incluyó tres fallos de fixtures de rendimiento que leen SQLite
  sin habilitar DB; no se modificaron reglas ni esos tests para ocultarlos.
  No se afirma suite completa. Sin commit, push, main ni despliegue.

### 26/11/2026 — Comparación actual contra escenarios de Florencia

- Lectura sin cambios del archivo `Gross Margin por cliente Ene–Sep 2026 –
  escenarios DM y CSC (2).xlsx`, A1:D36. Sólo enero–septiembre: 35 clientes,
  29 porcentajes numéricos y seis n/a. No contiene ingresos/costos ni desglose
  por servicio del PA; no permite recalcular la brecha global ponderada de 6.3 pp.
- Comparados los márgenes actuales con el snapshot preparado 26/11 17:11:
  28 filas posibles, diez dentro de ±5 pp y 18 fuera; seis con costo parcial.
  Nestlé consolida siete países y Arca México/Perú, con alcance PA por confirmar.
  Scotiabank México no tiene equivalente en ese corte. Sin convertir faltantes
  en cero ni promediar porcentajes para fabricar un total.
- Reconstruidos para análisis los escenarios sin DM y sin DM/000, quitando
  IDs de registro una sola vez; 17/28 dentro de ±5 pp en ambos escenarios.
  DM según rol actual Bandas/rol; inversión según nomenclatura del modelo.
- Hallazgo: sólo 17 registros / 31.916667 h de los tres DM en la base
  sincronizada enero–septiembre; 16 / 24.916667 h cargadas a clientes,
  aproximadamente 642.75 USD. Varios GM reales se acercan al escenario sin DM
  de Florencia. Falta confirmar cobertura de sincronización y si el PA reparte
  costos fijos/capacidad de DM; no se agregó ningún prorrateo al producto.
- Reporte completo y método en `outputs/comparacion-flor-20261126/comparacion.md`.
  Evidencia en `tmp/flor-gm-comparison-current-20261126.json`; 91,975 IDs únicos
  con costo y cero metadatos desconocidos. Reconciliados los importes de cada
  cuenta con el snapshot vigente. Sin HTTP, edición de fuentes, reglas o cachés.

### 27/11/2026 — Correcciones de Márgenes antes de exportar

- Por petición de Héctor se corrigió el producto, no sólo la extracción.
  Costos de inventario respetan la exclusión SaaS de Márgenes; bolsas sin ID
  completo no heredan el padre. Los costos sin ID en revenue se señalan en
  pantalla y el margen queda provisional (caso AER.NEM.003).
- Preparación financiera con evidencia retenida hasta consolidar: la limpieza
  de archivos de caché no pierde proyectos durante la preparación. Versiones
  AER v7 / costos v17, oportunidades v13 y snapshot v27.
- Preparados anual, enero–septiembre y enero–octubre; nueve vínculos pendientes
  explícitos. Horas originales sin cambios. En Márgenes, Arca México deja de
  incluir SBM.019/SBM.020 (SaaS). Posadas sigue provisional por bolsa sin
  identificar; Nemak espera ingreso exacto y Mas Seguros el vínculo SP3.
- 49 pruebas backend dirigidas y 22 E2E de Márgenes aprobados. Exportación
  posterior contrastada cuenta por cuenta con el corte publicado.
  Detalle en [conciliacion-financiera-2026-11-27.md](conciliacion-financiera-2026-11-27.md).
  Sin push, despliegue ni edición de fuentes externas.

### 27/11/2026 — Indicadores de carga en Operativa

- Héctor pidió los mismos indicadores del resumen ejecutivo en los espacios
  vacíos de Operativa. Se reutiliza el estilo de spinner y barra: resumen,
  portafolio, DM, EVA, facturabilidad, capacidad y detalle de horas. El HTML
  inicial ya contiene el indicador antes de recibir la primera API.
- Facturabilidad y capacidad (general/ROC) muestran el mismo estado mientras
  esperan datos. Al terminar se elimina; el fallo de la primera consulta
  retira los indicadores y conserva el reintento. Se respeta movimiento
  reducido, CSP y la distribución de las pantallas una vez cargadas.
- Cinco E2E dirigidos aprobados: carga inicial a 1450/390 px, cambio de mes,
  fallo/reintento y ausencia de errores/CSP. Capturas revisadas en
  `tmp/design/operativa-loading/`. Sintaxis JS, Ruff y diff-check aprobados.
- La corrida ampliada de `test_operativa.py` terminó con 27 aprobados y 13
  fallos: expectativas de capacidad/EVA y enlaces, lambdas de facturabilidad
  que no admiten `team`, y un estado previo de inversión pendiente. No se
  modificaron reglas ni cifras para satisfacer esas expectativas ni se
  afirma suite completa aprobada. El fixture compartido de las pruebas nuevas
  admite `team` como la API actual. No se hizo push ni despliegue.

### 27/11/2026 — Budget ROC por servicio y gráfica mensual

- Héctor confirmó presupuesto mensual 2026 y la columna Consumo (%) = Burn /
  Budget. Migración 0008 aplicada: RocMonthlyBudget conserva el total y los
  cuatro servicios, sin sustituir capacidad ni tocar registros Clockify.
- Distribución: tabla SaaS/AER ROC/ROC/RaaS en mitad izquierda y gráfica de
  áreas mensual en la derecha. Conserva carga operativa, apoyos y enlaces a
  registros. Móvil apila los paneles y mantiene columnas con scroll interno.
- Budget total oficial difiere de la suma de servicios en octubre 88 h,
  noviembre 84 h y diciembre 92 h. Se conservan ambas cifras y se muestra el
  aviso. No se reparte automáticamente la diferencia. Meses sin Burn quedan
  sin trazo; diciembre conserva Budget sin inventar consumo cero.
- Migraciones/check coherentes, prueba de presupuesto y dos E2E responsive
  aprobados; gráfico y tabla revisados visualmente. Caché de fuentes
  invalidada tras cargar los doce presupuestos. Sin push ni despliegue.

### 27/11/2026 — Números sin decimales en Operativa y proyectos

- Héctor pidió redondear toda la presentación de Operativa y las fichas de
  proyecto: horas, porcentajes, FTE, importes, tarifas y tooltips. Se ajustan
  los formateadores compartidos por ruta y los formateadores particulares de
  proyecto, EVA, Facturabilidad y Capacidad. Se conservan identificadores,
  fechas, valores de edición, cálculos y precisión de las fuentes.
- Las cifras de horas se presentan completas con separador de miles: se quita
  la presentación en miles fraccionarios de Resumen/ROC para evitar que
  2,700 horas se lean como 3 horas. Márgenes y las otras vistas financieras
  conservan su precisión cuando están fuera de las rutas solicitadas.
- Nueve pruebas de formato y dos E2E de tooltip de proyecto aprobados. Se
  verifica que 92.75 h se vea como 93 h, sin modificar su valor de origen.
  Check de Django y diff-check aprobados. Sin push ni despliegue.

### 27/11/2026 — Inversiones del proyecto con fechas Azure

- El resumen de tasks e inversiones usa el rango exacto del bloque publicado en Azure Summary/Iterations, sin exigir Historico_Proyectos. El cargador acepta ese rango explícito también para CR compartidos y conserva filtros de tasks/tags y deduplicación.
- Bloques Azure sin fechas quedan pendientes con aviso de Azure; proyectos fuera del inventario conservan su respaldo existente. No se modifican horas fuente ni fórmulas.
- 115 pruebas de Clockify aprobadas, incluidas dos regresiones del rango Azure; Ruff aprobado. Sin push ni despliegue.

### 27/11/2026 — Etiqueta de tiempo del ejecutivo
- Desviación de tiempo muestra En tiempo cuando fin vigente/cierre <= fin original; atraso conserva +N d. Sin fechas comparables sigue pendiente. No reclasifica el estado general ni modifica cálculos. Nueve pruebas de overview aprobadas; expectativa de horas alineada al redondeo solicitado previamente.

### 27/11/2026 — Colores del estado general

- Corregida presentación: Atención/Suspendido amarillo con advertencia; En riesgo rojo; En control verde; Finalizado/Cerrado gris. Sin estado queda neutral. Se conserva el estado calculado por el servidor.
- Diez pruebas de overview aprobadas y sintaxis JS válida. Versionados CSS y módulos para refrescar caché. Sin push ni despliegue.

### 27/11/2026 — Consistencia visual tras revisión con Gera

- Riesgo rojo, Issue ámbar y Acción azul en el resumen; etiquetas textuales conservadas. Rol visible uniforme (DEV, ARQ, QA, BA, SM, ROC, DM) en Facturabilidad, su modal, Capacidad y tablas revisadas de proyecto; claves, filtros y CSV sin cambios.
- Barras de personas dentro de capacidad verdes; sobre jornada rojo. El gráfico de distribución conserva su color informativo. Eliminadas explicaciones extensas de Facturabilidad; cálculo de Capacidad accesible en desplegable cerrado. Desviación del presupuesto con descripción breve, sin repetir el porcentaje.
- Validación: 20 pruebas frontend, 2 de etiquetas/plantilla y 4 E2E dirigidas de escritorio/móvil aprobadas. Ruff de archivos Python tocados, sintaxis JS, check Django y diff-check aprobados. Captura revisada en tmp/operations-consistency. Sin push ni despliegue.
- Revisión de hitos: los servicios actuales reemplazan la fecha/observación o el JSON; no hay bitácora completa de fecha anterior, autor y motivo. Pendiente diseñar persistencia y trazabilidad. RH sigue pendiente de acceso a la plantilla maestra; modelo financiero pendiente de reunión con Gera/Ximena/Florencia. No se cambian las fuentes ni se fuerza coincidencia con Finanzas.

### 27/11/2026 — Captura del plan original desde la tarjeta

- Desviación de tiempo incorpora Definir/Editar plan original. Modal con inicio opcional, fin obligatorio y motivo requerido al corregir. No precarga el fin actual de Azure como original.
- ProjectOriginalPlan guarda versiones por ID exacto de bloque, fechas, motivo, usuario autenticado (o Sesión local) y fecha de registro. Lectura con view_operations; escritura edit_operations, alcance total y CSRF. Revisión esperada impide sobrescribir cambios simultáneos. Historial consultable en el formulario.
- La fecha manual tiene prioridad para comparación y referencia del Gantt; calendario Azure intacto. En tiempo en verde cuando fin vigente/cierre <= original; +N d en rojo si posterior. Sin ambas fechas sigue pendiente. Estado general conserva su regla independiente.
- Migración 0009 aplicada localmente, sin planes de ejemplo cargados. 11 pruebas backend, 22 frontend y 2 E2E de captura, recarga, corrección, historial, teclado y responsive aprobadas. Ruff/check/sintaxis/diff-check aprobados; migraciones coherentes. Vista móvil revisada en tmp/original-plan. Sin push ni despliegue.

### 27/11/2026 — Plan original por fases en la línea de tiempo

- A petición de Héctor, Definir/Editar plan original se mueve de la tarjeta ejecutiva al encabezado de Línea de tiempo del proyecto, en Planeación. Formulario de seis fechas obligatorias: inicio/fin de Discovery, Development y Deployment.
- Las tres fases capturadas se guardan en stages (migración 0010 aplicada) por versión y bloque. La API valida fases únicas/completas y rangos no invertidos. Fechas globales derivadas de inicio Discovery y fin Deployment; el fin de Deployment alimenta la desviación general.
- El Gantt y Lista usan las fases locales como plan original frente a Azure. No se crean fases ficticias para versiones antiguas que sólo tienen fechas globales: se conservan y pueden completarse en nueva versión. Se conserva historial y control de concurrencia, permisos y CSRF.
- 15 pruebas backend, 23 frontend y 2 E2E responsive aprobadas (captura desde Planeación, tres barras, recarga, estado En tiempo/desvío, historial y foco). Móvil revisado visualmente en tmp/original-plan/390-phase-form.png. Ruff/check/sintaxis/diff-check y coherencia de migraciones aprobados. Sin push ni despliegue.

### 27/11/2026 — Explicación del porcentaje de avance

- El porcentaje de Avance abre ayuda al pasar el cursor, con clic o teclado. Explica porcentaje por fases y work items cerrados/total, y que se usa el menor. El servidor expone estas entradas para Azure sin cambiar el cálculo ni reconstruir cifras en el navegador.
- Sin evidencia se indica ausencia del desglose; no se inventan conteos. Escape cierra también ayudas abiertas sólo por hover. La ayuda queda fuera del texto del valor, con ID accesible y sin desborde en móvil.
- 19 pruebas backend de desglose/paridad/calendario y 12 frontend aprobadas; dos E2E nuevas responsive aprobadas y captura revisada en tmp/progress-info. Ruff y sintaxis aprobados. Sin push ni despliegue.

### 27/11/2026 — Diseño de AER/TYM alineado con IXB/RaaS

- Ejecutivo AER/TYM adopta Panorama del proyecto, seis tarjetas semánticas con iconos SVG e información accesible, resumen breve, riesgos críticos antes del seguimiento y enlaces a las pestañas existentes. Se conserva Health Score, compromisos, tiempo, costo y próximo hito propios del servicio. Compromisos cerrados no se presenta como avance técnico de Azure.
- Planeación, Esfuerzo, Riesgos y Recursos comparten tarjetas, colores e iconos de info y encabezados Panorama. Se conservan formularios, filtros, CSV, evaluaciones, acciones y fuentes. Recursos continúa disponible porque administra evaluaciones específicas de AER/TYM.
- Se muestra consumoPct completo entregado por el servicio, incluso >100%; el límite visual sólo afecta la barra, que no aparece al excederse. Redondeo sólo en la presentación. No se tocaron modelos de cálculo ni los JSON congelados.
- Nueva hoja project_detail_aer_refresh.css encapsulada en .aer-shell y componentes de presentación aer_kpi/aer_executive_view. Se versionan entradas y módulos para evitar el diseño anterior en caché.
- 62 pruebas frontend contra referencias aprobadas. E2E: cuatro recorridos nuevos de AER/TYM en escritorio/móvil, 15 regresiones de ejecutivo/esfuerzo/formularios/controles y ocho de riesgos/evaluaciones aprobados en corridas dirigidas; no se afirma suite completa. Sin errores CSP ni desborde en recorridos nuevos. Capturas revisadas en tmp/aer-refresh. Check Django, sintaxis JS, Ruff del test nuevo y diff-check aprobados. Sin push ni despliegue.

### 27/11/2026 — Revisión de aclaraciones de Florencia

- Sólo análisis: ver docs/revision-florencia-2026-11-27.md. Recalculados costos locales con HTTP bloqueado y base de sólo lectura; sin cambiar reglas ni publicar reporte nuevo.
- Nemak: oportunidad NEM-MX-AER-009 ausente de DataRevenue local; se necesita importación + excepción operativa específica, calendario de reconocimiento por confirmar frente al inicio operativo abril 2026.
- SP3 ya no duplica costo. RAS.001/S2/S4 suman 2,462.96 h Ene-Oct; persisten 2,970 USD de revenue bajo SP3 para vincular. Confirmar alcance de RAAS.RAS.001 y RAS.000 en el PA. Posadas y conciliación de horas/tarifas siguen pendientes.
- 18 pruebas financieras dirigidas aprobadas. Sin push ni cambios de fuentes.

### 27/11/2026 — Vista ROC y desglose de carga operativa en Capacidad

- Distribución del consumo mantiene tabla de cuatro servicios y gráfica en mitades iguales. Se mejora escala, contraste, espaciado, avisos de Budget y porcentaje excedido con advertencia. La gráfica conserva las series y los meses sin datos, añade consulta mensual por cursor, clic y teclado; Escape cierra el detalle.
- Carga operativa y apoyo ocupan dos paneles completos, con categorías enlazadas y consumo total destacado. Renovaciones conserva orden por vencimiento y adopta etiquetas semánticas, tablas legibles y campos identificados en móvil.
- A petición adicional de Héctor, Detalle de horas de Capacidad ROC incluye las siete categorías de carga operativa, sus horas y enlace al mes/categoría correspondiente. Se conservan totales de grupos. Saldo y uso se centran verticalmente frente al desglose, con notas al pie.
- Nueva hoja operativa_roc.css encapsulada; entradas versionadas. Sin cambios de API, fuentes, clasificación, presupuesto, horas ni cálculos.
- Ocho E2E dirigidos aprobados: cuatro tamaños (1450/1000/768/390), categorías, enlaces, ceros, tooltip, meses pendientes, comparación y ausencia de EVA 4. CSP aplicada, sin errores ni desborde global; capturas revisadas en tmp/roc-overview-design. Django check, sintaxis JS, Ruff del test nuevo y diff-check aprobados. No se afirma suite completa. Sin push ni despliegue.

### 27/11/2026 — Capacidad ROC compacta y foco en costo, calidad y tiempo

- Detalle de horas de Capacidad ROC usa filas planas con icono, categoría y horas, como Capacidad instalada. Se elimina el bloque anidado y sus contadores de registros visibles. Conserva las siete categorías y sus enlaces, más los totales de operación y apoyo. Panel derecho centrado verticalmente con el acceso a capacidad.
- Se muestra la capacidad mensual bajo el saldo y horas no facturables en las estadísticas, con los mismos datos y precisión interna. Se conservan calendario mensual, corte y avisos.
- Resumen incorpora tres tarjetas: Costo/esfuerzo (consumo Clockify y Budget en horas, sin presentarlo como nómina), Calidad/servicio (Sin medición mientras no haya SLA/incidencias/resolución), Tiempo/renovaciones (conteo vigente de EVA 4, sin presentarlo como SLA). Se conservan los seis indicadores de contexto y ayudas breves con icono i, clic, teclado y Escape.
- Gráfica respeta el mes enfocado por teclado ante movimientos del cursor causados por scroll móvil. Versionados módulos y CSS. No cambian reglas, fuentes ni API.
- Ocho E2E dirigidos aprobados con CSP en cuatro tamaños, categoría cero, enlaces, ayuda, centramiento, falta de medición y mes sin consumo. Capturas revisadas en tmp/roc-overview-design. Ruff, sintaxis JS, Django check y diff-check aprobados. Sin push ni despliegue. Calidad real y costo monetario requieren sus fuentes; no se infieren de las horas.

### 27/11/2026 — Resumen ROC y EVA 4 corregido según la referencia

- Héctor aclaró que costo/calidad/tiempo deben entenderse por los indicadores, sin tres tarjetas con esos nombres. Se eliminan esas tres tarjetas y su CSS. ROC conserva un solo resumen con seis tarjetas: Procesos activos (conteo EVA 4, sin llamarlos proyectos únicos), Próximos a renovar, FTE ROC, Budget, Burn y ETC (Budget menos Burn). Dos tarjetas de seguimiento debajo: Procesos suspendidos y Procesos sobre su límite. No se usa el saldo de capacidad como ETC.
- Se adapta el estilo a la referencia aprobada: iconos sólidos por indicador, valores alineados, rojo sólo para exceso de horas, ayudas breves con i, seis columnas de escritorio y dos en móvil. Se conserva consumo de FTE y utilización en notas y todas las demás secciones.
- EVA 4 presenta seis indicadores del propio informe: procesos, activos, renovaciones, suspendidos, sobre límite y sin balance. Mantiene tablas, filtros, exportaciones, orden y permisos.
- Nuevo modelo puro local de EVA 4 comparte el conteo de Hours Balance negativo, la misma condición de exceso de la tabla existente. Sin balances evaluables queda Pendiente; los faltantes no se convierten en cero. No se afirma medir SLA ni calidad de servicio a partir de horas o suspensiones. API, fuentes y reglas existentes intactas.
- 13 E2E dirigidos aprobados (ROC en cuatro tamaños, EVA 4 en escritorio/móvil, faltantes, compatibilidad de tabla y ausencia de fuente), más tres pruebas frontend del desglose. CSP aplicada y capturas revisadas en tmp/roc-overview-design. Ruff, sintaxis JS, Django check y diff-check aprobados. No se afirma suite completa. Sin push ni despliegue.

### 27/11/2026 — Separar tarjetas de consumo y servicios ROC

- A petición de Héctor, Distribución del consumo y Servicios y renovaciones son dos tarjetas independientes con separación y fondo propio. El contenedor de actualización conserva ID y carga, sin dibujar una tarjeta exterior común; navegación y actualizaciones por mes intactas.
- Eliminadas del resumen ROC las tarjetas Procesos suspendidos y Procesos sobre su límite. Permanecen las seis principales. Sus indicadores propios de EVA 4 se conservan en esa pantalla.
- Sin cambios de datos, cálculos ni API. Versionados entrada, módulo y CSS. Once E2E dirigidos aprobados con CSP y revisión visual en escritorio/móvil, incluyendo separación, seis indicadores, datos faltantes y accesos. Ruff, sintaxis JS y diff-check aprobados. Sin push ni despliegue.

### 27/11/2026 — Quitar notas bajo Operación por servicio

- Por petición expresa de Héctor se eliminan el texto de la fórmula y el aviso amarillo de diferencia entre Budget total y servicios. Sólo cambia la presentación; se conserva budget_difference y los presupuestos de origen.
- Entradas, módulos y CSS versionados. Cuatro E2E de escritorio/tablet/móvil aprobados con CSP y ausencia de ambos textos; sintaxis JS válida. Sin push ni despliegue.

### 27/11/2026 — Finanzas tras sincronizar DataRevenue con Florencia

- Por autorización de Héctor, sincronizado sólo DataRevenue desde la fuente y preparados Márgenes Ene–Sep, Ene–Oct y anual. Fuente válida local: 27/11 16:52 México. Sin escritura a Sheets/HubSpot/Clockify.
- Excepciones operativas acotadas: NEM-MX-AER-009/AER.NEM.003 como RPA Cells; GPO.006/derivados SaaS, sin volver a sumar sus costos por inventario; GPO.007 RPA Bots. Viáticos excluido de Márgenes, pendiente de retirar en origen. Servicio comercial e importes fuente se conservan. Confirmed ya estaba incluido.
- Fuente corrige SP3 a RAS.001 y conserva 2,970 USD. No se descuentan de nuevo costos válidos. La deduplicación se mantiene por registro; la prueba genérica de alias usa otra familia porque GPO.006 ahora está expresamente excluido.
- Reporte con 38 clientes Ene–Sep y 39 Ene–Oct, detalle de proyectos, revenue fuente, horas/tarifas AER.SBM.003 y escenarios sin inversión/DM. Cotejado con load_margins en importes y marcas de parcial. Excepciones compartidas con columnas financieras y asignación por oportunidad; ayuda de Márgenes actualizada y módulos versionados.
- Nemak GM 61.30% Ene–Sep / 60.42% Ene–Oct. Fuente trae 4,751 USD fijos, diferencia de +7 USD frente al calendario PA comunicado; se registra sin inventar ajustes. Pendientes: vínculos explícitos para tres IDs ROC, altas para TBD/No value, clasificación Posadas en HubSpot, interpretación de horas vendidas y criterio de costos/alcance PA. No se afirma conciliación cerrada ni diferencia menor a 2 pp.
- 62 pruebas backend dirigidas y 22 E2E de Márgenes aprobadas. Ruff, sintaxis JS, Django check y diff-check aprobados. Excel con fórmulas cotejadas y vista revisada; 548,759 registros Clockify/1,985,612,992 segundos intactos. Sin push ni despliegue. Detalle y reporte en docs/revision-florencia-2026-11-27.md y outputs/finanzas-datarevenue-20261127/.

### 28/11/2026 — Auditoría de base local y recomendación para Genesis

- Sólo análisis por solicitud de Héctor: docs/analisis-base-datos-20261128.md y outputs/database-review-20261128/. Inventario de 48 tablas, columnas, claves, índices, conteos y DDL sin registros. El DDL recrea 48 tablas en memoria; no es un importador a PostgreSQL.
- SQLite local 6.46 GiB, 1,686,812 filas sumadas, 84 índices contando únicos automáticos y 30 referencias FK. quick_check=ok, foreign_key_check sin violaciones, migraciones pendientes cero, columnas de 47 modelos sin diferencias. Conteos y segundos de los 28 meses Clockify coinciden; sin duplicados en identidades lógicas Azure verificadas.
- Contenido principal: 4.835 GB decimales de JSON en EvaAzureSource.payload, 27 extracciones con fuentes; última corrida ~231.6 MB de payload. No se midió asignación física por tabla porque dbstat no está disponible. Sólo 117 páginas libres: compactar no resuelve el almacenamiento de evidencia completa por corrida.
- 82,180 filas ROC coinciden con Clockify general en ID/duración. Propuestas: versiones de evidencia con referencias, hechos de horas compartidos con clasificación temporal ROC, vínculos externos auditables, revenue/tarifas tipados y cierres financieros reproducibles. Revisar feed histórico ligado al PAT, restricciones faltantes y roles antes de producción. No se cambia ninguna regla ni se purga histórico.
- Recomendada PostgreSQL de Genesis, sin introducir warehouse/microservicios/particiones sin mediciones. Pendiente validar carga concurrente, infraestructura, permisos y restauración en el entorno de destino. No se activó ACCESS_ENFORCED, no se modificó la base ni se desplegó.

### 28/11/2026 — Evidencia compartida y horas ROC sin duplicación

- Héctor autorizó aplicar la mejora de almacenamiento. Migraciones datastore 0017 y portal 0011 aplicadas localmente después de ensayo completo y respaldo comprimido verificado. Detalle: docs/almacenamiento-compartido-20261128.md.
- EvidenceDocument comparte JSON comprimido por huella; EvaAzureSource conserva las 12,186 observaciones y obtiene contenido mediante resolved_payload(). Lectores históricos y exportador Genesis V1 conservan el contenido original expandido. Nueva escritura comparte documentos; comando compact_source_storage convierte legados por lotes, sin purgar cortes.
- 82,180 observaciones ROC referencian registros generales idénticos en todos sus campos; snapshots independientes preservan cortes ante diferencias o sincronizaciones posteriores. Raw original se conserva por importación. No cambian horas, clasificación, fuentes ni cálculos. Nueva consulta SQL directa debe seguir las referencias; acceso ORM público conserva los campos proyectados.
- SQLite compactada: 6,934,212,608 a 2,173,177,856 bytes, reducción 68.66%. Ahora 50 tablas: se agregan dos almacenes internos. Comparación íntegra por huellas antes/después y tras VACUUM, mismos totales mensuales Clockify; quick_check correcto y cero violaciones FK.
- 177 pruebas backend dirigidas aprobadas y una excluida por texto decimal anterior; 12 E2E aprobadas. Mypy de cinco archivos propios, Ruff dirigido y coherencia de migraciones verificados. No se afirma suite completa; expectativas y tipado ajenos permanecen fuera del alcance.
- Conservado tmp/backups/storage-before-dedup-20261128.sqlite3.zip (533 MB decimales, CRC validado); retirada sólo nuestra copia de ensayo. La reversión requiere respaldo y código anterior, no migrate hacia atrás. PostgreSQL y transferencia específica ROC/planes siguen pendientes para Genesis. Sin push, despliegue ni activación de permisos.

### 28/11/2026 — Primer bloque sin caché de archivos: resúmenes ROC

- Héctor autorizó comenzar los resultados precalculados en base. Aplicado sólo en el dashboard local: portal 0012 agrega RocMonthlyHours y revisión de observaciones ROC. No se modifica Genesis ni se elimina la caché de otras pantallas.
- Preparación atómica en sync_roc y tras sincronizar hojas de clasificación/plantilla. Lectura validada por importación, revisión, cobertura, contenido exacto de Servicios/CatalagoProyectos/Bandas/rol y versión de cálculo. Si falta preparación válida se conserva el cálculo original, sin mostrar cifras viejas ni escribir desde la pantalla. Presupuestos/capacidad siguen sus fuentes vigentes; cierres intactos.
- Once meses reales preparados; los doce cuerpos mensuales y totales fuente coinciden. Lectura anual del servicio ROC de 6.945 a 0.062 s, sin red/caché y sin recorrer entradas ROC. No es una medición del tiempo total de pantalla ni de PostgreSQL concurrente. Comando prepare_roc_months --apply disponible para futuros jobs.
- Detalle en docs/roc-resumenes-persistidos-20261128.md y outputs/roc-prepared-20261128/validation.json. Siguiente alcance técnico: horas/costos de Finanzas y Márgenes con paridad de deduplicación, bandas y periodos; portado, jobs y carga Genesis pendientes. Sin push ni despliegue.
- Validación final dirigida: 140 pruebas backend y seis E2E aprobadas (con cálculo de respaldo bloqueado para comprobar lectura preparada), Ruff/Mypy de archivos propios, check Django y migraciones coherentes. No se afirma suite completa. Tabla derivada adicional deja 51 tablas; añade once resúmenes, sin replicar horas originales.

### 29/11/2026 — Cortes financieros persistidos y evidencia por proyecto

- Continuación autorizada por Héctor: portal 0013 agrega FinancialPreparation y FinancialProjectCost. Aplicada localmente; conserva los servicios públicos y usa EvidenceDocument para el contenido completo y verificado, incluyendo costos por ID de registro. No cambia ingresos, bandas, filtros de alcance ni deduplicación.
- Identidad por periodo, modo explícito/predeterminado, día y generación de fuentes. Preparación local sin descargas; errores/cobertura faltante quedan pendientes. Candado en base por periodo y publicación atómica del corte/proyectos tras comprobar la generación. No se sirve last-known de otras fuentes ni se convierte un pendiente a cero. Actualización de rangos conocidos al terminar sync_datastore; comando prepare_financial_results disponible para jobs.
- Comparados enero–septiembre, enero–octubre, anual explícito y predeterminado: mismos cuerpos financieros, todos los proyectos y errores. Medición inicial del corte de 24–33 s a 4–7 ms. Después se prepara también la auditoría global/por cuenta en campo interno del documento, sin exponerlo en el contrato público: lectura financiera final 0.04–0.06 s, Márgenes 0.04–0.07 s y resumen de Costos 0.04–0.08 s. No equivale al tiempo total de pantalla. Se mantienen los seis vínculos pendientes y el contrato propio anterior de auditoría para proyectos sin desglose.
- 122 pruebas backend dirigidas y 35 E2E aprobadas. Ruff dirigido, Mypy de tres archivos propios, check Django y migraciones verificados; no se afirma suite completa. Detalle en docs/finanzas-resultados-persistidos-20261129.md y outputs/financial-prepared-20261129/.
- Modo activo con los tres almacenes; puede desactivarse con FINANCIAL_PREPARED_ENABLED=0 para instalaciones anteriores. Otras cachés y la orquestación local de refrescos permanecen fuera de este alcance. Portado, runner, concurrencia PostgreSQL, retención de derivados y permisos Genesis pendientes. No hubo push, despliegue ni purga de fuentes/cierres/respaldos.

### 29/11/2026 — Operativa, capacidad y EVA preparados en base

- Continuación autorizada: aplicada localmente portal 0014, con una tabla de proyecciones OperationalPreparation y documentos comprimidos compartidos. Conserva resumen ejecutivo de Operations, población y Burn por registro, equipo mensual/series diarias, resumen de capacidad, entradas proyectadas de EVA 1, resumen/consumos de EVA 3 e informes de EVA 4. El resumen ejecutivo pequeño se lee separado de la evidencia de registros.
- Se mantienen calculadores, reglas, filtros, permisos, presentación y extracción/fechas originales. Identidad por periodo, corte/mes, día, generación, configuración de fuentes y reglas de corte/cierres. Publicación atómica, candados DB, validación de generación y protección frente a reemplazo completo por parcial. No usa red ni caché compartida en la ruta nueva. Las hojas opcionales de límites EVA 4 se sincronizan si existen; su copia faltante se avisa explícitamente.
- Al terminar sync_datastore se actualizan los periodos conocidos; comando prepare_operational_results --apply --all-known disponible. Preparados dos rangos/cortes y 28 meses de EVA 4. Cotejo real contra el camino anterior: mismos resultados de los cinco bloques tanto en predeterminado como octubre. Clockify conserva 548,759 registros y 1,985,612,992 segundos; generación fuente intacta. quick_check ok y sin violaciones FK.
- Lecturas locales predeterminadas: resumen ejecutivo 0.002 s; EVA 1 0.005 s; EVA 3 0.040 s; EVA 4 0.006 s; capacidad 0.002 s. Preparación de ese ensayo 13.48 s; de cortes conocidos 51.02 s. Son tiempos de servicios, no de pantalla completa ni concurrencia PostgreSQL.
- 204 pruebas backend dirigidas en una corrida y cuatro E2E responsive aprobadas (CSP, filtros y exportación), Ruff dirigido, check y migraciones coherentes. Mypy de los dos módulos nuevos con imports silenciosos aprobado; el chequeo amplio mantiene errores previos de otras tareas. Una referencia previa de porcentajes decimales quedó fuera de la corrida, sin modificarla. Evidencia y límites en docs/operativa-resultados-persistidos-20261129.md y outputs/operational-prepared-20261129/.
- Sigue pendiente retirar cachés del contexto completo y orquestación de Operativa, facturabilidad general, inversión, históricos DM, cerrados legados y cuentas/proyectos. Conservar registro RPC y compatibilidad. No se han activado cierres EVA, actualización automática KPI ni permisos forzados; no hubo push, despliegue ni purga de fuentes o respaldos. Después corresponde resolver esas lecturas restantes y validar portado/jobs/carga en Genesis.

### 29/11/2026 — Fuentes de facturabilidad, inversión e históricos DM en base

- Continuación autorizada: se reutiliza OperationalPreparation sin nuevas tablas/migraciones para once MonthSources completos de GSE (enero–noviembre), nueve proyecciones de inversión y cuatro históricos mensuales DM. Las identidades incluyen selección exacta, metadatos, fechas y presupuesto; las combinaciones no preparadas conservan cálculo nativo local sin archivos ni publicación desde la petición.
- Cálculos y presentación intactos: mismo GSE, ajustes mensuales, correcciones, población EVA 1/EVA 3, etiquetas y deduplicación. El resumen de facturabilidad de Operativa se compone desde indicadores locales/cierres y el conteo de riesgos AER lee su hoja local. Las correcciones manuales verifican su contenido por mes y el endpoint actualiza la proyección dentro de la misma transacción; si falla, revierte cambio/cierre/proyección. Cierres anteriores conservados.
- Integrado en prepare_known_periods al terminar sync_datastore; comando prepare_operational_details --apply [--month AAAA-MM] disponible. Preparación sólo local; candado DB, publicación atómica, generaciones y parciales conservados. Sin --apply sólo lectura. Las fuentes faltantes siguen pendientes.
- Comparación real íntegra de once meses, inversión global, cuatro históricos y resumen mensual: igualdad frente al cálculo anterior. Clockify conserva 548,759 registros y 1,985,612,992 segundos; misma generación 111:12428. Huellas de cierres/correcciones de Facturabilidad y las tres tablas KPI DM idénticas. quick_check ok y sin violaciones FK.
- Once meses: 7.41 s antes / 0.214 s preparados; inversión global 0.007 s, cuatro históricos 0.023 s, resumen mensual 0.009 s. Preparación inicial 14.55 s; reutilización del job 0.368 s. Medidas de servicios con HTTP/caché bloqueados, no pantalla completa ni carga concurrente Genesis. Evidencia en outputs/operational-details-20261129/ y docs/operativa-detalles-persistidos-20261129.md.
- 137 pruebas backend dirigidas en una corrida sin exclusiones y dos E2E nuevos responsive con CSP/filtro de roles aprobados. Ajustados fixtures antiguos al contrato vigente de DB, auditoría ROC y categorías de capacidad; sin tocar referencias congeladas ni cifras. Ruff dirigido, Django check, coherencia de migraciones y mypy de módulos de preparación aprobados.
- Siguiente alcance: contexto completo y orquestación de Operativa, etapas base/inversión/horas de ficha DM, estados de refresco, cerrados legados y servicios de cuentas/proyectos. El lector legado de facturabilidad importada sin consumidores encontrados permanece. Después validar portado/jobs/concurrencia/retención en Genesis. Sin push, despliegue, purga ni activación de permisos/cierres/actualización KPI.

### 30/11/2026 — Contextos de Operativa y fichas DM sin caché de archivos

- Continuación autorizada: OperationalPreparation incorpora ops_page, manager_base y manager_extra sin tablas/migraciones adicionales. Siete selecciones habituales y cuatro fichas DM; histórico e inversión reutilizan las proyecciones anteriores. Los constructores nativos componen con un contenedor temporal aislado por invocación, sin persistencia compartida en RAM o archivos. No cambian cálculos, diseño ni contratos públicos.
- Filtros nuevos y alcances limitados se componen localmente sin publicar desde la petición. Identidad estructurada por servicio/cuenta/proyectos/scope; permisos y ocultación de tarjetas globales conservados, DM sin proyectos visibles mantiene 404. Codec JSON con lista cerrada de esquemas, sin pickle ni imports dinámicos. Se conservan bloques progresivos, CSV y el precalentamiento existente.
- Preparación atómica con candado DB y comprobación de generación, integrada en prepare_known_periods, sync_datastore y warm_portal. Comando prepare_operational_pages --apply disponible; sin --apply sólo lectura. No se usan descargas al preparar. Estados compartidos de refresco siguen pendientes y no deben declararse migrados.
- Cotejo real del 29/11: igualdad completa de Operativa general, ROC, AER, cuenta Aramark, alcance limitado y cuatro fichas DM; sólo marcas de ejecución excluidas. Lecturas preparadas: general 0.103 s, AER 0.083 s, ROC 2.381 s, cuentas/filtros no preparados 0.232–0.354 s y DM 0.005–0.019 s. No son tiempos completos de pantalla ni pruebas concurrentes. ROC conserva una consulta SQL mensual que requiere optimización independiente.
- 132 pruebas backend dirigidas en una corrida y cuatro E2E de escritorio/móvil aprobados, con CSP, servicio, meses, CSV y ausencia de desborde/errores. Ruff dirigido, mypy de dos módulos propios, Django check y migraciones coherentes. No se afirma suite completa. Fuente 111:12428, 548,759 registros Clockify/1,985,612,992 segundos y huellas de cierres/correcciones/KPI intactos; quick_check ok, cero violaciones FK.
- Evidencia del 29/11 conservada en outputs/operational-pages-20261129/; preparación del nuevo día separada en outputs/operational-pages-20261130/. Detalle en docs/operativa-contextos-persistidos-20261130.md. Próximo alcance: estados/coordinación de refrescos, cerrados legados, servicios de cuentas/proyectos; después portado/jobs/concurrencia/retención en Genesis. Sin push, despliegue, purga ni activación de permisos/cierres/actualización KPI.

### 30/11/2026 — Estado y admisión de refrescos compartidos en base

- Continuación solicitada por Héctor: portal 0015 aplicada localmente agrega DashboardRefresh, una fila de coordinación por periodo, no resultados ni cierres. En modo preparado financiero u operativo, estado y admisión dejan de usar archivos; se conservan las interfaces de executive_refresh, endpoints, permisos, CSRF y no-store, y la ruta anterior para instalaciones sin esos modos. Tabla excluida del exportador Genesis.
- Candado breve DB y transacción agrupan solicitudes entre procesos y limitan a dos trabajos activos. UUID por ejecución y transiciones condicionadas impiden que un trabajo vencido/sustituido sobrescriba el estado nuevo. TTL de una hora; estado vencido vuelve a idle y puede reintentarse. Se mantienen contexto de periodo y forzar fuentes. El executor sigue siendo local: no es una cola durable ni la solución de jobs definitiva de Genesis.
- 99 pruebas backend dirigidas en una corrida y dos E2E existentes de carga/fallo aprobadas; no se afirma suite completa. Ensayo adicional con procesos Python independientes y SQLite aislada confirma agrupación y límite compartido. Evidencia outputs/refresh-state-20261130/validation.json; detalle docs/refrescos-persistidos-20261130.md. Ruff dirigido, mypy de dos módulos, Django check y migraciones coherentes.
- Prueba de ciclo contra la base principal revertida sin dejar trabajos ficticios. Fuentes 111:12428, 548,759 registros/1,985,612,992 segundos Clockify y huellas de cierres/correcciones/KPI intactos; quick_check ok, cero violaciones FK. Sin sincronización externa, modificación de .env, push, despliegue o activación de permisos/cierres/actualización KPI.
- Pendiente: contexto completo/resumen comercial de Business Overview, vistas cerradas legadas, servicios restantes de cuentas/proyectos, optimización SQL mensual ROC, runner de jobs y validación PostgreSQL/retención en Genesis. El comando solicitado para viernes 27/11 23:00 usa OPERATIONS_CAPACITY_CUTOFF y sync_datastore --mes 2026-11; limita capacidad/facturabilidad general, no reconstruye Azure/Sheets históricos ni aplica hora al importador ROC, que sólo admite día. No presentar ese comando como un corte horario global.

### 30/11/2026 — Resumen comercial ejecutivo y cotización en base

- Continuación autorizada: la portada ya era un shell con API, no requería persistir otro contexto. Se migra executive_commercial a OperationalPreparation tipo commercial, con el constructor nativo, lector local explícito y mismo periodo/fechas/deduplicación/Confirmed G-H. FinancialPreparation incorpora el resumen al leer sin reescribir sus documentos de costos. Una copia comercial embebida antigua no sustituye la proyección vigente.
- Aplicada portal 0016: CommercialRateSnapshot guarda una observación diaria, su instante y payload íntegro mediante EvidenceDocument. Mismo proveedor, validación de mes actual y vigencia de una hora; sin FX fijo o de otro mes. Su huella/vencimiento invalida el resumen comercial. Descarga separada en sync_commercial_rates --apply; prepare_commercial_results --apply sólo usa fuentes locales. Ambos comandos sin --apply son de sólo lectura. Fuente excluida del exportador Genesis.
- sync_datastore actualiza cotización en lecturas y prepara los periodos comerciales conocidos al terminar; precalentamiento/refresco reutilizan el preparador. En modo DB completo el refresco forzado omite invalidaciones de archivos que esos lectores no consumen; compatibilidad anterior conservada. Se validó y sincronizó cotización pública del 30/11 mediante acceso de red autorizado tras un fallo de conectividad del entorno; no se envían datos empresariales ni se desactiva TLS.
- Cotejo completo de cinco selecciones, incluida anual implícita/explícita, Ene–Sep, Ene–Oct y noviembre: mismos resultados usando la misma cotización; cinco completos. Lecturas de resumen 0.0019–0.0021 s, sin HTTP/caché compartida. La base recibió una sincronización externa respecto a la etapa anterior: se valida la generación actual 111:13355 y se conservan sus 549,151 registros/1,987,156,105 segundos Clockify, documentos financieros, proyecciones operativas ajenas y huellas de cierres/correcciones/KPI. quick_check ok y cero violaciones FK.
- 166 pruebas backend dirigidas en una corrida sin exclusiones y dos E2E nuevos en escritorio/móvil con cambio de periodo, CSP y lecturas publicadas aprobados. Actualizadas expectativas antiguas de resumen operativo de sólo lectura y paso historicos ya existente; sin alterar reglas ni referencias congeladas. Ruff dirigido, mypy de módulos de preparación, Django check, migraciones y diff-check aprobados. No se afirma suite completa. Evidencia outputs/commercial-prepared-20261130/ y docs/comercial-resultados-persistidos-20261130.md.
- Siguiente alcance: cuentas/proyectos, cerrados legados y otros lectores comerciales, antes de retirar el backend general de archivos. Optimización SQL mensual ROC y portado/jobs/concurrencia/retención Genesis pendientes. Sin push, despliegue, purga, modificación de .env ni activación de permisos/cierres/actualización KPI.

### 30/11/2026 — Cuentas, portafolio y dashboard base de proyectos en base

- Continuación autorizada: OperationalPreparation reutilizada para account/account_opps/portfolio/project_base, sin tablas/migraciones nuevas. Constructores nativos, Clockify y Azure locales sin fallback a red/archivos; selecciones nuevas conservan cálculo local sin publicar desde la petición. RPC y cargadores públicos, filtros, permisos y contratos intactos. Lista de hojas local respeta orden de __sheet_ids__ y excluye ese diccionario de los datos tabulares.
- Job descubre catálogo de cuentas y población operativa actual, conserva selecciones previas y publica con candado, transacción y comprobación de generación desde antes de seleccionar. Integrado al final de prepare_known_periods/sync_datastore/precalentamiento. Comando prepare_entity_results --apply [--cuenta ...] [--proyecto ...] disponible; sin --apply sólo lectura. Nuevos IDs no preparados leen el constructor local sin escribir. Plan original y permiso de edición siguen consultándose al responder.
- Preparadas 231 cuentas/231 listas de oportunidades, portafolio de 175 proyectos y 119 dashboards base (118 disponibles). Cotejo completo de tres cuentas y cuatro proyectos, más portafolio independiente con el proveedor nativo, sobre las mismas fuentes locales. Lecturas 0.0011–0.0019 s; no son tiempos de pantalla ni medición PostgreSQL. Evidencia outputs/entities-prepared-20261130/ y docs/cuentas-proyectos-persistidos-20261130.md.
- NSC.001_S1 permanece pendiente: diez coincidencias en Summary publicado 33, de fuentes NSC.001.V.../G.... El lector exige coincidencia única y conserva su error original; no se elige ni combina una fuente ni se cambia el inventario. Detalle en source-issue.json. Es una ambigüedad de identidad, no un cálculo corregido con esta migración.
- 208 pruebas backend dirigidas en una corrida sin exclusiones y cuatro E2E aprobados (resumen preparado de cuenta responsive/búsqueda/enlace con CSP y entrada/refresco existente de proyecto). Consumo por lotes y finanzas aislados en el E2E nuevo; no se afirma matriz visual integral ni suite completa. Campos del plan original ya existentes incorporados a una expectativa antigua de API; sin cambios de reglas/referencias congeladas. Ruff dirigido, mypy de tres módulos, Django check y migraciones coherentes.
- Generación 111:13356, 549,151 registros/1,987,156,105 segundos Clockify y huellas de cierres/correcciones/KPI intactos; quick_check ok, cero violaciones FK. Horas por mes conserva fechas, selección de proyectos, CSV, permisos y regreso; su lector predeterminado y los filtros de proyecto usan fuentes locales. No se replican matrices por filtro.
- Próximo alcance: consumo por lotes de cuenta y altas de oportunidades (la lectura aún puede guardar horas cerradas en BL de MPB; no sustituir esa escritura sin tratar su contrato), otros lectores de pestañas de proyecto, comerciales y cerrados legados. Después retirar backend general, optimizar SQL mensual ROC y validar jobs/portado/concurrencia/retención Genesis. Sin push, despliegue, purga, cambios de .env ni activación de permisos/cierres/actualización KPI.

### 30/11/2026 — Consumos de cuenta y oportunidades sin caché compartida

- Continuación autorizada: tipo account_burns en OperationalPreparation existente, con resultado nativo por proyecto/cuenta, fecha/generación/configuración y publicación atómica. Misma selección de lotes, fechas, horas, respuestas y errores; no se recalculan reglas. Preparación local integrada a prepare_known_periods tras entidades, catálogo y selecciones conocidas; comando prepare_account_consumption --apply disponible, sin --apply sólo lectura. Sin tablas/migraciones nuevas ni escritor durante preparación.
- El lote conserva su guardado histórico de horas cerradas en BL de MPB con repositorio real sin caché, candado DB hojas y candado nativo. Verifica generación y fila/ID/fechas/estado actuales; no sobrescribe valores no negativos. Altas de oportunidades mantienen validación/append/lectura nativos. Ambas acciones espejan la fuente real a snapshots e invalidan proyecciones sólo si cambian; conservan copia válida ante fallo. No se reintenta append ni se finge una transacción distribuida. El efecto lateral GET permanece explícitamente documentado.
- Preparadas 231 cuentas/324 resultados, 229 completas y dos parciales. Beecker: T&M.NYB.001/002/003 sin coincidencia única Clockify; SODIMAC: AER.CSD.001 sin cobertura local suficiente. Errores conservados, no ceros ni proyectos hermanos. Doce lotes reales de Aramark/Nemak/Heineken coinciden íntegramente con el constructor original, con recálculo de horas, red, archivos y escritores reales bloqueados. Lecturas 0.116–0.181 s, no tiempo de página ni concurrencia PostgreSQL.
- 156 pruebas backend dirigidas en una corrida y cinco E2E aprobados: lotes reales con escritor simulado en escritorio/móvil, resumen publicado y actualización existente. Paridad congelada de respuestas/escrituras, fallos, filas cambiadas, invalidación, oportunidades, permisos y Horas por mes/CSV conservados. Ruff dirigido, mypy de dos módulos con imports silenciosos, Django check y migraciones coherentes; mypy global sigue con errores ajenos y no se afirma suite completa.
- Generación 111:13356, 549,151 registros/1,987,156,105 segundos Clockify intactos; snapshots de hojas y huellas de cierres/correcciones/KPI iguales, quick_check ok y cero violaciones FK. Validación sin cambios reales a Sheets. Evidencia outputs/account-batches-prepared-20261130/ y docs/consumos-cuenta-persistidos-20261130.md.
- Próximo alcance: otros lectores de pestañas de proyecto, comerciales y cerrados legados antes de retirar backend general; SQL mensual ROC y portado/jobs/concurrencia/retención Genesis. Pendientes de origen indicados y NSC.001_S1 intactos. Sin push, despliegue, purga, cambios de .env ni activación de permisos/cierres/actualización KPI.

### 30/11/2026 — Lecturas Clockify de proyecto y tareas fuera de las pantallas

- Continuación autorizada: rango, etapas, registros y resumen de tareas usan OperationalPreparation existente (cuatro tipos project_clockify_*), con lectores locales explícitos y los mismos project_rpc/project_views. No se modifican fechas, nomenclaturas S#/CR#, filtros, deduplicación, inversiones ni precisión interna. API, registros RPC internos y permisos conservados. Consulta nueva calcula localmente sin publicar; preparación con candado, comprobación de generación y publicación atómica. Integrada a prepare_known_periods; comando prepare_project_clockify --apply disponible. Sin tablas/migraciones nuevas.
- La validación inicial encontró metadatos de tareas sin sincronizar en los 119 proyectos. Se traslada la descarga bajo demanda a sync_read_sources --tasks-conocidos, activado por sync_datastore en modo DB. Matcher nativo, IDs Clockify deduplicados, cuatro clientes independientes, publicación de listas completas/vacías, fallos conservan copia válida y fecha. sync_catalog permite conservarlas para ese flujo; su modo anterior sigue por defecto. Comando sync_project_tasks --apply para actualización independiente; sin --apply sólo resuelve localmente. La preparación y el GET no consultan proveedores ni archivos, incluso con refresco forzado.
- Sincronizadas mediante GET 410 tareas de 103 proyectos, con acceso de red autorizado tras fallo DNS del entorno restringido. AEC.003_S1 queda sin coincidencia en el catálogo local; no se inventa vínculo. Se renovaron los cortes conocidos: Finanzas 134 s, Operativa 155 s y Comercial 1 s; avisos de origen conservados. Cotización anterior vencida actualizada desde el mismo proveedor público y cinco selecciones comerciales preparadas completas. No cambia política de vigencia ni se modifica dato remoto.
- Preparados 476 bloques para 119 proyectos: rango 82 completos/37 parciales, etapas 26/93, registros 117/2 y tareas 116/3. Etapas históricas ausentes no equivalen a falta de horas o calendario Azure. Dos errores de registros conservados: AER.MCC.005 sin fechas del bloque Azure; NSC.001_S1 sin rango histórico y con ambigüedad previa. Tareas de AEC.003_S1 conserva cuerpo nativo pero preparación parcial por metadatos faltantes.
- Veinte cuerpos completos coinciden con funciones nativas para AMK.008_S5, AMK.009_S3, AMK.004_CR, GPO.004_S3 y AER.NEM.003. Lecturas 0.0012–0.0043 s sin recálculo/red/caché compartida; no son tiempos completos de pantalla. Generación 111:13459 tras añadir tareas; 549,151 registros/1,987,156,105 segundos, snapshots de hojas y huellas de cierres/correcciones/KPI idénticos incluso frente al estado previo a sincronizar tareas. quick_check ok y cero violaciones FK. Evidencia outputs/project-clockify-prepared-20261130/ y docs/proyecto-clockify-persistido-20261130.md.
- 274 pruebas backend dirigidas en una corrida y siete E2E aprobados. Paridad, API/RPC, permisos, publicación, fallos de tareas y refresco; dos nuevos de lectura preparada en escritorio/móvil con CSP y filtros. Una expectativa antigua del E2E de error pasa de 49.86 h a 50 h por redondeo visual ya aprobado, sin tocar cálculos/UI ni referencias congeladas. Ruff dirigido, mypy de cuatro módulos con imports silenciosos, Django check, migraciones y diff-check aprobados; no se afirma suite completa ni aceptación integral Genesis.
- Próximo alcance: dashboard/lectores AER/T&M y sus hojas manuales. AerStore.ensure_sheets puede crear hojas/encabezados incluso al leer; preservar ese contrato y el espejo local de escrituras, no introducir un escritor nulo. También quedan lectores de planeación/recursos, paneles/acciones Azure, comerciales/cerrados legados, SQL mensual ROC y portado/jobs/concurrencia/retención Genesis. Sin push, despliegue, purga, cambios de .env ni activación de permisos/cierres/actualización KPI.

### 30/11/2026 — Corregir límite de parámetros al importar ROC

- Héctor reportó `too many SQL variables` al ejecutar sync_roc_clockify --hasta 2026-11-27. Reproducido contra SQLite real restringida a 999 parámetros con 1,200 observaciones: el SELECT previo a bulk_create enviaba todos los entry_id en un IN. batch_size=250 sólo protegía INSERT, no esa consulta.
- RocEntryQuerySet.bulk_create ahora consulta importaciones previas por lotes acotados al límite declarado por el backend y máximo 1,000. Mantiene proveedor DB de la consulta, mismo conjunto de importaciones afectadas, referencias compartidas/snapshots, evidencia original y transacción completa. No cambia horas, población, clasificación ni reglas; sin migración.
- 78 pruebas backend dirigidas aprobadas en una corrida: límite SQLite efectivo, creación de 1,200 registros, conflictos y upsert entre importaciones, invalidación de ambas revisiones y rollback ante fallo posterior a escribir evidencia/filas, más ROC/sources/resúmenes/categorías. Ruff dirigido y mypy del módulo con imports silenciosos aprobados; no se afirma suite completa.
- Inspección de sólo lectura de la base principal confirma último corte válido ID 7, 01/01–26/11/2026: 82,180 observaciones y 161,325,247 segundos, coincidentes con metadatos. La corrida fallida al 27/11 no dejó una importación publicada. No se ejecutó otra descarga anual, restauración, purga, push ni despliegue. Se puede reintentar el mismo comando con el código corregido.

### 30/11/2026 — Recuperar noviembre de Facturabilidad tras actualizar ROC

- El reintento ROC al 27/11 sí publicó importación 8 con 82,437 registros; la revisión pasó de 111:13459 a 111:13462. Las vistas de detalle exigían Facturabilidad preparada para la generación nueva, pero el comando ROC sólo preparaba su resumen propio. Se conserva la invalidación estricta; no se reutilizan cifras antiguas ni se rellenan ceros. La portada podía calcular el mes con los hechos locales y por eso mostraba 84% mientras el detalle estaba vacío.
- Extraída la misma preparación final de sync_datastore al servicio prepared_refresh y reutilizada al terminar sync_roc_clockify. Orden Finanzas/Operativa/Comercial, mensajes de avance y parciales, fases independientes continúan ante fallo. La preparación ocurre después de guardar la fuente; un error distingue corte ROC guardado de resultados pendientes. Sin cambios de fórmulas, UI, fuentes ni permisos.
- Recuperado noviembre y renovados cortes conocidos desde la base. Se detectó .env con corte 25/11 23:00 frente al 27/11 23:00 de la captura; se prepararon ambas configuraciones mediante override temporal del proceso, sin editar .env. Cotejo nativo: 40 personas, capacidad 5,360 h y global 88.57% al 25; 40 personas, capacidad 6,000 h y global 84.17% al 27 (84% mostrado). Contextos general/área/recurso con datos y sin error mensual. Jobs y servidor deben compartir configuración para futuras actualizaciones.
- 108 pruebas backend dirigidas en una corrida y cuatro E2E aprobados (tres vistas noviembre en escritorio/móvil, CSP y filtro de roles existente). Ruff dirigido, mypy del servicio nuevo con imports silenciosos y Django check; no se afirma suite completa. Evidencia outputs/november-billability-repair-20261130/ y docs/facturabilidad-noviembre-reparacion-20261130.md. Se mantiene el siguiente alcance AER/manuales; sin push, despliegue, purga, cambios de .env ni activación de permisos/cierres/KPI.

### 30/11/2026 — Seguimiento de excepciones financieras y DataRevenue

- A solicitud de Héctor, [seguimiento-excepciones-financieras-20261130.md](seguimiento-excepciones-financieras-20261130.md) registra cinco excepciones particulares en código, su efecto, evidencia y responsabilidades de negocio/técnicas por confirmar. Trasladarlas a configuración auditable queda propuesto; no se modifican reglas ni se dan por asignados responsables nominales.
- El comando `sync_datastore --mes 2026-11` sí incluye Sheets. El registro del usuario confirma 15 hojas guardadas. A las 12:17, las 4,578 filas de DataRevenue importadas de Google coinciden exactamente con la copia local de las 11:59. No se reprodujo un bug de importación ni se determinó la causa histórica del desfase. Estado: actualizado y verificado; no declarar causa raíz corregida.
- Regenerado el reporte Ene–Sep/Ene–Oct del 30/11 y cotejado con Márgenes: 38/39 cuentas, ingresos/costos/márgenes y marcas de parcial iguales. Siete pestañas y fórmulas verificadas sin errores de celda. Evidencia en outputs/finanzas-actualizadas-20261130/. Se conservan pendientes de origen y vínculos Clockify. No hubo cambios remotos, de cálculos, push ni despliegue en esta revisión documental.

### 30/11/2026 — Una tarjeta de costo consumido por proyecto

- A solicitud de Héctor, añadido Costo consumido al panorama IXB/RaaS/SaaS. Una sola tarjeta adicional, USD enteros, icono i, estado de carga y advertencia parcial. Las seis métricas anteriores conservan sus cálculos. Nuevo GET con permisos de proyecto y view_costs; no abre el alcance ni activa controles.
- Reutiliza la selección nativa de registros del bloque y la tarifa de Finanzas extraída sin cambiar su política a resolve_entry_rate. Incluye facturables/no facturables, deduplica IDs y recorta la hora del corte. Sin fecha/tarifa/ID no inventa costo cero. Resultado project_cost en OperationalPreparation, preparado por el job existente y leído localmente sin red/caché compartida/publicación en GET. Sin migraciones nuevas.
- Preparados 119 proyectos por cada corte del 25/27 de noviembre a las 23:00; nueve parciales por corte. Revisión de fuentes intacta y paridad financiera 38/39 cuentas conservada. Pasaron 172 backend dirigidos, siete E2E y 27 Node del alcance indicado; dos fallos previos de texto decimal en ixs_executive.test.mjs documentados, sin regenerar referencias congeladas. Ruff dirigido, mypy nuevo y Django check válidos. Detalle en [proyecto-costo-consumido-20261130.md](proyecto-costo-consumido-20261130.md). Sin push, despliegue ni modificaciones de fuentes/configuración/cierres.

### 30/11/2026 — Presupuesto monetario y saldo por bloque (sustituido)

**Registro histórico de la primera entrega: la captura manual descrita aquí
fue retirada por aclaración posterior de Héctor. Rige el apartado siguiente.**

- Héctor autorizó comenzar por presupuesto aprobado y saldo. Nueva sección Finanzas del proyecto en Ejecutivo IXB/RaaS/SaaS, conservando el panorama y las métricas de horas. Importe de costo aprobado en USD capturado desde un diálogo con fecha y referencia; cambios con motivo e historial. No se infiere de revenue ni se precargan importes.
- Portal 0017 crea ProjectFinancialBudget con revisiones por bloque exacto, autor, fecha y restricciones. Aplicada localmente, sin transformación de tablas existentes. API GET/POST con view_operations de portafolio, view_costs y edit_operations para guardar, CSRF y conflicto de revisión; ninguna escritura remota. La sincronización conserva estos registros.
- Saldo = presupuesto aprobado menos costo consumido. Si el costo está incompleto o falta presupuesto, saldo pendiente; cero explícito sin división por cero. Moneda USD y presentación entera con separadores de miles. Continúa usando el costo existente y su política mensual de tarifas, sin modificar las reglas de salud/EVA/Finanzas.
- 47 backend/E2E dirigidas aprobadas en una corrida, 20 Node de modelo/panorama/runtime y 17 del cliente en sus alcances respectivos. Dos regresiones E2E de paneles completados aprobadas. Ruff dirigido, Django check y coherencia de migraciones correctos; capturas escritorio/móvil revisadas. Detalle y pendientes en [proyecto-presupuesto-financiero-20261130.md](proyecto-presupuesto-financiero-20261130.md). Falta capturar los presupuestos aprobados, y futuras entregas de revenue/margen, detalle por persona/mes y otros gastos. Tabla y permisos deben trasladarse en la integración Genesis. Sin push ni despliegue.

### 30/11/2026 — Presupuesto sólo desde la fuente financiera

- Héctor aclaró que no quiere ingresar presupuestos: extraerlos de Finanzas si vienen en su información. Retirados formulario y POST. GET lee sólo DataRevenue sincronizada, por ID exacto, con fecha de fuente y los permisos financieros previos. No se modifica DataRevenue, no se convierte revenue ni margen comercial en presupuesto de costo.
- La fuente actual de nueve columnas no incluye presupuesto de costo USD. Se muestran presupuesto/saldo no disponibles y el costo consumido existente. Lector preparado para un campo explícito Presupuesto de costo (USD), total por bloque; repeticiones mensuales idénticas se cuentan una vez y conflictos entre importes/oportunidades quedan pendientes. No hay importes particulares ni propagación desde el padre.
- Verificada la tabla manual vacía, revertida sólo nuestra migración local 0017 y retirados modelo/migración sin borrar datos. No queda tabla manual ni diferencia de migraciones. No trasladar aquella captura a Genesis. Documento vigente: [proyecto-presupuesto-financiero-20261130.md](proyecto-presupuesto-financiero-20261130.md).
- 28 backend/E2E dirigidas y 37 Node aprobadas en sus corridas; Ruff, Django check y coherencia de migraciones válidos. Vista escritorio/móvil revisada, sin formulario ni desborde. Lectura real confirma campo ausente sobre copia de las 11:59. Falta que Finanzas publique presupuesto explícito si desea esa comparación. Sin push ni despliegue.

### 30/11/2026 — Nota para Finanzas sobre excepciones y Genesis

- A petición de Héctor, documento de dos páginas para Florencia en outputs/finanzas-excepciones-20261130/. Verifica las cinco excepciones vigentes y el riesgo de mantenerlas sin fechas: Nemak, familias GPO.006/GPO.007, equivalencia Aramark y exclusión global de Viáticos. Una sincronización no retira esas prioridades del código; publicar en Genesis tampoco las sustituye.
- Reportados adicionalmente CrossMargen exclusivo de 2026 y su respaldo al último mes disponible, incluso posterior, distinto de Bandas/rol; Master rates sin histórico de vigencias; alcance PA/DM/.000 y fecha G asumida de servicio. Se documentan para validación, sin cambiar cálculos o asignar responsables nominales. Registro ampliado en seguimiento-excepciones-financieras-20261130.md.
- Fuente local comprobada: 4,578 filas a las 11:59, doce Nemak, GPO.006 aún RPA Bots, una fila Viáticos y cero SP3. No se descargaron proveedores ni modificaron datos. Word renderizado a dos páginas y revisado visualmente. Sin push ni despliegue.

### 30/11/2026 — Instrucciones en Markdown para el archivo de Finanzas

- Héctor pidió enfocar la nota en qué debe mantener Finanzas en su archivo. Entregado outputs/finanzas-excepciones-20261130/ajustes-en-el-archivo-de-finanzas-para-el-dashboard.md: clasificación comercial/operativa, Posadas, exclusión de Viáticos por concepto/venta, IDs y vínculos con validación de Operaciones, vigencias y permanencia de fórmulas.
- Criterios_Dashboard y Vinculos_Proyectos son una propuesta de estructura, no lectores ya conectados. Se explicita que la importación actual no consume esas pestañas y que el equipo técnico debe conectar campos, retirar excepciones y verificar paridad. No se pide duplicar Nemak/SP3 ni sustituir IDs comerciales válidos. Sin cambios de fuentes, cálculos, código, push o despliegue.

### 30/11/2026 — Renovar cortes distintos de Facturabilidad

- Nueva recurrencia reproducida en puerto 8001: fuente 111:13494 tenía noviembre preparado al 25/11, pero el corte 27/11 sólo se había recuperado en una generación anterior. El job seguía únicamente su configuración y no podía descubrir el valor de otros cortes a partir de las firmas. La corrección previa de sync_roc no cubría esa diferencia entre procesos.
- Se guarda el corte como metadato de Facturabilidad conservando las firmas heredadas, y prepare_known_periods renueva todos los pares mes/corte registrados. ContextVar por job y Draft separado por corte, sin mutar .env o settings globales. GET estricto sin descarga/publicación ni reemplazo con datos viejos; reglas y cierres intactos.
- Enero–noviembre recuperados para 25/27 y cotejados con constructor nativo, sin red/caché. Fuentes, horas, correcciones, cierres y KPI idénticos. HTTP real general/área/recurso 200 sin aviso; recurso devuelve 40 personas. Cuatro E2E de sincronización y lectura con cortes distintos aprobadas en escritorio/móvil y CSP; Ruff, mypy dos servicios y Django check válidos. Evidencia y detalle en facturabilidad-cortes-conocidos-20261130.md y outputs/november-billability-known-cuts-20261130/. Sin migración, push o despliegue.

### 30/11/2026 — AER/T&M preparado y confirmación de guardados manuales

- Dashboard, riesgos, acciones y rangos Clockify AER leen resultados `project_aer` con las fuentes locales y los servicios nativos. Preparación final de sincronizaciones y comando `prepare_aer_projects --apply`; sin tablas ni migraciones nuevas. Las nueve hojas manuales AER entran ahora en la sincronización normal.
- Las escrituras conservan su operación real en Sheets bajo bloqueo compartido. Marcador pendiente antes de mutar, confirmación leyendo la fuente y copia local; fallo de confirmación conserva evidencia y bloquea datos obsoletos, sin reintentar altas. Una edición manual invalida sólo contextos dependientes mediante huella de contenido y no deja otra vez pendiente Facturabilidad.
- Conservados explícitamente los efectos nativos de GET: crear/completar hojas y limpiar duplicados de riesgos/acciones. El job sólo los simula; la consulta que los necesita ejecuta el escritor real y confirma la fuente. La copia local carece de AER_Evaluaciones; no se creó remotamente durante la validación. No afirmar cero red en esas consultas de mantenimiento.
- Base real: 17 proyectos, 51 resultados completos y 12 cotejos completos con el constructor original; fuentes, horas, cierres y KPI sin cambios. Evidencia outputs/aer-project-prepared-20261130/validation.json. 413 pruebas backend nativas/API y otra corrida de 152 de preparación/sincronización, más 17 E2E; no se afirma suite completa. Ruff dirigido, mypy de servicios nuevos, Django check, migraciones y diff válidos.
- Siguiente alcance: manuales IXB/RaaS; después Azure/IA y consumidores heredados restantes. PostgreSQL y runner se validan al integrar Genesis. Detalle en [aer-proyectos-persistidos-20261130.md](aer-proyectos-persistidos-20261130.md). Sin cambios de cálculos/interfaz, push, despliegue, `.env`, permisos ni automatismos de cierres/KPI.

### 30/11/2026 — IXB/RaaS: pestañas manuales preparadas y guardados confirmados

- Cliente/acciones, pendientes, recursos, vacaciones/compromisos y comunicados usan `project_ixs` con servicios nativos y fuentes locales. Preparación final de sincronizaciones y comando `prepare_ixs_projects --apply`; incorpora IDs vigentes/conocidos y selecciones anteriores. Sin tablas/migraciones ni cambios de interfaz/cálculos. Las lecturas manuales IXS son independientes del corte de horas, comprobado entre 25/27.
- Las mutaciones reales usan bloqueo compartido, marcador previo y confirmación leyendo la fuente. No hay reintento de altas; un fallo mantiene evidencia y bloquea la copia afectada. Preservados los efectos nativos de GET: encabezados y migración de IXS_Recursos_Asignados con eliminación de esa hoja. El job sólo los simula; no afirmar cero red si el GET requiere mantenimiento.
- Recursos invalida por contenido sus fichas/portafolio/contextos dependientes, incluido AER; conserva Facturabilidad y la revisión global de horas. Se corrigió la firma de la API de borrar acciones IXS: faltaba enviar el proyecto de la ruta junto al UID, sin cambiar el alcance de permisos.
- Incorporada desde Google la hoja IXS_Acciones_Partes que constaba en catálogo pero no en la base: tres filas, sin escritura remota. Ahora la sincronización normal la incluye; una hoja conocida sin importar no se presenta como vacía. Revisión 111:13494 conservada. Tras la incorporación: 493 resultados vigentes/123 IDs, sin parciales, 17 cotejos nativos preparados y cuatro HTTP reales en 8001 idénticos. Horas, cierres, correcciones y KPI intactos durante la validación.
- 567 backend dirigidas en una corrida y 14 E2E aprobadas; guardado/recarga de hito y contacto en escritorio/móvil, CSP y sin desborde. Ruff dirigido, mypy nuevo, Django check, migraciones y diff válidos; no se afirma suite completa. Evidencia outputs/ixs-project-prepared-20261130/ y [detalle de implementación](ixs-proyectos-persistidos-20261130.md).
- Siguiente alcance: paneles/RAID y acciones Azure; luego IA/Drive y consumidores heredados. PostgreSQL/concurrencia/runner esperan a la integración Genesis. Sin `.env`, activación de accesos/cierres/KPI, push ni despliegue.

### 30/11/2026 — Panel Azure y RAID de proyecto preparados

- Panel Azure, Gestión RAID y RAID ejecutivo leen `project_azure` desde copias completas sincronizadas, sin fallback a red/caché de archivos al faltar fuente. Servicios nativos, selección S#/CR#/QA#, campos/relaciones, severidad/top cinco, avance y permisos conservados. Job final de sincronizaciones y `prepare_project_azure --apply`; sin tablas/migraciones ni cambios de frontend/cálculos.
- Actualizar/Sincronizar sigue descargando realmente. Copia de hasta seis horas ante fallos temporales con aviso y fecha, sin esconder 401/403 ni publicar lotes incompletos. El refresco puntual PANEL invalida sus dependencias por marcador propio y conserva Facturabilidad; sync general y altas RAID conservan su invalidación amplia. Alta/opciones/comentarios mantienen operaciones externas nativas; sin datos de prueba enviados a proveedores.
- Avance y CRUD de pendientes confirman la fuente bajo bloqueo, con marcador previo y copia local; falla de confirmación bloquea la lectura afectada. Selector Daily persistido sólo con nombre del proyecto, sin credenciales; bootstrap conserva selección/configuración. Incorporadas las dos filas de Pendientes_Daily que faltaban en la base y añadida a sync normal. GET de avance conserva el mantenimiento real de encabezados si hace falta, fuera del job.
- Revisión 111:13494; 369 resultados/123 IDs, 193 con avisos conservados (57 IDs sin vínculo y 11 selecciones limitadas en panel/RAID). Doce cotejos nativos preparados y tres HTTP 8001 idénticos; horas, cierres, correcciones y KPI intactos durante el cotejo. Evidencia outputs/project-azure-prepared-20261130/.
- 382 backend dirigidas en una corrida y 22 E2E aprobadas en otra; Ruff, mypy nuevo, Django check, migraciones y diff válidos. La prueba de transporte RAID tenía pendiente reconocer la lectura inicial de seguimiento desde Ejecutivo; se ajusta sin cambiar frontend, exigiendo una sincronización forzada adicional. No se afirma suite completa. [Detalle y pendientes](azure-proyectos-persistidos-20261130.md).
- Siguiente alcance: IA/Drive, lectores heredados Daily/riesgos globales/gateway y verificación integral; después PostgreSQL/runner/concurrencia en Genesis. Sin `.env`, push, despliegue, permisos ni automatismos activados.


### 30/11/2026 — Unificar los asistentes con Gemini

- A solicitud de Héctor, los asistentes AER/T&M e IXB/RaaS/SaaS y RAID construyen Gemini desde una fábrica común. Contrato de texto neutral, respuesta/uso/truncamiento normalizados, errores saneados, sin respaldo a Anthropic ni solicitudes nuevas al abrir pantallas. Conservados los RPC y nombres históricos por compatibilidad; claude_client es ahora un alias de Gemini. Retirada la dependencia Anthropic del manifiesto y lockfile, sin desinstalar el entorno local.
- Adaptador opcional al contrato existente de Genesis: DASHBOARD_AI_BACKEND=genesis usa ai_hub.llm, Rol.ANALISIS, modelos_vigentes, Solicitud/Resultado y medir_operacion, exige proveedor Gemini y comparte su clave de entorno. Genesis sólo se inspeccionó; su módulo ya portado todavía debe incorporar el cambio. Sin editar ese repo ni afirmar integración ejecutada.
- Interfaz informa Gemini y las respuestas temporales se separan por modelo. Históricos guardados se conservan. Retirada la estimación fija de precio de Claude para generaciones nuevas: USD pendiente, sin inventar precio Gemini; tokens conservados. No cambian cálculos financieros de proyectos, prompts, selección de fuentes, validación de evidencias ni guardados.
- Pasaron 390 backend dirigidas en una corrida, 41 E2E en otra y 54 Node. Ruff dirigido, mypy de cuatro módulos nuevos, Django check y diff-check aprobados. Referencias congeladas intactas; comparación histórica adapta únicamente marca/modelo/precio retirado explícitamente. No se afirma suite completa ni consulta real Gemini.
- Falta habilitación: el .env del dashboard no declara GEMINI_API_KEY. No se copió ni utilizó la clave declarada en Genesis, no se editó .env ni se enviaron datos a IA. Configurar la clave y validar una consulta real; detalle en [IA con Gemini](ia-gemini-20261130.md).
- La migración de almacenamiento IA/Drive, lectores heredados y validación integral/runner/PostgreSQL en Genesis continúa pendiente. Este cambio de proveedor no retira por sí solo cachés de prompts/respuestas. Sin push, despliegue, permisos ni automatismos activados.


### 30/11/2026 — Panorama: tiempo y pendientes sin subtitulos

- A solicitud de Héctor, las tarjetas Desviación de tiempo y Pendientes de etapas vencidas conservan título/valor/estado y trasladan fechas, desglose por fase y corte a su ayuda. Abre al pasar el ratón por la tarjeta completa, con el icono i, teclado y toque. Ayuda debajo de la tarjeta en escritorio y panel inferior en móvil, sin tapar el número; Escape cierra las ayudas abiertas aunque el foco esté en otra tarjeta. No se modifican cálculos ni se presentan faltantes como cero.
- La explicación de Costo consumido aclara que las horas no facturables usan la misma tarifa de costo aplicable a persona/mes que las facturables. Revisión de price_entries y resolve_entry_rate confirma ese comportamiento existente y costo parcial ante falta de tarifa. No se cambiaron tarifas, selección de horas ni datos.
- 16 E2E dirigidas aprobadas en una corrida, ocho backend de costo consumido y 12 Node del modelo de panorama en sus corridas respectivas. Ruff dirigido y diff-check válidos; capturas 1450/390 inspeccionadas en outputs/project-overview-hover-20261130/. Sin suite completa, escrituras externas, cambios de base, push ni despliegue. Versionados los recursos de esta pantalla para reflejar el ajuste al recargar.


### 30/11/2026 — Desglose del costo consumido por persona/mes

- Clic en el importe abre el detalle con horas facturables/no facturables, tarifa aplicada, fuente, banda/mes, subtotal, total/corte y horas pendientes. Cada fila despliega sus registros Clockify (ID, fecha, actividad, descripción, tags, tipo y costo). Lectura a demanda, reintento, teclado/Escape, retorno de foco y protección ante respuestas tardías; móvil adaptable. Sin nuevas tarjetas, captura manual ni enlaces inventados a Clockify.
- CostBreakdown recoge evidencia en el cálculo nativo, sin cambiar selección, deduplicación, corte ni tarifas. El mismo documento project_cost contiene resumen/detalle; su API original omite registros y el nuevo GET detalle hereda permisos de proyecto/Operativa/view_costs. Identidad de esquema sólo para project_cost, sin invalidar Facturabilidad. Añadido --solo-costos al comando de preparación existente, sin tablas/migraciones. Decorador general respeta únicamente tablas con diseño propio declarado; otras tablas intactas.
- Revisión 111:13494 conservada. Preparados 119 proyectos por corte (sin corte, 25 y 27/11 23:00): 117 calculables, siete parciales y dos errores previos conservados por corte. 234 totales cotejados idénticos frente a los anteriores del 25/27; snapshots/horas/fuentes intactos. HTTP 8001 de AMK.004_CR confirma resumen/detalle 200 y mismo total/corte, 29 filas/147 registros.
- 67 backend dirigidos, 19 E2E en otra corrida y 30 Node en su alcance; no suite completa. Ruff, mypy de los dos servicios de costo, Django check, migraciones y diff válidos. Capturas escritorio/móvil inspeccionadas. Ajustada expectativa de 14 a 15 ayudas por la tarjeta de costo previamente añadida; corregida reapertura al devolver foco tras Escape. [Detalle](proyecto-desglose-costo-20261130.md). Sin datos remotos escritos, .env, push, despliegue, accesos ni automatismos activados.

### 30/11/2026 — IA/Drive y lectores heredados sin caché de archivos

- Prompts personalizados y respuestas temporales pasan a ServiceResult en modo persistido, con TTL, tipos, clave por modelo/instalación y generación de fuentes conservados. Nueva migración portal.0017 aplicada localmente. Daily, formularios de riesgos, gateway Azure y reutilización compartida de Sheets usan base en ese modo; backend anterior sólo con modo compatible desactivado. Sin cambio global de CACHES ni borrado de archivos.
- Historias IA y configuración Drive leen nueve hojas sincronizadas. Guardados conservan las mutaciones externas reales, bloqueo por mutación, marcador previo y confirmación; fallo bloquea la copia afectada, sin reintentar altas. Drive sigue siendo consulta explícita real. La sincronización normal ya incluye las nueve hojas. Importación inicial de sólo lectura aprobada; cero prompts personalizados antiguos encontrados, sin sobrescribir ni imprimir contenidos.
- 78 lecturas nativas completas idénticas en datos locales, sin red/modelo/caché de archivos; revisión 111:13494 conservada y 549,151 registros/1,987,156,105 segundos Clockify intactos. Evidencia outputs/ai-database-20261130/. No se escribieron datos remotos ni se cambiaron cálculos, permisos o cierres.
- 702 pruebas backend en una corrida dirigida y 43 E2E en otra; Ruff dirigido, Django check y migraciones válidos. Mypy de dos servicios con imports silenciosos aprobado; la corrida siguiendo dependencias mantiene 263 errores de tipado en 37 módulos ajenos y no se declara chequeo global aprobado. Captura móvil inspeccionada; no suite completa.
- Este bloque local queda cerrado. Pendientes: revisión integral y portado a Genesis, PostgreSQL/runner/concurrencia y política de retención de resultados caducados; habilitar clave Gemini autorizada y validar consulta real. No se tocó Genesis, .env, tareas de cierre/KPI, push o despliegue. [Detalle y comandos](ia-drive-persistidos-20261130.md).

### 30/11/2026 — Actualizar primero la rama Genesis con UAT

- A petición de Héctor, incorporado `origin/UAT` (`f13d91b`, 61 commits nuevos) en `Integracion_Dashboard_Management`, repositorio `C:/Genesis/genesis`. Merge local `544a507`, padres `ad54aee`/`f13d91b`, sin rebase, push ni despliegue. Se resolvieron 15 conflictos conservando Management y ART/QA Tools, las dependencias y rutas de ambos. ADR propuesto de Management renumerado de 0030 a 0034 por colisión con Presentación de UAT; contenido conservado y enlaces corregidos. OpenAPI regenerado y verificado.
- Los cinco archivos locales previos quedaron restaurados: tres modificaciones y dos archivos nuevos de captura KPI. Cotejo completo de contenido contra el stash original, admitiendo únicamente la actualización documental ya confirmada, aprobado. Respaldo `526c4ab` conservado y rama `codex/genesis-before-uat-20261130` en el HEAD anterior. No se aplicaron migraciones ni se tocaron datos, credenciales o configuración de acceso.
- `uv lock`/`uv sync --locked`, Ruff y formato backend correctos; documentación con 19 comandos/550 enlaces/8 referencias correctos. Tres pruebas de rutas frontend y build Vite local aprobados (variable en PowerShell, porque el script Linux falla con cmd). Once pruebas dirigidas de montaje de ambas apps y captura KPI restaurada aprobadas. Se conserva descubrimiento automático de QA Tools y de Management, además del alcance de tipos/cobertura de ambos; corrección puntual posterior al merge.
- No hay gate global aprobado: falta `make` en Windows; ESLint falla en FilaWorkItem.jsx, mypy informa 28 errores en cinco archivos y las suites amplias se interrumpieron tras fallos, sin declarar cobertura ni suite completa. Guard dirigido muestra imports Google fuera de LLM, comentario de Gmail y catálogo de jobs desfasado; no se debilitaron ni reescribieron pruebas. Estos pendientes se registraron en el tracker de Genesis y requieren atención antes de publicar. La rama de integración conserva `branch=true` y umbral 80, sin rebajar cobertura para aprobar.
- Siguiente paso: corregir/validar la base de integración y portar los avances recientes de este dashboard, incluido el almacenamiento persistido y Gemini. Esta actualización de UAT no significa que dichos avances ya estén portados ni que se haya desplegado Genesis.

### 30/11/2026 — Primer bloque de paridad en Genesis, exclusivo de Management

- A petición de Héctor, trabajo sólo en Integracion_Dashboard_Management. Sin cambios en código de ai_hub, Lin, ART, configuración global ni UAT; sin push/commit o despliegue. Cinco archivos locales previos conservados; sincronizacion.py añade sólo las fuentes y el manejo del histórico descritos aquí sobre los cambios KPI ya existentes. Héctor autorizó adaptar las pruebas y referencias antiguas de Management para las reglas actuales, conservando controles.
- Corregido el lint de exportación de FilaWorkItem sin cambiar su fórmula; tipado del módulo corregido, 386 archivos aprobados. Portadas CrossMargen 2026 y banda del mes trabajado/última anterior del mismo año. Sin sustitución por banda de una persona existente en CrossMargen sin tarifa. 5,952 selecciones persona/mes reales idénticas frente al dashboard, 248 personas y 24 meses de 2025/2026, sin red ni cambios de base. Tarifas exactas por registro y promedios ponderados; fuentes originales intactas.
- CrossMargen y ocho hojas IA entran en sync normal. Ante error de fórmula en Historico_Proyectos se conserva su copia y fecha y sigue visible el fallo, guardando otras hojas válidas; errores de otras hojas conservan la atomicidad anterior. Prueba confirma que DataRevenue puede renovarse sin ocultar el histórico roto. No se ejecutó una sincronización real contra proveedores durante este bloque.
- Management usa Gemini por ai_hub.llm y medir_operacion sin editar esa puerta compartida ni llamar a Anthropic. Modelo central, prompts/contratos compatibles, errores seguros, rechazo de texto incompleto y tokens conservados. Precio USD sin estimación fija, pendiente en interfaz. Respuestas temporales en tabla propia management_airesult con TTL; migración 0012 creada/probada sólo en bases de test, no aplicada a la base existente ni a UAT. Históricos Claude conservados. Falta migrar lectores vivos IA/Drive y validar proveedor real, sin copiar claves.
- Nuevo contrato costos_v2.json de Genesis obtenido ejecutando el dashboard original con el mismo escenario sintético; preservado el contrato histórico y los congelados del origen. Coinciden proyectos, resumen y pantalla de Costos. Una corrida de 72 backend aprobadas y otra de 18 frontend; build local correcto. Ruff/formato, mypy Management, Django check, coherencia de migraciones, documentación y OpenAPI válidos. Evidencia outputs/genesis-rates-20261130/. No suite completa.
- Integración todavía abierta: los reportes generales de Márgenes/Financiera/Ejecutivo requieren portar atribución mensual/compartida, inversión .000, alcance ROC por cuenta y ranking. La comparación amplia mantiene esas diferencias, sin cambiar esperados desde Genesis para hacerla pasar. Próximo bloque: opportunity_cost_scope, investment_accounts y roc_allocation; después corte actualizado en base de desarrollo aislada y resultados preparados/ROC/revisión visual. pnpm gate global se detiene en formato de 185 archivos fuera de este bloque; no se reformatearon otras herramientas ni se bajaron controles. Tareas de cierre/KPI y permisos siguen sin activarse.


### 30/11/2026 — Atribución financiera en Genesis y desglose de oportunidad

- Trabajo en Integracion_Dashboard_Management, sólo Management y contrato OpenAPI/documentación.
  Portadas las reglas vigentes de atribución mensual exclusiva, inversión .000 y ROC por BOT/país;
  solapes o registros sin identificación siguen pendientes. Inventario financiero propio con MPB y
  Summary publicado, sin modificar el inventario de las demás pantallas. Conservadas las excepciones
  comerciales ya confirmadas del origen; no se añadieron registros financieros manuales.
- Márgenes/Financiera/Ejecutivo incorporan los mismos costos por cuenta, inversión, proyectos sin
  ingreso y ranking del dashboard. Detalle por oportunidad usa cuenta/ID/oportunidad/periodo y conserva
  permisos. No vuelve a mostrar todas las personas del padre cuando la tabla es una selección mensual.
  Frontend conserva el detalle bajo demanda, marca asignación pendiente y diferencia total de cuenta
  del promedio general. Sin rediseño ni aceptación visual declarada.
- Referencias nuevas costos_v3.json y opportunity_details.json obtenidas ejecutando el motor y las
  pantallas nativas del origen. V2 conservada: su helper de contrato promediaba oportunidades al filtrar
  una cuenta, distinto de load_margins actual. No se tocaron congelados del origen. Coincidencia completa
  del escenario financiero sintético, incluidos resumen, cuentas, ranking y detalles de Mantenimiento/Otra.
  No equivale a conciliación sobre la base real actualizada, que aún no se ha sincronizado en Genesis.
- 79 backend dirigidas finales y 34 frontend en cinco archivos aprobadas; build Vite local correcto.
  Ruff/formato, mypy Management (395 archivos), Django check, migraciones dry-run, documentación y
  OpenAPI correctos. Evidencia outputs/genesis-rates-20261130/finance-validation.json y XML asociado.
  Corrida amplia previa de 1,742 pruebas tuvo dos fallos: export público AiResult corregido y verificado
  en la corrida dirigida sin cambiar su prueba; paridad antigua de consumo sigue pendiente. No suite
  completa verde. pnpm gate se detiene en Prettier de 185 archivos ajenos después de pasar ESLint.
- Se conserva test_paridad_consumo sin alterar su contrato: aún usa inventario histórico IXB/RaaS y
  metadatos anteriores; el dashboard actual usa Summary. Próximo bloque: población/alcances/consumo
  operativo, alias/CR financieros actuales y después resultados preparados/ROC, lectores IA/Drive,
  corte real en desarrollo aislado y comparación visual. Sin push, despliegue, migración de base existente,
  cambios de credenciales, activación de accesos o cierres/KPI. UAT y otras herramientas intactas.


### 01/12/2026 — Consumo Azure, recuperación de identidades y clasificación ROC en Genesis

- Portada la población anual de IXB/RaaS/SaaS desde Summary publicado (cerrados y CR incluidos),
  manteniendo AER/TYM desde MPB y el lector histórico separado. Burn conserva el inicio del alcance;
  métricas se filtran por periodo. CR con fuente Azure usa rango autoritativo, sin depender de Sheets.
- Compartidos vínculos explícitos y recuperación de proyectos nuevos por ID/nombre único observado
  en los reportes, sin escribir excepciones ni modificar el catálogo. Esto resuelve AEC.003_S1 ausente
  de la lista de proyectos pero presente en las horas. Se conservan conflictos como pendientes y una
  consulta masiva de horas, más una DISTINCT de identidades, con regresiones de ambos lectores.
- Portados alcances financieros Azure, alias CR sin venta propia, equivalencia ROC vigente y guardia
  para que SP#/bolsa sin identidad completa no herede horas del padre. Horas sin tarea del CR declarado
  en DataRevenue se excluyen del padre. Tarifas y contrato financiero v3 conservados.
- operations_v2.json generado por el código nativo, con/sin Summary, tres periodos, corte previo y
  borrador no publicado. Se conservan los archivos históricos y los congelados del origen. Los escenarios
  antiguos de resumen conservan sus cifras y publican sus fuentes como Summary; esto aún no comprueba
  paridad del resumen global de capacidad instalada v3, que sigue pendiente.
- Cotejo real de motores con las mismas fuentes: extracción 33 al 30/11, 693 alcances; población idéntica
  en 118 proyectos del año, 30 de noviembre y 34 de septiembre. 182 consumos y 47,067 selecciones de
  registro idénticos. Hashes de fuentes y de 549,765 registros Clockify coinciden, transacciones SQLite
  de sólo lectura y requests bloqueado. No se importó esa data a Genesis ni se modificó ninguna base.
- Clasificación ROC portada y cotejada en once meses: 2,174 agregados y 74,216 registros, importación
  ROC 9 al 30/11, mismos totales/categorías y conflictos. Servicios sólo clasifica, Billable no sustituye
  actividad. Fuente del cotejo ya excluye residentes/Comida; el clasificador no sustituye la población.
  Faltan persistencia ROC exacta, capacidad/budget y conexión a API/UI; no declarar la pantalla terminada.
- 1771 pruebas backend Management en una corrida final sin slow/e2e/cobertura; Ruff/formato,
  mypy (403 archivos), Django check, migraciones dry-run, documentación y OpenAPI correctos.
  Evidencia outputs/genesis-operations-20261201/validation.json y backend-release.xml. Sin cambios de
  interfaz ni nuevo cotejo visual. Gate global pendiente: make ausente en Windows y formato frontend ajeno.
- Próximo bloque: observaciones ROC con FK o snapshot exacto y planes persistidos, API/UI y después
  capacity_range/installed_capacity_metrics v3, resultados preparados, IA/Drive, Gemini real y revisión
  visual. No duplicar todo Clockify ni inferir membresía ROC desde tags. Sin commit/push, UAT, despliegue,
  .env, importación real, migraciones de la base existente, accesos o cierres/KPI activados.


### 01/12/2026 — Corrección de la sincronización nocturna en el dashboard original

- Cortes manuales o fecha cubierta/observada por Clockify para los cargadores locales
  y la identidad de las preparaciones. La preparación automática no exige un mes nuevo
  todavía sin descargar. Quitado sólo el corte fijo local del 25/11; sin credenciales.
- EVA 3 se prepara antes del resumen consumidor. Catálogo recupera IDs reales con nombre
  único observados en horas, sin asignaciones por cliente/importe. Lecturas y cotización
  independientes; última cotización válida del mes del corte conservada entre jobs.
- sync_dashboard coordina fuentes generales, ROC y una preparación final. Script Windows
  listo para L–V 23:00, sólo vista previa ejecutada; no se instaló ni activó ninguna tarea.
  Cierres EVA/KPI y ACCESS_ENFORCED intactos. Nuevos argumentos --sin-preparar en comandos
  individuales. Mensajes distinguen parciales y costos por calcular.
- 107 pruebas dirigidas aprobadas, Ruff/formato y mypy dirigido (seis servicios, imports
  silenciosos), Django check y migraciones dry-run válidos. Corrida ampliada: 375 aprobadas
  y un fallo previo de exportación ServiceResult a Genesis, sin debilitar su contrato.
- Cotejo real inicial: 16 consumos AER/T&M al 30/11 sin errores y EVA 1 sin error, revisión
  de fuentes conservada. Regeneración local y registro en outputs/nightly-sync-20261201/.
  Los pendientes de vínculos financieros permanecen explícitos. Sin suite global ni HTTP
  del servidor 8001 declarado; no estaba escuchando. Detalle en
  [sincronizacion-nocturna-20261201.md](sincronizacion-nocturna-20261201.md).
- Cambios exclusivos del original. Queda portar estas correcciones a la integración Genesis;
  no se tocó UAT, se hizo push ni se desplegó.

- Terminó la regeneración completa local sin fallos de preparación. Las APIs reales vía
  Django Client de Facturabilidad y por recurso de noviembre y Operativa ROC respondieron
  200; noviembre tiene 40 filas sin errores. Conservados 549,765 registros y 1,989,916,763
  segundos de Clockify. Comercial ya lee cotización válida del 30/11. El catálogo resuelve
  AEC.003; sus tareas siguen rechazadas por Clockify con HTTP 403, ahora distinguido del
  vínculo ausente. No se fabricaron tareas ni se modificaron permisos remotos.

### 01/12/2026 — Revisión con Finanzas en el dashboard original

- A petición de Héctor, aplicados los cambios de la transcripción con Flor:
  Revenue por fecha de servicio, incluyendo Confirmed, conservando facturado
  y cobrado separados; cobranza mantiene su denominador de facturación.
  CrossMargen por mes exacto; mes vacío usa banda histórica, valor inválido
  sigue pendiente. Recalculados cortes financieros conocidos y costos de
  proyecto desde las copias locales. No se rellenaron vínculos faltantes.
- Nueva revisión financiera persistida con estado, nota, actor, fecha y
  evidencia por oportunidad/proyecto/periodo. Permiso review_finance en API
  y presentación; no confundir excepción validada con costo completo.
  Grupo Finanzas preparado sin asignar personas y sin ACCESS_ENFORCED.
  Dirección conserva cifras y asteriscos, sin el diagnóstico interno.
- Grupos Nestlé y Arca en tablas propias, cuentas individuales conservadas,
  costo deduplicado por registro y margen sobre totales; alcance completo
  requerido sobre los miembros. Alias Nestlé MX a Nestle Mexico en catálogo,
  sin cambiar la fuente. Fecha editable dentro de la cuenta y navegación
  con periodo. Migraciones portal.0019/access.0003 aplicadas localmente.
- Panorama por proyecto muestra horas y saldo; fuera el porcentaje de
  desviación de horas y la tarjeta monetaria superior. Bloque financiero
  genérico IXS retirado, desglose de costo conserva consulta voluntaria.
  Alerta de inversión no clasificada, sin reclasificación automática.
- 219 pruebas backend dirigidas en una corrida y 22 E2E en otra aprobadas.
  Ruff, Django check, migraciones dry-run y mypy de cinco archivos con
  imports silenciosos correctos. Mypy siguiendo todas las dependencias y
  dos referencias Node IXS mantienen límites documentados, no suite global.
  Capturas reales de Ejecutivo/Márgenes/Nestlé a 1450/1000/390: HTTP 200,
  sin errores JS ni desborde. Horas Clockify y 149 capturas conservadas.
- Pendientes externos: identificar usuarios de Flor/Shira, vínculo vivo de
  tarifas de Finanzas, contratos/IDs de Aeroméxico, Aramark, Oxxo y FEMSA;
  acordar el cierre inmutable de horas y validar capturas. Topes de horas,
  reparto automático de inversión y migración financiera a Clockify no
  aprobados. Detalle y evidencia en [revision-finanzas-20261201.md](revision-finanzas-20261201.md).
  Trabajo sólo en codex/hector; sin push, cambios en Genesis/UAT ni despliegue.


### 01/12/2026 — Ficha de cuenta y consolidación de países

- Ficha de cuenta: alertas primero, cuatro indicadores sin subtítulos,
  explicaciones accesibles en i, finanzas con USD y costo disponible,
  horas por servicio legibles y estados vacíos compactos. Fuera el avance
  duplicado de consumo; fórmulas, filtros, ventanas y horas/CSV conservados.
- Todas las cuentas reemplaza países de Nestlé y Arca por el consolidado;
  Ver países conserva cuentas individuales y periodo. Normalización estricta
  de marca + país, incluyendo Nestlle, desde catálogo sincronizado y miembros
  explícitos. Ningún cambio de nombres en Sheets ni unión destructiva.
- Revenue sumado, Project IDs únicos y costo por ID de registro Clockify;
  margen sobre totales. Evidencia ausente o valoración contradictoria sigue
  pendiente, nunca se presenta como costo completo. Acceso completo a los
  miembros requerido; no se amplían permisos por agrupar.
- 44 pruebas dirigidas backend/navegador en una corrida aprobadas; refuerzo
  posterior de evidencia ausente validado con 19 pruebas financieras.
  Cinco pruebas Node de modelos de cuenta aprobadas. Capturas reales de
  cuenta y grupo a 1450/1000/390 sin errores JS ni desborde, en
  outputs/account-overview-20261201/. Sólo original, sin push ni despliegue.

- Ajuste visual del desplegable de países: filas directas en la tabla principal, columnas alineadas, jerarquía por fondo/sangría y controles compactos. Conservados orden, filtros, paginación y regreso desde costos. Capturas reales en outputs/account-countries-20261201/. Sin cambios de cálculos.
- Restituido menú de tres puntos en grupo y países: grupo despliega países; países mantienen Abrir cuenta y Ver detalle de costos, con cierre por Escape.

- Ajuste solicitado de distribución: alertas de cuenta con altura acotada y dos
  columnas, oportunidades limitadas a cinco con detalle íntegro disponible,
  paneles secundarios sin estiramiento. Grupos sin enlace de nombre; antigua
  página consolidada redirige a Todas las cuentas conservando periodo.
- Restituida tarjeta Pendientes de costo en Márgenes para lectores sin permiso
  de revisión; sólo conteo ya entregado por API, sin habilitar diagnósticos ni
  escrituras. Cinco tarjetas llenan el ancho. Capturas reales a tres anchos en
  outputs/account-layout-20261201 sin errores JS ni desborde.
- Corrida ampliada: 40 aprobadas y siete fallos de test_margenes previos a este
  ajuste (esperan decimales y opportunity-method). No se alteraron sus cálculos
  ni expectativas para ocultarlos. No se declara suite completa aprobada.
- Verificación final del alcance visual: 25 pruebas de cuentas aprobadas; dos de cinco tarjetas sin permiso de revisión aprobadas en corrida separada, escritorio y móvil. El mock de estas últimas se corrigió para cubrir URLs sin query.

- Corrección por indicación de Héctor: revisión financiera respeta ACCESS_ENFORCED. Apagado, funciones y diagnósticos locales disponibles; encendido, review_finance y alcance obligatorios. Diez pruebas financieras aprobadas, incluidos permisos activos y CSRF. Sin activar controles ni modificar Genesis.
- Pulido de Márgenes: glosario dentro de #margins alineado con tabla, un solo indicador de despliegue, definiciones sin contradicción y encabezados de orden sin apariencia de formulario. Dos pruebas de navegador ampliadas (teclado, ancho y despliegue) aprobadas; capturas con datos reales a 1450/1000/390 sin errores JS ni desborde en outputs/margins-polish-20261201. Sin cambios de cálculo.

- Solicitud de Héctor: retirados Actualizar costos y ambos Actualizar resumen
  en Finanzas. Eliminados handlers del frontend; carga inicial, filtros de fecha,
  exportación y seguimiento de preparaciones existentes conservados.
- Navegación Oportunidades/Proyectos como selector segmentado: activo morado
  con aria-current, inactivo enlazable, foco visible y adaptación móvil. Mismo
  componente en ambas pantallas, sin cambiar URLs ni periodo.
- Capturas de disposición en outputs/financial-tabs-20261201. Márgenes sin
  errores/desborde; Costos mostró error de consulta por conexión a Google OAuth
  no disponible en el entorno de verificación, no se declara cotejo real de sus
  cifras. Pruebas de navegador con fuentes controladas verifican carga y pestañas.

- Presentación financiera pedida por Flor/Héctor: miles enteros con coma y
  sufijo k ($1,000 k y $500 k), sin M/B; redondeo sólo visual y menores a mil
  en USD enteros. Alineados formateadores JS/plantillas y explicaciones.
  Importes negativos y faltantes conservan signo/Pendiente. Sin cambiar cálculos.
- Alerta IXS de horas excedidas con icono, título, acción y cantidad separada;
  no son días ni hay reclasificación automática. Capturas de tres anchos en
  outputs/finance-review-20261201/project-*.png; validación dirigida de formato
  Node aprobada (11 casos). La corrida amplia de test_executive_redesign
  conserva cuatro fallos anteriores (fixture DB y reglas antiguas de revenue/
  mes futuro), que no se alteraron para hacerla pasar.
- Periodo financiero de cuenta integrado compacto dentro de la cabecera, reemplaza Corte y elimina bloque separado. Un formulario, mismos parámetros GET, fechas y regreso; tres anchos verificados con pruebas de navegador.

- Pulido integral de cards de cuenta solicitado por Héctor: jerarquía numérica,
  encabezados y espaciado coherentes, Finanzas en panel propio, gráficas con
  encabezados alineados, listas NPS/oportunidades equilibradas y tabla de
  proyectos con separadores suaves. Decisiones sin subtítulo repetido.
  Sin nuevos KPIs ni cambios de fuentes/cálculos. Trece pruebas E2E de cuenta
  en una corrida aprobadas; tres capturas reales 1450/1000/390, sin errores JS
  ni desborde, en outputs/account-cards-20261201/. Sin despliegue.

- Rediseño de Horas por mes: filtros y selector de proyectos en panel,
  resumen en tres tarjetas, tabla con encabezado/proyecto/total fijos en
  escritorio, ceros atenuados y pendientes distinguibles. Ayuda desplegable,
  fechas legibles, horas enteras sólo en presentación; CSV/cálculos intactos.
  Dieciocho pruebas backend/E2E aprobadas en una corrida y tres Node de
  selección. Capturas con fuentes controladas a 1450/1000/390 en
  outputs/account-hours-20261201/. Permisos, CSV y regreso conservados.

- Entrega de revisión para Flor: 20 capturas actuales de Finanzas/Cuentas, estados desplegados, horas y desgloses. PNG + galería HTML en outputs/revision-flor-20261201 y ZIP outputs/revision-finanzas-cuentas-flor-2026-12-01.zip (validado). Fuentes reales sincronizadas locales, sin Google ni cambios de datos de negocio; incluye mensajes parciales existentes. No se declara conciliación cerrada ni despliegue.

- Márgenes: botón Columnas arriba a la derecha, ocho importes/indicadores
  opcionales, cuenta y acciones fijos, selección persistida en navegador y
  Mostrar todas. Visibilidad sólo de tabla principal; colspans de desgloses
  ajustados y tablas de personas intactas. Sin cambiar cifras ni fuentes.
  Pulidos toolbar, encabezados fijos y filas. Cuatro E2E aprobados: escritorio/
  móvil, persistencia, selección y desgloses. Capturas reales en
  outputs/margins-columns-20261201. Sin despliegue.
- Barra de Márgenes compactada: búsqueda/Columnas alineados a 44 px, chevron de apertura y conteo de oportunidades retirado visualmente (conservado sólo para accesibilidad). Cuatro pruebas E2E de columnas/layout aprobadas.
- Regla visual reafirmada por Héctor: verde favorable, rojo desfavorable, amarillo precaución; sin uso decorativo. Márgenes vendidos neutros, desviación por signo y pendientes amarillos sólo cuando existen. Seis pruebas de estado/layout en escritorio y móvil aprobadas.

- Nuevo diseño analítico de cuenta: horas a la izquierda con comparación
  Consumidas/Plan por servicio, distribución en mosaico y estados en dona
  ampliada/leyenda. Derecha apilada para aprovechar altura, móvil una columna.
  Paleta neutra por servicio; exceso rojo, completado verde y suspensión
  precaución. Conservados sumas, filtros y ventanas. Trece E2E aprobadas;
  capturas reales en outputs/account-cards-20261201, tres anchos sin errores
  JS ni desborde. Sin despliegue.
- Filtro financiero de cabecera refinado: bloque integrado neutro con calendario, fechas agrupadas y botón de aplicar alineado. Tres pruebas de navegador y capturas reales en tres anchos sin desborde ni errores JS; mismos parámetros GET y funcionalidad.
- Modal Backlog: Pipeline omitido sólo en presentación, misma etapa de origen. Encabezados en español, fechas dd/mm/aaaa con orden conservado por ISO, filtros etiquetados, tabla con scroll y orden por botones accesibles. Doce E2E de cuenta aprobadas incluyendo dos anchos con filtro/etapa limpia y estado vacío. Captura real en outputs/backlog-dialog-20261201. Sin cambiar fuentes ni reglas.

- Estilo de Costos replicado por solicitud en cards de Márgenes, resumen de
  cuenta y Finanzas: iconos grandes a la izquierda, tipografía/cifras alineadas
  y curva suave inferior. Neutros morado/azul, colores semánticos sólo para
  estados; eliminado borde verde decorativo de satisfacción. Sin nuevos
  subtítulos ni cálculos. Veintiuna E2E aprobadas en una corrida; seis capturas
  reales a tres anchos sin errores JS/desborde en outputs/shared-cards-20261201.

### 02/12/2026 — Descarga ROC con conteo inconsistente

- Error reportado: noviembre devolvió 6,664 registros frente a 6,663 anunciados.
  No hay evidencia suficiente para atribuirlo a una modificación concreta en
  Clockify; un reporte que cambia durante la paginación puede producirlo.
- La descarga reintenta exclusivamente el mes inconsistente, desde su primera
  página, hasta tres intentos. Descarta los registros del intento rechazado;
  comprueba también cambios del total anunciado entre páginas. Conserva los
  controles de IDs, páginas repetidas y rango de fechas.
- El reemplazo anual sigue siendo transaccional y ocurre después de verificar
  todos los meses. Si persiste la discrepancia, conserva la importación ROC
  anterior y devuelve CommandError legible. No acepta diferencias de conteo.
- Validación: 21 pruebas de tests/portal/test_roc_clockify.py en una corrida y
  Ruff de los tres archivos afectados aprobados. Sin nueva sincronización real,
  cambios de cálculos, despliegue ni modificaciones a Genesis.
- Los avisos de Clockify_Vinculos e IXS_Recursos_Asignados provienen de la
  sincronización de Sheets, separada de ROC: las hojas ausentes se omiten y se
  retira su snapshot previo si existía. Este ajuste no modifica esa conducta.
- Investigación posterior solicitada: dos descargas reales de noviembre y
  un resumen independiente coinciden en 6,678 IDs y 12,600,556 segundos.
  Frente al reporte guardado del 01/12 a las 17:15 UTC hay 184 IDs nuevos,
  16 retirados y un intervalo modificado. Fuente cambiante comprobada;
  concurrencia durante el fallo original probable, no demostrable sin sus
  respuestas por página. Evidencia y límites en
  docs/diagnostico-roc-conteo-20261202.md. Consultas de solo lectura.

### 02/12/2026 — Descubrimiento de fuentes para EVA Account Profitability

- Héctor solicita primero identificar información y accesos faltantes. Nueva
  navegación prevista: Portafolio, Cuenta y Proyecto, sustituyendo el acceso
  actual señalado como filtro de cuentas. No se modificaron pantallas ni reglas.
- Reutilizable: Clockify local, CrossMargen, Bandas/rol, Master rates, catálogo
  operativo, DataRevenue y vistas de costos/márgenes con su trazabilidad y
  pendientes actuales. El margen vendido actual procede de DataRevenue; no
  acredita que se haya integrado la calculadora comercial original.
- La copia local de DataRevenue tiene nueve columnas; no aporta presupuesto
  de costo monetario explícito. Proyectos/MPB contienen horas y fechas operativas,
  que no sustituyen la línea base financiera aprobada. ProjectOriginalPlan
  tiene cero versiones y conserva fechas/etapas, no un KO financiero completo.
- Accesos por solicitar: calculadora comercial aprobada, SOW/ODC y anexos,
  calculadora operativa, KO original aprobado, cambios de alcance/presupuesto,
  estimaciones vigentes de trabajo/costo para terminar y fuentes de licencias,
  bonos, otros costos e inversiones con aprobación y criterio de asignación.
- Transversal: catálogo oficial de IDs de cuenta, oportunidad y proyecto,
  correspondencias con bloques S#/CR#, cuenta/país y servicio; fechas, versiones,
  moneda/tipo de cambio, responsable, evidencia de aprobación y vigencia.
  Confirmar reconocimiento de revenue, distribución de costos compartidos y
  distinción de inversión comercial/operativa sin duplicar el costo de horas.
- Pedir originales con datos estructurados en solo lectura, incluida la cuenta
  técnica y fuentes enlazadas; si viven en EVA/Genesis, identificar sus tablas o
  API. Piloto propuesto: un proyecto con sus fuentes completas y preferentemente
  un cambio autorizado. Ningún dato faltante se presenta como cero. El saldo
  Budget menos Burn no acredita una estimación vigente del trabajo por terminar.

### 02/12/2026 — Front de EVA Account Profitability en revisión

- Autorizado por Héctor avanzar con el front y las fuentes disponibles. Rutas
  nuevas /rentabilidad/, /rentabilidad/cuenta/ y /rentabilidad/proyecto/.
  Portafolio, cuenta y proyecto con navegación y periodo conservado, búsqueda,
  columnas, fuentes/pendientes y comparación comercial/SOW/operativa/KO/real/
  proyección. Acceso desde la barra y desde Operativa reemplazando su selector
  de cuenta; las pantallas anteriores y Horas por mes siguen accesibles.
- Reutilizados los servicios de cuentas, costos, márgenes y agrupación actuales.
  Nestlé/Arca conservan consolidado y países desplegados en la misma tabla.
  Importes USD en miles enteros, sin M ni decimales; iconos, tonos y tarjetas
  coherentes con el diseño aprobado. No se agregaron registros de negocio.
- Adaptador de lectura con view_costs y alcance; cifras globales sólo con alcance
  total. Conexión de las columnas financieras de CostSummary/ProjectCost al
  lector financiero existente: en modo persistente lee la base y no Google.
  Nombres/servicios se enriquecen sólo para las filas ya autorizadas.
- Mensual, acumulado y anual reutilizan rangos vigentes. Ciclo requiere fechas
  completas y únicas de MPB para todos los proyectos seleccionados, sin heredar
  fechas del padre ni sustituirlo silenciosamente por un año. Se conserva el
  límite de rango existente. Si faltan fechas, conserva la selección anterior y
  explica el pendiente. Estas fechas operativas no se presentan como KO aprobado.
- Calculadoras, SOW, KO financiero, cambios autorizados, licencias/otros costos,
  reparto comercial/operativo de inversión y proyección continúan por integrar.
  .000 se identifica sin descontarla dos veces. Contribución neta pendiente.
  Costo cero con pendientes se muestra como desconocido en el contrato nuevo;
  no se presenta como margen confirmado de 100%. Un cero completo se conserva.
  No cambia cálculos originales ni los históricos; el margen vendido sigue
  identificado como referencia de DataRevenue hasta obtener la calculadora.
- Validación final dirigida: 34 pruebas backend/navegador en una corrida
  (test_profitability_front de portal y e2e, más test_margins_api); cinco Node,
  Ruff de archivos afectados y manage.py check aprobados. Navegador a
  1450/1000/390, con filtros, navegación, diálogo, países y pendientes. No se
  declara ejecutada la suite completa.
- Capturas de fuentes controladas en outputs/profitability-front-20261202/ y
  capturas locales reales live-*.png. La lectura real devolvió 41 cuentas;
  portafolio, Aramark y AMK.004 cargaron sin error JS ni desborde global.
  AMK.004 conserva un 502 en el desglose de costo por fuentes/preparación
  incompletas; se muestra como consulta parcial. No se declara conciliación
  cerrada. Captura real con conexiones SQLite de sólo lectura y preparación
  automática deshabilitada únicamente en ese proceso de comprobación.
- Trabajo en el dashboard original. Sin modificar Genesis, activar accesos,
  desplegar, hacer commit ni push. Las nuevas pantallas esperan revisión visual.
- Regresión adicional de Operativa en corridas separadas: tres pruebas de
  estructura, servicio y navegación, y tres de cabecera a 1450/900/390 aprobadas.
  Expectativas del antiguo selector de cuenta adaptadas al enlace solicitado;
  conserva filtro de servicio, historial y ausencia de desborde.

### 02/12/2026 — Rentabilidad pertenece a Operativa

- Corrección explícita de Héctor: no agregar una sección principal de
  Rentabilidad. Retirado su enlace de la barra global; permanecen Resumen
  ejecutivo, Operativa y Comercial. Portafolio/cuenta/proyecto marcan Operativa
  como activa y su ruta de navegación empieza con el regreso a Operativa.
- Rutas vigentes: /operativa/cuentas/, /operativa/cuentas/estado/ y
  /operativa/cuentas/proyecto/. El acceso existente en Operativa usa la primera.
  Los enlaces anteriores /rentabilidad/ redirigen conservando cuenta, proyecto
  y periodo. Se mantienen las tres vistas internas y sus fuentes/cálculos.

### 02/12/2026 — Catálogo Clientes de Panel Scrum

- Héctor incorporó la lista oficial y renombró la pestaña a Clientes. Lectura
  real de Panel Scrum Master: encabezado Cliente y 377 nombres válidos, sin
  duplicados tras la normalización existente. La hoja sólo aporta nombres;
  no aporta IDs oficiales de cuenta ni relaciones cuenta/proyecto/país.
- Clientes se incluye en STORED_SHEETS y en las fuentes del catálogo. Las
  siguientes sincronizaciones normales de hojas y catálogos la incorporan.
  Se conservan las reglas actuales de normalización y los alias manuales.
- Importación local de esa lista en una transacción, usando las demás copias
  de fuentes existentes para conservar el catálogo: 229 a 467 clientes,
  238 nuevos. Verificados los 806 vínculos de proyectos y los 230 alias
  anteriores, sin cambios de asociación ni bajas. Sin avisos de encabezados.
  Respaldo previo en tmp/backups/clientes-catalogo-20261203T033954Z.json.
- La lista amplía el catálogo; no genera proyectos, ingresos, costos ni
  cuentas con actividad financiera. Las correspondencias con los IDs de las
  fuentes y los documentos comerciales/operativos siguen por completar.
- Validación dirigida: 18 pruebas de test_catalogs y test_sheet_store en una
  corrida; Ruff de los cuatro archivos afectados aprobado. Sin cambios de
  cálculos, accesos, Genesis, despliegue ni push.

### 02/12/2026 — Limpieza y punto de control en codex/hector

- Petición explícita de Héctor: limpiar temporales y guardar los cambios
  acumulados en su rama. Retirados 105 archivos (2,249,302 bytes): auxiliares
  de migración/captura ya ejecutados, logs y reportes regenerables de outputs,
  bytecode, debug.log y la configuración vacía de VS Code. Selección por
  archivo, comprobando referencias antes de borrar. Ningún código en uso,
  documento de conciliación, entrega para Florencia ni respaldo fue borrado.
- outputs/ y debug.log quedan excluidos de Git. Se conservan localmente las
  capturas y entregables de revisión, los datos, tmp/backups/, la caché y los
  archivos ajenos protegidos. docs/README.md enlaza los pendientes vigentes.
  No se cambia lógica funcional ni reglas de cálculo en esta limpieza.
- Punto de control de los cambios acumulados, no versión declarada estable:
  la suite de servidor sin E2E terminó en 4,117 aprobadas y 68 fallidas en
  una corrida. Incluye diferencias de contratos congelados, accesos a base
  sin fixture y fallos de conciliación/ROC; no se regeneraron los contratos
  para hacerlos pasar. Una prueba de estáticos falló al guardar en la ruta
  temporal larga de Windows. Detalle local: tmp/cleanup-backend-tests.log.
- Node: 522 aprobadas y seis fallidas de 528; afectan presentación/redondeos
  y el recorrido de dependencias que interpreta un sufijo de versión como
  parte del nombre del archivo. Ruff: 31 incidencias. mypy de pages.py:
  261 errores en 38 archivos importados. Resultados completos en
  tmp/cleanup-{node-tests,ruff,mypy}.log. Son pendientes observados en los
  cambios acumulados antes de cerrar este punto de control.
- Comprobación de Django y migraciones aprobada. Pruebas dirigidas de
  navegador: 13 aprobadas de portafolio/cuenta/proyecto, países, tarjetas y
  selector de columnas. Chromium se ejecutó desde su instalación existente;
  la primera ejecución no lo encontró por la ruta temporal del sandbox.
  No equivale a una suite E2E completa. Sin despliegue ni push a ninguna rama.

### 02/12/2026 — Recuperación tras importar Clientes

- Héctor observa Facturabilidad/Capacidad pendientes, indicadores de Operativa
  cargando y EVA-04 vacío. Causa comprobada: la importación puntual de Clientes
  incrementó la revisión de fuentes de 111:18762 a 111:18763, pero no ejecutó
  después la preparación derivada. Los informes anteriores permanecieron en
  la base; la lectura estricta descartó su versión anterior. Las fuentes de
  Clockify, Bandas/rol, ROC y DataRevenue permanecen presentes.
- El servidor de 127.0.0.1:8001 usa el corte explícito
  2026-12-01T23:00:00-06:00, mientras que un proceso sin esa variable usa
  otro corte. Recuperación con el mismo corte del servidor: Operativa,
  capacidad, facturabilidad de noviembre/diciembre, pantallas por servicio y
  cortes anteriores preparados correctamente desde fuentes locales. No se
  cambia la firma ni se etiquetan resultados anteriores como actuales.
- Comprobación real: EVA-04 vuelve a mostrar 133 procesos; Facturabilidad de
  diciembre devuelve 49.28% sin errores. Operativa devuelve 27 proyectos,
  55,928 h de Budget, 38,746 h de Burn y 17,181 h de ETC en su presentación
  entera, sin bloques pendientes. Cada cifra conserva su fórmula y corte.
- Pendientes reales de EVA-04: seis procesos sin coincidencia de horas en
  ROC.EST.ECA/ROC.EST.CLI y un límite no disponible para Garantía/GPO.001.
  Se mantienen sin balance, no como ceros confirmados ni datos inventados.
- Si no hay preparación EVA-04 para las fuentes y mes consultados, la API
  ahora explica ese pendiente; antes devolvía available=false sin motivo y
  la pantalla sólo mostraba «Solo lectura». No se recalcula al consultar.
- Validación: 30 pruebas de portal/navegador en una corrida y Ruff de los
  tres archivos afectados aprobados. Comprobación real de EVA-04 y Operativa
  a 1450 y 390 px, sin errores JS, indicadores cargando ni desborde global.
  Evidencia local en tmp/preparation-recovery-20261202/. La preparación del
  resto de periodos y fichas se registra en tmp/rebuild-matching-web-cutoff.log.
- Toda publicación puntual de fuentes debe terminar con prepared_refresh,
  usando el corte de la instancia que consulta. Los comandos habituales de
  sincronización ya incluyen esa fase; la omisión fue en la importación
  manual de Clientes. El commit 068f081 y la limpieza se hicieron solamente
  en C:/beecker_dashboard, codex/hector; sin tocar Genesis/UAT ni hacer push.
- La reconstrucción secuencial del resto de periodos terminó con
  «Fin. Errores: []». Comercial quedó preparado; Finanzas y Operativa
  conservan pendientes de fuentes concretas (bandas/vínculos, algunas
  fichas/etapas y RAID), sin presentarlos como preparación completa.
  Se verifican por separado las cuatro secciones reportadas por Héctor.

### 02/12/2026 — Aislamiento de las fuentes nuevas de Rentabilidad

- Decisión explícita de Héctor: EVA Account Profitability es una integración
  nueva con fuentes propias; sus importaciones no deben afectar las pantallas
  actuales. Esta sección sustituye la decisión anterior de añadir Clientes
  al catálogo compartido y exigir la preparación global tras esa importación.
- Nueva app apps/profitability, con tablas propias SourceSnapshot y Account.
  Clientes conserva filas originales, procedencia, huella y versión propia.
  Los UUID son identidades internas; el ID oficial sigue vacío hasta recibir
  una fuente que lo aporte. No se deducen vínculos por similitud de nombres.
- Clientes sale de STORED_SHEETS y CLIENT_COLUMNS. Las lecturas/escrituras
  compatibles de esa hoja se dirigen al almacén nuevo, sin modificar
  DataRevision ni los catálogos existentes. La sincronización de fuentes
  nuevas tampoco guarda el catálogo global de pestañas. Un error en una
  fuente nueva conserva su última copia válida, marca el pendiente propio y
  no aborta la publicación de hojas existentes. Las fuentes actuales siguen
  invalidando sus resultados como antes: no se desactiva su control de versión.
- Comando independiente: python manage.py sync_profitability_sources. El
  sync_datastore habitual también importa las fuentes nuevas, pero en su
  almacenamiento separado; sus pasos normales de las fuentes existentes se
  conservan. Las próximas fuentes de calculadoras/SOW/KO deben registrarse
  con su validador y tablas en este módulo, sin escribir el catálogo original.
- Migración profitability.0001_initial aplicada sólo a la base local. Comando
  explícito isolate_profitability_sources --apply para separar la importación
  anterior de forma transaccional y con respaldo previo. Resultado real:
  377 clientes propios de Rentabilidad, catálogo original restituido a 229,
  806 vínculos de proyecto y alias manuales conservados. Respaldo en
  tmp/backups/profitability-isolation-20261203T045052164744Z.json.
- La API de Rentabilidad publica client_catalog con identidades y versión
  propias, filtradas por alcance; el diálogo de fuentes identifica este
  catálogo. Las cifras antiguas se reutilizan como referencia de lectura,
  sin escribirlas desde las fuentes nuevas. El mapeo a IDs oficiales y las
  fuentes comerciales/operativas completas siguen pendientes.
- Verificación real de sync_profitability_sources contra Google: revisión
  original 111:18763 conservada, versión propia 1, 377 nombres. Comparadas
  las respuestas completas de EVA-04, Facturabilidad y Operativa antes y
  después: idénticas. No fue necesario reconstruir sus informes.
- Validación dirigida: 68 pruebas backend en una corrida; 12 de navegador
  en otra (incluye importar Clientes y recargar EVA-04 sin perder su informe);
  cinco Node, Ruff de archivos afectados, Django check y comprobación de
  migraciones aprobados. No es una declaración de suite completa. Evidencia
  local tmp/profitability-isolation-*.log. Sin modificar Genesis/UAT, push
  ni nuevo commit; las correcciones de esta sesión permanecen en codex/hector.

### 08/12/2026 — Alcance temporal de Planilla Máster y tarifas

- Héctor limita la nueva integración a cálculos desde el 01/01/2026 y los
  ejercicios siguientes. Se conservan las fuentes e informes históricos
  existentes. La importación de Planilla Máster aún no está implementada.
- Altas y cambios previos sirven como antecedentes para resolver quién
  estaba activo y qué banda tenía al iniciar 2026; no se excluye a una persona
  por haber ingresado antes de ese año. Reingresos conservan sus periodos.
- Las tarifas deben conservar su ejercicio de vigencia. Agregar un nuevo
  año no debe revalorar los costos de años anteriores. Los importes sin
  confirmar y las inconsistencias del histórico siguen pendientes.
- Alcance documentado en docs/llenado-de-la-base.md. No se modifican
  cálculos, consultas, fuentes ni resultados preparados en este ajuste.

### 08/12/2026 — Importación local de Planilla Máster

- Héctor autoriza importar la Planilla. Migración
  profitability.0002_workforce_import aplicada: WorkforcePerson,
  EmploymentPeriod y WorkforceChange. Snapshot con revisión propia y
  namespace por archivo, sin tocar las tablas ni revisión del catálogo
  operativo. Conserva los cuatro inputs originales y sus filas de origen.
- Configuración independiente PLANILLA_MASTER_SPREADSHEET_ID, registrada
  sólo en el .env local y documentada sin valor en .env.example. El cliente
  Python usa scopes de Sheets de sólo lectura y no tiene caché compartida.
- Comando sync_workforce, con --dry-run y --spreadsheet-id opcionales.
  Valida todas las pestañas antes de publicar en una transacción. Lecturas
  fallidas conservan el último conjunto válido con su error. Filas retiradas
  quedan como ausentes; no se eliminan los antecedentes ni los reingresos.
- sync_dashboard ejecuta la importación cuando está configurada y conserva
  los errores sin impedir preparar los demás dominios. No se activa una
  tarea Windows ni se modifica ACCESS_ENFORCED. Los comandos antiguos de
  fuentes mantienen su alcance.
- Importación real: 212 identidades contando antecedentes, 205 periodos
  laborales (63 vigentes y 142 bajas), 118 periodos con intersección desde
  2026 para 114 personas distintas. Esas 114 personas tienen vínculo único
  a Clockify, incluidos los 63 vigentes. Se usan nombres completos y los
  alias ya establecidos; las coincidencias ambiguas nunca se asignan.
- Cambios: 111 fechados y 5 en pausa/cancelados/en proceso, sin fecha efectiva
  inventada. Persisten dos discrepancias de banda vigente/histórico y dos
  movimientos con puesto incompleto. No se calculan tarifas ni se sustituye
  la banda de un periodo anterior por la actual.
- Segunda lectura real: revisión propia 1 y mismos conteos, sin duplicados.
  Controles antes/después: revisión original 111:19799, catálogos, vínculos,
  conteos de Clockify y metadatos de hojas idénticos. Ninguna preparación
  operativa o financiera anterior eliminada. Evidencia agregada, sin nombres,
  en tmp/workforce-import-control-20261208.json y
  tmp/workforce-import-verification-20261208.json.
- Validación final dirigida: 62 pruebas backend en una corrida, Ruff de la
  importación/comando nocturno, Django check, ausencia de migraciones pendientes
  de generar y git diff --check aprobados. No equivale a suite completa ni a
  conciliación de costos con esta fuente. La revisión amplia de settings/base.py
  sigue señalando la línea larga preexistente de DASHBOARD_AI_BACKEND; el
  ajuste de configuración de esta importación no modifica esa línea.
- Siguiente fase: resolver tarifas/discrepancias y habilitar el consumo de
  esta fuente para el módulo nuevo. Los informes actuales conservan sus
  lectores y cálculos. Sin commit, push, cambios en Genesis ni despliegue.

### 08/12/2026 — Estimación por Planilla conectada al proyecto

- Rentabilidad muestra Costo operativo estimado por proyecto y persona,
  separado del costo financiero y del GM publicado. El resto del dashboard
  conserva sus lectores, fórmulas, cierres y permisos. No se modifica el margen
  de cuentas/portafolio con una estimación parcial ni se presenta un forecast.
- Nueva AnnualRateSchedule, migración 0003 aplicada. Captura explícita del
  ejercicio con import_workforce_rates --year 2026; 12 bandas guardadas,
  revisión 1, comprobada idempotente. No se copia una tarifa de otro año.
- El resolvedor usa periodos laborales y eventos efectivos de Planilla,
  conservando reingresos. Banda anterior de un movimiento sólo sirve como
  antecedente si no existe un cambio intermedio sin resolver. Contradicciones,
  fechas sin prueba y aumentos no ejecutados no se convierten en tarifas.
- Endpoint profitability/project-workforce con view_costs, alcance de cuenta
  y Project ID exacto. Evidencia de horas desde tablas locales y selección
  compartida de proyecto/tarea/fecha/ROC-país. Si falta una preparación
  financiera, ejecuta sólo el selector en un borrador aislado en memoria:
  no publica ni guarda resultados financieros ni consulta servicios externos.
- Desglose por persona, mes, banda, tarifa anual/revisión y fila de origen.
  API con traza por entry_id, horas sin valorar y motivos. Cálculo decimal
  y corte operativo respetado. Las referencias financieras conservan sus
  importes; la estimación no usa su costo como sustituto ante datos faltantes.
- El módulo nuevo acota el acumulado y selector de año desde 2026. Los
  históricos de las pantallas originales permanecen disponibles.
- Piloto real AMK.015/Aramark: 256 registros, 275.493333 h consideradas,
  249 registros valorados, USD 2,755.84 disponibles y 7 h pendientes por
  banda histórica sin evidencia. Resultado parcial, sin marcarlo completo.
  Revisión original y conteos de preparaciones financieras/operativas iguales
  antes y después de la consulta. AMK.004_CR no se inventa como alias:
  el inventario actual de esa cuenta ofrece AMK.004 y ROC.AMK.004.
- Resta resolver las tarifas e históricos pendientes y completar las fuentes
  originales/KO/forecast del requerimiento general de Gera. La estimación
  operativa por Planilla se conecta en esta fase al detalle del proyecto.
- Validación dirigida final: 84 pruebas backend en una corrida; 7 de navegador
  en otra (1450, 1000 y 390 px, CSP, teclado, pendientes y sin desborde global);
  5 Node. Ruff de archivos de esta fase, Django check, migraciones y
  git diff --check aprobados. Captura de proyecto inspeccionada. No se
  declara suite completa. El GM financiero parcial lleva asterisco y queda
  neutro cuando positivo; no se marca como sano por faltar costos.
- Para actualizar sólo las tarifas cuando Finanzas complete bandas de 2026,
  sincronizar su hoja y repetir import_workforce_rates --year 2026. El año
  sigue siendo explícito; no se etiquetan automáticamente las tarifas de
  enero como de un nuevo ejercicio. Trabajo local, sin commit ni push.

### 08/12/2026 — Recuperación de Facturabilidad noviembre/diciembre

- Héctor observa tarjetas vacías y filas con ceros. Las horas sí están en la
  base; faltaban proyecciones con revisión 111:19799 para los cortes actuales.
  Las preparaciones anteriores pertenecían a otras revisiones/cortes y la
  lectura estricta las descartaba correctamente. No se reutilizan como si
  fueran actuales ni se cambia la firma de los informes.
- Recuperadas las fuentes mensuales desde datos locales para noviembre y
  diciembre, con corte automático y los cortes explícitos 01/12 y 07/12 a las
  23:00. Comprobados cierres FacturabilityClose y correcciones antes/después:
  idénticos; revisión original conservada. Las fuentes no se descargan ni
  modifican. Control agregado en tmp/facturability-recovery-20261208.json.
- prepared_refresh publica ahora Facturabilidad antes de Finanzas y de las
  familias operativas más largas. prepare_known_facturability_cuts incluye
  meses recién sincronizados y el corte actual, priorizándolos y preservando
  los cortes explícitos anteriores. La publicación mensual no depende de
  EVA/inversión y los errores independientes siguen reportándose.
- prepare_operational_details incorpora --facturability-only para recuperar
  estos resultados sin reconstruir otros dominios. Los campos de un mes con
  error se muestran con guiones en la tabla; un cero confirmado se conserva.
- Verificación real en 127.0.0.1:8001: noviembre 88.77%, diciembre 57.09%
  en el corte automático actual. Tarjetas de diciembre: 38% fijo, 31% variable,
  57% global en su presentación entera. Sin avisos de preparación pendiente,
  errores JS ni desborde global a 1450 y 390 px. Capturas locales en
  tmp/facturability-recovery-20261208/.
- Validación dirigida: 75 pruebas backend en una corrida, 2 de navegador en
  otra para los cortes conocidos y las tres vistas, Ruff de archivos afectados
  y Django check aprobados. No es una declaración de suite completa. Las
  fórmulas y cierres de enero a octubre no se modifican. Sin commit, push,
  cambios en Genesis ni despliegue.

### 08/12/2026 — Concentrado operativo de Rentabilidad

- Héctor enlaza Resumen!A3:AJ de Guía de Control de Proyectos a la pestaña
  Estimacion_operativa de Panel Scrum y autoriza continuar la integración.
  Se incorpora como fuente propia; nunca entra a los catálogos ni a la
  revisión general ni sustituye las horas de Azure/Clockify de las vistas
  originales. La sincronización normal y sync_profitability_sources la leen.
- Migración profitability.0004 aplicada: OperationalEstimateImport y Row.
  Importaciones versionadas e idempotentes, con matriz original y campos
  tipados, errores por campo y coordenadas. Preservar revisiones anteriores
  no significa acreditar KO original o aprobación.
- Importación real revisión 1: 152 filas, 151 Project IDs únicos, 52 filas
  con fechas de 2026 en adelante o pendientes temporales por aclarar.
  AMK.015: Budget 1006 h, Burn 24 h, ETC 982 h, fila 142. No mezclar su Burn
  con el consumo de Clockify actualizado ni tomar ETC como forecast.
- AMK.012_CR en filas 78 y 137 conserva ambas versiones; el consolidado queda
  pendiente, sin elegir el número de calculadora mayor ni sumar cantidades.
  Los 22 errores de celdas del origen se guardan como pendientes por campo.
  Budget válido sigue disponible si el error es de otro campo.
- Nuevo endpoint profitability/operational-estimates con permisos de costos
  y cuenta; cruce por nombre exacto o alias de cuenta ya registrado, Project
  ID exacto, sin herencia por bloque padre ni agrupación de países implícita.
- Cuenta y proyecto muestran Estimación operativa: Budget, Burn/ETC de la
  fuente, inversiones Ops/Com/PRD en horas y origen. Sin prorratear por mes,
  convertir horas a USD, sumar inversiones al costo existente ni modificar
  cálculos financieros. La UI reutiliza los componentes y colores vigentes.
- Control real antes/después: revisión general, catálogos, Clockify,
  preparaciones y cierres originales conservados. Segunda lectura idéntica
  mantiene revisión 1. Registro: tmp/operational-estimates-import-20261208.json.
- Verificada la API local con AMK.015 y el duplicado, y el navegador real con
  1006 h, 24 h y 982 h: sin errores JS ni desborde global. Validación dirigida:
  88 backend, 10 navegador y 5 Node, cada alcance en su propia corrida; Ruff,
  Django check y migraciones aprobados. No es una suite completa.
- Pendientes: confirmar la fila oficial del duplicado, errores del origen,
  presupuesto inicial aprobado, desglose operativo por recursos y forecast
  de trabajo restante. Sin commit, push, cambios en Genesis ni despliegue.

### 08/12/2026 — Referencia comercial del extracto disponible

- Héctor autoriza avanzar con lo comercial y confirma que sólo se dispone
  de DataRevenue. Sus enlaces de origen y el de Backlog devuelven 403 a la
  cuenta técnica; no se configura una API de HubSpot ni se afirma acceso al
  master completo. Se usa la copia local válida del extracto existente.
- Migración profitability.0005 aplicada: CommercialImport/Row y fuente
  independiente Comercial:DataRevenue, con revisiones originales, campos
  tipados y coordenadas. No modifica DataRevenue, catálogos ni revisiones
  de informes compartidos. Primera captura revisión 1: 1614 filas
  reconocidas, 193 agrupaciones de cuenta/nombre de oportunidad, desde 2026.
  El ID oficial de CRM continúa ausente; no se inventa uno con el nombre.
- Se conservan horas vendidas y margen reportados por fila. Horas mensuales
  repetidas no se suman; la fuente no acredita aún su granularidad. H es
  revenue reportado, no precio original de venta. Precio/moneda originales,
  costo comercial, descuentos y KO aprobado permanecen nulos/pendientes.
- Nuevo endpoint profitability/commercial con permisos de costos/cuenta y
  cruce exacto de Project ID. Un margen consistente de oportunidad única y
  proyecto único puede aparecer como referencia parcial en el P&L nuevo.
  No promedia conflictos ni asigna una venta completa a bloques compartidos.
- Cuenta y proyecto incorporan Referencia comercial con datos, filas,
  revisión y enlace. El proyecto puede consultarla aunque no haya ejecución
  disponible, conservando costos/horas reales pendientes. Sin cambios de
  navegación ni cálculos de las pantallas anteriores.
- Hallazgos reales: 61 filas con Project ID pendiente y 42 filas con margen
  superior a 100%, preservadas con aviso. AMK.012_CR vincula
  ARA-CHL-ROC-010: margen 40.8% y 77 horas reportadas. AMK.014 tiene una
  oportunidad compartida; su margen no se traslada al proyecto. AMK.015
  no aparece por ID exacto y muestra el vínculo pendiente, sin heredar venta.
- sync_profitability_commercial captura sólo la copia local. sync_dashboard
  lo llama tras fuentes generales y continúa con ROC/preparación si falla.
  Segunda captura idéntica mantiene revisión 1 y fecha de fuente original
  08/12 09:14 México. Una actualización sin captura impide usar la copia
  comercial antigua como vigente. No se habilitan tareas Windows.
- Control real: fuente DataRevenue, revisión compartida, catálogos,
  Clockify, preparaciones y cierres idénticos antes/después. Registro:
  tmp/commercial-reference-import-20261208.json. Navegador real AMK.012_CR
  y AMK.015 sin errores JS ni desborde; escritorio/móvil verificados.
- Validación dirigida: 117 backend en una corrida, 14 navegador en otra y
  5 Node; Ruff, Django check y migraciones aprobados. No es suite completa.
  Pendientes: campos del CRM no presentes en el extracto, vínculos/errores,
  granularidad de horas, KO original y forecast. Sin commit, push, Genesis
  ni despliegue.

### 08/12/2026 — Presupuesto, consumo y revisión visual de Rentabilidad

- Héctor autoriza avanzar con las fuentes disponibles y mejorar las tres
  vistas, retirando subtítulos. Trabajo limitado al módulo nuevo en Operativa.
- `ControlSnapshot` (migración 0006 aplicada) conserva un control preparado
  propio. Cruza cuenta/Project ID entre concentrado, DataRevenue, inventario
  Azure y Clockify local. Firma de fuentes, tarifas y corte; idempotencia y
  rechazo de generaciones mezcladas. Comando `prepare_profitability_control`
  y llamada independiente al final de `sync_dashboard`.
- Presupuesto vigente frente a horas acumuladas desde 2026, con saldo/exceso
  sólo al completar cobertura. No acredita KO original ni convierte ETC en
  proyección. No suma presupuestos repetidos o padre/bloque sin validación;
  deduplica horas y costo por entry_id y señala discrepancias.
- Consolidación disponible por cuenta y portafolio; se excluyen del subtotal
  las partidas ambiguas y se conserva la marca parcial. El costo estimado por
  Planilla no sustituye el financiero. Horas completas con tarifas pendientes
  conservan el saldo y señalan el costo parcial.
- Fuentes y pendientes reúne búsqueda, responsables, origen y accesos a los
  proyectos. La estimación por persona despliega registros Clockify, fecha,
  tarea, duración y fila de tarifa, vinculados al grupo exacto de la persona.
  La consulta admite proyectos acreditados por las fuentes nuevas sin exigir
  fila financiera; mantiene permisos, coincidencia exacta y control de revisión.
- Diseño: cifras e iconos con mayor jerarquía, espaciado consistente, navegación
  activa clara, tablas y paneles adaptables. Subtítulos y notas explicativas
  pasan a ayudas por hover, foco o toque. Se mantienen estados y errores; el
  verde/rojo/amarillo sólo expresa condición, nunca decoración. USD sin decimales.
- Preparación real: 201 relaciones cuenta/proyecto y 44 presupuestos
  consolidables; 14 excesos confirmados, un presupuesto duplicado y 6 IDs de
  alcance posiblemente superpuesto. AMK.015: 1006 h de Budget, 275 h consumidas,
  731 h de saldo en presentación entera. Costo disponible USD 2755.84, parcial
  por 7 h sin banda histórica acreditada. Venta original y forecast pendientes.
- Control `tmp/profitability-control-20261208.json`: revisión 111:19799,
  hojas, catálogos, 552814 registros Clockify y sus segundos, cierres y KPI DM
  idénticos antes/después; preparaciones anteriores conservadas. Repetir el
  comando no crea una nueva versión sin cambios de fuentes.
- Validación dirigida: 138 backend en una corrida, 20 navegador en otra y
  5 Node; Ruff de archivos afectados, Django check y migraciones aprobados.
  No es suite completa. Vistas reales de portafolio, Aramark y AMK.015 sin
  errores JS ni desborde a 1450 y 390 px; pruebas de navegador también a 1000.
  Capturas: `tmp/profitability-controls-real-20261208/`.
- Pendientes de datos: KO aprobado/cambios, detalle presupuestado por recurso,
  campos comerciales ausentes, contrato SOW/ODC y trabajo/costo por terminar.
  Sin commit, push, cambios en Genesis, UAT ni despliegue.

### 14/12/2026 — Totales incompletos en los lotes Clockify de EVA

- Héctor reporta AttributeError al ejecutar sync_dashboard: una respuesta de
  detalle contiene totals[0] nulo. La lectura de .get sin validar el elemento
  escapaba de la recuperación de lotes y abortaba sync_datastore.
- inventory_hour_batch valida forma de totals, primer elemento y conteo entero
  no negativo antes de usarlo. Totales nulos, ausentes o inválidos rechazan el
  lote y conservan la lectura individual por proyecto/rango, sin certificar cero.
  La comprobación individual de proyectos vacíos comparte esa validación y
  exige segundos explícitos iguales a cero. Registros de detalle no objeto
  también se rechazan con el mismo mecanismo, sin capturar AttributeError global.
- Sin cambiar cálculos, fuentes, históricos, KPI DM, cierres o el año de alcance
  de Rentabilidad. No se reejecutó la sincronización remota completa; se conserva
  el inventario previamente publicado y las fases ya confirmadas del intento.
- Validación: 22 casos nuevos de respuesta incompleta, fallback con rango exacto,
  denegación 403, página posterior inválida y conservación de otro mes válido.
  Corrida dirigida inicial 50 pruebas aprobadas; regresión separada de inventario,
  Summary, sincronización nocturna y Clockify general: 112 aprobadas. No sumar
  ambas como suite completa. Ruff, Django check y diff check aprobados.
  Sin commit, push, despliegue ni cambios en Genesis.

### 09/12/2026 — Fuentes y pendientes en columnas

- A petición de Héctor, el modal de Rentabilidad presenta pendientes a la
  izquierda y fuentes a la derecha, con tarjetas desplegables en dos columnas
  en escritorio. Aumenta el ancho útil; en móvil se apilan sin desborde.
  Se mantienen búsqueda, alcance por proyecto, origen, estados y cierre.
- Cambio limitado a presentación en main.js y profitability.css. Pruebas
  dirigidas de flujo y controles: 13 E2E aprobadas; se verifica distribución
  por coordenadas a 1450/1000/390, apertura de fuente y cierre por Escape.
  Capturas: outputs/source-dialog-columns-20261209. Sin cambios de datos,
  cálculos, permisos, Genesis, commit ni push.

### 09/12/2026 — Subtítulos y definiciones de indicadores

- Héctor pide retirar subtítulos de las tarjetas y apartados de KPIs DM y
  mejorar los glosarios con lenguaje ejecutivo. Se retiran del encabezado,
  tarjetas, filtros, históricos, gráfica y grupos del glosario. Los avisos de
  información faltante permanecen visibles; las explicaciones pasan a ayudas
  por ratón/foco/toque, con cierre por Escape. Fuente y fecha real de captura
  siguen consultables en Origen y actualización del glosario.
- Definiciones KPI verificadas contra kpi_dm_store, kpi_quarterly y
  period_summary: C es cumplimiento del presupuesto de horas (≤100%), no
  margen financiero ni porcentaje de sobrecosto. T incluye desviación cero;
  pendientes conservan TP y no se acreditan como cumplidos. Las rachas cuentan
  meses en los umbrales existentes y no exigen meses consecutivos. El corte
  guardado conserva su fecha real y el cierre de referencia lunes–jueves.
- Glosario de márgenes y diccionario central distinguen ingreso del periodo,
  facturado/cobrado sin sumar dos veces, margen vendido como referencia,
  costo disponible parcial y margen real frente a proyección al cierre.
  Se aclara pp con ejemplo y se incorporan TP/T/C de KPIs DM al diccionario.
  Fecha editorial 09/12/2026. También se retiran subtítulos del parcial de
  glosario ejecutivo. No cambia ninguna fórmula, fuente financiera ni captura.
- Validación dirigida: 27 pruebas backend, 21 de navegador y 5 Node en sus
  respectivas corridas. Se corrigen expectativas de presentación antiguas:
  fecha editorial del diccionario, nombre publicado Revenue operado y rango
  anual explícito en la prueba que exige las doce columnas mensuales.
  Añadida comprobación de foco/click/Escape sin alterar valores KPI.
- Capturas de escritorio/móvil revisadas en outputs/kpi-glossary-review-20261209
  y tmp/design/kpi-saved; glosario financiero en tmp/design/margins-glossary.
  Sin modificar datos, permisos, automatizaciones, Genesis, commit o push.

### 09/12/2026 — Revisión de avance para la sesión con Gerardo

- Héctor pide revisar avance, riesgos y datos faltantes antes de la sesión y
  mejorar Inversión identificada, Estimación operativa y Referencia comercial.
  Alcance limitado a Rentabilidad bajo Operativa; no cambian cálculos financieros.
- Auditoría local: Clientes 377 nombres activos, aún sin ID externo oficial;
  Planilla importada, 158 personas vinculadas y 54 sin vínculo único Clockify
  (esto no prueba que las 54 tengan consumo en reportes); tarifas anuales 2026.
  Concentrado operativo revisión 2: 52 filas/51 IDs dentro del alcance temporal.
  DataRevenue revisión 2 disponible: 1,613 filas/191 agrupaciones comerciales
  de cuenta y oportunidad dentro del alcance; 59 filas con Project ID pendiente.
- Caso comprobado de la captura: el concentrado dice Heineken y la cuenta
  financiera Heineken Mexico. Sin alias confirmado no se enlazan sus filas:
  0 proyectos operativos en la consulta exacta frente a 39 oportunidades
  comerciales. Confirmar identidad y país con Gerardo/DM; no crear un alias
  sólo para llenar la pantalla ni mezclar automáticamente cuentas de países.
- Se prepara únicamente el control local vigente, sin descargar fuentes ni
  tocar informes anteriores. Corte 09/12, revisión compartida 111:20844 intacta:
  201 relaciones cuenta/proyecto, 50 con presupuesto informado y 44 elegibles
  para consolidar; 6 IDs con posible solapamiento padre/bloque y 1 presupuesto
  duplicado. 14 excesos confirmados; 34 relaciones con costo parcial por
  bandas/históricos/tarifas. Los conteos de pendientes pueden superponerse.
- AMK.015 permite mostrar presupuesto vigente de 1006 h, consumo 283 h y saldo
  723 h en presentación entera. El costo continúa parcial por evidencia de
  banda histórica; el presupuesto vigente no acredita el KO inicial aprobado.

#### Qué se puede mostrar y qué queda pendiente

| Requerimiento de Gerardo | Avance comprobado | Trabajo o dato pendiente |
| --- | --- | --- |
| Portafolio, cuenta y proyecto | Navegación, filtros mensual/acumulado/anual/ciclo desde 2026, cifras financieras existentes y acceso a origen. | La tabla usa cuentas con evidencia financiera; el catálogo de 377 nombres no garantiza cobertura ni mapeo oficial de todas ellas. |
| Vendido frente a ejecución | Referencia de margen/horas de DataRevenue, ejecución Clockify, estimación operativa y control de presupuestos. | Precio y moneda originales, costo comercial, descuentos, ID oficial de oportunidad, granularidad de horas y aprobación de la venta. |
| Presupuesto inicial y cambios | Concentrado operativo versionado y presupuesto vigente por ID. | Línea base aprobada al KO y cambios autorizados con fecha, versión, recursos/roles, horas y tarifas; confirmar duplicados y alcances padre/sprint/CR. |
| Proyección al cierre | Campos pendientes identificados; ETC del concentrado se conserva como dato de fuente. | Estimación del DM de horas/recursos/costo por terminar y revenue esperado al cierre. No convertir Budget menos Burn en forecast. |
| Resultado completo y conciliación | Costos disponibles deduplicados; inversión .000 identificada e incluida una sola vez. | Licencias, bonos/otros costos, fechas/monedas, asignación de partidas compartidas y separación aprobada de inversión comercial/operativa. |
| Una fuente oficial por cifra | Origen, filas, revisiones y pendientes consultables; costo financiero separado de estimación estándar por Planilla. | Acordar la fuente oficial de cada concepto y resolver IDs/alias e históricos de banda. Completar comparación de calculadoras/SOW/KO/real/proyección con esos datos. |

#### Preguntas concretas para la sesión

1. ¿Quién mantiene la venta original aprobada por proyecto: precio/moneda,
   horas, costo, margen, descuentos y el ID oficial de la oportunidad?
2. ¿Dónde podemos leer el presupuesto del KO inicial y cada cambio autorizado,
   con sus fechas, roles/recursos, horas y tarifas? ¿Qué fila es la oficial en
   AMK.012_CR y cómo se distinguen padre, sprint y CR sin duplicar presupuesto?
3. ¿Qué fuente mantendrán los DMs con el trabajo y costo por terminar y el
   ingreso esperado al cierre? ¿Quién lo valida y con qué frecuencia?
4. ¿Florencia puede indicar la fuente de licencias, bonos y otros costos por
   proyecto/periodo, y la clasificación de inversiones y partidas compartidas?
5. ¿Quién valida los IDs y equivalencias cuenta/proyecto/país, empezando por
   Heineken frente a Heineken Mexico, y los vínculos comerciales pendientes?
6. ¿Con Cinthya confirmamos la banda vigente en las fechas sin histórico para
   completar los costos de 2026? Tarifas anuales estándar y costo financiero
   deben conservar propósitos separados hasta acordar la fuente por concepto.

- Frontend: inversión en franja compacta con importe/USD/estado; vacío operativo
  con motivo desplegable; comercial con búsqueda, páginas de 8 oportunidades,
  proyectos en etiquetas y evidencia en fila expandible de ancho completo.
  Múltiples horas se presentan como valores por confirmar, conservando cada
  valor en el detalle sin sumar, promediar ni elegir uno. Vista móvil en bloques
  legibles, sin scroll horizontal del documento ni subtítulos permanentes.
- Validación: 23 E2E en una corrida dirigida (flujo, comercial, operativo,
  controles y referencias largas a 1450/1000/390); 5 pruebas Node aprobadas.
  Capturas revisadas en outputs/gera-review-20261209; datos de pruebas en las
  capturas, auditoría de datos reales en audit.json y control-current.json.
  Sin commit, push, cambios en Genesis, despliegue ni mensajes enviados.

### 09/12/2026 — Almacenamiento nocturno pendiente para Genesis

- Limpieza posterior autorizada por Héctor: retirados 2,163 archivos
  regenerables (8,984,922,722 bytes), limitados a exportaciones JSONL de
  ensayo y capturas PNG identificadas dentro de tmp. Rutas absolutas validadas,
  sin atravesar enlaces ni tocar fuentes, CSV, credenciales o la base activa.
- La revisión automática rechazó borrar los cuatro respaldos SQLite antiguos
  por la protección explícita de AGENTS.md sobre tmp/backups. Esos archivos
  permanecen intactos; falta aprobación específica de la excepción.
  El ZIP storage-before-dedup-20261128.sqlite3.zip se conserva y pasó CRC completo.
- Conteos de Clockify/ROC/extracciones/cierres/KPI/preparaciones, segundos
  Clockify y tamaño de la base idénticos antes/después; Django check aprobado.
  Intentos HTTP locales de Operativa y Rentabilidad agotaron el tiempo de espera;
  no se afirma una verificación visual de navegador en esta limpieza.
  Registro: outputs/local-cleanup-20261209/{manifest,result,verification}.json.
- No existía generación de copias completas en la actualización nocturna para
  desactivar. Se conserva el respaldo del comando manual de aislamiento de
  fuentes, que es una protección de migración y no se llama desde sync_dashboard.

- Héctor requiere que la sincronización laboral a las 23:00 no acumule copias
  completas ni versiones ilimitadas en el servidor. Revisión sólo de lectura:
  SQLite 2.63 GB; tmp 37.03 GB, incluyendo 21.24 GB en 119 archivos de respaldos.
  El comando sync_dashboard no genera respaldos completos por ejecución.
- La base comprime y deduplica documentos iguales: 25,499 documentos suman
  558,273,199 bytes comprimidos frente a 7,733,011,653 bytes originales.
  El contenido variable de AzureWorkItem suma 1,116,437,423 bytes; incluye
  229,135 filas vigentes, no son todos históricos eliminables. Estas sumas de
  contenido no equivalen a ocupación física de tablas e índices.
- No existe retención automática general. Se observaron 36 extracciones EVA,
  132 preparaciones financieras y 36,309 operativas. Falta separar y depurar
  versiones recalculables sin romper consultas por corte, referencias de
  documentos, cierres aprobados, planes originales ni recuperación ante fallos.
- Requisito documentado en ejecucion-programada.md: excluir artefactos locales
  del despliegue, retención y archivado según dependencias, rotación y vigilancia
  de espacio. PostgreSQL por sí solo no resuelve crecimiento ilimitado.
- Sin eliminar archivos/datos, VACUUM, cambios de cálculos, tareas habilitadas,
  commit, push ni modificaciones en Genesis. Auditoría no equivale a depuración.

### 09/12/2026 — Optimización de la actualización de fuentes

- Héctor autoriza ROC incremental, reducir consultas repetidas EVA y mostrar
  tiempos/progreso, manteniendo cálculos y verificaciones históricas.
- Diagnóstico real del 09/12: Clockify general 106896 registros/7 meses/109
  peticiones en 594.4 s; inventario 456 proyectos/695 bloques/1290 consultas
  Clockify en 564.11 s. El rechazo de Tasks es AEC.003, no un reintento 403.
- ROC CLI incremental por defecto, con `--completa` para descarga anual explícita.
  Migración portal.0020 aplicada: evidencia remota mensual en RocClockifyMonth,
  separada de inclusiones locales confirmadas. Totales y distribución remotos
  verificados antes de reutilizar; meses abiertos/nuevos/corte distinto/cambio
  de Clockify general requieren detalle. Se revisa detalle al cumplir 7 días,
  incluyendo metadatos que mantengan totales. Publicación de evidencia y corte
  anual atómica; errores conservan el corte anterior y no adelantan la verificación.
- Un resumen remoto no verificable conserva la ruta de detalle completo, sin
  acreditar reutilización posterior. Conteos inestables reintentan sólo el mes
  afectado hasta tres veces. --completa invalida checkpoints de transporte
  anteriores, conservando documentos y observaciones históricas.
- EVA agrupa los proyectos/meses sin cobertura local (máximo 100 IDs/lote,
  3 conexiones). Mantiene recorte exacto por fechas/proyecto y las reglas
  existentes de asignación, tareas y ausencia de datos. Falla de lote vuelve
  a lectura individual. Coalescencia de detalle/tareas idénticas sólo en memoria
  del job, sin recuperar cachés persistentes externas. El mes actual se reutiliza
  sólo tras sincronización general correcta del mismo día; la fecha se conserva.
- sync_dashboard, sync_datastore y prepared_refresh imprimen tiempos por fase,
  total y fallos; Clockify imprime mes/registros/duración; Summary muestra avance
  de Azure/lotes/métricas. La salida tiene flush para consolas y archivos.
- Reproducción de evidencia publicada: 456 proyectos y 695 bloques, cero
  diferencias en cifras/estados comparados. Peticiones de detalle: 1290 originales
  frente a 71 de lotes + 133 individuales + 5 verificaciones de cero en
  reproducción. Los proyectos vacíos requieren confirmar el cero por alcance
  individual para no confundir un rechazo de permisos con ausencia de horas.
  Prueba real: dos
  proyectos/julio 2024, 1 lote frente a 2 lecturas y mismas 28 observaciones.
- ROC real enero/febrero: 14425 registros; primera lectura 51.367 s/16 peticiones
  de detalle, segunda 10.665 s/cero de detalle y mismos campos y segundos.
  Se publicaron sólo los dos checkpoints mensuales. Revisión 111:20844, hojas,
  554167 registros generales, 85106 filas ROC actuales, 14 importaciones anuales,
  cierres y KPI DM idénticos antes/después. No se mide aún una corrida completa
  optimizada; la inicialización de otros meses puede requerir descarga completa.
- Registros: tmp/sync-batch-replay-20261209.json,
  tmp/inventory-batch-live-20261209.json, tmp/sync-live-verification-20261209.json.
- Regresión dirigida: 385 backend aprobados en una corrida. La ampliación inicial
  encontró 3 fallos en test_roc_summary.py por falta de fixture/marca de acceso a
  base; ese archivo y roc_summary.py están intactos. Se excluyó sólo ese archivo
  de la corrida dirigida final; no es suite completa ni se ocultaron sus fallos.
- Navegador dirigido aislado: 8 pruebas aprobadas de Summary y conservación de
  Facturabilidad tras ROC. Se adaptó únicamente el doble de sync_roc al nuevo
  argumento de transporte. La ampliación con test_roc_capacity/test_roc_installed
  encontró dos grupos en lugar de tres y errores de savepoints/locks SQLite en
  llamadas concurrentes, con fallos posteriores en cascada; no se modificaron
  esas vistas ni se cuentan como aprobadas. Log: tmp/sync-optimization-browser.log.
- El 403 de tareas AEC.003 sigue pendiente de permisos. Sin activar ACCESS_ENFORCED,
  tareas Windows, cierres, commit, push, cambios Genesis/UAT ni despliegue.

### Resumen ejecutivo — comparación visual con sesión iniciada

- Comparación en navegador integrado del local y Genesis, anual 2026. Corregido
  el desborde de tarjetas y los valores ocultos: tres columnas a 1280 px;
  dos columnas con Comercial a todo el ancho a 807 px, sin desborde interno.
- Alineados textos de acuerdos, ayudas del ranking, enlaces comerciales, formato
  de conteo, iconos y adornos de tarjetas. Verificados selector/cancelación,
  pendientes de costos (26), búsqueda del ranking, formulario/cancelación y
  regreso desde glosario y detalle financiero. Sin guardar acuerdos de prueba.
- Las bases habituales tienen MPB y Clockify distintos, aunque DataRevenue,
  CrossMargen, Master rates y Backlog coinciden por hash. Comercial convierte
  con cotizaciones guardadas en local frente a vigentes en Genesis. No se
  sobrescribieron fuentes ni históricos para forzar igualdad de cifras.
- Comparación controlada: el componente real de Genesis recibió temporalmente
  la misma respuesta preparada del local. Coinciden 12/12 KPIs y los importes y
  orden de los diez resultados del ranking. La entrada Vite y copia temporal se
  retiraron; no se agregó una pantalla ni mecanismo de simulación al producto.
- Pendiente igualar cortes de las fuentes y política de cotizaciones comerciales.
  No se declara paridad total de las bases ni identidad de píxeles. Rentabilidad
  de cuentas permanece al final. Sin commit, push ni despliegue.
- Evidencia: outputs/genesis-parity-20261218/resumen-comparacion-navegador.md.
- Validación final de esta revisión: Management y cliente API 674/674 pruebas en
  117 archivos, una corrida con un worker. Lint global y formato propio aprobados.
  pnpm gate detenido por formato de 252 archivos ajenos; sin gate global verde.
- Compilación Vite aprobada; 3/3 pruebas adicionales de rutas documentadas.

### Genesis — primera optimización de lecturas de base

- Solicitud de Héctor: que Genesis lea con la rapidez del dashboard independiente.
  Primer alcance medido: lector operativo anual del Resumen ejecutivo, 2026.
- Una sola suma mensual de horas totales/facturables y días hábiles explícitos
  hasta el corte; sin cambiar las consultas de otros consumidores ni sus reglas.
  El resolver deja de recalcular el ID canónico por cada elemento del catálogo.
- Bajo cProfile: 7.699 -> 4.821 s (37.4%); 134 -> 122 consultas; tiempo SQL
  2.169 -> 0.387 s. Misma huella del resultado completo antes/después.
  No son tiempos de navegador ni prueba concurrente de todas las pantallas.
- 97 pruebas dirigidas aprobadas en una corrida final; ruff y ty propios en verde.
  Sin cálculos, cierres, fuentes, nuevas cachés persistentes ni migraciones.
- Evidencia: outputs/genesis-parity-20261218/lecturas-base-primera-optimizacion.md.
  Pendiente medir los recorridos completos y continuar con las demás pantallas.
  Rentabilidad permanece al final. Sin commit, push ni despliegue.

### Genesis — consultas de Operativa, Cartera y EVA

- Menos trabajo repetido dentro de cada petición: normalización de catálogo,
  históricos Azure en lote, catálogo de finalizados EVA 3 y mes ROC de EVA 4.
  Filtros de Planilla agrupados por fechas idénticas sin ampliar IDs/vigencias.
- Misma huella de las cinco respuestas completas antes/después. Bajo perfilador:
  Operaciones anual 7.169 -> 6.307 s; Cartera 3.417 -> 3.191 s;
  EVA 1 3.054 -> 2.771 s; EVA 3 1.821 -> 0.876 s; EVA 4 2.449 -> 2.189 s.
  Consultas Cartera 146 -> 20 y EVA 1 139 -> 13. No son tiempos de navegador.
- Corrida final: 209 pruebas, 208 aprobadas, un fallo de la aserción que compara
  encabezados con todo el CSV en test_roc_exportacion.py:75. Prueba/exportación
  intactas; no se declara suite verde ni se regenera ningún fixture congelado.
- Ruff, formato, ty propios y diff --check aprobados. Gate no ejecutable por
  ausencia de make. Sin migraciones, respaldos, nuevas cachés persistentes,
  cambios de cálculos, cierres aprobados, commit, push o despliegue.
- Evidencia: outputs/genesis-parity-20261218/operativa-eva-consultas.md y
  operativa-eva-concurrencia.json. No se declara igualdad de velocidad con el
  local; siguen pendientes el recorrido real de la portada y la carga anual.
  Rentabilidad sigue al final.

### Genesis — Operativa anual bajo carga

- Se evita repetir el mismo resumen anual simultáneo con shared_read existente:
  por fecha/periodo/opciones, copias independientes y descarte al terminar.
  Dentro de transacciones se conserva la ejecución independiente. Sin caché nueva.
- En SQLite, DateWeekDay ejecuta el calendario en SQL en vez de Python por fila;
  otros motores conservan ExtractWeekDay de Django. Mismos filtros y cierres.
- Tres consultas anuales juntas: 16.574–16.864 -> 2.308–2.309 s; 447 -> 149
  consultas SQL totales. Carga mixta anterior de diez peticiones: máximo anual
  10.545 -> 4.194 s. Una petición sola: 2.884 -> 2.497 s.
  Son mediciones de API en proceso, sin red ni navegador y sin perfilador.
- Respuesta anual completa idéntica; las diez peticiones mixtas también mantienen
  las huellas de Operativa/Cartera/EVA. Sin cambios de cálculos ni cierres aprobados.
- 113 pruebas dirigidas aprobadas en una corrida final: calendario SQL/original,
  permisos, coalescencia, copias, frescura posterior, paridad, capacidad y cierres.
  Ruff/formato/ty propios y diff --check aprobados. Gate no ejecutable sin make.
- Evidencia: outputs/genesis-parity-20261218/operativa-anual-carga.md y .json.
  No se declara igualdad total con local ni concurrencia entre procesos.
  Sin tablas, migraciones, índices, respaldos, commit, push ni despliegue.
  Rentabilidad sigue al final.

### Genesis — carga completa de detalles EVA en navegador integrado

- Dos recargas por pantalla con sesión y datos habituales: EVA 1 2.878/2.567 s;
  EVA 3 1.518/1.522 s; EVA 4 diciembre 2026 2.564/2.321 s.
- Tiempo desde reload hasta tablas visibles y ausencia de cargadores en main,
  incluyendo latencia de automatización. Sin vaciar cachés; no es prueba en frío
  ni tiempo exacto del último píxel. Tres tablas listas por pantalla, sin alertas
  ni aria-busy=true; cero errores de consola registrados al final del recorrido.
- EVA 3 incluyó su histórico; EVA 4 consumo y renovaciones. No se modificaron
  código, cálculos, fuentes ni históricos ni se ejecutaron sincronizaciones.
  Rentabilidad no se abrió. Evidencia: outputs/genesis-parity-20261218/eva-carga-navegador.md.

### Genesis — portadas React y temas claro/oscuro

- Resumen ejecutivo, Operativa y Comercial usan una presentación de portada
  común, con tres accesos principales y frescura sin sincronización manual.
  Retirados controles/capturas/exportaciones añadidas, explicaciones técnicas
  y accesos duplicados. Operativa usa Servicio y conserva el acceso Rentabilidad.
  Avisos de datos pendientes y filtros recibidos en URL se respetan.
- Comercial usa etiquetas y formato monetario USD en miles como el local,
  conservando Actualizar y sus tablas. Importes y conversiones sin modificar.
  Tema oscuro corrige fondos de tarjetas/selectores y mantiene colores del tema.
- Navegador integrado: tres portadas comprobadas en claro y oscuro. Sin errores
  de consola; fondos oscuros/selectores verificados y modo claro restaurado.
  No se declara identidad de píxeles ni igualdad entre bases/cortes distintos.
- Corrida final: 676 pruebas, 671 aprobadas y 5 fallos por textos de la interfaz
  anterior (Operativo, Más vistas y Año del pipeline en portadas). Pruebas existentes intactas;
  AGENTS de Genesis exige preguntar para reescribirlas. Dos pruebas propias nuevas
  aprobadas; corrida dirigida de Ejecutivo y Comercial 20/20. Cálculos intactos.
- Lint/formato propios, diff --check y build aprobados; pnpm gate detenido por
  formato de 251 archivos ajenos. Sin suite/gate global en verde.
- Evidencia: outputs/genesis-parity-20261218/portadas-react-temas.md.
  Sin backend, históricos, commit, push ni despliegue; Rentabilidad al final.

### Genesis — cierre de validación de las cinco pruebas de UI

- Héctor autorizó actualizar las cinco expectativas antiguas. Tres encabezados
  ahora buscan Operativa; navegación usa el botón principal y comprueba URL,
  aria-current, destino y ausencia de Más vistas. Comercial busca Año de
  referencia conservando cliente, año y parámetros ajenos de la URL.
- Cálculos, precisión/importes, exportaciones y fixtures congelados intactos.
  Corrida final única: 676/676 pruebas de Management y cliente API en 118 archivos.
  Rutas documentadas 3/3 adicionales, compilación Vite aprobada.
- Lint/formato propios y diff --check aprobados. Gate global sigue detenido por
  formato de 251 archivos ajenos; no se declara gate completo aprobado.
- Evidencia: outputs/genesis-parity-20261218/portadas-react-temas.md.
  Sin código funcional, backend, históricos, commit, push o despliegue en esta
  revisión. Rentabilidad permanece al final.

### Genesis — ajustes de portadas y controles de Márgenes

- Resumen, Operativa y Comercial afinados contra el local y revisados en claro y oscuro.
  Un solo corte visible; etiquetas y columnas comerciales; fechas de renovaciones
  sin partir; colores decorativos ajustados a la regla semántica del usuario.
- Margen vendido vs. real conserva fechas y desglose; agrega columnas configurables
  persistidas, ordenación con vacíos al final y avisos de vínculos/inversión ya
  presentes en la API. Formato visual USD k y porcentajes enteros; valores intactos.
- Navegador: cuenta → oportunidad → ID → personas/tarifas comprobado. La lectura
  inicial de Márgenes fue lenta y luego respondió; backend no modificado.
- 680/680 pruebas en 119 archivos; build aprobado; rutas 3/3 aparte. Gate global
  bloqueado por formato de 251 archivos ajenos. Pruebas existentes intactas.
- Modelos y lectores comparados: datos equivalentes bajo dashboard_management,
  con tablas, managers, índices y estructura ROC/sincronización adaptados.
  No son tablas físicas ni consultas SQL idénticas. Bases/cortes sin conciliar.
- Evidencia: outputs/genesis-parity-20261218/portadas-margenes-ajustes.md.
  Sin cambios de datos, cálculos, históricos, migraciones, commit, push o despliegue.
  Rentabilidad de cuentas sigue al final.

### Genesis — primera optimización de Márgenes

- Reutilización por consulta de alcance de proyecto y banda/vigencia por persona-fecha,
  verificando identidad/fuente antes de reutilizar. Solicitudes idénticas simultáneas
  comparten ejecución y reciben copias; sin respuestas persistidas.
- Respuesta íntegra de 177 oportunidades idéntica. Perfilador: 15.783 → 13.177 s,
  51 consultas SQL en ambas. Navegador integrado: tabla visible en 5.856 s en una
  observación; no se afirma medición comparativa de navegador antes/después.
- 61/62 pruebas dirigidas aprobadas: fallo de metadatos loaded_at de Ejecutivo,
  con datos financieros iguales. Prueba existente intacta; gate no aprobado.
  Ruff/formato/ty propios aprobados; make no está instalado.
- Evidencia: outputs/genesis-parity-20261218/margenes-rendimiento.md.
  Sin cambios de reglas, datos, históricos, migraciones, commit, push o despliegue.

### Genesis — segunda optimización de Márgenes y prueba de Ejecutivo

- Reutilización por consulta de nombres normalizados y etiquetas ordenadas de
  Clockify; entradas, identidades, tarifas y redondeos conservados.
- Héctor autorizó actualizar la prueba pendiente: cuerpo financiero intacto y
  metadatos exactos today/loaded_at con fecha ISO y zona de México verificados.
- 64/64 pruebas dirigidas aprobadas. Ruff/formato/ty propios aprobados. Gate
  no ejecutable por ausencia de make; no se declara validación global completa.
- Misma respuesta de 177 oportunidades; perfilador 13.177 → 12.776 s (3% en esta
  etapa, 19% acumulado contra 15.783 s). SQL 51, sin cambios de esquema.
- Navegador: aplicar rango anual hasta tabla visible 5.928 s, una observación.
  Una recarga previa tardó más que la espera automática y después terminó.
  Sigue pendiente mejorar lectura/materialización de horas, sin prometer carga fría.
- Evidencia: outputs/genesis-parity-20261218/margenes-segunda-optimizacion.md.
  Sin cambios de datos/cálculos/históricos, commit, push o despliegue.

### Genesis — gráfica mensual, glosario y cargador del local

- Gráfica de Resumen: leyenda diferenciada, etiqueta parcial, ayuda flotante y
  formato visual USD k como local, sin cambiar series ni fórmulas.
- Glosario del Resumen: 30 indicadores del local, tres columnas y tres categorías,
  con búsqueda, orden y filtros URL. Consumidores del diccionario anterior intactos.
- EstadoDeConsulta muestra barra/círculo de carga como local; conserva estados,
  reintentos y accesibilidad. Se respeta reducción de movimiento.
- Navegador integrado: claro/oscuro, ayuda, glosario/filtros y cargadores de
  Ejecutivo y Operaciones comprobados. Sin errores de consola; claro restaurado.
- 683/683 pruebas en 120 archivos, build y rutas 3/3 aprobados. Lint/formato
  propios aprobados. Gate global detenido por formato en 251 archivos ajenos.
- Evidencia: outputs/genesis-parity-20261218/glosario-grafica-carga.md.
  Sin cambios de cálculos, datos, históricos, backend, commit, push o despliegue.

### Genesis — presentación de avance y renovaciones de Operativa

- Avance centrado y barra violeta; renovaciones con encabezado fijo, scroll,
  nombre separado, vencimientos y barra de consumo como en el local.
- Buscador adicional retirado solo de la portada; consumidores anteriores
  conservan búsqueda y exportación. Selección y cálculos intactos.
- Claro/oscuro y ausencia de desborde comprobados en navegador integrado.
- 683/683 pruebas y build aprobados. Make no instalado para el gate general.
- Inversiones todavía distintas (613/638 h local frente a 455/795 h Genesis):
  requiere conciliación de entradas; no se forzaron cifras ni sincronizaciones.
- Evidencia: outputs/genesis-parity-20261218/operativa-avance.md.

### Genesis — causa de diferencia en inversiones identificada

- Conciliación de los mismos 25 proyectos y 696 registros: diferencia completa
  de 157.25 h causada por 61 entradas de AER.MCC.004 de octubre de 2026.
- Local guarda INV_OPERATIVA; Genesis guarda INV_COMERCIAL para esos mismos
  IDs. Fechas, tareas y duraciones coinciden. Total exacto común: 1,250.50 h.
- No se cambiaron etiquetas, cálculos ni cierres. Pendiente confirmar etiqueta
  oficial para alinear datos; no se infirió cuál base tiene la clasificación válida.
- Evidencia: outputs/genesis-parity-20261218/inversion-conciliacion.md y CSV.

### Genesis — etiquetas de inversión verificadas directamente con Clockify

- Clockify Reports API confirmó INV_COMERCIAL en los 61 registros (157.25 h).
- Genesis ya coincide en tags, IDs, proyecto, tarea, fecha y duración: cero
  actualizaciones necesarias. Totales del alcance conciliado: 455.42/795.08 h.
- La discrepancia está en el local (INV_OPERATIVA); no se modificó porque este
  encargo fue verificar y alinear Genesis con la fuente oficial.
- Huellas de cierres y KPI DM idénticas antes/después. Sin cambios de datos,
  cálculos, código de aplicación, históricos, sincronización, commit o push.
- Evidencia: outputs/genesis-parity-20261218/inversion-clockify-confirmada.md.

### Genesis — Facturabilidad y Capacidad de la portada

- Facturabilidad consulta mes en curso y respeta el mes del enlace; visual y
  formato compacto como local. Las barras conservan su selección interactiva.
- Capacidad muestra base al corte, no facturables y seis categorías con enlaces.
  Prioridad de nombre Clockify corregida para actividades sin ID de negocio;
  mismas reglas de clasificación y horas originales.
- Navegador claro/oscuro: diciembre 70%, saldo 349 h, base 4,480 h, uso 92% y
  seis categorías coinciden. Enlace Vacaciones y ausencia de desborde verificados.
- 686/686 pruebas, build y verificaciones propias aprobados. Pruebas previas
  de cálculos intactas. Sin cambios de datos, cálculos, backend o cierres.
- Noviembre pendiente de conciliar fuentes: local 40 recursos/6,320 h/90.31%;
  Genesis 37 recursos/5,920 h/94.54%. No se forzaron cifras ni fechas de corte.
- Evidencia: outputs/genesis-parity-20261218/facturabilidad-capacidad.md.

### Genesis — noviembre conciliado: 40 recursos y 90.31%

- Causa: selección de octubre aplicada a noviembre y ajustes anteriores de
  Enrique/Jhoan; faltaba transmitir el alta de Ulises desde 16/11 (80 h).
- Selección y vigencias igualadas al local; lista de octubre queda en octubre.
  No se cambian fórmulas ni se actualizan datos o cierres en las bases.
- Noviembre coincide exactamente: 40 recursos, capacidad 6,320 h, AER
  4,435.75 h, variables 1,271.675 h y global 90.31%.
- Huellas históricas y KPI DM sin cambios. 82/82 pruebas backend y 687/687
  frontend aprobadas. Expectativa antigua de noviembre ajustada con autorización.
- Navegador: noviembre 90%, 40 personas y 6,320 h verificados; corregido también
  el error de etiqueta corta del año que bloqueaba el render de la portada.
- Make no instalado para el gate general. Sin cambios en rentabilidad, commit,
  push ni despliegue. Evidencia: outputs/genesis-parity-20261218/noviembre-alineado.md.

### Genesis — desgloses de EVA desde Operativa

- Añadidos desgloses de desviaciones/work items de EVA 1 y renovaciones EVA 3/4
  con respuestas existentes, enlaces y diálogos accesibles. Sin nuevas consultas.
- EVA 1 incorpora acceso a KPI DM; retirados subtítulos extra visibles de
  pivotes EVA 1 y cabeceras EVA 3. No se alteran valores ni cierres.
- Navegador: desgloses de proyectos/servicios probados en claro/oscuro.
  Totales base EVA 1/3/4 coinciden, salvo work items (local 197, Genesis 189).
- Pendiente conciliar capturas Azure para esos ocho work items, redondeo visual
  de FTE en tabla EVA 3 (31.6 frente a 32) y detalles visuales/controles EVA 4.
- Evidencia: outputs/genesis-parity-20261218/operativa-eva-desgloses.md.
- Validación final: 691/691 pruebas en 123 archivos, build 24.33 s y lint/formato
  propios aprobados. Gate general detenido por formato de 250 archivos ajenos.

### Genesis — ocho work items conciliados y presentación FTE/ROC

- Azure confirma Closed en IDs 135443–135450 de MCC.014_S4 Development.
  La captura local tiene revisiones anteriores Ready; Genesis coincide con la
  fuente vigente. Se conserva 189: no es un error de suma y no se alteran capturas.
- FTE de pivote y columna por proyecto EVA 3 se ve entero como local; valores
  originales, filtros, orden y exportaciones intactos.
- EVA 4: orden, notas y ayudas contextuales como local, selector de mes funcional
  y alertas semánticas. Navegador claro/oscuro y primer clic/Escape verificados.
- Sin cambios de cálculos, backend, datos, cierres o rentabilidad.
- Evidencia: outputs/genesis-parity-20261218/eva-azure-fte-roc.md y CSV de ocho IDs.
- Validación final: 693/693 pruebas en 124 archivos, build 20.30 s, lint/formato
  propios aprobados. Gate global detenido por formato en 250 archivos ajenos.

### Genesis — tarjetas de responsables y horas de EVA 4

- Portada Operativa: tarjetas DM con los campos y nombres cortos del local,
  horas enteras e inversiones ocultas para AER/T&M. Detalle y fuentes intactos.
- EVA 4: tres columnas de horas visibles sin decimales; CSV, filtros y valores
  conservan precisión. Expectativa de interfaz actualizada con autorización.
- Renovaciones: diferencia de dos días por referencia local 18/12 frente a
  Genesis 20/12; misma fórmula, no se fuerzan datos ni se alteran reportes.
- Navegador claro/oscuro sin desborde ni errores. Suite frontend completa
  1,566/1,566 en 213 archivos; build 25.10 s y lint propio aprobados.
- Gate detenido por formato en 250 archivos ajenos. Sin cambios de cálculos,
  backend, cierres, rentabilidad, commit o push.
- Evidencia: outputs/genesis-parity-20261218/operativa-eva-restantes.md.

### Local — historia financiera mensual por cuenta 2026

- Genesis queda pausado por instrucción del usuario. Se incorpora al detalle
  local de cuenta una gráfica Revenue/costo/margen, tabla enero–diciembre y
  desglose por proyecto, como referencia del formato de Flor.
- Fuente: DataRevenue y evidencia de costos ya preparada. Sin costo de gestión
  de IDs .DM; conserva ingresos y fórmulas previas, autorización y Horas por mes.
- Pendientes visibles: tarifas, vínculos, meses sin ingresos, inversiones sin
  clasificación y datos repetidos con diferencias. No se completan con ceros.
- 33 pruebas backend enfocadas, 534 frontend Node y seis E2E en tres tamaños
  aprobadas. Consulta real del servicio GNP en 2.03 s; no equivale a carga total.
- Navegador integrado sin conexión al servidor local durante esta revisión;
  no se declara inspección visual manual con datos reales.
- Sin migraciones, sincronizaciones, cambios de cierres, commit ni push.
- Detalle: docs/cuenta-historia-financiera-2026.md.

- Corrección posterior: historia financiera devuelve el contrato `{data, meta}`
  esperado por `apiGet`. Se corrige el error `data is undefined` detectado por el
  usuario; se agregan pruebas del contrato y navegador con endpoint real.
  15/15 pruebas enfocadas y lint propio aprobados. Sin cambios de cálculos.

### Genesis — detalle de proyectos AER/T&M en React

- Cabecera, ocho pestañas, panorama ejecutivo, roadmap y filtros de Planeación,
  matriz de Riesgos y detalle/exportación de Clockify trasladados desde el local.
- Recursos e IA incorporan tarjetas de resumen. Se conservan editores, acciones,
  contactos, documentos, periodos MPB y referencias de Planilla Máster.
- Lecturas iniciales de IA secuenciadas para evitar competencia de publicaciones
  en SQLite; verificado en navegador que desaparece el 500 observado al abrir IA.
- Modelos de presentación comparados con el local, sin cambiar fórmulas ni cierres.
- Pendientes de datos: copia válida AER_Evaluaciones, diferencias de horas entre
  las dos bases y clasificación fuera de horario por entrada en la API Genesis.
- Navegador: AER.ANP.001 y TYM.RIM.001, claro/oscuro, editor y CSV real. Suite completa
  frontend 1,575/1,575; build final 32.31 s, lint/formato propios aprobados.
- Gate global detenido por formato en 250 archivos ajenos. Sin cambios de backend,
  sincronización, pruebas existentes, rentabilidad, commit ni push.
- Evidencia: outputs/genesis-parity-20261218/aer-tym-paridad.md.

### Genesis — AER_Evaluaciones cargada y diciembre conciliado

- AER_Evaluaciones añadida a las hojas opcionales del importador y cargada desde
  el paquete canónico: cinco evaluaciones de cuatro personas en AER.CCO.008.
- Horas: diferencia por actualización local del 21/12 frente a Genesis del 18/12.
  Diciembre alineado en transacción: 901 nuevos, 65 modificados y cinco retirados.
  Resultado: 8,205 registros idénticos campo por campo con su fecha de origen.
- AER.ANP.001 coincide en 3,216 h; TYM.RIM.001 en 174 h. Los 29 meses coinciden
  en conteo y segundos. Once conjuntos protegidos conservan su SHA-256, incluidos
  550,396 registros de otros meses y los cierres/KPI históricos.
- 67 pruebas enfocadas aprobadas, lint/formato propios aprobados. Gate completo
  no iniciado por ausencia de make. Navegador verificó evaluaciones y ambas horas.
- Sin fórmulas, migraciones, otras hojas, frontend, rentabilidad, commit o push.
- Evidencia: outputs/genesis-parity-20261218/aer-fuentes-alineadas.md.

### Genesis — clasificación horaria en registros AER/T&M

- La API reutiliza is_after_hours del motor ejecutivo para fueraHorario por
  registro AER/T&M. Conserva el contrato IXS, filtros, orden y duraciones.
- Regla del local: inicio antes de 08:00 o desde 18:00 en hora ya convertida a
  México. No modifica KPI, horas almacenadas ni cierres históricos.
- Pantalla y CSV existentes muestran la etiqueta automáticamente. Navegador y
  CSV real de TYM.RIM.001 verificados: dos entradas de 0.5 h marcadas en diciembre.
- 53 pruebas backend y 11 frontend enfocadas aprobadas; lint/formato propios
  aprobados. Once conjuntos históricos protegidos conservan sus huellas.
- Gates completos no iniciados por falta de make. Sin pruebas existentes
  modificadas, migraciones, sincronización, rentabilidad, commit ni push.
- Evidencia: outputs/genesis-parity-20261218/aer-horario-registros.md.

### Local — vista financiera por cuenta e inversiones

- Revisada Profitability directamente: Revenue, Payroll Operaciones, inversiones
  comercial/producto/operativa, utilidad y margen mensual; DM permanece excluido.
- Añadido detalle filtrable de inversiones con horas, banda, tarifa, costo
  preparado e IDs originales. Faltantes y clasificación ambigua siguen visibles.
- Alias existentes del catálogo se alinean solo con evidencia única por ID exacto;
  no se escriben vínculos ni cierres. Alcance y pendientes en
  docs/cuenta-historia-financiera-2026.md.
- Validación enfocada: 13 backend, 3 Node, 5 navegador. Sin commit ni push.

### Local — conciliación Femsa / formato Flor 2026

- Revenue, costo y margen de las tarjetas anuales toman la misma respuesta de
  meses que la gráfica (sin DM). El margen anual usa las sumas; no promedia
  márgenes mensuales. Cobranza y lectores de otros periodos se conservan.
- Comparación mes a mes documentada en
  outputs/femsa-reconciliation/conciliacion-femsa-2026.md y CSV adjunto.
  Referencia: captura de Flor redondeada; archivo original responde 403 a la
  cuenta técnica. No se declara conciliación exacta de fórmulas del Excel.
- Local Femsa: revenue disponible 2,942 USD, costo disponible 19,526.19 USD,
  margen parcial -563.70%. Es compatible con el redondeo previo de tarjetas.
- Pendiente: FCM.000 bajo otro nombre y sin costo preparado, ROC.FECM.001 sin
  vínculo/costo y diferencias DataRevenue octubre–diciembre y costo diciembre.
  No se forzaron vínculos, importes, tarifas ni periodos.
- Validación enfocada: 13 backend, 5 Node y 6 navegador aprobadas. Nueve conjuntos
  de horas, preparación financiera y cierres conservan sus huellas. No se afirma
  suite completa. Sin sincronización, commit ni push.

### Local — filtro financiero de cuenta desde 2026

- Límite mínimo validado en HTML, página y APIs de cuenta. Las fechas anteriores
  a 01/01/2026 se rechazan; el parser de periodos compartido no cambia.
- Tarjetas/gráfica/desglose/proyectos/inversiones usan el mismo rango. Los meses
  parciales filtran fechas de origen sin prorratear. Lectura de preparaciones por
  año para rangos desde 2026, incluido cruce de años; faltantes siguen pendientes.
- Sin cambios en Horas por mes, filtros externos, fórmulas de costing, tarifas,
  fuentes, sincronización ni cierres históricos. Cobranza conserva fórmula y rango.
- Validación: 63 backend, 13 Node y 24 navegador enfocados aprobados, en corridas
  finales por alcance; lint propio aprobado. Mypy de pages no pasa por 468 errores
  en 60 dependencias ajenas, sin errores en archivos propios modificados aquí.
- Detalle: docs/cuenta-historia-financiera-2026.md. Sin commit ni push.

### Local — control .000 sincronizado en las finanzas de cuenta

- Incluir inversión .000 vuelve como comparación coordinada: tarjetas, gráfica,
  desglose y proyectos comparten alcance y periodo. No afecta Revenue/Cobranza.
- Payroll e inversión por ID .000 se separan con evidencia preparada; no se
  excluyen horas de proyectos normales por sus etiquetas. Disponible y aplicada
  se muestran aparte, con faltantes pendientes y ajustes negativos conservados.
- Alternar es una proyección en memoria de la misma respuesta; sin reconsultas,
  tarifas nuevas ni escrituras. Conserva desplegables principales abiertos.
- 54 backend, 15 Node y 27 navegador enfocados aprobados; lint propio aprobado.
  Nueve conjuntos de datos/históricos mantienen huellas. Sin commit ni push.
- Detalle: docs/cuenta-historia-financiera-2026.md.

### Local — retirada de CatalagoProyectos y FCM.000

- Eliminada de sincronización activa y de fuentes de clientes/proyectos. Se
  conserva referencia local inmutable de clasificaciones existentes para GSE/ROC.
  Los lectores de hojas, capturas y finanzas no vuelven a pedir la pestaña retirada.
- FCM.000 vinculado a Femsa Salud Ecuador con Proyectos + DataRevenue (RaaS) +
  Clockify exacto. Coincidencias ambiguas se rechazan; sin fusiones de clientes.
- Ejecutado retire_project_catalog --prepare-current: añadido únicamente el costo
  ausente de FCM.000 en el corte vigente (aprox. USD 2.06 mil). Repetición conserva
  archivo y costos existentes. No republica preparaciones anteriores.
- Nueve conjuntos protegidos conservan todos sus registros previos; única adición:
  un FinancialProjectCost. Firmas históricas ROC conservadas.
- Lectura real de clasificación: 498 IDs resueltos localmente, sin cliente externo.
  Documentación: docs/cuenta-historia-financiera-2026.md. Sin commit ni push.
- Validación final de esta retirada: 249 pruebas backend en una corrida, 17 Node
  y 15 navegador enfocadas; lint propio y diff --check aprobados. No se declara
  suite global. Las comparaciones anteriores de Femsa quedan como evidencia del
  estado previo; el vínculo FCM.000 y su costo ya están corregidos en el corte actual.

### Local — detalle flotante de rentabilidad mensual

- Se reemplaza la dependencia del título nativo al pasar el ratón por una zona
  interactiva de cada mes. Panel legible con USD y dos decimales, Payroll,
  inversión disponible/aplicada, costo, utilidad, margen y estado parcial.
- Funciona con barras pequeñas, foco de teclado, Enter/espacio y cierre Escape;
  no altera importes ni históricos. Se mantiene dentro del ancho de pantalla.
- 11 pruebas de navegador enfocadas aprobadas (incluyen anchos 1450/390,
  datos pendientes, control .000 y desglose). Lint propio y sintaxis JS aprobados.
  Sin commit ni push.

### Local — tarjeta de utilidad bruta por cuenta

- Añadida Utilidad bruta (Gross Profit) junto al Margen bruto (Gross Margin)
  existente. Ambas usan el periodo y la inversión .000 aplicada de la misma
  respuesta mensual; costo DM excluido. No se duplicó la tarjeta de margen.
- Conserva pérdidas, asterisco de parcialidad y Pendiente cuando falta costo
  o revenue. Con revenue cero sí puede haber pérdida, pero el margen es pendiente.
- Ajustado el bloque financiero a tres columnas en escritorio, conservando la
  adaptación móvil, para las cinco tarjetas. Sin cambios de fórmulas ni históricos.
- 17 pruebas de navegador y 7 Node enfocadas aprobadas; lint propio y sintaxis JS
  aprobados. Sin sincronización, commit ni push.

### Local — nombres equivalentes al formato de Flor

- Operations identifica ejecución sin DM; Customer Service Cost identifica .000,
  con Sales, Product y Operations como subcategorías. Se conserva la fila aplicada
  para la comparación. Gross Profit y Gross Margin (%) usan los mismos nombres
  en tarjetas, tooltip y desglose. Costo operaciones sigue como total derivado.
- Enero Femsa: Revenue no publicado, Operations 0 y .000 0; resultado pendiente.
  El -236 del Excel coincide con el DM excluido de esta versión. Falta validar
  Revenue cero por mes antes de registrarlo como tal; un ausente no se convierte
  en cero y el margen requiere revenue positivo. Sin cambios de importes.
- 14 pruebas de navegador y 7 Node enfocadas aprobadas, lint/sintaxis propios
  aprobados. Sin escrituras de fuentes, cierres, commit ni push.

### Local — LTM, NTM y Forward bajo la gráfica por cuenta

- Fórmulas confirmadas por el usuario: LTM suma desde G3 hasta G2 inclusive;
  NTM desde G2 hasta G4 inclusive; Forward desde G3 sin límite superior.
  Se usa el mes del corte de la base como G2, once meses antes como G3 y
  once meses después como G4 (los rangos de 12 meses mostrados por Flor).
- Tres bloques con Revenue, Operations, Customer Service Cost aplicado,
  Costo operaciones, Gross Profit y Gross Margin (%). Sin costo de DM.
  Mismo alcance .000 que la gráfica, sin reconsultas ni escrituras.
- Se acumula únicamente la evidencia del filtro financiero. Meses fuera del
  filtro, días incompletos y futuros sin evidencia no se convierten en cero;
  importes conocidos se indican parciales. Forward se declara parcial porque
  la consulta acotada no demuestra cobertura de todo el futuro sin límite.
  LTM y NTM comparten el mes de corte: Forward no se calcula sumándolos.
- Sustituido el aviso amarillo por estos bloques; desglose mensual, inversiones,
  proyectos y pendientes conservan su acceso. Fechas y alcance en ayuda.
- 9 pruebas Node y 7 de navegador enfocadas aprobadas (1450/390, .000,
  pérdida/margen y tooltip). Sin cambios en cálculos existentes ni históricos.

### Local — tres gráficas mensuales por cuenta

- Revenue frente a costos: dos columnas por mes, con Operations y Customer
  Service Cost aplicado apilados dentro de costos, sin duplicar la inversión.
  Ajustes negativos se dibujan por debajo de cero; un desglose ausente no se
  inventa a partir del total disponible.
- Gross Profit en barras con ganancias y pérdidas diferenciadas; Gross Margin
  (%) en una línea independiente con escala porcentual y huecos pendientes.
  Los tres paneles conservan los mismos meses, tooltip exacto y navegación por
  teclado. Desplazamiento horizontal coordinado en pantallas pequeñas.
- LTM, NTM y Forward permanecen debajo. Control .000, tarjetas y desglose
  siguen usando la misma respuesta. Sin modificaciones de cálculos, consultas,
  tarifas, DM ni cierres históricos.
- Actualizadas únicamente las dos expectativas de interfaz que exigían una
  imagen: ahora verifican tres gráficas visibles. 18 pruebas de navegador y
  9 Node enfocadas aprobadas; lint propio, sintaxis JS y diff --check aprobados.
  Sin sincronización, commit ni push.

### Genesis — diseño ejecutivo financiero por cuenta

- FichaCuenta usa cuatro KPI y dos gráficas React/Recharts: Revenue/costo agrupado
  y margen mensual. Fuentes y motor de costos de Genesis conservados; nuevo lector
  por cuenta excluye .DM, sin sincronizaciones ni modificaciones de históricos.
- Periodo financiero independiente desde 2026. .000 coordina tarjetas, gráficas y
  tabla; pendientes conservados. Margen agregado sin revenue completo no se muestra.
- Margen vendido comparable, meta mensual y forecast no se inventan. Femsa en
  Genesis aún tiene .000 sin vínculo; queda visible como pendiente, no como cero.
- Navegador integrado: Femsa revisada en claro/oscuro, tema claro restaurado.
  Suite frontend 1,586 aprobadas; siete backend enfocados y build aprobados.
  make gate/verify no iniciaron por falta de make. Detalle y archivos en
  C:/Genesis/genesis/odd/tasks/dashboard-management.md. Sin commit ni push.

### Portafolio de cuentas sustituido por Todas las cuentas — 23/12/2026

- Pedido de Héctor, aplicado aquí y en Genesis: se borra Portafolio de cuentas con Estado de la
  cuenta, Estado del proyecto, presupuesto/consumo, personal y Fuentes y pendientes.
- Operativa enlaza a Todas las cuentas y regresa a Operativa. Las rutas operativa/cuentas/* y
  rentabilidad/* redirigen a ejecutiva/cuentas/, que exige view_executive (antes view_costs).
- Se quitan la API profitability/*, controls.py, project_catalog.py, prepare_profitability_control
  y su paso nocturno. Se conservan tablas, importaciones de fuentes, Planilla, tarifas y
  workforce_costs.py (sus pruebas cubren las tarifas compartidas). Sin migraciones, commit ni push.
