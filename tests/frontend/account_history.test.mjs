import test from 'node:test';
import assert from 'node:assert/strict';
import {financialText, graphScale, graphDomain, METRICS, filterInvestments, annualFinancialSummary, periodLabel, monthLabel, investmentScope} from '../../frontend/static/scripts/pages/account/sections/history_model.js';

test('los pendientes son distintos de cero y el formato no modifica el dato',()=>{
  assert.equal(financialText(null),'Pendiente');
  assert.equal(financialText(0),'0');
  assert.equal(financialText(0,true),'0%');
  assert.equal(financialText(18.57),'18.57');
  const data=[{revenue:null,cost:18.57},{revenue:100.34,cost:null}];
  assert.equal(graphScale(data),100.34);
  assert.equal(data[0].cost,18.57);
  assert.ok(!METRICS.some(([key])=>key==='dm'));
});
test('incluir .000 cambia costo y margen sin alterar payroll, revenue ni la evidencia original',()=>{
  const month={month:'2026-01',revenue:100,cost:60,payroll:40,zero_cost:20,
    payroll_partial:false,zero_partial:false,payroll_pending:[],zero_pending:[],common_pending:[]};
  const data={months:[month],projects:[{id:'P.001',months:[month]}]};
  const original=structuredClone(data);
  assert.equal(investmentScope(data,true).months[0].margin,40);
  const without=investmentScope(data,false);
  assert.equal(without.months[0].cost,40);
  assert.equal(without.months[0].margin,60);
  assert.equal(without.months[0].payroll,40);
  assert.equal(without.months[0].zero_applied,0);
  assert.equal(without.months[0].zero_cost,20);
  assert.equal(without.projects[0].months[0].cost,40);
  assert.deepEqual(data,original);
});
test('una inversión desconocida queda pendiente y no bloquea la comparación de payroll conocido',()=>{
  const data={months:[{month:'2026-01',revenue:100,cost:40,payroll:40,zero_cost:null,
    payroll_partial:false,zero_partial:true,zero_pending:['Sin vínculo .000'],payroll_pending:[],common_pending:[]}],projects:[]};
  const withZero=investmentScope(data,true).months[0];
  assert.equal(withZero.zero_applied,null);
  assert.equal(withZero.partial,true);
  assert.deepEqual(withZero.pending,['Sin vínculo .000']);
  const without=investmentScope(data,false).months[0];
  assert.equal(without.partial,false);
  assert.equal(without.cost,40);
  assert.equal(without.zero_applied,0);
  assert.deepEqual(without.pending,[]);
});
test('las inversiones se filtran por mes, clasificación y persona sin alterar importes',()=>{
  const rows = [
    {month:'2026-01',bucket:'commercial',project:'GNP.000',person:'Ana',band:'A1',tags:['INV_COMERCIAL'],amount:19.99},
    {month:'2026-02',bucket:'unclassified',project:'GNP.000',person:'Luis',band:null,tags:[],amount:null},
  ];
  assert.deepEqual(filterInvestments(rows,'2026-01','commercial','ana'),[rows[0]]);
  assert.deepEqual(filterInvestments(rows,'','unclassified','Luis'),[rows[1]]);
  assert.deepEqual(filterInvestments(rows,'2026-02','commercial'),[]);
  assert.equal(rows[0].amount,19.99);
  assert.equal(rows[1].amount,null);
});
test('la gráfica conserva pérdidas, ajustes negativos y huecos sin inventar ceros',()=>{
  assert.deepEqual(graphDomain([{revenue:-30,cost:10,margin:-45},{revenue:100,cost:0,margin:120}]),{min:-30,max:100,marginMin:-45,marginMax:120});
  assert.deepEqual(graphDomain([{revenue:null,cost:null,margin:null}]),{min:0,max:1,marginMin:0,marginMax:100});
});
test('las tarjetas anuales suman la misma evidencia mensual y ponderan el margen por revenue',()=>{
  const months=Array.from({length:12},()=>({revenue:0,cost:0,partial:false}));
  months[0]={revenue:100,cost:200,partial:false};
  months[1]={revenue:900,cost:100,partial:false};
  assert.deepEqual(annualFinancialSummary(months),{revenue:1000,cost:300,gross_profit:700,margin:70,partial:false});
  months[2]={revenue:null,cost:50,partial:true};
  assert.deepEqual(annualFinancialSummary(months),{revenue:1000,cost:350,gross_profit:650,margin:65,partial:true});
  assert.deepEqual(annualFinancialSummary([{revenue:null,cost:null}]),{revenue:null,cost:null,gross_profit:null,margin:null,partial:true});
  assert.equal(annualFinancialSummary([{revenue:0,cost:20}]).margin,null);
});
test('los rangos y meses posteriores a 2026 conservan sus etiquetas y no quedan parciales por durar menos de un año',()=>{
  assert.equal(periodLabel({period:{start:'2027-01-01',end:'2027-12-31'}}),'2027');
  assert.equal(periodLabel({period:{start:'2026-12-10',end:'2027-01-20'}}),'10/12/2026 – 20/01/2027');
  assert.equal(monthLabel('2027-01',true),'Ene 2027');
  assert.equal(monthLabel('2026-10'),'Oct');
  assert.equal(annualFinancialSummary([{revenue:100,cost:20,partial:false}]).partial,false);
});
test('rentabilidad: operativa suma horas 00 sin etiqueta y acumulado',async()=>{
  const {metricValue,cumulativeProfit}=await import('../../frontend/static/scripts/pages/account/sections/history_model.js');
  assert.equal(metricValue({zero_investment:5,zero_unclassified:2},'zero_operativa'),7);
  assert.equal(metricValue({zero_investment:null,zero_unclassified:null},'zero_operativa'),null);
  assert.equal(metricValue({revenue:null,cost:8,gross_profit:null},'gross_profit'),-8);
  const acc=cumulativeProfit([{month:'2026-01',revenue:null,cost:10},{month:'2026-02',revenue:30,cost:5},{month:'2026-03',revenue:9,cost:1}],'2026-02-28');
  assert.deepEqual(acc.map(row=>row.cumulative),[-10,15,null]);
});
test('ejes con valores redondos que incluyen el cero',async()=>{
  const {niceTicks,wholeMoney}=await import('../../frontend/static/scripts/pages/account/sections/history_model.js');
  assert.deepEqual(niceTicks(0,3606.32),[0,1000,2000,3000,4000]);
  assert.deepEqual(niceTicks(-20457.47,0),[-25000,-20000,-15000,-10000,-5000,0]);
  assert.equal(wholeMoney(-18644.4),'-$18,644');
});
test('horas 00 como porcentaje del revenue sin dividir entre cero',async()=>{
  const {metricValue}=await import('../../frontend/static/scripts/pages/account/sections/history_model.js');
  assert.equal(metricValue({revenue:200,zero_applied:39},'zero_applied_pct'),19.5);
  assert.equal(metricValue({revenue:200,zero_investment:30,zero_unclassified:8},'zero_operativa_pct'),19);
  assert.equal(metricValue({revenue:null,zero_applied:39},'zero_applied_pct'),null);
});
test('el desglose de costos agrupa por persona o registro y separa horas 00',async()=>{
  const {costBreakdown}=await import('../../frontend/static/scripts/pages/account/sections/history_model.js');
  const trace=[
    {month:'2026-02',project:'FCM.001',person:'Dante',band:'B2',rate:13.27,rate_source:'CrossMargen',band_month:'febrero',hours:2.75,amount:36.4934,tags:['DAILY']},
    {month:'2026-02',project:'FCM.001',person:'Dante',band:'B2',rate:13.27,rate_source:'CrossMargen',band_month:'febrero',hours:10.75,amount:142.6363,tags:[]},
    {month:'2026-02',project:'FCM.000',person:'Dante',band:'B2',rate:13.27,hours:1,amount:13.27,tags:[]},
    {month:'2026-03',project:'FCM.001',person:'Dante',band:'B2',rate:13.27,hours:1,amount:13.27,tags:[]},
  ];
  const person=costBreakdown(trace,'2026-02','payroll','person');
  assert.equal(person.length,1);
  assert.equal(Math.round(person[0].amount*100)/100,179.13);
  assert.equal(person[0].hours,13.5);
  assert.equal(costBreakdown(trace,'2026-02','payroll','record').length,1);
  assert.deepEqual(costBreakdown(trace,'2026-02','zero','person').map(row=>row.amount),[13.27]);
});
