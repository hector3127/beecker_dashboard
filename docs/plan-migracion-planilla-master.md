# Migración gradual de personal a Planilla Máster

Fecha: 15/12/2026. Solicitud de Héctor: sustituir progresivamente Bandas/rol
por Planilla Máster - Operaciones como catálogo de personal.

## Pendientes resueltos el 16/12

Se completaron los cuatro IDs vacíos del catálogo de Andrés Zayas, Carlos
Alfonso Sánchez, Rafael Oviedo y Carlos Jair Montiel con sus vínculos únicos
de Planilla. El catálogo distingue ahora esas cuentas confirmadas de otras
cuentas con actividad exclusivamente anterior a 2026; no cambia los IDs de las
horas originales ni descarta conflictos dentro del periodo migrado.

Se corrigió el aviso que confundía una banda vigente posterior con un
movimiento antiguo: Enrique Yael Badillo y José Bernabé Ortiz conservan sus
bandas/fechas y ya no tienen ese falso aviso. No se importó nuevamente Planilla
ni se modificaron fuentes, tarifas, vigencias o cierres. Evidencia de aplicación
acotada y conservación en outputs/planilla-pendientes-20261216/resolution-applied.json.
Pasan 69 pruebas dirigidas y Ruff.

## Dependencias y textos revisados el 16/12

La sincronización normal conserva las copias históricas existentes de
Bandas/rol y Banda salarial sin refrescarlas; una selección explícita permite
revisarlas cuando corresponda. Los consumidores nuevos y la firma ROC de
meses migrados usan Planilla. Permanecen las rutas históricas y --legacy.
GSE renueva únicamente las lecturas que requiere el año consultado.

Las etiquetas de Capacidad responden a la fuente real del mes, y las ayudas
de GSE/costos/diccionario distinguen Planilla de periodos anteriores. Las
referencias restantes a Bandas/rol son necesarias para históricos, importación
inicial, compatibilidad y pruebas; no se deben borrar indiscriminadamente.

La caché temporal (.cache) sigue activa para acelerar consultas. Los resultados
preparados en la base también siguen en uso; ninguno sustituye a la fuente RH.
No se eliminaron cachés, cierres ni copias de datos. Verificación local sin
cambios en 23 cierres, 117 observaciones ROC ni las 556,357 entradas Clockify.
Evidencia: outputs/planilla-dependencias-20261216/verification.json.

## Comando de cierre migrado el 16/12

Desde diciembre, publish_facturability_close usa la plantilla validada de
Planilla sin leer Bandas/rol. Conserva cálculos, alcance, redondeos y revisiones
históricas. Rechaza fuentes parciales, cortes de mes incompleto y cambios de
revisión durante el cálculo. Los meses anteriores mantienen su ruta histórica.
Sin evidencia RH del mes que se quiere cerrar no reconstruye con la plantilla
actual: exige conciliación de la referencia histórica.

Se añadió --dry-run para revisar métricas/CSV sin publicar. Los 23 registros
reales de cierre permanecen sin cambios; no se publicó ninguno. Pasan 53
pruebas dirigidas. Evidencia en
outputs/planilla-cierre-facturabilidad-20261216/verification.json.

## Actualizador de IDs migrado el 16/12

El actualizador ya no modifica Bandas/rol ni el libro de Planilla: guarda
vínculos y evidencia de identidad en la base local. Usa usuarios Clockify o
los IDs presentes en horas sincronizadas; el RPC no construye contexto GSE
con escritores. Conserva coincidencias únicas y deja conflictos pendientes.
La evidencia sobrevive a futuras importaciones de RH y no cambia su fecha
de observación. Sin RH válida se rechaza la acción, sin respaldo al escritor
antiguo. Históricos de consulta y cálculos anteriores se conservan.

Verificación local sin red: 158 personas vinculadas y 54 sin coincidencia,
sin cambios de revisión RH ni de horas/tarifas/orígenes. 270 pruebas backend
y una de navegador pasan. Evidencia en outputs/planilla-ids-20261216/.

## Avance del 16/12: vista antigua de asignaciones

Desde diciembre de 2026, load_capacity_base sustituye la lectura de Bandas/rol
por el directorio importado de Planilla. Conserva las asignaciones de Recursos,
sus conceptos/tipos/horas, el motor de reglas y la fórmula mensual original.
No aplica el filtro de cinco áreas ni el calendario ROC del reporte separado.
Los meses anteriores mantienen su resultado original; las referencias ambiguas
siguen pendientes y no provocan que se pierdan horas de asignaciones.

