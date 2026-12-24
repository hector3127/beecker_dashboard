import {el} from '#app/lib/dom.js';

let sequence=0;
export function info(title, text) {
  const id=`account-info-${++sequence}`;
  const trigger=el('summary',{'aria-label':`Información de ${title}`,'aria-describedby':id},'i');
  const detail=el('details',{class:'account-info'},trigger,
    el('div',{class:'account-info-tip',id,role:'tooltip'},el('b',{},title),Array.isArray(text)
      ?el('dl',{class:'account-info-list'},...text.flatMap(([term,definition])=>[el('dt',{},term),el('dd',{},definition)]))
      :el('p',{},text)));
  detail.addEventListener('pointerenter',event=>{if(event.pointerType==='mouse')detail.open=true;});
  detail.addEventListener('pointerleave',()=>{if(!detail.contains(document.activeElement))detail.open=false;});
  trigger.addEventListener('focus',()=>{if(trigger.matches(':focus-visible'))detail.open=true;});
  trigger.addEventListener('click',event=>{event.preventDefault();detail.open=true;});
  detail.addEventListener('focusout',event=>{if(!detail.contains(event.relatedTarget))detail.open=false;});
  detail.addEventListener('keydown',event=>{
    if(event.key==='Escape' && detail.open){event.preventDefault();event.stopPropagation();detail.open=false;}
  });
  return detail;
}
