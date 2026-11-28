"use strict";
// The interface holds no matching logic. It keeps the journey as a list of
// actions, sends it to /api/run, and renders what the brokerage returns.

const EXAMPLE = "I would like to help people one to one, ideally using my digital skills. I can only volunteer weekday evenings. Online is fine, but I cannot travel more than three miles.";
const CASE_B = "I can no longer volunteer online. Everything else stays the same.";
const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const PERIODS = ["morning", "afternoon", "daytime", "evening"];
const CRED_STATUSES = ["verified", "claimed", "not_held", "unknown"];
const CHECKS = ["availability", "mode", "distance", "eligibility", "exclusions"];

let META = null;
let STEPS = [];
let SESSION = null;
let VIEW = -1;
let TAB = "recs";
const TITLES = {};

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const badge = (text, cls = "") => `<span class="badge ${cls}">${esc(text)}</span>`;
const statusClass = (s) => ({ "CONFIRMED": "confirmed", "NEEDS CHECKING": "needs", "EXCLUDED": "excluded" }[s] || s);
const list = (items, cls = "") => items && items.length ? `<ul class="${cls}">${items.map((i) => `<li>${esc(i)}</li>`).join("")}</ul>` : `<p class="muted">None.</p>`;

function fmt(v) {
  if (v === null || v === undefined) return "unknown";
  if (Array.isArray(v)) return v.length ? v.join(", ") : "none";
  if (typeof v === "boolean") return v ? "yes" : "no";
  return String(v);
}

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
    if (!steps.length) { STEPS = []; SESSION = null; VIEW = -1; showError(""); render(); return; }
    const s = await api("/api/run", { steps, policy: META.default_policy });
    STEPS = steps; SESSION = s; VIEW = s.steps.length - 1; showError(""); render();
  } catch (e) { showError(e.message); }
}
const push = (action) => run([...STEPS, action]);

// ---- controls -----------------------------------------------------------

function wireControls() {
  $("describe").onclick = () => {
    const text = $("statement").value.trim();
    if (!text) { showError("Type what the volunteer says first."); return; }
    $("statement").value = "";
    push({ action: "describe", statement: text });
  };
  $("use-example").onclick = () => { $("statement").value = EXAMPLE; $("statement").focus(); };
  $("case-b").onclick = () => push({ action: "describe", statement: CASE_B });
  $("verify").onclick = () => push({ action: "verify_credential", credential: "safeguarding_clearance", status: "verified" });
  $("policy").onchange = (e) => push({ action: "set_policy", policy: e.target.value });
  $("reset").onclick = () => run([]);
  $("load-scenario").onclick = () => {
    const sc = META.scenarios.find((s) => s.id === $("scenario").value);
    if (sc) run(sc.steps.slice());
  };
  document.querySelectorAll(".tabs button").forEach((b) => {
    b.onclick = () => { TAB = b.dataset.tab; renderTabs(); };
  });
  $("timeline").onclick = (e) => {
    const b = e.target.closest("button[data-step]");
    if (b) { VIEW = Number(b.dataset.step); render(); }
  };
  $("interpretation").addEventListener("click", onInterpClick);
  $("tab-recs").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-verify]");
    if (b) push({ action: "verify_credential", credential: b.dataset.verify, status: "verified" });
  });
}

function fillStaticControls() {
  $("scenario").innerHTML = META.scenarios.map((s) => `<option value="${esc(s.id)}">${esc(s.title)}</option>`).join("");
  $("policy").innerHTML = Object.entries(META.policies).map(([k, p]) => `<option value="${esc(k)}">${esc(p.label)}</option>`).join("");
  META.catalogue.forEach((o) => { TITLES[o.id] = o.title; });
}

// ---- render -------------------------------------------------------------

function current() { return SESSION && SESSION.steps[VIEW]; }

function render() {
  const has = !!SESSION;
  $("empty").hidden = has;
  $("result").hidden = !has;
  $("case-b").disabled = !has;
  $("verify").disabled = !has;
  $("policy").disabled = !has;
  $("describe").textContent = has ? "Add to what the volunteer said" : "Interpret and match";
  $("statement-hint").textContent = has
    ? "Say something new (e.g. a change in circumstances). Anything not mentioned is carried over."
    : "Describe what you'd like to do, in your own words.";
  renderTimeline();
  if (!has) return;
  const step = current();
  const policy = SESSION.steps[SESSION.steps.length - 1].output.policy;
  $("policy").value = policy;
  $("policy-desc").textContent = META.policies[policy].description;
  renderChanges(step);
  renderInterpretation(step.output.interpretation, VIEW === SESSION.steps.length - 1);
  renderTabs();
}

