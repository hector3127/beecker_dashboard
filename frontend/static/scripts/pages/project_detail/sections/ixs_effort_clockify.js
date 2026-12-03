import { el } from "#app/lib/dom.js";
import { icon } from "./ixs_icons.js";
import { num, limit, dateText, dateMs } from "./ixs_executive_model.js";
import { h, div, empty, heading } from "./ixs_executive_view.js";
import { activityRows, trendRows } from "./ixs_effort_model.js";

const b = (text) => h("b", "", text),
  small = (text) => h("small", "", text),
  span = (text) => h("span", "", text);
export const button = (text, action, cls = "ixs-btn", props = {}) =>
  el(
    "button",
    { class: cls, onclick: action, ...props },
    ...(Array.isArray(text) ? text : [text]),
  );
export function dateInput(id, label, value) {
  return h("label", "", label, el("input", { id, type: "date", value }));
}

/** Exact column variants of the original preview, full list and activity list. */
export function recordTable(records, mode = "preview") {
  const activity = mode === "activity",
    full = mode === "full";
  const headers = activity
    ? [
        "Fecha",
        "Descripción registrada",
        "Inicio",
        "Fin",
        "Duración",
        "Tipo",
        "Alerta",
      ]
    : full
      ? [
          "Fecha",
          "Recurso",
          "Actividad",
          "Descripción",
          "Inicio",
          "Fin",
          "Duración",
          "Tipo",
          "Alerta",
        ]
      : [
          "Fecha",
          "Recurso",
          "Actividad",
          "Descripción",
          "Duración",
          "Tipo",
          "Alerta",
        ];
  const td = (value, cls = "") => h("td", cls, value);
  const rows = records.map((x) =>
    h(
      "tr",
      "",
      td(dateText(x.fecha), "record-date"),
      !activity ? [td(x.recurso ?? "", "record-person"), td(x.actividad ?? "", "record-task")] : null,
      h(
        "td",
        "description",
        activity ? x.descripcion || "Sin descripción" : (x.descripcion ?? ""),
      ),
      full || activity ? [td(x.inicio || "—"), td(x.fin || "—")] : null,
      td(activity ? b(num(x.duracion, 2) + " h") : num(x.duracion, 2) + " h", "record-hours"),
      td(mode === "preview" ? h("span", `effort-record-type ${x.billable ? "billable" : "internal"}`,
        x.billable ? "Facturable" : "No facturable") : x.billable ? "Facturable" : "No facturable", "record-type"),
      td(mode === "preview" && x.fueraHorario === true
        ? h("span", "effort-record-alert", icon("warning"), "Fuera de horario")
        : x.fueraHorario === true ? "⚠ Fuera de horario" : "—", "record-alert"),
    ),
  );
  return el(
    "div", {class:`ixs-table-scroll${mode === "preview" ? " effort-records-scroll" : ""}`,
      tabindex:mode === "preview" ? "0" : null,
      role:mode === "preview" ? "region" : null,
      "aria-label":mode === "preview" ? "Registros del periodo; desplaza para ver todas las columnas" : null},
    h(
      "table",
      `ixs-table${mode === "preview" ? " ixs-effort-records" : ""}${!records.length ? " records-empty" : ""}`,
      h(
        "thead",
        "",
        h(
          "tr",
          "",
          headers.map((x) => el("th", {scope:"col"}, x)),
        ),
      ),
      h(
        "tbody",
        "",
        rows.length
          ? rows
          : activity
            ? null
            : h(
                "tr",
                "",
                el(
                  "td",
                  { colspan: headers.length },
                  full
                    ? "Sin registros en el periodo."
                    : div("ixs-effort-no-records", h("span", "", icon("list")), h("span", "", "Sin registros en el periodo seleccionado.")),
                ),
              ),
      ),
    ),
  );
}

