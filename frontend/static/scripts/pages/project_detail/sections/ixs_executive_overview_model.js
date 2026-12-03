import {dateMs, num, pct} from "./ixs_executive_model.js";
import {planningTimelineModel} from "./ixs_planning_timeline_model.js?v=20261127-phase-plan";
import {cleanHtml, isClosed} from "./raid_model.js";

// Calendar-day comparison, independent of daylight-saving/timezone offsets.
const day = (value) => {
  const date = new Date(dateMs(value));
  return Number.isFinite(+date)
    ? Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) / 86400000
    : NaN;
};

export function statePresentation(state, finalized = false) {
  const text = String(state || "").toUpperCase();
  if (finalized || /FINALIZADO|CERRADO/.test(text)) return {tone:"gray", attention:false};
  if (/RIESGO|CR[IÍ]TIC/.test(text)) return {tone:"red", attention:true};
  if (/ATENCI[OÓ]N|SUSPENDIDO/.test(text)) return {tone:"orange", attention:true};
  if (/EN CONTROL|EN TIEMPO/.test(text)) return {tone:"green", attention:false};
  return {tone:"gray", attention:false};
}

export function executiveOverview(data) {
  const timeline = planningTimelineModel(data);
  const original = data.planOriginal?.finish || timeline?.baselineFinish || "";
  // A completed project never substitutes the planned finish for a missing close.
  const finish = data.finalizacion?.closed ? data.finalizacion.date || ""
    : data.proyecto?.calendarioActual?.finish || "";
  const available = Number.isFinite(day(original)) && Number.isFinite(day(finish));
  const quality = data.proyecto?.cierreAzure?.quality;
  return {
    time: {original, finish, available, days: available ? day(finish) - day(original) : null,
      closed: !!data.finalizacion?.closed},
    quality: quality?.available ? quality : {available: false, stages: [], pending: null},
  };
}

export function progressReasons(data) {
  const advance=data.avance || {}, detail=advance.desglose;
  if(advance.pct==null || !Number.isFinite(Number(advance.pct)))
    return [detail?.workItemsTotal===0 ? "Sin work items de Azure para calcular el avance." : "Sin datos suficientes para calcular el avance."];
  if(detail && detail.pctFases!=null && detail.pctWorkItems!=null) return [
    `Fases (fechas y estado): ${pct(detail.pctFases)}.`,
    `Work items: ${num(detail.workItemsCerrados,0)} de ${num(detail.workItemsTotal,0)} cerrados (${pct(detail.pctWorkItems)}).`,
    `Se toma el menor: ${pct(advance.pct)}.`,
  ];
  if(/Hitos|Azure Iterations/.test(advance.fuente || "")) return [
    ...(advance.hitosCompletados!=null && advance.hitosTotal!=null ? [`${num(advance.hitosCompletados,0)} de ${num(advance.hitosTotal,0)} fases completadas.`] : []),
    ...(advance.etapaActualPct!=null ? [`Etapa en curso: ${pct(advance.etapaActualPct)} según sus fechas.`] : []),
    detail?.pctFases!=null ? `Estimación por fases: ${pct(detail.pctFases)}.` : "Estimación según estado y fechas de las fases.",
    ...(!detail && /Azure/.test(advance.fuente || "") ? ["Desglose de work items no disponible en esta consulta."] : []),
  ];
  return [`Avance registrado: ${pct(advance.pct)}.`, `Fuente: ${advance.fuente || "No indicada"}.`];
}

export function registeredFollowup(registry, actions) {
  const risks = (registry?.ok ? registry.registros || [] : [])
    .filter((row) => ["Risk", "Issue"].includes(row.tipo) && !isClosed(row))
    .map((row) => {
      const detail = row.riskDetalle || row.issueDetalle || {};
      return {id: row.id, type: row.tipo === "Risk" ? "Riesgo" : "Issue",
        title: cleanHtml(row.titulo),
        plan: cleanHtml(detail.planMitigacion || detail.plan),
        owner: cleanHtml(row.asignadoA), date: detail.fechaSeguimiento || ""};
    });
  const actionRows = (actions?.ok ? actions.acciones?.filas || [] : [])
    .filter((row) => !/completado|cancelado/i.test(row.estado || ""))
    .map((row) => ({id: row.uid, type: "Acción", title: cleanHtml(row.accion),
      plan: "", owner: cleanHtml(row.responsable), date: row.fechaLimite || ""}));
  return {rows: [...risks, ...actionRows], registryAvailable: registry?.ok === true && Array.isArray(registry.registros),
    actionsAvailable: actions?.ok === true && Array.isArray(actions.acciones?.filas)};
}

// Explain the status already returned by the server; do not classify it again
// from the separate timeline/quality cards or from unrelated RAID records.
export function stateReasons(data) {
  const state = String(data.proyecto?.estadoGeneral || "").toUpperCase();
  if(data.finalizacion?.closed) return ["Cierre confirmado del proyecto."];
  if(/CERRADO/.test(state)) return ["Proyecto registrado como cerrado."];
  if(/SUSPENDIDO/.test(state)) return ["Proyecto registrado como suspendido."];
  const budget = data.presupuesto || {}, advance = data.avance || {};
  const planned = Number(budget.budget), consumed = Number(budget.burn);
  const knownHours = budget.consumoDisponible !== false && budget.burn != null && planned>0 && Number.isFinite(consumed);
  const reported = budget.pctConsumoRaw == null ? NaN : Number(budget.pctConsumoRaw);
  const consumption = knownHours ? Number.isFinite(reported) ? reported
    : Math.round(consumed/planned*1000)/10 : NaN;
  const elapsed = advance.pctTiempoTranscurrido == null ? NaN : Number(advance.pctTiempoTranscurrido);
  if(/RIESGO/.test(state)) {
    if(consumption>100) return [`Presupuesto excedido en ${pct(consumption-100)}: ${num(consumed,2)} h consumidas de ${num(planned,2)} h.`];
    if(Number.isFinite(consumption) && elapsed>0 && consumption/elapsed>1.3) return [`Consumo adelantado al plan: ${pct(consumption)} de horas con ${pct(elapsed)} del tiempo transcurrido.`];
    return ["Motivo del estado no disponible en los datos recibidos."];
  }
  if(/ATENCI[ÓO]N/.test(state)) {
    if(Number.isFinite(consumption) && elapsed>0 && consumption/elapsed>1.1)
      return [`Consumo adelantado al plan: ${pct(consumption)} de horas con ${pct(elapsed)} del tiempo transcurrido.`];
    if(advance.pct!=null && Number.isFinite(Number(advance.pct)) && elapsed>0)
      return [`Avance de ${pct(advance.pct)} con ${pct(elapsed)} del tiempo transcurrido.`];
    return ["El cálculo de consumo y ritmo requiere atención."];
  }
  return /EN CONTROL/.test(state) ? ["Sin alertas de consumo o ritmo en el cálculo del estado."]
    : ["Motivo del estado no disponible en los datos recibidos."];
}