Prueba real local: 56 asignaciones compartidas conservan todos sus datos de
cálculo; 63 personas RH frente a 67 anteriores. La vista conserva 22 días × 8 h
y 65 nombres visibles, incluidos dos con empleo pendiente. Se identifican
14 referencias sin vigencia en el directorio. Caché mensual ligado a revisión
RH. 175 pruebas backend pasan; comparación en
outputs/planilla-asignaciones-20261216/comparison.json.

## Avance: catálogo e Inversión por especialidad

### Costos y márgenes: lector implementado

Continuación autorizada: desde diciembre de 2026 la banda financiera se
consulta en Planilla, conservando Master rates, prioridad mensual CrossMargen,
fórmulas, selección de horas y meses anteriores. El adaptador Clockify conserva
la valoración histórica anterior de Banda salarial. Las tarifas anuales
importadas de Rentabilidad no sustituyen las utilizadas por estos lectores.
La información desconocida queda pendiente; no vuelve a la plantilla antigua.

Comparación de evidencia publicada: 110,984 registros anteriores a diciembre
conservan exactamente la tarifa. Diciembre tiene 3,230 iguales y 274 diferencias
de banda/cobertura. Hay 11 casos de identidad o vigencia para revisar; listado
en outputs/planilla-costos-margenes-20261215/pendientes_diciembre.csv.
Los costos y márgenes locales se regeneraron con cobertura parcial explícita.

Implementados el 15/12/2026. Con Planilla configurada, el catálogo ya no
lee Bandas/rol ni Banda salarial para personas o IDs. Planilla aporta el
nombre oficial y vínculo confirmado; Clockify conserva a los usuarios con
horas aunque no figuren en RH. Los alias manuales se respetan y los IDs
ambiguos quedan pendientes. Sin importación válida no se vacía el catálogo.

Inversión mantiene los mismos registros preparados, proyectos, tags y horas.
Usa ID del registro original para consultar la especialidad de referencia
actual en Planilla; no presume historial de departamentos. Para ex empleados
sin departamento acreditado conserva Sin especialidad. Totales conciliados:
608.67 h operativas y 621.83 h comerciales; sólo 0.25 h sin especialidad.

Catálogo local actualizado: 281 personas, 195 con ID. Cuatro nombres requieren
revisión de identidad. La evidencia está en
outputs/planilla-catalogo-inversion-20261215/comparison.json.

Los consumidores vigentes están migrados. Queda conciliar las identidades,
vigencias y referencias RH pendientes; la ruta histórica se conserva por
decisión de negocio y no constituye una migración pendiente del mes actual.
Las consultas históricas previas al corte conservan su fuente aprobada.

## Punto de partida comprobado

- Planilla ya está importada en tablas propias de Rentabilidad. La consulta
  local del 15/12 confirma revisión 1, sin error de sincronización.
- Existen personas vinculadas a Clockify, periodos laborales, movimientos y
  aumentos de banda. No todos los movimientos acreditan un histórico completo.
- Rentabilidad ya utiliza bandas documentadas por fecha y tarifas anuales para
  su estimación operativa. Esto todavía no sustituye el costo financiero.
- Esfuerzo recupera el rol del bloque exacto de Azure. Aún no utiliza el puesto
  de Planilla como referencia cuando ese rol falta.
- Bandas/rol alimenta catálogos, GSE, Capacidad, Facturabilidad, ROC y costos.
  Además existe Banda salarial: es otra hoja y sus lectores deben inventariarse
  por separado. Cambiar el catálogo no equivale a sustituir todas las tarifas.

## Fuentes por concepto

| Concepto | Fuente prevista |
| --- | --- |
| Identidad, puesto, banda, altas, bajas y reingresos | Planilla Máster con evidencia de vigencia |
| Identidad del registro y horas reales | Clockify, vinculado por ID de usuario |
| Función específica dentro de un proyecto | Recursos o Azure del bloque exacto |
| Puesto de referencia cuando falte la función del proyecto | Planilla, identificado como puesto de la persona |
| Tarifa estándar por banda y ejercicio | Master rates y AnnualRateSchedule |
| Presupuesto de horas por persona | Asignación operativa aprobada; no se deduce de Planilla |
| Costos financieros e históricos aprobados | Fuente vigente hasta conciliar y acordar la sustitución |

## Etapas y condiciones de avance

### 1. Cobertura e identidad

