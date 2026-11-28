"use strict";
// Presentation only. The page keeps the journey as a list of actions, sends it to
// /api/run, and renders what the brokerage engine returns. Every status, reason and
// ranking on the page comes from the server; the page makes no matching decision.

const CHECKS = ["availability", "mode", "distance", "eligibility"];
const STAGES = [
  ["input", "Input", "what the volunteer said"],
  ["interpretation", "Interpretation", "what the broker understood, with the words behind it"],
  ["retrieval", "Retrieval", "which roles were considered, and why (proposes; never decides)"],
  ["feasibility", "Feasibility", "hard checks: PASS / FAIL / UNKNOWN"],
  ["fit", "Fit", "preference fit, separate from feasibility"],
  ["uncertainty", "Uncertainty", "missing facts and assumptions"],
  ["ranking", "Ranking", "explicit policy, then tie-breaks"],
  ["explanation", "Explanation", "evidence-based reasons"],
  ["decision_support", "Decision support", "what must happen before referral"],
];

let META = null;
let STEPS = [];
let VIEWS = null;
let PERSPECTIVE = "volunteer";
let EVALUATION = null;

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const badge = (t, cls = "") => `<span class="badge ${cls}">${esc(t)}</span>`;
const cls = (s) => ({ "PASS": "pass", "FAIL": "fail", "UNKNOWN": "unknown", "NONE LISTED": "notlisted", "VERIFIED": "pass",
  "Confirmed": "pass", "Needs confirmation": "unknown", "Excluded": "fail", "CONFIRMED": "pass", "NEEDS CONFIRMATION": "unknown", "EXCLUDED": "fail",
  "Strong fit": "strong", "Partial fit": "partial", "No preference match": "nofit" }[s] || "");
const list = (items, c = "") => items && items.length ? `<ul class="${c}">${items.map((i) => `<li>${esc(i)}</li>`).join("")}</ul>` : `<p class="muted">None.</p>`;
const fmt = (v) => v === null || v === undefined ? "not stated" : Array.isArray(v) ? (v.length ? v.join(", ") : "none") : typeof v === "boolean" ? (v ? "yes" : "no") : String(v);
const head = (n, title, caption) => `<h2><span class="n">${n}</span>${esc(title)}</h2>${caption ? `<p class="caption">${esc(caption)}</p>` : ""}`;
const sec = (id) => META.guide.sections.find((s) => s.id === id);

async function api(path, body) {
  const r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}
function showError(m) { $("error").textContent = m; $("error").hidden = !m; }

async function run(steps) {
  try {
    VIEWS = await api("/api/run", { steps, audiences: ["coordinator", "panel"], policy: META.default_policy });
    STEPS = steps; showError(""); render();
  } catch (e) { showError(e.message); }
}
const push = (a) => run([...STEPS, a]);
const latest = (aud = "panel") => VIEWS[aud].steps[VIEWS[aud].steps.length - 1];
const caseBIndex = () => VIEWS.panel.steps.findIndex((s) => s.action === "describe" && s.detail.statement === META.cases.B.statement);

// ---- wiring --------------------------------------------------------------------

function wire() {
  $("run").onclick = () => {
    const t = $("statement").value.trim();
    if (!t) { showError("Type what the volunteer says first."); return; }
    run([{ action: "describe", statement: t }]);
  };
  $("reset").onclick = startCaseA;
  document.body.addEventListener("click", onClick);
  document.body.addEventListener("change", onChange);
}

