import { capacityState } from './capacity_state.js?v=20261123-review';
// @ts-check
// Operativa: pinta el ultimo corte y despues refresca por bloques, como la
// pantalla anterior: primero proyectos y estados; luego, en paralelo, EVA-04,
// inversion, capacidad y consumo (salud). La facturabilidad va aparte.
import { apiGet } from '#app/data/api-client.js';
import { readParams, writeParams } from '#app/data/url-state.js';
import { el } from '#app/lib/dom.js';
import { formatDateTime } from '#app/lib/format.js';
import { slugify } from '#app/lib/slug.js';
import { renderBilling } from './sections/billing.js?v=20261127-loading';
import { renderCapacity } from './sections/capacity.js?v=20261215-planilla-capacity';
import { renderEva } from './sections/eva.js?v=20261124-hover';
import { renderHealth } from './sections/health.js?v=20261123-review';
import { renderManagers } from './sections/managers.js?v=20261123-review';
import { renderMetrics } from './sections/metrics.js?v=20261123-review';
import { renderRocCapacity } from './sections/roc_capacity_view.js?v=20261127-roc-cqt';
import { renderRoc } from './sections/roc.js?v=20261127-roc-clean';
import { loadingSection } from './sections/loading.js?v=20261127-sections';

/** @param {string} id */
const byId = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
const root = byId('ops-dashboard');
const urls = {
  account: /** @type {string} */ (root.dataset.accountUrl),
  managerUrl: /** @type {string} */ (root.dataset.managerUrl),
  eva1: /** @type {string} */ (root.dataset.eva1Url),
  eva3: /** @type {string} */ (root.dataset.eva3Url),
  eva4: /** @type {string} */ (root.dataset.eva4Url),
};
const regions = {
  alerts: byId('ops-alerts'),
  cut: byId('portal-freshness-text'),
  status: byId('ops-refresh-status'),
  metrics: byId('ops-metrics'),
  health: byId('ops-health'),
  managers: byId('ops-managers'),
  eva: byId('ops-eva-cards'),
  billing: byId('facturability-summary'),
  capacity: byId('ops-capacity'),
  service: /** @type {HTMLSelectElement} */ (byId('ops-service')),
  client: /** @type {HTMLSelectElement} */ (byId('ops-client')),
};

const initialRegions = [
  [regions.metrics, 'Cargando resumen…'],
  [regions.health, 'Cargando portafolio…'],
  [regions.managers, 'Cargando delivery managers…'],
  [regions.eva, 'Cargando EVA…'],
  [regions.billing, 'Cargando facturabilidad…'],
  [regions.capacity, 'Cargando capacidad…'],
  [byId('ops-capacity-details'), 'Cargando horas…'],
];

function showInitialLoading() {
  for (const [region, label] of initialRegions) {
    const heading = region.querySelector('.ops-head');
    region.setAttribute('aria-busy', 'true');
    region.replaceChildren(...(heading ? [heading] : []), loadingSection(label));
  }
}

function finishInitialLoading(failed = false) {
  for (const [region] of initialRegions) {
    region.setAttribute('aria-busy', 'false');
    for (const placeholder of region.querySelectorAll('.ops-section-loading')) {
      if (failed) {
        placeholder.replaceWith(el('p', {class: 'ops-muted', text: 'No se pudo cargar esta sección.'}));
      } else placeholder.remove();
    }
  }
}

/** Ultimo corte combinado de la API; null mientras llega el primero. @type {any} */
let view = null;
const capacityMonth = /** @type {HTMLInputElement} */ (byId('ops-capacity-select'));
const monthlyCapacity = new Map();
let capacityRequest = 0;
let capacitySelection = readParams().get('mes_capacidad') || '';

