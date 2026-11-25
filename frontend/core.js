/* ISLAND CREW AI OFFICE — núcleo de la interfaz: API, tiempo real, navegación y componentes. */
"use strict";

const S = { token: "", boot: null, agents: {}, deps: {}, dash: null, view: "crew", arg: null, ws: null, wsOk: false,
  openAcc: new Set(), running: [], stop: false, llmOnline: false, listeners: [] };

// ---------- Token del propietario ----------
(function () {
  const u = new URL(location.href);
  let t = u.searchParams.get("t");
  try {
    if (t) { localStorage.setItem("ico_token", t); history.replaceState(null, "", location.pathname + location.hash); }
    else t = localStorage.getItem("ico_token");
  } catch (e) { /* almacenamiento no disponible */ }
  S.token = t || "";
})();

// ---------- Utilidades ----------
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmtT = (ts) => ts ? new Date(ts * 1000).toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" }) : "—";
const fmtD = (ts) => ts ? new Date(ts * 1000).toLocaleString("es-ES", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }) : "—";
const ago = (ts) => { if (!ts) return "—"; const s = Date.now() / 1000 - ts; if (s < 60) return "hace un momento"; if (s < 3600) return `hace ${Math.round(s / 60)} min`; if (s < 86400) return `hace ${Math.round(s / 3600)} h`; return fmtD(ts); };
const dur = (s) => s == null ? "—" : s < 60 ? `${Math.round(s)} s` : s < 3600 ? `${Math.round(s / 60)} min` : `${(s / 3600).toFixed(1)} h`;
const gb = (b) => b ? (b / 1e9).toFixed(1) + " GB" : "—";

const TS = { INBOX: "Bandeja", PENDING: "Pendiente", ASSIGNED: "Asignada", IN_PROGRESS: "En curso", WAITING: "Esperando", BLOCKED: "Bloqueada",
  REVIEW: "En revisión", APPROVAL_REQUIRED: "Requiere aprobación", COMPLETED: "Completada", FAILED: "Fallida", CANCELLED: "Cancelada" };
const AS = { IDLE: "Disponible", THINKING: "Pensando", WORKING: "Trabajando", COMMUNICATING: "Comunicando", ON_CALL: "En llamada",
  REVIEWING: "Revisando", WAITING: "Esperando", ERROR: "Error", OFFLINE: "Desconectado" };
const PRI = { 1: "Urgente", 2: "Alta", 3: "Normal", 4: "Baja", 5: "Opcional" };
const MT = { REQUEST: "Petición", RESPONSE: "Respuesta", DELEGATION: "Delegación", STATUS_UPDATE: "Estado", BLOCKER: "Bloqueo",
  RESULT: "Resultado", REVIEW: "Revisión", APPROVAL_REQUEST: "Pide aprobación", APPROVAL: "Aprobación", ERROR: "Error" };
const tag = (st, map = TS) => `<span class="tag st-${esc(st)}">${esc(map[st] || st)}</span>`;
const working = (st) => ["THINKING", "WORKING", "REVIEWING", "COMMUNICATING", "ON_CALL"].includes(st);
const dotFor = (st) => working(st) ? "work" : st === "ERROR" ? "bad" : st === "OFFLINE" ? "" : st === "WAITING" ? "warn" : "ok";

const PALETTE = ["#4c8dff", "#a78bfa", "#38c6e0", "#3ccf8e", "#f2b24c", "#ff7a90", "#d6b25e", "#7c9cff", "#5fd3b0", "#ff9f5a"];
const GOAT_BY_DEP = { SALES: "ventas", SUPPORT: "soporte", DEVELOPMENT: "tecnico", WEB: "tecnico", ADMIN: "administracion", FINANCE: "administracion",
  MARKETING: "marketing", SOCIAL: "marketing", ADS: "marketing", RESEARCH: "consultoria", EXECUTIVE: "consultoria", RECEPTION: "atencion",
  OPERATIONS: "operaciones", HR: "hospitalidad", DESIGN: "diseno", VIDEO: "cabra_beat" };