function onClick(e) {
  const b = e.target.closest("button");
  if (!b) return;
  if (b.dataset.perspective) { PERSPECTIVE = b.dataset.perspective; render(); }
  else if (b.id === "apply-b") push({ action: "describe", statement: META.cases.B.statement });
  else if (b.id === "back-a") startCaseA();
  else if (b.dataset.removePref) push({ action: "correct", field: `preference.${b.dataset.removePref}`, value: null });
  else if (b.dataset.weightPref) push({ action: "correct", field: `preference.${b.dataset.weightPref}`, value: Number(b.dataset.weight) });
  else if (b.id === "add-pref") push({ action: "correct", field: `preference.${$("add-pref-concept").value}`, value: 1 });
  else if (b.id === "apply-distance") {
    const v = $("ctl-distance").value;
    push({ action: "correct", field: "max_distance_miles", value: v === "" ? null : Number(v) });
  } else if (b.id === "run-evaluation") renderEvaluation();
}

function onChange(e) {
  const t = e.target;
  if (t.dataset.day || t.dataset.period) {
    const days = [...document.querySelectorAll("input[data-day]:checked")].map((i) => i.dataset.day);
    const periods = [...document.querySelectorAll("input[data-period]:checked")].map((i) => i.dataset.period);
    push({ action: "set_availability", days, periods });
  } else if (t.id === "ctl-online" || t.id === "ctl-in-person") {
    const v = t.value === "yes" ? true : t.value === "no" ? false : null;
    push({ action: "correct", field: t.id === "ctl-online" ? "online" : "in_person", value: v });
  } else if (t.id === "ctl-clearance") {
    push(t.value === "verified" ? { action: "verify_credential", credential: "safeguarding_clearance", status: "verified" }
      : { action: "correct", field: "credential.safeguarding_clearance", value: t.value === "" ? null : t.value });
  } else if (t.id === "ctl-policy") push({ action: "set_policy", policy: t.value });
}

function startCaseA() {
  $("statement").value = META.cases.A.statement;
  run([{ action: "describe", statement: META.cases.A.statement }]);
}

// ---- render ------------------------------------------------------------------------

function render() {
  if (!VIEWS) return;
  const p = latest();
  $("s-understood").innerHTML = understoodHtml(p);
  $("s-checked").innerHTML = checkedHtml(p.output.story);
  $("s-recommendations").innerHTML = recommendationsHtml(p);
  $("s-coordinator").innerHTML = coordinatorHtml(p.output.story);
  $("s-change").innerHTML = changeHtml();
  $("s-compare").innerHTML = compareHtml(p.baseline);
  $("s-inspect").innerHTML = inspectHtml(p);
}

function renderStatic() {
  const g = META.guide, idea = g.idea;
  $("s-idea").innerHTML = head(1, sec("idea").title) + `<p class="lead">${esc(idea.personal)}</p><p class="hint">${esc(idea.caveat)}</p>
    <div class="principle"><p class="field-label">The product principle</p><p>${esc(idea.principle)}</p></div><p>${esc(idea.two_sides)}</p>`;
  $("input-caption").textContent = sec("input").caption;
  const f = (t) => t.replace(/\{(\w+)\}/g, (_, k) => META.facts[k] ?? `{${k}}`);
  $("s-limits").innerHTML = head(8, sec("limits").title) + `<table class="limits">${g.limitations.map((l) => `<tr><th>${esc(l.title)}</th><td>${esc(l.detail)}${l.fact ? `<div class="fact">${esc(f(l.fact))}</div>` : ""}<div class="hint">Next: ${esc(l.next)}</div></td></tr>`).join("")}</table>
    <h3>Research before a real pilot</h3>${list(g.research_before_pilot)}`;
}

// ---- 3. what the broker understood --------------------------------------------------

function tri(id, v) {
  const sel = v === true ? "yes" : v === false ? "no" : "";
  return `<select id="${id}">${[["yes", "yes"], ["no", "no"], ["", "not stated"]].map(([k, l]) => `<option value="${k}" ${k === sel ? "selected" : ""}>${l}</option>`).join("")}</select>`;
}

