"use strict";
// Presentation only. The page keeps the journey as a list of actions, sends it to
// /api/run, and renders what the brokerage returns. It makes no matching,
// feasibility or ranking decision of its own (NFR5): every sentence, status and
// reason on the page comes from the server.

const STAGES = [
  ["input", "INPUT", "What the volunteer said"],
  ["interpretation", "INTERPRETATION", "What the system understood, with the words behind it"],
  ["retrieval", "RETRIEVAL", "Which opportunities were proposed, and why. Proposes; does not decide"],
  ["feasibility", "FEASIBILITY", "Deterministic hard checks: PASS / FAIL / UNKNOWN"],
  ["fit", "FIT", "Preference fit: relevance, separate from feasibility"],
  ["uncertainty", "UNCERTAINTY", "Missing facts and assumptions"],
  ["ranking", "RANKING", "Explicit policy, then tie-breaks"],
  ["explanation", "EXPLANATION", "Evidence-based reasons"],
  ["decision_support", "DECISION SUPPORT", "What the coordinator must do before referral"],
];
const CHECKS = ["availability", "mode", "distance", "eligibility"];
const CHANGE_OFF = "I can no longer volunteer online.";
const CHANGE_ON = "I can volunteer online again.";

let META = null;
let STEPS = [];
let VIEWS = null;   // {coordinator, panel}: one replay, payloads shaped separately
let VIEW = -1;
let MODE = "journey";
let EXTRA = [];        // opportunities an evaluation test adds for its own run only
let EVALUATION = null; // cached evaluation panel
const TITLES = {};

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const badge = (text, cls = "") => `<span class="badge ${cls}">${esc(text)}</span>`;
const statusCls = (s) => ({ "Confirmed": "confirmed", "CONFIRMED": "confirmed", "Needs checking": "needs", "NEEDS CHECKING": "needs", "Not possible": "excluded", "EXCLUDED": "excluded", "PASS": "pass", "FAIL": "fail", "UNKNOWN": "unknown" }[s] || "");
const fitCls = (f) => ({ "Strong fit": "strongfit", "Partial fit": "partialfit" }[f] || "");
const levelCls = (l) => ({ "Strong match": "pass", "Feasible, weaker match": "record", "Relevant, needs confirmation": "unknown", "Relevant, but not possible": "fail" }[l] || "");
const kindBadge = (k) => badge(k, { supplied: "record", derived: "derived", inferred: "inferred", missing: "unknown" }[k] || "");
const list = (items, cls = "") => items && items.length ? `<ul class="${cls}">${items.map((i) => `<li>${esc(i)}</li>`).join("")}</ul>` : `<p class="muted">None.</p>`;
const fmt = (v) => v === null || v === undefined ? "unknown" : Array.isArray(v) ? (v.length ? v.join(", ") : "none") : typeof v === "boolean" ? (v ? "yes" : "no") : String(v);
const section = (n, title, body, hint = "") => `<section class="step"><h2><span class="tag">${n}</span>${esc(title)}${hint ? ` <span class="hint">${esc(hint)}</span>` : ""}</h2>${body}</section>`;

async function api(path, body) {
  const opts = body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
  const r = await fetch(path, opts);
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}
function showError(msg) { $("error").textContent = msg; $("error").hidden = !msg; }

async function run(steps, extra = null) {
  if (extra !== null) EXTRA = extra;
  try {
    if (!steps.length) { STEPS = []; VIEWS = null; VIEW = -1; showError(""); render(); return; }
    VIEWS = await api("/api/run", { steps, audiences: ["coordinator", "panel"], policy: META.default_policy, extra_opportunities: EXTRA });
    STEPS = steps; VIEW = VIEWS.panel.steps.length - 1; showError(""); render();
  } catch (e) { showError(e.message); }
}
const push = (action) => run([...STEPS, action]);
const step = (aud) => VIEWS[aud].steps[VIEW];
const latest = () => VIEWS.panel.steps[VIEWS.panel.steps.length - 1];
const storyScenario = () => META.scenarios.find((s) => s.id === "volunteer_story") || META.scenarios[0];