function goatFor(a) {
  const t = ((a.position || "") + " " + (a.role || "")).toLowerCase();
  if (/restaur|cocin|hosteler/.test(t)) return "restaurante";
  if (/log[ií]st|entrega/.test(t)) return "logistica";
  if (/ambient|sosten/.test(t)) return "medio_ambiente";
  if (/m[uú]sic|jingle|beat/.test(t)) return "cabra_beat";
  return GOAT_BY_DEP[a.department] || "atencion";
}
function avatar(a, lg) {
  if (!a) return `<span class="av" style="background:#334">?</span>`;
  if (a.department || a.position) return `<span class="av goat ${lg ? "lg" : ""}"><img src="/static/assets/agents/${goatFor(a)}.png" alt="${esc(a.name)}" loading="lazy"></span>`;
  let h = 0; for (const c of a.id) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return `<span class="av ${lg ? "lg" : ""}" style="background:${PALETTE[h % PALETTE.length]}">${esc(a.name[0])}</span>`;
}
const who = (id) => { if (!id) return "—"; if (id === "owner") return "Tú"; if (id === "system") return "Sistema"; if (id === "automation") return "Automatización"; const a = S.agents[id]; return a ? a.name : (S.deps[id] ? S.deps[id].name : id); };
const depName = (c) => S.deps[c] ? `${S.deps[c].emoji} ${S.deps[c].name}` : (c || "—");

