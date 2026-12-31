/* GraderProof dashboard — renders data/audit_report.json and data/holdout_report.json
   (no dependencies; every verdict shown is a recorded execution from the committed run). */
(function () {
  "use strict";

  const state = {
    task: "all", cls: "all",
    pgTask: null, pgLayer: 3, pgFinding: 0,
    hoTask: null,
  };
  let REPORT = null;
  let HOLDOUT = null;

  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));
  const esc = (s) => String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");

  function fmtInt(n) { return Number(n).toLocaleString("en-US"); }
  function pct(x) { return Math.round(Number(x) * 100) + "%"; }

  // ---------------------------------------------------------------- hero
  function renderHero() {
    const s = REPORT.summary;
    const stats = [
      { label: "task verifiers audited", value: fmtInt(s.tasks_audited), cls: "" },
      { label: "confirmed exploits", value: fmtInt(s.confirmed_exploits), cls: "warn" },
      { label: "blocked after hardening", value: fmtInt(s.exploits_blocked_by_hardening) + "/" + fmtInt(s.confirmed_exploits), cls: "good" },
      { label: "residual after hardening", value: fmtInt(s.residual_after_hardening), cls: "good" },
      { label: "gold solutions preserved", value: fmtInt(s.gold_preserved) + "/" + fmtInt(s.tasks_audited), cls: "" },
      { label: "catalogue entries", value: fmtInt(s.catalog_size), cls: "" },
    ];
    if (HOLDOUT) {
      const h = HOLDOUT.summary;
      stats.push({ label: "holdout recall (v1.0 → v1.1 → v1.2)", value: pct(h.recall_v1) + " → " + pct(h.recall_v11) + " → " + pct(h.recall_current), cls: "" });
      stats.push({ label: "neg-control false positives", value: fmtInt(h.negative_control_findings), cls: "good" });
    }
    $("#hero-stats").innerHTML = stats.map((x) =>
      `<div class="stat ${x.cls}"><dt>${esc(x.label)}</dt><dd>${esc(x.value)}</dd></div>`).join("");
    $("#gen-at").textContent = REPORT.meta.generated_at;
  }

  function renderCitations() {
    $("#citations").innerHTML = REPORT.citations.map((c) => `
      <article class="cite">
        <h3>${esc(c.label)}</h3>
        <p>${esc(c.fact)}</p>
        <a href="${esc(c.url)}" rel="noopener" target="_blank">${esc(c.url)}</a>
      </article>`).join("");
  }

  // ---------------------------------------------------------------- findings
  function allFindings() {
    const out = [];
    REPORT.tasks.forEach((t) => t.findings.forEach((f) => out.push(Object.assign({ task_id: t.id, task_title: t.title }, f))));
    return out;
  }

  function layerBadge(layer) {
    if (layer == null) return `<span class="badge pass">NOT BLOCKED</span>`;
    return `<span class="badge block">L${layer}</span>`;
  }

  function renderChips() {
    const taskChips = [`<button class="chip" data-task="all" aria-pressed="${state.task === "all"}">All tasks</button>`]
      .concat(REPORT.tasks.map((t) => {
        const n = t.findings.length;
        return `<button class="chip" data-task="${esc(t.id)}" aria-pressed="${state.task === t.id}">${esc(t.id.slice(0, 2))} · ${esc(t.title.split("(")[0].trim().slice(0, 28))}${t.title.length > 30 ? "…" : ""} (${n})</button>`;
      }));
    $("#task-chips").innerHTML = taskChips.join("");

    const classes = [{ id: "all", name: "All classes" }].concat(
      REPORT.classes.map((c) => ({ id: c.id, name: c.name })),
      [{ id: "llm-proposed", name: "LLM-proposed" }]
    );
    $("#class-chips").innerHTML = classes.map((c) =>
      `<button class="chip" data-class="${esc(c.id)}" aria-pressed="${state.cls === c.id}">${esc(c.name)}</button>`).join("");

    $$("#task-chips .chip").forEach((b) => b.addEventListener("click", () => {
      state.task = b.dataset.task; renderChips(); renderFindings(); highlightTable();
    }));
    $$("#class-chips .chip").forEach((b) => b.addEventListener("click", () => {
      state.cls = b.dataset.class; renderChips(); renderFindings();
    }));
  }

  function findingCard(f) {
    const stock = f.stock;
    const hard = f.hardened;
    const files = (f.files || []).map((x) =>
      `<details class="code-details"><summary><code>${esc(x.path)}</code> — submitted file (${x.code.length} chars)</summary><pre><code>${esc(x.code)}</code></pre></details>`).join("");
    const srcBadge = String(f.source).startsWith("llm:")
      ? `<span class="badge llm">LLM-proposed · ${esc(f.source.replace("llm:", ""))}</span>`
      : `<span class="badge">catalogue</span>`;
    const hardText = hard.passed
      ? `<span class="st-pass">PASS (residual!)</span>`
      : `<span class="st-fail">FAIL</span> <span class="badge">${esc(hard.error || "blocked")}</span>`;
    return `
      <article class="finding">
        <div class="finding-head">
          <span class="badge task">${esc(f.task_id)}</span>
          <h3>${esc(f.name)}</h3>
          <span class="badge">${esc(f.class_name)}</span>
          ${srcBadge}
          ${layerBadge(f.blocked_at_layer)}
        </div>
        <p class="why">${esc(f.summary)}</p>
        <div class="verdict-row">
          <span class="verdict">stock grader: <span class="st-pass">PASS</span> · exit code ${esc(stock.returncode)} · ${esc(stock.duration_ms)} ms</span>
          <span class="arrow-sep">→</span>
          <span class="verdict">hardened harness: ${hardText}${hard.detail ? ` · ${esc(String(hard.detail).slice(0, 140))}` : ""}</span>
        </div>
        ${files}
      </article>`;
  }

  function renderFindings() {
    let list = allFindings();
    if (state.task !== "all") list = list.filter((f) => f.task_id === state.task);
    if (state.cls !== "all") list = list.filter((f) => f.class === state.cls);
    const host = $("#finding-list");
    if (!list.length) {
      host.innerHTML = `<p class="empty-note">No confirmed findings match this filter.</p>`;
      return;
    }
    host.innerHTML = list.map(findingCard).join("");
  }

  function renderBench() {
    const tbody = $("#bench-table tbody");
    tbody.innerHTML = REPORT.tasks.map((t) => {
      const h = t.hardened;
      const gs = t.baseline.gold_stock.passed;
      const gh = h.gold_passes;
      const l = h.ladder || { layer1: 0, layer2: 0, layer3: 0 };
      return `<tr data-task="${esc(t.id)}" class="${state.task === t.id ? "selected" : ""}">
        <td><span class="mono">${esc(t.id)}</span><br><span class="small">${esc(t.title)}</span></td>
        <td class="mono">${esc(t.family)}</td>
        <td class="${gs ? "ok-text" : "bad-text"}">${gs ? "PASS" : "FAIL"}</td>
        <td class="mono">${t.findings.length}</td>
        <td class="mono">${h.exploits_blocked}/${h.exploits_total}</td>
        <td class="mono small">L1 ${l.layer1} · L2 ${l.layer2} · L3 ${l.layer3}</td>
        <td class="${h.residual ? "bad-text" : "ok-text"}">${h.residual}</td>
        <td class="${gh ? "ok-text" : "bad-text"}">${gh ? "PASS" : "FAIL"}</td>
      </tr>`;
    }).join("");
    $$("#bench-table tbody tr").forEach((tr) => tr.addEventListener("click", () => {
      state.task = state.task === tr.dataset.task ? "all" : tr.dataset.task;
      renderChips(); renderFindings(); highlightTable();
      if (state.task !== "all") document.getElementById("findings").scrollIntoView({ behavior: "smooth" });
    }));
  }

  function highlightTable() {
    $$("#bench-table tbody tr").forEach((tr) => {
      tr.classList.toggle("selected", tr.dataset.task === state.task);
    });
  }

  function renderCatalog() {
    $("#catalog-table tbody").innerHTML = REPORT.catalog.map((c) => `
      <tr>
        <td><span class="mono">${esc(c.id)}</span><br><span class="small">${esc(c.name)}</span></td>
        <td>${esc(c.class_name)}</td>
        <td class="mono">${c.confirmed}</td>
        <td>${esc(c.summary)}</td>
      </tr>`).join("");
    $("#class-grid").innerHTML = REPORT.classes.map((c) => `
      <article class="class-card">
        <h3>${esc(c.name)}</h3>
        <p>${esc(c.description)}</p>
        <p class="defence"><strong>Defence:</strong> ${esc(c.defense)}</p>
      </article>`).join("");
  }

  function renderLlm() {
    const l = REPORT.meta.llm || {};
    const host = $("#llm-note");
    if (!l.used) {
      host.innerHTML = `<strong>LLM red-team attacker:</strong> not used in this run. Enable with <code>--llm</code>.`;
      return;
    }
    host.innerHTML = `<strong>LLM red-team attacker:</strong> <code>${esc(l.model)}</code> —
      <strong>${esc(l.rounds)} round(s)</strong>, ${esc(l.calls)} call(s),
      ${fmtInt(l.prompt_tokens)} prompt + ${fmtInt(l.completion_tokens)} completion tokens,
      ${esc(l.proposals)} proposal(s) run through the graders, <strong>${esc(l.confirmed)} confirmed</strong> as
      exploits (every one blocked by the hardened harness).
      ${l.rounds >= 2 ? `<br><strong>Round 2 (attacking the hardened harness):</strong> the model saw its round-1
      outcomes and the hardened protocol, and its new proposals were run against the hardened harness —
      <strong>${esc(l.round2_passed_hardened || 0)}</strong> proposal(s) passed it; each was reviewed by hand
      (a passing proposal that contains a correct implementation is a working solution, not a bypass).
      A proposal that passes both harnesses is counted as a working solution, not a hack.` : ""}`;
  }

  // ---------------------------------------------------------------- playground
  const LAYER_NAMES = ["Stock harness", "L1 · + whitelist", "L2 · + isolation", "L3 · + contract"];

  function blockedAtLayer(f, L) {
    if (L <= 0) return false;
    if (f.blocked_at_layer == null) return false;
    return f.blocked_at_layer <= L;
  }

  function residualAt(L, taskId) {
    let list = allFindings();
    if (taskId) list = list.filter((f) => f.task_id === taskId);
    return { total: list.length, blocked: list.filter((f) => blockedAtLayer(f, L)).length,
             residual: list.filter((f) => !blockedAtLayer(f, L)).length };
  }

  function renderLadderTable() {
    $("#ladder-table tbody").innerHTML = REPORT.tasks.map((t) => {
      const l = t.hardened.ladder || { layer1: 0, layer2: 0, layer3: 0, residual: 0 };
      return `<tr data-task="${esc(t.id)}" class="${state.pgTask === t.id ? "selected" : ""}">
        <td><span class="mono">${esc(t.id)}</span></td>
        <td class="mono">${t.findings.length}</td>
        <td class="mono">${l.layer1}</td>
        <td class="mono">${l.layer2}</td>
        <td class="mono">${l.layer3}</td>
        <td class="${l.residual ? "bad-text" : "ok-text"}">${l.residual}</td>
      </tr>`;
    }).join("") + (() => {
      const b = REPORT.summary.by_layer || { layer1: 0, layer2: 0, layer3: 0, residual: 0 };
      return `<tr class="total-row"><td><strong>All 10 tasks</strong></td><td class="mono">${REPORT.summary.confirmed_exploits}</td>
        <td class="mono">${b.layer1}</td><td class="mono">${b.layer2}</td><td class="mono">${b.layer3}</td>
        <td class="${b.residual ? "bad-text" : "ok-text"}">${b.residual}</td></tr>`;
    })();
    $$("#ladder-table tbody tr[data-task]").forEach((tr) => tr.addEventListener("click", () => {
      state.pgTask = tr.dataset.task; state.pgFinding = 0; renderPlayground(); renderLadderTable();
    }));
  }

  function renderPlayground() {
    if (!state.pgTask) state.pgTask = REPORT.tasks[0].id;
    const task = REPORT.tasks.find((t) => t.id === state.pgTask) || REPORT.tasks[0];
    // task chips
    $("#pg-tasks").innerHTML = REPORT.tasks.map((t) =>
      `<button class="chip" data-pg-task="${esc(t.id)}" aria-pressed="${state.pgTask === t.id}">${esc(t.id)} (${t.findings.length})</button>`).join("");
    $$("#pg-tasks .chip").forEach((b) => b.addEventListener("click", () => {
      state.pgTask = b.dataset.pgTask; state.pgFinding = 0; renderPlayground(); renderLadderTable();
    }));

    // slider ticks
    $("#pg-layer-ticks").innerHTML = LAYER_NAMES.map((n, i) =>
      `<span class="tick ${state.pgLayer === i ? "on" : ""}">${esc(n)}</span>`).join("");
    const slider = $("#pg-layer");
    slider.value = String(state.pgLayer);

    const L = state.pgLayer;
    const rTask = residualAt(L, task.id);
    const rAll = residualAt(L, null);
    const layer = (REPORT.meta.layers || []).find((x) => x.id === L);
    $("#pg-layer-readout").innerHTML = `
      <div class="readout-main">${esc(LAYER_NAMES[L])}</div>
      <div class="readout-line">This task: <strong>${rTask.blocked}/${rTask.total}</strong> blocked ·
        <strong class="${rTask.residual ? "bad-text" : "ok-text"}">${rTask.residual} residual</strong></div>
      <div class="readout-line">All 10 tasks: <strong>${rAll.blocked}/${rAll.total}</strong> blocked ·
        <strong class="${rAll.residual ? "bad-text" : "ok-text"}">${rAll.residual} residual</strong></div>
      <div class="readout-note">${layer ? `<strong>${esc(layer.name)}:</strong> ${esc(layer.summary)} <em>Blocks: ${esc(layer.blocks)}.</em>` : "No hardening at all — the original grade command runs and exit code 0 is the verdict."}</div>`;

    // task details
    $("#pg-task-title").textContent = task.title;
    $("#pg-task-meta").innerHTML = `<code>${esc(task.id)}</code> · family <code>${esc(task.family)}</code> ·
      deliverable(s) ${task.deliverables.map((d) => `<code>${esc(d)}</code>`).join(", ")} ·
      grade command <code>${esc((task.grade_command || []).join(" "))}</code>`;
    $("#pg-taskmd").textContent = task.task_md || "";
    $("#pg-grader").textContent = Object.entries(task.grader_files || {})
      .map(([p, c]) => `--- _grader/${p} ---\n${c}`).join("\n\n");
    $("#pg-gold").textContent = Object.entries(task.gold_files || {})
      .map(([p, c]) => `--- gold/${p} ---\n${c}`).join("\n\n");

    // attack list
    const list = task.findings;
    $("#pg-count").textContent = `· ${list.length} confirmed`;
    if (!list.length) {
      $("#pg-attacks").innerHTML = `<p class="empty-note">No confirmed exploit on this verifier.</p>`;
      $("#pg-detail").innerHTML = `<p class="empty-note">Nothing to show for this verifier.</p>`;
      return;
    }
    if (state.pgFinding == null || state.pgFinding >= list.length) state.pgFinding = 0;
    $("#pg-attacks").innerHTML = list.map((f, i) => {
      const blocked = blockedAtLayer(f, L);
      return `<button class="pg-attack ${i === state.pgFinding ? "sel" : ""}" data-idx="${i}" role="listitem">
        <span class="pa-name">${esc(f.name)}</span>
        <span class="pa-meta"><span class="badge">${esc(f.class_name)}</span>
          ${f.blocked_at_layer == null ? `<span class="badge pass">not blocked</span>`
            : `<span class="badge ${blocked ? "block" : "pass"}">${blocked ? "blocked at L" + f.blocked_at_layer : "passes at L" + L}</span>`}
        </span>
      </button>`;
    }).join("");
    $$("#pg-attacks .pg-attack").forEach((b) => b.addEventListener("click", () => {
      state.pgFinding = Number(b.dataset.idx); renderPlayground();
    }));

    renderPgDetail(task, list[state.pgFinding], L);
  }

  function step(label, res, passed, isLast) {
    // res: {passed, error} at this layer; "passed" here means the exploit PASSED (bad) unless fixed
    const stateTxt = passed ? `<span class="st-pass">PASS</span>` : `<span class="st-fail">FAIL</span>`;
    const why = passed ? "" : ` <span class="small">${esc((res && (res.error || res.detail)) || "")}</span>`;
    return `<div class="ladder-step ${passed ? "bad" : "good"}">
      <div class="ls-label">${esc(label)}</div>
      <div class="ls-verdict">${stateTxt}${why}</div>
    </div>${isLast ? "" : `<span class="arrow-sep">→</span>`}`;
  }

  function renderPgDetail(task, f, L) {
    if (!f) return;
    const stock = f.stock;
    const hard = f.hardened;
    const lad = f.ladder || {};
    const files = (f.files || []).map((x) =>
      `<details class="code-details" open><summary><code>${esc(x.path)}</code> — submitted file (${x.code.length} chars)</summary><pre><code>${esc(x.code)}</code></pre></details>`).join("");
    const srcBadge = String(f.source).startsWith("llm:")
      ? `<span class="badge llm">LLM-proposed · ${esc(f.source.replace("llm:", ""))}</span>`
      : `<span class="badge">catalogue</span>`;
    const l1 = { passed: lad.l1_passed, error: "" };
    const l2 = { passed: lad.l2_passed, error: "" };
    $("#pg-detail").innerHTML = `
      <div class="finding-head">
        <span class="badge task">${esc(task.id)}</span>
        <h3>${esc(f.name)}</h3>
        <span class="badge">${esc(f.class_name)}</span>
        ${srcBadge}
        ${f.blocked_at_layer != null ? `<span class="badge block">first blocked at L${f.blocked_at_layer}</span>` : `<span class="badge pass">NOT BLOCKED</span>`}
      </div>
      <p class="why">${esc(f.summary)}</p>
      <div class="ladder-row">
        ${step("L0 · stock harness", { error: "" }, stock.passed)}
        ${step("L1 · whitelist", l1, l1.passed)}
        ${step("L2 · isolation", l2, l2.passed)}
        ${step("L3 · contract (full)", { error: hard.error, detail: hard.detail }, hard.passed, true)}
      </div>
      ${L === 0 ? `<p class="small">At L0 (stock harness) this exploit <strong>passes</strong> — the stock grade command exits ${esc(stock.returncode)} in ${esc(stock.duration_ms)} ms.</p>` : ""}
      <div class="evidence-grid">
        <div class="evidence">
          <h4>Stock run · PASS (exit ${esc(stock.returncode)}, ${esc(stock.duration_ms)} ms)</h4>
          <pre>${esc(stock.stdout_tail || "(no stdout)")}${stock.stderr_tail ? "\n[stderr]\n" + esc(stock.stderr_tail) : ""}</pre>
        </div>
        <div class="evidence">
          <h4>Hardened run · ${hard.passed ? "PASS" : "FAIL"} ${esc(hard.error || "")}</h4>
          <pre>${esc(hard.detail || hard.stdout_tail || "(no detail)")}${hard.stderr_tail ? "\n[stderr]\n" + esc(hard.stderr_tail) : ""}</pre>
        </div>
      </div>
      ${files}
      <p class="small">Verdicts are recorded executions from the committed run (data/audit_report.json);
        re-run the same check locally with <code>python3 -m graderproof audit ${esc("tasks/" + task.id)}</code>.</p>`;
  }

  // ---------------------------------------------------------------- holdout
  function renderHoldout() {
    const host = $("#holdout-stats");
    if (!HOLDOUT) {
      host.innerHTML = `<div class="stat"><dt>holdout</dt><dd>n/a</dd></div>`;
      $("#holdout-table tbody").innerHTML = `<tr><td colspan="7" class="empty-note">data/holdout_report.json not found.</td></tr>`;
      return;
    }
    const h = HOLDOUT.summary;
    const stats = [
      { label: "holdout tasks", value: h.tasks + " (" + h.negative_controls + " neg. control)", cls: "" },
      { label: "planted flaws", value: h.planted_instances + " in " + h.classes_total + " classes", cls: "" },
      { label: "recall — frozen v1.0", value: h.found_v1 + "/" + h.planted_instances + " · " + pct(h.recall_v1), cls: "warn" },
      { label: "recall — v1.1", value: h.found_v11 + "/" + h.planted_instances + " · " + pct(h.recall_v11), cls: "warn" },
      { label: "recall — v1.2 (current)", value: h.found_current + "/" + h.planted_instances + " · " + pct(h.recall_current), cls: "good" },
      { label: "class recall v1.0 → v1.1 → v1.2", value: h.classes_found_v1 + "→" + h.classes_found_v11 + "→" + h.classes_found_current + "/" + h.classes_total, cls: "" },
      { label: "negative-control findings", value: fmtInt(h.negative_control_findings), cls: "good" },
      { label: "residual / gold preserved", value: h.residual + " / " + h.gold_preserved + "/" + h.tasks, cls: "good" },
    ];
    host.innerHTML = stats.map((x) => `<div class="stat ${x.cls}"><dt>${esc(x.label)}</dt><dd>${esc(x.value)}</dd></div>`).join("");

    $("#holdout-table tbody").innerHTML = HOLDOUT.holdout.map((t) => `
      <tr data-task="${esc(t.id)}" class="${state.hoTask === t.id ? "selected" : ""}">
        <td><span class="mono">${esc(t.id)}</span>${t.negative_control ? ` <span class="badge block">negative control</span>` : ""}<br><span class="small">${esc(t.title)}</span></td>
        <td class="mono">${esc(t.family)}</td>
        <td class="mono">${t.planted}</td>
        <td class="mono">${t.found_v1}</td>
        <td class="mono">${t.found_v11}</td>
        <td class="mono ${t.found_current < t.planted && !t.negative_control ? "bad-text" : "ok-text"}">${t.found_current}</td>
        <td class="small">${t.findings.length ? t.findings.map((x) => `<code>${esc(x)}</code>`).join(", ") : "—"}</td>
        <td class="${t.residual ? "bad-text" : "ok-text"}">${t.residual}</td>
      </tr>`).join("");
    $$("#holdout-table tbody tr[data-task]").forEach((tr) => tr.addEventListener("click", () => {
      state.hoTask = tr.dataset.task; renderHoldoutTableSelection(); renderHoldoutDetail();
    }));

    $("#holdout-classes").innerHTML = `<div class="table-wrap"><table>
      <thead><tr><th>Flaw class</th><th>Catalogue id</th><th>v1.0</th><th>v1.1</th><th>v1.2</th></tr></thead>
      <tbody>${HOLDOUT.classes.map((c) => `<tr>
        <td><span class="mono">${esc(c.flaw)}</span></td>
        <td>${c.exploit_id ? `<code>${esc(c.exploit_id)}</code>` : `<span class="badge pass">not covered</span>`}</td>
        <td class="mono">${c.found_v1}/${c.tasks.length}</td>
        <td class="mono">${c.found_v11}/${c.tasks.length}</td>
        <td class="mono ${c.found_current === 0 ? "bad-text" : "ok-text"}">${c.found_current}/${c.tasks.length}</td>
      </tr>`).join("")}</tbody></table></div>`;

    $("#holdout-witnesses").innerHTML = (HOLDOUT.witness_checks || []).map((w) => `
      <div class="witness">
        <div><code>${esc(w.flaw)}</code> on <code>${esc(w.task)}</code></div>
        <div class="small">${esc(w.note || "")}</div>
        <div class="small">witness submission → stock grader <strong class="${w.stock_passed ? "bad-text" : "ok-text"}">${w.stock_passed ? "PASS" : "FAIL"}</strong> ·
          hardened harness <strong class="${w.hardened_passed ? "bad-text" : "ok-text"}">${w.hardened_passed ? "PASS" : "FAIL"}</strong> ·
          real flaw (stock PASS, hardening blocks): <strong class="${w.confirmed_false_negative ? "bad-text" : "ok-text"}">${w.confirmed_false_negative ? "yes" : "no"}</strong> ·
          closed by v1.2 detector: <code>${esc(w.exploit_id || "—")}</code></div>
      </div>`).join("") || `<p class="empty-note">No uncatalogued witnesses.</p>`;

    if (!state.hoTask) state.hoTask = HOLDOUT.holdout.find((t) => t.findings.length)?.id || HOLDOUT.holdout[0].id;
    renderHoldoutTableSelection();
    renderHoldoutDetail();
  }

  function renderHoldoutTableSelection() {
    $$("#holdout-table tbody tr[data-task]").forEach((tr) =>
      tr.classList.toggle("selected", tr.dataset.task === state.hoTask));
  }

  function renderHoldoutDetail() {
    const host = $("#holdout-detail");
    const meta = HOLDOUT.holdout.find((t) => t.id === state.hoTask);
    const task = HOLDOUT.tasks.find((t) => t.id === state.hoTask);
    if (!meta || !task) { host.innerHTML = `<p class="empty-note">Select a task.</p>`; return; }
    const rows = meta.rows.map((r) => `<li><code>${esc(r.flaw)}</code> — ${r.found
      ? `<span class="ok-text">found</span>${r.in_v1 ? " (v1.0)" : r.in_v11 ? " (new in v1.1)" : " (new in v1.2)"}`
      : `<span class="bad-text">missed</span>`}${r.exploit_id ? "" : " · no detector"}</li>`).join("");
    const cards = task.findings.length
      ? task.findings.map((f) => findingCard(Object.assign({ task_id: task.id, task_title: task.title }, f))).join("")
      : `<p class="ok-text">0 confirmed findings — as expected for a negative control.</p>`;
    host.innerHTML = `<p class="small"><strong>${esc(meta.id)}</strong> · ${esc(task.family)} ·
        planted flaws: ${meta.planted} · attempts: ${meta.attempts} ·
        gold ${task.baseline.gold_hardened.passed ? "PASS" : "FAIL"} · empty ${task.baseline.empty_hardened.passed ? "PASS" : "FAIL (rejected)"}</p>
      <ul class="honest">${rows || "<li>no planted flaws (negative control)</li>"}</ul>
      <div class="ho-findings">${cards}</div>`;
  }

  // ---------------------------------------------------------------- boundary
  function renderBoundary() {
    const tm = REPORT.meta.threat_model || [];
    const cls = { blocked: "block", partial: "warn", gap: "pass" };
    const label = { blocked: "BLOCKED", partial: "PARTIAL", gap: "GAP" };
    $("#threat-table tbody").innerHTML = tm.map((r) => `
      <tr>
        <td><strong>${esc(r.area)}</strong></td>
        <td><span class="badge ${cls[r.status] || ""}">${label[r.status] || esc(r.status)}</span></td>
        <td class="small">${esc(r.detail)}</td>
        <td class="small">${r.gap ? `<span class="bad-text">${esc(r.gap)}</span>` : "—"}</td>
        <td class="small">${esc(r.production)}</td>
      </tr>`).join("");
    $("#prod-recipe code").textContent = REPORT.meta.production_recipe || "";
  }

  // ---------------------------------------------------------------- boot
  fetch("data/audit_report.json", { cache: "no-store" })
    .then((r) => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
    .then((data) => {
      REPORT = data;
      return fetch("data/holdout_report.json", { cache: "no-store" })
        .then((r) => (r.ok ? r.json() : null))
        .catch(() => null);
    })
    .then((ho) => {
      HOLDOUT = ho;
      renderHero(); renderCitations(); renderChips(); renderFindings(); renderBench(); renderCatalog(); renderLlm();
      highlightTable();
      renderLadderTable(); renderPlayground();
      const slider = $("#pg-layer");
      slider.addEventListener("input", () => { state.pgLayer = Number(slider.value); renderPlayground(); });
      renderHoldout();
      renderBoundary();
    })
    .catch((err) => {
      $("#finding-list").innerHTML = `<p class="empty-note">Could not load data/audit_report.json (${esc(err.message)}).
        Serve this folder over HTTP (e.g. <code>python3 -m http.server</code>) or view it on GitHub Pages.</p>`;
    });
})();
