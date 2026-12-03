import test from "node:test";
import assert from "node:assert/strict";
import {executiveOverview,registeredFollowup,stateReasons,statePresentation,progressReasons} from "../../frontend/static/scripts/pages/project_detail/sections/ixs_executive_overview_model.js";

test("Progress explains the actual inputs and missing evidence without inventing counts",()=>{
  assert.deepEqual(progressReasons({avance:{pct:35,desglose:{pctFases:70,pctWorkItems:35,workItemsCerrados:7,workItemsTotal:20}}}),[
    "Fases (fechas y estado): 70%.","Work items: 7 de 20 cerrados (35%).","Se toma el menor: 35%.",
  ]);
  assert.match(progressReasons({avance:{pct:null,desglose:{workItemsTotal:0}}})[0],/Sin work items/);
  assert.match(progressReasons({avance:{pct:0,desglose:{pctFases:70,pctWorkItems:0,workItemsCerrados:0,workItemsTotal:20}}})[2],/menor: 0%/);
  assert.match(progressReasons({avance:{pct:35,fuente:"Azure Iterations y work items"}}).join(" "),/no disponible/);
});
test("Status colors distinguish warnings, closure and missing evidence",()=>{
  for (const [state,tone,attention] of [
    ["ATENCIÓN","orange",true],["SUSPENDIDO","orange",true],
    ["EN RIESGO","red",true],["EN CONTROL","green",false],
    ["FINALIZADO","gray",false],["CERRADO","gray",false],["Sin estado","gray",false],
  ]) assert.deepEqual(statePresentation(state),{tone,attention});
  assert.deepEqual(statePresentation("EN RIESGO",true),{tone:"gray",attention:false});
});
const project = () => ({hitosFuente:"Azure",hitosHistoricos:[
  {nombre:"Deployment",fechaInicioPlan:"2026-10-20",fechaFinPlan:"2026-10-31"}],
  proyecto:{calendarioActual:{finish:"2026-11-03",stages:[]}}});

test("Manual original plan takes priority and preserves Azure dates",()=>{
  const data=project();
  data.planOriginal={finish:"2026-11-03",start:"2026-10-01"};
  assert.equal(executiveOverview(data).time.days,0);
  data.planOriginal.finish="2026-11-05";
  assert.equal(executiveOverview(data).time.days,-2);
  data.planOriginal.finish="2026-11-01";
  assert.equal(executiveOverview(data).time.days,2);
  assert.equal(data.proyecto.calendarioActual.finish,"2026-11-03");
});

test("Time compares original baseline with Azure dates without mutating evidence",()=>{
  const data=project(), before=structuredClone(data);
  assert.equal(executiveOverview(data).time.days,3);
  assert.deepEqual(data,before);
  data.finalizacion={closed:true,date:"2026-10-30"};
  assert.equal(executiveOverview(data).time.days,-1);
  data.finalizacion.date=null;
  assert.equal(executiveOverview(data).time.available,false);
});
test("Missing baseline or Azure finish never implies zero deviation",()=>{
  const data=project();
  delete data.hitosHistoricos;
  assert.equal(executiveOverview(data).time.days,null);
  data.hitos=project().hitosHistoricos;
  assert.equal(executiveOverview(data).time.days,null);
  const other=project(); delete other.proyecto.calendarioActual.finish;
  assert.equal(executiveOverview(other).time.days,null);
});
test("Date-only deviation survives daylight saving and timezone differences",()=>{
  const previous=process.env.TZ;
  try {
    for(const zone of ["UTC","America/New_York","America/Mexico_City"]){
      process.env.TZ=zone;
      assert.equal(executiveOverview(project()).time.days,3);
    }
  }finally{if(previous===undefined)delete process.env.TZ;else process.env.TZ=previous;}
});
test("Quality preserves published EVA counts and distinguishes missing from zero",()=>{
  const data=project();
  assert.equal(executiveOverview(data).quality.available,false);
  data.proyecto.cierreAzure={quality:{available:true,pending:0,stages:[],cut:"2026-11-24"}};
  assert.equal(executiveOverview(data).quality.pending,0);
  data.proyecto.cierreAzure.quality.pending=12;
  assert.equal(executiveOverview(data).quality.pending,12);
});
test("Follow-up shows documented plans and owners without inventing a causal link",()=>{
  const registry={ok:true,registros:[{id:7,tipo:"Risk",estado:"Active",titulo:"Alcance adicional",asignadoA:"Ana",riskDetalle:{planMitigacion:"<p>Validar alcance</p>",fechaSeguimiento:"2026-11-27"}},
    {id:8,tipo:"Risk",estado:"Closed",titulo:"Cerrado"}]};
  const actions={ok:true,acciones:{filas:[{uid:"a1",accion:"Revisar presupuesto",responsable:"Luis",fechaLimite:"2026-11-28",estado:"Pendiente"},
    {uid:"a2",accion:"Cerrada",estado:"Completado"}]}};
  const model=registeredFollowup(registry,actions);
  assert.equal(model.rows.length,2);
  assert.equal(model.rows[0].plan,"Validar alcance");
  assert.equal(model.rows[1].owner,"Luis");
  assert.equal(model.rows[1].date,"2026-11-28");
  assert.equal(model.rows[0].cause,undefined);
  assert.equal(registeredFollowup(null,actions).registryAvailable,false);
});

test("Risk explanation names budget overrun without blaming separate quality or RAID data",()=>{
  const data={proyecto:{estadoGeneral:"EN RIESGO",cierreAzure:{quality:{pending:12}}},
    presupuesto:{budget:61,burn:92.75,consumoDisponible:true},avance:{pctTiempoTranscurrido:99.5}};
  const before=structuredClone(data);
  assert.deepEqual(stateReasons(data),["Presupuesto excedido en 52%: 93 h consumidas de 61 h."]);
  assert.deepEqual(data,before);
});
test("Pace and consumption explanations follow the reported status, not unrelated alerts",()=>{
  const data={proyecto:{estadoGeneral:"EN RIESGO"},presupuesto:{budget:100,burn:60},avance:{pct:20,pctTiempoTranscurrido:40}};
  assert.match(stateReasons(data)[0],/60% de horas con 40%/);
  data.proyecto.estadoGeneral="ATENCIÓN";
  assert.match(stateReasons(data)[0],/Consumo adelantado/);
  data.presupuesto.burn=20;
  assert.match(stateReasons(data)[0],/Avance de 20% con 40%/);
  data.proyecto.estadoGeneral="EN CONTROL";
  assert.match(stateReasons(data)[0],/Sin alertas de consumo/);
});
test("Closed, suspended and missing-source states do not get a fabricated risk cause",()=>{
  assert.deepEqual(stateReasons({finalizacion:{closed:true}}),["Cierre confirmado del proyecto."]);
  assert.deepEqual(stateReasons({proyecto:{estadoGeneral:"SUSPENDIDO"}}),["Proyecto registrado como suspendido."]);
  const data={proyecto:{estadoGeneral:"EN RIESGO"},presupuesto:{budget:10,burn:50,consumoDisponible:false}};
  assert.match(stateReasons(data)[0],/no disponible/);
  assert.match(stateReasons({})[0],/no disponible/);
});
test("Status explanation uses the server consumption value at its rounding boundary",()=>{
  const data={proyecto:{estadoGeneral:"EN RIESGO"},
    presupuesto:{budget:100,burn:100.04,pctConsumoRaw:100},
    avance:{pctTiempoTranscurrido:70}};
  assert.match(stateReasons(data)[0],/Consumo adelantado al plan: 100%/);
  assert.doesNotMatch(stateReasons(data)[0],/excedido/);
});
