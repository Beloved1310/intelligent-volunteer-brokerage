// A browser check of the built interface, through Chrome's DevTools protocol (no dependencies).
//
//   python app.py                 # in another terminal, after `npm run build`
//   npm run check:browser         # BROKER_URL and CHROME override the defaults
//
// It drives a real page through the flows most likely to break:
//   0. the required framing is visible on the home page, the dashboard, which links to every area (decision 07)
//   1. results pages wait until the volunteer sends a request (decision 09); the volunteer can't verify
//      their own clearance (decision 08)
//   2. the coordinator page lets them pick an opportunity, and only it can verify (decision 08)
//   3. on the one journey page each button reveals the next step; applying Case B explains the change;
//      Start over empties the journey
//   4. a failed run keeps the form in place and says why
//   5. an unreachable broker offers Try again, which recovers
// Needs Node 20+ and a local Chrome or Chromium.
import { spawn } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const BASE = process.env.BROKER_URL ?? "http://127.0.0.1:8000";
const CHROME = process.env.CHROME ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const PORT = 9333;

try { await fetch(`${BASE}/api/meta`); } catch {
  console.error(`No broker at ${BASE}. Start it with \`python app.py\` first.`); process.exit(2);
}
const profile = mkdtempSync(join(tmpdir(), "broker-check-"));
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--no-first-run", `--user-data-dir=${profile}`,
  `--remote-debugging-port=${PORT}`, "about:blank"], { stdio: "ignore" });
/** Stop Chrome, wait for it to exit (it keeps writing its profile until then), and remove the profile. */
async function cleanUp() {
  if (chrome.exitCode === null) {
    const exited = new Promise((r) => chrome.once("exit", r));
    chrome.kill();
    await Promise.race([exited, new Promise((r) => setTimeout(r, 5000))]);
  }
  try { rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); }
  catch { /* a temporary folder; the OS clears it */ }
}
let targets = [];
for (let i = 0; i < 50 && !targets.length; i++) {
  try { targets = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json(); }
  catch { await new Promise((r) => setTimeout(r, 200)); }
}
const page = targets.find((t) => t.type === "page");
if (!page) { console.error(`Could not start Chrome at ${CHROME}; set CHROME.`); await cleanUp(); process.exit(2); }
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener("open", r));
let seq = 0; const pending = new Map(); const handlers = [];
ws.addEventListener("message", (m) => {
  const msg = JSON.parse(m.data);
  if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
  else handlers.forEach((h) => h(msg));
});
const send = (method, params = {}) => new Promise((r) => { const id = ++seq; pending.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
/** Run JavaScript in the page and return its value; undefined if it threw or returned no value. */
const evaluate = async (expr) => (await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true })).result?.result?.value;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function until(expr, ms = 10000) {
  for (let t = 0; t < ms; t += 150) { if (await evaluate(expr)) return true; await sleep(150); }
  return false;
}
const text = () => evaluate("document.querySelector('main').innerText");
const clickButton = (label) => evaluate(`(() => { const b = [...document.querySelectorAll('button')].find(b => b.innerText.trim().startsWith(${JSON.stringify(label)})); if (!b) return false; b.click(); return true; })()`);
const results = [];
const check = (name, ok, extra = "") => { results.push(ok); console.log(`${ok ? "PASS" : "FAIL"}  ${name}${extra ? "  — " + extra : ""}`); };
await send("Page.enable"); await send("Runtime.enable");

// 0. The honest framing the brief requires is visible on the home page (decision 07). The phrases are
//    shared with tests/test_demo.py through data/required_framing.json.
const framing = JSON.parse(readFileSync(new URL("../../data/required_framing.json", import.meta.url), "utf-8"));
const phrases = Object.entries(framing).filter(([k]) => !k.startsWith("_")).flatMap(([, v]) => v);
await send("Page.navigate", { url: `${BASE}/` });
await until("!!document.querySelector('.principle')");
const home = await evaluate("document.querySelector('main').innerText");   // innerText: only what is visible
const missing = phrases.filter((p) => !home.includes(p));
check(`home page shows all ${phrases.length} required framing phrases`, missing.length === 0, missing.join("; "));
const tiles = await evaluate("[...document.querySelectorAll('.dashboard a')].map(a => a.getAttribute('href')).join(' ')");
check("the dashboard links to each area", ["/input", "/coordinator", "/compare", "/limits"].every((h) => (tiles ?? "").split(" ").includes(h)), tiles);

/** Send the volunteer's request from the request page, as a person would, and wait for the result. */
async function sendRequest() {
  await send("Page.navigate", { url: `${BASE}/input` });
  await until("!!document.querySelector('#statement')");
  await sleep(500);
  await evaluate("document.querySelector('form').requestSubmit()");
  return until("location.pathname.startsWith('/match') && !!document.querySelector('.heard')");
}
/** Move to a page through the app's own links (opening a menu if needed). A full reload would
 *  start a new, empty journey (decision 09). */