async function loadCapacityMonth() {
  const month = capacityMonth.value;
  if (!month || !view || view.restricted) return;
  capacitySelection = month;
  capacityMonth.value = month;
  writeParams({ mes_capacidad: month }, { push: false });
  const mine = ++capacityRequest;
  const roc = view.filters.service === 'ROC';
  const key = (roc ? 'ROC:' : 'team:') + month;
  const render = roc ? renderRocCapacity : renderCapacity;
  render(regions.capacity, monthlyCapacity.get(key) || {month, loading:true});
  try {
    const answer = await get('screens/operativa/datos/', {bloque:'capacidad',mes:month,...(roc ? {equipo:'ROC'} : {})}, false);
    monthlyCapacity.set(key, roc ? answer.data.roc_capacity : answer.data.capacity);
    if (mine === capacityRequest) renderAll();
  } catch (error) {
    if (mine === capacityRequest && roc === (view.filters.service === 'ROC')) render(regions.capacity, {
      month, error: error instanceof Error ? error.message : 'No se pudo cargar la capacidad.'
    });
  }
}
capacityMonth.addEventListener('change', loadCapacityMonth);

let billing = { restricted: false, data: null, failed: false };
let run = 0; // cada carga nueva invalida las respuestas de la anterior
let refreshing = false;
/** @type {Set<AbortController>} */
const controllers = new Set();

const filters = () => ({
  servicio: readParams().get('servicio') || '',
  cuenta: readParams().get('cuenta') || '',
});

function abortAll() {
  controllers.forEach((controller) => controller.abort());
  controllers.clear();
}

/**
 * @param {string} path
 * @param {Record<string, unknown>} params
 * @param {boolean} [filtered] false cuando la cifra no depende de Servicio ni Cuenta.
 */
async function get(path, params, filtered = true) {
  const controller = new AbortController();
  controllers.add(controller);
  try {
    return await apiGet(path, { ...(filtered ? filters() : {}), ...params }, { signal: controller.signal, timeout: 120000 });
  } finally {
    controllers.delete(controller);
  }
}

/** @param {string} text */
const status = (text) => {
  regions.status.textContent = text;
};

// ---------- Pintar ----------

function renderAlerts() {
  const messages = [];
  if (view.source_errors.length) {
    const lead = view.stale ? 'No se pudo renovar el corte guardado.' : 'Información parcial del portafolio.';
    messages.push(el('div', { class: 'ops-warning', role: 'status', text: `${lead} ${view.source_errors.join(' ')}` }));
  }
  if (view.error) {
    messages.push(el('div', { class: 'err', text: `No se pudo leer Google Sheets: ${view.error} Las cifras reales aparecerán cuando la conexión responda.` }));
  }
  regions.alerts.replaceChildren(...messages);
}

/** @param {HTMLSelectElement} select @param {string[]} options @param {string} selected @param {string} all */
function fillSelect(select, options, selected, all) {
  if (!select) return;
  const names = selected && !options.includes(selected) ? [selected, ...options] : options;
  select.replaceChildren(
    el('option', { value: '', text: all }),
    ...names.map((name) => el('option', { value: name, text: name })),
  );
  select.value = selected;
}

function renderFilters() {
  const { service, client } = view.filters;
  fillSelect(regions.service, [...new Set([...view.options.services, 'ROC'])], service, 'Todos los servicios');
  fillSelect(regions.client, view.options.clients, client, 'Todas las cuentas');
  renderSinglePickers();
}

const singlePickers = [regions.service, regions.client].filter(Boolean).map(select => {
  const label = select.parentElement;
  const panel = el('div', {class: 'ops-project-panel ops-single-options'});
  const value = el('span', {class: 'ops-single-value'});
  const picker = el('details', {class: 'ops-project-picker'},
    el('summary', {}, label.querySelector('svg').cloneNode(true),
      el('span', {class: 'ops-project-label', text: label.querySelector('span').textContent}), value),
    panel);
  label.hidden = true;
  label.after(picker);
  return {select, picker, panel, value};
});