// Markdown mínimo y seguro
function md(src) {
  if (!src) return "";
  const lines = esc(src).split("\n"); let out = "", list = null, inCode = false, table = [];
  const inline = (s) => s.replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/(^|[^*])\*([^*]+)\*/g, "$1<i>$2</i>")
    .replace(/\[([^\]]+)\]\((https?:[^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  const flushTable = () => { if (!table.length) return; out += "<table>" + table.filter(r => !/^\|?\s*:?-{2,}/.test(r)).map((r, i) => "<tr>" + r.replace(/^\||\|$/g, "").split("|").map(c => i ? `<td>${inline(c.trim())}</td>` : `<th>${inline(c.trim())}</th>`).join("") + "</tr>").join("") + "</table>"; table = []; };
  const close = () => { if (list) { out += `</${list}>`; list = null; } };
  for (const l of lines) {
    if (l.startsWith("```")) { close(); flushTable(); out += inCode ? "</pre>" : "<pre>"; inCode = !inCode; continue; }
    if (inCode) { out += l + "\n"; continue; }
    if (/^\s*\|.*\|\s*$/.test(l)) { close(); table.push(l.trim()); continue; } else flushTable();
    let m;
    if ((m = l.match(/^(#{1,4})\s+(.*)/))) { close(); out += `<h${m[1].length}>${inline(m[2])}</h${m[1].length}>`; }
    else if ((m = l.match(/^\s*[-*•]\s+(.*)/))) { if (list !== "ul") { close(); out += "<ul>"; list = "ul"; } out += `<li>${inline(m[1])}</li>`; }
    else if ((m = l.match(/^\s*\d+[.)]\s+(.*)/))) { if (list !== "ol") { close(); out += "<ol>"; list = "ol"; } out += `<li>${inline(m[1])}</li>`; }
    else if (/^-{3,}$/.test(l.trim())) { close(); out += "<hr>"; }
    else if (!l.trim()) { close(); }
    else { close(); out += `<p>${inline(l)}</p>`; }
  }
  close(); flushTable(); if (inCode) out += "</pre>";
  return `<div class="md">${out}</div>`;
}

// ---------- API ----------
async function api(path, opts = {}) {
  const o = { method: opts.method || "GET", headers: { "x-owner-token": S.token } };
  if (opts.body instanceof FormData) o.body = opts.body;
  else if (opts.body !== undefined) { o.headers["content-type"] = "application/json"; o.body = JSON.stringify(opts.body); }
  const r = await fetch(path, o);
  let data = null; try { data = await r.json(); } catch (e) { /* sin cuerpo */ }
  if (!r.ok) {
    let msg = data && data.detail ? data.detail : `Error ${r.status}`;
    if (Array.isArray(msg)) msg = msg.map(d => `${(d.loc || []).slice(-1)[0]}: ${d.msg}`).join(" · ");
    throw new Error(msg);
  }
  return data;
}
const GET = (p) => api(p); const POST = (p, b) => api(p, { method: "POST", body: b || {} });
const PUT = (p, b) => api(p, { method: "PUT", body: b }); const DEL = (p) => api(p, { method: "DELETE" });

// Botón que muestra actividad mientras trabaja y avisa del resultado
async function act(btn, fn, okMsg) {
  if (btn) btn.classList.add("busy");
  try { const r = await fn(); if (okMsg) toast(typeof okMsg === "function" ? okMsg(r) : okMsg, "ok"); return r; }
  catch (e) { toast(e.message, "bad"); throw e; }
  finally { if (btn) btn.classList.remove("busy"); }
}

function toast(msg, kind = "") {
  const t = document.createElement("div"); t.className = `toast ${kind}`; t.textContent = msg;
  $("#toasts").appendChild(t); setTimeout(() => t.remove(), kind === "bad" ? 7000 : 4000);
}

// ---------- Componentes ----------
// Menú desplegable: items = [{label, icon, fn, danger, sep}]
function menu(label, items, cls = "") {
  const id = "m" + Math.random().toString(36).slice(2, 8);
  menu.reg[id] = items;
  return `<div class="menu ${cls}" data-menu="${id}"><button class="btn sm" data-mtoggle>${label} ▾</button><div class="list">${items.map((it, i) =>
    it.sep ? "<hr>" : `<button data-mi="${i}" class="${it.danger ? "danger" : ""}">${it.icon || ""} ${esc(it.label)}</button>`).join("")}</div></div>`;
}
menu.reg = {};
document.addEventListener("click", (e) => {
  const tg = e.target.closest("[data-mtoggle]");
  const mi = e.target.closest("[data-mi]");
  $$(".menu.open").forEach(m => { if (!m.contains(e.target) || mi) m.classList.remove("open"); });
  if (tg) { const m = tg.parentElement; $$(".menu.open").forEach(x => x !== m && x.classList.remove("open")); m.classList.toggle("open"); e.stopPropagation();
    // Que el desplegable quede siempre dentro de la ventana (en pantallas pequeñas se salía por los lados)
    if (m.classList.contains("open")) { const l = m.querySelector(".list"); m.classList.remove("up"); l.style.left = ""; l.style.right = "";
      const r = l.getBoundingClientRect();
      if (r.right > window.innerWidth - 8) { l.style.left = "auto"; l.style.right = "0"; }
      if (l.getBoundingClientRect().left < 8) { l.style.left = "0"; l.style.right = "auto"; }
      if (r.bottom > window.innerHeight - 8 && m.getBoundingClientRect().top > r.height) m.classList.add("up"); } }
  if (mi) { const m = mi.closest(".menu"); const it = menu.reg[m.dataset.menu][+mi.dataset.mi]; if (it && it.fn) it.fn(m.querySelector("[data-mtoggle]")); }
});

function modal(html, cls = "") {
  closeModal();
  const bg = document.createElement("div"); bg.className = "modal-bg"; bg.id = "modal";
  bg.innerHTML = `<div class="modal ${cls}"><button type="button" class="mclose" title="Cerrar y volver" onclick="closeModal()">✕</button>${html}</div>`;
  bg.addEventListener("mousedown", (e) => { if (e.target === bg) closeModal(); });
  document.body.appendChild(bg);
  const f = bg.querySelector("input,textarea,select"); if (f) setTimeout(() => f.focus(), 50);
  return bg.firstElementChild;
}
function closeModal() { const m = $("#modal"); if (m) m.remove(); }
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModal(); });

async function confirmBox(text, word) {
  return new Promise((res) => {
    const m = modal(`<h2>Confirmar</h2><p>${text}</p>${word ? `<div class="field"><label>Escribe <b>${word}</b> para confirmar</label><input id="cf"></div>` : ""}
      <div class="row"><span class="sp right"></span><button class="btn" id="cn">Cancelar</button><button class="btn danger" id="ok">Confirmar</button></div>`);
    m.querySelector("#cn").onclick = () => { closeModal(); res(null); };
    m.querySelector("#ok").onclick = () => { const v = word ? m.querySelector("#cf").value.trim() : true; closeModal(); res(v); };
  });
}

// Relleno con IA: botón por caja y botón «Rellenar todo»
function aiField(form, field, ta) { return `<button type="button" class="btn sm ghost ai ${ta ? "ta" : ""}" title="Rellenar con IA" data-ai="${form}:${field}">✨</button>`; }
async function aiFill(root, form, fields, btn) {
  const ctx = {}; $$("[name]", root).forEach(i => { if (i.value) ctx[i.name] = i.value; });
  const out = await act(btn, () => POST("/api/ai/fill", { form, fields, context: ctx }), "Rellenado con IA");
  for (const [k, v] of Object.entries(out)) { const el = $(`[name="${k}"]`, root); if (el && v != null) el.value = Array.isArray(v) ? v.join("\n") : v; }
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-ai]"); if (!b) return;
  const [form, field] = b.dataset.ai.split(":"); const root = b.closest("form, .modal, .card");
  aiFill(root, form, field === "*" ? [] : [field], b).catch(() => {});
});

// Acordeón: al abrir uno se cierran sus hermanos; se recuerda el estado entre recargas de la vista
document.addEventListener("toggle", (e) => {
  const d = e.target; if (!(d instanceof HTMLDetailsElement) || !d.classList.contains("acc")) return;
  const key = d.dataset.key;
  if (d.open) {
    if (key) S.openAcc.add(key);
    $$(":scope > details.acc", d.parentElement).forEach(x => { if (x !== d && x.open) { x.open = false; if (x.dataset.key) S.openAcc.delete(x.dataset.key); } });
  } else if (key) S.openAcc.delete(key);
}, true);
const acc = (key, title, body, openDefault) => { const g = key.split("-")[0] + "-"; const open = S.openAcc.has(key) || (openDefault && ![...S.openAcc].some(k => k.startsWith(g)));
  return `<details class="acc" data-key="${key}" ${open ? "open" : ""}><summary>${title}</summary><div class="in">${body}</div></details>`; };

// ---------- Navegación ----------
const NAV = [
  ["Conocimiento", [["kb", "📚", "Conocimiento"], ["memoria", "🧠", "Memoria"]]],
  ["Dirección", [["crew", "🐐", "Crew Command"], ["biz", "💼", "Centro Comercial"], ["ceo", "🏛️", "CEO"], ["orquestador", "🧭", "Orquestador"], ["sede", "🛰️", "Sede"]]],
  ["Empresa", [["agentes", "🤖", "Agentes"], ["departamentos", "🏢", "Departamentos"], ["oficina", "🗺️", "Oficina virtual"]]],
  ["Operación", [["automatizaciones", "⏱️", "Automatizaciones"], ["centralita", "📞", "Centralita"], ["chat", "💬", "Chat interno"], ["proyectos", "📁", "Proyectos"], ["tareas", "✅", "Tareas"]]],
  ["Profesional (privado)", [["max", "🔒", "Max Professional"]]],
  ["Sistema", [["ajustes", "🛠️", "Ajustes"], ["analitica", "📊", "Analítica"], ["copias", "💾", "Copias de seguridad"], ["modelos", "🧩", "Modelos IA"], ["monitor", "🩺", "Monitor del sistema"], ["registro", "📜", "Registro"], ["seguridad", "🛡️", "Seguridad"]]],
];
const VIEWS = {};

function renderNav() {
  const closed = JSON.parse((() => { try { return localStorage.getItem("ico_nav") || "[]"; } catch (e) { return "[]"; } })());
  $("#nav").innerHTML = NAV.map(([g, items]) => `<div class="navgroup ${closed.includes(g) ? "closed" : ""}" data-g="${g}"><button>${g}</button><div class="navitems">${items.map(([id, ic, l]) =>
    `<a href="#${id}" data-v="${id}"><span class="ic">${ic}</span>${l}<span class="badge" id="badge-${id}"></span></a>`).join("")}</div></div>`).join("");
  $$(".navgroup > button").forEach(b => b.onclick = () => {
    const g = b.parentElement; g.classList.toggle("closed");
    const c = $$(".navgroup.closed").map(x => x.dataset.g); try { localStorage.setItem("ico_nav", JSON.stringify(c)); } catch (e) { /* */ }
  });
}

// Volver a la pantalla anterior (botón «← Volver» de la barra superior y tecla Esc dentro de los formularios)
const navStack = []; let navBack = false;
function goBack() { if ($("#modal")) return closeModal(); const prev = navStack.pop(); navBack = true; location.hash = prev || "sede"; }
window.addEventListener("hashchange", (e) => { const from = (e.oldURL.split("#")[1] || "sede");
  if (!navBack && from !== location.hash.slice(1)) { navStack.push(from); if (navStack.length > 50) navStack.shift(); } navBack = false; });
// Tamaño de la interfaz (A− / A+), se recuerda en este Mac
function uiZoom(d) { let z = parseFloat(document.body.style.zoom || "1"); try { z = parseFloat(localStorage.getItem("ico_zoom") || z); } catch (e) { /* sin almacenamiento */ } z = Math.min(1.4, Math.max(0.6, Math.round((z + d * 0.1) * 10) / 10));
  try { localStorage.setItem("ico_zoom", String(z)); } catch (e) { /* sin almacenamiento */ } document.body.style.zoom = z; toast(`Tamaño de la interfaz: ${Math.round(z * 100)} %`); }
try { const z = parseFloat(localStorage.getItem("ico_zoom") || "1"); if (z && z !== 1) document.body.style.zoom = z; } catch (e) { /* nada */ }
async function route() {
  const [v, ...rest] = (location.hash.slice(1) || "centralita").split("/");
  const view = VIEWS[v] ? v : "centralita";
  S.view = view; S.arg = rest.length ? decodeURIComponent(rest.join("/")) : null;
  $$("#nav a").forEach(a => a.classList.toggle("on", a.dataset.v === view));
  const V = VIEWS[view];
  $("#title").textContent = V.title; $("#crumb").textContent = V.crumb || "";
  await render();
}
let renderSeq = 0;
async function render() {
  const V = VIEWS[S.view]; const seq = ++renderSeq;
  const el = $("#view");
  try {
    const html = await V.render(S.arg);
    if (seq !== renderSeq) return;
    if (html !== undefined) el.innerHTML = html;
    if (V.after) V.after(el, S.arg);
  } catch (e) {
    if (seq !== renderSeq) return;
    el.innerHTML = `<div class="err">No se pudo cargar esta pantalla: ${esc(e.message)}</div>`;
  }
}
let liveTimer = null;
function liveRefresh() {
  const V = VIEWS[S.view]; if (!V || !V.live) return;
  if (document.querySelector(".modal-bg") && !V.liveWithModal) return;
  if (document.activeElement && ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName) && $("#view").contains(document.activeElement)) return;
  clearTimeout(liveTimer); liveTimer = setTimeout(render, 700);
}
window.addEventListener("hashchange", route);
const go = (h) => { if (location.hash === "#" + h) route(); else location.hash = h; };