// ---- wiring ----------------------------------------------------------------

function wire() {
  $("run").onclick = () => {
    const text = $("statement").value.trim();
    if (!text) { showError("Type what the volunteer says first."); return; }
    run([{ action: "describe", statement: text }], []);   // a fresh journey from this statement
  };
  $("restart").onclick = startStory;
  $("change-online").onclick = () => push({ action: "describe", statement: latest().output.controls.online === false ? CHANGE_ON : CHANGE_OFF });
  $("ctl-distance").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-miles]");
    if (b && !b.disabled) push({ action: "correct", field: "max_distance_miles", value: Number(b.dataset.miles) });
  });
  $("ctl-availability").onchange = (e) => {
    const p = META.controls.availability[e.target.value];
    if (p) push({ action: "set_availability", days: p.days, periods: p.periods });
  };
  $("ctl-clearance").onchange = (e) => push(e.target.value === "verified"
    ? { action: "verify_credential", credential: "safeguarding_clearance", status: "verified" }
    : { action: "correct", field: "credential.safeguarding_clearance", value: e.target.value });
  $("ctl-policy").onchange = (e) => push({ action: "set_policy", policy: e.target.value });
  $("scenario").onchange = describeScenario;
  $("load-scenario").onclick = () => {
    const sc = META.scenarios.find((s) => s.id === $("scenario").value);
    if (sc) { $("statement").value = sc.steps[0].statement || ""; run(sc.steps.slice(), []); }
  };
  document.querySelectorAll(".modes button").forEach((b) => { b.onclick = () => { MODE = b.dataset.mode; render(); }; });
  $("timeline").onclick = (e) => {
    const b = e.target.closest("button[data-step]");
    if (b) { VIEW = Number(b.dataset.step); render(); }
  };
  $("view-coordinator").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-verify]");
    if (b) push({ action: "verify_credential", credential: b.dataset.verify, status: "verified" });
  });
  $("view-inspect").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-scenario]");
    if (b) { const sc = META.scenarios.find((s) => s.id === b.dataset.scenario); if (sc) run(sc.steps.slice(), []); }
    if (e.target.closest("#run-checklist")) renderChecklist();
  });
  $("view-evaluation").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-test]");
    if (!b || !EVALUATION) return;
    const t = EVALUATION.tests.find((x) => x.id === b.dataset.test);
    if (!t) return;
    $("statement").value = t.steps[0].statement || "";
    MODE = "journey";
    run(t.steps.slice(), t.extra_opportunities || []);
  });
}

function describeScenario() {
  const sc = META.scenarios.find((s) => s.id === $("scenario").value);
  $("scenario-desc").textContent = sc ? `Demonstrates: ${sc.demonstrates}. ${sc.steps.length} step(s).` : "";
}

function fillStatic() {
  META.catalogue.forEach((o) => { TITLES[o.id] = o.title; });
  $("scenario").innerHTML = META.scenarios.map((s) => `<option value="${esc(s.id)}">${esc(s.title)}</option>`).join("");
  $("ctl-policy").innerHTML = Object.entries(META.policies).map(([k, p]) => `<option value="${esc(k)}">${esc(p.label)}</option>`).join("");
  $("ctl-availability").innerHTML = `<option value="" disabled>Custom / not stated</option>` +
    Object.entries(META.controls.availability).map(([k, p]) => `<option value="${esc(k)}">${esc(p.label)}</option>`).join("");
  $("ctl-distance").innerHTML = META.controls.distance.map((m) => `<button data-miles="${m}" aria-pressed="false" disabled>${m} miles</button>`).join("");
  describeScenario();
}

function startStory() {
  const first = storyScenario().steps[0];
  $("statement").value = first.statement;
  run([{ action: "describe", statement: first.statement }], []);
}

// ---- render ------------------------------------------------------------------

