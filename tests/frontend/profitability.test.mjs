import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
const source = await readFile(new URL('../../frontend/static/scripts/pages/profitability/model.js', import.meta.url), 'utf8');
const { numeric, percent, periodParams, mergeAccounts, projectFigures, historyRange, accountProjects, visibleAccounts } = await import(`data:text/javascript;base64,${Buffer.from(source).toString('base64')}`);
test('unknown financial values stay unknown while explicit zero is preserved', () => {
  for (const value of [null, undefined, '', ' ', false, NaN, Infinity]) assert.equal(numeric(value), null);
  assert.equal(numeric(0), 0);
  assert.equal(percent(null), 'Pendiente');
  assert.equal(percent(54.6), '55%');
});
test('monthly annual and accumulated ranges preserve the selected cut', () => {
  assert.deepEqual(periodParams('monthly', '2026', '11', '2026-12-02'), {periodo:'mes',anio:'2026',mes:'11'});
  assert.equal(periodParams('ytd', '2026', '11', '2026-12-02').hasta, '2026-12-02');
  assert.equal(periodParams('ytd', '2027', '1', '2026-12-02'), null);
});
test('sold margin uses source account value rather than averaging projects', () => {
  const [row] = mergeAccounts([{name:'Nestlé', margin:60}], [{account:'Nestle',sold_margin:44.7,sold_partial:true}]);
  assert.equal(row.sold_margin, 44.7);
  assert.equal(row.sold_partial, true);
});
test('unvalued partial projects cannot appear as zero cost and full margin', () => {
  assert.equal(projectFigures({cost:0,complete:false,margin:100}).margin,null);
  assert.equal(projectFigures({cost:0,complete:true,margin:100}).cost,0);
});

test('new profitability starts in 2026 and preserves later coverage', () => {
  assert.deepEqual(historyRange('2026-12-07', '2024-08-01'), { periodo: 'rango', desde: '2026-01-01', hasta: '2026-12-31' });
  assert.equal(historyRange('2026-12-07', '2020-01-01').desde, '2026-01-01');
  assert.equal(historyRange('2027-12-07', '2027-04-01').desde, '2027-04-01');
  assert.equal(periodParams('annual', '2025', '1', '2026-12-07'), null);
  assert.equal(historyRange('2026-12-07', null), null);
});

test('2026 catalog adds operational projects with unknown amounts and excludes old financial-only rows', () => {
  const rows = accountProjects([{id:'OLD',revenue:99},{id:'NEW',revenue:100,cost:40,complete:true}], {projects:[{id:'NEW',state:'eligible'},{id:'OPS',state:'eligible'}],pending_projects:[{id:'UNKNOWN',state:'pending'}]});
  assert.deepEqual(rows.map(r=>r.id), ['NEW','OPS','UNKNOWN']);
  assert.equal(rows[0].revenue,100);
  assert.equal(rows[1].revenue,undefined);
  assert.equal(rows[2].scope_state,'pending');
});

test('catalog account filtering preserves figures, regional groups and aliases without duplicating new accounts', () => {
  const catalog={available:true,accounts:[{name:'Acme',aliases:['Acme alias'],active:true,projects:[{id:'NEW'}]},{name:'New account',active:true,projects:[{id:'OPS'}]}]};
  const rows=visibleAccounts([{is_group:true,name:'Group',rows:[{name:'Acme alias',revenue:100,cost:40},{name:'Old account',revenue:1}]}],catalog);
  assert.equal(rows[0].rows.length,1);
  assert.equal(rows[0].rows[0].revenue,100);
  assert.equal(rows[1].name,'New account');
  assert.equal(rows[1].revenue,undefined);
  assert.equal(rows.length,2);
});
