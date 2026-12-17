import { formatRole } from "#app/lib/format.js";
import { el } from "#app/lib/dom.js";
import { icon } from "./ixs_icons.js";
import {executiveOverview, registeredFollowup, stateReasons, statePresentation, progressReasons} from "./ixs_executive_overview_model.js?v=20261127-progress-info";
import {
  executiveModel,
  timelineModel,
  num,
  pct,
  limit,
  dateText,
} from "./ixs_executive_model.js";

export const h = (tag, cls, ...children) =>
  el(
    tag,
    cls ? { class: cls } : {},
    ...children.flat(Infinity).filter((x) => x != null),
  );
export const div = (cls, ...children) => h("div", cls, ...children);
const b = (text) => h("b", "", text);
const small = (text) => h("small", "", text);
const span = (text) => h("span", "", text);
export const empty = (text) => div("ixs-empty", text);
const styled = (node, styles) => {
  Object.assign(node.style, styles);
  return node;
};
const money = (value) => "$" + num(value, 2);

function track(width, cls = "ixs-track", styles = {}) {
  return div(cls, styled(h("i", ""), { width: `${width}%`, ...styles }));
}
export function metric(label, value, text, color = "#6938da") {
  return div(
    "ixs-metric",
    span(label),
    track(limit(value), "ixs-track", { background: color }),
    b(text == null ? pct(value) : text),
  );
}
export function kpi(name, title, value, desc, percent, accent = "") {
  return div(
    "ixs-card ixs-kpi",
    div(
      "top",
      h("span", `ixs-icon ${accent}`, icon(name)),
      h("label", "", title),
    ),
    div("value", value),
    div("desc", desc || "\u00a0"),
    percent == null ? null : track(limit(percent), "track"),
  );
}
export function heading(name, text, right) {
  return div("ixs-section-head", h("h3", "", icon(name), " ", text), right);
}

export function timeline(data, editMarker) {
  const m = timelineModel(data);
  if (!m) return empty("Sin fases disponibles en Historico_Proyectos.");
  const { plan, real, holds, markers, loneMarkers, min, max, range, pos } = m;
  function row(x) {
    const left = limit(pos(x.from)),
      right = limit(pos(x.to)),
      grouped = {};
    (x.markers || []).forEach((mark) => {
      const key = String(mark.time);
      (grouped[key] || (grouped[key] = [])).push(mark);
    });
    return div(
      "ixs-time-row",
      div(
        "ixs-time-label",
        x.name ?? "",
        x.active ? [" ", h("span", "ixs-badge", "En curso")] : null,
        small(`${dateText(x.from)} → ${dateText(x.to)}`),
      ),
      div(
        "ixs-time-track",
        styled(h("i", `ixs-time-bar ${x.type === "plan" ? "" : x.type}`), {
          left: `${left}%`,
          width: `${Math.max(0.6, right - left)}%`,
        }),
        (x.markers || []).map((mark) => {
          const same = grouped[String(mark.time)],
            offset = (same.indexOf(mark) - (same.length - 1) / 2) * 14;
          const node = el(
            editMarker ? "button" : "span",
            {
              class: `ixs-time-mark ${mark.cls}${editMarker ? " ixs-plan-edit-marker" : ""}`,
              type: editMarker ? "button" : undefined,
              onclick: editMarker
                ? () => editMarker(mark.sourceIndex)
                : undefined,
              title: `${editMarker ? "Editar hito: " : ""}${mark.label} · ${dateText(mark.date)}`,
              "aria-label": `${editMarker ? "Editar hito: " : ""}${mark.label} · ${dateText(mark.date)}`,
            },
            mark.icon,
          );
          node.style.left = `clamp(10px,calc(${limit(pos(mark.time))}% + ${offset}px),calc(100% - 10px))`;
          return node;
        }),
      ),
    );
  }
  const months = [],
    first = new Date(min),
    end = new Date(max);
  for (
    let d = new Date(first.getFullYear(), first.getMonth(), 1), n = 0;
    d <= end && n < 30;
    d = new Date(d.getFullYear(), d.getMonth() + 1, 1), n++
  ) {
    const next = new Date(d.getFullYear(), d.getMonth() + 1, 1),
      a = Math.max(min, d.getTime()),
      z = Math.min(max, next.getTime());
    if (z <= a || ((z - a) / range) * 100 < 10) continue;
    const mid = (((a + z) / 2 - min) / range) * 100;
    months.push(
      styled(
        h(
          "span",
          "ixs-month-label",
          d
            .toLocaleDateString("es-MX", { month: "short", year: "2-digit" })
            .replace(/\./g, ""),
        ),
        { left: `${limit(mid)}%` },
      ),
    );
  }
  const seen = new Set(),
    legend = [];
  markers.forEach((mark) => {
    const key = mark.group + "|" + mark.icon;
    if (seen.has(key)) return;
    seen.add(key);
    legend.push(
      h(
        "span",
        "ixs-time-eventlegend",
        h("span", "ixs-time-chip", mark.icon),
        mark.group,
      ),
    );
  });
  const section = (label, rows) => rows.length ? [
    div("ixs-time-section" + (label === "Suspensiones" ? " ixs-hold-heading" : ""), label),
    rows.map(item => {
      const node = row(item);
      if (item.type === "hold") node.classList.add("ixs-hold-row");
      return node;
    })
  ] : null;
  return div(
    "ixs-timeline",
    div(
      "ixs-timeline-core",
      div(
        "ixs-time-head",
        span(""),
        div("ixs-time-months ixs-exec-months", months),
      ),
      styled(h("i", "ixs-time-today-full"), {
        left: `calc(var(--ixs-timeline-label-offset, 171px) + (100% - var(--ixs-timeline-label-offset, 171px)) * ${limit(pos(new Date())) / 100})`,
      }),
      section("Plan estimado (línea base)", plan),
      section("Ejecución real", real),
      section("Suspensiones", holds),
      loneMarkers.length
        ? [
            div("ixs-time-section", "Hitos adicionales"),
            row({
              name: "Eventos registrados",
              from: new Date(min),
              to: new Date(max),
              type: "events",
              markers: loneMarkers,
            }),
          ]
        : null,
      div(
        "ixs-legend",
        h("span", "", h("i", "ixs-exec-legend-plan"), "Planeación"),
        h("span", "", h("i", "ixs-exec-legend-real"), "Ejecución"),
        h("span", "", h("i", "ixs-exec-legend-hold"), "Suspendido"),
        legend,
        h("span", "ixs-time-today-tag", "┆ Hoy"),
      ),
    ),
  );
}