function understoodHtml(p) {
  const h = p.output.heard, raw = h.raw, voc = META.vocabulary;
  const row = (r, control) => `<tr><th>${esc(r.label)}</th><td><strong>${esc(r.value)}</strong>${r.note ? ` <span class="hint">(${esc(r.note)})</span>` : ""}
      <div class="src">${esc(r.source)}${r.quote ? ` · <q>${esc(r.quote)}</q>` : ""}</div></td><td class="ctl">${control || ""}</td></tr>`;
  const ctl = {
    "Availability": `<div class="checks-inline">${voc.days.map((d) => `<label><input type="checkbox" data-day="${d}" ${raw.days && raw.days.includes(d) ? "checked" : ""}> ${d}</label>`).join("")}</div>
      <div class="checks-inline">${voc.periods.map((x) => `<label><input type="checkbox" data-period="${x}" ${raw.periods && raw.periods.includes(x) ? "checked" : ""}> ${x}</label>`).join("")}</div>`,
    "Mode": `<label>Online ${tri("ctl-online", raw.online)}</label> <label>In person ${tri("ctl-in-person", raw.in_person)}</label>`,
    "Maximum travel": `<input id="ctl-distance" type="number" min="0" step="0.5" value="${raw.max_distance_miles ?? ""}" aria-label="miles"> miles <button id="apply-distance" class="small">Apply</button>`,
    "Eligibility": `<select id="ctl-clearance">${[["", "not mentioned"], ["unknown", "unknown"], ["claimed", "says they hold it"], ["verified", "verified"], ["not_held", "not held"]].map(([k, l]) => `<option value="${k}" ${(raw.safeguarding_clearance ?? "") === k ? "selected" : ""}>${l}</option>`).join("")}</select>`,
  };
  const prefRow = (r) => row(r, `<button class="small" data-weight-pref="${esc(r.concept)}" data-weight="${r.weight < 1 ? 1 : 0.5}">${r.weight < 1 ? "make it main" : "make it 'if possible'"}</button> <button class="small" data-remove-pref="${esc(r.concept)}">remove</button>`);
  const have = new Set(h.preferences.map((r) => r.concept));
  const add = `<select id="add-pref-concept" aria-label="Preference to add">${Object.entries(META.concepts).filter(([k]) => !have.has(k)).map(([k, l]) => `<option value="${esc(k)}">${esc(l)}</option>`).join("")}</select> <button id="add-pref" class="small">add a preference</button>`;
  const unknown = p.output.interpretation.unknown.map((u) => `${u.label}: ${u.text}`);
  const cc = p.case_check;
  const caseLine = cc ? `<p class="hint">Compared with the supplied case file (${esc(cc.title)}): ${cc.differences.length ? esc(cc.differences.map((d) => `${d.field.replace("preference.", "")}: interpreted ${fmt(d.interpreted)}, case file ${fmt(d.case_file)}`).join("; ")) : "agrees on every field"}.${cc.differences.some((d) => d.field.startsWith("preference.")) ? " The difference comes from reading \"ideally\" as a softer preference. The top three are the same either way." : ""}</p>` : "";
  const last = latest();
  const corrected = ["correct", "set_availability", "verify_credential"].includes(last.action);
  const just = corrected && last.transition ? `<div class="justchanged"><p class="field-label">Rerun after your correction</p>${list(last.transition.what_changed.concat(last.transition.why))}</div>` : "";
  return head(3, sec("understood").title, sec("understood").caption) + just + `
    <div class="cols3">
      <div><h3>Hard requirements <span class="hint">must be satisfied</span></h3><table class="understood">${h.requirements.map((r) => row(r, ctl[r.label])).join("")}</table></div>
      <div><h3>Preferences <span class="hint">used for ranking only</span></h3><table class="understood">${h.preferences.map(prefRow).join("") || "<tr><td class='muted'>None stated.</td></tr>"}</table><p>${add}</p></div>
      <div><h3>Uncertain <span class="hint">not yet confirmed</span></h3>${list(unknown)}${h.not_understood.length ? `<p class="field-label">Not used</p>${list(h.not_understood)}` : ""}</div>
    </div>
    <p class="hint">${esc(META.guide.understanding_limits)} (${esc(META.facts.concepts)} concepts, ${esc(META.facts.phrases)} phrases.) For example, "individually" supports one to one, "smartphone basics" supports digital support, and "Online is fine" is read as a way of taking part, not as a digital skill.</p>${caseLine}`;
}

