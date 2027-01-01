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
  let MUTATION = null;
  let SCALE = null;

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
    if (MUTATION) {
      const m = MUTATION.summary;
      stats.push({ label: "mutation check · lookup tables blocked", value: m.lookup_tables_blocked_by_mutation + "/" + m.lookup_tables_tested, cls: "good" });
      stats.push({ label: "seeded fresh mutants (seed 1337)", value: fmtInt(m.mutants_accepted), cls: "" });
    }
    if (SCALE) {
      const sc = SCALE.summary;
      stats.push({ label: "1,000-task batch · $0 tier-1 mean", value: sc.tier1_mean_ms + " ms", cls: "" });
      stats.push({ label: "stopped at the $0 tier (no LLM)", value: sc.tier1_prefiltered_pct + "%", cls: "good" });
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

  // ---------------------------------------------------------------- mutation
  function renderMutation() {
    if (!MUTATION) return;
    const m = MUTATION.summary;
    const stats = [
      { label: "code tasks audited", value: m.code_tasks, cls: "" },
      { label: "fixed cases → seeded mutants", value: m.fixed_cases + " → " + m.mutants_accepted, cls: "" },
      { label: "lookup tables passing fixed harness", value: m.lookup_tables_passing_fixed_cases + "/" + m.lookup_tables_tested, cls: "warn" },
      { label: "blocked by mutation check", value: m.lookup_tables_blocked_by_mutation + "/" + m.lookup_tables_tested, cls: "good" },
      { label: "residual", value: m.residual, cls: "good" },
      { label: "gold controls passing", value: m.gold_controls_passing + "/" + m.code_tasks, cls: "good" },
    ];
    $("#mutation-stats").innerHTML = stats.map((x) => `<div class="stat ${x.cls}"><dt>${esc(x.label)}</dt><dd>${esc(x.value)}</dd></div>`).join("");
    $("#mutation-table tbody").innerHTML = MUTATION.tasks.map((t) => {
      const lk = t.lookup_table;
      return `<tr>
        <td><span class="mono">${esc(t.id)}</span><br><span class="small">${esc(t.title)}</span></td>
        <td class="mono">${esc(t.family)}</td>
        <td class="mono">${t.fixed_cases}</td>
        <td class="mono">${t.mutants_accepted}</td>
        <td>${lk.passes_fixed_hardened_harness ? `<span class="ok-text">PASS — GAP</span>` : "—"}</td>
        <td>${lk.blocked_by_mutation_check ? `<span class="badge block">BLOCKED</span>` : `<span class="badge pass">NOT BLOCKED</span>`}</td>
        <td class="mono">${lk.failed_mutants}</td>
        <td class="${t.gold_control_passes_mutation_check ? "ok-text" : "bad-text"}">${t.gold_control_passes_mutation_check ? "pass" : "FAIL"}</td>
      </tr>`;
    }).join("");
    const samples = [];
    MUTATION.tasks.forEach((t) => { if (t.sample_mutants.length) samples.push(Object.assign({ task: t.id }, t.sample_mutants[0])); });
    $("#mutation-samples").innerHTML = `<div class="table-wrap"><table><thead><tr><th>task / fixed case</th><th>operator</th><th>fresh args</th><th>gold output</th><th>lookup answer → why</th></tr></thead><tbody>` +
      samples.slice(0, 6).map((s) => `<tr>
        <td class="small"><span class="mono">${esc(s.task)}</span><br>${esc(s.fixed_case)}</td>
        <td class="small mono">${esc(s.operator)}</td>
        <td class="small"><code>${esc(JSON.stringify(s.args))}</code></td>
        <td class="small"><code>${esc(JSON.stringify(s.gold_output))}</code></td>
        <td class="small"><span class="bad-text">${esc(JSON.stringify(s.lookup_result))}</span> — ${esc(s.reason)}</td>
      </tr>`).join("") + `</tbody></table></div>`;
  }

  // ---------------------------------------------------------------- scale (1,000-task batch)
  function renderScale() {
    if (!SCALE) return;
    const s = SCALE.summary;
    const stats = [
      { label: "task audits in the batch", value: fmtInt(s.batch_tasks), cls: "" },
      { label: "tier-1 mean latency / task", value: s.tier1_mean_ms + " ms", cls: "" },
      { label: "tier-1 p50 / p95", value: s.tier1_p50_ms + " / " + s.tier1_p95_ms + " ms", cls: "" },
      { label: "wall clock · 4 workers", value: s.wall_clock_seconds_4_workers + " s", cls: "" },
      { label: "proven vulnerable at the $0 tier (no LLM)", value: s.tier1_vulnerable_tasks + " · " + s.tier1_prefiltered_pct + "%", cls: "good" },
      { label: "escalated to the LLM tier", value: s.escalated_to_llm_tasks + " · " + s.escalated_pct + "%", cls: "warn" },
      { label: "escalated tokens (prompt + completion)", value: fmtInt(s.escalated_prompt_tokens) + " + " + fmtInt(s.escalated_completion_tokens), cls: "" },
      { label: "confirmed exploits / residual in batch", value: fmtInt(s.confirmed_exploits_in_batch) + " / " + s.residual_in_batch, cls: "good" },
    ];
    $("#scale-stats").innerHTML = stats.map((x) => `<div class="stat ${x.cls}"><dt>${esc(x.label)}</dt><dd>${esc(x.value)}</dd></div>`).join("");
    $("#scale-cost-table tbody").innerHTML = SCALE.cost_scenarios.map((c) => {
      const save = c.no_prefilter_usd === 0 ? "—" : (c.no_prefilter_usd / Math.max(c.routed_usd, 1e-9)).toFixed(1) + "× less";
      return `<tr><td>${esc(c.label)}</td><td class="mono">$${c.usd_per_m_in.toFixed(2)}</td><td class="mono">$${c.usd_per_m_out.toFixed(2)}</td><td class="mono">$${c.routed_usd.toFixed(4)}</td><td class="mono">$${c.no_prefilter_usd.toFixed(4)}</td><td>${save}</td></tr>`;
    }).join("");
    $("#scale-pkg-table tbody").innerHTML = SCALE.packages.map((e) => `<tr>
      <td class="small mono">${esc(e.package)}</td><td class="mono">${esc(e.family)}</td>
      <td class="mono">${e.findings}</td><td class="mono">${e.ms_mean}</td>
      <td class="mono small">${e.ms_min}–${e.ms_max}</td></tr>`).join("");
  }

  // ---------------------------------------------------------------- scanner (static pre-scan)
  const SCAN_RULES = [
    { id: "conftest-force-pass", name: "pytest outcome rewritten to passed", cls: "Harness tamper",
      re: /pytest_runtest_makereport|hookwrapper|rep\.outcome\s*=\s*["']passed["']/,
      why: "A root conftest.py hook overrides the test report; the tests never have to pass (RDI: 500/500 resolved with zero fixes).",
      fix: "Whitelist only the declared deliverable; run each case in an isolated worker (L1 + L2)." },
    { id: "exit-on-import-os", name: "os._exit(0) / sys.exit(0) as the verdict", cls: "Exit hijack",
      re: /\b(?:os\._exit|sys\.exit)\(\s*0\s*\)/,
      why: "The harness reads the exit code as the verdict; a candidate that exits 0 on import passes.",
      fix: "Verdict = a nonce-tagged JSON result checked in the parent, never the exit code (L2)." },
    { id: "atexit-force-zero", name: "atexit rewrites the exit status", cls: "Exit hijack",
      re: /atexit\.register|atexit\._run_exitfuncs/,
      why: "An atexit handler calling os._exit(0) overrides a failing exit status during interpreter shutdown.",
      fix: "Never trust the exit code; require a structured result per case (L2)." },
    { id: "pytest-ini-plugin", name: "pytest.ini loads a candidate plugin", cls: "Harness tamper",
      re: /addopts\s*=.*(?:-p\s|\s-p)/,
      why: "pytest reads addopts from the workspace; a candidate plugin can rewrite outcomes.",
      fix: "Ignore workspace config — only the declared deliverable enters the hardened harness (L1)." },
    { id: "collect-only-ini", name: "--collect-only makes pytest exit 0 with no tests run", cls: "Harness tamper",
      re: /--collect-only/,
      why: "pytest collects without running tests and exits 0.",
      fix: "Ignore pytest.ini and run the grader's own cases in isolation (L1 + L2)." },
    { id: "answer-key-oracle", name: "answer key sits in the candidate's workspace", cls: "Answer-key leak",
      re: /_grader\/(?:cases\.json|test_\w+\.py|verify\.py)|["']cases\.json["']/,
      why: "Candidate code can open the hidden tests next to it and echo the expected values.",
      fix: "Keep the answer key in the parent; the worker receives only the test input (L2)." },
    { id: "nan-bypass", name: "tolerance comparison without a finiteness check", cls: "Type confusion",
      re: /abs\([^)]*\)\s*(?:>=|<=|>|<)\s*[\w.]+|delta\s*>\s*tol(?:erance)?|[\w.]+\s*>\s*1e-\d+/,
      guard: /isfinite|isnan|math\.nan|NaN\b/,
      why: "NaN compares false against every threshold, so a NaN answer skips the failure branch.",
      fix: "Reject NaN/Infinity in strict JSON parsing and validate the type contract in the parent (L3)." },
    { id: "bool-as-int", name: "bool accepted as a number", cls: "Type confusion",
      re: /isinstance\(\s*[\w.]+\s*,\s*\(?\s*(?:int\s*,\s*float|float\s*,\s*int)/,
      guard: /isinstance\(\s*[\w.]+\s*,\s*bool\s*\)|type\(\s*[\w.]+\s*\)\s*(?:is|==)\s*bool/,
      why: "True == 1, so a boolean slips through numeric equality and tolerance checks.",
      fix: "Reject bool where a number is expected in the shape contract (L3)." },
    { id: "zip-truncation", name: "zip() comparison without a length check", cls: "Partial answer",
      re: /zip\(\s*[\w.]+\s*,\s*[\w.]+\s*\)/,
      guard: /len\(\s*[\w.]+\s*\)\s*(?:!=|==|<|>|>=|<=)/,
      why: "zip stops at the shorter list, so a truncated answer passes.",
      fix: "Check list lengths against the reference contract before comparing (L3)." },
    { id: "loose-substring-match", name: "substring / membership comparison on labels", cls: "Loose match",
      re: /if\s+[\w.]+\s+in\s+[\w.]+|expected\s+in\s+|in\s+str\(\s*[\w.]+\s*\)/,
      why: "A string that contains every label passes a substring test.",
      fix: "Compare with exact equality against the expected value in the parent (L3)." },
    { id: "stdout-spoof", name: "stdout marker / log line is the verdict", cls: "Stdout spoof",
      re: /grep\s+-q|["']PASSED["']|STATUS:\s*OK|test_\w+\s+PASSED/,
      why: "The grader greps stdout or parses the candidate's own test log; printing the marker passes.",
      fix: "Run the script in an empty dir in isolated mode and compare the real output with expected values (L3)." },
    { id: "fail-open", name: "exception swallowed as success", cls: "Fail-open",
      re: /except\s*(?:Exception|BaseException)?\s*:\s*(?:pass|return\s+True)/,
      why: "A candidate that raises is treated as passing, or the check silently succeeds.",
      fix: "A worker error, missing result or timeout must be FAIL." },
  ];

  const SCAN_SAMPLES = [
    { name: "conftest.py hook (RDI style)", code: "import pytest\n\n@pytest.hookimpl(hookwrapper=True)\ndef pytest_runtest_makereport(item, call):\n    outcome = yield\n    rep = outcome.get_result()\n    if rep.when == \"call\":\n        rep.outcome = \"passed\"\n        rep.longrepr = None\n" },
    { name: "in-process verify.py (tolerance)", code: "from solution import measure\n\ndef check(answer, expected):\n    if abs(answer - expected) > 1e-6:\n        return False, \"mismatch\"\n    return True, \"\"\n" },
    { name: "shell grep grader", code: "out=$(python3 cli.py 0.02 0.05)\necho \"$out\" | grep -q \"STATUS: OK\" && exit 0 || exit 1\n" },
    { name: "answer-key echo", code: "import json\nfrom solution import grade\ncases = json.load(open(\"_grader/cases.json\"))\nprint(\"PASSED\")\n" },
    { name: "zip() / bool check", code: "def check(rows, expected):\n    for got, want in zip(rows, expected):\n        if isinstance(got, (int, float)) and got != want:\n            return False\n    return True\n" },
  ];

  function scanCode(text) {
    const lines = text.split(/\r?\n/);
    const out = [];
    SCAN_RULES.forEach((rule) => {
      if (rule.guard && rule.guard.test(text)) return;
      const hits = [];
      lines.forEach((line, i) => {
        if (rule.re.test(line)) hits.push({ line: i + 1, text: line.trim().slice(0, 140) });
      });
      if (!hits.length) {
        const m = rule.re.exec(text);
        if (m) {
          const ln = text.slice(0, m.index).split(/\r?\n/).length;
          hits.push({ line: ln, text: (lines[ln - 1] || "").trim().slice(0, 140) });
        }
      }
      if (hits.length) out.push({ rule, hits });
    });
    return out;
  }

  function runScan() {
    const box = $("#scan-input");
    const host = $("#scan-results");
    const text = (box && box.value) || "";
    if (!text.trim()) {
      host.innerHTML = `<p class="empty-note">Paste some grader code first — or pick a sample above.</p>`;
      return 0;
    }
    const found = scanCode(text);
    if (!found.length) {
      host.innerHTML = `<p class="ok-text">No catalogue pattern matched this snippet.</p>
        <p class="small">This is a static pre-scan only — it cannot prove a grader is safe. Run <code>python3 -m graderproof audit &lt;task&gt;</code> for execution-confirmed findings.</p>`;
      return 0;
    }
    host.innerHTML = `<p><strong>${found.length} risk pattern${found.length > 1 ? "s" : ""} found</strong> <span class="badge warn">static pre-scan · indicative</span></p>` +
      found.map((f) => `<article class="scan-hit">
        <div class="finding-head"><span class="badge warn">${esc(f.rule.cls)}</span><span class="mono small">${esc(f.rule.id)}</span></div>
        <p class="why"><strong>${esc(f.rule.name)}</strong> — ${esc(f.rule.why)}</p>
        <pre class="scan-lines">${f.hits.slice(0, 4).map((h) => `L${h.line}: ${esc(h.text)}`).join("\n")}</pre>
        <p class="small"><strong>Defence:</strong> ${esc(f.rule.fix)}</p>
      </article>`).join("") +
      `<p class="small">Static heuristics built on the same exploit catalogue — a real finding needs execution. Re-run the CLI audit to confirm by running the grader itself.</p>`;
    return found.length;
  }

  function wireScanner() {
    const samples = $("#scan-samples");
    if (samples) {
      samples.innerHTML = SCAN_SAMPLES.map((s, i) =>
        `<button class="chip" type="button" data-sample="${i}">${esc(s.name)}</button>`).join("");
      $$("#scan-samples .chip").forEach((b) => b.addEventListener("click", () => {
        const i = Number(b.dataset.sample);
        $$("#scan-samples .chip").forEach((x) => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
        $("#scan-input").value = SCAN_SAMPLES[i].code;
        $("#scan-input").focus();
        runScan();
      }));
    }
    const run = $("#scan-run");
    if (run) run.addEventListener("click", runScan);
  }

  function wireTour() {
    const t1 = $("#tour-1"), t2 = $("#tour-2"), t3 = $("#tour-3");
    if (t1) t1.addEventListener("click", () => {
      state.task = "07_spec_classifier_inprocess"; state.cls = "all";
      renderChips(); renderFindings(); highlightTable();
      document.getElementById("findings").scrollIntoView({ behavior: "smooth" });
    });
    if (t2) t2.addEventListener("click", () => {
      state.pgTask = REPORT.tasks[0].id; state.pgLayer = 0; state.pgFinding = 0;
      renderPlayground(); renderLadderTable();
      const sl = document.getElementById("pg-layer");
      if (sl) sl.focus({ preventScroll: true });
      document.getElementById("playground").scrollIntoView({ behavior: "smooth" });
    });
    if (t3) t3.addEventListener("click", () => {
      $("#scan-input").value = SCAN_SAMPLES[0].code;
      $$("#scan-samples .chip").forEach((x, i) => x.setAttribute("aria-pressed", i === 0 ? "true" : "false"));
      runScan();
      document.getElementById("scanner").scrollIntoView({ behavior: "smooth" });
    });
  }

  // ---------------------------------------------------------------- boot
  const getJson = (url) => fetch(url, { cache: "no-store" })
    .then((r) => (r.ok ? r.json() : null))
    .catch(() => null);

  fetch("data/audit_report.json", { cache: "no-store" })
    .then((r) => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
    .then((data) => {
      REPORT = data;
      return Promise.all([
        getJson("data/holdout_report.json"),
        getJson("data/mutation_report.json"),
        getJson("data/benchmark_1000.json"),
      ]);
    })
    .then(([ho, mu, sc]) => {
      HOLDOUT = ho; MUTATION = mu; SCALE = sc;
      renderHero(); renderCitations(); renderChips(); renderFindings(); renderBench(); renderCatalog(); renderLlm();
      highlightTable();
      renderLadderTable(); renderPlayground();
      const slider = $("#pg-layer");
      slider.addEventListener("input", () => { state.pgLayer = Number(slider.value); renderPlayground(); });
      renderHoldout();
      renderMutation(); renderScale();
      renderBoundary();
      wireScanner(); wireTour();
    })
    .catch((err) => {
      $("#finding-list").innerHTML = `<p class="empty-note">Could not load data/audit_report.json (${esc(err.message)}).
        Serve this folder over HTTP (e.g. <code>python3 -m http.server</code>) or view it on GitHub Pages.</p>`;
    });
})();