export function timelineSwitcher(data, editMarker, collapseHolds = true) {
  const gantt = div("ixs-timeline-gantt", timeline(data, editMarker));
  const holds = [...gantt.querySelectorAll('.ixs-hold-row')];
  const holdsHeading = gantt.querySelector('.ixs-hold-heading');
  if (collapseHolds && holdsHeading && holds.length) {
    const disclosure = h('details', 'ixs-timeline-holds',
      h('summary', '', `Ver suspensiones (${holds.length})`));
    holdsHeading.replaceWith(disclosure);
    disclosure.append(...holds);
  }
  const model = timelineModel(data);
  const list = el("div", {class:"ixs-timeline-list", hidden:true});
  const rows = model ? [...model.plan, ...model.real, ...model.holds] : [];
  list.append(...(rows.length ? rows.map(row => div("ixs-phase-list-row",
    div("", b(row.name), small(row.type === "plan" ? "Plan estimado" : row.type === "hold" ? "Suspensión" : "Ejecución real")),
    span(`${dateText(row.from)} → ${dateText(row.to)}`)
  )) : [empty("Sin fases disponibles.")]));
  const tools = div("ixs-exec-timeline-tools");
  for (const [label, chart] of [["Gantt",true],["Lista",false]]) {
    const button = el("button", {type:"button", text:label, "aria-pressed":String(chart)});
    button.addEventListener("click", () => {
      gantt.hidden = !chart; list.hidden = chart;
      tools.querySelectorAll('button').forEach(node => node.setAttribute('aria-pressed',String(node === button)));
    });
    tools.append(button);
  }
  return div("ixs-timeline-switcher", tools, gantt, list);
}

function workload(data) {
  const table = resourceTable(data);
  const count = el("span", {class:"ixs-workload-count",role:"status"});
  const search = el("input", {type:"search",placeholder:"Buscar recurso…","aria-label":"Buscar recurso en carga de trabajo"});
  const normalize = text => text.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  search.addEventListener('input', () => {
    let matches = 0;
    for (const row of search.closest('.ixs-exec-workload').querySelectorAll('[data-resource-workload] tbody tr')) {
      const match = normalize(row.textContent || '').includes(normalize(search.value.trim()));
      row.hidden = !match;
      if (match) matches++;
    }
    count.textContent = search.value ? `${matches} resultados · Totales del proyecto completo` : '';
  });
  return h("section", "ixs-card ixs-exec-workload",
    heading("people", "Carga de trabajo por recurso", div("ixs-workload-tools", small("Clockify · Recursos · Costo / Esfuerzo"), search)),
    table, count);
}

