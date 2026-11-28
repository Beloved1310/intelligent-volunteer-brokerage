"use strict";
// Presentation only. The page keeps the journey as a list of actions, sends it to
// /api/run, and renders the three audience payloads the server returns into four
// areas: volunteer view, scenario controls, coordinator view and decision trace.
// It makes no matching, feasibility or ranking decision of its own (NFR5).

const EXAMPLE = "I would like to help people one to one, ideally using my digital skills. I can only volunteer weekday evenings. Online is fine, but I cannot travel more than three miles.";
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
const CHECKS = ["availability", "mode", "distance", "eligibility", "exclusions"];

let META = null;
let STEPS = [];
let VIEWS = null;   // {volunteer, coordinator, panel}: one replay, three payloads
let VIEW = -1;
const TITLES = {};

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const badge = (text, cls = "") => `<span class="badge ${cls}">${esc(text)}</span>`;
const confClass = (s) => ({ "CONFIRMED": "confirmed", "NEEDS CHECKING": "needs", "EXCLUDED": "excluded", "Confirmed": "confirmed", "To be confirmed by a coordinator": "needs" }[s] || "");
const levelClass = (lvl) => ({ "Strong match": "pass", "Feasible, weaker match": "record", "Relevant, needs confirmation": "unknown", "Relevant, but not possible": "fail" }[lvl] || "");
const kindBadge = (kind) => badge(kind, { supplied: "record", derived: "derived", inferred: "inferred", missing: "unknown" }[kind] || "");
const list = (items, cls = "") => items && items.length ? `<ul class="${cls}">${items.map((i) => `<li>${esc(i)}</li>`).join("")}</ul>` : `<p class="muted">None.</p>`;
const fmt = (v) => v === null || v === undefined ? "unknown" : Array.isArray(v) ? (v.length ? v.join(", ") : "none") : typeof v === "boolean" ? (v ? "yes" : "no") : String(v);

async function api(path, body) {
  const opts = body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
  const r = await fetch(path, opts);
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}

function showError(msg) { $("error").textContent = msg; $("error").hidden = !msg; }

async function run(steps) {
  try {
    if (!steps.length) { STEPS = []; VIEWS = null; VIEW = -1; showError(""); render(); return; }
    VIEWS = await api("/api/run", { steps, audiences: ["volunteer", "coordinator", "panel"], policy: META.default_policy });
    STEPS = steps; VIEW = VIEWS.panel.steps.length - 1; showError(""); render();
  } catch (e) { showError(e.message); }
}
const push = (action) => run([...STEPS, action]);
const step = (aud) => VIEWS[aud].steps[VIEW];
const latestControls = () => VIEWS.panel.steps[VIEWS.panel.steps.length - 1].output.controls;

// ---- wiring ----------------------------------------------------------------

function wire() {
  $("describe").onclick = () => {
    const text = $("statement").value.trim();
    if (!text) { showError("Type what the volunteer is looking for first."); return; }
    $("statement").value = "";
    push({ action: "describe", statement: text });
  };
  $("use-example").onclick = () => { $("statement").value = EXAMPLE; $("statement").focus(); };
  $("ctl-online").onclick = () => push({ action: "correct", field: "online", value: latestControls().online !== true });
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
  $("reset").onclick = () => run([]);
  $("scenario").onchange = describeScenario;
  $("load-scenario").onclick = () => {
    const sc = META.scenarios.find((s) => s.id === $("scenario").value);
    if (sc) run(sc.steps.slice());
  };
  $("timeline").onclick = (e) => {
    const b = e.target.closest("button[data-step]");
    if (b) { VIEW = Number(b.dataset.step); render(); }
  };
  $("coordinator-out").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-verify]");
    if (b) push({ action: "verify_credential", credential: b.dataset.verify, status: "verified" });
  });
  $("trace-out").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-scenario]");
    if (b) { const sc = META.scenarios.find((s) => s.id === b.dataset.scenario); if (sc) run(sc.steps.slice()); }
    if (e.target.closest("#run-checklist")) renderChecklist();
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

// ---- render ------------------------------------------------------------------