function stepSummary(s) {
  const d = s.detail;
  if (s.action === "describe") return `“${d.statement.length > 70 ? d.statement.slice(0, 70) + "…" : d.statement}”`;
  if (s.action === "correct") return `Corrected ${d.field} → ${fmt(d.value)}`;
  if (s.action === "verify_credential") return `Coordinator marked ${d.credential.replace(/_/g, " ")} ${d.status}`;
  if (s.action === "set_policy") return `Ranking policy: ${META.policies[d.policy].label}`;
  return s.action;
}

function renderTimeline() {
  if (!SESSION) { $("timeline").innerHTML = `<li class="muted">No steps yet.</li>`; return; }
  $("timeline").innerHTML = SESSION.steps.map((s, i) => {
    const recs = s.output.recommended.map((r) => r.volunteer.title).join(", ") || "no recommendation";
    return `<li><button data-step="${i}" ${i === VIEW ? 'aria-current="step"' : ""}>${esc(stepSummary(s))}<span class="what">→ ${esc(recs)}</span></button></li>`;
  }).join("");
}

function renderChanges(step) {
  const el = $("changes");
  const c = step.changes;
  if (!c) { el.hidden = true; return; }
  el.hidden = false;
  const fields = Object.entries(c.fields_changed).map(([k, v]) => `${k}: ${fmt(v.before)} → ${fmt(v.after)}`);
  if (c.policy) fields.push(`policy: ${c.policy.before} → ${c.policy.after}`);
  const roles = c.roles.map((r) => {
    const cat = r.category.before === r.category.after ? r.category.after : `${r.category.before} → ${r.category.after}`;
    const rank = `#${r.rank.before ?? "–"} → #${r.rank.after ?? "–"}`;
    const flips = r.checks_flipped.map((f) => `${f.check} ${f.before}→${f.after}`).join("; ");
    return `<li><strong>${esc(r.title)}</strong>: ${esc(cat)}, ${esc(rank)} <span class="muted">because ${esc(r.caused_by.join(", "))}${flips ? " (" + esc(flips) + ")" : ""}</span></li>`;
  }).join("");
  const ent = c.recommendations.entered.map((i) => TITLES[i]).join(", ") || "none";
  const left = c.recommendations.left.map((i) => TITLES[i]).join(", ") || "none";
  el.innerHTML = `<h2>What changed at step ${step.number}, and why</h2>
    <p><strong>Input changed:</strong> ${esc(fields.join("; ") || "nothing")}</p>
    <p><strong>Entered the top three:</strong> ${esc(ent)} · <strong>Left:</strong> ${esc(left)}</p>
    ${roles ? `<ul>${roles}</ul>` : `<p class="muted">No opportunity changed position.</p>`}`;
}

// ---- interpretation (FR2) -------------------------------------------------

function sourceBadges(f) {
  return badge(f.source.replace(/_/g, " "), f.source) + (f.carried ? badge("from earlier step") : "");
}