// ---- 4. found and checked -----------------------------------------------------------

function checkedHtml(s) {
  const found = s.considered.map((c) => `<li><strong>${esc(c.title)}</strong>${c.because.map((b) => `<div class="because">${esc(b.need)}: ${b.from_words ? `the volunteer said <q>${esc(b.you_said)}</q>` : "asked for"}, the role says <q>${esc(b.listing_says)}</q></div>`).join("")}</li>`).join("");
  const table = `<div class="scroll"><table class="feas"><tr><th>Opportunity</th><th>Fit</th>${CHECKS.map((c) => `<th>${c[0].toUpperCase() + c.slice(1)}</th>`).join("")}<th>Feasibility</th></tr>
    ${s.feasibility.map((f) => `<tr><td><strong>${esc(f.title)}</strong>${f.considered ? "" : `<div class="hint">not considered: offers nothing asked for</div>`}</td><td>${badge(f.fit, cls(f.fit))}</td>${CHECKS.map((n) => { const c = f.checks[n]; return `<td>${c ? `${badge(c.shown, cls(c.shown))}<div class="hint">${esc(c.detail)}</div>` : "–"}</td>`; }).join("")}<td>${badge(f.result, cls(f.result))}</td></tr>`).join("")}</table></div>`;
  return head(4, sec("checked").title, sec("checked").caption) + `<h3>Considered</h3><ul class="considered">${found}</ul>
    ${s.not_considered.length ? `<p class="hint">Not considered: ${esc(s.not_considered.map((n) => `${n.title} (${n.about.join(", ")})`).join("; "))}</p>` : ""}
    <h3>Checked</h3>${table}`;
}

// ---- 5. recommendations -------------------------------------------------------------

function practical(r) {
  return `<ul class="practical">${r.practical.map((x) => `<li>${badge(x.status, cls(x.status))} <strong>${esc(x.check)}</strong> ${esc(x.detail)}</li>`).join("")}</ul>`;
}

function volunteerCard(r) {
  return `<article class="card">
    <div class="title"><span class="rank">${r.rank}</span><h3>${esc(r.title)}</h3></div>
    <dl class="kv"><dt>Fit</dt><dd>${badge(r.fit, cls(r.fit))}</dd><dt>Feasibility</dt><dd>${badge(r.status, cls(r.status))}</dd>
      <dt>Evidence</dt><dd>${esc(r.evidence_phrases.join(", "))}</dd><dt>When and where</dt><dd>${practical(r)}</dd>
      <dt>Why</dt><dd>${esc(r.reason.join(" "))} <span class="hint">${esc(r.next_step)}</span></dd>
      ${r.open.length || r.conflicts.length ? `<dt>Still open</dt><dd>${list([...r.open, ...r.conflicts])}</dd>` : ""}</dl>
  </article>`;
}

function coordinatorCard(r) {
  return `<article class="card">
    <div class="title"><span class="rank">${r.rank}</span><h3>${esc(r.title)}</h3>${badge(r.fit, cls(r.fit))}${badge(r.status, cls(r.status))}</div>
    <p><strong>${esc(r.verdict)}.</strong> Eligibility: ${esc(r.eligibility)}.</p>
    <div class="cols2">
      <div><p class="field-label">Why it is recommended</p><p>${esc(r.why_considered)}</p><p class="hint">${esc(r.rank_reason)}</p>
        ${r.conflicts.length ? `<p class="field-label">Conflicting signal</p>${list(r.conflicts)}` : ""}</div>
      <div><p class="field-label">Check with the organisation</p>${list(r.check_with_organisation)}
        <p class="field-label">Ask the volunteer</p>${list(r.ask_the_volunteer)}
        ${r.worth_confirming.length ? `<p class="field-label">Worth confirming (not blocking)</p>${list(r.worth_confirming)}` : ""}</div>
    </div>
  </article>`;
}