function render() {
  const has = !!VIEWS;
  $("describe").textContent = has ? "Tell us about a change" : "Find opportunities";
  $("statement-label").textContent = has ? "Anything changed? Tell us in your own words." : "What are you looking for?";
  renderControls(has);
  renderTimeline();
  if (!has) {
    $("volunteer-out").innerHTML = "";
    $("coordinator-out").innerHTML = `<div class="panel muted">The coordinator's decision support appears here once the volunteer has said what they're looking for.</div>`;
    $("trace-out").innerHTML = `<div class="panel muted">${STAGES.map((s) => s[1]).join(" → ")}</div>`;
    return;
  }
  $("volunteer-out").innerHTML = volunteerHtml(step("volunteer"));
  $("coordinator-out").innerHTML = coordinatorHtml(step("coordinator"), VIEW === VIEWS.panel.steps.length - 1);
  $("trace-out").innerHTML = traceHtml(step("panel"));
}

function renderControls(has) {
  ["ctl-online", "ctl-availability", "ctl-clearance", "ctl-policy"].forEach((id) => { $(id).disabled = !has; });
  document.querySelectorAll("#ctl-distance button").forEach((b) => { b.disabled = !has; });
  if (!has) { $("ctl-online-note").textContent = ""; $("ctl-policy-note").textContent = ""; return; }
  const c = latestControls();
  $("ctl-online").setAttribute("aria-pressed", String(c.online === true));
  $("ctl-online-note").textContent = c.online === null ? "Not stated by the volunteer" : "";
  document.querySelectorAll("#ctl-distance button").forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.miles) === c.max_distance_miles)));
  $("ctl-availability").value = c.availability && META.controls.availability[c.availability] ? c.availability : "";
  $("ctl-clearance").value = c.safeguarding_clearance || "unknown";
  const policy = VIEWS.panel.steps[VIEWS.panel.steps.length - 1].output.policy;
  $("ctl-policy").value = policy;
  $("ctl-policy-note").textContent = META.policies[policy].description;
}

function renderTimeline() {
  const steps = VIEWS ? VIEWS.panel.steps : [];
  $("journey-count").textContent = steps.length ? `(${steps.length} step${steps.length > 1 ? "s" : ""})` : "";
  $("timeline").innerHTML = steps.length ? steps.map((s, i) =>
    `<li><button data-step="${i}" ${i === VIEW ? 'aria-current="step"' : ""}>${esc(s.label)}<span class="what">→ ${esc(s.top.join(", ") || "no recommendation")}</span></button></li>`).join("")
    : `<li class="muted">No steps yet.</li>`;
}

// ---- 1. volunteer view ---------------------------------------------------------

function volunteerHtml(s) {
  const out = s.output;
  const recs = out.recommendations.length ? out.recommendations.map((r) => `<article class="card">
      <div class="title">${badge(r.match_level, levelClass(r.match_level))}${badge(r.confirmation, confClass(r.confirmation))}</div>
      <h3 class="rec-title">${esc(r.title)}</h3>
      <p class="when"><strong>When and where:</strong> ${esc(r.when_where)}</p>
      <p class="field-label">Why it matches</p>${list(r.why)}
      <p class="next">${esc(r.next_step)}</p></article>`).join("")
    : `<div class="card"><p>${esc(out.message)}</p></div>`;
  const changes = s.changes && s.changes.length ? `<div class="panel changes"><p class="field-label">What's changed</p>${list(s.changes)}</div>` : "";
  return `<div class="panel"><h3>What we understood</h3>${list(out.understood)}
      ${out.unsure.length ? `<h3>What we're not sure about</h3>${list(out.unsure)}` : ""}</div>
    ${changes}<h3 class="section-title">Recommended opportunities</h3>${recs}`;
}

// ---- 3. coordinator view -------------------------------------------------------------

function needsHtml(n) {
  const row = (f, value) => `<tr><th>${esc(f.label)}</th><td>${esc(value)} ${kindBadge(f.kind)}${f.quote ? ` <q title="what the volunteer said">${esc(f.quote)}</q>` : ""}${f.note ? `<div class="hint">${esc(f.note)}</div>` : ""}</td></tr>`;
  return `<details class="panel" open><summary><strong>Volunteer requirements</strong> <span class="hint">interpreted from what the volunteer said</span></summary>
    <div class="cols3">
      <div><h4>Hard requirements</h4><table>${n.hard.map((f) => row(f, f.text)).join("") || "<tr><td class='muted'>None stated.</td></tr>"}</table></div>
      <div><h4>Preferences</h4><table>${n.preferences.map((p) => row(p, `weight ${p.weight}`)).join("") || "<tr><td class='muted'>None stated.</td></tr>"}</table></div>
      <div><h4>Unknown or uncertain</h4><table>${n.unknown.map((u) => row(u, u.text)).join("") || "<tr><td class='muted'>Nothing outstanding.</td></tr>"}</table></div>
    </div></details>`;
}

function changesHtml(c) {
  if (!c) return "";
  const fields = Object.entries(c.fields_changed).map(([k, v]) => `${k}: ${fmt(v.before)} → ${fmt(v.after)}`);
  if (c.policy) fields.push(`policy: ${c.policy.before} → ${c.policy.after}`);
  const roles = c.roles.map((r) => {
    const dims = [];
    if (r.relevance.before !== r.relevance.after) dims.push(`relevance ${r.relevance.before} → ${r.relevance.after}`);
    if (r.feasibility.before !== r.feasibility.after) dims.push(`feasibility ${fmt(r.feasibility.before)} → ${fmt(r.feasibility.after)}`);
    dims.push(`rank #${r.rank.before ?? "–"} → #${r.rank.after ?? "–"}`);
    return `<li><strong>${esc(r.title)}</strong>: ${esc(dims.join("; "))} <span class="muted">because ${esc(r.caused_by.join(", "))}</span></li>`;
  }).join("");
  return `<div class="panel changes"><p class="field-label">What changed at this step, and why</p>
    <p>Input: ${esc(fields.join("; ") || "nothing")}. Entered the top three: ${esc(c.recommendations.entered.map((i) => TITLES[i]).join(", ") || "none")}. Left: ${esc(c.recommendations.left.map((i) => TITLES[i]).join(", ") || "none")}.</p>
    ${roles ? `<ul>${roles}</ul>` : ""}</div>`;
}

