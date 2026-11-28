"use strict";
// Presentation only. The page keeps the journey as a list of actions, sends it to
// /api/run with the current audience, and renders what comes back. It makes no
// matching, feasibility or ranking decision of its own (NFR5).

const EXAMPLE = "I would like to help people one to one, ideally using my digital skills. I can only volunteer weekday evenings. Online is fine, but I cannot travel more than three miles.";
const CASE_B = "I can no longer volunteer online. Everything else stays the same.";
const CHECKS = ["availability", "mode", "distance", "eligibility", "exclusions"];
const AUDIENCE_NOTES = {
  volunteer: "Volunteer view: what the volunteer sees. Ordinary language only, with no concepts, weights, scores or internal identifiers.",
  coordinator: "Coordinator view: decision support before referral. The volunteer's raw statement is not shown, only the needs taken from it.",
  panel: "Panel inspection: the full reasoning, for evaluating how the system works.",
};

let META = null;
let STEPS = [];
let SESSION = null;
let VIEW = -1;
let TAB = "recs";
let AUDIENCE = "panel";
const TITLES = {};

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const badge = (text, cls = "") => `<span class="badge ${cls}">${esc(text)}</span>`;
const statusClass = (s) => ({ "CONFIRMED": "confirmed", "NEEDS CHECKING": "needs", "EXCLUDED": "excluded" }[s] || s);
const kindBadge = (kind) => badge(kind, { supplied: "record", derived: "derived", inferred: "inferred", missing: "unknown" }[kind] || "");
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

async function run(steps, keepView = false) {
  try {
    if (!steps.length) { STEPS = []; SESSION = null; VIEW = -1; showError(""); render(); return; }
    const s = await api("/api/run", { steps, audience: AUDIENCE, policy: META.default_policy });
    STEPS = steps; SESSION = s;
    VIEW = keepView && VIEW >= 0 && VIEW < s.steps.length ? VIEW : s.steps.length - 1;
    showError(""); render();
  } catch (e) { showError(e.message); }
}
const push = (action) => run([...STEPS, action]);
const latest = () => VIEW === SESSION.steps.length - 1;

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
  $("scenario").onchange = describeScenario;
  $("load-scenario").onclick = () => {
    const sc = META.scenarios.find((s) => s.id === $("scenario").value);
    if (sc) run(sc.steps.slice());
  };
  document.querySelectorAll(".audience button").forEach((b) => {
    b.onclick = () => { AUDIENCE = b.dataset.audience; run(STEPS, true); };
  });
  document.querySelectorAll(".tabs button").forEach((b) => {
    b.onclick = () => { TAB = b.dataset.tab; renderTabs(); };
  });
  $("timeline").onclick = (e) => {
    const b = e.target.closest("button[data-step]");
    if (b) { VIEW = Number(b.dataset.step); render(); }
  };
  $("interpretation").addEventListener("click", onInterpClick);
  const verifyFromCard = (e) => {
    const b = e.target.closest("button[data-verify]");
    if (b) push({ action: "verify_credential", credential: b.dataset.verify, status: "verified" });
  };
  $("tab-recs").addEventListener("click", verifyFromCard);
  $("view-coordinator").addEventListener("click", verifyFromCard);
  $("tab-checklist").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-scenario]");
    if (!b) return;
    const sc = META.scenarios.find((s) => s.id === b.dataset.scenario);
    if (sc) { $("scenario").value = sc.id; describeScenario(); run(sc.steps.slice()); }
  });
}

function describeScenario() {
  const sc = META.scenarios.find((s) => s.id === $("scenario").value);
  $("scenario-desc").textContent = sc ? `Demonstrates: ${sc.demonstrates}. ${sc.steps.length} step(s).` : "";
}

function fillStaticControls() {
  $("scenario").innerHTML = META.scenarios.map((s) => `<option value="${esc(s.id)}">${esc(s.title)}</option>`).join("");
  $("policy").innerHTML = Object.entries(META.policies).map(([k, p]) => `<option value="${esc(k)}">${esc(p.label)}</option>`).join("");
  META.catalogue.forEach((o) => { TITLES[o.id] = o.title; });
  describeScenario();
}

// ---- render -------------------------------------------------------------

function current() { return SESSION && SESSION.steps[VIEW]; }

