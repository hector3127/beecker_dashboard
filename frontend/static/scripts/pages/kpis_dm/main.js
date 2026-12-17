import {
  previousMonth,
  selectMonths,
  withComparison,
} from "./sections/period_summary.js";
// @ts-check
// KPIs de Delivery Managers: corte, tabla por DM, grafica y historicos.
import { apiGet } from "#app/data/api-client.js";
import { el } from "#app/lib/dom.js";
import { clearState, showError, showLoading } from "#app/ui/states.js";
import { renderChart } from "./sections/chart.js?v=20261029-compliance";
import { renderHistory } from "./sections/history.js";
import { sectionHeading } from "./sections/help.js";
import {
  renderCards,
  renderFilter,
  renderTable,
} from "./sections/summary.js?v=20261122-no-area";

/** @param {string} id */
const byId = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
const content = byId("kpis-content");
const notice = byId("kpis-notice");
const managerUrl = content.dataset.managerUrl || "";

/** Los filtros de periodo de la URL. */
function filters() {
  /** @type {Record<string, any>} */
  const out = {};
  const params = new URLSearchParams(location.search);
  for (const key of ["mes", "corte", "history_year", "anio"]) {
    const value = params.get(key);
    if (value) out[key] = value;
  }
  const managers = params.getAll("dm");
  if (managers.length) out.dm = managers;
  return out;
}

/** @param {any} data */
function chartCard(data) {
  const { history, filters } = data;
  const card = el(
    "div",
    { class: "card" },
    sectionHeading(`Tendencia de cumplimiento en costo · ${filters.chart_year}`, "Compara el porcentaje mensual de proyectos dentro del presupuesto de horas por DM. Más alto significa mayor cumplimiento. Pulsa un DM de la leyenda para aislarlo y vuelve a pulsarlo para comparar todos. Los meses sin datos quedan separados; el cambio de escala sólo modifica la visualización."),
  );
  if (!history.chart) {
    card.append(
      el("p", {
        class: "note",
        text: `No se pudo reconstruir el histórico. ${history.error || "Sin histórico disponible."}`,
      }),
    );
    return card;
  }
  const plot = el("div", {}, ...renderChart(history.chart));
  card.append(plot);
  return card;
}

/** @param {any} data */
function render(data) {
  const { history } = data;
  const lastMonth =
    data.filters.history_year === Number(data.filters.month.slice(0, 4))
      ? Number(data.filters.month.slice(5))
      : 12;
  const params = new URLSearchParams(location.search);
  const first = Number(params.get("rango_desde"));
  const last = Number(params.get("rango_hasta"));
  const range =
    first >= 1 && last <= 12 && first <= last
      ? { start: first, end: last }
      : { start: Math.max(1, lastMonth - 2), end: lastMonth };
  data.range = range;
  const matrix = history.months
    ? selectMonths(history.months, range.start, range.end)
    : null;
  const summary = matrix
    ? withComparison(data.summary, data.previous, matrix)
    : data.summary;
  notice.replaceChildren(
    ...(history.notice
      ? [el("div", { class: "err", role: "status", text: history.notice })]
      : []),
  );
  const monthlyHistory = renderHistory({
    id: "kpi-month-history",
    title: `Histórico por mes · ${data.filters.history_year}`,
    hint: "Cada columna muestra el corte guardado de ese mes para los DMs y el rango seleccionados. T es cumplimiento de tiempo; C es cumplimiento del presupuesto de horas. Un guion indica falta de información, no cero. El mes marcado con * es provisional.",
    matrix: matrix || { headers: [], rows: [], totals: [] },
    managerUrl,
    byMonth: true,
  });
  clearState(content);
  content.append(
    ...renderFilter(data),
    renderCards(summary),
    el("section", { class: "two" }, monthlyHistory, chartCard(data)),
  );
  if (!history.months) return;
  content.append(renderTable(summary, managerUrl));
  if (history.quarters) {
    content.append(
      renderHistory({
        id: "kpi-quarter-history",
        title: `Histórico por trimestre · ${data.filters.history_year}`,
        hint: "TP es el promedio mensual de proyectos del trimestre, presentado sin decimales. T y C son el promedio de los porcentajes mensuales disponibles; los meses sin datos no se convierten en cero. No representa sólo el último mes. * indica un trimestre parcial.",
        matrix: history.quarters,
        managerUrl,
        byMonth: false,
      }),
    );
  }
}

async function load() {
  showLoading(content, "Consultando los indicadores…");
  try {
    const { data } = await apiGet("screens/kpis-dm/", filters());
    try {
      const previous = await apiGet("screens/kpis-dm/", {
        ...filters(),
        corte: "",
        mes: previousMonth(data.filters.month),
      });
      data.previous = previous.data.summary;
    } catch {
      data.previous = { available: false };
    }
    render(data);
  } catch (error) {
    showError(content, error, { onRetry: load });
  }
}

load();
