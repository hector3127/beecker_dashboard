# Historia financiera mensual por cuenta — primera versión local

Se agrega al detalle de cuenta (`cuenta/<slug>/`), después de Finanzas. El
encabezado declara 2026, USD y exclusión del costo de gestión del DM. Los
indicadores anteriores, filtros y enlace Horas por mes permanecen intactos.

El ejemplo `Profitability` de Panel Scrum se usa como referencia de presentación,
no como fuente monetaria general ni como cierre conciliado: contiene una cuenta
GNP, meses 2024–2027 y verificaciones Revenue/Payroll con errores `#N/A`.

## Fuentes y cálculo

- Endpoint de lectura: `/api/v1/screens/cuenta/historia-financiera/?nombre=...`.
  Conserva autenticación, `view_costs` y autorización de la cuenta.
- Alcance fijo: enero–diciembre de 2026, independiente del filtro de los KPIs.
- Revenue: DataRevenue, estados financieros ya admitidos por el dashboard,
  fecha G e importe H. Totales y otras cuentas quedan fuera.
- Catálogo: el de Horas por mes y el inventario financiero operativo. Se añaden
  proyectos con actividad sincronizada de 2026; las abreviaturas de cuenta solo
  se admiten cuando un mismo ID exacto acredita una correspondencia única entre
  el catálogo y DataRevenue. No se vinculan por semejanza de prefijos.
- Costos: evidencia financiera ya preparada de cada proyecto, con tarifa mensual
  aplicada por el servicio existente. No se recalculan tarifas ni se preparan
  cierres al consultar. Se aplica la asignación ROC por país ya existente.
- Gestión DM: se excluye el costo de IDs terminados en `.DM`; no se eliminan
  ingresos publicados de esos IDs si existieran.
- Ejecución e inversiones se separan por las etiquetas existentes
  `INV_COMERCIAL`, `INV_PRODUCTO` e `INV_OPERATIVA`. Un `.000` sin clasificación
  confirmada permanece en Inversión por clasificar; no se infiere si la cuenta
  es de producto. No se altera el clasificador de las pantallas anteriores.
- Cada ID de registro Clockify se suma una sola vez. Discrepancias de importe,
  clasificación o mes entre copias se marcan pendientes.
- Utilidad disponible = revenue − costo total disponible. Margen disponible =
  utilidad / revenue × 100, únicamente con revenue positivo.

## Datos pendientes

Un mes sin ingresos publicados conserva `null`; no se interpreta como cero.
Un cero explícito en DataRevenue sí se conserva. Un costo vacío solo se muestra
como cero cuando existe evidencia preparada completa y cobertura sincronizada
del mes. Tarifas, cruces, registros sin mes, tareas y vínculos pendientes quedan
visibles, con importes y márgenes parciales señalados mediante asterisco.

Los proyectos compartidos entre cuentas sin asignación demostrada no reciben el
costo completo. En ROC se conserva la resolución por BOT/país del servicio actual.
La gráfica conserva huecos, importes negativos y márgenes fuera de 0–100%.

## Validación

- 33 pruebas backend enfocadas de historia, periodos y Horas por mes aprobadas.
- 534 pruebas frontend de Node aprobadas; pruebas nuevas distinguen pendiente,
  cero, centavos y dominios de la gráfica con pérdidas.
- Pruebas de navegador para la nueva sección y el diseño existente de cuenta:
  escritorio 1450 px, tableta 768 px y móvil 390 px; seis casos aprobados.
- Consulta del servicio con datos reales de GNP: 2.03 s en esta máquina. No se
  presenta como tiempo de carga completo del navegador.
- El navegador integrado no pudo conectar con el servidor local durante esta
  revisión; no se declara revisión visual manual con los datos reales.

Sin migraciones, cambios de tarifas, modificaciones a cálculos anteriores,
sincronizaciones, cambios de cierres, commit, push o cambios en Genesis.

## Corrección del contrato de respuesta