Diagnóstico implementado y ejecutado el 15/12/2026. Auditar localmente desde
01/01/2026: personas con horas, vínculo Clockify único, puesto y banda
disponibles, periodos laborales, duplicados, reingresos y conflictos.
Separar personas sin horas de quienes sí afectan reportes. Listar diferencias
frente a Bandas/rol con origen y fecha, sin corregir identidades por similitud.

Definir la consulta compartida de personal por fecha para evitar que cada
pantalla reconstruya vigencias de forma distinta. Diferenciar consulta de puesto
actual y consulta histórica. Si un dato no puede acreditarse, devolver pendiente.

Salida: matriz de cobertura y excepciones. Una persona con varios candidatos
no se vincula automáticamente. No aplicar la banda actual a meses anteriores.

Resultado inicial (base local, 01/01–15/12/2026): 191,100 registros positivos,
137 usuarios con horas; 116 con vínculo único a Planilla y 21 sin vínculo.
Los 29 registros de duración cero no cuentan como consumo. No hay registros
sin fecha ni ID de usuario en este corte. Planilla contiene 212 personas;
96 no tienen horas en el periodo y no se tratan como consumo sin cobertura.

Pendientes por persona, con superposición: 12 con horas sin vigencia laboral
acreditada, 40 con banda histórica pendiente, 86 con puesto histórico pendiente
y 22 con diferencias de banda frente a Bandas/rol. Dos conflictos de banda
vigente/histórico ya señalados por la importación (Enrique Yael Badillo Gutiérrez
y José Bernabé Ortiz Baizano). Se observaron 7 personas con varios periodos
laborales, sin solapamientos detectados en el alcance. No se hallaron IDs de RH
duplicados ni nombres Clockify compartidos por varios IDs en los registros con
horas de este corte. Esto no prueba ausencia de homónimos en toda la empresa.

Consulta compartida de personal: `WorkforceDirectory.current` distingue el
puesto actual observado; `at` consulta empleo, puesto y banda por fecha,
con motivos de pendiente separados. Reutiliza la resolución de bandas existente
sin exigir una tarifa para acreditar la banda. No está activada en consumidores
operativos; esa integración corresponde a la etapa 2.

Comando reproducible de sólo lectura:

```powershell
.\.venv\Scripts\python.exe manage.py audit_workforce --hasta 2026-12-15 --salida outputs/planilla-etapa1-20261215
```

Evidencia: `resumen.md`, `personas.csv`, `pendientes.csv` y `auditoria.json` en
esa carpeta. El JSON conserva observaciones mensuales Clockify, revisiones,
orígenes, personas sin horas, reingresos y conflictos. La auditoría no descarga
proveedores, escribe vínculos, publica reportes ni modifica cierres. Se rechaza
una consulta si cambian las revisiones de fuentes durante el diagnóstico.

Saneamiento pendiente: confirmar con RH los 21 vínculos, las vigencias y las
diferencias; validar el uso de la cuenta Time Tracker BeeckerCo sin excluirla
automáticamente. Separar datos faltantes de casos fuera de la plantilla o de
periodos de contratación distintos. Los CSV permiten revisar puestos de
Planilla y roles de Bandas/rol sin asumir que significan la misma función.

### 2. Puestos y bandas visibles en proyectos

Piloto implementado el 15/12/2026 en el detalle compartido de proyecto y las
tablas de Ejecutivo y Esfuerzo IXB/RaaS/SaaS. Puesto y banda de Planilla se
presentan como referencia con fecha, procedencia y revisión; se conservan
separados del rol del proyecto y de la banda/tarifa utilizada por Finanzas.
La búsqueda de Esfuerzo admite puesto y banda, además de persona y rol.

Ampliado el mismo día: Esfuerzo AER/T&M y la tabla compartida de carga por
recurso muestran la referencia con la misma resolución de identidad. La banda
financiera se identifica como Banda de costo y conserva su valor. Las
preparaciones AER también se invalidan al cambiar la revisión de Planilla.
No se reactiva la pantalla legada de asignaciones ni se modifican sus editores.

Se vinculan los IDs originales de Clockify de los registros seleccionados con
la identidad única importada de RH. Una asignación sin horas admite nombre
completo exacto y único en RH. Un registro sin identidad original o una fila
que reúne varios IDs permanece pendiente; no se aplica coincidencia parcial.