function area(data) {
  const vals = (data.distribucionArea || []).filter((x) => Number(x.horas) > 0),
    total = vals.reduce((a, v) => a + Number(v.horas || 0), 0);
  const colors = [
    "#5123bf",
    "#e52a84",
    "#365cff",
    "#ffb400",
    "#8b8fda",
    "#32ab89",
    "#f6aa25",
  ];
  let acc = 0;
  const stops = vals
    .map((v, i) => {
      const start = acc;
      acc += (100 * Number(v.horas)) / total;
      return `${colors[i % colors.length]} ${start.toFixed(3)}% ${acc.toFixed(3)}%`;
    })
    .join(",");
  const donut = div(
    "ixs-donut",
    div("ixs-donut-center", b(num(total, 2)), small("HRS TOTALES")),
  );
  donut.style.background = stops ? "conic-gradient(" + stops + ")" : "#eceafb";
  const rows = vals.map((v, i) =>
    div(
      "ixs-area-row",
      styled(h("i", "sw"), { background: colors[i % colors.length] }),
      h("span", "name", v.nombre ?? ""),
      b(num(v.horas, 2) + " h"),
      small(pct(v.pct != null ? v.pct : total ? (100 * v.horas) / total : 0)),
    ),
  );
  const stat = (name, value, label) =>
    div("ixs-area-stat", icon(name), h("span", "", b(value), small(label)));
  return [
    div(
      "ixs-area-layout",
      donut,
      div("", rows.length ? rows : empty("Sin horas por área.")),
    ),
    div(
      "ixs-area-stats",
      stat("chart", vals.length, "Áreas"),
      stat(
        "people",
        (data.filasRecursosCompleto || []).filter((x) => x.nombre).length,
        "Recursos asignados",
      ),
      stat("clock", num(total, 2) + " h", "Registradas"),
    ),
  ];
}

export function balanceBadge(value) {
  if (value == null || value === "" || !Number.isFinite(Number(value)))
    return "—";
  const balance = Number(value),
    tone = balance < 0 ? "red" : balance === 0 ? "orange" : "green";
  const label =
    balance < 0
      ? "Horas excedidas"
      : balance === 0
        ? "Sin horas disponibles"
        : "Horas disponibles";
  return el(
    "span",
    {
      class: `ixs-badge ${tone} ixs-exec-balance`,
      title: label,
      "aria-label": `${label}: ${num(balance, 2)} horas`,
    },
    num(balance, 2),
  );
}
export function personnelRole(row) {
  const knownRole = row.posicion && !/sin asignacion en recursos/i.test(row.posicion);
  const role = knownRole ? formatRole(row.posicion) : "Rol pendiente";
  const reference = row.planilla;
  if (!reference) return role;
  const valid = !reference.reason;
  const date = reference.date ? dateText(reference.date) : "";
  const period = reference.kind === "current" ? "Referencia actual" : "Referencia histórica";
  const pending = reference.reason === "source_changed" ? "Fuentes actualizándose; vuelve a consultar" : reference.reason?.includes("identity") ? "Vínculo pendiente" : "Vigencia pendiente";
  const origin = [reference.source_sheet, reference.source_row ? `Fila ${reference.source_row}` : "", reference.revision ? `Revisión ${reference.revision}` : ""].filter(Boolean).join(" · ");
  return div("ixs-workforce-reference",
    h("span", "ixs-workforce-role", role),
    h("span", "ixs-workforce-job", valid && reference.job ? reference.job : "Puesto pendiente"),
    h("span", "ixs-workforce-band", valid && reference.band ? `Banda ${reference.band}` : "Banda pendiente"),
    el("small", {class:"ixs-workforce-source",title:origin}, `Planilla Máster${date ? ` · ${period} al ${date}` : ` · ${pending}`}${reference.update_pending ? " · Actualización pendiente" : ""}`));
}

export function resourceTable(data) {
  const rows = data.filasRecursosCompleto || [],
    tot = data.totalesRecursos || {};
  const td = (value) => h("td", "", value),
    status = (value) =>
      /exced|retras/i.test(value)
        ? "red"
        : /riesgo/i.test(value)
          ? "orange"
          : "green";
  const body = rows.map((x) =>
    h(
      "tr",
      "",
      td(personnelRole(x)),
      el(
        "td",
        x.activo === false
          ? {
              class: "ixs-exec-inactive",
              title: "Recurso inactivo en el proyecto",
            }
          : {},
        x.nombre ?? "",
      ),
      td(x.banda || "—"),
      td(money(x.costingRate)),
      td(num(x.horasEstimadas, 2)),
      td(num(x.horasReales, 2)),
      td(num(x.horasNoFact, 2)),
      td(balanceBadge(x.balance)),
      td(pct(x.pctCumplimiento)),
      td(money(x.costoReal)),
      td(h("span", `ixs-badge ${status(x.estado)}`, x.estado || "—")),
    ),
  );
  return el(
    "div",
    { class: "ixs-table-scroll", "data-resource-workload": true },
    h(
      "table",
      "ixs-table",
      h(
        "thead",
        "",
        h(
          "tr",
          "",
          [
            "Rol",
            "Recurso",
            "Banda de costo",
            "Costing rate",
            "Estimadas",
            "Reales",
            "No fact.",
            "Balance",
            "% cumplimiento",
            "Costo real",
            "Estado",
          ].map((x) => h("th", "", x)),
        ),
      ),
      h(
        "tbody",
        "",
        body.length
          ? body
          : h("tr", "", el("td", { colspan: 11 }, "Sin recursos asignados.")),
      ),
      h(
        "tfoot",
        "",
        h(
          "tr",
          "",
          el("td", { colspan: 4 }, "Totales del proyecto"),
          td(num(tot.horasEstimadas, 2)),
          td(num(tot.horasReales, 2)),
          td(num(tot.horasNoFact, 2)),
          td(balanceBadge(tot.balance)),
          td(pct(tot.pctCumplimientoHoras)),
          td(money(tot.costoReal)),
          td(pct(tot.pctCumplimientoFinanciero) + " financiero"),
        ),
      ),
    ),
  );
}