function render() {
  const has = !!SESSION;
  document.querySelectorAll(".audience button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.audience === AUDIENCE)));
  document.querySelectorAll("[data-for]").forEach((el) => { el.hidden = !el.dataset.for.split(" ").includes(AUDIENCE); });
  $("audience-note").textContent = AUDIENCE_NOTES[AUDIENCE];
  $("empty").hidden = has;
  ["volunteer", "coordinator", "panel"].forEach((a) => { $("view-" + a).hidden = !has || a !== AUDIENCE; });
  ["case-b", "verify", "policy"].forEach((id) => { $(id).disabled = !has; });
  $("describe").textContent = has ? "Tell us about a change" : "Find opportunities";
  $("statement-hint").textContent = has
    ? "Say what has changed. Anything not mentioned stays the same."
    : "Describe what you'd like to do, in your own words.";
  renderTimeline();
  if (!has) { $("changes").hidden = true; return; }
  const step = current();
  if (AUDIENCE === "panel") {
    const policy = SESSION.steps[SESSION.steps.length - 1].output.policy;
    $("policy").value = policy;
    $("policy-desc").textContent = META.policies[policy].description;
  }
  renderChanges(step);
  if (AUDIENCE === "volunteer") $("view-volunteer").innerHTML = volunteerHtml(step.output);
  if (AUDIENCE === "coordinator") $("view-coordinator").innerHTML = coordinatorHtml(step.output);
  if (AUDIENCE === "panel") { renderInterpretation(step.output.interpretation, latest()); renderTabs(); }
}

function renderTimeline() {
  if (!SESSION) { $("timeline").innerHTML = `<li class="muted">No steps yet.</li>`; return; }
  $("timeline").innerHTML = SESSION.steps.map((s, i) =>
    `<li><button data-step="${i}" ${i === VIEW ? 'aria-current="step"' : ""}>${esc(s.label)}<span class="what">→ ${esc(s.top.join(", ") || "no suggestion")}</span></button></li>`).join("");
}

function renderChanges(step) {
  const el = $("changes");
  const c = step.changes;
  if (!c || (Array.isArray(c) && !c.length)) { el.hidden = true; return; }
  el.hidden = false;
  if (AUDIENCE === "volunteer") { el.innerHTML = `<h2>What's changed</h2>${list(c)}`; return; }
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

// ---- volunteer level (NFR13) -------------------------------------------------

function volunteerHtml(out) {
  const cards = out.suggestions.length ? out.suggestions.map((s) => `<article class="card">
      <p class="hint">${esc(s.heading)}</p>
      <h3 style="margin:0 0 4px">${esc(s.title)}</h3>
      <p><strong>${esc(s.when_where)}</strong></p>
      ${list(s.why)}
      <p class="next">${esc(s.next_step)}</p></article>`).join("")
    : `<div class="card"><p>${esc(out.message)}</p></div>`;
  return `<section class="panel"><h2>What we understood</h2>${list(out.understood)}
      <h3>What we're not sure about</h3>${list(out.unsure)}</section>
    <h2 class="section-title">Suggestions for you</h2>${cards}`;
}

// ---- coordinator level (FR10, NFR10) ------------------------------------------

function needsHtml(n) {
  const row = (f, value) => `<tr><th>${esc(f.label)}</th><td>${esc(value)} ${kindBadge(f.kind)}${f.quote ? ` <q>${esc(f.quote)}</q>` : ""}${f.note ? `<div class="hint">${esc(f.note)}</div>` : ""}</td></tr>`;
  return `<section class="panel"><h2>The volunteer's needs</h2>
    <div class="interp">
      <section><h3>Hard requirements</h3><table>${n.hard.map((f) => row(f, f.text)).join("") || "<tr><td class='muted'>None stated.</td></tr>"}</table></section>
      <section><h3>Preferences</h3><table>${n.preferences.map((p) => row(p, `weight ${p.weight}`)).join("") || "<tr><td class='muted'>None stated.</td></tr>"}</table></section>
      <section><h3>Unknown or uncertain</h3><table>${n.unknown.map((u) => row(u, u.text)).join("") || "<tr><td class='muted'>Nothing outstanding.</td></tr>"}</table></section>
    </div></section>`;
}

function coordinatorCard(r, editable, withVolunteer) {
  const v = r.volunteer, c = r.coordinator;
  const verify = editable ? c.resolvable_credentials.map((k) => `<button class="small" data-verify="${esc(k)}">Record: ${esc(k.replace(/_/g, " "))} verified</button>`).join(" ") : "";
  const sb = c.score_breakdown;
  return `<article class="card">
    <div class="title"><span class="rank">#${r.rank}</span><h3 style="margin:0">${esc(v.title)}</h3>${badge(r.status, statusClass(r.status))}${badge(c.category)}</div>
    <p class="headline">${esc(r.headline)}</p>
    <div class="views">
      ${withVolunteer ? `<div class="view"><h3>What the volunteer sees</h3><p><strong>${esc(v.heading)}</strong> · ${esc(v.when_where)}</p>${list(v.why)}<p class="next">${esc(v.next_step)}</p></div>` : ""}
      <div class="view"><h3>What do I need to know before acting?</h3>
        <p class="verdict">${esc(c.verdict)}</p>
        <p><strong>Eligibility:</strong> ${esc(c.eligibility)}</p>
        <h3>Actions before referral</h3>${c.actions_before_referral.length ? `<ol class="actions">${c.actions_before_referral.map((a) => `<li>${esc(a)}</li>`).join("")}</ol>` : `<p class="muted">None: every hard check is confirmed from the record.</p>`}
        ${verify}
        <h3>Why it was matched</h3>${list(c.why_matched)}
        <p><strong>Preferences satisfied:</strong> ${esc(c.preferences_satisfied.join(", ") || "none")} · <strong>Not satisfied:</strong> ${esc(c.preferences_not_satisfied.join(", ") || "none")}</p>
        <h3>Constraints checked</h3><ul>${c.constraints_checked.map((x) => `<li>${badge(x.display, x.status)} <strong>${esc(x.check)}</strong>: ${esc(x.detail)}</li>`).join("")}</ul>
        <h3>Still uncertain</h3>${list(c.uncertain)}
        <h3>Conflicting signals</h3>${list(c.conflicts)}
        <h3>Assumptions relied on</h3>${list(c.assumptions)}
        <p class="hint">Fit score ${esc(sb.explained)}. ${esc(c.rank_reason)}</p>
        <p class="hint">${esc(c.decision_note)}</p>
      </div>
    </div></article>`;
}

function otherRolesHtml(out) {
  const also = out.also_viable.length ? `<div class="card"><h3>Also viable, beyond the top three</h3><ul>${out.also_viable.map((r) => `<li>${badge(r.status, statusClass(r.status))} <strong>${esc(r.volunteer.title)}</strong>: ${esc(r.headline)}</li>`).join("")}</ul></div>` : "";
  const excl = out.excluded.length ? `<div class="card"><h3>Excluded by a hard check</h3><ul>${out.excluded.map((e) => `<li>${badge("EXCLUDED", "excluded")} <strong>${esc(e.title)}</strong>: ${esc(e.reason)}${e.would_have_matched.length ? ` <span class="muted">(would have matched ${esc(e.would_have_matched.join(", "))})</span>` : ""}</li>`).join("")}</ul></div>` : "";
  const nc = out.not_candidates.length ? `<div class="card"><h3>Not put forward by retrieval</h3><ul>${out.not_candidates.map((n) => `<li><strong>${esc(n.title)}</strong> <span class="muted">is about ${esc(n.about.join(", ") || "nothing recognised")}, which the volunteer did not ask for.</span></li>`).join("")}</ul></div>` : "";
  return also + excl + nc;
}

function noRecs() {
  return `<div class="card"><h3>No recommendation</h3><p>No opportunity is both relevant and free of a failed hard check. The system does not pad the list to reach three.</p></div>`;
}

function coordinatorHtml(out) {
  const recs = out.recommended.length ? out.recommended.map((r) => coordinatorCard(r, latest(), false)).join("") : noRecs();
  return needsHtml(out.needs) + `<h2 class="section-title">Suggested opportunities</h2>${recs}` + otherRolesHtml(out);
}

// ---- panel level: interpretation (FR2, NFR2) ------------------------------------

function sourceBadges(f) {
  return kindBadge(f.kind) + (f.source !== "stated" && f.kind !== f.source ? badge(f.source.replace(/_/g, " "), f.source) : "") + (f.carried ? badge("from earlier step") : "");
}

function renderInterpretation(it, editable) {
  const ed = (field, value) => editable ? ` <button class="edit" data-field="${esc(field)}" data-value='${esc(JSON.stringify(value ?? null))}'>edit</button>` : "";
  const hard = it.hard.map((f) => `<div class="fact"><div class="k">${esc(f.label)}${sourceBadges(f)}${ed(f.field, f.value)}</div>
      <div class="v">${esc(f.text)}</div>${f.quote ? `<q>${esc(f.quote)}</q>` : ""}${f.note ? `<div class="hint">${esc(f.note)}</div>` : ""}<div class="slot"></div></div>`).join("");
  const prefs = it.preferences.map((p) => `<div class="fact"><div class="k">weight ${esc(p.weight)}${sourceBadges(p)}${ed(p.field, p.weight)}</div>
      <div class="v">${esc(p.label)}</div>${p.quote ? `<q>${esc(p.quote)}</q>` : ""}${p.note ? `<div class="hint">${esc(p.note)}</div>` : ""}<div class="slot"></div></div>`).join("");
  const addPref = editable ? `<div class="editor"><select id="add-pref" aria-label="Add a preference">${Object.entries(META.concepts).map(([k, l]) => `<option value="${esc(k)}">${esc(l)}</option>`).join("")}</select><button class="small" id="add-pref-btn">Add preference</button></div>` : "";
  const unknown = it.unknown.map((u) => `<div class="fact"><div class="k">${esc(u.label)} ${kindBadge(u.kind)}${u.field !== "preferences" ? ed(u.field, null) : ""}</div><div>${esc(u.text)}</div><div class="slot"></div></div>`).join("");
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
    const opts = META.vocabulary[field];
    const cur = value || [];
    return opts.map((o) => `<label><input type="checkbox" value="${o}" ${cur.includes(o) ? "checked" : ""}> ${o}</label>`).join("") + save;
  }
  if (field === "online" || field === "in_person") {
    const v = value === true ? "yes" : value === false ? "no" : "unknown";
    return `<select>${["yes", "no", "unknown"].map((o) => `<option ${o === v ? "selected" : ""}>${o}</option>`).join("")}</select>${save}`;
  }
  if (field === "max_distance_miles") return `<input type="number" min="0" step="0.5" value="${value ?? ""}" placeholder="miles" aria-label="miles"> ${save}`;
  if (field.startsWith("credential.")) return `<select>${META.vocabulary.credential_statuses.map((o) => `<option ${o === value ? "selected" : ""}>${o}</option>`).join("")}</select>${save}`;
  if (field.startsWith("preference.")) return `<input type="number" min="0.1" max="3" step="0.5" value="${value ?? 1}" aria-label="weight"> ${save} <button class="small" data-remove="${esc(field)}">Remove</button>`;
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
    slot.innerHTML = slot.innerHTML ? "" : `<div class="editor">${editorHtml(edit.dataset.field, JSON.parse(edit.dataset.value))}</div>`;
    return;
  }
  const save = e.target.closest("button[data-save]");
  if (save) { push({ action: "correct", field: save.dataset.save, value: readEditor(save.dataset.save, save.closest(".editor")) }); return; }
  const rm = e.target.closest("button[data-remove]");
  if (rm) push({ action: "correct", field: rm.dataset.remove, value: null });
}