function render() {
  document.querySelectorAll(".modes button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.mode === MODE)));
  ["journey", "coordinator", "compare", "inspect", "evaluation"].forEach((m) => { $("view-" + m).hidden = m !== MODE; });
  if (MODE === "evaluation") { renderEvaluation(); }
  renderControls();
  renderTimeline();
  if (!VIEWS) { $("transition").innerHTML = ""; $("view-journey").innerHTML = `<div class="panel muted">Run the brokerage to begin.</div>`; return; }
  const p = step("panel");
  $("transition").innerHTML = transitionHtml(p.transition);
  if (MODE === "journey") $("view-journey").innerHTML = journeyHtml(p.output);
  if (MODE === "coordinator") $("view-coordinator").innerHTML = coordinatorHtml(step("coordinator").output, VIEW === VIEWS.panel.steps.length - 1);
  if (MODE === "compare") $("view-compare").innerHTML = compareHtml(p.baseline);
  if (MODE === "inspect") $("view-inspect").innerHTML = traceHtml(p);
}

function renderControls() {
  const has = !!VIEWS;
  ["change-online", "ctl-availability", "ctl-clearance", "ctl-policy"].forEach((id) => { $(id).disabled = !has; });
  document.querySelectorAll("#ctl-distance button").forEach((b) => { b.disabled = !has; });
  if (!has) { $("change-online").textContent = "Online volunteering → not available"; return; }
  const c = latest().output.controls;
  $("change-online").textContent = c.online === false ? "Online volunteering → available again" : "Online volunteering → not available";
  document.querySelectorAll("#ctl-distance button").forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.miles) === c.max_distance_miles)));
  $("ctl-availability").value = c.availability && META.controls.availability[c.availability] ? c.availability : "";
  $("ctl-clearance").value = c.safeguarding_clearance || "unknown";
  $("ctl-policy").value = latest().output.policy;
}

function renderTimeline() {
  const steps = VIEWS ? VIEWS.panel.steps : [];
  $("timeline").innerHTML = steps.length ? steps.map((s, i) =>
    `<li><button data-step="${i}" ${i === VIEW ? 'aria-current="step"' : ""}>${esc(s.label)}<span class="what">→ ${esc(s.top.join(", ") || "no recommendation")}</span></button></li>`).join("")
    : `<li class="muted">No steps yet.</li>`;
}

// ---- the key moment ---------------------------------------------------------------

function recRows(rows) {
  return rows.length ? `<ol class="recrows">${rows.map((r) => `<li><strong>${esc(r.title)}</strong> ${badge(r.fit, fitCls(r.fit))} ${badge(r.status, statusCls(r.status))}</li>`).join("")}</ol>` : `<p class="muted">No recommendation.</p>`;
}

function transitionHtml(t) {
  if (!t) return "";
  return `<section class="transition" aria-label="Your circumstances changed">
    <h2>${esc(t.headline)}</h2>
    ${list(t.what_changed, "changed")}
    <div class="cols2">
      <div class="before"><p class="field-label">Previous recommendation</p>${recRows(t.previous)}</div>
      <div class="after"><p class="field-label">New recommendation</p>${recRows(t.now)}</div>
    </div>
    <p class="field-label">Why the recommendation changed</p>${list(t.why)}
  </section>`;
}

// ---- volunteer journey: steps 1-6 ------------------------------------------------------

function heardRows(rows) {
  return `<table class="heard">${rows.map((r) => `<tr><th>${esc(r.label)}</th><td><strong>${esc(r.value)}</strong>${r.note ? ` <span class="hint">(${esc(r.note)})</span>` : ""}</td><td>${kindBadge(r.kind)}</td><td>${r.quote ? `<q>${esc(r.quote)}</q>` : ""}</td></tr>`).join("")}</table>`;
}