async function goTo(href) {
  const sel = JSON.stringify(`.main-nav a[href="${href}"]`);
  if (!(await evaluate(`!!document.querySelector(${sel})`))) {
    await evaluate("document.querySelectorAll('.main-nav .more-toggle').forEach(b => { if (b.getAttribute('aria-expanded') !== 'true') b.click(); })");
    await until(`!!document.querySelector(${sel})`);
  }
  await evaluate(`document.querySelector(${sel}).click()`);
  return until(`location.pathname.startsWith(${JSON.stringify(href)})`);
}

// 1. Nothing to show before the request (decision 09): results pages wait. The menu is not marked (decision 09).
await send("Page.navigate", { url: `${BASE}/match` });
check("results pages wait for the request", await until("document.querySelector('main').innerText.includes('Nothing to show yet')"));
check("the menu does not mark waiting pages", await evaluate("!document.querySelector('.main-nav .nav-wait')"));
await send("Page.navigate", { url: `${BASE}/inspect/layers` });
check("inspection pages that show a run wait too", await until("document.querySelector('main').innerText.includes('Nothing to show yet')"));
await send("Page.navigate", { url: `${BASE}/inspect/tests` });
check("the Tests page needs no request", await until("[...document.querySelectorAll('button')].some(b => b.innerText.includes('Run the tests'))"));
check("the Tests page says it ignores the request", await evaluate("!!document.querySelector('.caption')?.innerText.includes('not your request')"));
await send("Page.navigate", { url: `${BASE}/input` });
check("the request page says results follow the request", await until("!!document.querySelector('.request-cue')"));
check("sending the request produces results", (await sendRequest()) === true);
await goTo("/input");
check("the cue goes once a request has been sent",
  await until("!!document.querySelector('#statement')") && await evaluate("!document.querySelector('.request-cue')"));
await goTo("/match");
await until("!!document.querySelector('.heard')");
check("the journey page opens on the first step only", await evaluate("document.querySelectorAll('.stage').length === 1 && !!document.querySelector('#understood')"));

// The volunteer's own page never offers "verified" (decision 08).
// textContent, not innerText: the row labels are upper-cased by CSS.
await evaluate("[...document.querySelectorAll('.heard')].find(r => r.textContent.includes('Eligibility')).querySelector('button').click()");
const options = await until("!!document.querySelector('select[aria-label=\"Safeguarding clearance\"]')") &&
  await evaluate("[...document.querySelectorAll('select[aria-label=\"Safeguarding clearance\"] option')].map(o => o.value + '=' + o.textContent).join(', ')");
check("the volunteer cannot mark their clearance verified", !!options && !/verified/i.test(options), options);

// 2. For coordinators (decision 08), reached through the top bar after the request.
await goTo("/coordinator");
check("coordinator page fills in after the request", await until("!!document.querySelector('.review-detail') && document.querySelector('main').innerText.includes('What the broker understood')"));
check("the top match is selected first", await until("(document.querySelector('.review-list button[aria-pressed=\"true\"]')||{}).innerText?.includes('Digital access buddy')"));
const ruledOut = await evaluate("(() => { const b = [...document.querySelectorAll('.review-list section')].find(s => s.textContent.startsWith('Ruled out'))?.querySelector('button'); if (!b) return ''; b.click(); return b.innerText.split('\\n')[0]; })()");
check("choosing a ruled-out role shows why", !!ruledOut && await until("document.querySelector('.review-detail').innerText.includes('Ruled out by a hard requirement')"), ruledOut);
await evaluate("[...document.querySelectorAll('.review-list button')].find(b => b.textContent.includes('Form-filling'))?.click()");
const detail = await until("document.querySelector('.review-detail').innerText.includes('Confirm the venue')") && await evaluate("document.querySelector('.review-detail').innerText");
check("next steps are complete instructions", !!detail && /Confirm the venue is within/.test(detail) && !/ask the (organisation|volunteer) Confirm/i.test(detail));
await clickButton("Record as verified");
check("a coordinator can verify the clearance", await until("document.querySelector('.facts-list').innerText.includes('verified') && ![...document.querySelectorAll('button')].some(b => b.innerText.includes('Record as verified'))"));

// 3. One journey page: each button is the cause, and the step it reveals underneath is the effect (decision 09).
await goTo("/match");
await until("!!document.querySelector('#understood')");
const reveals = [["Check the roles", "checked"], ["Show the best matches", "recommendations"],
  ["What if their circumstances change?", "change"]];
