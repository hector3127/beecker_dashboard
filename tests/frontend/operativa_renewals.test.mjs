import test from 'node:test';
import assert from 'node:assert/strict';
import { renewalView, formatPortfolioHours } from '../../frontend/static/scripts/pages/operativa/sections/renewals_model.js';
test('renewals share the filtered active population, include expired and exclude missing dates',()=>{
 const rows=[
 {id:'A',service:'AER',status:'Activo',renewal_days:30,budget:100,burn:50,fte:2},
 {id:'B',service:'T&M',status:'Activo',renewal_days:-1,budget:900,burn:720,fte:1.5},
 {id:'C',service:'AER',status:'En Pausa',renewal_days:2,budget:999,burn:999},
 {id:'D',service:'AER',status:'Activo',renewal_days:null,budget:0,burn:0,fte:0}];
 const value=renewalView({filters:{service:'AER'},project_details:rows});
 assert.deepEqual(value.renewals.map(p=>p.id),['B','A']);
 assert.equal(value.budget,1000);assert.equal(value.burn,770);
 assert.equal(value.advance,77);assert.equal(value.etc,230);assert.equal(value.fte,3.5);
 assert.equal(renewalView({filters:{service:'IXB'},project_details:[]}).renewable,false);
 assert.equal(renewalView({filters:{service:'AER'},project_details:[{service:'AER'}]}).fte,null);
});

test('portfolio hours use decimal comma and two places without changing source values',()=>{
 assert.equal(formatPortfolioHours(34643.9),'34,64 h');
 assert.equal(formatPortfolioHours(52892),'52,89 h');
 assert.equal(formatPortfolioHours(18248.1),'18,24 h');
 assert.equal(formatPortfolioHours(2389.5),'2,38 h');
 assert.equal(formatPortfolioHours(127.8),'127,80 h');
 assert.equal(formatPortfolioHours(0),'0,00 h');
 assert.equal(formatPortfolioHours(-18248.1),'-18,24 h');
 assert.equal(formatPortfolioHours(null),'—');
});
