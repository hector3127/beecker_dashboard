import {el} from "#app/lib/dom.js";
import {apiGet,apiSend} from "#app/data/api-client.js";
import {formatDate} from "#app/lib/format.js";

export function openOriginalPlan(data, trigger, saved) {
  const path=`screens/proyectos/${encodeURIComponent(data.proyecto.id)}/plan-original/`;
  let revision=0, loaded=false;
  const stages=["Discovery","Development","Deployment"].map(name=>({name,
    start:el("input",{type:"date",required:true,"aria-label":`Inicio ${name}`}),
    finish:el("input",{type:"date",required:true,"aria-label":`Fin ${name}`}),
  }));
  const reason=el("textarea",{name:"reason",maxlength:500,rows:2});
  const error=el("p",{role:"alert",class:"original-plan-error"});
  const status=el("p",{role:"status",text:"Consultando plan original…"});
  const history=el("details",{class:"original-plan-history"},el("summary",{},"Historial de cambios"));
  const save=el("button",{type:"submit",class:"ixs-btn primary",disabled:true},"Guardar plan original");
  const titleId="original-plan-title";
  const cancel=el("button",{type:"button",class:"ixs-btn",onclick:()=>dialog.close()},"Cancelar");
  const form=el("form",{},
    el("h2",{id:titleId},"Plan original"),
    el("p",{},data.proyecto.id),
    ...stages.map(stage=>el("fieldset",{class:`original-plan-phase ${stage.name.toLowerCase()}`},
      el("legend",{},stage.name),el("div",{class:"original-plan-dates"},
        el("label",{},"Inicio",stage.start),el("label",{},"Fin",stage.finish)))),
    el("label",{},"Motivo del registro o cambio",reason),
    el("p",{class:"original-plan-note"},"Captura las fechas aprobadas. El calendario vigente se consulta en Azure."),
    status,error,history,
    el("div",{class:"original-plan-actions"},cancel,save));
  const dialog=el("dialog",{class:"original-plan-dialog","aria-labelledby":titleId},form);
  document.body.append(dialog);dialog.showModal();
  dialog.addEventListener("close",()=>{dialog.remove();if(trigger.isConnected)trigger.focus();},{once:true});
  apiGet(path).then(({data:response})=>{
    if(!dialog.isConnected)return;
    const plan=response.planOriginal;
    revision=plan?.revision || 0;
    for(const stage of stages) {
      const stored=plan?.stages?.find(row=>row.name===stage.name);
      stage.start.value=stored?.start || "";
      stage.finish.value=stored?.finish || "";
    }
    reason.required=revision>0;
    history.hidden=!plan;
    for(const row of plan?.history || []) history.append(el("details",{},
      el("summary",{},`Versión ${row.revision} · ${row.actor} · ${formatDate(row.recorded_at)}`),
      ...(row.stages?.length ? row.stages.map(stage=>el("p",{},`${stage.name}: ${formatDate(stage.start)} → ${formatDate(stage.finish)}`))
        : [el("p",{},`Registro anterior: ${row.start ? formatDate(row.start)+" → " : ""}${formatDate(row.finish)}`)]),
      row.reason ? el("p",{},row.reason) : null));
    loaded=true;save.disabled=false;status.textContent="";
  }).catch(()=>{if(dialog.isConnected){status.textContent="";error.textContent="No se pudo consultar el plan. Cierra y vuelve a intentar.";}});
  form.addEventListener("submit",async event=>{
    event.preventDefault();if(!loaded||save.disabled)return;
    error.textContent="";
    const invalid=stages.find(stage=>stage.start.value>stage.finish.value);
    if(invalid){error.textContent=`${invalid.name}: el fin debe ser igual o posterior al inicio.`;return;}
    save.disabled=true;cancel.disabled=true;status.textContent="Guardando…";
    try {
      const {data:response}=await apiSend("POST",path+"guardar/",{
        stages:stages.map(stage=>({name:stage.name,start:stage.start.value,finish:stage.finish.value})),
        reason:reason.value,revision,
      });
      if(!dialog.isConnected)return;
      dialog.close();saved(response.planOriginal);
    } catch(failure) {
      if(dialog.isConnected){error.textContent=failure?.message||"No se pudo guardar el plan.";status.textContent="";save.disabled=false;cancel.disabled=false;}
    }
  });
}
