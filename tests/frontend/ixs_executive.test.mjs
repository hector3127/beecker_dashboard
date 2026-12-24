import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {
  executiveModel,
  timelineModel,
} from "../../frontend/static/scripts/pages/project_detail/sections/ixs_executive_model.js";
const frozen = JSON.parse(
  fs.readFileSync(
    new URL("./frozen/ixs_executive.json", import.meta.url),
    "utf8",
  ),
);
const plain = (value) => JSON.parse(JSON.stringify(value));
function inZones(callback) {
  const previous = process.env.TZ;
  try {
    for (const zone of ["UTC", "America/Mexico_City"]) {
      process.env.TZ = zone;
      callback(frozen[zone]);
    }
  } finally {
    if (previous === undefined) delete process.env.TZ;
    else process.env.TZ = previous;
  }
}
const NativeDate = Date;
class FixedDate extends NativeDate {
  constructor(...args) {
    super(...(args.length ? args : [frozen.now]));
  }
  static now() {
    return +new NativeDate(frozen.now);
  }
}
function atFixedDate(callback) {
  try {
    globalThis.Date = FixedDate;
    inZones(callback);
  } finally {
    globalThis.Date = NativeDate;
  }
}

test("IXS executive preserves original calculations and thresholds with whole percentages", () => {
  atFixedDate((group) => {
    assert.equal(group.executive.length, 32);
    for (const { data, expected } of group.executive) {
      const before = plain(data);
      // Only the displayed percentages changed; frozen calculation values stay exact.
      const presentation = plain(expected);
      const wholePercentages = (text) => text.replace(
        /(-?\d+(?:\.\d+)?)%/g,
        (_, number) => Number(number).toLocaleString("es-MX", {
          maximumFractionDigits: 0,
        }) + "%",
      );
      presentation.summaries = presentation.summaries.map(([tone, text]) =>
        [tone, wholePercentages(text)]);
      presentation.attention = presentation.attention.map((item) =>
        ({ ...item, desc: wholePercentages(item.desc) }));
      assert.deepEqual(plain(executiveModel(data)), presentation);
      assert.deepEqual(data, before);
    }
  });
});
test("IXS timeline preserves phase matching, markers, suspensions and bounds", () => {
  atFixedDate((group) => {
    assert.equal(group.timeline.length, 10);
    for (const { data, expected, positions } of group.timeline) {
      const before = plain(data);
      const actual = timelineModel(data);
      assert.deepEqual(plain(actual), expected);
      if (actual) {
        assert.equal(positions.length, 3);
        for (const { date, expected: position } of positions)
          assert.equal(actual.pos(date), position);
      }
      assert.deepEqual(data, before);
    }
  });
});


test("Executive hours budget uses Azure hours and Clockify without estimated monetary costs",()=>{
 const data={presupuesto:{budget:520,burn:274.21,consumoDisponible:true},kpisExtra:{costosDisponibles:false,costoEstimado:0,pctCumplimientoFinanciero:0}};
 const before=plain(data);
 const model=executiveModel(data,{hoursBudget:true});
 assert.equal(Number(model.financial.toFixed(1)),52.7);
 assert.ok(model.summaries[0][1].includes("53%"));
 assert.deepEqual(data,before);
 data.presupuesto.burn=0;
 assert.equal(executiveModel(data,{hoursBudget:true}).financial,0);
 data.presupuesto.consumoDisponible=false;
 assert.ok(Number.isNaN(executiveModel(data,{hoursBudget:true}).financial));
 data.presupuesto.consumoDisponible=true;
 data.presupuesto.budget=0;
 assert.ok(Number.isNaN(executiveModel(data,{hoursBudget:true}).financial));
});
