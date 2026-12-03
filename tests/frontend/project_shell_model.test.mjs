import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {
  stage,
  aerStatus,
  projectTab,
} from "../../frontend/static/scripts/pages/project_detail/sections/project_shell_model.js";
const frozen = JSON.parse(
  fs.readFileSync(
    new URL("./frozen/project_shell.json", import.meta.url),
    "utf8",
  ),
);
const now = "2026-10-23T18:00:00Z";
assert.equal(frozen.stages.length, 8);
for (const { label, data, expected } of frozen.stages) {
  test(`Header stage matches original: ${label}`, () => {
    const input = structuredClone(data);
    assert.deepEqual(stage(input, new Date(now)), expected);
    assert.deepEqual(input, data);
  });
}
test("AER badge preserves original classification and defaults", () => {
  assert.equal(frozen.statuses.length, 11);
  for (const { input, expected } of frozen.statuses)
    assert.equal(aerStatus(input), expected);
});

test("IXS resource navigation resolves to Effort while AER keeps its own tabs", () => {
  assert.equal(projectTab("ixs", "recursos"), "esfuerzo");
  assert.equal(projectTab("ixs", "esfuerzo"), "esfuerzo");
  assert.equal(projectTab("aer", "recursos"), "recursos");
  assert.equal(projectTab("aer", "minutas"), "ia");
});

test("Header uses Azure current calendar before past historical phases", () => {
  const data = {proyecto:{calendarioActual:{current_stage:"Deployment"}},historialCompleto:[{fase:"Development",fechaInicio:"2026-01-01",fechaFin:"2026-01-02"}]};
  assert.equal(stage(data,new Date(now)).texto,"Deployment");
  data.proyecto.calendarioActual.current_stage="";
  assert.equal(stage(data,new Date(now)).texto,"Sin calendario Azure");
});

test("Explicit completion wins over an active Azure deployment",()=>{
 const data={finalizacion:{closed:true,date:"2026-10-20"},proyecto:{calendarioActual:{current_stage:"Deployment"}}};
 assert.equal(stage(data,new Date(now)).texto,"Finalizado");
});

test("Published EVA stage wins over calendar dates without changing inputs", () => {
  const data = {proyecto: {
    cierreAzure: {stage: "Development", available: true},
    calendarioActual: {current_stage: "Discovery"},
  }};
  const original = structuredClone(data);
  assert.deepEqual(stage(data), {texto: "Development", clase: ""});
  assert.deepEqual(data, original);
  data.proyecto.cierreAzure.stage = null;
  assert.equal(stage(data).texto, "Discovery");
  data.proyecto.cierreAzure.stage = "Suspendido";
  assert.deepEqual(stage(data), {texto: "Suspendido", clase: "orange"});
  data.finalizacion = {closed: true};
  assert.equal(stage(data).texto, "Finalizado");
});