function coordinatorCard(r, live) {
  const b = r.brief;
  const verify = live ? b.resolvable_credentials.map((k) => `<button class="small" data-verify="${esc(k)}">Record ${esc(k.replace(/_/g, " "))} as verified</button>`).join(" ") : "";
  return `<article class="card">
    <div class="title"><span class="rank">#${r.rank}</span><h3 class="rec-title">${esc(r.title)}</h3>${badge(r.match_label, levelClass(r.match_label))}${badge(r.confirmation, confClass(r.confirmation))}</div>
    <p class="headline"><strong>Recommendation reason:</strong> ${esc(r.headline)}</p>
    <div class="cols2">
      <div>
        <p class="verdict">${esc(b.verdict)}</p>
        <p><strong>Eligibility:</strong> ${esc(b.eligibility)}</p>
        <h4>Outstanding checks</h4>${b.actions.length ? `<ol class="actions">${b.actions.map((a) => `<li>${esc(a)}</li>`).join("")}</ol>` : `<p class="muted">None: every hard check is confirmed from the record.</p>`}
        ${verify}
        <h4>Checks</h4><ul class="checks">${b.checks.map((x) => `<li>${badge(x.display, x.status)} <strong>${esc(x.check)}</strong>: ${esc(x.detail)}</li>`).join("")}</ul>
      </div>
      <div>
        <h4>Preference fit</h4>
        <p>Satisfied: ${esc(b.preferences_satisfied.join(", ") || "none")}<br>Not satisfied: ${esc(b.preferences_not_satisfied.join(", ") || "none")}</p>
        <p class="hint">Fit score ${esc(b.score_explained)}</p>
        ${list(b.why_matched)}
        <h4>Conflicts</h4>${list(b.conflicts)}
        <h4>Assumptions relied on</h4>${list(b.assumptions)}
      </div>
    </div>
    <details><summary><strong>Opportunity evidence</strong> <span class="hint">what the record says vs what the system derived</span></summary>
      <div class="cols2">
        <div><h4>What the record says ${kindBadge("supplied")}</h4><table>${Object.entries(b.record_says).map(([k, v]) => `<tr><th>${esc(k.replace(/_/g, " "))}</th><td>${esc(v)}</td></tr>`).join("")}</table></div>
        <div><h4>What the system derived ${kindBadge("derived")}</h4>${list(b.system_derived)}</div>
      </div>
    </details>
    <p class="hint">${esc(b.rank_reason)} ${esc(b.decision_note)}</p>
  </article>`;
}

