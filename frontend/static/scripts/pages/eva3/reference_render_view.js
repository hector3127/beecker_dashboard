// @ts-check
// DOM presentation; state and reload callbacks belong to the controller.

import { el } from "#app/lib/dom.js";
import { etc, fmt } from "./model.js?v=20261123-review";

function renderTotals(table, records) {
  const read = (value) => value !== undefined && value !== "" && Number.isFinite(Number(value)) ? Number(value) : null;
  const values = records.map(({row}) => ({
    fte:read(row.dataset.fte), budget:read(row.dataset.budget), burn:read(row.dataset.burn),
  }));
  const cell = (field, items, digits = 0) => {
    const known = items.filter(value=>value !== null);
    const total = known.reduce((sum,value)=>sum+value,0);
    const missing = items.length-known.length;
    return el("td",{class:"n",dataset:{total:field},
      title:missing ? `${missing} proyecto(s) sin dato; total parcial` : "Total de los proyectos filtrados"},
      records.length && !known.length ? "—" : `${digits ? total.toLocaleString('es-MX',{maximumFractionDigits:0}) : fmt(total)}${missing ? '*' : ''}`);
  };
  const foot = table.tFoot || table.createTFoot();
  foot.replaceChildren(el("tr",{class:"eva3-project-totals"},
    el("th",{scope:"row",colspan:4},"Total filtrado"),
    cell("fte",values.map(row=>row.fte),1),el("td",{colspan:3}),
    cell("budget",values.map(row=>row.budget)),
    cell("burn",values.map(row=>row.burn)),
    cell("etc",values.map(row=>row.budget===null || row.burn===null ? null : etc(row.budget,row.burn))),
    el("td",{class:"c"},"—"),el("td",{class:"c"},"—"),el("td")));
}

/** @param {Record<string, any>} ctx Live state and controller callbacks. */
export function renderReference(ctx) {
  const visible = ctx.matched();
  const totalPages = Math.max(1, Math.ceil(visible.length / ctx.size));
  ctx.page = Math.min(ctx.page, totalPages);
  visible.forEach((record) => ctx.table.tBodies[0].append(record.row));
  const shown = new Set(
    visible
      .slice((ctx.page - 1) * ctx.size, ctx.page * ctx.size)
      .map((record) => record.row),
  );
  ctx.records.forEach((record) => {
    record.row.hidden = !shown.has(record.row);
  });
  renderTotals(ctx.table,visible);
  let empty = ctx.table.querySelector(".eva3-filter-empty");
  if (!visible.length && ctx.rows.length) {
    if (!empty) {
      empty = el(
        "tr",
        { class: "eva3-filter-empty" },
        el("td", {
          colspan: 14,
          class: "vacio",
          text: "No hay proyectos que coincidan con los filtros.",
        }),
      );
      ctx.table.tBodies[0].append(empty);
    }
  } else empty?.remove();
  ctx.count.textContent = `Mostrando ${visible.length ? (ctx.page - 1) * ctx.size + 1 : 0}–${Math.min(ctx.page * ctx.size, visible.length)} de ${visible.length} proyectos`;
  ctx.pagination.replaceChildren(
    el("button", {
      type: "button",
      text: "‹",
      "aria-label": "Página anterior",
      disabled: ctx.page === 1,
      onclick: () => {
        ctx.page--;
        ctx.render();
      },
    }),
    el("span", { class: "eva3-current", text: `${ctx.page} / ${totalPages}` }),
    el("button", {
      type: "button",
      text: "›",
      "aria-label": "Página siguiente",
      disabled: ctx.page === totalPages,
      onclick: () => {
        ctx.page++;
        ctx.render();
      },
    }),
  );
  ctx.tabs
    .querySelectorAll("button")
    .forEach((button) =>
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.service === ctx.tab),
      ),
    );
}