export function miniHours(rows) {
  const data = (rows || [])
    .slice()
    .sort((a, b) => Number(b.horasReales || 0) - Number(a.horasReales || 0));
  const max = Math.max(
    1,
    ...data.map((x) =>
      Math.max(Number(x.horasReales || 0), Number(x.horasEstimadas || 0)),
    ),
  );
  const row = (x) =>
    div(
      "ixs-minirow",
      div(
        "top",
        span(x.nombre ?? ""),
        b(num(x.horasReales, 2) + " / " + num(x.horasEstimadas, 2) + " h"),
      ),
      track(limit((100 * Number(x.horasEstimadas || 0)) / max), "ixs-track", {
        background: "#cfd2e1",
      }),
      styled(track(limit((100 * Number(x.horasReales || 0)) / max)), {
        marginTop: "3px",
      }),
    );
  const result = data.slice(0, 5).map(row);
  if (data.length > 5) {
    const hidden = el(
      "div",
      { class: "ixs-more-rows", hidden: true },
      ...data.slice(5).map(row),
    );
    const text = `Ver todos (${data.length - 5} más) ↓`,
      button = el("button", { type: "button", class: "ixs-more-btn" }, text);
    button.addEventListener("click", () => {
      hidden.hidden = !hidden.hidden;
      button.textContent = hidden.hidden ? text : "Ver menos ↑";
    });
    result.push(div("ixs-more", hidden, button));
  }
  return result.length ? result : [empty("Sin información disponible.")];
}

function milestoneLists(m) {
  const detail = (title, subtitle) =>
    div("ixs-exec-flex", b(title ?? ""), small(subtitle));
  const chip = (x) =>
    el(
      "span",
      { class: "ixs-time-chip", title: x.group || "Hito adicional" },
      x.icon || "📌",
    );
  const pending = m.todo.map((x) =>
    div(
      "ixs-listrow",
      x.extra ? chip(x) : h("span", "ixs-icon", icon("calendar")),
      detail(x.name, `${x.state}${x.start ? " · " + dateText(x.start) : ""}`),
      h("span", "date", dateText(x.finish || x.start)),
    ),
  );
  const main = m.principalDone.map((x) =>
    div(
      "ixs-listrow",
      h("span", "ixs-icon green", icon("check")),
      detail(x.name, dateText(x.start) + " → " + dateText(x.finish)),
      h("span", "date", "✓"),
    ),
  );
  const extra = m.extrasDone.map((x) =>
    div(
      "ixs-listrow",
      chip(x),
      detail(x.name, (x.group || "Hito adicional") + " · " + dateText(x.start)),
      h("span", "date", "✓"),
    ),
  );
  const group = (title, rows) => div("exec-milestone-group", h("h4", "", title), ...rows);
  return div(`exec-milestone-groups exec-groups-${[pending,main,extra].filter(rows=>rows.length).length}`,
    pending.length ? group("Próximos / pendientes",pending) : null,
    main.length ? group("Fases completadas",main) : null,
    extra.length ? group("Demostraciones y pases",extra) : null,
    !pending.length ? div("exec-milestone-note",icon("calendar"),"Sin hitos próximos.") : null,
    !main.length && !extra.length && !pending.length ? empty("Sin hitos registrados.") : null);

}

function executiveLink(label, tab) {
  return el("button", {type:"button", class:"ixs-exec-link", onclick:()=>{
    const nav = document.querySelector(".ixs-nav");
    [...(nav?.querySelectorAll("button") || [])].find(button=>button.textContent.trim()===tab)?.click();
  }}, label + " →");
}