function renderInterpretation(it, editable) {
  const ed = (field, value) => editable ? ` <button class="edit" data-field="${esc(field)}" data-value='${esc(JSON.stringify(value ?? null))}'>edit</button>` : "";
  const hard = it.hard.map((f) => `<div class="fact"><div class="k">${esc(f.label)}${sourceBadges(f)}${ed(f.field, f.value)}</div>
      <div class="v">${esc(f.text)}</div>${f.quote ? `<q>${esc(f.quote)}</q>` : ""}${f.note ? `<div class="hint">${esc(f.note)}</div>` : ""}<div class="slot"></div></div>`).join("");
  const prefs = it.preferences.map((p) => `<div class="fact"><div class="k">weight ${esc(p.weight)}${sourceBadges(p)}${ed(p.field, p.weight)}</div>
      <div class="v">${esc(p.label)}</div>${p.quote ? `<q>${esc(p.quote)}</q>` : ""}${p.note ? `<div class="hint">${esc(p.note)}</div>` : ""}<div class="slot"></div></div>`).join("");
  const addPref = editable ? `<div class="editor"><select id="add-pref" aria-label="Add a preference">${Object.entries(META.concepts).map(([k, l]) => `<option value="${esc(k)}">${esc(l)}</option>`).join("")}</select><button class="small" id="add-pref-btn">Add preference</button></div>` : "";
  const unknown = it.unknown.map((u) => `<div class="fact"><div class="k">${esc(u.label)} ${badge("unknown", "unknown")}${u.field !== "preferences" ? ed(u.field, null) : ""}</div><div>${esc(u.text)}</div><div class="slot"></div></div>`).join("");
  const nu = it.not_understood.length ? `<h3>Not understood (not used)</h3>${list(it.not_understood)}` : "";
  $("interpretation").innerHTML = `
    <section><h3>Hard requirements <span class="hint">decide feasibility</span></h3>${hard || `<p class="muted">None stated.</p>`}</section>
    <section><h3>Preferences <span class="hint">affect ranking only</span></h3>${prefs || `<p class="muted">None stated.</p>`}${addPref}</section>
    <section><h3>Unknown or uncertain <span class="hint">never assumed</span></h3>${unknown || `<p class="muted">Nothing outstanding.</p>`}${nu}</section>`;
  const add = $("add-pref-btn");
  if (add) add.onclick = () => push({ action: "correct", field: `preference.${$("add-pref").value}`, value: 1 });
}

function editorHtml(field, value) {
  const save = `<button class="small primary" data-save="${esc(field)}">Save</button>`;
  if (field === "days" || field === "periods") {
    const opts = field === "days" ? DAYS : PERIODS;
    const cur = value || [];
    return opts.map((o) => `<label><input type="checkbox" value="${o}" ${cur.includes(o) ? "checked" : ""}> ${o}</label>`).join("") + save;
  }
  if (field === "online" || field === "in_person") {
    const v = value === true ? "yes" : value === false ? "no" : "unknown";
    return `<select>${["yes", "no", "unknown"].map((o) => `<option ${o === v ? "selected" : ""}>${o}</option>`).join("")}</select>${save}`;
  }
  if (field === "max_distance_miles") return `<input type="number" min="0" step="0.5" value="${value ?? ""}" placeholder="miles" aria-label="miles"> ${save}`;
  if (field.startsWith("credential.")) {
    return `<select>${CRED_STATUSES.map((o) => `<option ${o === value ? "selected" : ""}>${o}</option>`).join("")}</select>${save}`;
  }
  if (field.startsWith("preference.")) {
    return `<input type="number" min="0.1" max="3" step="0.5" value="${value ?? 1}" aria-label="weight"> ${save} <button class="small" data-remove="${esc(field)}">Remove</button>`;
  }
  if (field.startsWith("avoid.")) return `<button class="small" data-remove="${esc(field)}">Remove this exclusion</button>`;
  return "";
}

function readEditor(field, box) {
  if (field === "days" || field === "periods") return [...box.querySelectorAll("input:checked")].map((i) => i.value);
  if (field === "online" || field === "in_person") {
    const v = box.querySelector("select").value;
    return v === "yes" ? true : v === "no" ? false : null;
  }
  if (field === "max_distance_miles") { const v = box.querySelector("input").value; return v === "" ? null : Number(v); }
  if (field.startsWith("credential.")) return box.querySelector("select").value;
  if (field.startsWith("preference.")) return Number(box.querySelector("input").value);
  return null;
}

function onInterpClick(e) {
  const edit = e.target.closest("button.edit");
  if (edit) {
    const slot = edit.closest(".fact").querySelector(".slot");
    if (slot.innerHTML) { slot.innerHTML = ""; return; }
    slot.innerHTML = `<div class="editor">${editorHtml(edit.dataset.field, JSON.parse(edit.dataset.value))}</div>`;
    return;
  }
  const save = e.target.closest("button[data-save]");
  if (save) {
    const field = save.dataset.save;
    push({ action: "correct", field, value: readEditor(field, save.closest(".editor")) });
    return;
  }
  const rm = e.target.closest("button[data-remove]");
  if (rm) push({ action: "correct", field: rm.dataset.remove, value: null });
}

