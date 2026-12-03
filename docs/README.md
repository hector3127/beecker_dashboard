# Documentación del proyecto

## Entrada

- [AGENTS.md](../AGENTS.md): reglas para trabajar en este repositorio.
- [Plan de integración en Genesis](plan-integracion-genesis.md): estado, decisiones, tareas y registro de traspaso.
- [Inventario de páginas y API](inventario-integracion-genesis.md).

## Reglas de negocio

- EVA: [inventario activo](eva-inventario-activo.md), [Azure y Clockify](eva-azure-clockify.md), [fecha de corte](eva1-fecha-corte.md), [inventario Summary](inventario-summary.md), [métricas persistidas](inventario-eva-metricas.md), [cierres mensuales](cierres-mensuales-eva.md).
- KPIs de DM: [reglas](kpis-dm-reglas.md) y [periodos persistidos](kpis-dm-persistidos.md).
- [Capacidad del equipo](capacidad-equipo.md), [horas mensuales por cuenta](reporte-horas-mensuales.md), [diccionario de datos ejecutivo](diccionario-datos-ejecutivo.md).
- [Permisos y alcance](permisos.md).
- [Diseño de proyectos](diseno-proyectos.md) y [modo oscuro en Genesis](diseno-modo-oscuro.md).

## Datos y operación

- [Cómo se llena la base](llenado-de-la-base.md), [manual de la base](manual-base-de-datos.md), [fuentes persistentes](fuentes-persistentes.md), [histórico de Azure](historico-azure.md), [ejecución programada](ejecucion-programada.md).
- [Manual de usuario](manual-usuario.md).

## Cambios recientes y pendientes

- [Revisión con Finanzas](revision-finanzas-20261201.md), [pendientes para
  Florencia](pendientes-datarevenue-2026-11-27.md) y [seguimiento de excepciones
  financieras](seguimiento-excepciones-financieras-20261130.md).
- [Capturas y registros en la base](capturas-base-datos-20261201.md),
  [IA con Gemini](ia-gemini-20261130.md) y [sincronización
  nocturna](sincronizacion-nocturna-20261201.md).
- [Diagnóstico del conteo ROC](diagnostico-roc-conteo-20261202.md).

Los documentos de reglas, conciliaciones y traspaso se conservan para poder
rastrear las decisiones. `outputs/` contiene evidencia local y entregables
de revisión: no se versiona y no es una fuente de datos de la aplicación.

El historial de migración, auditorías e integraciones anteriores vive en Git.
