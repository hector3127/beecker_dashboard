import {apiGet,apiSend} from '#app/data/api-client.js';
import {el} from '#app/lib/dom.js';

export function reviewControl(account, opportunity, project) {
  return el('details',{class:'finance-review',dataset:{account,opportunity,project}},
    el('summary',{},'Revisión de Finanzas'),el('div',{class:'finance-review-content'}));
}

export function bindReviews(target, filters) {
  for(const details of target.querySelectorAll('.finance-review')) {
    let loaded=false;
    details.addEventListener('toggle',async()=>{
      if(!details.open || loaded)return;
      loaded=true;
      const slot=details.querySelector('.finance-review-content');
      const params={...filters(),nombre:details.dataset.account,oportunidad:details.dataset.opportunity,id:details.dataset.project};
      const status=el('p',{role:'status'},'Consultando revisión…');
      slot.replaceChildren(status);
      try {
        const {data}=await apiGet('finance/reviews/',params);
        const current=data.current;
        const heading=details.querySelector(':scope > summary');
        heading.textContent=current?.status==='validated' ? 'Validado por Finanzas' : 'Revisión de Finanzas';
        status.textContent=current ? `${current.status==='validated'?'Validado por Finanzas':'Pendiente de revisión'} · ${current.actor}` : data.history.length ? 'Los datos cambiaron; es necesaria una nueva revisión.' : 'Sin revisión registrada.';
        const note=el('textarea',{required:true,maxlength:2000,'aria-label':'Nota de revisión',rows:3},current?.note || '');
        const state=el('select',{'aria-label':'Estado de revisión'},el('option',{value:'pending'},'Pendiente'),el('option',{value:'validated'},'Validado'));
        state.value=current?.status || 'pending';
        const save=el('button',{type:'submit'},'Guardar revisión');
        const form=el('form',{},el('label',{},'Estado',state),el('label',{},'Nota',note),save);
        const history=el('details',{},el('summary',{},'Historial'),...data.history.map(row=>el('p',{},`${row.recorded_at} · ${row.actor} · ${row.status==='validated'?'Validado':'Pendiente'}: ${row.note}`)));
        form.addEventListener('submit',async event=>{
          event.preventDefault();save.disabled=true;
          try {
            await apiSend('POST','finance/reviews/?'+new URLSearchParams(params),{status:state.value,note:note.value});
            status.textContent=state.value==='validated'?'Validado por Finanzas. El margen conserva su estado de cobertura de costos.':'Revisión guardada como pendiente.';
            heading.textContent=state.value==='validated'?'Validado por Finanzas':'Revisión de Finanzas';
            history.append(el('p',{},`${state.value==='validated'?'Validado':'Pendiente'}: ${note.value}`));
          }catch(error){status.textContent=error?.message || 'No se pudo guardar la revisión.';}
          finally{save.disabled=false;}
        });
        slot.append(form,history);
      }catch(error){loaded=false;status.textContent=error?.message || 'No se pudo consultar la revisión. Vuelve a abrir para reintentar.';}
    });
  }
}
