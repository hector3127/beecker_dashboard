// @ts-check
import { el } from '#app/lib/dom.js';
import { loadingValue } from './loading.js';
import { formatNumber } from '#app/lib/format.js';
import { renewalView, formatPortfolioHours } from './renewals_model.js?v=20261120-integer-hours';

/** @param {HTMLElement} root @param {any} view */
export function renderHealth(root, view) {
  const data = renewalView(view);
  const pending = view.loading || view.consumption_pending || view.portfolio_unavailable;
  const percent = pending || data.advance === null ? '—' : `${formatNumber(data.advance,1)}%`;
  const delivery = /^(raas|ixb)$/i.test(view.filters.service || '');
  root.classList.toggle('ops-health-delivery', delivery);
  const table = el('table', {class:'ops-renewals-table'},
    el('thead', {}, el('tr', {}, ...['Proyecto','Fin','Avance','ETC'].map(text => el('th', {scope:'col',text})))),
    el('tbody', {}, ...data.renewals.map(p => {
      const days = p.renewal_days;
      const due = days < 0 ? `Vencido · ${Math.abs(days)} d` : days === 0 ? 'Vence hoy' : `En ${days} días`;
      const tone = days <= 0 ? 'overdue' : days <= 7 ? 'soon' : 'upcoming';
      const progress = p.progress === null || p.progress === undefined ? null : Number(p.progress);
      const remaining = Number(p.budget || 0) - Number(p.burn || 0);
      return el('tr', {},
        el('th', {scope:'row'},
          el('a', {href:`/proyectos/${encodeURIComponent(p.id)}/`, text:p.id}),
          p.name && p.name !== p.id ? el('small', {class:'ops-renewal-name',text:p.name,title:p.name}) : null),
        el('td', {'data-label':'Fin'},
          el('span', {class:'ops-renewal-date', text:p.finish ? p.finish.split('-').reverse().join('/') : 'Sin fecha'}),
          el('small', {class:`ops-renewal-due ${tone}`,text:due})),
        el('td', {'data-label':'Avance'},
          el('div', {class:`ops-renewal-progress${progress > 100 ? ' excess' : progress >= 90 ? ' near-limit' : ''}`},
            el('b', {text:progress === null ? '—' : `${formatNumber(progress,1)}%`}),
            progress === null ? null : el('progress', {max:100,value:Math.max(0,Math.min(100,progress)), 'aria-label':`${p.id}: ${formatNumber(progress,1)}% del presupuesto consumido`})
          )),
        el('td', {'data-label':'ETC'}, el('b', {class:remaining < 0 ? 'ops-renewal-negative' : '', text:formatPortfolioHours(remaining), title:`${formatNumber(remaining,2)} horas`, 'aria-label':`${formatNumber(remaining,2)} horas`}))
      );
    }))
  );
  root.replaceChildren(
    el('header', {class:'ops-health-header'}, el('h2', {id:'ops-health-title',text:'Avance del portafolio'})),
    el('div', {class:'ops-renewal-layout'},
      el('div', {class:'ops-portfolio-advance'},
        el('b', {}, pending ? loadingValue() : percent),
        el('progress', {max:100,value:pending ? 0 : Math.max(0,Math.min(100,data.advance||0)), 'aria-label':`Avance del portafolio: ${percent}`})),
      ...(delivery ? [] : [el('section', {class:'ops-renewal-list'},
        el('div', {class:'ops-renewal-heading'}, el('h3', {text:'Próximos a renovar'}),
          pending ? loadingValue() : el('span', {class:'ops-renewal-count',text:data.renewals.length, 'aria-label':`${data.renewals.length} proyectos próximos a renovar`})),
        pending ? el('p', {class:'ops-muted',text:'Preparando proyectos…'}) : data.renewals.length
          ? el('div', {class:'ops-renewals-scroll'}, table)
          : el('p', {class:'ops-muted ops-renewals-empty',text:'Sin proyectos AER o T&M por vencer en los próximos 30 días.'}))])
    )
  );
}
