// A browser check of the built interface, through Chrome's DevTools protocol (no dependencies).
//
//   python app.py                 # in another terminal, after `npm run build`
//   npm run check:browser         # BROKER_URL and CHROME override the defaults
//
// It drives a real page through the flows most likely to break: applying Case B, a failed
// run (the form must stay put and say why), and an unreachable broker (Try again must recover).
// Needs Node 20+ and a local Chrome or Chromium.
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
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
const evaluate = async (expr) => (await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true })).result.result.value;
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

// 1. Case B through the page: before/after, and next steps read as complete instructions.
await send("Page.navigate", { url: `${BASE}/change` });
await until("[...document.querySelectorAll('button')].some(b => b.innerText.includes('Apply this change'))");
check("Apply this change clicked", await clickButton("Apply this change"));
check("transition shown", await until("document.querySelector('main').innerText.includes('Why it changed')"));
await evaluate("document.querySelectorAll('details').forEach(d => d.open = true)");
const changeText = await text();
check("Digital access buddy explained as no longer possible", /Digital access buddy dropped out/.test(changeText));
check("next steps are complete instructions", /\((organisation|volunteer)\): Confirm/.test(changeText) && !/ask the (organisation|volunteer) Confirm/.test(changeText));
check("still-unknown list comes from the engine", /Form-filling volunteer: .*distance/i.test(changeText));

// 2. A failed run keeps the person on the form and says why.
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

// 3. If /api/meta fails, the page offers Try again, and it recovers.
let failMeta = true;
await send("Fetch.enable", { patterns: [{ urlPattern: "*/api/meta*" }] });
handlers.push((msg) => {
  if (msg.method !== "Fetch.requestPaused") return;
  if (failMeta) {
    failMeta = false;
    send("Fetch.failRequest", { requestId: msg.params.requestId, errorReason: "ConnectionRefused" });
  } else send("Fetch.continueRequest", { requestId: msg.params.requestId });
});
await send("Page.navigate", { url: `${BASE}/recommendations` });
check("Try again offered when the broker is unreachable", await until("[...document.querySelectorAll('button')].some(b => b.innerText.includes('Try again'))"));
check("message names the problem", /Could not (load|reach) the broker/.test(await evaluate("document.body.innerText")));
await clickButton("Try again");
check("recovers after Try again", await until("document.querySelector('main').innerText.includes('Digital access buddy')"));

console.log(`\n${results.filter(Boolean).length}/${results.length} checks passed`);
ws.close();
await cleanUp();
process.exit(results.every(Boolean) ? 0 : 1);