let order = true;
for (const [label, id] of reveals) {
  order = order && await evaluate(`!document.querySelector('#${id}')`) && await clickButton(label) &&
    await until(`!!document.querySelector('#${id}')`);
}
check("each button reveals the next step, in order", order);
check("every step stays on the page", await evaluate("document.querySelectorAll('.stage').length === 4"));
// Case B, applied after the request: before/after, and the coordinator's steps stay on their page.
await until("[...document.querySelectorAll('button')].some(b => b.innerText.includes('Apply this change'))");
check("the change box comes filled with Case B", await evaluate("/online/i.test(document.querySelector('#change-statement')?.value ?? '')"));
check("Apply this change clicked", await clickButton("Apply this change"));
check("transition shown", await until("document.querySelector('main').innerText.includes('Why it changed')"));
await evaluate("document.querySelectorAll('details').forEach(d => d.open = true)");
const changeText = await text();
check("Digital access buddy explained as no longer possible", /Digital access buddy dropped out/.test(changeText));
check("change page sends coordinators to their page", await evaluate("!!document.querySelector('main a[href=\"/coordinator\"]')") && !changeText.includes("next steps"));
check("still-unknown list comes from the engine", /Form-filling volunteer: .*distance/i.test(changeText));

// A different change: an empty box is stopped on the page; words the broker doesn't recognise are
// accepted, change nothing, and say what it can read (brokerage/story.py, HEARD_NO_CHANGE).
/** Type into a React-controlled textarea, as a person would. */
const typeInto = (sel, value) => evaluate(`(() => { const el = document.querySelector(${JSON.stringify(sel)}); if (!el) return false;
  Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(el, ${JSON.stringify(value)});
  el.dispatchEvent(new Event('input', { bubbles: true })); return true; })()`);
check("Go back to before the change", await clickButton("Go back to before the change") && await until("!!document.querySelector('#change-statement')"));
await typeInto("#change-statement", "   ");
await clickButton("Apply this change");
check("an empty change is stopped with a message", await until("document.querySelector('main').innerText.includes('Write what has changed first.')"));
await typeInto("#change-statement", "I like cheese.");
await clickButton("Apply this change");
check("an unrecognised change says so and changes nothing",
  await until("document.querySelector('main').innerText.includes(\"couldn't find a change we recognise\")"));

// Start over empties the journey and returns to the request page.
await clickButton("Start over");
check("Start over returns to an empty journey", await until("location.pathname.startsWith('/input') && !!document.querySelector('.request-cue')"));

// Models suggest, rules decide (decision 01): the held-out comparison needs no request.
await send("Page.navigate", { url: `${BASE}/inspect/models` });
check("the model comparison shows both methods", await until("document.querySelector('main').textContent.includes('Sentence model') && document.querySelector('main').textContent.includes('Concept map')"));
check("it states what the rules held back", /held back all \d+/.test(await text()));

// 4. A failed run keeps the person on the form and says why.
await send("Fetch.enable", { patterns: [{ urlPattern: "*/api/run*" }] });
handlers.push((msg) => {
  if (msg.method === "Fetch.requestPaused") {
    const body = Buffer.from(JSON.stringify({ error: "Simulated engine failure" })).toString("base64");
    send("Fetch.fulfillRequest", { requestId: msg.params.requestId, responseCode: 400, responseHeaders: [{ name: "Content-Type", value: "application/json" }], body });
  }
});
await send("Page.navigate", { url: `${BASE}/input` });
await until("!!document.querySelector('#statement')");
await sleep(500);
await evaluate("document.querySelector('form').requestSubmit()");
check("error shown after failed run", await until("document.body.innerText.includes('Simulated engine failure')"));
await sleep(500);
check("stayed on /input after failure", (await evaluate("location.pathname")).startsWith("/input"));
await send("Fetch.disable");
handlers.length = 0;

// 5. If /api/meta fails, the page offers Try again, and it recovers.
let failMeta = true;
await send("Fetch.enable", { patterns: [{ urlPattern: "*/api/meta*" }] });
handlers.push((msg) => {
  if (msg.method !== "Fetch.requestPaused") return;
  if (failMeta) {
    failMeta = false;
    send("Fetch.failRequest", { requestId: msg.params.requestId, errorReason: "ConnectionRefused" });
  } else send("Fetch.continueRequest", { requestId: msg.params.requestId });
});
await send("Page.navigate", { url: `${BASE}/match` });
check("Try again offered when the broker is unreachable", await until("[...document.querySelectorAll('button')].some(b => b.innerText.includes('Try again'))"));
check("message names the problem", /Could not (load|reach) the broker/.test(await evaluate("document.body.innerText")));
await clickButton("Try again");
// Recovered: the reference data loaded, so the page is usable again (it waits for a request).
check("recovers after Try again", await until("document.querySelector('main').innerText.includes('Nothing to show yet')"));

console.log(`\n${results.filter(Boolean).length}/${results.length} checks passed`);
ws.close();
await cleanUp();
process.exit(results.every(Boolean) ? 0 : 1);