// ---------- Tiempo real ----------
function connectWS() {
  const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws?t=${encodeURIComponent(S.token)}`);
  S.ws = ws;
  ws.onopen = () => { S.wsOk = true; pills(); };
  ws.onclose = () => { S.wsOk = false; pills(); setTimeout(connectWS, 2000); };
  ws.onmessage = (m) => {
    const e = JSON.parse(m.data);
    onEvent(e);
  };
}
function onEvent(e) {
  if (e.type === "agent.status" && S.agents[e.agent]) { S.agents[e.agent].status = e.data.status; S.agents[e.agent].activity = e.data.activity; }
  if (e.type === "system.metrics") { S.metrics = e.data; }
  if (e.type === "security.emergency_stop") { S.stop = true; pills(); }
  if (e.type === "security.resumed") { S.stop = false; pills(); }
  if (e.type === "system.llm") refreshTop();
  if (e.type.startsWith("task.")) { if (["task.in_progress", "task.completed", "task.failed", "task.pending", "task.cancelled", "task.waiting", "task.approval_required"].includes(e.type)) refreshTop(); }
  if (e.type === "system.alert") toast(e.details || "Alerta", e.outcome === "error" ? "bad" : "warn");
  if (e.type === "voice.mics_changed") { toast("🎙️ " + (e.details || "Cambio de micrófono"), e.outcome === "ok" ? "ok" : "warn"); if (typeof micChip === "function") micChip(); }
  if (e.type === "task.approval_required") toast(`Aprobación necesaria: ${e.task_id}`, "warn");
  if (e.type === "task.completed" && e.task_id) toast(`✅ ${e.task_id} completada`, "ok");
  S.listeners.forEach(fn => { try { fn(e); } catch (x) { /* */ } });
  const V = VIEWS[S.view];
  if (V && V.onEvent) V.onEvent(e);
  else if (V && V.live && V.live.some(p => e.type.startsWith(p))) liveRefresh();
}

let topTimer = null;
function refreshTop() { clearTimeout(topTimer); topTimer = setTimeout(loadTop, 600); }
async function loadTop() {
  try {
    const d = await GET("/api/dashboard"); S.dash = d; S.running = d.running; S.stop = d.emergency_stop; S.llmOnline = d.llm.online && d.llm.installed;
    S.llm = d.llm; pills();
    const ap = d.approvals; $("#badge-tareas").innerHTML = ap ? `<span class="tag st-APPROVAL_REQUIRED">${ap}</span>` : "";
    $("#badge-centralita").innerHTML = d.calls_active ? `<span class="tag st-ACTIVE">${d.calls_active}</span>` : "";
  } catch (e) { /* sin conexión: los indicadores lo reflejan */ }
}
function pills() {
  $("#pill-ws").innerHTML = `<span class="dot ${S.wsOk ? "ok" : "bad"}"></span>${S.wsOk ? "Tiempo real" : "Sin conexión"}`;
  const l = S.llm || {};
  $("#pill-llm").innerHTML = `<span class="dot ${S.llmOnline ? "ok" : l.online ? "warn" : "bad"}"></span>${S.llmOnline ? "IA local · " + esc(l.model) : l.online ? "Falta el modelo " + esc(l.model || "") : "IA local apagada"}`;
  $("#pill-llm").style.cursor = "pointer"; $("#pill-llm").onclick = () => go("modelos");
  $("#pill-work").innerHTML = `<span class="dot ${S.running.length ? "work" : ""}"></span>${S.running.length} en curso`;
  const b = $("#stopbtn"); b.classList.toggle("on", S.stop); b.textContent = S.stop ? "▶ REANUDAR OFICINA" : "■ PARADA DE EMERGENCIA";
  $("#banner-stop").classList.toggle("show", S.stop);
}
$("#stopbtn").onclick = async () => {
  if (!S.stop) { const ok = await confirmBox("Se detendrán todos los agentes, tareas en curso, automatizaciones y llamadas IA. ¿Continuar?"); if (!ok) return; }
  const r = await act($("#stopbtn"), () => POST("/api/security/emergency", { on: !S.stop }));
  S.stop = r.emergency_stop; pills(); toast(S.stop ? `Oficina detenida (${r.stopped} ejecuciones paradas)` : "Oficina reanudada", S.stop ? "warn" : "ok"); render();
};

async function loadBoot() {
  const b = await GET("/api/bootstrap"); S.boot = b;
  S.agents = Object.fromEntries(b.agents.map(a => [a.id, a])); S.deps = Object.fromEntries(b.departments.map(d => [d.code, d]));
  $("#sidefoot").innerHTML = `v${esc(b.version)} · ${b.agents.length} agentes · ${b.departments.length} departamentos<br><span class="dim">Propietario: ${esc(b.company.owner)}</span>`;
}

function quickMenu() {
  $("#quick").outerHTML = menu("⚡ Acciones rápidas", [
    { icon: "💬", label: "Abrir chat interno", fn: () => go("chat") },
    { icon: "🏛️", label: "Hablar con la CEO", fn: () => go("ceo") },
    { icon: "📞", label: "Llamar a recepción", fn: () => go("centralita/100") },
    { icon: "✅", label: "Crear tarea", fn: () => taskForm() },
    { icon: "📁", label: "Iniciar proyecto", fn: () => projectForm() },
    { icon: "⛔", label: "Ver tareas bloqueadas", fn: () => go("tareas/BLOCKED") },
  ]).replace('class="menu "', 'class="menu" id="quick"');
}

async function boot() {
  renderNav(); quickMenu();
  if (!S.token) { $("#view").innerHTML = `<div class="err">Falta la clave de acceso. Abre la oficina desde su icono («Island Crew AI Office») para entrar de forma segura.</div>`; return; }
  try { await loadBoot(); } catch (e) { $("#view").innerHTML = `<div class="err">No se puede conectar con la oficina: ${esc(e.message)}</div>`; return; }
  connectWS(); await loadTop(); route();
  setInterval(loadTop, 15000);
}
window.addEventListener("DOMContentLoaded", boot);