El primer endpoint devolvía el informe directamente; el frontend esperaba
`{data, meta}`. Esto provocó el error `data is undefined` en la pantalla real.
Se corrigió el endpoint para respetar el contrato común, sin cambiar los importes.
Se añadieron pruebas del servicio a través del endpoint y una prueba de navegador
que usa el endpoint real (sin interceptar su respuesta HTTP). Los 15 casos de
historia/API y navegador pasan en una misma ejecución; lint propio aprobado.

## Formato de Flor: inversiones y trazabilidad

Se leyó directamente la pestaña Profitability del Panel Scrum. Incluye Revenue,
Payroll (Operaciones y DM), Customer Service Cost (Sales, Product, Operations),
Gross Profit y Gross Margin, con columnas mensuales y detalle por proyecto.
La vista local separa Payroll de Operaciones de las inversiones comercial,
producto, operativa y por clasificar; mantiene fuera el costo del DM.

El detalle de inversiones permite filtrar mes, tipo y persona/proyecto/banda.
Muestra horas, banda, tarifa, costo preparado, etiquetas, periodo de banda,
fuente de tarifa e IDs originales. No multiplica nuevamente ni duplica costos.
Los registros sin tarifa conservan importe pendiente y las inversiones sin
etiqueta siguen por clasificar: falta identificar las excepciones de cuentas
producto/agentes antes de aplicar una clasificación automática distinta.

El formato también contiene Bookings, Recognized Revenue, Project/Recurring
Backlog, Past due A/R y Account GM Comercial. No se añadieron cifras sustitutas:
falta validar equivalencia de fuentes, periodos y fórmula del margen comercial.
Los checks de Revenue/Payroll del formato devolvieron #N/A; no se usan como KPI.

Se corrigió el vínculo de un alias de cuenta ya presente en el catálogo solo
cuando otro ID exacto demuestra una equivalencia única; conserva propietarios
adicionales y rechaza alias ambiguos. No modifica vínculos ni cierres guardados.
Validación enfocada: 13 pruebas backend, 3 Node y 5 navegador (incluye filtros,
IDs de origen y anchos 1450/768/390). Sin cambios en Genesis ni históricos.

## Filtro financiero por cuenta: desde 2026

El límite 01/01/2026 es exclusivo de la página de cuenta y de sus APIs de
Finanzas e historia financiera. Se valida también cuando las fechas llegan por
URL (año, trimestre, mes o rango). No se modificó el parser compartido ni los
filtros de EVA, Facturabilidad, Capacidad, Costos globales o Horas por mes.

Tarjetas, gráfica, tabla mensual, proyectos e inversiones usan el mismo rango.
En meses parciales se filtra por la fecha original del ingreso y del registro,
no se prorratean costos. Un costo sin fecha suficiente queda señalado pendiente.
Para rangos entre años se leen las preparaciones anuales ya existentes de cada
año. No se prepara ni se reescribe ningún cierre al consultar. Los años sin
costos preparados conservan sus faltantes, aunque existan ingresos proyectados.
Las etiquetas y columnas muestran los meses y años seleccionados.

La tarjeta de Cobranza conserva la fórmula anterior y recibe el mismo rango.
La comparación independiente sin inversión .000 deja de mostrarse en esta
pantalla para mantener el alcance uniforme de tarjetas y gráfica, sin costo DM.

Validación enfocada: 63 backend (incluye API, fechas compartidas y Horas por mes),
13 Node y 24 navegador (cuenta, filtros, móvil, 2027 y Horas por mes), cada alcance
en una corrida final. Lint propio aprobado. El comando mypy de pages sigue con
468 errores en 60 dependencias ajenas; no quedan errores en los archivos propios
modificados por este cambio. No se declara aprobación del tipado global.

## Comparación coordinada con y sin inversión .000

