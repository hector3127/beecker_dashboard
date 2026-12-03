import {el} from "#app/lib/dom.js";
import {icon} from "./ixs_icons.js";
import {formatNumber} from "#app/lib/format.js";

export const aerHours=value=>`${formatNumber(Number(value || 0),0)} h`;

let sequence=0, escapeBound=false;
export function aerHelp(title, explanation, value=null) {
  const id=`aer-kpi-info-${++sequence}`;
  const trigger=el("summary",{"aria-label":value==null ? `Información de ${title}` : `Explicación de ${title}`,"aria-describedby":id},value ?? "i");
  const help=el("details",{class:"aer-kpi-help"+(value==null ? "" : " aer-value-help")},trigger,
    el("div",{id,role:"tooltip",class:"aer-kpi-tip"},el("b",{},title),el("p",{},explanation)));
  const reset=()=>delete help.dataset.dismissed;
  help.addEventListener("pointerenter",event=>{if(event.pointerType==="mouse"){reset();help.open=true;}});
  help.addEventListener("pointerleave",()=>{if(!help.contains(document.activeElement))help.open=false;});
  trigger.addEventListener("click",event=>{event.preventDefault();reset();help.open=true;});
  trigger.addEventListener("focus",()=>{if(trigger.matches(":focus-visible")){reset();help.open=true;}});
  help.addEventListener("focusout",event=>{if(!help.contains(event.relatedTarget))help.open=false;});
  if(!escapeBound){
    escapeBound=true;
    document.addEventListener("keydown",event=>{
      if(event.key==="Escape")document.querySelectorAll(".aer-kpi-help[open]").forEach(node=>{node.open=false;node.dataset.dismissed="true";});
    });
  }
  return help;
}

export function aerKpi({title,value,sub="",symbol="layers",tone="violet",attention=false,help="",percent=null,cls="",valueHelp=false}) {
  const tile=el("article",{class:`aer-semantic-kpi ${cls}`,"data-tone":tone},
    el("div",{class:"aer-kpi-top row top"},el("span",{class:"icon"},icon(attention ? "warning" : symbol)),el("span",{class:"label aer-vivid-label"},title)),
    el("div",{class:"value aer-vivid-value"},valueHelp ? aerHelp(title,help,value) : value),
    el("div",{class:"sub aer-vivid-sub"},sub));
  if(attention)tile.dataset.attention="true";
  if(help)tile.append(aerHelp(title,help));
  if(percent!=null && Number.isFinite(Number(percent)) && Number(percent)<=100)tile.append(el("progress",{class:"aer-kpi-progress",max:100,value:Math.max(0,Number(percent)),"aria-label":title}));
  return tile;
}

export function aerPanorama(title, cards, cls="") {
  return el("section",{class:`aer-card aer-panorama ${cls}`},
    el("h3",{class:"aer-panorama-heading"},icon("layers"),title),...(cards ? [cards] : []));
}

export function wrapAerPanorama(target,selector,title) {
  const group=target.querySelector(selector);
  if(!group)return;
  const panel=aerPanorama(title);
  group.replaceWith(panel);panel.append(group);
}