// ---- tabs ---------------------------------------------------------------

function renderTabs() {
  document.querySelectorAll(".tabs button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === TAB)));
  ["recs", "trace", "baseline", "catalogue"].forEach((t) => { $("tab-" + t).hidden = t !== TAB; });
  const step = current();
  if (!step) return;
  if (TAB === "recs") $("tab-recs").innerHTML = recsHtml(step.output, VIEW === SESSION.steps.length - 1);
  if (TAB === "trace") $("tab-trace").innerHTML = traceHtml(step.output);
  if (TAB === "baseline") $("tab-baseline").innerHTML = baselineHtml(step.baseline);
  if (TAB === "catalogue") $("tab-catalogue").innerHTML = catalogueHtml();
}

// ---- recommendations (FR7-FR10) -----------------------------------------

function checkLine(c) {
  return `<li>${badge(c.status, c.status)} <strong>${esc(c.check)}</strong>: ${esc(c.detail)}</li>`;
}

function recCard(r, editable) {
  const v = r.volunteer, c = r.coordinator;
  const needsCred = editable && c.constraints_checked.some((x) => x.check === "eligibility" && x.status === "unknown" && /safeguarding/.test(x.detail));
  return `<article class="card">
    <div class="title"><span class="rank">#${r.rank}</span><h3 style="margin:0">${esc(v.title)}</h3>${badge(r.status, statusClass(r.status))}${badge(c.category)}<span class="hint">fit score ${c.fit_score.toFixed(2)}</span></div>
    <p class="headline">${esc(r.headline)}</p>
    <div class="views">
      <div class="view"><h3>For the volunteer</h3>
        <p><strong>${esc(v.heading)}</strong> · ${esc(v.when_where)}</p>${list(v.why)}</div>
      <div class="view"><h3>For the coordinator: what do I need to know before acting?</h3>
        <p class="verdict">${esc(c.verdict)}</p>
        <h3>Actions before referral</h3>${c.actions_before_referral.length ? `<ol class="actions">${c.actions_before_referral.map((a) => `<li>${esc(a)}</li>`).join("")}</ol>` : `<p class="muted">None: every hard check is confirmed from the record.</p>`}
        ${needsCred ? `<button class="small" data-verify="safeguarding_clearance">Record: clearance verified</button>` : ""}
        <h3>Why it was matched</h3>${list(c.why_matched)}
        <p><strong>Preferences satisfied:</strong> ${esc(c.preferences_satisfied.join(", ") || "none")} · <strong>Not satisfied:</strong> ${esc(c.preferences_not_satisfied.join(", ") || "none")}</p>
        <h3>Constraints checked</h3><ul>${c.constraints_checked.map(checkLine).join("")}</ul>
        <h3>Still uncertain</h3>${list(c.uncertain)}
        <h3>Conflicting signals</h3>${list(c.conflicts)}
        <h3>Assumptions relied on</h3>${list(c.assumptions)}
        <p class="hint">${esc(c.rank_reason)}</p>
      </div>
    </div></article>`;
}

function recsHtml(out, editable) {
  const recs = out.recommended.length ? out.recommended.map((r) => recCard(r, editable)).join("")
    : `<div class="card"><h3>No recommendation</h3><p>No opportunity is both relevant and free of a failed hard check. The system does not pad the list to reach three.</p></div>`;
  const also = out.also_viable.length ? `<div class="card"><h3>Also viable, beyond the top three</h3><ul>${out.also_viable.map((r) => `<li>${badge(r.status, statusClass(r.status))} <strong>${esc(r.volunteer.title)}</strong>: ${esc(r.headline)}</li>`).join("")}</ul></div>` : "";
  const excl = out.excluded.length ? `<div class="card"><h3>Excluded by a hard check</h3><ul>${out.excluded.map((e) => `<li>${badge("EXCLUDED", "excluded")} <strong>${esc(e.title)}</strong>: ${esc(e.reason)}${e.would_have_matched.length ? ` <span class="muted">(would have matched ${esc(e.would_have_matched.join(", "))})</span>` : ""}</li>`).join("")}</ul></div>` : "";
  const nc = out.not_candidates.length ? `<div class="card"><h3>Not put forward by retrieval</h3><ul>${out.not_candidates.map((n) => `<li><strong>${esc(n.title)}</strong> <span class="muted">is about ${esc(n.about.join(", ") || "nothing recognised")}, which the volunteer did not ask for.</span></li>`).join("")}</ul></div>` : "";
  return recs + also + excl + nc;
}

// ---- trace (FR12) ---------------------------------------------------------

function stage(n, title, body, hint = "") {
  return `<section class="stage"><h3><span class="n">${n}</span>${esc(title)} ${hint ? `<span class="hint">${esc(hint)}</span>` : ""}</h3>${body}</section>`;
}

function traceHtml(out) {
  const t = out.trace;
  const it = t.interpreted;
  const cand = `<div class="scroll"><table><tr><th>Opportunity</th><th>Put forward?</th><th>Shared with the volunteer</th><th>Concepts derived from the record</th></tr>${t.candidates.map((c) => `<tr><td>${esc(c.title)}</td><td>${c.candidate ? badge("candidate", "pass") : badge("no")}</td><td>${esc(c.shared.join(", ") || "–")}</td><td>${Object.entries(c.derived_concepts).map(([k, v]) => `${esc(k)} <q>${esc(v[0])}</q>`).join("; ") || "–"}</td></tr>`).join("")}</table></div>`;
  const hard = t.hard_checks.length ? `<div class="scroll"><table><tr><th>Candidate</th>${CHECKS.map((c) => `<th>${c}</th>`).join("")}<th>Result</th></tr>${t.hard_checks.map((h) => `<tr><td>${esc(h.title)}</td>${CHECKS.map((name) => `<td>${h.checks.filter((c) => c.check === name).map((c) => `${badge(c.status, c.status)}<div class="hint">${esc(c.detail)}</div>`).join("")}</td>`).join("")}<td>${badge(h.feasibility, statusClass(h.feasibility))}</td></tr>`).join("")}</table></div>` : `<p class="muted">No candidates to check.</p>`;
  const fit = t.preference_fit.length ? `<div class="scroll"><table><tr><th>Candidate</th><th>Fit</th><th>Score</th><th>Supported</th><th>Not supported</th><th>Conflicts</th></tr>${t.preference_fit.map((p) => `<tr><td>${esc(p.title)}</td><td>${esc(p.fit)}</td><td>${p.score.toFixed(2)}</td><td>${esc(p.supported.join(", ") || "–")}</td><td>${esc(p.not_supported.join(", ") || "–")}</td><td>${esc(p.conflicts.join(", ") || "–")}</td></tr>`).join("")}</table></div>` : `<p class="muted">No candidates.</p>`;
  const unc = t.uncertainty.length ? `<ul>${t.uncertainty.map((u) => `<li><strong>${esc(u.title)}</strong>${list(u.unknown.map((x) => "Unknown: " + x).concat(u.assumptions.map((x) => "Assumption: " + x)))}</li>`).join("")}</ul>` : `<p class="muted">Nothing uncertain.</p>`;
  const rk = t.ranking;
  const ranking = `<p><strong>${esc(rk.policy_label)}</strong>: ${esc(rk.policy_description)}</p>
    <p class="hint">Within a band: ${esc(rk.tie_breaks.join(" → "))}</p>
    ${rk.order.length ? `<table><tr><th>#</th><th>Opportunity</th><th>Category</th><th>Score</th></tr>${rk.order.map((o) => `<tr><td>${o.rank}</td><td>${esc(o.title)}</td><td>${esc(o.category)}</td><td>${o.score.toFixed(2)}</td></tr>`).join("")}</table>` : `<p class="muted">Nothing to rank.</p>`}`;
  const recs = t.recommendation.length ? `<ol>${t.recommendation.map((i) => `<li>${esc(TITLES[i])}</li>`).join("")}</ol>` : `<p class="muted">No recommendation.</p>`;
  const expl = out.recommended.length ? `<ol>${out.recommended.map((r) => `<li>${esc(r.headline)}</li>`).join("")}</ol>` : `<p class="muted">Nothing to explain.</p>`;
  return stage(1, "Volunteer statement", list(t.statement)) +
    stage(2, "Interpreted needs", `<p>${it.hard.length} hard requirement(s): ${esc(it.hard.map((h) => `${h.label} = ${h.text}`).join("; ") || "none")}</p>
      <p>${it.preferences.length} preference(s): ${esc(it.preferences.map((p) => `${p.label} (${p.weight})`).join("; ") || "none")}</p>
      <p>${it.unknown.length} unknown: ${esc(it.unknown.map((u) => u.label).join("; ") || "none")}</p>`, "full detail above") +
    stage(3, "Candidate opportunities", cand, "retrieval: shared concepts, any wording") +
    stage(4, "Hard checks", hard, "PASS / FAIL / UNKNOWN, before any ranking") +
    stage(5, "Preference fit", fit, "never overrides a failed check") +
    stage(6, "Uncertainty", unc) +
    stage(7, "Ranking", ranking) +
    stage(8, "Recommendation", recs, "at most three") +
    stage(9, "Explanation", expl);
}

// ---- baseline (FR13) ------------------------------------------------------

function baselineHtml(b) {
  const kw = b.keyword_results.length ? `<ol>${b.keyword_results.map((k) => `<li><strong>${esc(k.title)}</strong> <span class="hint">matched ${esc(k.hits.join(", "))}</span><div>${badge(k.brokerage_category === "excluded" ? "EXCLUDED" : k.brokerage_category === "not_candidate" ? "NOT A CANDIDATE" : "OK", k.brokerage_category === "excluded" ? "excluded" : k.brokerage_category === "not_candidate" ? "unknown" : "pass")} <span class="hint">Brokerage: ${esc(k.brokerage)}</span></div></li>`).join("")}</ol>` : `<p class="muted">No listing contains any of the words.</p>`;
  const br = b.brokerage_results.length ? `<ol>${b.brokerage_results.map((r) => `<li><strong>${esc(r.title)}</strong> ${badge(r.category)}</li>`).join("")}</ol>` : `<p class="muted">No recommendation.</p>`;
  return `<div class="card"><h3>Same input, two approaches</h3>
    <p class="hint">Keyword search counts exact word matches in each listing's title and activity text. It has no concepts, no constraints, and no understanding of “no longer”. Query words: ${esc(b.query_words.join(", "))}</p>
    <div class="compare"><div class="view"><h3>Naive keyword search (top 3)</h3>${kw}</div><div class="view"><h3>Intelligent brokerage (top 3)</h3>${br}</div></div>
    <h3>What the comparison shows</h3><ul class="findings">${b.findings.map((f) => `<li>${esc(f)}</li>`).join("")}</ul></div>`;
}

// ---- opportunity records (FR3) --------------------------------------------

function catalogueHtml() {
  return `<p class="hint">Each opportunity has two layers. ${badge("record", "record")} means the provider's record says it explicitly. ${badge("derived", "derived")} means the system derived it from the record's wording and does not present it as a provider fact.</p>
  <div class="opp-grid">${META.catalogue.map((o) => `<article class="card"><h3 style="margin-top:0">${esc(o.title)}</h3>
    <h3>Layer 1 · the provider's record (verbatim)</h3>
    <table>${Object.entries(o.record).map(([k, v]) => `<tr><th>${esc(k.replace(/_/g, " "))}</th><td>${esc(v)}</td></tr>`).join("")}</table>
    <h3>Layer 2 · structured attributes</h3>
    <table>${o.attributes.map((a) => `<tr><th>${esc(a.name.replace(/_/g, " "))}</th><td>${esc(fmt(a.value))} ${badge(a.provenance.replace(/_/g, " "), a.provenance)}${a.quote ? ` <q>${esc(a.quote)}</q>` : ""}${a.note ? `<div class="hint">${esc(a.note)}</div>` : ""}</td></tr>`).join("")}</table>
    <h3>Derived activity concepts</h3>${o.derived_concepts.length ? `<ul>${o.derived_concepts.map((c) => `<li>${esc(c.label)} ${badge("derived", "derived")} <q>${esc(c.phrases.join(", "))}</q></li>`).join("")}</ul>` : `<p class="muted">None recognised.</p>`}
  </article>`).join("")}</div>`;
}

// ---- start ----------------------------------------------------------------

(async function init() {
  try {
    META = await api("/api/meta");
    fillStaticControls();
    wireControls();
    render();
  } catch (e) { showError("Could not reach the brokerage server: " + e.message); }
})();
