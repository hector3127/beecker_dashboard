import {el} from "#app/lib/dom.js";
import {formatNumber} from "#app/lib/format.js";
import {icon} from "./ixs_icons.js";
import {executiveModel,formatDate} from "./aer_executive_model.js";
import {aerKpi,aerPanorama,aerHours as hours} from "./aer_kpi.js?v=20261127-aer-refresh";

const h=(tag,cls,...body)=>el(tag,cls ? {class:cls} : {},...body.flat(Infinity).filter(x=>x!=null && x!==false));
const div=(cls,...body)=>h("div",cls,...body);
const b=text=>h("b","",text), small=text=>h("small","",text);
const empty=text=>div("aer-exec-empty",text);
const pct=value=>`${formatNumber(value,0)}%`;

function tabLink(text,tab,navigate) {
  const link=el("a",{href:"#aer-tab-content",class:"aer-exec-attn-link"},text);
  link.addEventListener("click",event=>{event.preventDefault();navigate(tab);});
  return link;
}
const heading=(title,right)=>div("aer-card-title-row",h("h3","",title),right);

function criticalRisks(m,navigate) {
  return div("aer-critical-first",heading("Riesgos críticos",tabLink("Ver riesgos →","riesgos",navigate)),
    m.criticos ? (m.d.riesgos?.criticos || []).slice(0,3).map(row=>div("aer-critical-row",h("span","aer-critical-icon",icon("warning")),
      div("",b(row.riesgo || row.descripcion || "Riesgo sin título"),small([row.impacto,row.estado].filter(Boolean).join(" · ")))))
      : empty("Sin riesgos críticos registrados."));
}

function summary(m) {
  const consumption=m.k.consumoPct;
  const point=(title,value,sub,tone="")=>div(`aer-summary-pillar ${tone}`,small(title),b(value),small(sub));
  return div("aer-summary-pillars",h("h4","","Resumen"),
    point("Costo · esfuerzo",hours(m.k.horasTotales),m.k.budgetHoras!=null ? `${hours(m.k.budgetHoras)} presupuestadas` : "Sin presupuesto registrado",consumption>100 ? "red" : ""),
    point("Tiempo",`${formatNumber(m.vencidos,0)} compromisos vencidos`,`${formatNumber(m.vencenHoy,0)} vencen hoy`,m.vencidos ? "red" : "green"),
    point("Seguimiento",`${formatNumber(m.bloqueos,0)} bloqueos críticos`,`${formatNumber(m.cerrados,0)} de ${formatNumber(m.total,0)} compromisos cerrados`,m.bloqueos ? "red" : "green"));
}

function attention(m,navigate) {
  const destination={"Planeación":"planeacion","Acciones":"acciones","Riesgos":"riesgos","Esfuerzo":"esfuerzo"};
  return div("aer-summary-attention",heading("Requiere atención",tabLink("Ver todas las acciones →","acciones",navigate)),
    div("aer-exec-attn",m.attn.slice(0,4).map(row=>div(`aer-exec-alert ${row.cls}`,
      h("span","dot"),div("txt",b(row.title),small(row.detail || "")),
      destination[row.source] ? tabLink(row.source+" →",destination[row.source],navigate) : h("span","pill",row.source)))));
}

function upcoming(m,navigate) {
  return div("aer-card",heading("Próximos hitos / decisiones (30 días)",tabLink("Ver todos →","planeacion",navigate)),
    div("aer-exec-list",m.upcomingCombined.length ? m.upcomingCombined.slice(0,5).map(row=>div("row",
      h("span",`aer-event-symbol ${row.tipo}`,icon("flag")),
      div("txt",b(row.titulo),small(row.responsable || "Sin responsable")),
      h("time","date",formatDate(row.fecha)))) : empty("Sin compromisos o acciones próximas.")));
}

function finances(m,navigate) {
  return div("aer-card",heading("Presupuesto y consumo",tabLink("Ver esfuerzo →","esfuerzo",navigate)),
    div("aer-budget-facts",...[
      ["Presupuestadas",m.k.budgetHoras==null ? "—" : hours(m.k.budgetHoras)],
      ["Registradas",m.k.horasTotales==null ? "—" : hours(m.k.horasTotales)],
      ["Saldo",m.k.balanceHoras==null ? "—" : hours(m.k.balanceHoras)],
    ].map(([label,value])=>div("aer-budget-fact",small(label),b(value)))),
    div("aer-effort-split",h("span","",`Facturables: ${hours(m.k.horasFacturables)}`),h("span","",`No facturables: ${hours(m.k.horasNoFacturables)}`),h("span","",`Fuera de horario: ${hours(m.k.horasFueraHorario)}`)));
}

