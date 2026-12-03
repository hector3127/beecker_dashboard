// @ts-check
// Formato de numeros, fechas y texto para mostrar. Los datos llegan crudos de
// la API (numeros y fechas ISO); aqui se decide como se ven.

/** @type {Map<number, Intl.NumberFormat>} */
const FORMATS = new Map();

/** Abreviaturas de presentación; conserva las claves originales de los datos.
 * @param {unknown} value
 */
export function formatRole(value) {
  const text = String(value ?? '').trim();
  const key = text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[\s_-]+/g, '');
  const labels = new Map([
    ['dev','DEV'], ['developer','DEV'], ['desarrollador','DEV'],
    ['arq','ARQ'], ['arquitecto','ARQ'], ['architect','ARQ'],
    ['qa','QA'], ['tester','QA'], ['testing','QA'],
    ['ba','BA'], ['businessanalyst','BA'], ['analistadenegocio','BA'],
    ['sm','SM'], ['scrummaster','SM'], ['roc','ROC'],
    ['dm','DM'], ['deliverymanager','DM'],
  ]);
  return labels.get(key) || text || '—';
}

const wholeNumberView = () => typeof location !== 'undefined'
  && /^\/(?:operativa(?:\/|$)|proyectos\/|capacidad-instalada(?:\/|$))/.test(location.pathname);

/**
 * 1284.5 -> "1,284.5"; 12 -> "12". Agrupa miles y recorta decimales.
 * @param {number} value
 * @param {number} [maxDecimals]
 */
export function formatNumber(value, maxDecimals = 2) {
  if (wholeNumberView()) maxDecimals = 0;
  let format = FORMATS.get(maxDecimals);
  if (!format) {
    format = new Intl.NumberFormat('es-MX', { maximumFractionDigits: maxDecimals });
    FORMATS.set(maxDecimals, format);
  }
  return format.format(value);
}

/** "2026-10-20" -> "20/10/2026". @param {string | null | undefined} iso */
export function formatDate(iso) {
  const found = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || '');
  return found ? `${found[3]}/${found[2]}/${found[1]}` : '';
}

/**
 * "2026-10-22T09:35:12-06:00" -> "22/10/2026 09:35". Se lee la hora tal como
 * viene escrita (la del servidor), sin convertirla a la zona del navegador.
 * @param {string | null | undefined} iso
 * @param {string} [separator] Entre la fecha y la hora.
 */
export function formatDateTime(iso, separator = ' ') {
  const found = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(iso || '');
  return found ? `${found[3]}/${found[2]}/${found[1]}${separator}${found[4]}:${found[5]}` : '';
}

/** Minusculas y sin acentos, para buscar sin importar como se escribio. @param {string} text */
export const plain = (text) => text.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();

const PENDING = 'Pendiente';

/**
 * Importe en miles sin simbolo: 1e6 -> "1,000 k", 500000 -> "500 k".
 * Redondea la presentación sin alterar el valor; un dato faltante es "Pendiente", nunca cero.
 * @param {number | string | null | undefined} value
 */
export function formatCompact(value) {
  // Decimal amounts are serialized as strings by the finance API.
  if (typeof value === 'string') {
    const decimal = value.trim();
    if (!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(decimal)) return PENDING;
    value = Number(decimal);
  }
  if (typeof value !== 'number' || !Number.isFinite(value)) return PENDING;
  const unit = Math.abs(value) >= 1000 ? 1000 : 1;
  const rounded = Math.sign(value) * Math.floor(Math.abs(value / unit) + 0.5);
  return rounded.toLocaleString('en-US', {maximumFractionDigits:0}) + (unit === 1000 ? ' k' : '');
}

/**
 * Dolares en miles: 1e6 -> "$1,000 k"; negativos "-$1,000 k"; faltante "Pendiente".
 * @param {number | string | null | undefined} value
 */
export function formatMoney(value) {
  const text = formatCompact(value);
  if (text === PENDING) return text;
  return text.startsWith('-') ? `-$${text.slice(1)}` : `$${text}`;
}

/**
 * Porcentaje con decimales fijos; "Pendiente" si falta.
 * @param {number | null | undefined} value
 * @param {string} [unit] "%" o " pp".
 * @param {number} [digits]
 */
export function formatPercent(value, unit = '%', digits = 0) {
  if (value === null || value === undefined || !Number.isFinite(value)) return PENDING;
  return `${value.toFixed(wholeNumberView() ? 0 : digits)}${unit}`;
}
