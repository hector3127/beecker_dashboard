import test from "node:test";
import assert from "node:assert/strict";
import {financialBudgetModel as model} from "../../frontend/static/scripts/pages/project_detail/sections/project_financial_budget_model.js";

const budget = amount => ({budget:{amount,currency:"USD"}});
const cost = (amount, complete=true) => ({ok:true,cost:amount,currency:"USD",complete});

test("budget and cost keep cents until final presentation", ()=>{
  const value = model(budget("1000.25"), cost(1200.75));
  assert.equal(value.balance, -200.5);
  assert.equal(value.exceeded, true);
  assert.ok(Math.abs(value.deviation - 20.04498875) < 0.0001);
});
test("missing or partial cost cannot produce a false available balance", ()=>{
  assert.equal(model(budget(1000), cost(80,false)).balance, null);
  assert.equal(model(budget(1000), cost(null,false)).balance, null);
  assert.equal(model(budget(1000), null).balance, null);
  assert.equal(model({budget:null}, cost(80)).balance, null);
});
test("explicit zero budget has a known balance without division by zero", ()=>{
  assert.equal(model(budget(0), cost(20)).balance, -20);
  assert.equal(model(budget(0), cost(20)).deviation, null);
});
test("matching currencies and success are required", ()=>{
  assert.equal(model(budget(1000), {...cost(80),currency:"MXN"}).balance, null);
  assert.equal(model(budget(1000), {...cost(80),ok:false}).balance, null);
});