function recommendationsHtml(p) {
  const s = p.output.story, alt = p.policy_alternative;
  const toggle = `<div class="perspective" role="group" aria-label="Perspective">${[["volunteer", "Volunteer's view"], ["coordinator", "Coordinator's view"]].map(([k, l]) => `<button data-perspective="${k}" aria-pressed="${PERSPECTIVE === k}">${l}</button>`).join("")}</div>`;
  const recs = s.recommendations.length ? s.recommendations.map(PERSPECTIVE === "volunteer" ? volunteerCard : coordinatorCard).join("")
    : noResultHtml(p.output.no_result);
  const others = Object.values(alt.alternatives).map((a) => `<p class="hint">Under <strong>${esc(a.label)}</strong> instead: ${a.same_as_current ? "the same three, in the same order" : esc(a.order.join(" → ") || "nothing")}.</p>`).join("");
  const policy = `<div class="policy"><label class="field-label" for="ctl-policy">Ranking policy</label>
      <select id="ctl-policy">${Object.entries(META.policies).map(([k, v]) => `<option value="${k}" ${k === p.output.policy ? "selected" : ""}>${esc(v.label)}</option>`).join("")}</select>
      <span class="hint">${esc(alt.current.description)}</span>${others}<p class="hint">${esc(META.guide.policy_tradeoff)}</p></div>`;
  const rest = `<details><summary><strong>Feasible but not recommended</strong> (${s.feasible_not_recommended.length})</summary>${s.feasible_not_recommended.length ? `<ul>${s.feasible_not_recommended.map((x) => `<li><strong>${esc(x.title)}</strong> ${badge(x.fit, cls(x.fit))} ${badge(x.status, cls(x.status))} <span class="hint">${esc(x.why_not)}</span>${x.open.length ? `<div class="hint">Open: ${esc(x.open.join(" "))}</div>` : ""}</li>`).join("")}</ul>` : `<p class="muted">None.</p>`}</details>
    <details open><summary><strong>Excluded</strong> (${s.excluded.length}), with the actual reason</summary>${s.excluded.length ? `<ul>${s.excluded.map((x) => `<li><strong>${esc(x.title)}</strong> ${badge(x.fit, cls(x.fit))} ${esc(x.reason)}${x.would_match.length ? ` <span class="hint">(it would match ${esc(x.would_match.join(", "))})</span>` : ""}</li>`).join("")}</ul>` : `<p class="muted">None.</p>`}</details>`;
  return head(5, sec("recommendations").title, sec("recommendations").caption) + toggle + recs + policy + rest;
}

function noResultHtml(nr) {
  return nr ? `<div class="card noresult"><h3>${esc(nr.message)}</h3>${list(nr.why)}<p class="hint">${esc(nr.next_step)}</p></div>` : "";
}

// ---- 6. what the coordinator needs to verify ----------------------------------------

function coordinatorHtml(s) {
  const recs = s.recommendations;
  const rows = recs.map((r) => `<tr><td><strong>${esc(r.title)}</strong><div>${badge(r.status, cls(r.status))}</div></td><td>${list(r.check_with_organisation)}</td><td>${list(r.ask_the_volunteer)}</td></tr>`).join("");
  return head(6, sec("coordinator").title, sec("coordinator").caption) +
    (recs.length ? `<table class="todo"><tr><th>Recommendation</th><th>Check with the organisation</th><th>Ask the volunteer</th></tr>${rows}</table>` : `<p class="muted">No recommendation to progress.</p>`) +
    `<p class="hint">${esc(META.guide.design_decisions.find((d) => d.id === "human_confirmation").rule)}</p>`;
}

