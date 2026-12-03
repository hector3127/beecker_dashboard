// @ts-check
// view: operativa/sections/eva. Original data, ordering and interactions are preserved.
import { el, svg } from "#app/lib/dom.js";
import { formatNumber } from "#app/lib/format.js";
import { icon } from "#app/ui/icons.js";
import { NO_VALUE, RESTRICTED, known } from "./eva_model.js";
/**
 * @param {string} name
 */
export function statIcon(name) {
  const paths = {
    folder: "M3 7V4h7l2 3h9v13H3z",
    calendar: "M4 5h16v16H4zM4 10h16M8 2v6m8-6v6M8 14h2m4 0h2m-8 3h2",
    clock: "M12 7v5l4 2",
    active: "M6 8h12v12H6zM9 4h6v4",
    renewal: "M5 6h14v15H5zM8 3v6m8-6v6m-6 6 2 2 4-4",
  };
  return svg(
    "svg",
    {
      viewBox: "0 0 24 24",
      fill: "none",
      stroke: "currentColor",
      "stroke-width": 1.7,
      "aria-hidden": "true",
    },
    ...(name === "clock" ? [svg("circle", { cx: 12, cy: 12, r: 9 })] : []),
    svg("path", { d: paths[name] }),
  );
}
/**
 * @param {string} label
 * @param {any} value
 * @param {string} glyph
 * @param {boolean} negative
 */
export function stat(label, value, glyph, negative = false) {
  return el(
    "div",
    { class: "eva-stat" },
    el(
      "div",
      { class: "eva-label" },
      statIcon(glyph),
      el("span", { text: label }),
    ),
    el("div", {
      class: `eva-value${negative ? " eva-negative" : ""}`,
      text: value,
    }),
  );
}
/** Attach the existing hover-card pattern to the indicator itself. */
function withPopup(indicator, title, rows, empty = 'Sin proyectos para estos filtros.') {
  const label = indicator.querySelector('.eva-label');
  const trigger = el('button', {type:'button', class:'ops-risk-trigger', 'aria-label':title}, ...label.childNodes);
  label.replaceChildren(trigger);
  indicator.classList.add('ops-risk-anchor');
  indicator.append(el('div', {class:'ops-risk-popup ops-eva-popup'},
    el('strong',{text:title}),
    el('div',{class:'ops-investment-rows'}, ...(rows.length ? rows : [el('p',{text:empty})]))));
  trigger.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      indicator.classList.add('popup-dismissed');
      trigger.blur();
    }
  });
  indicator.addEventListener('mouseleave', () => indicator.classList.remove('popup-dismissed'));
  trigger.addEventListener('focus', () => indicator.classList.remove('popup-dismissed'));
  return indicator;
}
const popupRow = (label, value, href) => el('div',{class:'ops-investment-row'},
  href ? el('a',{href,text:label}) : el('span',{text:label}), el('b',{text:value}));
const projectUrl = id => `/proyectos/${encodeURIComponent(id)}/`;
/**
 * @param {string} href
 * @param {string} text
 */
export const more = (href, text) =>
  el("a", { class: "eva-more", href }, `${text} →`);
/**
 * @param {string} title
 * @param {string} subtitle
 * @param {string} href
 * @param {string} label
 */
export function header(title, subtitle, href, label) {
  return el(
    "div",
    { class: "eva-head" },
    el("span", { class: "eva-icon" }, icon("people", 26)),
    el(
      "div",
      { class: "eva-title" },
      el("strong", { text: title }),
      el("small", { text: subtitle }),
    ),
    el("a", { class: "eva-go", href, "aria-label": label }, icon("arrow", 20)),
  );
}
/**
 * @param {any} options
 */
export function timeCostCard({
  title,
  subtitle,
  href,
  ariaLabel,
  daysLabel,
  moreText,
  card,
  tone,
}) {
  const head = header(title, subtitle, href, ariaLabel);
  if (card === null)
    return el(
      "div",
      { class: `eva-card ${tone}` },
      head,
      el("p", { class: "ops-muted eva-restricted", text: RESTRICTED }),
    );
  const shown = card.available;
  return el(
    "div",
    { class: `eva-card ${tone}` },
    head,
    el(
      "div",
      { class: "eva-stats" },
      stat("Proyectos", shown ? card.total_projects : NO_VALUE, "folder"),
      withPopup(stat(
        daysLabel,
        shown && known(card.time_days)
          ? `${formatNumber(card.time_days, 0)} d`
          : NO_VALUE,
        "calendar",
        shown && card.time_days > 0,
      ), 'Desviación promedio por servicio y proyecto', [
        ...(card.delay_services || []).map(row => popupRow(row.service, `${formatNumber(row.days,0)} d`)),
        ...(card.delay_projects || []).map(row => popupRow(row.id, `${formatNumber(row.days,0)} d`, projectUrl(row.id))),
      ]),
      withPopup(stat(
        "Work items abiertos",
        shown && known(card.open_items)
          ? `${formatNumber(card.open_items, 0)}${card.quality_partial ? '*' : ''}`
          : NO_VALUE,
        "clock",
      ), 'Work items abiertos en rojo', (card.quality_projects || []).map(row => popupRow(row.id, `${row.open_items}`, projectUrl(row.id))), card.quality_partial ? 'Conteo parcial: faltan datos de Azure.' : 'Sin work items abiertos en rojo.'),
    ),
    more(href, moreText),
  );
}
/**
 * @param {HTMLElement} root
 * @param {any} view
 * @param {any} urls
 */
export function renderEva(root, view, urls) {
  const { eva1, eva3, eva4 } = view.eva;
  const renewals = eva3?.renewal_projects || [];
  root.replaceChildren(
    timeCostCard({
      title: "EVA 1",
      subtitle: "IXB y RaaS",
      href: urls.eva1,
      ariaLabel: "Ver detalle de EVA 1",
      daysLabel: "Desviación promedio",
      moreText: "Ver proyectos",
      card: eva1,
      tone: "eva-tone-violet",
    }),
    el('div', {class:'eva-card eva-tone-blue'},
      header('EVA 3','AER y T&M',urls.eva3,'Ver detalle de EVA 3'),
      el('div',{class:'eva-stats eva-stats-two'},
        stat('Proyectos',eva3?.available ? eva3.total_projects : NO_VALUE,'folder'),
        withPopup(stat('Por renovar',eva3?.available && eva3.renewal_projects ? renewals.length : NO_VALUE,'renewal'),
          'Proyectos por renovar', renewals.map(p => popupRow(p.id, `${formatNumber(p.days,0)} d`, projectUrl(p.id))))),
      more(urls.eva3,'Ver proyectos')),
    el(
      "div",
      { class: "eva-card eva-tone-orange", id: "ops-eva4-card" },
      header(
        "EVA 4",
        "Servicios de ROC",
        urls.eva4,
        "Ver detalle de EVA-04 Report",
      ),
      el(
        "div",
        { class: "eva-stats eva-stats-two" },
        stat("Activos", eva4.available ? eva4.active : NO_VALUE, "active"),
        withPopup(stat(
          "Por renovar",
          eva4.available ? eva4.renewal_count : NO_VALUE,
          "renewal",
        ), 'Servicios por renovar', (eva4.report?.renewals || []).map(p => popupRow(p.project_id, `${formatNumber(p.due,0)} d`, urls.eva4))),
      ),
      more(urls.eva4, "Ver proyectos"),
    ),
  );
}
