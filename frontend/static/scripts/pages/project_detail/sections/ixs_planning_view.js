import { el } from "#app/lib/dom.js";
import { h, div, empty } from "./ixs_executive_view.js";
import { dateText, dateMs, limit, cleanMilestone } from "./ixs_executive_model.js";
import { icon } from "./ixs_icons.js";
import { planningModel } from "./ixs_planning_model.js";
import { planningTimeline } from "./ixs_planning_timeline.js?v=20261127-phase-plan";

const button = (text, click, cls = "ixs-btn", props = {}) =>
  el("button", {type: "button", class: cls, onclick: click, ...props}, ...[text].flat());
const b = (value) => h("b", "", value), small = (text) => h("small", "", text);
const head = (title, description, action) => div("ixs-section-head",
  div("", h("h3", "", title), description ? small(description) : null), action);
const card = (...content) => h("section", "ixs-card", content);

function planKpi(symbol, count, title, detail, accent, explanation, total, progress, attention = false) {
  const info = h("details", "plan-info",
    el("summary", {"aria-label": `Información de ${title}`}, el("span",{"aria-hidden":"true",class:"project-info-letter"},"i")), h("p", "", explanation));
  info.addEventListener("keydown", (event) => {
    if (event.key === "Escape") { info.open = false; info.querySelector("summary").focus(); }
  });
  info.addEventListener("pointerenter", (event) => {
    if (event.pointerType === "mouse") info.open = true;
  });
  info.addEventListener("pointerleave", () => {
    if (!info.contains(document.activeElement)) info.open = false;
  });
  info.querySelector("summary").addEventListener("click", (event) => {
    event.preventDefault();
    info.open = event.pointerType === "mouse" ? true : !info.open;
  });
  info.addEventListener("focusout", (event) => {
    if (!info.contains(event.relatedTarget)) info.open = false;
  });
  const symbolNode=h("span", "ixs-icon", attention ? icon("warning") : symbol);
  if(attention) {
    symbolNode.setAttribute("role","img");
    symbolNode.setAttribute("aria-label","Requiere atención");
  }
  const tile=div(`ixs-plan-kpi project-kpi-tile ${accent}`, info,
    div("plan-kpi-label", symbolNode, h("strong", "", title)),
    b(count), small(detail),
    typeof count === "number" && total > 0 ? el("progress", {
      class: "plan-kpi-progress", max: 100, value: limit(progress / total * 100),
      "aria-label": `${title}: ${count} de ${total}`,
    }) : null);
  tile.dataset.tone=["red","green","orange"].includes(accent) ? accent : "violet";
  if(attention) tile.dataset.attention="true";
  return tile;
}

function attention(summary, plan, azure) {
  const section = (title, rows, cls) => div(`ixs-plan-alert ${rows.length ? cls : "neutral"}`,
    b(rows.length + " " + title),
    rows.length ? rows.slice(0, 5).map((x) => el("a", {
      class: "ixs-plan-wi", href: x.url || "#", target: "_blank", rel: "noopener noreferrer",
    }, h("strong", "", `#${x.id ?? ""} · ${x.titulo ?? ""}`),
    small(`${x.asignadoA || "Sin asignar"} · ${dateText(x.fechaLimiteDev)}`)))
      : small("Sin trabajos en este grupo."));
  return el("section", {class: "ixs-card ixs-plan-attention", id: "ixs-plan-attention"},
    head([icon("warning"), " Atención requerida"], "Trabajos abiertos y ausencias próximas"),
    azure.cargando ? empty("Consultando fechas límite Dev…")
      : azure.error ? empty(azure.error)
        : div("plan-alert-grid", section(summary.late.length === 1 ? "trabajo vencido" : "trabajos vencidos", summary.late, "red"),
          section("próximos a vencer (7 días)", summary.soon, "orange")),
    plan.cargando ? small("Cargando vacaciones…") : plan.error ? empty(plan.error)
      : div("plan-absence-note", icon("people"),
        summary.vacaciones.length ? `Vacaciones en los próximos 30 días: ${summary.vacaciones.length} registro(s).` : "Sin vacaciones próximas."));
}