const filterPickers = singlePickers.map(item => item.picker);
for (const picker of filterPickers) {
  picker.querySelector('summary').addEventListener('click', () => {
    for (const other of filterPickers) if (other !== picker) other.open = false;
  });
}
document.addEventListener('pointerdown', event => {
  for (const picker of filterPickers) if (!picker.contains(event.target)) picker.open = false;
});
document.addEventListener('keydown', event => {
  if (event.key !== 'Escape') return;
  for (const picker of filterPickers) {
    if (!picker.open) continue;
    picker.open = false;
    picker.querySelector('summary').focus();
  }
});

function renderSinglePickers() {
  for (const {select, picker, panel, value} of singlePickers) {
    value.textContent = select.selectedOptions[0]?.textContent ?? '';
    panel.replaceChildren(...Array.from(select.options, option => {
      const button = el('button', {type: 'button', text: option.textContent,
        'aria-pressed': String(option.selected)});
      button.addEventListener('click', () => {
        picker.open = false;
        picker.querySelector('summary').focus();
        if (select.value === option.value) return;
        select.value = option.value;
        select.dispatchEvent(new Event('change'));
      });
      return button;
    }));
  }
}



function renderProjectInsights() {
  const projectLink = p => el('a', {href: `/proyectos/${encodeURIComponent(p.id)}/`, text: `${p.id} · ${p.name}`});
  const projects = view.project_details ?? [];
  const investment = Object.entries(view.investment_projects ?? {})
    .filter(([, hours]) => hours.operational || hours.commercial);
  for (const [state, title, values, empty] of [
    ['at_risk', 'Proyectos en riesgo', ['En Riesgo', 'En riesgo', 'at_risk'], 'riesgo'],
    ['critical', 'Proyectos críticos', ['Crítica', 'Crítico', 'Críticos', 'critical'], 'críticos'],
  ]) {
    const rows = projects.filter(p => values.includes(p.health));
    const label = regions.health.querySelector(`.ops-health-state:has(.state-dot.${state})`);
    if (!label) continue;
    const trigger = el('button', {type: 'button', class: 'ops-risk-trigger'}, ...label.childNodes);
    label.classList.add('ops-risk-anchor');
    label.replaceChildren(trigger, el('div', {class: 'ops-risk-popup'},
      el('strong', {text: `${title} (${rows.length})`}),
      ...(rows.length ? rows.map(p => el('p', {}, projectLink(p), ' · ' + (p.reason || 'Motivo pendiente de consulta.')))
        : [el('p', {text: view.summary.health[state] ? `Detalle de proyectos en ${empty} pendiente de consulta.` : `Sin proyectos en ${empty} para estos filtros.`})])));
  }
  for (const [kind, tag] of [['operational', 'INV_OPERATIVA'], ['commercial', 'INV_COMERCIAL']]) {
    const card = byId('ops-investment-' + kind);
    if (!card) continue;
    const rows = investment.filter(([, hours]) => hours[kind] > 0)
      .sort((a, b) => b[1][kind] - a[1][kind]);
    const heading = card.querySelector('.ops-metric-head');
    const trigger = el('button', {type: 'button', class: 'ops-risk-trigger'}, ...heading.childNodes);
    heading.replaceChildren(trigger);
    card.classList.add('ops-risk-anchor');
    card.append(el('div', {class: 'ops-risk-popup ops-investment-popup'},
      el('span', {class: 'ops-investment-clock', 'aria-hidden': 'true', text: '◷'}),
      el('div', {class: 'ops-investment-content'},
        el('strong', {text: tag + ' · Horas por proyecto'}),
        el('div', {class: 'ops-investment-rows'},
          ...(view.investment.complete && rows.length
            ? rows.map(([id, hours]) => el('div', {class: 'ops-investment-row'},
              projectLink(projects.find(p => p.id === id) ?? {id, name: id}),
              el('b', {text: Math.round(hours[kind]).toLocaleString('en-US') + ' h'})))
            : [el('p', {text: view.investment.complete ? 'Sin horas con esta etiqueta para los filtros seleccionados.' : 'Detalle pendiente de consulta.'})])))));
  }
}

