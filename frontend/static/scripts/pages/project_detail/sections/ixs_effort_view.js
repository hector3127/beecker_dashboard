import { el } from "#app/lib/dom.js";
import { icon } from "./ixs_icons.js";
import { num, pct, resourceKey } from "./ixs_executive_model.js";
import { h, div, kpi, heading, balanceBadge, kpiInfo, personnelRole } from "./ixs_executive_view.js?v=20261215-planilla";
import { effortModel } from "./ixs_effort_model.js";

const small = (text) => h("small", "", text);
const b = (text) => h("b", "", text);
const hours = (value) => value == null ? "—" : num(value, 2);

export function effortResources(rows = [], totals = null, filtered = false) {
  const td = (value) => h("td", "", value);
  return div("ixs-table-scroll", h("table", "ixs-table ixs-effort-resource-table",
    h("thead", "", h("tr", "", ["#", "Recurso", "Rol y referencia", "Asignadas (h)", "Facturables (h)",
      "No fact. (h)", "Saldo (h)", "Consumo (%)"].map(label=>el("th",{scope:"col"},label)))),
    h("tbody", "", rows.length ? rows.map((row,index)=>h("tr", "",
      td(index+1), td(div("effort-person", b(row.nombre || "—"),
        row.activo === false ? h("span","effort-inactive","Sin asignación vigente") : null)),
      td(personnelRole(row)),
      td(row.asignacionPendiente ? "Pendiente" : hours(row.horasEstimadas)), td(hours(row.horasReales)), td(hours(row.horasNoFact)),
      td(row.asignacionPendiente ? "Pendiente" : balanceBadge(row.balance)), td(!row.asignacionPendiente && Number(row.horasEstimadas)>0
        ? h("span",`effort-consumption ${Number(row.pctCumplimiento)>100 ? "over" : ""}`,pct(row.pctCumplimiento)) : "—")))
      : h("tr", "", el("td",{colspan:8},"Sin recursos para esta búsqueda."))),
    totals ? h("tfoot","",h("tr","",el("th",{colspan:3,scope:"row"},filtered ? "Total asignaciones (todas)" : "Total asignaciones"),
      td(totals.asignacionPendiente ? "Pendiente" : hours(totals.horasEstimadas)), td(hours(totals.horasReales)), td(hours(totals.horasNoFact)),
      td(totals.asignacionPendiente ? "Pendiente" : balanceBadge(totals.balance)), td(!totals.asignacionPendiente && Number(totals.horasEstimadas)>0 ? pct(totals.pctCumplimientoHoras) : "—"))) : null));
}

export function renderEffortResources(target, data, query = "") {
  const term=resourceKey(query);
  const rows=(data.filasRecursosCompleto || []).filter(row=>!term || resourceKey(`${row.nombre || ""} ${row.posicion || ""} ${row.planilla?.job || ""} ${row.planilla?.band || ""}`).includes(term));
  target.replaceChildren(effortResources(rows,data.totalesRecursos,!!term));
  const count=target.closest(".ixs-exec-workload")?.querySelector(".effort-resource-count");
  if(count) count.textContent=term ? `${rows.length} de ${(data.filasRecursosCompleto || []).length} recursos` : `${rows.length} recursos`;
}

export function renderEffort(target, data, actions = {}) {
  const eff=effortModel(data), pr=data.presupuesto || {}, totals=data.totalesRecursos || {};
  const knownBudget=pr.budget!=null && Number(pr.budget)>0;
  const knownConsumption=pr.consumoDisponible!==false;
  const balanceKnown=knownBudget && knownConsumption && pr.etc!=null;
  const balanceTone=balanceKnown ? (Number(pr.etc)<0 ? "red" : "green") : "violet";
  const tile=(symbol,title,value,description,tone,explanation)=>{
    const node=kpi(symbol,title,value,description,null);
    node.classList.add("project-kpi-tile"); node.dataset.tone=tone;
    if(tone==="red") node.querySelector(".ixs-icon").replaceChildren(icon("warning"));
    node.append(kpiInfo(title,explanation));
    return node;
  };
  const pending=(id)=>el("section",{id,class:"ixs-card"},small("Consultando Clockify…"));
  const table=div("ixs-effort-compact");
  const search=el("input",{id:"ixs-effort-resource-search",type:"search",placeholder:"Buscar persona, rol, puesto o banda", "aria-label":"Buscar persona o rol"});
  search.addEventListener("input",()=>renderEffortResources(table,data,search.value));
  const resourceHead=el("button",{type:"button",class:"ixs-btn effort-excess-button",onclick:actions.excess},
    icon("eye"),"Ver horas fuera de las estimadas");
  const stat=(symbol,label,value,extra="")=>div(`effort-total ${extra}`,
    h("span","effort-total-icon",icon(symbol)),
    div("",small(label),b(value)));
  const resources=h("section","ixs-card ixs-exec-workload",
    heading("people","Consumo por recurso",resourceHead),
    div("effort-record-totals",
      stat("people","Asignadas a recursos",totals.asignacionPendiente ? "Pendiente" : hours(totals.horasEstimadas)+" h","effort-allocation-note"),
      stat("clock","Registradas",knownConsumption ? hours(eff.real)+" h" : "—"),
      stat("check","Facturables",knownConsumption ? hours(eff.fact)+" h" : "—"),
      stat("layers","No facturables",knownConsumption ? hours(eff.noFact)+" h" : "—")),
    div("effort-resource-tools",
      el("label",{for:"ixs-effort-resource-search",class:"effort-resource-search"},
        h("span","effort-search-label","Buscar recurso"),search),
      h("span","effort-resource-count","")),table,
    div("effort-table-footer",small("Saldo: asignadas menos facturables."),
      h("small","effort-scroll-hint","Desliza para ver todas las columnas")));
  const view=div("ixs-effort-view",
    h("section","ixs-card effort-overview",heading("chart","Panorama de esfuerzo"),
      div("ixs-effort-kpis6",
      tile("cash","Presupuesto del proyecto",knownBudget ? hours(pr.budget)+" h" : "—","","violet","Presupuesto de horas del proyecto en el Summary de Azure."),
      tile("clock","Consumo del proyecto",knownConsumption && pr.burn!=null ? hours(pr.burn)+" h" : "—","Horas facturables",knownBudget && knownConsumption && Number(pr.burn)>Number(pr.budget) ? "red" : "violet","Consumo facturable del proyecto, con el mismo alcance que Ejecutivo y su presupuesto."),
      tile("target","Saldo del proyecto",balanceKnown ? hours(pr.etc)+" h" : "—","Presupuesto menos facturables",balanceTone,"Presupuesto del proyecto menos consumo facturable. Mismo saldo que Ejecutivo; negativo indica exceso."))),
    resources,
    div("ixs-grid2 ixs-effort-charts",pending("ixs-actividad-card"),pending("ixs-tendencia-card")),
    h("section","ixs-card effort-investment-section",heading("chart","Inversión y horario",
      h("span","effort-outside-hours",`Fuera de horario: ${hours(eff.fueraHorario)} h`)),
      el("div",{id:"ixs-tasks-effort",class:"exec-investments"},small("Consultando inversiones…"))),
    pending("ixs-registros-card"));
  target.replaceChildren(view);
  renderEffortResources(table,data);
  target.dataset.renderer="modular-effort";
}
