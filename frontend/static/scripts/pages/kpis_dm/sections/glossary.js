// @ts-check
// Glosario de indicadores de KPIs DM, con la presentación del de Business Overview.
import { el, svg } from "#app/lib/dom.js";

const ICONS = {
  load: [["path", { d: "M4 20v-7h3v7ZM10 20V8h3v12ZM16 20V3h3v17Z" }]],
  clock: [["circle", { cx: 12, cy: 12, r: 10 }], ["path", { d: "M12 6v6l5 3" }]],
  check: [["circle", { cx: 12, cy: 12, r: 10 }], ["path", { d: "m8 12 3 3 5-6" }]],
  alert: [["path", { d: "M12 3 2 21h20L12 3Z" }], ["path", { d: "M12 10v5M12 18v1" }]],
  calendar: [["rect", { x: 4, y: 5, width: 16, height: 16, rx: 2 }], ["path", { d: "M8 3v4m8-4v4M4 10h16" }]],
  info: [["circle", { cx: 12, cy: 12, r: 10 }], ["path", { d: "M12 11v6M12 7v1" }]],
  book: [["path", { d: "M12 5c-3-3-8-3-10-2v16c2-1 7-1 10 2 3-3 8-3 10-2V3c-2-1-7-1-10 2ZM12 5v16" }]],
};

/** @param {keyof typeof ICONS} name */
const icon = (name) =>
  svg("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", "stroke-width": 1.8, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true" },
    ...ICONS[name].map(([tag, attrs]) => svg(/** @type {string} */ (tag), /** @type {any} */ (attrs))));

/** @type {{ name: string, icon: keyof typeof ICONS, terms: [string, string, keyof typeof ICONS][] }[]} */
const GROUPS = [
  {
    name: "Carga y tiempo",
    icon: "load",
    terms: [
      ["TP · carga total", "Total de proyectos asignados al DM en el corte guardado. Incluye suspendidos y proyectos con datos pendientes; es la base para calcular T y C.", "load"],
      ["T · en tiempo", "Indica qué proporción de la carga no tiene retraso. T: proyectos con desviación ≤ 0 / TP × 100. Cero días de desviación cuenta como en tiempo; un proyecto sin fecha suficiente no se acredita como cumplido.", "clock"],
      ["Fuera de tiempo", "Cantidad de proyectos con días de retraso mayores que cero. Un proyecto también puede estar fuera del presupuesto de horas; los dos conteos no se suman para obtener proyectos únicos.", "alert"],
      ["Mejor y peor racha", "Mejor: DM con más meses al 100% de C. Peor: DM con más meses entre 0% y 50% de C. Se usa el rango de meses seleccionado y sólo meses con datos; no tienen que ser consecutivos.", "load"],
    ],
  },
  {
    name: "Costo",
    icon: "check",
    terms: [
      ["C · cumplimiento en costo", "Mide cumplimiento del presupuesto de horas, no utilidad ni margen en dinero. C: proyectos con avance ≤ 100% / TP × 100. Consumir exactamente el presupuesto cuenta como cumplimiento; un porcentaje C más alto es mejor.", "check"],
      ["Fuera de costo", "Cantidad de proyectos que consumieron más horas que su presupuesto (avance mayor a 100%). No expresa un importe en USD. Puede coincidir con los proyectos fuera de tiempo.", "alert"],
      ["Datos pendientes", "El guion (—) significa información insuficiente, no cero. Un proyecto pendiente permanece en TP, pero no se acredita como cumplimiento de T o C. Por eso los porcentajes pueden ser parciales.", "info"],
    ],
  },
  {
    name: "Periodos",
    icon: "calendar",
    terms: [
      ["Corte mensual", "Consulta la captura guardada del mes y conserva su fecha real. El cierre de referencia es el último lunes a jueves del mes. Un mes sin captura queda pendiente; un cierre aprobado no se reconstruye con datos actuales.", "calendar"],
      ["Histórico por trimestre", "Promedio de los valores mensuales disponibles del trimestre, no sólo del último mes. TP es la carga mensual promedio; T y C promedian sus porcentajes. Los meses sin dato se excluyen, no cuentan como cero.", "load"],
      ["Mes o trimestre abierto (*)", "El asterisco señala un periodo provisional o incompleto. Sus cifras pueden cambiar al completar las capturas; un mes futuro o sin información no se presenta como cero.", "info"],
      ["Filtros y comparación", "El mes controla tarjetas y tabla por DM; el año controla tendencia e históricos. La selección de DMs se aplica a todo. El rango limita el histórico mensual y las rachas. En las tarjetas, la flecha va del mes anterior al consultado.", "calendar"],
    ],
  },
];

/** @param {{storage?: {latest_cut?: string | null}, metrics?: {monthly_closes_enabled?: boolean}}} [data] @returns {HTMLElement} */
export function renderGlossary(data = {}) {
  const groups = GROUPS.map((group, index) =>
    el("section", { class: `kpi-gl-group kpi-gl-group-${index + 1}` },
      el("div", { class: "kpi-gl-heading" },
        el("span", { class: "kpi-gl-icon" }, icon(group.icon)),
        el("h3", { text: group.name })),
      el("dl", {}, ...group.terms.map(([term, text, name]) =>
        el("div", { class: "kpi-gl-term" },
          el("dt", {}, el("span", { class: `kpi-gl-icon kpi-gl-icon-${name}` }, icon(name)), term),
          el("dd", { text }))))));
  return el("details", { class: "kpi-glossary kpi-definition-note" },
    el("summary", {},
      el("span", { class: "kpi-gl-question", "aria-hidden": "true", text: "?" }),
      el("span", { class: "kpi-gl-title" },
        el("strong", { text: "¿Qué significa cada indicador?" })),
      el("span", { class: "kpi-gl-hint" }, icon("book"), " Consultar glosario")),
    el("div", { class: "kpi-gl-grid" }, ...groups),
    el("details", { class: "kpi-gl-foot kpi-origin-note" }, el("summary", { text: "Origen y actualización" }), el("p", { text: `Fuente: capturas guardadas del reporte KPI de Delivery Managers. Última captura: ${data.storage?.latest_cut || 'sin captura disponible'}. Consultar no modifica los cierres aprobados. ${data.metrics?.monthly_closes_enabled ? 'La actualización del reporte está habilitada.' : 'La actualización programada sigue pendiente de su integración en Genesis.'}` })));
}
