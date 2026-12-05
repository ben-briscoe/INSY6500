import { esc, number, bytes, pretty } from "./dom.js";

export function backendLabel(backend) {
  return (
    { auto: "Automatic GPU + CPU", cuda: "GPU / CUDA", cpu: "CPU" }[backend] ||
    "Not assigned"
  );
}

function duration(seconds) {
  if (!(seconds > 0)) return "Unspecified";
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.ceil((seconds % 3600) / 60);
  return [hours ? `${hours} ${hours === 1 ? "hour" : "hours"}` : "", minutes ? `${minutes} ${minutes === 1 ? "minute" : "minutes"}` : ""].filter(Boolean).join(" ");
}

function resourceDetails(resources = {}, { caps = {}, stageOut, affinity } = {}) {
  return `<dl class="property-list">
    <div><dt>Simultaneous runs</dt><dd>${number(resources.max_running_jobs ?? resources.max_concurrent_jobs ?? 1)}</dd></div>
    <div><dt>Reserved CPUs per run</dt><dd>${number(resources.cpus_per_task)}</dd></div>
    ${affinity?.threads ? `<div><dt>Compute threads per run</dt><dd>${number(affinity.threads)}</dd></div>` : ""}
    <div><dt>Memory per run</dt><dd>${resources.memory_mb ? bytes(resources.memory_mb * 1024 ** 2) : "Unspecified"}</dd></div>
    ${resources.minimum_gpu_memory_mb ? `<div><dt>Minimum GPU memory</dt><dd>${bytes(resources.minimum_gpu_memory_mb * 1024 ** 2)}</dd></div>` : ""}
    ${resources.nodes?.length ? `<div><dt>Eligible machines</dt><dd>${esc(resources.nodes.join(", "))}</dd></div>` : ""}
    ${caps.timeout_s ? `<div><dt>Simulation time ceiling</dt><dd>${duration(caps.timeout_s)}</dd></div>` : ""}
    <div><dt>Slurm time ceiling</dt><dd>${duration(resources.time_limit_s)}</dd></div>
    ${stageOut ? `<div><dt>Time reserved to save results</dt><dd>${duration(stageOut)}</dd></div>` : ""}
    ${caps.max_output_bytes ? `<div><dt>Estimated output per run</dt><dd>${bytes(caps.max_output_bytes)}</dd></div>` : ""}
  </dl>`;
}

export function runtimeInspector(runtime) {
  if (!runtime)
    return '<p class="subtle">Execution limits are not available from this catalog.</p>';
  const pools = Array.isArray(runtime.pools) ? runtime.pools : [];
  return `<div class="inspector-section"><h3>Compute resources</h3>
    <span class="tag neutral">${esc(backendLabel(runtime.backend))}</span>
    ${runtime.backend === "auto" ? '<p class="subtle spacer">Uses eligible GPUs and available CPU capacity. Each job runs one simulation and then releases its resources.</p>' : ""}
    ${
      pools.length
        ? pools
            .map(
              (
                pool,
              ) => `<details class="condition-card" open><summary><span>${esc(pool.label || pretty(pool.id))}</span><span class="tag neutral">${esc(backendLabel(pool.backend))}</span></summary>
      ${resourceDetails({ ...pool.resources, max_running_jobs: pool.max_running_jobs }, { caps: { ...runtime.caps, ...pool.caps }, stageOut: pool.stage_out_s ?? 120, affinity: pool.native_affinity })}
      ${pool.allowed_gpu_names?.length ? `<p class="subtle">Compatible GPUs: ${esc(pool.allowed_gpu_names.join(", "))}</p>` : ""}</details>`,
            )
            .join("")
        : resourceDetails(runtime.resources, { caps: runtime.caps })
    }
    ${["cuda", "auto"].includes(runtime.backend) && runtime.gpu_scheduler_verified !== true ? '<div class="notice">GPU scheduling has not been verified for this connection profile.</div>' : ""}
  </div>`;
}

export function executionSummary(campaign) {
  const execution = campaign.execution;
  if (!execution) return "";
  const dispatcher = execution.dispatcher || {};
  const counts = campaign.backend_counts || execution.backend_counts || {};
  return `<div class="inspector-section"><h3>Compute usage</h3>
    <dl class="property-list"><div><dt>Mode</dt><dd>${esc(backendLabel(execution.mode))}</dd></div>
    ${dispatcher.state ? `<div><dt>Dispatcher</dt><dd>${esc(pretty(dispatcher.state))}</dd></div>` : ""}
    ${
      Object.keys(counts).length
        ? Object.entries(counts)
            .map(
              ([backend, count]) =>
                `<div><dt>${esc(backendLabel(backend))} runs</dt><dd>${number(typeof count === "number" ? count : count.completed || 0)}</dd></div>`,
            )
            .join("")
        : ""
    }
    </dl>${(execution.pools || []).map((pool) => `<div class="status-count">${esc(pool.label || pretty(pool.id))}: ${number(pool.running || 0)} running · ${number(pool.pending || 0)} queued</div>`).join("")}
    ${dispatcher.error ? `<p class="notice error">${esc(dispatcher.error)}</p>` : ""}
  </div>`;
}

export function caseCompute(record) {
  const backend = record.backend;
  return `${esc(backendLabel(backend))}${record.pool_id ? `<div class="subtle">${esc(pretty(record.pool_id))}</div>` : ""}${record.hostname ? `<div class="identity">${esc(record.hostname)}</div>` : ""}${record.gpu_name ? `<div class="subtle">${esc(record.gpu_name)}</div>` : ""}`;
}