function journeyHtml(out) {
  const h = out.heard, s = out.story;
  const step1 = `<div class="cols2">
      <div class="panel"><p class="field-label">Requirements <span class="hint">decide what is possible</span></p>${heardRows(h.requirements)}</div>
      <div class="panel"><p class="field-label">Preferences <span class="hint">decide what fits best</span></p>${h.preferences.length ? heardRows(h.preferences) : `<p class="muted">None stated.</p>`}</div>
    </div>${h.not_understood.length ? `<p class="hint">Not used: ${esc(h.not_understood.join(" "))}</p>` : ""}`;
  const step2 = `<div class="panel"><p class="hint">Found from what each role <em>involves</em>, linking different words for the same need. Not a search of titles.</p>
      <ul class="considered">${s.considered.map((c) => `<li><strong>${esc(c.title)}</strong>${c.because.map((b) => `<div class="because">${esc(b.need)}: you said <q>${esc(b.you_said)}</q>, the role says <q>${esc(b.listing_says)}</q></div>`).join("")}</li>`).join("")}</ul>
      ${s.not_considered.length ? `<p class="hint">Not considered: ${esc(s.not_considered.map((n) => `${n.title} (${n.about.join(", ")})`).join("; "))}</p>` : ""}</div>`;
  const step3 = s.feasibility.length ? `<div class="panel scroll"><table class="feas"><tr><th>Opportunity</th>${CHECKS.map((c) => `<th>${c[0].toUpperCase() + c.slice(1)}</th>`).join("")}<th>Result</th></tr>${s.feasibility.map((f) => `<tr><td><strong>${esc(f.title)}</strong>${f.extra.map((x) => `<div class="hint">${esc(x.check)}: ${badge(x.status, statusCls(x.status))} ${esc(x.detail)}</div>`).join("")}</td>${CHECKS.map((n) => { const c = f.checks[n]; return `<td>${c ? `${badge(c.status, statusCls(c.status))}<div class="hint">${esc(c.detail)}</div>` : "–"}</td>`; }).join("")}<td>${badge(f.result, statusCls(f.result))}</td></tr>`).join("")}</table></div>` : `<p class="muted">No opportunities to check.</p>`;
  const step4 = `<div class="reasoning">${s.reasoning.map((r) => `<div class="panel">
      <p><strong>${esc(r.title)}</strong> ${badge(r.fit, fitCls(r.fit))} <span class="hint">→ ${esc(r.outcome)}</span></p>
      <p class="mini"><span class="field-label">Preference match</span>${r.supported.map((x) => `✓ ${esc(x)}`).join("<br>")}${r.not_supported.length ? "<br>" + r.not_supported.map((x) => `✗ ${esc(x)}`).join("<br>") : ""}</p>
      <p class="mini"><span class="field-label">Evidence</span>${esc(r.evidence.join(", ") || "none")}</p>
      ${r.conflicts.length ? `<p class="mini"><span class="field-label">Conflicts</span>${esc(r.conflicts.join("; "))}</p>` : ""}
      ${r.unknowns.length ? `<p class="mini"><span class="field-label">Unknowns</span>${esc(r.unknowns.join(" "))}</p>` : ""}
    </div>`).join("")}</div>`;
  const step5 = s.recommendations.length ? s.recommendations.map((r) => `<article class="card rec">
      <div class="title"><span class="rank">#${r.rank}</span><h3 class="rec-title">${esc(r.title)}</h3></div>
      <dl class="recdl"><dt>Match</dt><dd>${badge(r.fit, fitCls(r.fit))}</dd><dt>Evidence</dt><dd>${esc(r.evidence)}</dd><dt>Status</dt><dd>${badge(r.status, statusCls(r.status))}</dd></dl>
    </article>`).join("") : noResultHtml(out.no_result);
  const step6 = s.coordinator_actions.length ? s.coordinator_actions.map((a) => `<div class="panel action"><p><strong>${esc(a.title)}</strong> ${badge(a.status, statusCls(a.status))}</p><p class="field-label">Before referral, confirm…</p>${list(a.confirm)}</div>`).join("") : `<p class="muted">Nothing to confirm: every recommendation is confirmed from the record.</p>`;
  return section(1, "What we heard", step1) + section(2, "Opportunities considered", step2) +
    section(3, "Feasibility", step3, "can the volunteer actually take it up?") +
    section(4, "Match reasoning", step4, "how well does it fit?") +
    section(5, "Recommendation", step5, "up to three") + section(6, "Coordinator action", step6);
}

function noResultHtml(nr) {
  if (!nr) return "";
  return `<div class="card noresult"><h3>${esc(nr.message)}</h3><p class="field-label">Why</p>${list(nr.why)}<p class="hint">${esc(nr.next_step)}</p></div>`;
}