function coordinatorHtml(s, live) {
  const out = s.output;
  const recs = out.recommendations.length ? out.recommendations.map((r) => coordinatorCard(r, live)).join("")
    : `<div class="card"><h3>No recommendation</h3><p>No opportunity is both relevant and free of a failed hard check. The system does not pad the list to reach three.</p></div>`;
  const also = out.also_viable.length ? `<div class="card"><h4>Also viable, beyond the top three</h4><ul>${out.also_viable.map((r) => `<li>${badge(r.match_label, levelClass(r.match_label))} <strong>${esc(r.title)}</strong>: ${esc(r.headline)}</li>`).join("")}</ul></div>` : "";
  const excl = out.excluded.length ? `<div class="card"><h4>Relevant, but not possible</h4><ul>${out.excluded.map((e) => `<li>${badge("EXCLUDED", "excluded")} <strong>${esc(e.title)}</strong> <span class="muted">(would match ${esc(e.would_have_matched.join(", "))})</span>: ${esc(e.reason)}</li>`).join("")}</ul></div>` : "";
  const nr = out.not_relevant.length ? `<div class="card"><h4>Not relevant</h4><ul>${out.not_relevant.map((n) => `<li><strong>${esc(n.title)}</strong> <span class="muted">is about ${esc(n.about.join(", ") || "nothing recognised")}, which the volunteer did not ask for.${n.feasibility ? ` Feasibility: ${esc(n.feasibility)}.` : ""}</span></li>`).join("")}</ul></div>` : "";
  return changesHtml(s.changes) + needsHtml(out.needs) + `<h3 class="section-title">Recommendations</h3>` + recs + also + excl + nr;
}

// ---- 4. decision trace ---------------------------------------------------------------

function tbl(head, rows) {
  return `<div class="scroll"><table><tr>${head.map((h) => `<th>${esc(h)}</th>`).join("")}</tr>${rows.join("")}</table></div>`;
}

