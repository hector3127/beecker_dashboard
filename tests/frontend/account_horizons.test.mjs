import test from 'node:test';
import assert from 'node:assert/strict';
import {financialHorizons,investmentScope} from '../../frontend/static/scripts/pages/account/sections/history_model.js';

test('LTM y NTM incluyen el mes de corte; Forward no duplica ese mes',()=>{
  const months=Array.from({length:24},(_,index)=>({month:`${2026+Math.floor(index/12)}-${String(index%12+1).padStart(2,'0')}`,revenue:100,cost:40,payroll:30,zero_cost:10,partial:false}));
  const data=investmentScope({cutoff:'2026-11-21',period:{start:'2026-01-01',end:'2027-12-31'},months,projects:[]});
  const [ltm,ntm,forward]=financialHorizons(data);
  assert.equal(ltm.start,'2025-12');
  assert.equal(ltm.end,'2026-11');
  assert.deepEqual(ltm.missing,['2025-12']);
  assert.equal(ltm.revenue,1100);
  assert.equal(ltm.partial,true);
  assert.equal(ntm.start,'2026-11');
  assert.equal(ntm.end,'2027-10');
  assert.equal(ntm.revenue,1200);
  assert.equal(ntm.partial,false);
  assert.equal(ntm.margin,60);
  assert.equal(forward.revenue,2400);
  assert.equal(forward.partial,true); // No se afirma disponer de todo el futuro.
  assert.equal(forward.end,null);
  const excluded=financialHorizons(investmentScope({...data,months},false));
  assert.equal(excluded[1].zero_applied,0);
  assert.equal(excluded[1].cost,360);
  assert.equal(excluded[1].margin,70);
});

test('sin meses no inventa importes y con filtro de días declara cobertura parcial',()=>{
  const empty=financialHorizons({cutoff:'2026-11-21',months:[]});
  assert.ok(empty.every(row=>row.revenue===null&&row.gross_profit===null&&row.partial));
  const months=Array.from({length:12},(_,index)=>({month:`2026-${String(index+1).padStart(2,'0')}`,revenue:0,cost:10,partial:false}));
  const [ltm]=financialHorizons({cutoff:'2026-12-21',period:{start:'2026-01-02',end:'2026-12-31'},months});
  assert.equal(ltm.partial,true);
  assert.equal(ltm.gross_profit,-120);
  assert.equal(ltm.margin,null);
});