let infoSequence = 0;
let infoEscapeBound = false;
function dismissKpiInfo() {
  document.querySelectorAll(".ixs-exec-view :is(.exec-state-info,.exec-kpi-info)[open]").forEach(detail=>{
    detail.open=false; detail.dataset.dismissed="true";
  });
}
export function kpiInfo(title, explanation, stateValue = "", valueLabel = "", hoverTarget = null) {
  if(!infoEscapeBound) {
    infoEscapeBound=true;
    document.addEventListener("keydown",event=>{
      if(event.key!=="Escape")return;
      dismissKpiInfo();
    });
  }
  const id = `exec-kpi-info-${++infoSequence}`;
  const trigger = el("summary", {"aria-label":valueLabel || (stateValue ? `Motivos del estado ${stateValue}` : `Información de ${title}`), "aria-describedby":id},
    stateValue || el("span",{"aria-hidden":"true",class:"project-info-letter"},"i"));
  const detail = el("details", {class:stateValue ? "exec-state-info" : "exec-kpi-info"}, trigger,
    el("div",{id,role:"tooltip",class:"exec-kpi-tip"},b(title),h("p","",explanation)));
  detail.addEventListener("keydown",event=>{
    if(event.key!=="Escape") return;
    event.preventDefault(); event.stopPropagation();
    dismissKpiInfo();
    detail.open=false; detail.dataset.dismissed="true";
    trigger.focus({preventScroll:true});
  });
  const reset=()=>delete detail.dataset.dismissed;
  const pointerTarget = hoverTarget || detail;
  pointerTarget.addEventListener("pointerenter",event=>{
    if(event.pointerType==="mouse" && !detail.dataset.dismissed) detail.open=true;
  });
  pointerTarget.addEventListener("pointermove",event=>{
    if(event.pointerType==="mouse" && detail.dataset.dismissed && (event.movementX || event.movementY)) {
      reset(); detail.open=true;
    }
  });
  pointerTarget.addEventListener("pointerleave",()=>{
    if(!detail.contains(document.activeElement)) detail.open=false;
  });
  trigger.addEventListener("focus",()=>{
    if(!detail.dataset.dismissed && trigger.matches(":focus-visible")) detail.open=true;
  });
  detail.addEventListener("focusout",event=>{
    if(!detail.contains(event.relatedTarget)) {
      detail.open=false;
      if(event.relatedTarget) reset();
    }
  });
  trigger.addEventListener("click",event=>{
    event.preventDefault(); reset(); detail.open=true;
  });
  return detail;
}

function consumedCostCard(result = null, openDetail = null) {
  const available = result?.ok === true && typeof result.cost === "number" && Number.isFinite(result.cost);
  const partial = result != null && (!result.ok || !result.complete);
  const value = available ? `$${num(result.cost,0)} USD` : "—";
  const node = kpi(partial ? "warning" : "cash", "Costo consumido",
    value, "", null);
  node.querySelector(".desc").remove();
  node.id = "ixs-consumed-cost";
  node.classList.add("project-kpi-tile");
  node.dataset.tone = partial ? "orange" : "violet";
  node.setAttribute("aria-busy", String(result == null));
  if(partial) node.dataset.attention = "true";
  if(result?.ok && openDetail) node.querySelector(".value").replaceChildren(
    el("button", {type:"button", class:"project-cost-value", "aria-label":"Ver desglose del costo consumido",
      onclick:event=>openDetail(event.currentTarget)}, value));
  const explanation = [
    "Horas registradas del bloque seleccionado × tarifa usada en Finanzas: CrossMargen mensual o banda del periodo y Master rates. Planilla Máster en los periodos migrados; fuente histórica en los anteriores.",
    "Incluye horas facturables y no facturables, una vez por registro.",
    "Las no facturables usan la misma tarifa de costo de la persona y del mes; no equivalen a costo cero.",
    result == null ? "Consultando costo…" : !available ? "Costo pendiente." : "",
    result?.cut ? `Corte: ${dateText(result.cut)}.` : "",
    partial ? result?.error || "Hay registros sin fecha, banda o tarifa; el importe disponible es parcial." : "",
  ].filter(Boolean).join("\n");
  node.append(kpiInfo("Costo consumido", explanation));
  return node;
}

export function renderConsumedCost(target, result, openDetail = null) {
  target.querySelector("#ixs-consumed-cost")?.replaceWith(consumedCostCard(result, openDetail));
}