Vigentes: referencia actual a la fecha de observación de Planilla. Bajas:
referencia histórica al último registro del recurso en el alcance consultado,
sólo si existe evidencia de puesto/banda en esa fecha. Conflictos de banda
quedan pendientes; un error de importación señala actualización pendiente.
Una revisión de Planilla invalida la preparación del proyecto; la consulta
rechaza una mezcla de revisiones sin afectar el consumo disponible.

Comprobación con datos reales: CFC.005_S2, 11 personas, 9 puestos y 11 bandas;
Joshua Daniel Nicho Escobar y Brayan Camilo Bravo Fierro conservan puesto
histórico pendiente. GPO.007, 10 personas, 7 puestos y 9 bandas. Los campos
numéricos de presupuesto, consumo, costos, distribución y asignaciones son
idénticos con y sin la nueva referencia. Evidencia local:
`outputs/planilla-etapa2-20261215/verificacion-real.json`.

Piloto con CFC.005_S2 y un proyecto sin asignaciones en Recursos, ampliando
después a proyectos con roles manuales y personas dadas de baja.

- Conservar prioridad de la función confirmada del proyecto.
- Mostrar el puesto de Planilla como referencia explícita cuando falte esa
  función; no convertir automáticamente Mid-level PM en Scrum Master.
- Conservar horas asignadas y saldos pendientes cuando no exista presupuesto
  individual, aunque sí conozcamos el puesto y la banda.
- Incorporar la revisión de Planilla a las dependencias del reporte preparado
  para que una actualización de RH se refleje en pantalla.

Salida: personas correctamente identificadas, origen consultable y horas,
presupuesto y costos previos sin diferencias introducidas por este cambio.

### 3. Plantilla operativa y capacidad

ROC integrado el 15/12/2026 tras confirmación de Héctor: calendario de diciembre
conservado en 23 días × 8 h, población desde Planilla Máster. 15 personas,
2,760 h de capacidad mensual. Empleados sin horas incluidos, consumo por ID y
vigencia, residentes confirmados/Comida excluidos. Se mantiene el calendario
ROC persistido e históricos anteriores. No se prorratea con festivos generales.

Activado por autorización de Héctor el 15/12/2026 para diciembre y siguientes
(PLANILLA_CAPACITY_FROM_MONTH=2026-12). La plantilla y vigencias de las cinco
áreas de ejecución salen de Planilla Máster. Se conserva la exclusión explícita
de capacidad de Luis Enrique García Rivera; se muestra su motivo y el empleo
vigente por separado. ROC y otros departamentos mantienen alcance separado.

Reingresos se representan por días elegibles, sin rellenar huecos entre
contrataciones. Se usa Vigente como referencia del mes observado; movimientos
viejos con área general Operaciones no desplazan el departamento actual. Los
movimientos efectivos del mes delimitan transferencias de área. Si faltan
evidencias de un mes anterior a la observación RH, no se reconstruye ese corte.
Identidad pendiente no asigna horas por nombre; falta de tarifa no excluye
capacidad. Origen, fecha, pendientes y exclusiones están visibles en instalada.

Cotejo local: 38 personas con horas y capacidad previas idénticas; entran
Alberto Pérez Díaz y Octavio Ibarra, salen Joshua Nicho y Enrique Badillo de
esta población. 40 personas; 7,040 h de mes completo y 3,520 h al 15/12.
Evidencia: outputs/planilla-capacidad-20261215/comparacion.json. Preparaciones
locales de Capacidad, Facturabilidad diciembre y Operativa actualizadas sin red.

Pendiente para ampliar el alcance:

Incorporar periodos de alta, baja y reingreso al cálculo de población desde
2026. Definir y validar el mapa de puestos/departamentos hacia las áreas
operativas y el alcance ROC. No incluir automáticamente toda la empresa.

Mantener las reglas vigentes de calendario, jornada, ajustes, exclusiones y
corte. Comparar por persona, mes y área, comenzando con un mes abierto; luego
revisar meses anteriores en informes de comparación, sin republicar cierres.

Salida: conciliación de personas, días y capacidad; cada diferencia explicada
por evidencia. Activar el consumidor de Capacidad sólo después del cotejo.

### 4. Facturabilidad y GSE

Lectores anuales por lotes y caché integrados el 15/12/2026: registros desde el
mes de transición usan RH y los anteriores conservan clasificación histórica.
Los años completos posteriores no leen Bandas/rol para la plantilla. Caché
anual ligada a la revisión RH; 110 pruebas GSE válidas. Capacidad ROC espera
confirmar el calendario de diciembre (23 días × 8 h) antes de cambiarlo.

