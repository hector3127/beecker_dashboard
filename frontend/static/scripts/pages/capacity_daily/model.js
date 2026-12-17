// @ts-check
// Capacidad instalada del equipo: calculos y filtros sin DOM.
// Fuente: plantilla del periodo + Clockify del mes (ver apps/capacidad/services/team_capacity.py).
import { matchesColumn } from '../eva3/column_menu_model.js';

export const MATRIX_COLUMNS = [
  ['nombre', 'Recurso'], ['rol', 'Rol'], ['banda', 'Banda'], ['dm', 'Delivery Manager'],
  ['idProyecto', 'ID Proyecto'], ['proyecto', 'Proyecto'], ['inicio', 'Inicio', 'date'],
  ['fin', 'Fin', 'date'], ['concepto', 'Concepto'], ['facturable', 'Facturable'],
  ['cargabilidad', 'Cargabilidad'], ['capacidad', 'Capacidad disponible'],
];

/** Valores del menú iguales a los mostrados en la matriz. @param {any} row @param {string} key */
export function columnEntry(row, key) {
  let raw = String(row[key] ?? '');
  if (['facturable', 'cargabilidad', 'capacidad'].includes(key) && !row.concepto) raw = '';
  const dateColumn = ['inicio', 'fin'].includes(key);
  return {raw: dateColumn && raw ? fullDate(raw) : raw, value: raw || null,
    color: {key: 'none', label: 'Sin color'}};
}

/** @param {any} value */
export const norm = (value) =>
  String(value || '')
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, ' ')
    .trim();

/** @param {any} value */
export const fmt = (value) =>
  Number(value || 0).toLocaleString('es-MX', { maximumFractionDigits: 0 });

/** @param {string} value ISO AAAA-MM-DD @returns {string} DD/MM */
export const date = (value) => (value ? `${value.slice(8, 10)}/${value.slice(5, 7)}` : '—');

/** @param {string} value ISO AAAA-MM-DD @returns {string} DD/MM/AAAA */
export const fullDate = (value) =>
  /^\d{4}-\d{2}-\d{2}$/.test(value || '') ? `${value.slice(8, 10)}/${value.slice(5, 7)}/${value.slice(0, 4)}` : '—';

/** @param {string} iso */
export const isWeekend = (iso) => {
  const day = new Date(iso + 'T00:00:00Z').getUTCDay();
  return day === 0 || day === 6;
};

/**
 * Indicadores del mes completo; la jornada se puede cambiar sin volver a leer.
 * @param {any} data respuesta de la API @param {number} workday
 */
export function indicators(data, workday) {
  const people = data.personas || [];
  const jornada = data.jornada || 8;
  const perPerson = p => (p.capacidadHoras ?? data.diasHabiles * jornada) * workday / jornada;
  const base = data.roc ? data.rocSummary.capacity : people.reduce((sum, person) => sum + perPerson(person), 0);
  const registered = people.reduce((/** @type {number} */ n, /** @type {any} */ p) => n + p.total, 0);
  return {
    people: data.roc ? data.rocSummary.resources : people.length,
    withHours: people.filter((/** @type {any} */ p) => p.total > 0).length,
    over: people.filter((/** @type {any} */ p) => p.total > perPerson(p)).length,
    base,
    registered,
    billable: people.reduce((/** @type {number} */ n, /** @type {any} */ p) => n + p.facturables, 0),
    balance: base - registered,
    utilization: base ? (registered / base) * 100 : null,
  };
}

/** @param {any} item @param {any} st */
const matches = (item, st) =>
  (!st.person || item.nombre === st.person) &&
  (!st.rol || item.rol === st.rol) &&
  (!st.banda || item.banda === st.banda) &&
  (!st.q ||
    norm([item.nombre, item.idProyecto, item.proyecto, item.dm, item.clockifyId].join(' ')).includes(
      norm(st.q),
    ));

/** Filas de la matriz que pasan los filtros. @param {any} data @param {any} st */
export function selectedRows(data, st) {
  const rows = (data.filas || []).filter(r => matches(r, st)
    && (data.roc || !st.category || (r.categoriaHoras === st.category && Number(r.total) > 0))
    && [...(st.columnFilters || [])].every(([key, filter]) => {
      const entry = columnEntry(r, key);
      return matchesColumn(entry.raw, entry.value, 'none', filter);
    }));
  if (st.columnSort) {
    const {key, direction} = st.columnSort;
    rows.sort((a, b) => {
      const av = columnEntry(a, key).value, bv = columnEntry(b, key).value;
      if (av === null || bv === null) return av === bv ? 0 : av === null ? 1 : -1;
      return av.localeCompare(bv, 'es', {numeric: true}) * direction;
    });
  }
  return rows;
}

/** Personas que pasan los filtros. @param {any} data @param {any} st */
export const selectedPeople = (data, st) => {
  const names = st.category || st.columnFilters?.size ? new Set(selectedRows(data, st).map(r => r.nombre)) : null;
  return (data.personas || []).filter(p => matches(p, st) && (!names || names.has(p.nombre)));
};

/** Detalle acotado sin alterar los indicadores del equipo. @param {any} data @param {any} st */
export function scopedData(data, st) {
  if (!st.category && !st.columnFilters?.size) return data;
  const rows = selectedRows(data, st);
  const totals = new Map();
  for (const row of rows) {
    const person = totals.get(row.nombre) || {total: 0, facturables: 0, noFacturables: 0};
    for (const key of ['total', 'facturables', 'noFacturables']) person[key] += Number(row[key] || 0);
    totals.set(row.nombre, person);
  }
  return {...data, filas: rows, personas: data.personas.filter(p => totals.has(p.nombre)).map(p => ({...p, ...totals.get(p.nombre)}))};
}

/** Valores distintos de un campo, para llenar los filtros. @param {any} data @param {'rol'|'banda'} field */
export const options = (data, field) =>
  [...new Set((data.personas || []).map((/** @type {any} */ p) => p[field]).filter(Boolean))].sort();

/** Todas las filas de una persona, sin filtros. @param {any} data @param {string} name */
export function resourceDetail(data, name) {
  const rows = (data.filas || []).filter((/** @type {any} */ r) => r.nombre === name);
  return { days: data.dias || [], rows, person: (data.personas || []).find((/** @type {any} */ p) => p.nombre === name) };
}

/** @param {any} value */
const cell = (value) => '"' + String(value == null ? '' : value).replace(/"/g, '""') + '"';

/** CSV de las filas visibles; protege contra formulas de hoja de calculo. @param {any} data @param {any[]} rows */
export function csv(data, rows) {
  const head = [
    'Recurso', 'Rol', 'Banda', 'Delivery Manager', 'ID Proyecto', 'Proyecto',
    ...(data.roc ? ['Actividad ROC'] : []), 'Inicio', 'Fin',
    'Concepto', 'Facturable', 'Cargabilidad', 'Capacidad disponible',
    'Total mes',
    ...(data.dias || []),
  ];
  const safe = (/** @type {any} */ v) => (typeof v === 'string' && /^[=+\-@]/.test(v) ? "'" + v : v);
  const records = rows.map((r) => [
    r.nombre, r.rol, r.banda, r.dm || '-', r.idProyecto, r.proyecto,
    ...(data.roc ? [r.categoria] : []), r.inicio, r.fin,
    r.concepto, r.facturable, r.cargabilidad, r.capacidad,
    r.total,
    ...(data.dias || []).map((/** @type {string} */ d) => r.daily[d] || ''),
  ].map(safe));
  return '﻿' + [head, ...records].map((row) => row.map(cell).join(',')).join('\r\n');
}
