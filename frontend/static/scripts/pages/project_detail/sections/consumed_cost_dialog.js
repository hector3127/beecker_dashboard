import {el} from "#app/lib/dom.js";
import {formatNumber, formatDate, formatDateTime} from "#app/lib/format.js";

const number = value => typeof value === "number" && Number.isFinite(value) ? formatNumber(value, 0) : "—";
const money = value => typeof value === "number" && Number.isFinite(value) ? `$${number(value)}` : "Pendiente";
const month = value => /^\d{4}-\d{2}$/.test(value || "")
  ? new Date(+value.slice(0,4), +value.slice(5)-1, 1).toLocaleDateString("es-MX", {month:"short", year:"numeric"}) : "Sin fecha";
const cell = (label, value, className="") => el("td", {"data-label":label, class:className}, value);

function calculationInfo() {
  const trigger = el("summary", {"aria-label":"Cómo se calcula el costo", "aria-describedby":"pcd-method"}, "i");
  const info = el("details", {class:"pcd-info"}, trigger,
    el("div", {id:"pcd-method", class:"pcd-info-tip", role:"tooltip"},
      el("strong", {}, "Cómo se calcula"),
      el("p", {}, "Horas facturables y no facturables × tarifa de costo de la persona y del mes. Cada registro se considera una sola vez."),
      el("p", {}, "Las cifras se muestran redondeadas. El total usa las horas y tarifas sin redondear.")));
  info.addEventListener("pointerenter", event=>{if(event.pointerType==="mouse") info.open=true;});
  info.addEventListener("pointerleave", ()=>{if(!info.contains(document.activeElement)) info.open=false;});
  trigger.addEventListener("focus", ()=>{info.open=true;});
  trigger.addEventListener("click", event=>{event.preventDefault();info.open=true;});
  info.addEventListener("focusout", event=>{if(!info.contains(event.relatedTarget)) info.open=false;});
  info.addEventListener("keydown", event=>{
    if(event.key==="Escape" && info.open) {event.preventDefault();event.stopPropagation();info.open=false;}
  });
  return info;
}

function records(row) {
  const table = el("table", {class:"pcd-records", "data-project-table-layout":"custom"},
    el("caption", {}, `Registros de ${row.person} · ${month(row.month)}`),
    el("thead", {}, el("tr", {}, ...["Fecha", "Actividad / descripción", "ID Clockify", "Tipo", "Horas", "Costo USD"].map(label=>el("th", {scope:"col"}, label)))),
    el("tbody", {}, ...row.entries.map(entry=>el("tr", {},
      cell("Fecha", formatDateTime(entry.startedAt) || formatDate(entry.date) || "Sin fecha"),
      cell("Actividad / descripción", el("div", {}, el("strong", {}, entry.task || "Sin actividad"),
        el("p", {}, entry.description || "Sin descripción"),
        entry.tags?.length ? el("small", {}, entry.tags.join(" · ")) : "")),
      cell("ID Clockify", entry.id || "Sin ID", "pcd-entry-id"),
      cell("Tipo", entry.billable ? "Facturable" : "No facturable"),
      cell("Horas", el("div", {}, number(entry.hours),
        entry.registeredHours != null && Math.abs(entry.registeredHours-entry.hours)>0.000001
          ? el("small", {}, "Recortado al corte") : "")), cell("Costo USD", money(entry.cost)),
    ))));
  return el("div", {class:"pcd-scroll", tabindex:"0", role:"region", "aria-label":"Registros de Clockify considerados"}, table);
}

