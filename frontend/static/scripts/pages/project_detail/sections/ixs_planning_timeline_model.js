import { dateMs, phases, timelineModel } from "./ixs_executive_model.js";

export function markersByPhase(rows, markers) {
  const byRow = rows.map(() => []), unassigned = [];
  for (const marker of markers) {
    let chosen = -1, distance = Infinity;
    rows.forEach((row, index) => {
      for (const period of row.current) {
        const from = dateMs(period.from), to = dateMs(period.to);
        const gap = marker.time < from ? from - marker.time : marker.time > to ? marker.time - to : 0;
        if (gap < distance) { chosen = index; distance = gap; }
      }
    });
    if (chosen < 0) unassigned.push(marker);
    else byRow[chosen].push(marker);
  }
  return {byRow, unassigned};
}

export function suspensionBoundaries(holds) {
  return holds.flatMap((hold, index) => [
    {time: dateMs(hold.from), boundary: "start", hold, index},
    ...(!hold.active ? [{time: dateMs(hold.to), boundary: "end", hold, index}] : []),
  ]);
}

export function phaseTimelineRows(plan, current, holds) {
  const rows = new Map();
  const key = (name) => String(name || "Fase").replace(/\s+EST$/i, "").trim().toLowerCase();
  for (const [type, items] of [["plan", plan], ["current", current]]) {
    for (const item of items) {
      const id = key(item.name);
      if (!rows.has(id)) rows.set(id, {
        name: String(item.name || "Fase").replace(/\s+EST$/i, "").trim(),
        phase: /^discovery\b/i.test(id) ? "discovery" : /^development\b/i.test(id)
          ? "development" : /^deployment\b/i.test(id) ? "deployment" : "other",
        plan: [], current: [], holds: [],
      });
      rows.get(id)[type].push(item);
    }
  }
  for (const row of rows.values()) {
    for (const item of row.current) for (const hold of holds) {
      const from = Math.max(dateMs(item.from), dateMs(hold.from));
      const to = Math.min(dateMs(item.to), dateMs(hold.to));
      if (from <= to) row.holds.push({from, to});
    }
  }
  const order = {discovery: 0, development: 1, deployment: 2, other: 3};
  return [...rows.values()].sort((a, b) => order[a.phase] - order[b.phase]);
}

// Presentación de fechas: no convierte un calendario en ejecución real.
export function planningTimelineModel(data) {
  const previous = timelineModel(data.hitosFuente === "Azure"
    ? {...data, hitosHistoricos: data.hitosHistoricos || []} : data);
  const schedule = data.proyecto?.calendarioActual;
  const valid = (x) => Number.isFinite(dateMs(x.from)) &&
    Number.isFinite(dateMs(x.to)) && dateMs(x.to) >= dateMs(x.from);
  const manual = data.planOriginal?.stages || [];
  const plan = (manual.length ? manual.map(row=>({name:row.name,from:row.start,to:row.finish,type:"plan"})) : previous?.plan || []).filter(valid);
  const execution = schedule
    ? (schedule.stages || []).map((s) => ({
      name: s.name, from: s.start, to: s.finish, type: "current",
    })).filter(valid)
    : (previous?.real || []).filter(valid);
  const sources = (data.suspensiones || []).filter((item) => item.fechaInicio);
  const holds = (previous?.holds || []).map((hold, index) => ({
    ...hold, active: !sources[index]?.fechaFin,
    reason: sources[index]?.motivo || "",
  })).filter(valid);
  const markers = previous?.markers || [];
  const finish = data.finalizacion?.closed
    ? data.finalizacion.date
    : schedule ? schedule.finish : data.proyecto?.fechaFinEstimada;
  const finishLabel = data.finalizacion?.closed ? "Cierre confirmado" : "Fin vigente";
  const baselineFinish = data.planOriginal?.finish || [...plan].sort((a, b) => dateMs(b.to) - dateMs(a.to))[0]?.to;
  const rows = [...plan, ...execution];
  const times = [...rows, ...holds].flatMap((r) => [dateMs(r.from), dateMs(r.to)])
    .concat(markers.map((m) => m.time), dateMs(finish), dateMs(baselineFinish), dateMs(data.planOriginal?.start)).filter(Number.isFinite);
  if (!times.length) return null;
  times.push(Date.now());
  const day = 86400000;
  const min = Math.min(...times) - day * 4;
  const max = Math.max(...times) + day * 4;
  return {
    plan, execution, holds, markers, finish, finishLabel, baselineFinish, min, max,
    rows: phaseTimelineRows(plan, execution, holds),
    label: schedule ? "Calendario vigente de Azure" : "Ejecución real registrada",
    historical: schedule ? phases(data) : [],
    pos: (d) => (dateMs(d) - min) / (max - min) * 100,
  };
}
