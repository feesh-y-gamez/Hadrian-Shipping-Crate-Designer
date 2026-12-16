// One-button page. Text is written with textContent only, never innerHTML (NFR-06).
"use strict";
const $ = (id) => document.getElementById(id);

function cell(tr, text, cls) {
  const td = document.createElement("td");
  td.textContent = text;
  if (cls) td.className = cls;
  tr.appendChild(td);
}

const size = (mm) => mm.map((x) => x.toFixed(0)).join(" × ");

function showError(err) {
  const box = $("error");
  box.textContent = "";
  const strong = document.createElement("strong");
  strong.textContent = "Could not design the crates: ";
  box.appendChild(strong);
  const parts = [err.message || "unknown error"];
  if (err.part_id) parts.push("part " + err.part_id);
  if (err.field) parts.push("field " + err.field);
  if (err.rule) parts.push("rule " + err.rule);
  box.appendChild(document.createTextNode(parts.join(" · ")));
  box.hidden = false;
}

function showOrder(o) {
  $("order-line").textContent = `Order ${o.order_id} · ${o.po_number} · ${o.customer} · manifest ${o.manifest}`;
  const body = $("manifest").tBodies[0];
  body.textContent = "";
  for (const r of o.lines) {
    const tr = document.createElement("tr");
    cell(tr, r.line); cell(tr, r.part_id); cell(tr, r.name); cell(tr, r.material);
    cell(tr, r.quantity, "n"); cell(tr, r.mass_kg.toFixed(1), "n");
    cell(tr, r.line_mass_kg.toFixed(1), "n");
    cell(tr, size(r.dimensions_mm), "n");
    cell(tr, r.packed_mm ? size(r.packed_mm) : "", "n"); // UI-02: wrapped and boxed
    body.appendChild(tr);
  }
  $("manifest-section").hidden = false;
  $("totals").textContent = `${o.lines.length} lines · ${o.total_parts} parts · ${o.total_mass_kg} kg`;
}

function showBlueprint(bp) {
  if (!bp) return;
  $("bp-link").href = bp.url;
  $("bp-folder").textContent = bp.folder;
  $("bp-name").textContent = bp.filename;
  $("blueprint").hidden = false;
}

function showCostLines(d) {
  // CST-07: every cost line, per crate and in total
  const table = $("cost-lines");
  const head = table.tHead.rows[0];
  head.textContent = "";
  cell(head, `Line (${d.currency})`);
  for (const c of d.crates) cell(head, `Crate ${c.crate_no}`, "n");
  cell(head, "Total", "n");
  const body = table.tBodies[0];
  body.textContent = "";
  d.cost_lines.forEach((line, i) => {
    const tr = document.createElement("tr");
    cell(tr, line.name);
    for (const c of d.crates) cell(tr, c.cost_lines[i].amount, "n");
    cell(tr, line.amount, "n");
    body.appendChild(tr);
  });
  const tr = document.createElement("tr");
  cell(tr, "Total");
  for (const c of d.crates) cell(tr, c.cost, "n");
  cell(tr, d.total_cost, "n");
  body.appendChild(tr);
}

function showDesign(d) {
  const body = $("crates").tBodies[0];
  body.textContent = "";
  for (const c of d.crates) {
    const tr = document.createElement("tr");
    cell(tr, c.crate_no); cell(tr, c.contents);
    cell(tr, size(c.outer_mm), "n");
    cell(tr, c.gross_kg.toFixed(1), "n"); cell(tr, c.lift);
    cell(tr, `${d.currency} ${c.cost}`, "n");
    body.appendChild(tr);
  }
  $("cost-total").textContent = `Total: ${d.crates.length} crates · ${d.total_gross_kg} kg · ${d.currency} ${d.total_cost}`;
  showCostLines(d);
  const notes = $("notes");
  notes.textContent = "";
  for (const n of d.notes) { const li = document.createElement("li"); li.textContent = n; notes.appendChild(li); }
  $("results").hidden = false;
  showBlueprint(d.blueprint);
}

async function call(method, url) {
  const res = await fetch(url, { method });
  const data = await res.json().catch(() => ({ message: `HTTP ${res.status}` }));
  if (!res.ok) throw data;
  return data;
}

async function load() {
  try {
    // UI-02 / intent: the manifest appears only after the button is clicked.
    // On load we only look up the latest saved blueprint (DEP-06).
    const o = await call("GET", "/api/orders/current");
    $("order-line").textContent = "Click the button to load the order and design its crates.";
    showBlueprint(o.blueprint);
    $("design-btn").disabled = false;
  } catch (err) { showError(err); }
}

$("design-btn").addEventListener("click", async () => {
  $("design-btn").disabled = true; $("busy").hidden = false; $("error").hidden = true;
  try { const d = await call("POST", "/api/design"); showOrder(d); showDesign(d); }
  catch (err) { showError(err); }
  finally { $("design-btn").disabled = false; $("busy").hidden = true; }
});

load();