// ---- coordinator view -----------------------------------------------------------------

function coordinatorCard(r, live) {
  const b = r.brief;
  const verify = live ? b.resolvable_credentials.map((k) => `<button class="small" data-verify="${esc(k)}">Record ${esc(k.replace(/_/g, " "))} as verified</button>`).join(" ") : "";
  return `<article class="card">
    <div class="title"><span class="rank">#${r.rank}</span><h3 class="rec-title">${esc(r.title)}</h3>${badge(r.match_label, levelCls(r.match_label))}${badge(r.confirmation, statusCls(r.confirmation))}</div>
    <p class="verdict">${esc(b.verdict)} <span class="hint">· Eligibility: ${esc(b.eligibility)}</span></p>
    <div class="cols2">
      <div>
        <h4>Why it was considered</h4><p>${esc(b.why_considered)}</p>
        <h4>Why it ranked here</h4><p>${esc(b.rank_reason)}</p><p class="hint">Fit score ${esc(b.score_explained)}</p>
        <h4>Evidence that supports the match</h4>${list(b.why_matched)}
        <details><summary class="hint">What the record says vs what the system derived</summary>
          <table>${Object.entries(b.record_says).map(([k, v]) => `<tr><th>${esc(k.replace(/_/g, " "))} ${kindBadge("supplied")}</th><td>${esc(v)}</td></tr>`).join("")}</table>
          <p class="field-label">Derived ${kindBadge("derived")}</p>${list(b.system_derived)}</details>
      </div>
      <div>
        <h4>What remains uncertain</h4>${list([...b.outstanding, ...b.conflicts, ...b.assumptions])}
        <h4>What must be confirmed</h4>${b.confirm_before_referral.length ? `<p class="field-label">Before referral, confirm…</p>${list(b.confirm_before_referral)}` : `<p class="muted">Nothing: ready for the coordinator to refer.</p>`}
        ${verify}
        <h4>Checks</h4><ul class="checks">${b.checks.map((x) => `<li>${badge(x.display, x.status)} <strong>${esc(x.check)}</strong>: ${esc(x.detail)}</li>`).join("")}</ul>
      </div>
    </div>
    <p class="hint">${esc(b.decision_note)}</p>
  </article>`;
}

function coordinatorHtml(out, live) {
  const n = out.needs;
  const needs = `<details class="panel"><summary><strong>Volunteer requirements</strong> <span class="hint">interpreted; the raw statement is not shown here</span></summary>
    <ul>${[...n.hard.map((f) => `${f.label}: ${f.text} (${f.kind})`), ...n.preferences.map((p) => `Prefers ${p.label} (weight ${p.weight})`), ...n.unknown.map((u) => `${u.label}: ${u.text} (${u.kind})`)].map((x) => `<li>${esc(x)}</li>`).join("")}</ul></details>`;
  const recs = out.recommendations.length ? out.recommendations.map((r) => coordinatorCard(r, live)).join("")
    : noResultHtml(out.no_result);
  const excl = out.excluded.length ? `<div class="card"><h4>Relevant, but not possible</h4><ul>${out.excluded.map((e) => `<li><strong>${esc(e.title)}</strong> <span class="muted">(would match ${esc(e.would_have_matched.join(", "))})</span>: ${esc(e.reason)}</li>`).join("")}</ul></div>` : "";
  return needs + recs + excl;
}

// ---- compare with simple search --------------------------------------------------------

