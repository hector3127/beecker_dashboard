// @ts-check
// Pestañas, filtro de periodo, indicadores y tabla por Delivery Manager.
import { el } from "#app/lib/dom.js";
import { formatNumber } from "#app/lib/format.js";
import { renderGlossary } from "./glossary.js";
import { indicatorHelp, sectionHeading } from "./help.js";
import { managerFilter } from "./manager_filter.js?v=20261029";

export const DASH = "—";
/** Dias con un decimal: 4.5 d. @param {number | null} value */
export const days = (value) =>
  value === null ? DASH : `${formatNumber(value, 1)} d`;
/** Porcentaje con un decimal. @param {number | null} value */
export const percent = (value) =>
  value === null ? DASH : `${formatNumber(value, 1)}%`;
/** @param {number} n @param {string} one @param {string} many */
const plural = (n, one, many) => (n === 1 ? one : many);
/** Color segun la proporcion en tiempo. @param {number} value */
const tone = (value) => (value < 40 ? " lo" : value >= 80 ? " hi" : "");

/** @param {Record<string, string>} urls @param {string} query */
export function renderTabs(urls, query) {
  const tab = (
    /** @type {string} */ href,
    /** @type {string} */ text,
    /** @type {boolean} */ on = false,
  ) => el("a", { class: on ? "on" : null, href: href + query, text });
  return el(
    "div",
    { class: "tabs" },
    tab(urls.facturabilidad, "Facturabilidad"),
    tab(urls.especialidad, "Facturabilidad por especialidad"),
    tab(urls.recurso, "Facturabilidad por recurso"),
    tab(urls.kpis, "KPIs de Delivery Managers", true),
  );
}

/** @param {any} data */
export function renderFilter(data) {
  const { filters, cut } = data;
  const year = /** @type {HTMLSelectElement} */ (
    el(
      "select",
      { id: "kpi-year", name: "history_year" },
      ...filters.years.map((/** @type {number} */ y) =>
        el("option", {
          value: y,
          selected: y === filters.history_year,
          text: y,
        }),
      ),
    )
  );
  const rangeSelect = (name, label, value) =>
    el(
      "select",
      {
        name,
        "aria-label": label,
      },
      ...Array.from({ length: 12 }, (_, index) =>
        el("option", {
          value: index + 1,
          selected: index + 1 === value,
          text: new Intl.DateTimeFormat("es-MX", {
            month: "short",
            timeZone: "UTC",
          }).format(new Date(Date.UTC(2026, index, 1))),
        }),
      ),
    );
  const start = rangeSelect("rango_desde", "Desde mes", data.range.start);
  const end = rangeSelect("rango_hasta", "Hasta mes", data.range.end);
  const range = el(
    "div",
    { class: "kpi-field" },
    el("span", { text: "Rango de meses" }),
    el(
      "div",
      { class: "kpi-month-range" },
      start,
      el("span", { text: "a", "aria-hidden": "true" }),
      end,
    ),
  );
  const form = el(
    "form",
    { method: "get", class: "kpi-cut-filter" },
    el(
      "div",
      { class: "kpi-field" },
      el("label", { for: "kpi-cut", text: "Mes de consulta" }),
      el("input", {
        id: "kpi-cut",
        type: "month",
        name: "mes",
        value: filters.month,
        min: "2021-01",
        max: filters.max_month,
        required: true,
      }),
    ),
    el(
      "div",
      { class: "kpi-field" },
      el("label", { for: "kpi-year", text: "Año de tendencia e históricos" }),
      year,
    ),
    managerFilter(filters),
    range,
    el("button", { type: "submit", class: "kpi-apply", text: "Consultar" }),
    indicatorHelp("Corte y filtros", `Corte guardado: ${cut.label}. El mes elige las tarjetas y la tabla por DM. El año elige la tendencia y los históricos. La selección de DMs se aplica a toda la vista; el rango de meses limita la tabla mensual y las rachas.`),
  );
  year.addEventListener("change", () => form.requestSubmit());
  const validateRange = () =>
    start.setCustomValidity(
      Number(start.value) > Number(end.value)
        ? "El inicio debe ser anterior o igual al fin."
        : "",
    );
  start.addEventListener("change", validateRange);
  end.addEventListener("change", validateRange);
  form.addEventListener("submit", () => {
    if (!form.querySelector('input[name="dm"]:checked'))
      form.append(
        el("input", { type: "hidden", name: "dm", value: "__none__" }),
      );
  });
  return [form, renderGlossary(data)];
}

/** @param {string} label @param {Node | string} value @param {string} note @param {string} [valueClass] */
function card(label, value, note, valueClass = "kv") {
  return el(
    "div",
    { class: "kc" },
    el("div", { class: "kpi-label-row" }, el("div", { class: "kl", text: label }), indicatorHelp(label, note)),
    el("div", { class: valueClass }, value),
  );
}

