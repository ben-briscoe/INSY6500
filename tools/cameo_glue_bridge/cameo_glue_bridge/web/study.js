import { state } from "./state.js";
import { api } from "./api.js";
import {
  $,
  esc,
  clone,
  pretty,
  number,
  bytes,
  formatValue,
  parameterLabel,
  parameterUnit,
  diagnostics,
  message,
  clearError,
  run,
} from "./dom.js";
import { drawLayouts, renderLayoutInspector } from "./layouts.js";
import { refreshCampaigns } from "./campaigns.js";
import { showPage } from "./workspace.js";
import { backendLabel, runtimeInspector } from "./execution.js";

export function selectedOptions() {
  return state.catalog.filter((c) =>
    (state.definition?.layouts || []).some((r) => r.sha256 === c.sha256),
  );
}

export function isConverted(def) {
  return (
    def.sampling?.method === "explicit" &&
    (def.sampling.rows || []).some(
      (r) => r.overrides && Object.keys(r.overrides).length,
    )
  );
}

export function referenceFor(c) {
  return clone(
    c.reference ||
      (state.original?.layouts || []).find((r) => r.sha256 === c.sha256) || {
        path: c.path,
        sha256: c.sha256,
      },
  );
}

export function setStudy(def, path, catalog) {
  const retainCatalog = state.path === path;
  state.revision++;
  state.definition = clone(def);
  state.original = clone(def);
  state.path = path;
  state.manifest = null;
  state.registered = null;
  state.plan = null;
  if (catalog?.length)
    state.catalog = catalog.map((c) => ({ ...c, reference: referenceFor(c) }));
  else if (!retainCatalog || !state.catalog.length)
    state.catalog = def.layouts.map((r, i) => ({
      layout_id:
        Object.keys((def.parameters || [])[0]?.targets || {})[i] ||
        "layout-" + (i + 1),
      label: r.label || r.layout_id || "Configuration " + (i + 1),
      path: r.path,
      sha256: r.sha256,
      reference: clone(r),
      readiness: { state: "unqualified", research_ready: false, notes: [] },
    }));
  state.locked = !!isConverted(def);
  $("study-path").value = path;
  drawStudy();
  $("study-state").textContent = "Study loaded";
  $("study-state").className = "tag good";
}

export function numericField(p, key, label) {
  const value = p[key] ?? "";
  return (
    '<label class="field"><span>' +
    label +
    '</span><input type="number" step="any" data-param="' +
    esc(p.id) +
    '" data-field="' +
    key +
    '" value="' +
    esc(value) +
    '" ' +
    (state.locked ? "disabled" : "") +
    "></label>"
  );
}