// ---- panel level: tabs ---------------------------------------------------------

function renderTabs() {
  document.querySelectorAll(".tabs button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === TAB)));
  ["recs", "trace", "baseline", "catalogue", "checklist"].forEach((t) => { $("tab-" + t).hidden = t !== TAB; });
  const step = current();
  if (!step) return;
  const out = step.output;
  if (TAB === "recs") $("tab-recs").innerHTML = (out.recommended.length ? out.recommended.map((r) => coordinatorCard(r, latest(), true)).join("") : noRecs()) + otherRolesHtml(out);
  if (TAB === "trace") $("tab-trace").innerHTML = traceHtml(out);
  if (TAB === "baseline") $("tab-baseline").innerHTML = baselineHtml(step.baseline);
  if (TAB === "catalogue") $("tab-catalogue").innerHTML = catalogueHtml();
  if (TAB === "checklist") renderChecklist();
}

function stage(n, title, body, hint = "") {
  return `<section class="stage"><h3><span class="n">${n}</span>${esc(title)} ${hint ? `<span class="hint">${esc(hint)}</span>` : ""}</h3>${body}</section>`;
}

function traceHtml(out) {
  const t = out.trace;
  const it = t.interpreted;
  const cand = `<div class="scroll"><table><tr><th>Opportunity</th><th>Put forward?</th><th>Shared with the volunteer</th><th>Concepts derived from the record</th></tr>${t.candidates.map((c) => `<tr><td>${esc(c.title)}</td><td>${c.candidate ? badge("candidate", "pass") : badge("no")}</td><td>${esc(c.shared.join(", ") || "–")}</td><td>${Object.entries(c.derived_concepts).map(([k, v]) => `${esc(k)} <q>${esc(v[0])}</q>`).join("; ") || "–"}</td></tr>`).join("")}</table></div>`;
  const hard = t.hard_checks.length ? `<div class="scroll"><table><tr><th>Candidate</th>${CHECKS.map((c) => `<th>${c}</th>`).join("")}<th>Result</th></tr>${t.hard_checks.map((h) => `<tr><td>${esc(h.title)}</td>${CHECKS.map((name) => `<td>${h.checks.filter((c) => c.check === name).map((c) => `${badge(c.status, c.status)}<div class="hint">${esc(c.detail)}</div>`).join("")}</td>`).join("")}<td>${badge(h.feasibility, statusClass(h.feasibility))}</td></tr>`).join("")}</table></div>` : `<p class="muted">No candidates to check.</p>`;
  const fit = t.preference_fit.length ? `<div class="scroll"><table><tr><th>Candidate</th><th>Fit</th><th>Score, explained</th><th>Supported</th><th>Not supported</th><th>Conflicts</th></tr>${t.preference_fit.map((p) => `<tr><td>${esc(p.title)}</td><td>${esc(p.fit)}</td><td>${esc(p.score_explained)}</td><td>${esc(p.supported.join(", ") || "–")}</td><td>${esc(p.not_supported.join(", ") || "–")}</td><td>${esc(p.conflicts.join(", ") || "–")}</td></tr>`).join("")}</table></div>` : `<p class="muted">No candidates.</p>`;
  const unc = t.uncertainty.length ? `<ul>${t.uncertainty.map((u) => `<li><strong>${esc(u.title)}</strong>${list(u.unknown.map((x) => "Unknown: " + x).concat(u.assumptions.map((x) => "Assumption: " + x)))}</li>`).join("")}</ul>` : `<p class="muted">Nothing uncertain.</p>`;
  const rk = t.ranking;
  const ranking = `<p><strong>${esc(rk.policy_label)}</strong>: ${esc(rk.policy_description)}</p>
    <p class="hint">Within a band: ${esc(rk.tie_breaks.join(" → "))}</p>
    ${rk.order.length ? `<table><tr><th>#</th><th>Opportunity</th><th>Category</th><th>Score</th></tr>${rk.order.map((o) => `<tr><td>${o.rank}</td><td>${esc(o.title)}</td><td>${esc(o.category)}</td><td>${o.score.toFixed(2)}</td></tr>`).join("")}</table>` : `<p class="muted">Nothing to rank.</p>`}`;
  const recs = t.recommendation.length ? `<ol>${t.recommendation.map((i) => `<li>${esc(TITLES[i])}</li>`).join("")}</ol>` : `<p class="muted">No recommendation.</p>`;
  const expl = out.recommended.length ? `<ol>${out.recommended.map((r) => `<li>${esc(r.headline)}</li>`).join("")}</ol>` : `<p class="muted">Nothing to explain.</p>`;
  return stage(1, "Volunteer statement", list(t.statement)) +
    stage(2, "Interpreted needs", `<p>${it.hard.length} hard requirement(s): ${esc(it.hard.map((h) => `${h.label} = ${h.text} (${h.kind})`).join("; ") || "none")}</p>
      <p>${it.preferences.length} preference(s): ${esc(it.preferences.map((p) => `${p.label} (${p.weight})`).join("; ") || "none")}</p>
      <p>${it.unknown.length} unknown or inferred: ${esc(it.unknown.map((u) => `${u.label} (${u.kind})`).join("; ") || "none")}</p>`, "full detail above") +
    stage(3, "Candidate opportunities", cand, "retrieval proposes; it does not decide") +
    stage(4, "Hard checks", hard, "PASS / FAIL / UNKNOWN, before any ranking") +
    stage(5, "Preference fit", fit, "never overrides a failed check") +
    stage(6, "Uncertainty", unc) +
    stage(7, "Ranking", ranking) +
    stage(8, "Recommendation", recs, "at most three, never padded") +
    stage(9, "Explanation", expl);
}

function baselineHtml(b) {
  const verdict = (cat) => cat === "excluded" ? ["EXCLUDED", "excluded"] : (cat === "not_candidate" || cat === "proposed_without_evidence") ? ["NOT A CANDIDATE", "unknown"] : ["OK", "pass"];
  const kw = b.keyword_results.length ? `<ol>${b.keyword_results.map((k) => { const [t, c] = verdict(k.brokerage_category); return `<li><strong>${esc(k.title)}</strong> <span class="hint">matched ${esc(k.hits.join(", "))}</span><div>${badge(t, c)} <span class="hint">Brokerage: ${esc(k.brokerage)}</span></div></li>`; }).join("")}</ol>` : `<p class="muted">No listing contains any of the words.</p>`;
  const br = b.brokerage_results.length ? `<ol>${b.brokerage_results.map((r) => `<li><strong>${esc(r.title)}</strong> ${badge(r.category)}</li>`).join("")}</ol>` : `<p class="muted">No recommendation.</p>`;
  return `<div class="card"><h3>Same input, two approaches</h3>
    <p class="hint">Keyword search counts exact word matches in each listing's title and activity text. It has no concepts, no constraints, and no understanding of “no longer”. Query words: ${esc(b.query_words.join(", "))}</p>
    <div class="compare"><div class="view"><h3>Naive keyword search (top 3)</h3>${kw}</div><div class="view"><h3>Intelligent brokerage (top 3)</h3>${br}</div></div>
    <h3>What the comparison shows</h3><ul class="findings">${b.findings.map((f) => `<li>${esc(f)}</li>`).join("")}</ul></div>`;
}

function catalogueHtml() {
  return `<p class="hint">Each opportunity has two layers. ${kindBadge("supplied")} means the provider's record says it. ${kindBadge("derived")} means the system derived it from the record's wording; it is never presented as a provider fact. ${kindBadge("missing")} means the record does not say.</p>
  <div class="opp-grid">${META.catalogue.map((o) => `<article class="card"><h3 style="margin-top:0">${esc(o.title)}</h3>
    <h3>Layer 1 · the provider's record (verbatim)</h3>
    <table>${Object.entries(o.record).map(([k, v]) => `<tr><th>${esc(k.replace(/_/g, " "))}</th><td>${esc(v)}</td></tr>`).join("")}</table>
    <h3>Layer 2 · structured attributes</h3>
    <table>${o.attributes.map((a) => `<tr><th>${esc(a.name.replace(/_/g, " "))}</th><td>${esc(fmt(a.value))} ${kindBadge(a.kind)}${a.quote ? ` <q>${esc(a.quote)}</q>` : ""}${a.note ? `<div class="hint">${esc(a.note)}</div>` : ""}</td></tr>`).join("")}</table>
    <h3>Derived activity concepts</h3>${o.derived_concepts.length ? `<ul>${o.derived_concepts.map((c) => `<li>${esc(c.label)} ${kindBadge("derived")} <q>${esc(c.phrases.join(", "))}</q></li>`).join("")}</ul>` : `<p class="muted">None recognised.</p>`}
  </article>`).join("")}</div>`;
}

// ---- panel level: demo checklist (NFR14) -------------------------------------------

async function renderChecklist() {
  const el = $("tab-checklist");
  el.innerHTML = `<p class="muted">Running every scenario…</p>`;
  try {
    const r = await api("/api/evaluate");
    el.innerHTML = `<div class="card"><h3>${r.ok ? "Every demonstration behaves as expected" : "Some expectations do not hold"} ${badge(`${r.claims_passed}/${r.claims_total} claims`, r.ok ? "pass" : "fail")}</h3>
      <p class="hint">Each scenario replays the same brokerage logic and checks the outcomes it states in data/scenarios.json. The tests and <code>python evaluate.py</code> check the same claims.</p>
      <table><tr><th>Demonstrates</th><th>Scenario</th><th>Result</th><th></th></tr>${r.scenarios.map((s) => `<tr><td>${esc(s.demonstrates)}</td><td>${esc(s.title)}<details><summary class="hint">claims</summary>${list(s.steps.flatMap((st) => st.claims.map((c) => `${c.ok ? "✓" : "✗"} step ${st.step}: ${c.claim}`)))}</details></td><td>${badge(s.ok ? "pass" : "fail", s.ok ? "pass" : "fail")}</td><td><button class="small" data-scenario="${esc(s.id)}">Load</button></td></tr>`).join("")}</table></div>`;
  } catch (e) { el.innerHTML = `<p class="error">${esc(e.message)}</p>`; }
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