/** @param {any} summary Missing observations must never look like zero projects. */
function summaryTotals(summary) {
  return summary.available === false
    ? {
        ...summary.totals,
        total: DASH,
        time_late: DASH,
        cost_over: DASH,
        at_risk: DASH,
        critical: DASH,
      }
    : summary.totals;
}

/** @param {any} summary */
export function renderCards(summary) {
  const { best, worst } = summary;
  const totals = summaryTotals(summary);
  /** @param {any} row */
  const share = (row) =>
    row
      ? `${percent(row.c)} C, ${row.total} proyecto${plural(row.total, "", "s")}`
      : "";
  return el(
    "section",
    { class: "kp" },
    card(
      "Cumplimiento en costo (C)",
      (summary.previous ? percent(summary.previous.c) + " → " : "") +
        percent(totals.c),
      summary.previous &&
        Number.isFinite(summary.previous.c) &&
        Number.isFinite(totals.c)
        ? `Porcentaje de proyectos dentro del presupuesto de horas. ${formatNumber(totals.c - summary.previous.c, 1)} puntos porcentuales respecto al mes anterior. La flecha compara el mes anterior con el consultado.`
        : "Mes anterior sin captura comparable",
    ),
    card(
      "Carga total (TP)",
      (summary.previous ? String(summary.previous.total) + " → " : "") +
        String(totals.total),
      summary.previous &&
        summary.previous.total > 0 &&
        Number.isFinite(totals.total)
        ? `Proyectos asignados en el corte. ${percent(((totals.total - summary.previous.total) / summary.previous.total) * 100)} respecto al mes anterior. La flecha compara el mes anterior con el consultado.`
        : "Mes anterior sin captura comparable",
    ),
    card(
      "Mejor racha",
      best ? best.name : DASH,
      `DM con más meses al 100% de cumplimiento en costo dentro del rango. No exige meses consecutivos. ${best?.note || share(best)}`,
      "kv txt",
    ),
    card(
      "Peor racha",
      worst ? worst.name : DASH,
      `DM con más meses entre 0% y 50% de cumplimiento en costo dentro del rango. No exige meses consecutivos. ${worst?.note || share(worst)}`,
      "kv txt",
    ),
  );
}

/** @param {any} summary @param {string} managerUrl */
export function renderTable(summary, managerUrl) {
  const { rows } = summary;
  const totals = summaryTotals(summary);
  const num = (/** @type {string} */ text, /** @type {string} */ extra = "") =>
    el("td", { class: `num${extra}`, text });
  const body = rows.length
    ? rows.map((/** @type {any} */ r) =>
        el(
          "tr",
          {},
          el(
            "td",
            {},
            el(
              "b",
              {},
              el("a", {
                href: managerUrl.replace(
                  "slug-placeholder",
                  encodeURIComponent(r.slug),
                ),
                text: r.name,
              }),
            ),
          ),
          el("td", { class: "g num", text: r.total }),
          num(percent(r.t)),
          num(percent(r.c)),
          num(percent(r.t), r.t === null ? "" : tone(r.t)),
          num(String(r.time_late ?? r.at_risk)),
          num(String(r.cost_over ?? r.critical)),
        ),
      )
    : [
        el(
          "tr",
          {},
          el("td", {
            colspan: 7,
            class: "na",
            text: "Sin proyectos en ejecución.",
          }),
        ),
      ];
  return el(
    "div",
    { class: "card" },
    sectionHeading("Por Delivery Manager", "TP es el total de proyectos del corte. T indica el porcentaje en tiempo; C, el porcentaje dentro del presupuesto de horas. Los conteos fuera de tiempo y fuera de costo son independientes: un proyecto puede aparecer en ambos. El color de En tiempo es rojo por debajo de 40% y verde desde 80%."),
    el(
      "div",
      { class: "table-scroll" },
      el(
        "table",
        {},
        el(
          "thead",
          {},
          el(
            "tr",
            {},
            ...[
              "DM",
              "TP",
              "T",
              "C",
              "En tiempo",
              "Fuera de tiempo",
              "Fuera de costo",
            ].map((text) => el("th", { text })),
          ),
        ),
        el("tbody", {}, ...body),
        el(
          "tfoot",
          {},
          el(
            "tr",
            {},
            el("td", { text: "Total" }),
            el("td", { class: "g num", text: totals.total }),
            num(percent(totals.t)),
            num(percent(totals.c)),
            num(percent(totals.t), totals.t === null ? "" : tone(totals.t)),
            num(String(totals.time_late ?? totals.at_risk)),
            num(String(totals.cost_over ?? totals.critical)),
          ),
        ),
      ),
    ),
  );
}
