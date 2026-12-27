// Drives a headless browser for run_e2e.py: one JSON command per input line, one JSON answer per output line.
// argv: browser program, empty profile folder. Uses only Node's own fetch and WebSocket.
import { spawn } from "node:child_process";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { createInterface } from "node:readline";

const [program, profile] = process.argv.slice(2);
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));
const browser = spawn(program, [
  "--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run", "--disable-gpu", "--disable-extensions",
  "--disable-sync", "--disable-background-networking", "--disable-component-update", "--window-size=1280,1600", "about:blank",
], { stdio: "ignore" });

const portFile = path.join(profile, "DevToolsActivePort");
for (let i = 0; i < 150 && !existsSync(portFile); i += 1) await sleep(100);
await sleep(200);
const port = readFileSync(portFile, "utf8").split("\n")[0];
let page;
for (let i = 0; i < 50 && !page; i += 1) {
  page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === "page");
  if (!page) await sleep(100);
}
const socket = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((open, fail) => { socket.onopen = open; socket.onerror = fail; });
const waiting = new Map();
let last = 0;
socket.onmessage = ({ data }) => {
  const message = JSON.parse(data);
  if (waiting.has(message.id)) { waiting.get(message.id)(message); waiting.delete(message.id); }
};
const send = (method, params = {}) => new Promise((done, fail) => {
  last += 1;
  waiting.set(last, (m) => (m.error ? fail(new Error(`${method}: ${m.error.message}`)) : done(m.result)));
  socket.send(JSON.stringify({ id: last, method, params }));
});
const run = async (expression) => {
  const { result, exceptionDetails } = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? "script failed");
  return result.value;
};
const until = async (expression) => {
  for (let i = 0; i < 150; i += 1) {
    if (await run(expression).catch(() => false)) return true;
    await sleep(100);
  }
  throw new Error(`waited 15 seconds for: ${expression}`);
};
const actions = {
  goto: async ({ url, wait }) => { await send("Page.navigate", { url }); return until(wait); },
  // React listens to the native setter, so a plain assignment would go unnoticed.
  fill: ({ selector, value }) => run(`(() => { const e = document.querySelector(${JSON.stringify(selector)});
    Object.getOwnPropertyDescriptor(Object.getPrototypeOf(e), "value").set.call(e, ${JSON.stringify(value)});
    e.dispatchEvent(new Event(e.tagName === "SELECT" ? "change" : "input", { bubbles: true })); return true; })()`),
  file: async ({ selector, file }) => {
    const { root } = await send("DOM.getDocument");
    const { nodeId } = await send("DOM.querySelector", { nodeId: root.nodeId, selector });
    await send("DOM.setFileInputFiles", { files: [file], nodeId });
    return true;
  },
  click: ({ selector }) => run(`document.querySelector(${JSON.stringify(selector)}).click(), true`),
  wait: ({ expression }) => until(expression),
  text: ({ selector }) => run(`[...document.querySelectorAll(${JSON.stringify(selector)})].map((e) => e.innerText).join("\\n")`),
  shot: async ({ file }) => {
    const { data } = await send("Page.captureScreenshot", { format: "png" });
    writeFileSync(file, Buffer.from(data, "base64"));
    return true;
  },
};
console.log(JSON.stringify({ ready: true }));
for await (const line of createInterface({ input: process.stdin })) {
  const command = JSON.parse(line);
  if (command.do === "quit") break;
  try {
    console.log(JSON.stringify({ value: await actions[command.do](command) }));
  } catch (error) {
    console.log(JSON.stringify({ error: String(error.message ?? error) }));
  }
}
await send("Browser.close").catch(() => {});
setTimeout(() => { browser.kill(); process.exit(0); }, 1500).unref();
browser.on("exit", () => process.exit(0));