function stageBody(key, t, out) {
  if (key === "input") return list(t.input);
  if (key === "interpretation") {
    const it = t.interpretation;
    const row = (f, v) => `<tr><td>${esc(f.label)}</td><td>${esc(v)}</td><td>${kindBadge(f.kind)}</td><td>${f.quote ? `<q>${esc(f.quote)}</q>` : "–"}</td></tr>`;
    return tbl(["Need", "Interpreted as", "Kind", "What the volunteer said"],
      [...it.hard.map((f) => row(f, f.text)), ...it.preferences.map((p) => row(p, `prefers (weight ${p.weight})`)), ...it.unknown.map((u) => row(u, u.text))]) +
      (it.not_understood.length ? `<p class="field-label">Not understood (not used)</p>${list(it.not_understood)}` : "");
  }
  if (key === "retrieval") return tbl(["Opportunity", "Proposed?", "Why", "Concepts derived from the record"], t.retrieval.map((r) =>
    `<tr><td>${esc(r.title)}</td><td>${r.candidate ? badge("proposed", "pass") : badge("no")}</td><td>${esc(r.reason)}</td><td>${Object.entries(r.derived_concepts).map(([k, v]) => `${esc(k)} <q>${esc(v[0])}</q>`).join("; ") || "–"}</td></tr>`));
  if (key === "feasibility") return t.feasibility.length ? tbl(["Candidate", ...CHECKS, "Result"], t.feasibility.map((h) =>
    `<tr><td>${esc(h.title)}</td>${CHECKS.map((n) => `<td>${h.checks.filter((c) => c.check === n).map((c) => `${badge(c.status, c.status)}<div class="hint">${esc(c.detail)}</div>`).join("")}</td>`).join("")}<td>${badge(h.status, confClass(h.status))}</td></tr>`)) : `<p class="muted">No candidates to check.</p>`;
  if (key === "fit") return t.fit.length ? tbl(["Candidate", "Relevance", "Score", "Supported", "Not supported", "Conflicts", "Match level (relevance × feasibility)"], t.fit.map((p) =>
    `<tr><td>${esc(p.title)}</td><td>${esc(p.relevance)}</td><td>${p.score.toFixed(2)}</td><td>${esc(p.supported.join(", ") || "–")}</td><td>${esc(p.unsupported.join(", ") || "–")}</td><td>${esc(p.conflicts.join(", ") || "–")}</td><td>${badge(p.match_level, levelClass(p.match_level))}</td></tr>`)) : `<p class="muted">No candidates.</p>`;
  if (key === "uncertainty") return t.uncertainty.length ? t.uncertainty.map((u) => `<p class="field-label">${esc(u.title)}</p>${tbl(["Kind", "Side", "What", "Action", "Blocks referral?"], u.items.map((i) => `<tr><td>${esc(i.kind.replace("_", " "))}</td><td>${esc(i.side)}</td><td>${esc(i.detail)}</td><td>${esc(i.action || "–")}</td><td>${i.blocks_referral ? "yes" : "no"}</td></tr>`))}`).join("") : `<p class="muted">Nothing uncertain.</p>`;
  if (key === "ranking") {
    const rk = t.ranking;
    return `<p><strong>${esc(rk.policy_label)}</strong>: ${esc(rk.policy_description)}</p><p class="hint">Within a band: ${esc(rk.tie_breaks.join(" → "))}</p>` +
      (rk.order.length ? tbl(["#", "Opportunity", "Match level", "Score", "Why here"], rk.order.map((o) => `<tr><td>${o.rank}</td><td>${esc(o.title)}</td><td>${esc(o.match_level)}</td><td>${o.score.toFixed(2)}</td><td>${esc(o.reason)}</td></tr>`)) : `<p class="muted">Nothing to rank.</p>`) +
      (rk.not_ranked.length ? `<p class="hint">Not ranked: ${esc(rk.not_ranked.map((n) => `${n.title} (${n.match_level})`).join("; "))}</p>` : "");
  }
  if (key === "explanation") return t.explanation.length ? `<ol>${t.explanation.map((x) => `<li><strong>${esc(x.title)}</strong>: ${esc(x.headline)}</li>`).join("")}</ol>` : `<p class="muted">No recommendation to explain.</p>`;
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

function baselineHtml(b) {
  const verdict = (lvl) => lvl === "relevant_but_infeasible" ? ["EXCLUDED", "excluded"] : lvl === "not_relevant" ? ["NOT RELEVANT", "unknown"] : ["OK", "pass"];
  return `<div class="cols2">
      <div><h4>Naive keyword search (top 3)</h4>${b.keyword_results.length ? `<ol>${b.keyword_results.map((k) => { const [t, c] = verdict(k.brokerage_match_level); return `<li><strong>${esc(k.title)}</strong> <span class="hint">matched ${esc(k.hits.join(", "))}</span><div>${badge(t, c)} <span class="hint">${esc(k.brokerage)}</span></div></li>`; }).join("")}</ol>` : `<p class="muted">No listing contains the words.</p>`}</div>
      <div><h4>Intelligent brokerage (top 3)</h4>${b.brokerage_results.length ? `<ol>${b.brokerage_results.map((r) => `<li><strong>${esc(r.title)}</strong> ${badge(r.match_level, levelClass(r.match_level))}</li>`).join("")}</ol>` : `<p class="muted">No recommendation.</p>`}</div>
    </div><p class="field-label">What the comparison shows</p>${list(b.findings)}<p class="hint">Query words: ${esc(b.query_words.join(", "))}</p>`;
}

function traceHtml(s) {
  const out = s.output, t = out.trace;
  const stages = STAGES.map(([key, name, hint], i) =>
    `<details class="stage"><summary><span class="n">${i + 1}</span><strong>${name}</strong> <span class="hint">${esc(hint)}</span></summary>${stageBody(key, t, out)}</details>`).join(`<div class="arrow" aria-hidden="true">↓</div>`);
  return `<div class="panel trace">
    <p class="hint">Step ${s.number}: ${esc(s.label)}. Expand any stage.</p>
    ${stages}
    <details class="stage extra"><summary><strong>Evidence layers</strong> <span class="hint">said · interpreted · record says · derived, kept apart</span></summary>${layersHtml(out.layers)}</details>
    <details class="stage extra"><summary><strong>Keyword search vs brokerage</strong> <span class="hint">same input, simpler approach</span></summary>${baselineHtml(s.baseline)}</details>
    <details class="stage extra"><summary><strong>Demo checklist</strong> <span class="hint">every scenario's stated outcomes</span></summary><div id="checklist"><button id="run-checklist" class="small">Run all scenarios</button></div></details>
  </div>`;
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

(async function init() {
  try {
    META = await api("/api/meta");
    fillStatic();
    wire();
    render();
  } catch (e) { showError("Could not reach the brokerage server: " + e.message); }
})();