// ---- 7. the change in circumstances -------------------------------------------------

function changeHtml() {
  const i = caseBIndex();
  const top = head(7, sec("change").title, sec("change").caption);
  if (i < 0) {
    return top + `<blockquote>${esc(META.cases.B.statement)}</blockquote><button id="apply-b" class="primary">Apply Case B: the volunteer can no longer volunteer online</button>`;
  }
  const st = VIEWS.panel.steps[i], t = st.transition, ch = st.changes, story = st.output.story;
  const rows = (rs) => rs.length ? `<ol>${rs.map((r) => `<li><strong>${esc(r.title)}</strong> ${badge(r.fit, cls(r.fit))} ${badge(r.status, cls(r.status))}</li>`).join("")}</ol>` : `<p class="muted">No recommendation.</p>`;
  const flipped = ch ? ch.roles.filter((r) => r.checks_flipped.length).map((r) => `${r.title}: ${r.checks_flipped.map((f) => `${f.check} ${f.before.toUpperCase()} → ${f.after.toUpperCase()}`).join(", ")} (caused by ${r.caused_by.join(", ")})`) : [];
  const incomplete = story.feasibility.filter((f) => f.result === "Needs confirmation").map((f) => `${f.title}: ${Object.values(f.checks).filter((c) => c && c.status === "UNKNOWN").map((c) => c.detail).join(" ")}`);
  const possible = story.feasibility.filter((f) => f.result !== "Excluded").map((f) => `${f.title} (${f.fit.toLowerCase()}, ${f.result.toLowerCase()})`);
  const next = story.recommendations.flatMap((r) => [...r.check_with_organisation.map((x) => `${r.title} (organisation): ${x}`), ...r.ask_the_volunteer.map((x) => `${r.title} (volunteer): ${x}`)]);
  return top + `<blockquote>${esc(META.cases.B.statement)}</blockquote>
    <div class="transition"><h3>${esc(t.headline)}</h3>${list(t.what_changed)}
      <div class="cols2"><div><p class="field-label">Before (Case A)</p>${rows(t.previous)}</div><div><p class="field-label">After (Case B)</p>${rows(t.now)}</div></div>
      <p class="field-label">Why the ranking changed</p>${list(t.why)}
      <div class="cols2">
        <div><p class="field-label">Which check flipped</p>${list(flipped)}<p class="field-label">Still possible</p>${list(possible)}</div>
        <div><p class="field-label">Incomplete information</p>${list(incomplete)}<p class="field-label">What the coordinator should do next</p>${list(next)}</div>
      </div></div>
    <button id="back-a" class="ghost">Back to Case A</button>`;
}

// ---- comparison with keyword search -------------------------------------------------

function compareHtml(b) {
  const verdict = (lvl) => lvl === "relevant_but_infeasible" ? badge("Excluded", "fail") : lvl === "not_relevant" ? badge("Not relevant", "nofit") : lvl === "relevant_but_uncertain" ? badge("Needs confirmation", "unknown") : badge("Confirmed", "pass");
  return `<details class="compare"><summary><h2 class="inline">Compared with a simple keyword search</h2> <span class="hint">same statement, same seven records</span></summary>
    <div class="cols2">
      <div><p class="field-label">Keyword search (counts matching words)</p><ol>${b.keyword_results.map((k) => `<li><strong>${esc(k.title)}</strong> <span class="hint">matched ${esc(k.hits.join(", "))}</span><div>Broker: ${verdict(k.brokerage_match_level)}</div></li>`).join("")}</ol></div>
      <div><p class="field-label">Broker</p><ol>${b.brokerage_results.map((r) => `<li><strong>${esc(r.title)}</strong> ${badge(r.fit, cls(r.fit))} ${badge(r.status, cls(r.status))}</li>`).join("")}</ol></div>
    </div>
    <p class="field-label">What keyword search misses: relevance is not feasibility</p>${list(b.lessons.relevance_is_not_feasibility)}
    <p class="field-label">What the broker adds: linking different words, checking before ranking</p>${list(b.lessons.keyword_is_not_brokerage)}
    <p class="hint">Seven fictional records can't show real-world accuracy. This only shows what each approach does with the same input.</p></details>`;
}