export function drawParameters() {
  if (state.locked) {
    $("parameters").innerHTML = "";
    return;
  }
  const parameters = state.definition?.parameters || [];
  if (!parameters.length) {
    $("parameters").innerHTML =
      '<p class="subtle">This study uses fixed conditions without sampled parameters.</p>';
    return;
  }
  let html = "";
  for (const scope of ["environment", "system"]) {
    const list = parameters.filter((p) => p.scope === scope);
    if (!list.length) continue;
    html +=
      '<div class="parameter-group"><h3 class="parameter-group-title">' +
      (scope === "environment" ? "Environment" : "System") +
      "</h3>";
    for (const p of list) {
      const distribution = p.distribution || "uniform";
      let fields = "";
      if (distribution === "choice")
        fields =
          '<div class="choice-values">' +
          (p.values || [])
            .map(
              (v) =>
                '<span class="choice-value">' + esc(formatValue(v)) + "</span>",
            )
            .join("") +
          "</div>";
      else if (distribution === "normal")
        fields =
          numericField(p, "mean", "Mean") +
          numericField(p, "stddev", "Standard deviation") +
          numericField(p, "minimum", "Lower bound (optional)") +
          numericField(p, "maximum", "Upper bound (optional)");
      else
        fields =
          numericField(p, "minimum", "Minimum") +
          numericField(p, "maximum", "Maximum");
      if (
        state.definition.sampling.method === "grid" &&
        distribution !== "choice"
      )
        fields += numericField(p, "levels", "Grid levels");
      const applied = Object.entries(p.targets || {})
        .filter(([, v]) => v.length)
        .map(
          ([key]) =>
            state.catalog.find((c) => c.layout_id === key)?.label ||
            pretty(key),
        );
      html +=
        '<div class="parameter-row"><div><div class="parameter-name">' +
        esc(parameterLabel(p)) +
        '<span class="parameter-unit">' +
        esc(parameterUnit(p)) +
        '</span></div><div class="parameter-targets">' +
        esc(
          applied.length
            ? "Applied to " + applied.join(", ")
            : state.locked
              ? "Included in the resolved conditions"
              : "No direct layout binding",
        ) +
        '</div></div><label class="field"><span>Distribution</span><select data-param="' +
        esc(p.id) +
        '" data-field="distribution" ' +
        (state.locked ? "disabled" : "") +
        ">" +
        [
          ["uniform", "Uniform"],
          ["loguniform", "Log-uniform"],
          ["normal", "Normal"],
          ["choice", "Defined choices"],
        ]
          .map(
            ([v, l]) =>
              '<option value="' +
              v +
              '" ' +
              (v === distribution ? "selected" : "") +
              ">" +
              l +
              "</option>",
          )
          .join("") +
        '</select></label><div class="range-fields">' +
        fields +
        "</div></div>";
    }
    html += "</div>";
  }
  $("parameters").innerHTML = html;
  document.querySelectorAll("[data-param]").forEach(
    (input) =>
      (input.onchange = () => {
        const p = parameters.find((p) => p.id === input.dataset.param),
          key = input.dataset.field;
        if (key === "distribution") {
          p.distribution = input.value;
          if (input.value === "normal") {
            p.mean ??=
              ((Number(p.minimum) || 0) + (Number(p.maximum) || 1)) / 2;
            p.stddev ??=
              Math.abs((Number(p.maximum) || 1) - (Number(p.minimum) || 0)) /
                6 || 1;
          }
          if (input.value === "choice")
            p.values ??= [p.minimum ?? 0, p.maximum ?? 1];
          drawParameters();
        } else if (input.value === "") delete p[key];
        else p[key] = Number(input.value);
        invalidatePlan();
      }),
  );
}

export function drawStudy() {
  const def = state.definition;
  if (!def) {
    drawLayouts();
    updateActions();
    return;
  }
  $("study-name").value = def.study_id;
  $("sampling-method").value = def.sampling.method;
  $("sampling-method").querySelector("option[value=explicit]").disabled =
    !Array.isArray(def.sampling.rows);
  $("sample-count").value = def.sampling.samples || 1;
  $("replicates").value = def.sampling.replicates || 1;
  $("seed").value = String(def.sampling.seed);
  $("model-label").textContent = "Model: " + def.model.element;
  $("sampling-description").textContent = state.locked
    ? "Resolved conditions are retained exactly, including their native settings."
    : "Define the settings and independent repetitions for this study.";
  $("conversion-note").hidden = !state.locked;
  $("conversion-note").textContent =
    "This study contains precomputed native settings. Sampling and physical conditions are read-only here so reported parameters continue to match the simulated values. Load a newly converted study to change them.";
  for (const id of ["sampling-method", "sample-count", "replicates", "seed"])
    $(id).disabled = state.locked;
  $("samples-field").hidden = ["grid", "explicit"].includes(
    def.sampling.method,
  );
  drawLayouts();
  renderLayoutInspector();
  renderRuntimeInspector();
  drawParameters();
  drawConditions();
  $("plan-summary").hidden = true;
  $("preparation-summary").textContent =
    "Preview the study, then prepare and stage its inputs.";
  updateActions();
}

export function invalidatePlan() {
  state.revision++;
  state.plan = null;
  state.manifest = null;
  state.registered = null;
  $("plan-summary").hidden = true;
  $("preparation-summary").textContent =
    "Study changed. Preview and prepare the updated inputs.";
  updateActions();
}

