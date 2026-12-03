import { el, svg } from "#app/lib/dom.js";
import { dateText, dateMs } from "./ixs_executive_model.js";
import { h, div, empty } from "./ixs_executive_view.js";
import { planningTimelineModel, markersByPhase, suspensionBoundaries } from "./ixs_planning_timeline_model.js?v=20261127-phase-plan";
import { icon } from "./ixs_icons.js";

const label = (text, x, y, cls = "") => svg("text", {x, y, class: cls}, text);
const range = (r) => `${dateText(r.from)} → ${dateText(r.to)}`;
const dateRange = (items) => items.length ? items.map(range).join(" · ") : "Sin fechas registradas";

function markerButton(mark, editMarker) {
  return el("button", {
    type: "button", class: `ixs-time-mark plan-marker ${mark.cls || "other"}`,
    title: `Editar hito: ${mark.label} · ${dateText(mark.date)}`,
    "aria-label": `Editar hito: ${mark.label} · ${dateText(mark.date)}`,
    onclick: () => editMarker(mark.sourceIndex),
  }, mark.icon || "📌");
}

function historyPanel(title, type, items) {
  const rows = items.map((item, index) => {
    const heading = div("plan-history-item-title",
      h("span", `plan-history-dot ${item.phase || type}`),
      h("b", "", item.name || `Suspensión ${index + 1}`));
    const period = div("plan-history-period",
      div("", h("small", "", "Inicio"), h("time", "", dateText(item.from))),
      h("span", "plan-history-arrow", icon("arrow")),
      div("", h("small", "", "Fin"), h("time", "", item.active ? "En curso" : dateText(item.to))));
    return div("plan-history-item", heading, period);
  });
  return h("section", `plan-history-panel ${type}`,
    div("plan-history-panel-head", h("h4", "", icon(type === "holds" ? "clock" : "layers"), title),
      h("span", "plan-history-count", items.length)),
    div("plan-history-items", rows));
}

function historyDetails(model) {
  const {holds, historical} = model;
  const details = h("details", "plan-date-detail plan-history-disclosure",
    h("summary", "",
      div("plan-history-heading", icon("clock"), h("b", "", "Suspensiones e histórico")),
      div("plan-history-summary", holds.length ? h("span", "hold-count", `${holds.length} suspensiones`) : null,
        historical.length ? h("span", "", `${historical.length} fases`) : null),
      h("span", "plan-history-toggle", icon("arrow"))));
  const body = div("plan-history-grid");
  if (holds.length) body.append(historyPanel("Suspensiones registradas", "holds", holds));
  if (historical.length) body.append(historyPanel("Ejecución histórica registrada", "phases",
    historical.map((r) => ({name: r.name, from: r.start, to: r.end, active: r.active,
      phase: /^discovery/i.test(r.name) ? "discovery" : /^development/i.test(r.name)
        ? "development" : /^deployment/i.test(r.name) ? "deployment" : "other"}))));
  details.append(body);
  return details;
}

function dateList(model, editMarker) {
  const list = el("div", {class: "ixs-timeline-list", hidden: true});
  for (const row of model.rows) {
    list.append(h("section", `plan-phase-detail ${row.phase}`,
      h("h4", "", h("span", "plan-phase-dot"), row.name),
      div("plan-phase-dates",
        div("", h("small", "", "Plan original"), h("b", "", dateRange(row.plan))),
        div("", h("small", "", model.label), h("b", "", dateRange(row.current)))),
      row.holds.length ? div("plan-phase-holds", "Suspensión: ", row.holds.map(range).join(" · ")) : null));
  }
  if (!model.rows.length) list.append(empty("Sin fechas de fases registradas."));
  if (model.markers.length) list.append(h("section", "plan-date-group", h("h4", "", "Hitos y aprobaciones"),
    model.markers.map((mark) => div("ixs-phase-list-row",
      el("button", {type: "button", class: "ixs-btn", onclick: () => editMarker(mark.sourceIndex)}, mark.label),
      h("span", "", dateText(mark.date))))));
  return list;
}

