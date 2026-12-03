import test from "node:test";
import assert from "node:assert/strict";
import { planningTimelineModel, phaseTimelineRows, markersByPhase, suspensionBoundaries } from "../../frontend/static/scripts/pages/project_detail/sections/ixs_planning_timeline_model.js";
import { dateMs } from "../../frontend/static/scripts/pages/project_detail/sections/ixs_executive_model.js";

const original = {nombre:"Development",fechaInicioPlan:"2026-10-01",fechaFinPlan:"2026-10-20"};
const current = {name:"Development",start:"2026-11-02",finish:"2026-11-27"};

test("Captured phase dates replace the historical baseline without changing Azure",()=>{
  const stages=[
    {name:"Discovery",start:"2026-11-01",finish:"2026-11-05"},
    {name:"Development",start:"2026-11-06",finish:"2026-11-20"},
    {name:"Deployment",start:"2026-11-21",finish:"2026-12-01"},
  ];
  const data={hitosFuente:"Azure",hitosHistoricos:[original],
    planOriginal:{stages,finish:"2026-12-01"},
    proyecto:{calendarioActual:{stages:[current],finish:"2026-11-27"}}};
  const before=structuredClone(data), model=planningTimelineModel(data);
  assert.deepEqual(model.plan.map(row=>[row.name,row.from,row.to]),stages.map(row=>[row.name,row.start,row.finish]));
  assert.equal(model.rows.length,3);
  assert.equal(model.baselineFinish,"2026-12-01");
  assert.equal(model.execution[0].to,"2026-11-27");
  assert.deepEqual(data,before);
});

test("Planning keeps original baseline separate from Azure current dates and Sheet actual history", () => {
  const data = {
    hitosFuente:"Azure", hitosHistoricos:[original],
    hitos:[{...original,fechaFinPlan:"2026-11-27"}],
    proyecto:{calendarioActual:{stages:[current],finish:"2026-11-27"}},
    historialCompleto:[{fase:"Development",fechaInicio:"2026-10-02",fechaFin:"2026-10-19"}],
    suspensiones:[{fechaInicio:"2026-11-10",fechaFin:"2026-11-12"}],
    hitosAdicionales:[{tipo:"VoBo",fecha:"2026-11-18"}],
  };
  const before = structuredClone(data);
  const m = planningTimelineModel(data);
  assert.equal(m.plan[0].to, "2026-10-20");
  assert.equal(m.execution[0].to, "2026-11-27");
  assert.equal(m.historical[0].end, "2026-10-19");
  assert.equal(m.label, "Calendario vigente de Azure");
  assert.equal(m.finish, "2026-11-27");
  assert.equal(m.baselineFinish, "2026-10-20");
  assert.equal(m.holds.length, 1);
  assert.equal(m.markers[0].sourceIndex, 0);
  assert.deepEqual(data, before);
});

test("Azure calendar is never presented as the original baseline or actual execution", () => {
  const m = planningTimelineModel({hitosFuente:"Azure",hitos:[original],
    proyecto:{calendarioActual:{stages:[current]}}});
  assert.equal(m.plan.length, 0);
  assert.equal(m.label, "Calendario vigente de Azure");
  assert.equal(m.execution.length, 1);
});

test("Confirmed closure uses only its closure date, without substituting a calendar finish", () => {
  const data = {proyecto:{calendarioActual:{stages:[current],finish:"2026-11-27"}},
    finalizacion:{closed:true,date:"2026-11-18"}};
  assert.equal(planningTimelineModel(data).finish, "2026-11-18");
  data.finalizacion.date = null;
  assert.equal(planningTimelineModel(data).finish, null);
});

test("No data produces an empty timeline; explicit holds and lone events stay visible", () => {
  assert.equal(planningTimelineModel({}), null);
  const m = planningTimelineModel({hitosAdicionales:[{tipo:"Demo",fecha:"2026-11-15"}],
    suspensiones:[{fechaInicio:"2026-11-02",fechaFin:"2026-11-06"}]});
  assert.equal(m.holds.length, 1);
  assert.equal(m.markers.length, 1);
  assert.equal(m.execution.length, 0);
});

test("Invalid or reversed phase dates do not create bars or infer suspension", () => {
  const m = planningTimelineModel({proyecto:{calendarioActual:{stages:[current,
    {name:"Discovery",start:"2026-12-01",finish:"2026-11-01"},
    {name:"Deployment",start:"",finish:"2026-12-20"}]}}});
  assert.equal(m.execution.length, 1);
  assert.equal(m.holds.length, 0);
});