function milestoneRegister(data, plan, actions) {
  const events = (data.hitosAdicionales || []).map((x, index) => ({
    name: cleanMilestone(x.tipo), date: x.fecha, notes: x.observacion,
    state: "Evento registrado", edit: () => actions.editMarker(index),
  })).concat((plan.compromisos || []).filter((x) => x.tipo === "Hito").map((x) => ({
    name: x.actividad, date: x.fecha, notes: x.responsable,
    state: x.estado || "Pendiente", edit: () => actions.edit("compromiso", x.uid),
  }))).sort((a, z) => dateMs(a.date) - dateMs(z.date));
  return card(head([icon("flag"), " Hitos y aprobaciones"], "Demos, pases y VoBos registrados"),
    events.length ? div("plan-event-list", events.map((x) => div("plan-event-row",
      h("span", "plan-event-icon", icon("flag")),
      div("", b(x.name), small(`${dateText(x.date)} · ${x.state}`), x.notes ? small(x.notes) : null),
      button("Editar", x.edit, "ixs-btn", {"aria-label": `Editar ${x.name}`}))))
      : empty("Sin hitos adicionales registrados."));
}

export function renderPlanning(target, data, plan, azure, actions) {
  const m = planningModel(data, plan, azure), r = m.summary;
  const loading = azure.cargando, vacationLoading = plan.cargando;
  const editMarker = (index) => {
    const original = (data.hitosAdicionales || []).length;
    if (index < original) actions.editMarker(index);
    else {
      const item = plan.compromisos.filter((x) => x.tipo === "Hito")[index - original];
      if (item) actions.edit("compromiso", item.uid);
    }
  };
  const gantt = el("div", {id: "ixs-gantt-historico"}, planningTimeline(m.timeline, editMarker));
  const timelineCard = card(head([icon("calendar"), " Línea de tiempo del proyecto"],
    "Fases, fechas y suspensiones en una sola vista",
    div("ixs-plan-main-actions", gantt.querySelector(".ixs-exec-timeline-tools"),
      data.canEditOriginalPlan===true ? button(data.planOriginal?.stages?.length ? "Editar plan original" : "Definir plan original",
        event=>actions.originalPlan(event.currentTarget),"ixs-btn",{"data-original-plan":""}) : null,
      button([icon("clock"), " Comunicados"], actions.extension),
      button("+ Agregar hito", () => actions.edit("compromiso", "", "Hito"), "ixs-btn primary"))),
  gantt);

  const summaryRow = (name, count) => div("ixs-plan-summary-row", h("span", "", name), b(count));
  const workItemsSummary = card(head([icon("layers"), " Resumen de trabajos"], "To Be y Change Request",
    button("Ver en Azure DevOps ↗", actions.azure)),
  azure.error ? empty(azure.error) : div("plan-work-summary",
    div("plan-work-total", b(loading ? "…" : m.items.length), small("trabajos en total")),
    div("", summaryRow("Cerrados", loading ? "…" : m.closed),
      summaryRow("Abiertos", loading ? "…" : r.abiertas.length),
      ...m.byStage.map(([name, n]) => summaryRow(name, loading ? "…" : n)))));

  const vacationRows = plan.vacaciones.map((x) => h("tr", "",
    h("td", "", b(x.recurso)), h("td", "", dateText(x.inicio)), h("td", "", dateText(x.fin)),
    h("td", "", Math.max(1, Math.round((dateMs(x.fin) - dateMs(x.inicio)) / 86400000) + 1)),
    h("td", "", h("span", `ixs-badge ${/aprob/i.test(x.estado) ? "green" : "orange"}`, x.estado)),
    h("td", "", x.comentarios || "—"), h("td", "", x.registradoPor || "—"),
    h("td", "", button("Editar", () => actions.edit("vacacion", x.uid), "ixs-btn", {"aria-label": `Editar vacaciones de ${x.recurso}`}))));
  const vacations = el("section", {id: "ixs-plan-vacaciones", class: "ixs-card"},
    head([icon("people"), " Calendario y registros de vacaciones"], "Personas ausentes durante las próximas seis semanas",
      div("ixs-plan-main-actions", button("Ver todas", () => vacations.querySelector("table").scrollIntoView({behavior:"smooth"})),
        button("+ Registrar vacaciones", () => actions.edit("vacacion"), "ixs-btn primary"))),
    div("ixs-plan-vac-weeks", m.weeks.map((w) => div(`ixs-plan-vac-week ${w.count ? "" : "empty"}`,
      b(w.fecha), h("span", "", vacationLoading ? "…" : plan.error ? "—" : w.count), small("personas")))),
    plan.cargando ? empty("Cargando vacaciones…") : plan.error ? empty(plan.error) : div("ixs-table-scroll",
      h("table", "ixs-table", h("thead", "", h("tr", "", ["Recurso", "Inicio", "Fin", "Días", "Estado", "Comentarios", "Registrado por", "Editar"].map((x) => h("th", "", x)))),
        h("tbody", "", vacationRows.length ? vacationRows : h("tr", "", el("td", {colspan: 8}, "Sin vacaciones registradas."))))));

  const value = (count) => loading ? "…" : azure.error ? "—" : count;
  const lateAttention = !loading && !azure.error && r.late.length > 0;
  const soonAttention = !loading && !azure.error && r.soon.length > 0;
  const vacationAttention = !vacationLoading && !plan.error && r.vacaciones.length > 0;
  target.replaceChildren(div("ixs-plan-view",
    card(head([icon("calendar"), " Panorama de planeación"], "Fechas, trabajos pendientes y disponibilidad"),
      div("ixs-plan-kpis",
        planKpi(icon("flag"), m.hitos.length, "Fases del proyecto", `${m.completed} de ${m.hitos.length} completadas`, m.hitos.length > 0 && m.completed === m.hitos.length ? "green" : "purple",
          "Fases principales y su estado registrado.", m.hitos.length, m.completed),
        planKpi(icon("play"), m.underway, "En progreso", "Fases en ejecución", "blue",
          "Fases principales con estado En curso.", m.hitos.length, m.underway),
        planKpi(icon(!loading && !azure.error ? "check" : "clock"), value(r.late.length), "Vencidos", "Fecha límite Dev", lateAttention ? "red" : !loading && !azure.error ? "green" : "purple",
          "Trabajos abiertos cuya fecha límite Dev ya pasó.", m.dated, r.late.length, lateAttention),
        planKpi(icon("clock"), value(r.soon.length), "Próximos 7 días", "Fecha límite Dev", soonAttention ? "orange" : "purple",
          "Trabajos abiertos que vencen entre hoy y los próximos siete días.", m.dated, r.soon.length, soonAttention),
        planKpi(icon("layers"), value(r.abiertas.length), "Trabajos abiertos", "To Be y Change Request", "purple",
          "Trabajos que siguen abiertos en Azure.", m.items.length, r.abiertas.length),
        planKpi(icon("people"), vacationLoading ? "…" : plan.error ? "—" : r.vacaciones.length,
          "Vacaciones próximas", "Próximos 30 días", vacationAttention ? "orange" : "purple",
          "Registros de vacaciones que coinciden con los próximos treinta días.", m.resources, r.vacaciones.length, vacationAttention))),
    timelineCard,
    div("plan-followup-grid", attention(r, plan, azure), workItemsSummary),
    milestoneRegister(data, plan, actions),
    actions.azureSection(azure), vacations,
    ...(plan.cargando ? [empty("Cargando planeación…")] : []),
    ...(plan.error ? [empty(plan.error)] : [])));
  target.dataset.renderer = "modular-planning";
}