export function planningTimeline(data, editMarker) {
  const model = planningTimelineModel(data);
  const gantt = div("ixs-timeline-gantt");
  const list = model ? dateList(model, editMarker)
    : el("div", {class: "ixs-timeline-list", hidden: true}, empty("Sin fechas ni hitos registrados para este proyecto."));
  const tools = div("ixs-exec-timeline-tools");
  for (const [name, chart] of [["Gantt", true], ["Lista", false]]) {
    const node = el("button", {type: "button", "aria-pressed": String(chart), text: name});
    node.addEventListener("click", () => {
      gantt.hidden = !chart;
      list.hidden = chart;
      for (const button of tools.children)
        button.setAttribute("aria-pressed", String(node === button));
    });
    tools.append(node);
  }
  if (!model) {
    gantt.append(empty("Sin fechas ni hitos registrados para este proyecto."));
    return div("ixs-timeline-switcher", tools, gantt, list);
  }
  const {rows, holds, markers, min, max, pos} = model;
  const left = 240, width = 925;
  const x = (d) => left + pos(d) * width / 100;
  const {byRow, unassigned} = markersByPhase(rows, markers);
  const boundaries = markersByPhase(rows, suspensionBoundaries(holds));
  const holdInfo = el("div", {class: "plan-hold-info", id: "planning-suspension-info", hidden: true,
    role: "tooltip"});
  const phaseTop = 66, rowHeight = 78;
  const eventsY = phaseTop + Math.max(1, rows.length) * rowHeight + 18;
  const holdsY = eventsY + (unassigned.length ? 60 : 0);
  const height = boundaries.unassigned.length ? holdsY + 66 : unassigned.length ? eventsY + 60 : eventsY + 6;
  const chart = svg("svg", {viewBox: `0 0 1200 ${height}`, class: "plan-chart plan-chart-unified",
    role: "group", "aria-label": "Fases del proyecto con plan original, calendario y suspensiones"});
  chart.append(svg("defs", {}, svg("pattern", {
    id: "plan-suspension-hatch", width: 7, height: 7, patternUnits: "userSpaceOnUse",
  }, svg("rect", {width: 7, height: 7, class: "plan-hold-base"}),
  svg("path", {d: "M-2 2L2-2M0 7L7 0M5 9L9 5", class: "plan-hold-stripe"}))));
  // Una banda suave por fase, con la misma escala para todas las referencias.
  for (let i = 0; i < Math.max(1, rows.length); i++) {
    chart.append(svg("rect", {x: 0, y: phaseTop + i * rowHeight, width: 1200,
      height: rowHeight, class: i % 2 ? "plan-lane alternate" : "plan-lane"}));
  }
  const end = new Date(max), first = new Date(min);
  chart.append(label("Fase / fechas vigentes", 18, 35, "plan-axis-label"));
  for (let d = new Date(first.getFullYear(), first.getMonth(), 1), n = 0;
    d <= end && n < 120; d = new Date(d.getFullYear(), d.getMonth() + 1, 1), n++) {
    const start = Math.max(min, d.getTime());
    const next = Math.min(max, new Date(d.getFullYear(), d.getMonth() + 1, 1).getTime());
    if (next <= start) continue;
    chart.append(svg("line", {x1: x(start), x2: x(start), y1: 54, y2: height - 16, class: "plan-grid-line"}));
    if (next - start > (max - min) * .045)
      chart.append(label(d.toLocaleDateString("es-MX", {month: "short", year: "2-digit"}),
        (x(start) + x(next)) / 2, 35, "plan-month"));
  }
  chart.append(svg("line", {x1: left - 14, x2: left - 14, y1: 14, y2: height - 16, class: "plan-label-divider"}));
  const guide = (when, cls, title) => {
    if (!Number.isFinite(dateMs(when))) return;
    chart.append(svg("line", {x1: x(when), x2: x(when), y1: 54, y2: height - 16, class: cls}, svg("title", {}, title)));
  };
  guide(model.baselineFinish, "plan-baseline-finish-line", `Fin original: ${dateText(model.baselineFinish)}`);
  guide(model.finish, "plan-finish-line", `${model.finishLabel}: ${dateText(model.finish)}`);
  guide(Date.now(), "plan-today-line", "Hoy");
  chart.append(label("Hoy", Math.min(1150, x(Date.now()) + 5), 57, "plan-today-text"));
  function renderMarkers(items, top, phaseName = "") {
    const clusters = [];
    for (const mark of [...items].sort((a, b) => a.time - b.time)) {
      const last = clusters.at(-1);
      if (last && x(mark.time) - x(last.at(-1).time) < 32) last.push(mark);
      else clusters.push([mark]);
    }
    for (const cluster of clusters) {
      const middle = cluster.reduce((sum, mark) => sum + x(mark.time), 0) / cluster.length;
      cluster.forEach((mark, index) => {
        const offset = (index - (cluster.length - 1) / 2) * 32;
        const center = Math.max(left + 14, Math.min(1150, middle + offset));
        chart.append(svg("line", {x1: x(mark.time), y1: top + 35, x2: center,
          y2: top + 22, class: "plan-marker-stem"}));
        const button = markerButton(mark, editMarker);
        if (phaseName) button.dataset.phase = phaseName;
        chart.append(svg("foreignObject", {x: center - 14, y: top + 6, width: 28, height: 32}, button));
      });
    }
  }
  function renderBoundaries(items, top, phaseName = "") {
    for (const mark of items) {
      const start = mark.boundary === "start";
      const date = mark.hold[start ? "from" : "to"];
      const title = `${start ? "Inicio" : "Fin"} de suspensión · ${dateText(date)}`;
      const button = el("button", {type: "button", class: `plan-hold-boundary ${mark.boundary}`,
        "aria-label": title, "aria-describedby": "planning-suspension-info"},
      svg("svg", {viewBox: "0 0 44 44", "aria-hidden": "true"},
        svg("line", {x1: 22, x2: 22, y1: start ? 17 : 4, y2: start ? 40 : 27}),
        svg("path", {d: start ? "M15 8H29L22 18Z" : "M15 36H29L22 26Z"})));
      button.dataset.phase = phaseName;
      button.dataset.date = String(date);
      const show = () => {
        holdInfo.replaceChildren(h("b", "", title),
          h("span", "", `Inicio: ${dateText(mark.hold.from)} · Fin: ${mark.hold.active ? "En curso" : dateText(mark.hold.to)}`),
          ...(mark.hold.reason ? [h("span", "", mark.hold.reason)] : []));
        holdInfo.hidden = false;
      };
      button.addEventListener("pointerenter", show);
      button.addEventListener("focus", show);
      button.addEventListener("click", show);
      button.addEventListener("pointerleave", () => { holdInfo.hidden = true; });
      button.addEventListener("blur", () => { holdInfo.hidden = true; });
      button.addEventListener("keydown", (event) => {
        if (event.key === "Escape") holdInfo.hidden = true;
      });
      chart.append(svg("foreignObject", {x: x(mark.time) - 22,
        y: top + (start ? 9 : 24), width: 44, height: 44}, button));
    }
  }
  rows.forEach((row, index) => {
    const y = phaseTop + index * rowHeight;
    chart.append(svg("circle", {cx: 24, cy: y + 30, r: 5, class: `plan-phase-dot ${row.phase}`}),
      label(row.name, 39, y + 35, "plan-phase-title"),
      label(row.current.length ? range(row.current[0]) : "Sólo plan original", 39, y + 55, "plan-range"));
    for (const item of row.plan) chart.append(svg("rect", {x: x(item.from), y: y + 21,
      width: Math.max(3, x(item.to) - x(item.from)), height: 27, rx: 7,
      class: "plan-phase-bar plan"}, svg("title", {}, `${row.name} · Plan original: ${range(item)}`)));
    for (const item of row.current) chart.append(svg("rect", {x: x(item.from), y: y + 27,
      width: Math.max(3, x(item.to) - x(item.from)), height: 15, rx: 5,
      class: `plan-phase-bar execution ${row.phase}`}, svg("title", {}, `${row.name} · ${model.label}: ${range(item)}`)));
    // Recortar a la fase evita repetir bloques suspendidos en periodos ajenos.
    for (const item of row.holds) chart.append(svg("rect", {x: x(item.from), y: y + 27,
      width: Math.max(3, x(item.to) - x(item.from)), height: 15, rx: 2,
      fill: "url(#plan-suspension-hatch)", class: "plan-suspension"},
    svg("title", {}, `Suspensión en ${row.name}: ${range(item)}`)));
    renderMarkers(byRow[index], y, row.name);
    renderBoundaries(boundaries.byRow[index], y, row.name);
  });
  if (!rows.length) chart.append(label("Sin fechas de fases", 20, phaseTop + 40, "plan-empty-text"));
  if (unassigned.length) {
    chart.append(label("Hitos sin fase disponible", 18, eventsY + 24, "plan-phase-title"));
    renderMarkers(unassigned, eventsY);
  }
  if (boundaries.unassigned.length) {
    chart.append(label("Suspensiones sin fase", 18, holdsY + 35, "plan-phase-title"));
    renderBoundaries(boundaries.unassigned, holdsY);
  }
  const legend = div("plan-timeline-legend plan-unified-legend",
    ...[...new Set(rows.map((r) => r.phase))].filter((p) => p !== "other").map((phase) =>
      h("span", `plan-legend-phase ${phase}`, {discovery:"Discovery",development:"Development",deployment:"Deployment"}[phase])),
    h("span", "plan-legend-original", "Plan original"),
    h("span", "plan-legend-hold", "Suspensión registrada"),
    ...(holds.length ? [h("span", "plan-legend-boundary", "▼ Inicio / ▲ Fin de suspensión")] : []),
    ...[...new Map(markers.map((mark) => [mark.group, mark])).values()].map((mark) =>
      h("span", "plan-legend-event", h("i", "", mark.icon || "📌"), mark.group || "Hito")));
  gantt.append(holdInfo, h("p", "plan-chart-hint", "Desliza la línea de tiempo o cambia a Lista."),
  el("div", {class: "plan-chart-scroll", tabindex: "0", "aria-label": "Desplazar línea de tiempo"}, chart),
  div("plan-timeline-footer", legend,
    div("plan-timeline-deadlines",
      model.baselineFinish ? h("span", "plan-original-deadline", `Fin original: ${dateText(model.baselineFinish)}`) : null,
      h("span", "plan-current-deadline", `${model.finishLabel}: ${dateText(model.finish)}`))));
  if (holds.length || model.historical.length) {
    gantt.append(historyDetails(model));
    if (holds.length) {
      const history = h("section", "plan-date-group", h("h4", "", `Suspensiones registradas (${holds.length})`),
        holds.map((r) => div("ixs-phase-list-row", h("span", "", "Suspensión registrada"), h("span", "", range(r)))));
      list.append(history);
    }
  }
  return div("ixs-timeline-switcher", tools, gantt, list);
}
