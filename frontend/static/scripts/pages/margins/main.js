// @ts-check
// Margen vendido vs. real: une la API, el periodo de la URL y las secciones.
import { apiGet } from '#app/data/api-client.js';
import { readParams } from '#app/data/url-state.js';
import { clearState, showError, showLoading } from '#app/ui/states.js';
import { bindPeople } from './sections/people.js?v=20261103-exclusive';
import { renderSummary } from './sections/summary.js?v=20261127-finance-source';
import { renderResults } from './sections/table.js?v=20261127-revenue-review';
import {bindReviews} from './sections/reviews.js';

/** @param {string} id */
const byId = (id) => /** @type {HTMLElement} */ (document.getElementById(id));
const content = byId('margins-content');
const status = byId('opportunity-status');
const dates = /** @type {HTMLFormElement} */ (byId('opportunity-dates'));
const POLL_MS = 5000;

/** Los filtros de la URL que entiende la API (sin la vista ni el regreso). */
function filters() {
  const params = readParams();
  /** @type {Record<string, string>} */
  const out = {};
  for (const key of ['nombre', 'periodo', 'anio', 'mes', 'trimestre', 'desde', 'hasta']) {
    const value = params.get(key);
    if (value) out[key] = value;
  }
  return out;
}

/** @type {ReturnType<typeof setInterval> | null} */
let timer = null;

function stopWatching() {
  if (timer) clearInterval(timer);
  timer = null;
}

async function poll() {
  try {
    const { data } = await apiGet('screens/margenes/actualizar/', filters());
    if (data.state === 'ready') {
      stopWatching();
      if (data.has_financial_cut) location.reload();
      else {
        status.textContent = 'No se pudo preparar el corte financiero. Puedes reintentar.';
      }
    } else if (data.state === 'failed') {
      stopWatching();
      status.textContent = 'No se completó la consulta. Se conserva el corte disponible.';
    }
  } catch (_) {
    stopWatching();
    status.textContent = 'No se pudo consultar la actualización.';
  }
}

function watch() {
  status.textContent = 'Consultando costos del periodo…';
  timer = setInterval(poll, POLL_MS);
}

/** @param {any} body */
function render(body) {
  const { data, meta } = body;
  /** @type {HTMLInputElement} */ (dates.elements.namedItem('desde')).value = meta.start;
  /** @type {HTMLInputElement} */ (dates.elements.namedItem('hasta')).value = meta.end;
  status.textContent = meta.start > meta.end ? "El rango seleccionado no contiene datos." : "";
  clearState(content);
  content.append(...renderSummary(data.summary));
  // Pending totals are visible; review diagnostics keep their own permissions.
  const results = renderResults(data.opportunities, data.accounts || [],meta.can_review!==false);
  content.append(results);
  bindPeople(results, filters);
  if(meta.can_review!==false) bindReviews(results,filters);
  if (meta.preparing) {
    status.textContent = 'Preparando costos del periodo… Se conserva el corte disponible.';
    watch();
  }
}

async function load() {
  showLoading(content, 'Consultando oportunidades…');
  try {
    render(await apiGet('screens/margenes/', filters()));
  } catch (error) {
    showError(content, error, { onRetry: load });
  }
}

load();