export function renderExecutive(target, data) {
  const m = executiveModel(data, {hoursBudget:true}), {av, pr} = m;
  const {time, quality} = executiveOverview(data);
  const financialAvailable = m.consumoDisponible && m.budget > 0 && Number.isFinite(m.financial);
  const financialTone = financialAvailable ? (m.financial > 100 ? "red" : "green") : "";
  const advanceAttention = m.attention.some((item) => item.title === "Avance de hitos por debajo del plan");
  const status = statePresentation(m.state, m.finalized);
  const tones = [status.tone, advanceAttention ? "orange" : "violet",
    "violet", financialTone || "violet", m.consumoDisponible && pr.etc<0 ? "red" : "green", time.available ? (time.days>0 ? "red" : "green") : "violet",
    quality.available ? (quality.pending>0 ? "red" : "green") : "violet"];
  const needsAttention = [status.attention, advanceAttention, false,
    financialAvailable && m.financial > 100, m.consumoDisponible && pr.etc<0, time.available && time.days>0,
    quality.available && quality.pending>0];
  const section = (title, children, link) => h("section", "ixs-card", heading("layers",title,link), children);
  const pillar = (name, tone, value, text) => div(`exec-pillar ${tone}`,
    div("exec-pillar-heading", b(name), h("strong","",value)), small(text));
  const summary = div("exec-summary",
    h("h3","exec-subheading","Resumen"),
    m.finalized ? h("p","exec-closure-note",m.summaries[0][1]) : null,
    pillar("Costo · esfuerzo",financialTone,
      financialAvailable ? `${num(Math.abs(m.burn-m.budget),2)} h ${m.burn>m.budget ? "de exceso" : "de saldo"}` : "Pendiente",
      financialAvailable ? `${num(m.burn,2)} h consumidas de ${num(m.budget,2)} h presupuestadas` : "Falta presupuesto o consumo"),
    pillar("Tiempo", time.available ? (time.days>0 ? "red" : "green") : "",
      time.available ? time.days>0 ? `${num(time.days,0)} días después del plan` : time.days<0 ? `${num(-time.days,0)} días antes del plan` : "Sin desviación" : "Comparación pendiente",
      time.available ? (time.closed ? "Cierre confirmado frente al plan original" : "Fin vigente frente al plan original") : "Se requieren fin original y fin vigente o cierre"),
    pillar("Calidad",quality.available ? (quality.pending>0 ? "red" : "green") : "",
      quality.available ? `${quality.pending} pendientes en etapas vencidas` : "Datos pendientes",
      quality.available ? `Discovery, Development y Deployment · corte ${dateText(quality.cut)}` : "Sin conteo confirmado de Azure"));
  const alerts = m.attention.filter(a=>a.source!=="Recursos").map(a=>({...a}));
  if(time.available && time.days>0) alerts.push({color:"red",title:m.finalized ? "Cierre posterior al plan" : "Fin vigente posterior al plan",
    desc:`${num(time.days,0)} días de desviación frente al fin original.`,source:"Planeación"});
  if(quality.available && quality.pending>0) alerts.push({color:"red",title:"Pendientes en etapas vencidas",
    desc:quality.stages.map(s=>`${s.name}: ${s.overduePending}`).join(" · "),source:"Azure DevOps"});
  const actionable = alerts.some(a=>["red","amber"].includes(a.color));
  const attention = div("exec-attention",h("h3","exec-subheading","Requiere atención"),
    div("ixs-attn",...alerts.filter(a=>!actionable || a.source!=="Resumen").map(a=>div(`ixs-alert ${a.color}`,h("i","dot"),
      div("ixs-exec-flex",b(a.title),h("p","",a.desc)),
      ["Esfuerzo","Planeación","Azure DevOps"].includes(a.source) ? executiveLink(a.source,a.source) : h("span",`ixs-badge ${a.color}`,a.source)))),
    el("div",{id:"ixs-followup-records",class:"exec-registered-followup"},"Consultando riesgos y acciones registrados…"));
  const risks = div("exec-risk-section",
    div("exec-risk-heading",h("h3","exec-subheading","Riesgos críticos")),
    div("exec-risk-layout",
      el("div",{id:"ixs-risks-content",class:"exec-risk-content"},"Consultando riesgos en Azure…"),
      div("exec-raid-counts",
        div("exec-count red",el("b",{id:"ixs-raid-risk"},"—"),small("Riesgos")),
        div("exec-count amber",el("b",{id:"ixs-raid-issues"},"—"),small("Asuntos pendientes")),
        div("exec-count green",el("b",{id:"ixs-raid-opps"},"—"),small("Oportunidades")))));
  const view = div("ixs-exec-view",
    section("Panorama del proyecto",div("exec-overview-body",
      div("ixs-kpis ixs-exec-overview",
        kpi("warning","Estado general",m.state,m.finalized ? (data.finalizacion.date ? `Cierre: ${dateText(data.finalizacion.date)}` : "Cierre confirmado en Azure") : m.riskGeneral ? "Requiere atención" : "Estado registrado en proyecto",null,m.riskGeneral ? "red" : "green"),
        kpi("target","Avance",m.avanceDisponible ? pct(av.pct) : "—",m.avanceDisponible ? (m.finalized ? "Cálculo histórico de hitos y work items" : m.av.fuente === "Azure Iterations y work items" ? "Etapas y work items de Azure" : m.avancePorFechas ? "Estimado por fechas de etapa" : "Avance registrado del proyecto") : "Sin avance disponible",null),
        kpi("cash","Plan de horas",m.budget>0 ? num(m.budget,0)+" h" : "—","",null),
        kpi("chart","Consumidas",m.consumoDisponible ? num(m.burn,0)+" h" : "—","",null,financialTone),
        kpi("clock","Saldo",m.consumoDisponible ? num(pr.etc,0)+" h" : "—","",null),
        kpi("calendar","Desviación de tiempo",time.available ? (time.days<=0 ? "En tiempo" : `+${num(time.days,0)} d`) : "—",
          "",null,time.available ? (time.days > 0 ? "red" : "green") : ""),
        kpi("layers","Pendientes de etapas vencidas",quality.available ? num(quality.pending,0) : "—",
          "",null)),
      el("div",{id:"ixs-investment-alert",class:"ixs-alert amber",role:"status",hidden:true})),
      null),
    section("Seguimiento del proyecto",div("exec-followup",risks,div("exec-followup-columns",summary,attention)),executiveLink("Ver RAID","Gestión RAID")),
    section("Inversión del proyecto",div("exec-budget-layout",
      el("div",{id:"ixs-tasks-content",class:"exec-investments"},"Consultando inversiones…"),
      el("button",{type:"button",id:"ixs-cost-audit",class:"ixs-btn","aria-label":"Ver desglose del costo consumido"},"Consultar costo por persona")),executiveLink("Ver esfuerzo","Esfuerzo")),
    section("Hitos principales",milestoneLists(m),
      div("exec-hitos-header",h("span","exec-cutoff",`${m.done} de ${m.totalMain} fases completadas`),executiveLink("Ver planeación","Planeación"))));
  const explanations = [
    ["Estado general", "Condición según consumo y ritmo. Finalizado cuando todas las épicas del bloque están cerradas en Azure."],
    ["Avance", "Menor entre avance por fechas de las fases y porcentaje de work items cerrados en Azure. No mide horas consumidas."],
    ["Presupuestadas", "Horas asignadas por Operaciones en el Summary de Azure. No representan necesariamente las horas vendidas."],
    ["Consumidas", "Horas facturables de Clockify consideradas en el consumo operativo del proyecto."],
    ["Saldo", "Horas presupuestadas − horas consumidas. Negativo: exceso de horas frente al plan de Operaciones."],
    ["Desviación de tiempo", [
      time.original ? `Original: ${dateText(time.original)}.` : "Sin plan original para comparar.",
      `${time.closed ? "Fecha de finalización" : "Fin de Deployment"}: ${time.finish ? dateText(time.finish) : "Pendiente"}.`,
      "Fin vigente de Azure o cierre confirmado − fin original. Días naturales; positivo: posterior al plan. Sin ambas fechas, queda pendiente.",
    ].join("\n")],
    ["Pendientes de etapas vencidas", [
      quality.available ? quality.stages.map(s=>`${s.name}: ${num(s.overduePending,0)}`).join("\n") : "Sin conteo confirmado de Azure.",
      "Work items pendientes de fases cuyo fin ya pasó. Mismo criterio de EVA.",
      quality.cut ? `Corte: ${dateText(quality.cut)}.` : "",
    ].filter(Boolean).join("\n")],
  ];
  view.querySelectorAll(".ixs-exec-overview .ixs-kpi").forEach((node,index)=>{
    node.classList.add("project-kpi-tile");
    node.dataset.tone=tones[index];
    const symbol=node.querySelector(".ixs-icon");
    if(needsAttention[index]) {
      node.dataset.attention="true";
      symbol.replaceChildren(icon("warning"));
      symbol.setAttribute("role","img");
      symbol.setAttribute("aria-label","Requiere atención");
    } else if(index===0) symbol.replaceChildren(icon(status.tone === "green" || m.finalized ? "check" : "layers"));
    if(index===2) node.id="ixs-budget-hours";
    if(index===3) node.id="ixs-consumed-hours";
    if(index===4) node.id="ixs-hours-balance";
    if(index>=2) node.querySelector(".desc").remove();
    if(index===0) node.querySelector(".value").replaceChildren(
      kpiInfo(m.riskGeneral ? "Por qué está en riesgo" : "Motivo del estado",stateReasons(data).join("\n"),m.state));
    if(index===1) {
      const help=kpiInfo("Cómo se obtiene el avance",progressReasons(data).join("\n"),m.avanceDisponible ? pct(av.pct) : "—","Explicación del avance");
      help.classList.add("exec-progress-info");
      const tip=help.querySelector(".exec-kpi-tip");
      tip.classList.add("exec-progress-tip");
      node.querySelector(".value").replaceChildren(help);
      node.append(tip);
    }
    if(index===5 || index===6) {
      node.id = index===5 ? "ixs-time-deviation" : "ixs-overdue-pending";
      node.classList.add("exec-kpi-hover-details");
      node.append(kpiInfo(...explanations[index], "", "", node));
    } else node.append(kpiInfo(...explanations[index]));
  });
  const hourHelp = {
    Presupuestadas:"Horas presupuestadas del proyecto.",
    Consumidas:"Horas facturables consumidas del proyecto.",
    Saldo:"Presupuestadas − consumidas. Negativo: presupuesto de horas excedido.",
  };
  view.querySelectorAll(".ixs-exec-fact").forEach(node=>{
    const title=node.querySelector("small").textContent;
    node.append(kpiInfo(title,hourHelp[title]));
  });
  const raidHelp = [
    ["Riesgos","Riesgos registrados en el RAID de Azure."],
    ["Asuntos pendientes","Asuntos pendientes del RAID de Azure."],
    ["Oportunidades","Oportunidades registradas en el RAID de Azure."],
  ];
  view.querySelectorAll(".exec-count").forEach((node,index)=>node.append(kpiInfo(...raidHelp[index])));
  target.replaceChildren(view);
  target.dataset.renderer="modular";
}