function renderAll() {
  finishInitialLoading();
  renderAlerts();
  renderFilters();
  regions.cut.textContent = view.loaded_at ? `Datos al ${formatDateTime(view.loaded_at, ', ')}` : 'Sin fecha de actualización';
  byId('ops-roc-summary-period').hidden = view.filters.service !== 'ROC';
  renderMetrics(regions.metrics, view);
  renderHealth(regions.health, view);
  regions.health.classList.toggle('ops-roc-report', view.filters.service === 'ROC');
  regions.health.setAttribute('aria-label', view.filters.service === 'ROC' ? 'Seguimiento ROC' : 'Avance del portafolio');
  if (view.filters.service === 'ROC') renderRoc(regions.metrics, regions.health, view);
  renderProjectInsights();
  regions.managers.hidden = view.filters.service === 'ROC';
  if (!regions.managers.hidden) renderManagers(regions.managers, view, urls);
  renderEva(regions.eva, view, urls);
  const roc = view.filters.service === 'ROC';
  const capacityTitle = byId('ops-capacity-title');
  capacityTitle.textContent = roc ? 'Capacidad ROC' : 'Capacidad del equipo';
  capacityMonth.disabled = view.restricted;
  capacityMonth.setAttribute('aria-label', roc ? 'Mes de capacidad ROC' : 'Mes de capacidad del equipo');
  const defaultMonth = roc ? view.eva?.eva4?.team_month?.month : view.capacity?.month;
  if (!capacitySelection && defaultMonth) capacityMonth.value = defaultMonth;
  else if (capacitySelection) capacityMonth.value = capacitySelection;
  const chosen = Boolean(capacitySelection);
  const capacityData = chosen
    ? monthlyCapacity.get((roc ? 'ROC:' : 'team:')+capacitySelection)
      || (roc && view.eva?.eva4?.team_month?.month === capacitySelection ? view.eva.eva4.team_month : {month:capacitySelection,loading:true})
    : roc ? view.eva?.eva4?.team_month || {loading:true} : view.capacity;
  (roc ? renderRocCapacity : renderCapacity)(regions.capacity, view.restricted ? null : capacityData);
  const detailLink = document.querySelector('.capacity-detail-link');
  if (detailLink) {
    const target = new URL(roc ? '/operativa/capacidad-roc/' : '/capacidad-instalada/', location.origin);
    if (capacityMonth.value) target.searchParams.set('mes',capacityMonth.value);
    detailLink.href = target.toString();
    detailLink.textContent = roc ? 'Ver capacidad ROC →' : 'Ver capacidad instalada →';
  }
  const rocBilling = view.filters.service === 'ROC';
  byId('ops-support-title').textContent = rocBilling ? 'Facturabilidad ROC' : 'Facturabilidad';
  document.querySelectorAll('.ops-billing-section .ops-links a').forEach((link, index) => {
    const url = new URL(link.href);
    if (rocBilling) {url.searchParams.set('roles','1');url.searchParams.set('rol','ROC');}
    else {url.searchParams.delete('roles');url.searchParams.delete('rol');}
    link.href = url.href;
    link.hidden = rocBilling && index > 1;
  });
  renderBilling(regions.billing, { ...billing, restricted: view.restricted });
}

// ---------- Mezclar respuestas ----------

/** La base trae todo, salvo lo que decide el primer corte. @param {any} next */
function mergeBase(next) {
  const capacity = capacityState(view?.capacity, next.capacity, next.restricted);
  const oldRoc = view?.eva?.eva4;
  const newRoc = next.eva?.eva4;
  if (!next.restricted && oldRoc?.report?.available && !newRoc?.report?.available
      && oldRoc.report.month === newRoc?.team_month?.month) {
    next = {...next, eva:{...next.eva, eva4:{...newRoc, report:oldRoc.report}}};
  }
  view = { ...next, capacity, pending_blocks: view.pending_blocks, async: view.async, billing_fresh: view.billing_fresh };
}