function compareHtml(b) {
  const verdict = (lvl) => lvl === "relevant_but_infeasible" ? ["Not possible", "excluded"] : lvl === "not_relevant" ? ["Not relevant", "unknown"] : lvl === "relevant_but_uncertain" ? ["Needs checking", "needs"] : ["OK", "confirmed"];
  const kw = b.keyword_results.length ? `<ol>${b.keyword_results.map((k) => { const [t, c] = verdict(k.brokerage_match_level); return `<li><strong>${esc(k.title)}</strong> <span class="hint">matched ${esc(k.hits.join(", "))}</span><div>Brokerage says: ${badge(t, c)}</div></li>`; }).join("")}</ol>` : `<p class="muted">No listing contains the words.</p>`;
  const br = b.brokerage_results.length ? `<ol>${b.brokerage_results.map((r) => `<li><strong>${esc(r.title)}</strong> ${badge(r.fit, fitCls(r.fit))} ${badge(r.status, statusCls(r.status))}</li>`).join("")}</ol>` : `<p class="muted">No recommendation.</p>`;
  return `<section class="step"><h2>Compare with simple search</h2>
    <p class="hint">Same statement, same seven opportunity records. Keyword search counts exact words in each role's title and description. Query words: ${esc(b.query_words.join(", "))}</p>
    <div class="cols2"><div class="panel"><p class="field-label">Keyword search result</p>${kw}</div><div class="panel"><p class="field-label">Brokerage result</p>${br}</div></div>
    <div class="cols2">
      <div class="panel lesson"><h3>Relevance ≠ feasibility</h3>${list(b.lessons.relevance_is_not_feasibility)}</div>
      <div class="panel lesson"><h3>Keyword matching ≠ intelligent brokerage</h3>${list(b.lessons.keyword_is_not_brokerage)}</div>
    </div>
    <p class="hint">Tip: press <em>Online volunteering → not available</em> and compare again.</p></section>`;
}

// ---- full decision trace (for the panel) ------------------------------------------------

function tbl(head, rows) {
  return `<div class="scroll"><table><tr>${head.map((h) => `<th>${esc(h)}</th>`).join("")}</tr>${rows.join("")}</table></div>`;
}

function stageBody(key, t) {
  if (key === "input") return list(t.input);
  if (key === "interpretation") {
    const it = t.interpretation;
    const row = (f, v) => `<tr><td>${esc(f.label)}</td><td>${esc(v)}</td><td>${kindBadge(f.kind)}</td><td>${f.quote ? `<q>${esc(f.quote)}</q>` : "–"}</td></tr>`;
    return tbl(["Need", "Interpreted as", "Kind", "What the volunteer said"], [...it.hard.map((f) => row(f, f.text)), ...it.preferences.map((p) => row(p, `prefers (weight ${p.weight})`)), ...it.unknown.map((u) => row(u, u.text))]);
  }
  if (key === "retrieval") return tbl(["Opportunity", "Proposed?", "Why", "Concepts derived from the record"], t.retrieval.map((r) => `<tr><td>${esc(r.title)}</td><td>${r.candidate ? badge("proposed", "pass") : badge("no")}</td><td>${esc(r.reason)}</td><td>${Object.entries(r.derived_concepts).map(([k, v]) => `${esc(k)} <q>${esc(v[0])}</q>`).join("; ") || "–"}</td></tr>`));
  if (key === "feasibility") return t.feasibility.length ? tbl(["Candidate", "availability", "mode", "distance", "eligibility", "exclusions", "Result"], t.feasibility.map((h) => `<tr><td>${esc(h.title)}</td>${["availability", "mode", "distance", "eligibility", "exclusions"].map((n) => `<td>${h.checks.filter((c) => c.check === n).map((c) => `${badge(c.status, c.status)}<div class="hint">${esc(c.detail)}</div>`).join("")}</td>`).join("")}<td>${badge(h.status, statusCls(h.status))}</td></tr>`)) : `<p class="muted">No candidates.</p>`;
  if (key === "fit") return t.fit.length ? tbl(["Candidate", "Relevance", "Score", "Supported", "Not supported", "Conflicts", "Match level"], t.fit.map((p) => `<tr><td>${esc(p.title)}</td><td>${esc(p.relevance)}</td><td>${p.score.toFixed(2)}</td><td>${esc(p.supported.join(", ") || "–")}</td><td>${esc(p.unsupported.join(", ") || "–")}</td><td>${esc(p.conflicts.join(", ") || "–")}</td><td>${badge(p.match_level, levelCls(p.match_level))}</td></tr>`)) : `<p class="muted">No candidates.</p>`;
  if (key === "uncertainty") return t.uncertainty.length ? t.uncertainty.map((u) => `<p class="field-label">${esc(u.title)}</p>${tbl(["Kind", "Side", "What", "Action", "Blocks referral?"], u.items.map((i) => `<tr><td>${esc(i.kind.replace("_", " "))}</td><td>${esc(i.side)}</td><td>${esc(i.detail)}</td><td>${esc(i.action || "–")}</td><td>${i.blocks_referral ? "yes" : "no"}</td></tr>`))}`).join("") : `<p class="muted">Nothing uncertain.</p>`;
  if (key === "ranking") {
    const rk = t.ranking;
    return `<p><strong>${esc(rk.policy_label)}</strong>: ${esc(rk.policy_description)}</p><p class="hint">Within a band: ${esc(rk.tie_breaks.join(" → "))}</p>` +
      (rk.order.length ? tbl(["#", "Opportunity", "Match level", "Score", "Why here"], rk.order.map((o) => `<tr><td>${o.rank}</td><td>${esc(o.title)}</td><td>${esc(o.match_level)}</td><td>${o.score.toFixed(2)}</td><td>${esc(o.reason)}</td></tr>`)) : `<p class="muted">Nothing to rank.</p>`);
  }
  if (key === "explanation") return t.explanation.length ? `<ol>${t.explanation.map((x) => `<li><strong>${esc(x.title)}</strong>: ${esc(x.headline)}</li>`).join("")}</ol>` : `<p class="muted">Nothing to explain.</p>`;
  if (key === "decision_support") return t.decision_support.length ? `<ul>${t.decision_support.map((d) => `<li><strong>${esc(d.title)}</strong>: ${esc(d.verdict)}${list(d.actions)}</li>`).join("")}</ul>` : `<p class="muted">Nothing to support.</p>`;
  return "";
}