GSE mensual integrado el 15/12/2026: identidades y vigencias de RH, horas
locales, categorías nativas. Sin vínculo o sin vigencia/departamento confirmado,
las horas permanecen en Por confirmar. Selector con etiquetas del reporte.
Conserva Comida y fines de semana del alcance GSE; no equivale a Capacidad.
Pendiente: consumidores anuales por lotes/cachés legadas y capacidad ROC.

Facturabilidad del portal integrada el 15/12/2026 para diciembre en adelante:
usa directamente la población y matriz local de Capacidad, sin lectura previa
de Bandas/rol ni conexión externa. El cotejo real coincide en 40 personas,
3,520 h de capacidad al corte y 2,499.5 h facturables. Se mantienen los meses
anteriores, correcciones explícitas y el reporte ROC separado. GSE independiente
y su alcance por departamento siguen pendientes de migración.

Usar la misma plantilla y clasificación validadas en Capacidad para que
numerador y denominador correspondan a las mismas personas y fechas.
Verificar registros sin vínculo, cambios de área, meses parciales y personas
con horas fuera de su vigencia. Mantener visibles esas excepciones.

Salida: conciliación por mes, área y recurso. Los cierres publicados y KPI DM
persistidos conservan su fuente y resultado; una comparación no los reemplaza.

### 5. Bandas y costos

Reutilizar la resolución histórica ya desarrollada en Rentabilidad. Comparar
en paralelo bandas, tarifas, horas valoradas y pendientes por persona/mes.
Mantener tarifa del mismo ejercicio y cada registro Clockify contado una vez.

La banda de RH y su tarifa estándar no prueban un costo contable real. Antes
de cambiar márgenes financieros, documentar las diferencias frente a CrossMargen,
Bandas/rol y Banda salarial y confirmar la fuente oficial con Finanzas.

Salida: conciliación por registro y reporte, impactos explicados y sustitución
controlada por consumidor. No sustituir globalmente el lector de tarifas.

### 6. Retiro de la dependencia anterior

Inventariar y retirar las lecturas activas de Bandas/rol para el alcance migrado:
catálogos e IDs, proyectos, capacidad, GSE, facturabilidad, ROC y costos acordados.
Actualizar ayudas y procedencia de datos sólo cuando cambie realmente la fuente.

Conservar la evidencia necesaria para periodos previos a 2026 y cierres aprobados;
el retiro no autoriza borrar hojas ni históricos. Una ausencia en Planilla queda
pendiente, sin mezclar silenciosamente dos fuentes.

Salida: consumidores migrados identificados, sin dependencia operativa residual
de Bandas/rol en el alcance acordado, y recuperación por consumidor documentada.

## Ejecución y verificación

- Avanzar por consumidor; importación de RH, habilitación de pantallas y cambios
  de cálculos son pasos distintos. Mantener una comparación reproducible antes
  de sustituir cada cálculo.
- Reutilizar sync_workforce y sync_dashboard. Conservar la última revisión
  válida y advertir fallos; una lectura fallida no vacía la plantilla.
- Publicación idempotente y revisión de fuentes: no crear versiones idénticas,
  copias completas de la base ni archivos diarios sin retención.
- Probar identidad ambigua, homónimos, altas/bajas a mitad de mes, reingresos,
  cambios de puesto/banda, solicitudes no ejecutadas, falta de tarifa y cambio
  de ejercicio. Comparar cifras y pendientes, además del diseño en navegador.
- No regenerar referencias congeladas de cálculo para aceptar diferencias.
- Las tareas programadas y los cierres automáticos permanecen deshabilitados
  hasta la integración y acuerdos en Genesis. Este plan no autoriza despliegue.

## Estado de este plan

Etapa 1: diagnóstico y consulta compartida implementados; resolución de casos
con RH pendiente. Etapa 2: piloto de referencia de personal implementado y en
revisión, ampliado a Esfuerzo AER/T&M y a la tabla compartida. Etapa 3 activa
desde diciembre de 2026 en Capacidad de ejecución; alcance histórico y ROC
pendientes. Etapas 4–6 pendientes de conciliación por consumidor. La
importación básica y la estimación
estándar de Rentabilidad ya existen. Siguiente trabajo: revisar alcance de
centros de costo y cobertura histórica, conservando pendientes de identidad
y vigencia. No se ha sustituido la fuente financiera ni su tarifa.
