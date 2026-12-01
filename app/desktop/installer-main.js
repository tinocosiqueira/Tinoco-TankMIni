/* Standalone HyperRig-derived TANK-MINI installer. It deliberately has no editor bundle, editor navigation,
 * TONE3000, Patchstorage, or arbitrary network access. Its only page is the checked installer. */
"use strict";
const { app, BrowserWindow, Menu, dialog, protocol, screen, session, shell } = require("electron");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const rules = require("./rules.js");
const { store: storeIn, SIZE: FLASH_SIZE } = require("./store.js");

const NO_PEDAL = app.commandLine.hasSwitch("no-pedal");
const OFF_SCREEN = app.commandLine.hasSwitch("off-screen");
let manifest = null, win = null, log = null, zoom = { auto: true }, copies = null;
const files = new Map();
app.setName("HyperRig TANK-MINI Installer");
if (app.commandLine.getSwitchValue("profile")) app.setPath("userData", path.resolve(app.commandLine.getSwitchValue("profile")));
for (const name of ["disable-background-networking", "disable-component-update", "disable-domain-reliability", "disable-sync", "no-pings"])
  app.commandLine.appendSwitch(name);
if (OFF_SCREEN) {
  app.commandLine.appendSwitch("disable-backgrounding-occluded-windows");
  app.commandLine.appendSwitch("disable-features", "CalculateNativeWinOcclusion");
}
protocol.registerSchemesAsPrivileged([{ scheme: rules.SCHEME, privileges: { standard: true, secure: true, supportFetchAPI: true } }]);

function load() {
  manifest = JSON.parse(fs.readFileSync(path.join(__dirname, "manifest.json"), "utf8"));
  if (manifest.kind !== "hyperrig-mini-installer" || Object.keys(manifest.files || {}).length !== 0 || !manifest.installer)
    throw new Error("installer-only manifest");
  for (const [name, hash] of Object.entries(manifest.installer)) {
    if (!/^[A-Za-z0-9._/-]+$/.test(name) || name.split("/").some(part => part === ".." || part === ".")) throw new Error("unsafe installer path");
    const raw = fs.readFileSync(path.join(__dirname, "installer", ...name.split("/")));
    if (crypto.createHash("sha256").update(raw).digest("hex") !== hash) throw new Error("installer/" + name);
    files.set("installer/" + name, raw);
  }
  if (!files.has("installer/index.html") || !files.has("installer/firmware/image.bin") || !files.has("installer/firmware/stage-package.bin") || !files.has("installer/firmware/stage-code.bin"))
    throw new Error("installer payload incomplete");
  copies = storeIn(path.join(app.getPath("userData"), "pedals"));
}

const LOG_LIMIT = 20 * 1024 * 1024;
function openLog() {
  const folder = path.join(app.getPath("userData"), "logs");
  fs.mkdirSync(folder, { recursive: true });
  const old = fs.readdirSync(folder).filter(n => /^installer-.*\.jsonl$/.test(n)).sort();
  for (const name of old.slice(0, Math.max(0, old.length - 19))) fs.rmSync(path.join(folder, name), { force: true });
  log = { folder, file: path.join(folder, `installer-${new Date().toISOString().replace(/[:.]/g, "-")}.jsonl`), size: 0 };
}
function writeLog(rows) {
  if (!log || !rows.length || log.size > LOG_LIMIT) return;
  const text = rows.join("\n") + "\n";
  log.size += text.length;
  try { fs.appendFileSync(log.file, text); } catch (e) { log = { ...log, size: Infinity }; }
}
const note = (kind, more) => writeLog([JSON.stringify({ t: new Date().toISOString(), kind: "app_" + kind, ...more })]);
const json = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });

async function storeAnswer(what, request) {
  const q = new URL(request.url).searchParams, unit = q.get("unit");
  try {
    if (request.method === "GET" && what === "backups") return json(copies.backups(unit));
    if (request.method === "GET" && what === "note") return json(copies.note(unit));
    if (request.method === "GET" && what === "load") return new Response(copies.load(unit, q.get("name")), { headers: { "content-type": "application/octet-stream", "cache-control": "no-store" } });
    if (request.method === "POST" && what === "save") {
      const raw = Buffer.from(await request.arrayBuffer());
      if (raw.length !== FLASH_SIZE) return new Response("", { status: 400 });
      const name = copies.save(unit, q.get("kind"), raw, JSON.parse(q.get("about") || "{}"));
      note("backup", { name });
      return json({ name });
    }
    if (request.method === "POST" && what === "keep") { copies.keep(unit, await request.text()); return new Response(null, { status: 204 }); }
    if (request.method === "POST" && what === "open") {
      fs.mkdirSync(copies.folder, { recursive: true });
      if (!OFF_SCREEN) shell.openPath(copies.folder);
      return new Response(null, { status: 204 });
    }
  } catch (e) {
    note("store", { what, error: e.code || e.name, text: String(e.message).slice(0, 80) });
    return new Response("", { status: e.code === "ENOENT" ? 404 : 500 });
  }
  return new Response("", { status: 404 });
}
async function answer(request) {
  const name = rules.fileOf(request.url);
  if (name && name.startsWith("installer/store/")) return storeAnswer(name.slice("installer/store/".length), request);
  if (request.method === "POST" && name === "installer/log") {
    writeLog(rules.logRows(await request.text()));
    return new Response(null, { status: 204 });
  }
  const raw = request.method === "GET" && name ? files.get(name) : null;
  if (!raw) return new Response("", { status: 404 });
  return new Response(raw, { headers: { "content-type": rules.typeOf(name), "content-security-policy": rules.INSTALLER_POLICY,
    "cache-control": "no-store", "x-content-type-options": "nosniff" } });
}
function guard(ses) {
  ses.protocol.handle(rules.SCHEME, answer);
  ses.on("will-download", event => { event.preventDefault(); note("download_refused", {}); });
  ses.webRequest.onBeforeRequest((details, done) => done({ cancel: !rules.mayLoad(details.url) }));
  const allowed = (permission, origin, details) => !(NO_PEDAL && /^midi/.test(permission)) && rules.mayUse(permission, origin, details);
  ses.setPermissionCheckHandler((contents, permission, origin, details) => allowed(permission, origin, details));
  ses.setPermissionRequestHandler((contents, permission, done, details) => done(allowed(permission, rules.originOf(details.requestingUrl), details) && rules.ownPage(details.requestingUrl)));
  ses.setDevicePermissionHandler(details => details.deviceType === "serial" && !NO_PEDAL && rules.isPedal(details.device) && rules.mayUse("serial", details.origin));
  ses.on("select-serial-port", (event, list, contents, done) => {
    event.preventDefault();
    const found = NO_PEDAL ? [] : rules.pedals(list);
    note("ports", { seen: list.length, pedals: found.length });
    if (found.length === 1) { done(found[0].portId); return; }
    if (!found.length) { done(""); return; }
    const buttons = [...found.map(rules.portLabel), "Cancel"];
    const chosen = dialog.showMessageBoxSync(win, { type: "question", title: "HyperRig Installer", message: "More than one TANK-MINI is connected.", buttons, cancelId: buttons.length - 1 });
    done(chosen < found.length ? found[chosen].portId : "");
  });
}
function keepState() {
  if (!win || win.isDestroyed()) return;
  try { fs.writeFileSync(path.join(app.getPath("userData"), "window.json"), JSON.stringify(OFF_SCREEN ? { zoom } : { ...win.getNormalBounds(), maximized: win.isMaximized(), zoom })); } catch (e) { /* default window next time */ }
}
function open() {
  let saved = null;
  try { saved = JSON.parse(fs.readFileSync(path.join(app.getPath("userData"), "window.json"), "utf8")); } catch (e) { /* first start */ }
  zoom = saved && saved.zoom && typeof saved.zoom === "object" ? saved.zoom : { auto: true };
  const place = OFF_SCREEN ? { x: -4000, y: 0, width: 1440, height: 1000 } : rules.placeOf(saved, screen.getAllDisplays().map(d => d.workArea));
  win = new BrowserWindow({ ...place, minWidth: 380, minHeight: 520, show: false, backgroundColor: "#071819", title: "HyperRig TANK-MINI Installer", autoHideMenuBar: true,
    icon: path.join(__dirname, "icon.png"), webPreferences: { sandbox: true, contextIsolation: true, nodeIntegration: false, spellcheck: false, webviewTag: false, navigateOnDragDrop: false, devTools: false, backgroundThrottling: !OFF_SCREEN } });
  if (saved && saved.maximized && !OFF_SCREEN) win.maximize();
  win.once("ready-to-show", () => OFF_SCREEN ? win.showInactive() : win.show());
  win.on("close", keepState);
  win.on("closed", () => { win = null; });
  const contents = win.webContents;
  contents.setWindowOpenHandler(({ url }) => { if (rules.mayOpen(url)) shell.openExternal(url); return { action: "deny" }; });
  contents.on("will-navigate", (event, url) => { if (!rules.isInstaller(url)) { event.preventDefault(); if (rules.mayOpen(url)) shell.openExternal(url); } });
  contents.on("will-attach-webview", event => event.preventDefault());
  contents.on("will-prevent-unload", event => {
    const answer = dialog.showMessageBoxSync(win, { type: "warning", title: "HyperRig Installer", message: "Your pedal may be in the middle of an update.",
      detail: "If you stop now, it waits in update mode and you can finish later.", buttons: ["Keep going", "Stop"], defaultId: 0, cancelId: 0 });
    if (answer === 1) event.preventDefault();
  });
  contents.on("render-process-gone", (event, details) => {
    note("page_gone", { reason: details.reason });
    if (!win || details.reason === "clean-exit") return;
    dialog.showMessageBoxSync(win, { type: "error", title: "HyperRig Installer", message: "The installer window stopped. It will start again.",
      detail: "If a pedal was being written, it waits in update mode; reconnect it and resume the installation." });
    win.loadURL(rules.INSTALL);
  });
  win.on("page-title-updated", event => event.preventDefault());
  win.setTitle(`HyperRig Installer ${manifest.version}`);
  win.loadURL(rules.INSTALL);
}
function menu() {
  const item = (label, accelerator, click) => ({ label, accelerator, click });
  const template = [
    { label: "View", submenu: [item("Reload", "CmdOrCtrl+R", () => win && win.webContents.reload()), { type: "separator" }, { role: "togglefullscreen" }] },
    { label: "Help", submenu: [item("HyperRig on GitHub", undefined, () => shell.openExternal("https://github.com/danmigdev/hyperrig")),
      item("Open backup folder", undefined, () => shell.openPath(copies.folder)), { type: "separator" },
      item("About", undefined, () => dialog.showMessageBox(win, { type: "info", title: "About HyperRig Installer", message: `HyperRig-derived installer ${manifest.version}`,
        detail: `Firmware build ${manifest.firmware}. Source: https://github.com/danmigdev/hyperrig\nThis installer is a separate community build, not an official M-VAVE tool. Licences are in the licenses folder.` }))] },
    ...(process.platform === "darwin" ? [] : [{ label: "Quit", submenu: [{ role: "quit" }] }]),
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}
if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on("second-instance", () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });
  app.on("window-all-closed", () => app.quit());
  app.whenReady().then(() => {
    try { load(); } catch (e) {
      const text = `This HyperRig installer package is damaged (${e.message}). Please rebuild it from the checked source.`;
      if (OFF_SCREEN) console.error(text); else dialog.showErrorBox("HyperRig Installer", text);
      app.exit(3); return;
    }
    try { openLog(); } catch (e) { log = null; }
    note("start", { version: manifest.version, revision: manifest.revision, electron: process.versions.electron, system: process.platform + " " + process.getSystemVersion() });
    guard(session.defaultSession);
    menu();
    open();
  });
}
