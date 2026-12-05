import { state } from "./state.js";
import { $, esc, icon, number, pretty, collectionTable, bindCollectionRows } from "./dom.js";
import { inspectorTab } from "./workspace.js";
import { invalidatePlan, referenceFor, updateActions } from "./study.js";

function readiness(layout) {
  const value = layout.readiness || {};
  if (value.research_ready === true) return ["Qualified", "good"];
  return value.state === "mechanics-fixture"
    ? ["Mechanics fixture", "warn"]
    : ["Not qualified", "warn"];
}
function properties(entries) {
  return (
    '<dl class="property-list">' +
    entries
      .map(
        ([label, value]) =>
          `<div><dt>${esc(label)}</dt><dd>${esc(value ?? "Unspecified")}</dd></div>`,
      )
      .join("") +
    "</dl>"
  );
}
export function inspectLayout(id) {
  state.inspectedLayout = id;
  drawLayouts();
  renderLayoutInspector();
  inspectorTab("layout");
}
export function drawLayouts() {
  const selected = new Set(
    (state.definition?.layouts || []).map((reference) => reference.sha256),
  );
  $("selection-summary").textContent =
    `${selected.size} ${selected.size === 1 ? "layout" : "layouts"} included`;
  if (!state.catalog.length) {
    $("layout-cards").innerHTML =
      '<div class="empty"><h3>Load a study to begin</h3><p>Use the Run inspector to open an existing portable study file.</p></div>';
    renderLayoutInspector();
    return;
  }
  if (
    !state.catalog.some((layout) => layout.layout_id === state.inspectedLayout)
  ) {
    state.inspectedLayout = (
      state.catalog.find((layout) => selected.has(layout.sha256)) ||
      state.catalog[0]
    ).layout_id;
  }
  const search = $("layout-search").value.trim().toLowerCase();
  const visible = state.catalog.filter((layout) =>
    `${layout.label || ""} ${layout.layout_id} ${layout.sysml_root || ""}`
      .toLowerCase()
      .includes(search),
  );
  $("layout-cards").innerHTML = visible.length ? collectionTable({
    label: "Simulation configurations", rows: visible, rowId: (layout) => layout.layout_id,
    selectedId: state.inspectedLayout,
    columns: [
      { id: "name", label: "Layout", className: "collection-name" },
      { id: "readiness", label: "Readiness" },
      { id: "assets", label: "Assets", className: "collection-number" },
      { id: "verification", label: "Files" },
      { id: "included", label: "Include", className: "collection-toggle-cell" },
    ],
    cell: (layout, column) => {
      if (column === "name") return `<span class="collection-title"><span class="collection-symbol">${icon}</span><span><strong class="collection-primary">${esc(layout.label || pretty(layout.layout_id))}</strong><span class="collection-secondary identity">${esc(layout.layout_id)}</span></span></span>`;
      if (column === "readiness") { const [label, tone] = readiness(layout); return `<span class="tag ${tone}">${label}</span>`; }
      if (column === "assets") return number(layout.asset_count || 0);
      if (column === "verification") return `<span class="collection-secondary">${layout.verified ? "Verified" : "Unavailable"}</span>`;
      return `<label class="collection-include"><input type="checkbox" data-layout="${state.catalog.indexOf(layout)}" aria-label="Include ${esc(layout.label || layout.layout_id)} in campaign" ${selected.has(layout.sha256) ? "checked" : ""} ${!state.definition ? "disabled" : ""}><span class="sr-only">Include in campaign</span></label>`;
    },
  }) : '<div class="empty"><h3>No matching layouts</h3><p>Try a different layout name.</p></div>';
  const included = state.catalog.filter((layout) =>
    selected.has(layout.sha256),
  );
  const fixtures = included.filter(
    (layout) => layout.readiness?.state === "mechanics-fixture",
  ).length;
  const unqualified = included.filter(
    (layout) =>
      layout.readiness?.research_ready !== true &&
      layout.readiness?.state !== "mechanics-fixture",
  ).length;
  const summary = [];
  if (fixtures) {
    summary.push(`${fixtures} mechanics ${fixtures === 1 ? "fixture" : "fixtures"}`);
  }
  if (unqualified) {
    summary.push(`${unqualified} unqualified ${unqualified === 1 ? "layout" : "layouts"}`);
  }
  $("qualification-note").hidden = summary.length === 0;
  $("qualification-note").textContent = summary.length
    ? `${summary.join(" · ")} included. Inspect a layout for qualification details.`
    : "";
  bindCollectionRows($("layout-cards"), inspectLayout);
  document.querySelectorAll("[data-layout]").forEach((input) => {
    input.onchange = () => {
      const layout = state.catalog[Number(input.dataset.layout)];
      state.definition.layouts = state.definition.layouts.filter(
        (reference) => reference.sha256 !== layout.sha256,
      );
      if (input.checked) state.definition.layouts.push(referenceFor(layout));
      invalidatePlan();
      drawLayouts();
      renderLayoutInspector();
      updateActions();
    };
  });
  renderLayoutInspector();
}
export function renderLayoutInspector() {
  const layout = state.catalog.find(
    (item) => item.layout_id === state.inspectedLayout,
  );
  if (!layout) {
    $("layout-inspector").innerHTML =
      '<div class="empty"><h3>No layout selected</h3><p>Choose a layout in the workspace to inspect its configuration.</p></div>';
    return;
  }
  const [label, tone] = readiness(layout);
  const included = (state.definition?.layouts || []).some(
    (reference) => reference.sha256 === layout.sha256,
  );
  const resources = layout.resources || [];
  const targets = layout.targets || [];
  let html = `<div class="inspector-section"><div class="eyebrow">Inspected layout</div>
    <h3 class="inspector-item-title">${esc(layout.label || pretty(layout.layout_id))}</h3>
    <div class="inspector-tags"><span class="tag ${tone}">${label}</span>
    <span class="tag neutral">${included ? "Included in campaign" : "Not included"}</span></div>
    <p class="subtle">Inspecting this item does not change campaign membership.</p></div>`;
  html += properties([
    ["Layout", layout.layout_id],
    ["Model association", layout.sysml_root],
    [
      "File verification",
      layout.verified ? "Files and bindings checked" : "Unavailable",
    ],
    ["Qualification", layout.readiness?.state || "Unspecified"],
  ]);
  const notes = layout.readiness?.notes || [];
  if (notes.length) html += `<div class="notice">${esc(notes.join(" "))}</div>`;
  html += '<div class="inspector-section"><h3>Configuration template</h3>';
  html += layout.template
    ? properties([
        ["File", layout.template.package_path || layout.template.path],
        ["SHA-256", layout.template.sha256],
      ])
    : '<p class="subtle">Template details are not supplied by this catalog.</p>';
  html +=
    '</div><div class="inspector-section"><h3>Referenced assets <span class="tag neutral">' +
    number(layout.asset_count || resources.length) +
    "</span></h3>";
  html += resources.length
    ? resources
        .map(
          (resource) => `<details class="resource-item">
      <summary><span>${esc(resource.id)}</span><span class="tag neutral">${esc(resource.kind || "Asset")}</span></summary>
      ${properties([
        ["File", resource.package_path || resource.path],
        ["Version", resource.version],
        ["Unit", resource.unit_id],
        ["SHA-256", resource.sha256],
      ])}
      ${(resource.bindings || []).length ? '<h4 class="detail-subheading">Bindings</h4>' + properties(resource.bindings.map((binding) => [binding.target, binding.pointer || "File binding"])) : ""}
    </details>`,
        )
        .join("")
    : '<p class="subtle">No asset descriptors supplied.</p>';
  html += "</div>";
  if (targets.length) {
    html += `<details class="subsection"><summary>Model inputs · ${number(targets.length)}</summary>
      <div class="target-list">${targets
        .map(
          (
            target,
          ) => `<details class="resource-item"><summary>${esc(pretty(target.id))}</summary>
        ${properties([
          ["Target", target.id],
          ["Value type", target.value_type],
          ["Unit", target.unit ?? "Unspecified"],
          ["Selector", target.selector],
          ["Attribute", target.attribute],
        ])}
      </details>`,
        )
        .join("")}</div></details>`;
  }
  $("layout-inspector").innerHTML = html;
}
export function initializeLayouts() {
  $("layout-search").oninput = drawLayouts;
}