function dependencies(m,navigate) {
  const stat=(tone,value,label)=>div(`aer-dependency-stat ${tone}`,b(formatNumber(value,0)),small(label));
  return div("aer-card",heading("Riesgos y dependencias",tabLink("Ver todos →","riesgos",navigate)),
    div("aer-exec-stats",stat("red",m.criticos,"Riesgos críticos"),stat("violet",m.depVencidas+m.depAbiertas+m.depDetenidas,"Dependencias"),stat(m.bloqueos ? "red" : "green",m.bloqueos,"Bloqueos críticos")),
    div("aer-exec-dep-list",m.depUnique.filter(row=>row.status!=="Resuelta").slice(0,3).map(row=>div("aer-exec-dep-item",b(row.dependencia),h("span",`aer-badge ${row.status==="Vencida" ? "bad" : row.status==="Detenida" ? "warn" : "info"}`,row.status))),
      !m.depUnique.some(row=>row.status!=="Resuelta") ? empty("Sin dependencias abiertas, detenidas o vencidas.") : null));
}

export function renderAerExecutive(target,data,navigate,now=new Date()) {
  const m=executiveModel(data,now), k=m.k;
  const healthKnown=k.healthScore!=null;
  const healthTone=!healthKnown ? "gray" : m.healthScore>=85 ? "green" : m.healthScore>=70 ? "orange" : "red";
  const consumed=k.consumoPct==null ? null : Number(k.consumoPct);
  const healthReasons=[m.vencidos ? `${m.vencidos} compromisos vencidos.` : "",m.criticos ? `${m.criticos} riesgos críticos.` : "",consumed>100 ? `Consumo de ${pct(consumed)} del presupuesto.` : "",m.bloqueos ? `${m.bloqueos} bloqueos críticos.` : ""].filter(Boolean);
  const cards=[
    {cls:"health",symbol:"check",title:"Estado general",value:k.healthLabel || "Sin evaluación",sub:healthKnown ? `Health Score: ${formatNumber(m.healthScore,0)}/100` : "Sin datos de evaluación",tone:healthTone,attention:healthTone==="red" || healthTone==="orange",help:healthKnown ? `Evaluación del servicio: ${formatNumber(m.healthScore,0)}/100. ${healthReasons.join(" ") || "Sin alertas registradas en este resumen."}` : "No hay evaluación disponible.",valueHelp:true},
    {cls:"progress",symbol:"target",title:"Compromisos cerrados",value:m.total ? pct(m.pctCerrados) : "—",sub:`${m.cerrados} de ${m.total} compromisos`,help:m.total ? `${m.cerrados} compromisos cerrados de ${m.total}. Avance reportado: ${pct(m.pctCerrados)}.` : "Sin compromisos registrados para medir su cierre.",valueHelp:true,percent:m.total ? m.pctCerrados : null},
    {cls:"time",symbol:"clock",title:"Tiempo vs plan",value:healthKnown ? pct(m.tiempoVsPlan) : "—",sub:m.vencidos ? `${m.vencidos} compromiso${m.vencidos===1 ? "" : "s"} vencido${m.vencidos===1 ? "" : "s"}` : "Seguimiento de fechas",tone:!healthKnown ? "gray" : m.tiempoVsPlan>=80 ? "green" : m.tiempoVsPlan>=60 ? "orange" : "red",help:"Puntuación temporal del servicio según compromisos y vigencia. Consulta las fechas en Planeación."},
    {cls:"budget",symbol:"chart",title:"Plan de horas",value:k.budgetHoras==null ? "—" : hours(k.budgetHoras),help:"Horas asignadas por Operaciones. No representan necesariamente las horas vendidas."},
    {cls:"consumed",symbol:"clock",title:"Registradas",value:k.horasTotales==null ? "—" : hours(k.horasTotales),tone:consumed>100 ? "red" : "violet",attention:consumed>100,help:"Horas facturables y no facturables consideradas por el servicio, sin cambiar el cálculo operativo."},
    {cls:"balance",symbol:"cash",title:"Saldo",value:k.balanceHoras==null ? "—" : hours(k.balanceHoras),tone:k.balanceHoras==null ? "gray" : k.balanceHoras<0 ? "red" : "green",attention:k.balanceHoras<0,help:"Horas presupuestadas menos horas registradas. Un saldo negativo indica exceso frente al plan."},
    {cls:"next",symbol:"calendar",title:"Próximo hito",value:m.nextMilestoneDate ? formatDate(m.nextMilestoneDate) : "—",sub:m.nextMilestone ? m.nextMilestone.actividad : "Sin eventos próximos",help:"Primer compromiso pendiente con fecha de fin igual o posterior a la fecha de consulta."},
  ];
  const view=div("aer-exec-view",
    aerPanorama("Panorama del proyecto",div("aer-exec-top",cards.map(card=>aerKpi({...card,cls:`aer-exec-kpi ${card.cls}`})))),
    div("aer-card aer-project-followup",heading("Seguimiento del proyecto"),criticalRisks(m,navigate),div("aer-exec-main",summary(m),attention(m,navigate))),
    div("aer-exec-grid3",upcoming(m,navigate),finances(m,navigate),dependencies(m,navigate)));
  view.dataset.renderer="modular";
  target.replaceChildren(view);
}
