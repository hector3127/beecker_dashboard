# Presupuesto financiero del proyecto: sólo desde Finanzas

30/11/2026. Aclaración de Héctor: no quiere capturar presupuestos en el
dashboard. Deben extraerse de Finanzas si existen. Esta decisión sustituye
la primera implementación manual del mismo día.

## Estado actual de la fuente

DataRevenue sincronizada contiene Status, Cliente, Nombre de la oportunidad,
Service Type, Project ID, Horas vendidas, Fecha Revenue Ajustado,
USD Global Adj y Gross Margin Comercial. No contiene un presupuesto
monetario de costo explícito. Los ingresos y el margen comercial se
conservan con su significado original: no se convierten en presupuesto
aprobado ni se derivan importes para llenar la tarjeta.

En Ejecutivo IXB/RaaS/SaaS, Finanzas del proyecto conserva el costo consumido
existente y muestra presupuesto/saldo no disponibles mientras falte el dato.
No hay formulario ni botón de edición. El panorama y las reglas de horas,
salud, EVA y Finanzas conservan sus cálculos.

## Lectura automática

`GET screens/proyectos/<id>/presupuesto-financiero/` lee la copia local
sincronizada de DataRevenue y devuelve la fecha de esa sincronización.
Requiere view_operations con alcance de portafolio y view_costs. POST no
está habilitado. No descarga proveedores, escribe registros o usa caché
compartida al consultar.

El lector reconoce una columna explícita `Presupuesto de costo (USD)` o su
equivalente en inglés `Cost Budget (USD)` (también sin paréntesis). No toma
columnas genéricas Budget, horas, ingresos ni margen como presupuesto USD.
Es un dato total de costo del bloque, no una distribución mensual. Finanzas
debe publicar ese campo con ese significado antes de utilizarlo.

Se consulta el Project ID exacto, sin propagar el presupuesto del padre a
S#/CR#. Repeticiones mensuales idénticas de la misma oportunidad se leen
una sola vez. Valores contradictorios, oportunidades distintas, datos
inválidos o ausencia de campo quedan pendientes para conciliar en origen.
Se usan los mismos estados reconocidos por Finanzas; filas canceladas no
aportan presupuesto. No se cargan excepciones ni importes particulares.

Saldo = presupuesto financiero − costo consumido, sólo cuando ambos se
conocen y el costo está completo. Cero explícito admite saldo pero no
porcentaje. Los datos conservan precisión y la pantalla presenta enteros
con separador de miles. La sección reutiliza la petición de costo existente.

## Retirada de captura manual

Se retiraron diálogo, POST, modelo y migración 0017 creados en la entrega
inmediatamente anterior. Antes de revertir esa única migración local se
verificó que la tabla tenía cero registros. No se eliminaron presupuestos,
fuentes, históricos ni tablas previas. Se confirmó que la tabla manual ya
no existe y makemigrations no detecta diferencias. No quedó una dependencia
de captura manual ni una tabla nueva que trasladar a Genesis por esta función.

## Verificación y pendientes

- 28 pruebas backend/E2E dirigidas aprobadas en una corrida: fuente actual
  sin presupuesto, lectura de importes explícitos, siguientes sincronizaciones,
  no duplicación de totales, separación de bloques, conflictos, invalidez,
  cero, permisos, POST rechazado, costo parcial y vistas sin captura manual
  en escritorio/móvil. Incluye regresiones de Costo consumido.
- 37 pruebas Node de presupuesto, cliente de datos, runtime y panorama
  aprobadas en una corrida; Ruff dirigido, Django check y migraciones válidos.
- Capturas `finance-source-1450.png` y `finance-source-390.png` en
  outputs/project-financial-budget-20261130 contienen presupuestos de prueba,
  no datos financieros reales. Diseño inspeccionado sin desborde.
- Lectura real del 30/11: budget=null y mensaje de campo ausente, sobre la
  copia sincronizada a las 11:59 México. No se modificó DataRevenue.

Para mostrar presupuesto y saldo reales falta que Finanzas publique el
presupuesto de costo por ID, con moneda y alcance claros, en la fuente
sincronizada. Detalle por persona/mes, revenue/margen por bloque y otros
gastos siguen fuera de esta entrega. Sin push ni despliegue.