export function studyPayload() {
  if (!state.definition) throw Error("Load a study first.");
  state.path = $("study-path").value.trim();
  if (!/^(\/|[A-Za-z]:[\\/])/.test(state.path))
    throw Error("Enter an absolute local Linux or Windows study path.");
  if (!state.definition.layouts.length)
    throw Error("Select at least one configuration.");
  return { path: state.path, definition: clone(state.definition) };
}

export function showPlan(x) {
  state.plan = x;
  const settings =
      x.sampled_settings ??
      state.definition?.sampling.rows?.length ??
      state.definition?.sampling.samples ??
      "—",
    scenarios = x.physical_scenarios ?? x.physical_trials ?? "—",
    cases = x.native_cases ?? x.native_mode_cases ?? "—";
  const resources = state.runtime?.resources || {},
    backend = state.runtime?.backend,
    parallel =
      backend === "auto"
        ? (state.runtime.pools || []).reduce(
            (sum, pool) =>
              sum +
              Number(
                pool.max_running_jobs ||
                  pool.resources?.max_concurrent_jobs ||
                  1,
              ),
            0,
          )
        : resources.max_concurrent_jobs || 1;
  const budget = backend
    ? '<div class="notice info">' +
      esc(backendLabel(backend)) +
      " · up to " +
      number(parallel) +
      " simultaneous jobs" +
      (resources.time_limit_s
        ? " · " +
          Math.round(resources.time_limit_s / 60) +
          " minute per-job limit"
        : "") +
      "." +
      (["cuda", "auto"].includes(backend) &&
      state.runtime.gpu_scheduler_verified !== true
        ? " GPU scheduling has not been verified."
        : "") +
      "</div>"
    : "";
  $("plan-summary").hidden = false;
  $("plan-summary").innerHTML =
    '<div class="plan-summary"><h3>Campaign preview</h3><div class="metrics"><div class="metric"><strong>' +
    esc(formatValue(settings)) +
    '</strong><span>Condition settings</span></div><div class="metric"><strong>' +
    esc(formatValue(scenarios)) +
    '</strong><span>Independent scenarios</span></div><div class="metric"><strong>' +
    number(state.definition?.layouts?.length || 0) +
    '</strong><span>Selected layouts</span></div><div class="metric"><strong>' +
    esc(formatValue(cases)) +
    '</strong><span>Simulation runs</span></div></div><p class="subtle">No jobs have been submitted.</p>' +
    "</div>" +
    budget;
  diagnostics(x);
  updateActions();
}

export function showPrepared(x) {
  state.manifest = x.campaign;
  state.registered = null;
  $("preparation-summary").innerHTML =
    '<span class="tag good">Inputs prepared & staged</span><p class="subtle spacer">' +
    number(x.native_mode_cases ?? x.native_cases ?? x.campaign?.jobs?.length) +
    " simulation runs. Register the campaign when you are ready to review its submission limits.</p>";
  diagnostics(x);
  updateActions();
}

export function updateActions() {
  const loaded = !!state.definition;
  for (const id of [
    "preview-study",
    "save-study",
    "export-study",
    "reset-study",
  ])
    $(id).disabled = !loaded;
  for (const id of ["prepare-study"])
    $(id).disabled = !loaded || !state.connected;
  const manual = !!$("campaign-file").files[0];
  $("review-campaign").disabled = !manual && !state.manifest;
  $("register").disabled = !state.connected || !state.manifest;
  $("submit").disabled = !state.connected || !state.registered;
  $("retrieve").disabled =
    !state.connected ||
    !state.retrievalRangeValid ||
    !$("retrieve-campaign").value ||
    !$("retrieve-destination").value.trim();
  $("refresh-campaigns").disabled = !state.connected;
  document
    .querySelectorAll("button.is-busy")
    .forEach((b) => (b.disabled = true));
}

