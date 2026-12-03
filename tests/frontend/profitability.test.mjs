import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
const source = await readFile(new URL('../../frontend/static/scripts/pages/profitability/model.js', import.meta.url), 'utf8');
const { numeric, percent, periodParams, lifecycleBounds, mergeAccounts, projectFigures } = await import(`data:text/javascript;base64,${Buffer.from(source).toString('base64')}`);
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
test('lifecycle does not substitute annual dates or ignore missing projects', () => {
  assert.equal(lifecycleBounds([], '2026-12-02'), null);
  assert.equal(lifecycleBounds([{start:'2026-01-01',end:'2026-04-01'},{}]), null);
  assert.deepEqual(lifecycleBounds([{start:'2025-01-01',end:'2026-04-01'},{start:'2026-01-01',end:'2027-02-01'}]), {periodo:'rango',desde:'2025-01-01',hasta:'2027-02-01'});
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
