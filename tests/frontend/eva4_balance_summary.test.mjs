import test from 'node:test';
import assert from 'node:assert/strict';
import { processBalanceSummary } from '../../frontend/static/scripts/pages/eva4/summary_model.js';

test('counts the existing negative balance criterion and preserves missing processes', () => {
  assert.deepEqual(processBalanceSummary({available:true,summary:{active:4},processes:[
    {hours_balance:-1}, {hours_balance:0}, {hours_balance:2}, {hours_balance:null},
  ]}), {exceeded:1,pending:1});
});
test('missing and invalid balances never become a healthy zero', () => {
  for (const value of [null, undefined, '', '#REF!']) {
    assert.deepEqual(processBalanceSummary({available:true,summary:{active:1},processes:[{hours_balance:value}]}),
      {exceeded:null,pending:1});
  }
});
test('no active processes is a real zero and an unavailable source stays pending', () => {
  assert.deepEqual(processBalanceSummary({available:true,summary:{active:0},processes:[]}),{exceeded:0,pending:0});
  assert.deepEqual(processBalanceSummary({available:false,summary:{active:0},processes:[]}),{exceeded:null,pending:null});
});