export function renderInvestmentAlert(target, data, result) {
  const notice=target.querySelector("#ixs-investment-alert");
  if(!notice) return;
  const m=executiveModel(data,{hoursBudget:true});
  if(!m.consumoDisponible || m.budget<=0 || m.burn<=m.budget) {notice.hidden=true;return;}
  const known=result?.ok && Number.isFinite(result.invOperativa) && Number.isFinite(result.invComercial);
  if(!known) {
    notice.hidden=false;
    notice.replaceChildren(icon("warning"),el("div",{class:"investment-alert-copy"},el("strong",{},"Clasificación de inversión pendiente"),el("span",{},"Revisar el exceso de horas con el Delivery Manager.")));
    return;
  }
  const pending=Math.max(0,m.burn-m.budget-result.invOperativa-result.invComercial);
  notice.hidden=pending<0.000001;
  notice.replaceChildren(icon("warning"),el("div",{class:"investment-alert-copy"},el("strong",{},"Horas excedidas por clasificar"),el("span",{},"Revisar con el Delivery Manager antes de registrarlas como inversión.")),el("b",{class:"investment-alert-amount"},`${num(pending,0)} h`));
}

export function renderRegisteredFollowup(target, registry, actions) {
  const state = registeredFollowup(registry, actions);
  target.replaceChildren(...[h("h4","exec-subheading","Riesgos y acciones registrados"),
    ...state.rows.slice(0,4).map(row=>div("exec-record",
      div("exec-record-heading",h("span",`ixs-badge exec-record-type ${row.type === "Issue" ? "issue" : row.type === "Riesgo" ? "risk" : "action"}`,row.type),b(row.title || "Sin título")))),
    !state.rows.length ? small(state.registryAvailable && state.actionsAvailable
      ? "Sin riesgos ni acciones abiertos registrados." : "No se pudo completar la consulta de riesgos y acciones.") : null,
    state.rows.length && (!state.registryAvailable || !state.actionsAvailable)
      ? small("Consulta parcial: falta una fuente de seguimiento.") : null].filter(node=>node!=null));
}