// ---- for the panel: inspection --------------------------------------------------------

function tbl(h, rows) { return `<div class="scroll"><table><tr>${h.map((x) => `<th>${esc(x)}</th>`).join("")}</tr>${rows.join("")}</table></div>`; }

function stageBody(key, t) {
  if (key === "input") return list(t.input);
  if (key === "interpretation") return tbl(["Need", "Interpreted as", "Kind", "Volunteer's words"], [...t.interpretation.hard.map((f) => `<tr><td>${esc(f.label)}</td><td>${esc(f.text)}</td><td>${esc(f.kind)}</td><td>${f.quote ? `<q>${esc(f.quote)}</q>` : "–"}</td></tr>`), ...t.interpretation.preferences.map((p) => `<tr><td>${esc(p.label)}</td><td>weight ${esc(p.weight)}</td><td>${esc(p.kind)}</td><td>${p.quote ? `<q>${esc(p.quote)}</q>` : "–"}</td></tr>`)]);
  if (key === "retrieval") return tbl(["Opportunity", "Considered?", "Why", "Concepts derived from the record"], t.retrieval.map((r) => `<tr><td>${esc(r.title)}</td><td>${r.candidate ? "yes" : "no"}</td><td>${esc(r.reason)}</td><td>${esc(Object.entries(r.derived_concepts).map(([k, v]) => `${k} ("${v[0]}")`).join("; ") || "–")}</td></tr>`));
  if (key === "feasibility") return tbl(["Opportunity", "Checks", "Result"], t.feasibility.map((f) => `<tr><td>${esc(f.title)}</td><td>${f.checks.map((c) => `${badge(c.status.toUpperCase(), cls(c.status.toUpperCase()))} ${esc(c.check)}: ${esc(c.detail)}`).join("<br>")}</td><td>${badge(f.status, cls(f.status))}</td></tr>`));
  if (key === "fit") return tbl(["Opportunity", "Relevance", "Score", "Supported", "Not supported", "Conflicts", "Match level"], t.fit.map((p) => `<tr><td>${esc(p.title)}</td><td>${esc(p.relevance)}</td><td>${p.score.toFixed(2)}</td><td>${esc(p.supported.join(", ") || "–")}</td><td>${esc(p.unsupported.join(", ") || "–")}</td><td>${esc(p.conflicts.join(", ") || "–")}</td><td>${esc(p.match_level)}</td></tr>`));
  if (key === "uncertainty") return t.uncertainty.map((u) => `<p class="field-label">${esc(u.title)}</p>${tbl(["Kind", "Who can resolve it", "What", "Blocks referral"], u.items.map((i) => `<tr><td>${esc(i.kind.replace("_", " "))}</td><td>${i.side === "listing" ? "organisation" : "volunteer"}</td><td>${esc(i.detail)}</td><td>${i.blocks_referral ? "yes" : "no"}</td></tr>`))}`).join("") || `<p class="muted">Nothing uncertain.</p>`;
  if (key === "ranking") return `<p>${esc(t.ranking.policy_label)}: ${esc(t.ranking.policy_description)}</p><p class="hint">Tie-breaks in order: ${esc(t.ranking.tie_breaks.join(" → "))}. Distance is not a tie-break, so an online role gets no advantage from having no distance.</p>` + tbl(["#", "Opportunity", "Score", "Why here"], t.ranking.order.map((o) => `<tr><td>${o.rank}</td><td>${esc(o.title)}</td><td>${o.score.toFixed(2)}</td><td>${esc(o.reason)}</td></tr>`));
  if (key === "explanation") return list(t.explanation.map((x) => `${x.title}: ${x.headline}`));
  if (key === "decision_support") return list(t.decision_support.map((d) => `${d.title}: ${d.verdict}`));
  return "";
}