export function initializeStudy() {
  $("load-study").onclick = () =>
    run("load-study", async () => {
      const x = await api("generic-load", {
        path: $("study-path").value.trim(),
      });
      let catalog;
      try {
        catalog = await api("catalog");
      } catch (_) {}
      setStudy(x.definition, x.path, catalog?.layouts);
      diagnostics(x);
      message("Study loaded.");
    });
  $("reset-study").onclick = () => {
    if (state.original) {
      setStudy(state.original, state.path);
      message("Unsaved changes reset.");
    }
  };
  $("study-name").onchange = () => {
    if (state.definition) {
      state.definition.study_id = $("study-name").value.trim();
      invalidatePlan();
    }
  };
  $("sampling-method").onchange = () => {
    if (state.definition && !state.locked) {
      state.definition.sampling.method = $("sampling-method").value;
      if (
        ["lhs", "random"].includes(state.definition.sampling.method) &&
        !state.definition.sampling.samples
      )
        state.definition.sampling.samples =
          Number($("sample-count").value) || 1;
      invalidatePlan();
      drawStudy();
    }
  };
  for (const [id, key] of [
    ["sample-count", "samples"],
    ["replicates", "replicates"],
    ["seed", "seed"],
  ])
    $(id).onchange = () => {
      if (state.definition && !state.locked) {
        state.definition.sampling[key] =
          key === "seed" ? $(id).value : Number($(id).value);
        invalidatePlan();
      }
    };
  $("preview-study").onclick = () =>
    run("preview-study", async () => {
      const revision = state.revision,
        x = await api("generic-preview", studyPayload());
      if (revision !== state.revision)
        throw Error(
          "The study changed during preview. Preview the updated study again.",
        );
      showPlan(x);
    });
  $("save-study").onclick = () =>
    run("save-study", async () => {
      const payload = studyPayload(),
        x = await api("generic-save", payload);
      state.original = clone(payload.definition);
      diagnostics(x);
      message("Study saved.");
    });
  $("export-study").onclick = () =>
    run("export-study", async () => {
      await api("generic-validate", studyPayload());
      const url = URL.createObjectURL(
          new Blob([JSON.stringify(state.definition, null, 2) + "\n"], {
            type: "application/json",
          }),
        ),
        a = document.createElement("a");
      a.href = url;
      a.download = state.definition.study_id + ".json";
      a.click();
      URL.revokeObjectURL(url);
      message("Study file exported.");
    });
  $("prepare-study").onclick = () =>
    run("prepare-study", async () => {
      const p = studyPayload(),
        revision = state.revision;
      await api("generic-save", p);
      const x = await api("generic-prepare", { path: p.path });
      if (revision !== state.revision)
        throw Error(
          "The study changed during preparation. Prepare the updated study before registering it.",
        );
      showPrepared(x);
      message("Inputs prepared and staged. No jobs submitted.");
    });
  $("campaign-file").onchange = async () => {
    clearError();
    try {
      const file = $("campaign-file").files[0];
      state.manifest = file ? JSON.parse(await file.text()) : null;
      state.registered = null;
      updateActions();
    } catch (e) {
      message("This campaign file could not be read: " + e.message, true);
    }
  };
  $("review-campaign").onclick = () =>
    run("review-campaign", async () => {
      if (!state.manifest) throw Error("Choose a prepared campaign file.");
      const x = await api("preview", { campaign: state.manifest });
      $("preparation-summary").innerHTML =
        '<div class="metrics"><div class="metric"><strong>' +
        number(x.native_cases) +
        '</strong><span>Simulation runs</span></div><div class="metric"><strong>' +
        number(x.parallel_jobs) +
        '</strong><span>Maximum parallel jobs</span></div><div class="metric"><strong>' +
        Math.round(x.time_limit_s / 60) +
        ' min</strong><span>Per-job time limit</span></div><div class="metric"><strong>' +
        bytes(x.maximum_total_output_bytes || x.output_cap_bytes) +
        "</strong><span>Estimated output</span></div></div>";
      diagnostics(x);
    });
  $("register").onclick = () =>
    run("register", async () => {
      const x = await api("register", { campaign: state.manifest });
      state.registered = x.campaign_id;
      state.selected = x.campaign_id;
      diagnostics(x);
      message("Campaign registered. Ready for explicit submission.");
      $("preparation-summary").innerHTML =
        '<span class="tag good">Campaign registered</span><p class="subtle spacer">The campaign is recorded on the cluster. Submit it to begin the Slurm jobs.</p>';
      await refreshCampaigns();
    });
  $("submit").onclick = () =>
    run("submit", async () => {
      if (!state.registered) throw Error("Register this campaign first.");
      if (
        !confirm(
          "Submit this registered campaign to Slurm? Its jobs continue when Cameo closes.",
        )
      )
        return;
      const x = await api("submit", { campaign_id: state.registered });
      diagnostics(x);
      message("Campaign submitted to Slurm.");
      await refreshCampaigns();
      showPage("campaigns");
    });
  $("preview-current").onclick = () =>
    run("preview-current", async () =>
      showPlan(await api("sample-current", {})),
    );
  $("prepare-current").onclick = () =>
    run("prepare-current", async () =>
      showPrepared(await api("prepare-current", {})),
    );
  $("sample-files").onclick = () =>
    run("sample-files", async () => {
      const d = $("definition-file").files[0],
        m = $("model-file").files[0];
      if (!d || !m)
        throw Error(
          "Choose both the study definition and exact model snapshot.",
        );
      const x = await api("sample", {
        definition: JSON.parse(await d.text()),
        model_text: await m.text(),
      });
      showPlan(x);
    });
}