function trendChart(months, project = {}) {
  const ns = 'http://www.w3.org/2000/svg';
  const svgNode = (tag, attrs = {}, text) => {
    const node = document.createElementNS(ns, tag);
    Object.entries(attrs).forEach(([key,value]) => node.setAttribute(key,String(value)));
    if (text != null) node.textContent = String(text);
    return node;
  };
  const maximum = Math.max(1,...months.map(row => Number(row.horas) || 0));
  const unit = 10 ** Math.floor(Math.log10(maximum / 5));
  const step = [1,2,5,10].find(value => value * unit >= maximum / 5) * unit;
  const top = step * 5, width = Math.max(620,months.length * 74 + 60), height = 266;
  const plotHeight = 174, baseline = 208, slot = (width - 64) / months.length;
  const svg = svgNode('svg',{viewBox:`0 0 ${width} ${height}`,role:'img','aria-label':'Horas registradas por mes',class:'ixs-effort-trend-svg'});
  const defs = svgNode('defs');
  const gradient = svgNode('linearGradient',{id:'ixs-effort-trend-gradient',x1:'0',y1:'0',x2:'0',y2:'1'});
  gradient.append(svgNode('stop',{offset:'0%','stop-color':'#a85aff'}),svgNode('stop',{offset:'100%','stop-color':'#6324e6'}));
  defs.append(gradient);svg.append(defs);
  for (let tick=0;tick<=5;tick++) {
    const y = baseline - tick * plotHeight / 5;
    svg.append(svgNode('line',{x1:48,x2:width-10,y1:y,y2:y,stroke:'#e7dff6'}),
      svgNode('text',{x:40,y:y+4,'text-anchor':'end',class:'axis'},num(tick*step,1)+' h'));
  }
  months.forEach((row,index) => {
    const barHeight = Math.max(0,Number(row.horas)||0) / top * plotHeight;
    const x=48+index*slot+slot*.16, barWidth=slot*.68;
    const bar=svgNode('rect',{x,y:baseline-barHeight,width:barWidth,height:barHeight,rx:8,fill:'url(#ixs-effort-trend-gradient)'});
    bar.append(svgNode('title',{},`${row.mes}: ${num(row.horas,2)} h`));
    svg.append(bar,svgNode('text',{x:x+barWidth/2,y:baseline-barHeight-8,'text-anchor':'middle',class:'value'},num(row.horas,2)+' h'),
      svgNode('text',{x:x+barWidth/2,y:232,'text-anchor':'middle',class:'axis'},row.mes));
    const start=dateMs(`${row.mes}-01`), end=new Date(start);
    end.setMonth(end.getMonth()+1,0);
    const holds=(project.suspensiones || []).filter(hold=>dateMs(hold.fechaInicio)<=+end &&
      dateMs(hold.fechaFin || project.proyecto?.fechaCorte)>=start);
    if(holds.length) {
      const marker=svgNode('circle',{cx:x+barWidth/2,cy:250,r:5,fill:'#db981e',class:'effort-hold-marker'});
      marker.append(svgNode('title',{},holds.map(hold=>`Suspensión registrada: ${dateText(hold.fechaInicio)} → ${dateText(hold.fechaFin || project.proyecto?.fechaCorte)}`).join('\n')));
      svg.append(marker);
    }
  });
  return div('ixs-effort-trend',div('ixs-effort-trend-scroll',svg),
    svg.querySelector('.effort-hold-marker') ? small('● Mes con suspensión registrada') : null);
}