/**
 * Cada bloque actualiza solo lo suyo; otro bloque pudo llegar antes.
 * @param {string} block
 * @param {any} data
 */
function applyBlock(block, data) {
  const bySlug = new Map(data.managers.map((/** @type {any} */ m) => [m.slug, m]));
  if (block === 'eva4') view.eva.eva4 = data.eva.eva4;
  if (block === 'capacidad') view.capacity = capacityState(view.capacity, data.capacity, view.restricted);
  if (block === 'inversion') {
    view.investment = data.investment;
    view.investment_projects = data.investment_projects;
    for (const manager of view.managers) manager.investment = bySlug.get(manager.slug)?.investment ?? manager.investment;
  }
  if (block === 'eva3') {
    const previous = new Map(view.managers.map((/** @type {any} */ m) => [m.slug, m]));
    view.managers = data.managers.map((/** @type {any} */ m) => {
      const old = previous.get(m.slug);
      // La inversion pudo llegar antes que este bloque: no se pierde.
      return !m.investment.ready && old?.investment.ready ? { ...m, investment: old.investment } : m;
    });
    Object.assign(view, {
      summary: data.summary,
      service_distribution: data.service_distribution,
      portfolio_total: data.portfolio_total,
      health_states: data.health_states,
      project_details: data.project_details,
      consumption_pending: data.consumption_pending,
      has_projects: data.has_projects,
    });
    view.eva.eva1 = data.eva.eva1;
    view.eva.eva3 = data.eva.eva3;
  }
}

// ---------- Cargar ----------

const BLOCKS = /** @type {const} */ ([
  ['eva4', 'EVA-04 Report'],
  ['inversion', 'inversión'],
  ['capacidad', 'capacidad'],
  ['eva3', 'EVA 3'],
]);

/**
 * @param {string[]} failures
 * @param {boolean} force
 * @param {number} mine
 */
async function refreshPortfolio(failures, force, mine) {
  try {
    const extra = force ? { actualizar: 1 } : {};
    const base = await get('screens/operativa/datos/', extra);
    if (mine !== run) return;
    mergeBase(base.data);
    renderAll();
    if (base.data.source_errors.length) failures.push('fuentes del portafolio');
    status('Proyectos y estados disponibles. Actualizando consumo, inversión y capacidad…');
    const needed = force ? null : view.pending_blocks;
    await Promise.all(
      BLOCKS.filter(([block]) => !needed || needed.includes(block)).map(async ([block, label]) => {
        try {
          const answer = await get('screens/operativa/datos/', { ...extra, bloque: block });
          if (mine !== run) return;
          // Un bloque incompleto no reemplaza lo que ya se muestra.
          if (answer.data.block_error) {
            if (block === 'capacidad') {
              view.capacity = capacityState(view.capacity, {
                ...answer.data.capacity, month: answer.data.capacity?.month || view.capacity?.month,
                loading: false, error: answer.data.block_error,
              }, view.restricted);
              renderAll();
            }
            throw new Error('Datos parciales');
          }
          applyBlock(block, answer.data);
          renderAll();
        } catch (error) {
          if (mine === run) failures.push(label);
        }
      }),
    );
  } catch (error) {
    if (mine === run) failures.push('portafolio');
  }
}