function layersHtml(L) {
  const col = (title, kind, body) => `<div class="layer"><h4>${esc(title)} ${kind ? kindBadge(kind) : ""}</h4>${body}</div>`;
  return `<div class="layers">
    ${col(L.labels.said, "", list(L.said.statements))}
    ${col(L.labels.interpreted, "", list([...L.interpreted.hard.map((h) => `${h.label}: ${h.text} (${h.kind})`), ...L.interpreted.preferences.map((p) => `prefers ${p.label} (${p.kind})`)]))}
    ${col(L.labels.record, "supplied", L.record.map((r) => `<p class="field-label">${esc(r.title)}</p><p class="hint">${esc(Object.values(r.record).join(" · "))}</p>`).join(""))}
    ${col(L.labels.derived, "derived", L.derived.map((d) => `<p class="field-label">${esc(d.title)}</p><p class="hint">${esc([...Object.entries(d.attributes).map(([k, a]) => `${k} = ${a.value} (from "${a.from}")`), ...Object.entries(d.concepts).map(([k, v]) => `${k} (from "${v[0]}")`)].join("; ") || "nothing derived")}</p>`).join(""))}
  </div>`;
}

function traceHtml(s) {
  const t = s.output.trace;
  const stages = STAGES.map(([key, name, hint], i) => `<details class="stage"><summary><span class="n">${i + 1}</span><strong>${name}</strong> <span class="hint">${esc(hint)}</span></summary>${stageBody(key, t)}</details>`).join(`<div class="arrow" aria-hidden="true">↓</div>`);
  return `<section class="step"><h2>Full decision trace <span class="hint">for the interview panel</span></h2>
    <div class="panel trace"><p class="hint">Step ${s.number}: ${esc(s.label)}. Expand any stage.</p>${stages}
    <details class="stage extra"><summary><strong>Evidence layers</strong> <span class="hint">said · interpreted · record says · derived</span></summary>${layersHtml(s.output.layers)}</details>
    <details class="stage extra"><summary><strong>Demo checklist</strong> <span class="hint">every scenario's stated outcomes</span></summary><div id="checklist"><button id="run-checklist" class="small">Run all scenarios</button></div></details>
    </div></section>`;
}