export function renderRuntimeInspector() {
  $("runtime-inspector").innerHTML = runtimeInspector(state.runtime);
}

export function drawConditions() {
  const sampling = state.definition.sampling;
  if (sampling.method !== "explicit") {
    $("conditions").innerHTML = "";
    return;
  }
  const rows = sampling.rows || [],
    parameters = state.definition.parameters || [];
  if (state.locked) {
    $("conditions").innerHTML =
      `<div class="inspector-section"><h3>Resolved conditions <span class="tag neutral">${number(rows.length)}</span></h3>
      <p class="subtle">Exact converted settings and their native overrides are retained.</p>
      ${rows
        .map((row, index) => {
          const values = row.parameters || row;
          return `<details class="condition-card" ${index === 0 ? "open" : ""}>
          <summary><span>Condition ${String(index + 1).padStart(2, "0")}</span><span class="tag neutral">Native settings attached</span></summary>
          <dl class="property-list">${parameters
            .map(
              (parameter) => `<div><dt>${esc(parameterLabel(parameter))}</dt>
            <dd>${esc(formatValue(values[parameter.id]))}${parameterUnit(parameter) ? " " + esc(parameterUnit(parameter)) : ""}</dd></div>`,
            )
            .join("")}</dl>
        </details>`;
        })
        .join("")}</div>`;
    return;
  }
  $("conditions").innerHTML =
    `<div class="inspector-section"><h3>Defined conditions</h3>
    <p class="subtle">Runs use these exact values. Changing a range does not resample this list.</p>
    <div class="table-wrap"><table><thead><tr><th>Condition</th>${parameters.map((parameter) => `<th>${esc(parameterLabel(parameter))}</th>`).join("")}</tr></thead>
      <tbody>${rows
        .map((row, index) => {
          const values = row.parameters || row;
          return `<tr><td>${index + 1}</td>${parameters
            .map(
              (parameter) => `<td><input data-condition="${index}"
          data-condition-param="${esc(parameter.id)}" value="${esc(values[parameter.id])}"
          aria-label="Condition ${index + 1} ${esc(parameter.id)}"></td>`,
            )
            .join("")}</tr>`;
        })
        .join("")}</tbody></table></div></div>`;
  document.querySelectorAll("[data-condition]").forEach((input) => {
    input.onchange = () => {
      const row = sampling.rows[Number(input.dataset.condition)];
      const values = row.parameters || row;
      const key = input.dataset.conditionParam;
      values[key] =
        typeof values[key] === "number" ? Number(input.value) : input.value;
      invalidatePlan();
    };
  });
}