export function renderRaid(target, result) {
  if (!result || !result.ok) {
    target.textContent = result?.error
      ? "Azure: " + result.error
      : "Riesgos no disponibles";
    return;
  }
  const seen = new Set(),
    rows = (result.riesgos || [])
      .filter((x) => {
        const key = String(x.id || x.descripcion || "");
        if (seen.has(key)) return false;
        seen.add(key);
        return true;
      })
      .slice(0, 5);
  target.replaceChildren(
    ...(rows.length
      ? rows.map((x) =>
          div(
            "ixs-listrow",
            h("span", "ixs-icon red", icon("warning")),
            div(
              "",
              b(x.descripcion ?? ""),
              small(`${x.impacto || ""} · ${x.estado || ""}`),
            ),
          ),
        )
      : [empty("Sin riesgos Active / Proposed en Azure.")]),
  );
  [
    ["ixs-raid-risk", result.totalRiesgos],
    ["ixs-raid-issues", result.totalPendientes],
    ["ixs-raid-opps", result.totalOportunidades],
  ].forEach(([id, value]) => {
    const node = target.closest("#ixs-tab-contenido").querySelector("#" + id);
    if (node) node.textContent = String(value == null ? "—" : value);
  });
}
export function renderTasks(target, result, summaryOnly = false) {
  if (!result || !result.ok) {
    target.textContent = "No disponibles: " + (result?.error || "Clockify");
    return;
  }
  if (!summaryOnly) {
    const tasks = (result.tasks || []).filter(x=>Number(x.horas)>0);
    target.replaceChildren(
      div("ixs-raid",div("box",b(num(result.invOperativa,2)+" h"),small("INV_OPERATIVA")),div("box ixs-exec-commercial",b(num(result.invComercial,2)+" h"),small("INV_COMERCIAL"))),
      div("ixs-minirow ixs-exec-task-title",`Horas por task · ${result.nomenclatura || ""} `,h("span","ixs-exec-float",num(result.totalHoras,2)+" h")),
      ...(result.rango?.fechaInicio && result.rango?.fechaFin ? [div("ixs-exec-task-range",`Rango: ${String(result.rango.fechaInicio).slice(0,10)} → ${String(result.rango.fechaFin).slice(0,10)} · Tasks activas`)] : []),
      div("ixs-exec-task-scroll",tasks.length ? tasks.map(x=>div("ixs-listrow",h("span","ixs-exec-task-name",x.nombre ?? ""),b(num(x.horas,2)+" h"))) : empty("Sin tasks con horas.")));
    return;
  }
  target.replaceChildren(
    div("ixs-raid",
      div("box",b(result.invOperativa == null ? "—" : num(result.invOperativa,2)+" h"),small("Inversión operativa"),kpiInfo("Inversión operativa","Horas de Clockify clasificadas como inversión operativa.")),
      div("box ixs-exec-commercial",b(result.invComercial == null ? "—" : num(result.invComercial,2)+" h"),small("Inversión comercial"),kpiInfo("Inversión comercial","Horas de Clockify clasificadas como inversión comercial."))));
}