async function renderChecklist() {
  const el = $("checklist");
  el.innerHTML = `<p class="muted">Running every scenario…</p>`;
  try {
    const r = await api("/api/evaluate");
    el.innerHTML = `<p>${r.ok ? "Every demonstration behaves as expected." : "Some expectations do not hold."} ${badge(`${r.claims_passed}/${r.claims_total} claims`, r.ok ? "pass" : "fail")}</p>` +
      tbl(["Demonstrates", "Scenario", "Result", ""], r.scenarios.map((sc) => `<tr><td>${esc(sc.demonstrates)}</td><td>${esc(sc.title)}<details><summary class="hint">claims</summary>${list(sc.steps.flatMap((st) => st.claims.map((c) => `${c.ok ? "✓" : "✗"} step ${st.step}: ${c.claim}`)))}</details></td><td>${badge(sc.ok ? "pass" : "fail", sc.ok ? "pass" : "fail")}</td><td><button class="small" data-scenario="${esc(sc.id)}">Load</button></td></tr>`));
  } catch (e) { el.innerHTML = `<p class="error">${esc(e.message)}</p>`; }
}

// ---- evaluation panel -------------------------------------------------------------------

async function renderEvaluation() {
  const el = $("view-evaluation");
  if (!EVALUATION) {
    el.innerHTML = `<p class="muted">Running the evaluation tests…</p>`;
    try { EVALUATION = await api("/api/evaluation"); } catch (e) { el.innerHTML = `<p class="error">${esc(e.message)}</p>`; return; }
  }
  const r = EVALUATION;
  const card = (t) => `<article class="card evaltest">
    <div class="title"><span class="rank">Test ${t.number}</span><h3 class="rec-title">${esc(t.title)}</h3>${badge(t.result, t.result === "PASS" ? "pass" : "fail")}
      <button class="small" data-test="${esc(t.id)}">Open in the simulation</button></div>
    <table class="evaltable">
      <tr><th>Input</th><td><p><strong>Volunteer:</strong> ${esc(t.input.volunteer)}</p><p><strong>Opportunity:</strong> ${esc(t.input.opportunity)}</p></td></tr>
      <tr><th>Expected behaviour</th><td>${esc(t.expected)}</td></tr>
      <tr><th>Actual behaviour</th><td>${list(t.actual)}<p class="hint">Written from the system's output, not from the expectation.</p></td></tr>
      <tr><th>Pass / fail</th><td>${badge(t.result, t.result === "PASS" ? "pass" : "fail")}</td></tr>
      <tr><th>Reason</th><td><details><summary>${esc(t.claims.filter((c) => c.ok).length)}/${esc(t.claims.length)} claims held</summary>${list(t.claims.map((c) => `${c.ok ? "✓" : "✗"} ${c.claim}${c.ok ? "" : ` (got ${JSON.stringify(c.actual)})`}`))}</details></td></tr>
    </table>
    <details class="limits"><summary><strong>Limits of this test</strong></summary>
      <dl class="recdl wide">
        <dt>Known limitation</dt><dd>${esc(t.known_limitation)}</dd>
        <dt>Potential false positive</dt><dd>${esc(t.potential_false_positive)}</dd>
        <dt>Potential false negative</dt><dd>${esc(t.potential_false_negative)}</dd>
        <dt>Next research question</dt><dd>${esc(t.next_research_question)}</dd>
      </dl></details>
  </article>`;
  el.innerHTML = `<section class="step"><h2>Evaluation <span class="hint">does the brokerage logic behave as designed?</span></h2>
    <div class="panel disclaimer"><strong>What these tests do and do not show.</strong> ${esc(r.disclaimer)}</div>
    <p>${badge(`${r.passed}/${r.total} tests pass`, r.ok ? "pass" : "fail")} <span class="hint">Each test replays its input through the same pipeline and checks the observable claims behind its expected behaviour.</span></p>
    ${r.tests.map(card).join("")}</section>`;
}

(async function init() {
  try {
    META = await api("/api/meta");
    fillStatic();
    wire();
    startStory();   // the initial state: the story's volunteer, already run through the pipeline
  } catch (e) { showError("Could not reach the brokerage server: " + e.message); }
})();