function breakdownTable(result) {
  const body = el("tbody");
  const headers = ["Persona", "Mes", "Facturables (h)", "No facturables (h)", "Tarifa USD/h", "Banda", "Fuente", "Costo USD", "Registros"];
  for(const [index, row] of result.breakdown.rows.entries()) {
    const id = `pcd-records-${index}`;
    const contents = el("td", {colspan:String(headers.length)});
    const expanded = el("tr", {id, class:"pcd-expanded", hidden:true}, contents);
    const button = el("button", {type:"button", class:"ixs-btn", "aria-expanded":"false", "aria-controls":id,
      "aria-label":`Ver registros de ${row.person}, ${month(row.month)}`,
      onclick:()=>{
        const show = expanded.hidden;
        if(show && !contents.childElementCount) contents.append(records(row));
        expanded.hidden = !show;
        button.setAttribute("aria-expanded", String(show));
        button.textContent = `${show ? "Ocultar" : "Ver"} (${number(row.entries.length)})`;
      }}, `Ver (${number(row.entries.length)})`);
    body.append(el("tr", {class:row.missingReason ? "pcd-pending" : ""},
      cell("Persona", row.person || "Sin nombre", "pcd-person"), cell("Mes", month(row.month), "pcd-month"),
      cell("Facturables (h)", number(row.billableHours), "pcd-number"), cell("No facturables (h)", number(row.nonBillableHours), "pcd-number"),
      cell("Tarifa USD/h", row.rate == null ? "Pendiente" : money(row.rate), "pcd-number"),
      cell("Banda", el("span", {class:"pcd-band", title:row.bandMonth || "", "aria-label":row.band ? `Banda ${row.band}` : "Sin banda"}, row.band || "—")),
      cell("Fuente", el("div", {}, el("span", {class:"pcd-rate-source"}, row.rateSource || "Pendiente"),
        row.missingReason ? el("small", {class:"pcd-warning-text"}, row.missingReason) : "")),
      cell("Costo USD", money(row.cost), "pcd-number pcd-cost"), cell("Registros", button)), expanded);
  }
  return el("div", {class:"pcd-scroll", tabindex:"0", role:"region", "aria-label":"Costo por persona y mes"},
    el("table", {class:"pcd-table", "data-project-table-layout":"custom"},
      el("caption", {class:"sr-only"}, "Desglose del costo consumido por persona y mes"),
      el("thead", {}, el("tr", {}, ...headers.map((label,index)=>el("th", {scope:"col", class:[2,3,4,7].includes(index) ? "pcd-number" : ""}, label)))), body,
      el("tfoot", {}, el("tr", {}, el("th", {scope:"row", colspan:"7"}, "Total calculado"),
        el("td", {class:"pcd-number pcd-cost"}, `${money(result.cost)} USD`), el("td", {}, `${number(result.entryCount)} registros`)))));
}

export function openConsumedCost(projectId, trigger, load, current) {
  if(document.querySelector("#project-consumed-cost-dialog")) return;
  const content = el("div", {class:"pcd-content", "aria-busy":"true"});
  const status = el("p", {role:"status", class:"pcd-status"}, "Consultando desglose…");
  const retry = el("button", {type:"button", class:"ixs-btn", hidden:true, onclick:()=>refresh()}, "Reintentar");
  const close = el("button", {type:"button", class:"ixs-btn", autofocus:true, onclick:()=>dialog.close()}, "Cerrar");
  const dialog = el("dialog", {id:"project-consumed-cost-dialog", class:"project-cost-dialog", "aria-labelledby":"pcd-title"},
    el("header", {class:"pcd-heading"}, el("div", {class:"pcd-title-group"}, el("h2", {id:"pcd-title"}, "Desglose del costo consumido"),
      el("div", {class:"pcd-heading-tags"}, el("span", {class:"pcd-project"}, projectId), el("span", {class:"pcd-currency"}, "USD"))),
      el("div", {class:"pcd-heading-actions"}, calculationInfo(), close)),
    status, retry, content);
  document.body.append(dialog);
  dialog.addEventListener("close", ()=>{
    dialog.remove();
    const target = trigger.isConnected ? trigger : document.querySelector("#ixs-consumed-cost .project-cost-value");
    target?.focus();
  }, {once:true});
  dialog.showModal();
  async function refresh() {
    retry.hidden = true;
    content.setAttribute("aria-busy", "true");
    status.textContent = "Consultando desglose…";
    try {
      const result = await load(projectId);
      if(!dialog.isConnected) return;
      if(!current()) {dialog.close(); return;}
      if(!result?.ok || !Array.isArray(result.breakdown?.rows)) throw new Error(result?.error || "El desglose todavía no está disponible para este corte.");
      const fact = (label, value, tone="") => el("div", {class:"pcd-fact", "data-tone":tone}, el("span", {}, label), el("strong", {}, value));
      content.replaceChildren(
        el("div", {class:"pcd-facts"}, fact("Costo calculado", `${money(result.cost)} USD`, "cost"), fact("Horas consideradas", `${number(result.hours)} h`), fact("Horas sin valorar", `${number(result.missingHours)} h`, result.missingHours>0 ? "warning" : "good")),
        el("p", {class:"pcd-cut"}, `Corte: ${formatDateTime(result.cut) || "No disponible"}`),
        !result.complete ? el("p", {class:"pcd-warning", role:"status"}, "Costo parcial: hay horas sin fecha, ID, banda o tarifa. Las horas pendientes no se consideran costo cero.") : "",
        result.breakdown.rows.length ? breakdownTable(result) : el("p", {}, "No hay registros considerados en este corte."));
      status.textContent = "";
    } catch(error) {
      if(dialog.isConnected) {status.textContent = error?.message || "No se pudo consultar el desglose."; retry.hidden = false;}
    } finally {
      if(dialog.isConnected) content.setAttribute("aria-busy", "false");
    }
  }
  refresh();
}