test("One row per phase keeps both sources and clips holds to affected intervals", () => {
  const plan = [{name:"Discovery EST",from:"2026-05-07",to:"2026-05-14"},
    {name:"Development EST",from:"2026-05-15",to:"2026-05-29"}];
  const current = [{name:"Discovery",from:"2026-05-07",to:"2026-06-16"},
    {name:"Development",from:"2026-06-16",to:"2026-09-10"},
    {name:"Deployment",from:"2026-09-11",to:"2026-11-27"}];
  const holds = [{from:"2026-05-15",to:"2026-06-05"},
    {from:"2026-07-07",to:"2026-08-23"}, {from:"2026-09-25",to:"2026-10-15"}];
  const before = structuredClone({plan,current,holds});
  const rows = phaseTimelineRows(plan,current,holds);
  assert.deepEqual(rows.map((r)=>r.phase),["discovery","development","deployment"]);
  assert.equal(rows[0].plan.length,1);
  assert.equal(rows[0].current.length,1);
  assert.equal(rows[2].plan.length,0);
  assert.deepEqual(rows.map((r)=>r.holds.length),[1,1,1]);
  assert.deepEqual(rows[1].holds[0],{from:dateMs("2026-07-07"),to:dateMs("2026-08-23")});
  assert.deepEqual({plan,current,holds},before);
});

test("A suspension crossing a phase boundary is clipped separately without filling gaps", () => {
  const current=[{name:"Discovery",from:"2026-05-01",to:"2026-05-10"},
    {name:"Development",from:"2026-05-15",to:"2026-05-30"}];
  const rows=phaseTimelineRows([],current,[{from:"2026-05-07",to:"2026-05-20"}]);
  assert.deepEqual(rows[0].holds,[{from:dateMs("2026-05-07"),to:dateMs("2026-05-10")}]);
  assert.deepEqual(rows[1].holds,[{from:dateMs("2026-05-15"),to:dateMs("2026-05-20")}]);
  assert.equal(phaseTimelineRows([],[],[{from:"2026-05-07",to:"2026-05-20"}]).length,0);
});

test("Milestones preserve original placement on their phase or the closest interval", () => {
  const rows = phaseTimelineRows([], [
    {name:"Discovery",from:"2026-05-07",to:"2026-06-16"},
    {name:"Development",from:"2026-06-17",to:"2026-09-10"},
    {name:"Deployment",from:"2026-09-11",to:"2026-11-27"},
  ], []);
  const markers = [{time:dateMs("2026-09-09"),sourceIndex:0,icon:"🧪"},
    {time:dateMs("2026-09-10"),sourceIndex:1,icon:"🎥"},
    {time:dateMs("2026-12-05"),sourceIndex:2,icon:"📌"}];
  const before = structuredClone({rows,markers});
  const placed = markersByPhase(rows,markers);
  assert.deepEqual(placed.byRow.map((items)=>items.map((m)=>m.sourceIndex)),[[],[0,1],[2]]);
  assert.deepEqual(placed.unassigned,[]);
  assert.deepEqual({rows,markers},before);
});

test("Milestones stay visible as unassigned when there is no current phase", () => {
  const rows=phaseTimelineRows([{name:"Discovery EST",from:"2026-05-01",to:"2026-05-14"}],[],[]);
  const marker={time:dateMs("2026-05-07"),sourceIndex:5};
  assert.deepEqual(markersByPhase(rows,[marker]),{byRow:[[]],unassigned:[marker]});
});

test("Suspension endpoints keep the actual dates when a suspension crosses phases", () => {
  const data = {proyecto:{calendarioActual:{stages:[
    {name:"Discovery",start:"2026-05-01",finish:"2026-05-10"},
    {name:"Development",start:"2026-05-15",finish:"2026-05-30"},
  ]}},suspensiones:[{fechaInicio:"2026-05-07",fechaFin:"2026-05-20",motivo:"VoBo pendiente"}]};
  const before = structuredClone(data);
  const model = planningTimelineModel(data);
  const boundaries = suspensionBoundaries(model.holds);
  assert.deepEqual(boundaries.map((mark)=>[mark.boundary,mark.time]),[
    ["start",dateMs("2026-05-07")],["end",dateMs("2026-05-20")],
  ]);
  assert.deepEqual(markersByPhase(model.rows,boundaries).byRow.map((items)=>items.map((m)=>m.boundary)),[["start"],["end"]]);
  assert.equal(boundaries[0].hold.reason,"VoBo pendiente");
  assert.deepEqual(data,before);
});

test("An open suspension has a start marker and no invented finish marker", () => {
  const model = planningTimelineModel({suspensiones:[{fechaInicio:"2026-01-01"}]});
  const boundaries = suspensionBoundaries(model.holds);
  assert.equal(boundaries.length,1);
  assert.equal(boundaries[0].boundary,"start");
  assert.equal(boundaries[0].hold.active,true);
  assert.equal(boundaries[0].hold.reason,"");
  assert.equal(markersByPhase([],boundaries).unassigned.length,1);
});