Se restituye el control Incluir inversión .000 como comparación común de tarjetas,
gráfica y desgloses del periodo. La decisión anterior de ocultarlo queda sustituida
por esta implementación. Un único dato preparado se conserva en memoria; alternar
no vuelve a consultar fuentes, no recalcula tarifas y no escribe datos ni cierres.

Payroll reúne el costo disponible de proyectos normales, aun si sus horas tienen
etiquetas de inversión. La inversión .000 se reconoce por ID exacto con la regla
existente de investment_accounts, no por etiquetas de proyectos normales. La API
expone ambas partes aparte de los importes originales, que permanecen intactos.

El desglose muestra inversión .000 disponible, aplicada y sus clasificaciones.
Al excluirla, aplicada es cero explícito; disponible conserva sus importes o sus
pendientes. Revenue y Cobranza no cambian. El costo seleccionado y el margen se
actualizan de forma uniforme, también por proyecto y con las fechas seleccionadas.
La gráfica distingue la contribución .000 del costo total y aclara que ya está
incluida en este; los ajustes negativos conservan el signo. El detalle abierto se
mantiene al alternar. Sin vínculos o tarifas confirmados, .000 permanece pendiente.

Validación enfocada final: 54 backend, 15 Node y 27 navegador (escritorio y móvil,
importe conocido/pendiente, mismo Payroll, sin consultas adicionales y Horas por
mes). Lint propio aprobado. Nueve conjuntos de datos protegidos conservan huellas,
incluidos registros, preparaciones financieras y cierres. No se declara suite
completa ni se hizo sincronización, commit o push.

## Retiro de CatalagoProyectos y vínculo actual de FCM.000

La sincronización y la construcción de clientes/proyectos ya no leen la pestaña
retirada. Tampoco se refresca desde Facturabilidad. Se guardó una única referencia
local de las 507 filas ya utilizadas, bajo __project_classification_archive__, con
su fecha original. Los lectores heredados reciben esa referencia local mediante
compatibilidad; no dependen de que la pestaña siga existiendo en Google.

Los lectores de hojas almacenadas, capturas locales y fuentes financieras resuelven
la referencia archivada localmente. ROC usa los mismos valores y conserva el nombre
de identidad histórico al formar sus firmas, para no invalidar cierres publicados.
Los registros de catálogo cuya única fuente era la hoja retirada se conservan como
evidencia histórica y no se usan para resolver la propiedad actual de la cuenta.

FCM.000 se relaciona con Femsa Salud Ecuador mediante Proyectos (FCM.001),
DataRevenue (RAAS.FCM.001) y el proyecto exacto sincronizado de Clockify. El
resolvedor reconoce RaaS como prefijo de servicio y rechaza familias que correspondan
a varias cuentas. No se fusionaron nombres de clientes ni se renombró Clockify.

Comando aplicado: python manage.py retire_project_catalog --prepare-current.
Se añadió solamente el costo faltante de FCM.000 a la preparación del corte actual,
con el motor vigente de horas y tarifas, sin republicar otras preparaciones.
Motor: 2,059.94 USD; suma de meses ya redondeados en la vista: 2,059.93 USD. La
pequeña diferencia de redondeo no se forzó. Los pendientes de clasificación y de
otros proyectos siguen visibles; no se modificaron los ingresos de DataRevenue.
El comando es repetible: nunca reemplaza el archivo de referencia ni un costo ya
registrado. Para nuevas instalaciones debe ejecutarse una vez tras importar fuentes.

Auditoría: todos los registros previos de nueve conjuntos protegidos permanecen
idénticos; se añadió un único FinancialProjectCost. Las firmas ROC comprobadas de
enero y diciembre se conservaron. No se modificaron horas, tarifas ni cierres.

Validación final de la retirada: 249 pruebas backend enfocadas en una corrida,
17 Node y 15 navegador. Incluye captura local, archivo, sincronización, cierres,
paridad GSE, ROC y finanzas de cuenta. Lint propio y diff --check aprobados;
no se declara suite completa.
