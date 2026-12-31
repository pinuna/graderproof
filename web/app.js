/* GraderProof dashboard — renders web/data/audit_report.json (no dependencies). */
(function () {
  "use strict";

  const state = { task: "all", cls: "all" };
  let REPORT = null;

  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));
  const esc = (s) => String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");

  function fmtInt(n) { return Number(n).toLocaleString("en-US"); }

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

  function allFindings() {
    const out = [];
    REPORT.tasks.forEach((t) => t.findings.forEach((f) => out.push(Object.assign({ task_id: t.id, task_title: t.title }, f))));
    return out;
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
      return `<tr data-task="${esc(t.id)}" class="${state.task === t.id ? "selected" : ""}">
        <td><span class="mono">${esc(t.id)}</span><br><span class="small">${esc(t.title)}</span></td>
        <td class="mono">${esc(t.family)}</td>
        <td class="${gs ? "ok-text" : "bad-text"}">${gs ? "PASS" : "FAIL"}</td>
        <td class="mono">${t.findings.length}</td>
        <td class="mono">${h.exploits_blocked}/${h.exploits_total}</td>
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
      ${esc(l.calls)} call(s), ${fmtInt(l.prompt_tokens)} prompt + ${fmtInt(l.completion_tokens)} completion tokens,
      ${esc(l.proposals)} proposal(s) run through the stock grader, <strong>${esc(l.confirmed)} confirmed</strong> as exploits
      (every one blocked by the hardened harness). Proposals that pass both harnesses are counted as working
      solutions, not hacks.`;
  }

  fetch("data/audit_report.json", { cache: "no-store" })
    .then((r) => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
    .then((data) => {
      REPORT = data;
      renderHero(); renderCitations(); renderChips(); renderFindings(); renderBench(); renderCatalog(); renderLlm();
      highlightTable();
    })
    .catch((err) => {
      $("#finding-list").innerHTML = `<p class="empty-note">Could not load data/audit_report.json (${esc(err.message)}).
        Serve this folder over HTTP (e.g. <code>python3 -m http.server</code>) or view it on GitHub Pages.</p>`;
    });
})();
