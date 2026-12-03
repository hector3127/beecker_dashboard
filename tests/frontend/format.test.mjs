import { test } from 'node:test';
import assert from 'node:assert/strict';

import { formatDate, formatDateTime, formatNumber, formatRole, plain } from '../../frontend/static/scripts/lib/format.js';

test('roles share uppercase abbreviations without replacing unknown source labels', () => {
  for (const [value, label] of [['Dev','DEV'],['Developer','DEV'],['Arq','ARQ'],['Scrum Master','SM'],['Business Analyst','BA'],['Tester','QA'],['ROC','ROC'],['Otro rol','Otro rol'],[null,'—']]) {
    assert.equal(formatRole(value),label);
  }
});

test('operativa and project views round displayed numbers without changing values', async () => {
  const {formatPercent,formatMoney} = await import('../../frontend/static/scripts/lib/format.js');
  const old = Object.getOwnPropertyDescriptor(globalThis,'location');
  try {
    for(const pathname of ['/operativa/','/operativa/facturabilidad/','/proyectos/AMK.004_CR/','/capacidad-instalada/']) {
      Object.defineProperty(globalThis,'location',{value:{pathname},configurable:true});
      assert.equal(formatNumber(4920.75,2),'4,921');
      assert.equal(formatNumber(-31.75,2),'-32');
      assert.equal(formatPercent(87.65),'88%');
      assert.equal(formatMoney(12345.67),'$12 k');
      assert.equal(formatDate('2026-11-27'),'27/11/2026');
    }
    Object.defineProperty(globalThis,'location',{value:{pathname:'/ejecutiva/margenes/'},configurable:true});
    assert.equal(formatNumber(4920.75,2),'4,920.75');
  } finally {
    if(old) Object.defineProperty(globalThis,'location',old);
    else delete globalThis.location;
  }
});

test('numbers show up to two decimals and group thousands like the old pages', () => {
  assert.equal(formatNumber(12), '12');
  assert.equal(formatNumber(12.5), '12.5');
  assert.equal(formatNumber(1284.5), '1,284.5');
  assert.equal(formatNumber(1234567.891), '1,234,567.89');
  assert.equal(formatNumber(0), '0');
  assert.equal(formatNumber(-12), '-12');
});

test('dates become dd/mm/yyyy and anything else is empty', () => {
  assert.equal(formatDate('2026-10-20'), '20/10/2026');
  assert.equal(formatDate('2026-10-20T13:00:00'), '20/10/2026');
  for (const bad of [null, undefined, '', 'mañana', '20/10/2026']) assert.equal(formatDate(bad), '');
});

test('date and time keep the server wall clock, whatever the browser timezone', () => {
  const before = process.env.TZ;
  for (const zone of ['UTC', 'Asia/Tokyo']) {
    process.env.TZ = zone;
    assert.equal(formatDateTime('2026-10-22T09:35:12.123456-06:00'), '22/10/2026 09:35');
  }
  process.env.TZ = before;
  assert.equal(formatDateTime('2026-10-22'), '');
  assert.equal(formatDateTime(null), '');
});

test('search text ignores accents and case', () => {
  assert.equal(plain('Nestlé ÁÉÍÓÚ ñ'), 'nestle aeiou n');
  assert.ok(plain('Conciliación Mensual').includes(plain('CONCILIACION')));
});

test('money is in whole thousands, rounded and never zero when it is missing', async () => {
  const { formatMoney } = await import('../../frontend/static/scripts/lib/format.js');
  assert.equal(formatMoney(0), '$0');
  assert.equal(formatMoney(999), '$999');
  assert.equal(formatMoney(1500), '$2 k');
  assert.equal(formatMoney(2_599_999), '$2,600 k');
  assert.equal(formatMoney(1.2e9), '$1,200,000 k');
  assert.equal(formatMoney(-1500), '-$2 k');
  for (const missing of [null, undefined, Number.NaN]) assert.equal(formatMoney(missing), 'Pendiente');
});

test('percentages show whole numbers and a missing value stays pending', async () => {
  const { formatPercent } = await import('../../frontend/static/scripts/lib/format.js');
  assert.equal(formatPercent(40), '40%');
  assert.equal(formatPercent(-5, ' pp'), '-5 pp');
  assert.equal(formatPercent(null), 'Pendiente');
});

test('the compact figure has no currency symbol and shares the rules of money', async () => {
  const { formatCompact } = await import('../../frontend/static/scripts/lib/format.js');
  assert.equal(formatCompact(1_897_644.14), '1,898 k');
  assert.equal(formatCompact(-1500), '-2 k');
  assert.equal(formatCompact(null), 'Pendiente');
});


test('finance decimal strings display their amount instead of pending', async () => {
  const { formatCompact, formatMoney } = await import('../../frontend/static/scripts/lib/format.js');
  assert.equal(formatCompact('2006482.71'), '2,006 k');
  assert.equal(formatCompact('0.00'), '0');
  assert.equal(formatCompact('-1500.00'), '-2 k');
  assert.equal(formatMoney('2006482.71'), '$2,006 k');
  assert.equal(formatCompact(' 425500.12 '), '426 k');
  for (const missing of ['', ' ', 'NaN', 'Infinity', '0x10', 'USD 100', null, undefined, false]) {
    assert.equal(formatCompact(missing), 'Pendiente');
  }
});

test('Flor format uses whole thousands at half a million and above', async () => {
  const {formatMoney} = await import('../../frontend/static/scripts/lib/format.js');
  for(const [amount,label] of [[500000,'$500 k'],[1000000,'$1,000 k'],[1500000,'$1,500 k'],[999.7,'$1,000'],[-500000,'-$500 k']])assert.equal(formatMoney(amount),label);
});