/** @param {boolean} force */
async function refreshBilling(force) {
  const mine = run;
  regions.billing.setAttribute('aria-busy', 'true');
  try {
    const answer = await get('screens/operativa/facturabilidad/', {...(force ? {actualizar:1} : {}), ...(filters().servicio === 'ROC' ? {equipo:'ROC'} : {})}, false);
    if (mine !== run) return;
    billing = { restricted: false, data: answer.data, failed: false };
    renderBilling(regions.billing, { ...billing, restricted: false });
    if (answer.data.partial) throw new Error('Datos parciales');
  } catch (error) {
    if (mine === run && !billing.data) {
      billing = { ...billing, failed: true };
      const rocBilling = view.filters.service === 'ROC';
  byId('ops-support-title').textContent = rocBilling ? 'Facturabilidad ROC' : 'Facturabilidad';
  document.querySelectorAll('.ops-billing-section .ops-links a').forEach((link, index) => {
    const url = new URL(link.href);
    if (rocBilling) {url.searchParams.set('roles','1');url.searchParams.set('rol','ROC');}
    else {url.searchParams.delete('roles');url.searchParams.delete('rol');}
    link.href = url.href;
    link.hidden = rocBilling && index > 1;
  });
  renderBilling(regions.billing, { ...billing, restricted: view.restricted });
    }
    throw error;
  } finally {
    if (mine === run) regions.billing.setAttribute('aria-busy', 'false');
  }
}

/** @param {boolean} [force] */
async function refresh(force = false) {
  if (refreshing) return;
  refreshing = true;
  const mine = run;
  status('Actualizando indicadores. Puedes seguir consultando el corte disponible…');
  /** @type {string[]} */
  const failures = [];
  try {
    const wantsBilling = !view.restricted && (force || !view.billing_fresh);
    await Promise.all([
      refreshPortfolio(failures, force, mine),
      wantsBilling ? refreshBilling(force).catch(() => failures.push('facturabilidad')) : null,
    ]);
    if (mine !== run) return;
    status(
      failures.length
        ? `Actualización parcial: no se pudo actualizar ${failures.join(', ')}. Se conserva la información disponible. Puedes reintentar.`
        : 'Consulta completada. Cada sección indica su período; los datos pueden proceder de caché.',
    );
  } finally {
    if (mine === run) {
      refreshing = false;
    }
  }
}

async function start() {
  if (readParams().has('proyectos')) writeParams({ proyectos: null }, { push: false });
  abortAll();
  run += 1;
  const mine = run;
  refreshing = false;
  billing = { restricted: false, data: null, failed: false };
  if (!view) showInitialLoading();
  status('Calculando indicadores…');
  try {
    const answer = await get('screens/operativa/', {});
    if (mine !== run) return;
    view = { ...answer.data, capacity: capacityState(view?.capacity, answer.data.capacity, answer.data.restricted) };
    // El ultimo corte de facturabilidad se pinta ya; abajo se decide si se renueva.
    if (view.billing) billing = { restricted: false, data: {...view.billing, ...(filters().servicio === 'ROC' ? {team:'ROC'} : {})}, failed: false };
    renderAll();
    if (capacitySelection) loadCapacityMonth();
  } catch (error) {
    if (mine !== run) return;
    if (!view) finishInitialLoading(true);
    status('');
    regions.alerts.replaceChildren(
      el(
        'div',
        { class: 'err', role: 'alert' },
        error instanceof Error ? error.message : 'No se pudo cargar Operativa.',
        el('button', { type: 'button', class: 'btn btn-ghost', onclick: start, text: 'Reintentar' }),
      ),
    );
    return;
  }
  if (view.async) await refresh(false);
  else {
    status('');
    if (!view.restricted && !view.billing_fresh) {
      refreshBilling(false).catch(() => status('No se pudo completar facturabilidad. Consulta el detalle.'));
    }
  }
}

// ---------- Eventos ----------

regions.service.addEventListener('change', () => {
  writeParams({ servicio: regions.service.value || null }, { push: true });
  start();
});

regions.client?.addEventListener('change', () => {
  const name = regions.client.value;
  if (!name) {
    writeParams({ cuenta: null }, { push: true });
    start();
    return;
  }
  location.assign(`${urls.account.replace('account-placeholder', slugify(name))}?nombre=${encodeURIComponent(name)}`);
});

addEventListener('popstate', start);
addEventListener('pagehide', abortAll);

start();