function inspectHtml(p) {
  const out = p.output, t = out.trace, L = out.layers;
  const stages = STAGES.map(([k, n, h]) => `<details class="stage"><summary><strong>${esc(n)}</strong> <span class="hint">${esc(h)}</span></summary>${stageBody(k, t)}</details>`).join("");
  const col = (title, body) => `<div class="layer"><p class="field-label">${esc(title)}</p>${body}</div>`;
  const layers = `<div class="layers">${col(L.labels.said, list(L.said.statements))}${col(L.labels.interpreted, list([...L.interpreted.hard.map((h) => `${h.label}: ${h.text} (${h.kind})`), ...L.interpreted.preferences.map((x) => `${x.label} (${x.kind})`)]))}${col(L.labels.record, L.record.map((r) => `<p><strong>${esc(r.title)}</strong><br><span class="hint">${esc(Object.values(r.record).join(" · "))}</span></p>`).join(""))}${col(L.labels.derived, L.derived.map((d) => `<p><strong>${esc(d.title)}</strong><br><span class="hint">${esc([...Object.entries(d.attributes).map(([k, a]) => `${k} = ${a.value} (from "${a.from}")`), ...Object.entries(d.concepts).map(([k, v]) => `${k} (from "${v[0]}")`)].join("; ") || "nothing derived")}</span></p>`).join(""))}</div>`;
  const decisions = META.guide.design_decisions.map((d) => `<details class="stage"><summary><strong>${esc(d.title)}</strong></summary><p>${esc(d.rule)}</p><p class="field-label">In this run</p>${list(out.design_examples[d.id])}<p class="hint">Decision log: ${esc(d.refs.join(", "))}</p></details>`).join("");
  return `<h2>For the panel: inspect the reasoning</h2>
    <details><summary><strong>Decision trace</strong> <span class="hint">every stage of the latest run</span></summary>${stages}</details>
    <details><summary><strong>Evidence layers</strong> <span class="hint">what was said · interpreted · recorded · derived</span></summary>${layers}</details>
    <details><summary><strong>Design decisions</strong></summary>${decisions}</details>
    <details><summary><strong>Designed-behaviour tests</strong> <span class="hint">eight tests; they show the logic behaves as designed, not real-world accuracy</span></summary><div id="evaluation"><button id="run-evaluation" class="small">Run the tests</button></div></details>`;
}

async function renderEvaluation() {
  const el = $("evaluation");
  el.innerHTML = `<p class="muted">Running…</p>`;
  try {
    const r = EVALUATION || (EVALUATION = await api("/api/evaluation"));
    el.innerHTML = `<p class="hint">${esc(r.disclaimer)}</p><p>${badge(`${r.passed}/${r.total} pass`, r.ok ? "pass" : "fail")}</p>` +
      tbl(["Test", "Expected", "Actual", "Result"], r.tests.map((x) => `<tr><td><strong>${x.number}. ${esc(x.title)}</strong><div class="hint">${esc(x.input.volunteer)}</div></td><td>${esc(x.expected)}</td><td>${list(x.actual)}</td><td>${badge(x.result, x.result === "PASS" ? "pass" : "fail")}<div class="hint">${esc(x.reason)}</div></td></tr>`));
  } catch (e) { el.innerHTML = `<p class="error">${esc(e.message)}</p>`; }
}

(async function init() {
  try {
    META = await api("/api/meta");
    renderStatic();
    wire();
    startCaseA();
  } catch (e) { showError("Could not reach the broker: " + e.message); }
})();