export function renderClockify(target, state, filtered, actions, project = {}) {
  const regs = state.registros || [],
    content = (normal) =>
      state.cargando
        ? empty("Consultando Clockify…")
        : state.error
          ? empty(state.error)
          : normal;
  const activity = target.querySelector("#ixs-actividad-card"),
    chart = target.querySelector("#ixs-tendencia-card"),
    logs = target.querySelector("#ixs-registros-card");
  if (activity) {
    const rows = activityRows(regs),
      max = Math.max(1, ...rows.map((x) => x.horas)),
      total = regs.reduce((n, x) => n + Number(x.duracion || 0), 0);
    activity.replaceChildren(
      div(
        "ixs-section-head",
        div(
          "",
          h("h3", "", icon("list"), " Distribución por actividad"),
        ),
        small("Total: " + num(total, 2) + " h"),
      ),
      content(
        rows.length
          ? div(
              "ixs-effort-activity-list",
              rows.map((x, i) => {
                const bar = el("progress", {max:100,value:limit((x.horas / max) * 100), "aria-label":`Horas de ${x.nombre}`});
                return h(
                  "details",
                  `ixs-effort-activity${x.nombre==="Sin task" ? " effort-unclassified" : ""}`,
                  h(
                    "summary",
                    "",
                    div(
                      "ixs-effort-task-top",
                      el("span", { class: "chev", "aria-hidden": "true" }, "▸"),
                      h("span", "name", x.nombre==="Sin task" ? "Sin actividad asignada" : x.nombre),
                      h("span", "hrs", num(x.horas, 2) + " h (" + num(total ? 100 * x.horas / total : 0, 1) + "%)"),
                    ),
                    h(
                      "span",
                      "ixs-effort-task-sub",
                      `${x.personas.length} recurso(s) · ${x.registros} registro(s)`,
                    ),
                    div("ixs-effort-task-bar", bar),
                  ),
                  div(
                    "ixs-effort-members",
                    div(
                      "ixs-effort-member-head",
                      "Recurso · Horas registradas · Abrir descripciones",
                    ),
                    x.personas.map((r, j) =>
                      el(
                        "button",
                        {
                          type: "button",
                          class: "ixs-effort-member",
                          title: "Ver descripciones de " + r.nombre,
                          onclick: () => actions.activity(i, j),
                        },
                        h(
                          "span",
                          "avatar",
                          r.nombre
                            .trim()
                            .split(/\s+/)
                            .slice(0, 2)
                            .map((t) => t[0] || "")
                            .join("")
                            .toUpperCase(),
                        ),
                        h(
                          "span",
                          "person",
                          r.nombre,
                          small(
                            r.registros.length +
                              " registro(s) · Ver descripciones",
                          ),
                        ),
                        h("span", "time", num(r.horas, 2) + " h"),
                        el(
                          "span",
                          { class: "arrow", "aria-hidden": "true" },
                          "↗",
                        ),
                      ),
                    ),
                  ),
                );
              }),
            )
          : empty("Sin actividades."),
      ),
    );
  }
  if (chart) {
    const months = trendRows(regs);
    chart.replaceChildren(
      heading(
        "chart",
        "Tendencia de horas",
      ),
      content(
        months.length
          ? trendChart(months, project)
          : empty("Sin meses registrados."),
      ),
    );
    const scroll=chart.querySelector('.ixs-effort-trend-scroll');
    if(scroll) scroll.scrollLeft=scroll.scrollWidth;
  }
  if (logs)
    logs.replaceChildren(
      heading(
        "clock",
        "Detalle de registros (Clockify)",
        state.cargando || state.error ? null : h("span","effort-record-count",`${filtered.length} registros`),
      ),
      div(
        "ixs-effort-range",
        dateInput("ixs-clock-desde", "Desde", state.desde),
        dateInput("ixs-clock-hasta", "Hasta", state.hasta),
        button("Aplicar", actions.filter),
      ),
      ...(state.cargando || state.error
        ? [content(null)]
        : [
            recordTable(filtered.slice(0, 5)),
            div(
              "ixs-effort-more",
              small(`Mostrando ${Math.min(5,filtered.length)} de ${filtered.length} registros`),
              h("small","effort-scroll-hint","Desliza para ver todas las columnas"),
              button(
                `Ver más (${filtered.length})`,
                actions.records,
                "ixs-btn primary",
              ),
            ),
          ]),
    );
}

function showModal(id, content, close, escape = false) {
  document.getElementById(id)?.remove();
  const modal = el("div", { id, class: "ixs-clockify-modal" }, content);
  modal.addEventListener("click", (event) => {
    if (event.target === modal) close();
  });
  if (escape)
    modal.addEventListener("keydown", (event) => {
      if (event.key === "Escape") close();
    });
  document.body.append(modal);
  return modal;
}
export function activityModal(task, person, close) {
  const records = person.registros
    .slice()
    .sort((a, b) =>
      (String(b.fecha || "") + " " + String(b.inicio || "")).localeCompare(
        String(a.fecha || "") + " " + String(a.inicio || ""),
      ),
    );
  const modal = showModal(
    "ixs-actividad-modal",
    el(
      "div",
      {
        class: "ixs-clockify-dialog ixs-activity-dialog",
        role: "dialog",
        "aria-modal": "true",
        "aria-label": "Descripciones de actividad",
      },
      div(
        "ixs-section-head",
        div(
          "",
          h("h3", "", icon("list"), " ", task.nombre),
          div(
            "ixs-activity-modal-info",
            b(person.nombre),
            h("span", "ixs-activity-modal-pill", num(person.horas, 2) + " h"),
            span(records.length + " registro(s)"),
          ),
        ),
        button("✕ Cerrar", close),
      ),
      recordTable(records, "activity"),
      div(
        "ixs-activity-modal-info",
        span("Actividad: " + task.nombre),
        span("·"),
        span("Recurso: " + person.nombre),
      ),
    ),
    close,
    true,
  );
  modal.querySelector("button")?.focus();
}
export function recordsModal(state, records, close) {
  showModal(
    "ixs-clockify-modal",
    el(
      "div",
      {
        class: "ixs-clockify-dialog",
        role: "dialog",
        "aria-modal": "true",
        "aria-label": "Registros Clockify",
      },
      div(
        "ixs-section-head",
        div(
          "",
          h("h3", "", icon("clock"), " Detalle de registros (Clockify)"),
          small(
            `${dateText(state.desde)} → ${dateText(state.hasta)} · ${records.length} registros`,
          ),
        ),
        button("✕ Cerrar", close),
      ),
      recordTable(records, "full"),
    ),
    close,
  );
}
