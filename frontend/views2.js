/* Vistas: Chat interno, Centralita, Conocimiento, Memoria, Automatizaciones, Analítica, Monitor, Modelos IA,
   Seguridad, Registro, Copias de seguridad y Ajustes. */
"use strict";

// ============ CHAT (componente reutilizable) ============
let chatCh = null;
function chatMsg(m, tasksMap) {
  const me = m.author === "owner", sys = m.author === "system";
  const a = S.agents[m.author];
  const pend = m.pending && m.task_id;
  return `<div class="msg ${me ? "me" : ""} ${sys ? "sys" : ""}" data-id="${m.id}">${me ? "" : avatar(a || { id: m.author, name: who(m.author) })}
    <div><div class="who">${esc(who(m.author))} · ${fmtT(m.ts)}${m.task_id ? ` · <a href="javascript:openTask('${m.task_id}')">${esc(m.task_id)}</a>` : ""}</div>
    <div class="bub ${pend ? "typing" : ""}">${me ? esc(m.content).replace(/\n/g, "<br>") : md(m.content)}</div></div></div>`;
}
async function chatPanel(box, channel, placeholder, compact) {
  chatCh = channel;
  const hist = await GET(`/api/chat/${encodeURIComponent(channel)}`);
  box.innerHTML = `<div class="msgs" style="height:${compact ? "calc(100vh - 220px)" : "calc(100vh - 170px)"}"><div class="msglist" id="ml">${hist.map(m => chatMsg(m)).join("") || `<div class="empty">Empieza la conversación. ${channel === "company" ? "Usa <b>@Marketing</b>, <b>@Ventas</b>, <b>@CEO</b>… para dirigirte a un departamento." : ""}</div>`}</div>
    <form class="composer" id="cf"><textarea name="t" rows="2" placeholder="${esc(placeholder)}" style="min-height:44px"></textarea><button class="btn primary">Enviar</button></form>
    <div class="row small dim" id="mentions" style="margin-top:6px">${["CEO", "Recepción", "Ventas", "Soporte", "Marketing", "Desarrollo", "Investigación", "Administración", "RRHH", "Finanzas", "Operaciones"].sort().map(x => `<a href="javascript:void 0" data-mn="${x}">@${x}</a>`).join(" ")}</div></div>`;
  const ml = $("#ml", box); ml.scrollTop = ml.scrollHeight;
  const f = $("#cf", box);
  $$("[data-mn]", box).forEach(a => a.onclick = () => { f.t.value = `@${a.dataset.mn} ` + f.t.value.replace(/^@\S+\s*/, ""); f.t.focus(); });
  f.t.onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); f.requestSubmit(); } };
  f.onsubmit = async (e) => { e.preventDefault(); const text = f.t.value.trim(); if (!text) return; f.t.value = "";
    try { await act(f.querySelector("button"), () => POST(`/api/chat/${encodeURIComponent(channel)}`, { text })); } catch (x) { f.t.value = text; } };
}
function chatOnEvent(e) {
  if (e.type === "chat.message" && e.data.channel === chatCh) {
    const ml = $("#ml"); if (!ml) return;
    if (ml.querySelector(".empty")) ml.innerHTML = "";
    if (!e.data.pending && e.task_id) $$(`.msg .bub.typing`, ml).forEach(b => { const w = b.closest(".msg"); if (w.innerHTML.includes(e.task_id)) b.classList.remove("typing"); });
    ml.insertAdjacentHTML("beforeend", chatMsg({ ...e.data, ts: e.ts, task_id: e.task_id }));
    ml.scrollTop = ml.scrollHeight;
  }
  if (e.type === "agent.status" && chatCh === "agent:" + e.agent) {
    const st = $("#agstatus"); if (st) st.innerHTML = `${tag(e.data.status, AS)} ${esc(e.data.activity || "")}`;
  }
}

VIEWS.chat = { title: "Chat interno", crumb: "Habla con la empresa, un departamento o un agente",
  async render(arg) {
    const ch = arg || "company"; const chans = await GET("/api/chat");
    const agentCh = chans.filter(c => c.channel.startsWith("agent:")).map(c => c.channel.slice(6));
    const btn = (c, label) => `<button class="${c === ch ? "on" : ""}" onclick="go('chat/${c}')">${label}</button>`;
    const title = ch === "company" ? "🏢 Toda la empresa" : ch === "ceo" ? "🏛️ CEO" : ch.startsWith("dept:") ? depName(ch.slice(5)) : ch.startsWith("agent:") ? `${who(ch.slice(6))}` : ch;
    return `<div class="chat"><div class="card channels"><h3>Canales</h3>${btn("company", "🏢 Toda la empresa")}${btn("ceo", "🏛️ CEO")}
      ${acc("ch-deps", "Departamentos", Object.values(S.deps).sort((a, b) => a.name.localeCompare(b.name)).map(d => btn("dept:" + d.code, `${d.emoji} ${esc(d.name)}`)).join(""), ch.startsWith("dept:"))}
      ${acc("ch-ag", "Conversaciones con agentes", (agentCh.length ? agentCh.map(id => btn("agent:" + id, `${avatar(S.agents[id])} ${esc(who(id))}`)).join("") : '<div class="dim small">Abre un agente y pulsa «Chatear».</div>') +
        `<select id="newag" style="margin-top:8px"><option value="">+ Nuevo chat con…</option>${Object.values(S.agents).sort((a, b) => a.name.localeCompare(b.name)).map(a => `<option value="${a.id}">${esc(a.name)} · ${esc(a.position)}</option>`).join("")}</select>`, ch.startsWith("agent:"))}
    </div><div class="card" style="display:flex;flex-direction:column"><div class="row" style="margin-bottom:6px"><b>${title}</b>${ch.startsWith("agent:") ? `<span id="agstatus">${tag((S.agents[ch.slice(6)] || {}).status, AS)}</span>` : ""}
      <span class="right small dim">${ch.startsWith("agent:") ? "Conversación directa (sin crear tareas)" : ch.startsWith("dept:") ? "Cada mensaje se convierte en una tarea del departamento" : "Sin @ lo recibe la CEO y el orquestador lo reparte"}</span></div><div id="chatbox"></div></div></div>`;
  },
  after(el, arg) {
    const ch = arg || "company";
    const ph = ch.startsWith("dept:") ? `Encargo para ${depName(ch.slice(5))}…` : ch.startsWith("agent:") ? `Escribe a ${who(ch.slice(6))}…` : "Escribe una instrucción… (Intro para enviar)";
    chatPanel($("#chatbox", el), ch.startsWith("dept:") ? ch : ch, ph);
    const n = $("#newag", el); if (n) n.onchange = () => n.value && go("chat/agent:" + n.value);
  },
  onEvent: chatOnEvent };

// ============ CENTRALITA ============
let activeCall = null;
VIEWS.centralita = { title: "Centralita", crumb: "Extensiones internas con agentes de voz IA", live: ["call.started", "call.ended"],
  async render(ext) {
    const [exts, calls, vs] = await Promise.all([GET("/api/phone/extensions"), GET("/api/phone/calls?limit=40"), GET("/api/voice/status")]);
    const active = calls.find(c => c.status === "ACTIVE" && (!activeCall || c.id === activeCall));
    if (active) activeCall = active.id;
    const voiceReady = vs.stt && vs.mic;
    return `${!voiceReady ? `<div class="note" style="margin-bottom:14px">Modo voz: ${vs.tts ? "voz de salida lista (macOS)" : "voz de salida no disponible en este sistema"} · reconocimiento de voz ${vs.stt ? "listo" : "<b>no instalado</b>"} · micrófono ${vs.mic ? "listo" : "<b>no instalado</b>"}.
      ${!vs.stt || !vs.mic ? "Ejecuta <span class='mono'>scripts/install_voice.sh</span> para hablar de viva voz. Mientras tanto puedes llamar en modo texto (misma IA, mismas transferencias)." : ""}
      SIP/Asterisk: ${vs.sip ? "instalado" : "no instalado (opcional, ver docs/TELEFONIA.md)"}.</div>` : ""}
    <div class="callbox"><div class="col">
      <div class="card"><h3>Extensiones</h3><div class="grid g4">${exts.map(x => `<div class="card" style="padding:12px;${x.extension === ext ? "border-color:var(--gold)" : ""}">
        <div class="row"><span style="font-size:18px">${x.emoji}</span><b class="mono" style="color:var(--gold)">${x.extension}</b><span class="right dot ${x.current_call ? "work" : x.available ? "ok" : "bad"}"></span></div>
        <div class="small" style="margin:4px 0 8px"><b>${esc(x.name)}</b><div class="dim">${esc(x.agent_name || "—")}${x.voice ? " · voz " + esc(x.voice) : ""}</div></div>
        ${menu("📞 Llamar", [{ icon: "⌨️", label: "Llamada en modo texto", fn: (b) => startCall(x.extension, "TEXT", b) }, { icon: "🎙️", label: voiceReady ? "Llamada de voz" : "Llamada de voz (requiere instalar voz)", fn: (b) => startCall(x.extension, "VOICE", b) }], "left")}</div>`).join("")}</div></div>
      <div class="card"><h3>Historial de llamadas</h3>${calls.length ? `<table><tr><th>Llamada</th><th>Ext.</th><th>Estado</th><th>Duración</th><th>Transferencias</th></tr>${calls.map(c => `<tr class="click" onclick="callView('${c.id}')"><td class="mono">${esc(c.id)}<div class="dim small">${fmtD(c.started_at)} · ${c.mode === "VOICE" ? "voz" : "texto"}</div></td><td>${esc(c.extension)}</td><td>${tag(c.status, { ACTIVE: "En curso", ENDED: "Finalizada", INTERRUPTED: "Interrumpida" })}</td><td>${dur((c.ended_at || Date.now() / 1000) - c.started_at)}</td><td>${c.transfers.map(t => `${t.from}→${t.to}`).join(", ") || "—"}${c.task_id ? `<br><a href="javascript:openTask('${c.task_id}')">${c.task_id}</a>` : ""}</td></tr>`).join("")}</table>` : '<div class="empty">Sin llamadas todavía.</div>'}</div>
    </div><div class="card" id="callpanel">${active ? "" : '<h3>Llamada</h3><div class="empty"><span class="ring">📞</span><br>Elige una extensión para llamar.<br><span class="small">La recepción (100) es la puerta de entrada.</span></div>'}</div></div>`;
  },
  after(el, ext) { if (activeCall) callPanel(activeCall); },
  onEvent(e) {
    if (e.type === "call.handsfree" && e.data && e.data.call_id === activeCall) hfShow(e.data);
    if (e.type === "call.utterance" && e.data.call_id === activeCall) appendUtt(e.data);
    else if (e.type === "call.transferred" && activeCall) callPanel(activeCall);
    else if (["call.started", "call.ended"].includes(e.type)) liveRefresh();
  } };

async function startCall(ext, mode, btn) {
  const c = await act(btn, () => POST("/api/phone/calls", { extension: ext, mode }), "Llamada conectada");
  activeCall = c.id; render();
}
function appendUtt(u) {
  const tr = $("#transcript"); if (!tr) return;
  tr.insertAdjacentHTML("beforeend", uttRow(u)); tr.scrollTop = tr.scrollHeight;
}
const uttRow = (u) => `<div class="msg ${u.who === "caller" ? "me" : ""}">${u.who === "caller" ? "" : avatar(S.agents[u.who])}<div><div class="who">${u.who === "caller" ? "Tú" : esc(who(u.who))} · ext ${esc(u.ext)}</div><div class="bub">${esc(u.text)}</div></div></div>`;
async function callPanel(id) {
  const c = await GET(`/api/phone/calls/${id}`); const box = $("#callpanel"); if (!box) return;
  const live = c.status === "ACTIVE"; const exts = await GET("/api/phone/extensions");
  const cn = $("#cv-name"); if (cn) cn.innerHTML = `<b>${esc(who(c.agent_id))}</b><span>${esc((S.agents[c.agent_id] || {}).position || "")}</span>`;
  box.innerHTML = `<h3>${live ? '<span class="ring">📞</span>' : "📞"} ${live ? "Llamada en curso" : esc(c.id)} ${live ? `<span class="mono" data-t0="${c.started_at}">00:00:00</span>` : ""} <span class="sp"></span>${tag(c.status, { ACTIVE: "En curso", ENDED: "Finalizada", INTERRUPTED: "Interrumpida" })}</h3>
    <div class="small muted" style="margin-bottom:8px">Ext. actual <b class="mono">${esc(c.extension)}</b> · ${esc(who(c.agent_id))} · ${c.mode === "VOICE" ? "voz" : "texto"}</div>
    ${c.context ? `<div class="note small" style="margin-bottom:8px">Contexto transferido: ${esc(c.context)}</div>` : ""}
    <div class="transcript" id="transcript">${c.transcript.map(uttRow).join("")}</div>
    ${live && c.mode === "VOICE" ? `<div class="hfbar" id="hfbar"><span class="hfdot"></span><b id="hfstate">Conectando…</b><span class="small dim" id="hfdetail">Habla con naturalidad: te escucho solo, sin pulsar nada.</span></div>` : ""}
    ${live ? `<form id="sayf" class="composer"><input name="t" placeholder="${c.mode === "VOICE" ? "También puedes escribir…" : "Escribe lo que dirías al teléfono…"}"><button class="btn primary">Enviar</button></form>
      <div class="row" style="margin-top:8px">${c.mode === "VOICE" ? `<button class="btn sm" type="button" id="hftoggle">${c.metrics.handsfree === false ? "▶ Reanudar escucha" : "⏸ Pausar escucha"}</button><button class="btn sm" type="button" onclick="micPicker()" title="Elegir y probar el micrófono">🎚 Micrófono</button><span class="small" id="micchip"></span>` : ""}
      ${menu("↪ Transferir", exts.filter(x => x.extension !== c.extension).map(x => ({ icon: x.emoji, label: `${x.extension} · ${x.name}`, fn: (b) => act(b, () => POST(`/api/phone/calls/${id}/transfer`, { extension: x.extension, summary: "" }), "Transferida").then(() => callPanel(id)) })), "left")}
      <button class="btn danger right" id="hang">Colgar</button></div>` : `<div class="row" style="margin-top:10px"><button class="btn" onclick="activeCall=null;render()">Cerrar</button></div>`}`;
  const tr = $("#transcript", box); tr.scrollTop = tr.scrollHeight;
  if (!live) return;
  const f = $("#sayf", box);
  f.onsubmit = async (e) => { e.preventDefault(); const t = f.t.value.trim(); if (!t) return; f.t.value = "";
    const r = await act(f.querySelector("button"), () => POST(`/api/phone/calls/${id}/say`, { text: t })); if (r.status !== "ACTIVE" || r.transferred) callPanel(id); };
  $("#hang", box).onclick = (e) => act(e.target, () => POST(`/api/phone/calls/${id}/end`), "Llamada finalizada").then(() => { activeCall = null; render(); });
  const hft = $("#hftoggle", box);
  if (hft) {
    micChip();
    // Manos libres: empieza solo al abrir la llamada (salvo que lo hayas pausado)
    if (c.metrics.handsfree !== false) POST(`/api/phone/calls/${id}/handsfree`, { on: true }).catch(e => toast(e.message, "bad"));
    if (c.metrics.hf_state) hfShow({ state: c.metrics.hf_state });
    hft.onclick = async () => { const on = hft.textContent.includes("Reanudar");
      await act(hft, () => POST(`/api/phone/calls/${id}/handsfree`, { on })); hft.textContent = on ? "⏸ Pausar escucha" : "▶ Reanudar escucha"; };
  }
}
const HF = { listening: ["🎧", "Te escucho…", "ok"], thinking: ["🤔", "Pensando la respuesta…", "work"], speaking: ["🗣️", "Hablando…", "work"],
  paused: ["⏸", "Escucha en pausa", "dim"], nomic: ["🎙️", "Sin micrófono", "bad"], stopped: ["■", "Llamada terminada", "dim"] };
function hfShow(d) {
  const st = HF[d.state] || ["•", d.state, ""]; const b = $("#hfbar"); if (!b) return;
  b.className = "hfbar " + st[2]; $("#hfstate").textContent = `${st[0]} ${st[1]}`;
  if (d.state === "nomic") $("#hfdetail").textContent = d.detail || "Conecta un micrófono"; else if (d.state === "listening") $("#hfdetail").textContent = "Habla con naturalidad: te escucho solo, sin pulsar nada.";
  else $("#hfdetail").textContent = "";
}
function callView(id) { activeCall = id; callPanel(id); }

// ============ CONOCIMIENTO ============
VIEWS.kb = { title: "Conocimiento", crumb: "Biblioteca de la empresa con búsqueda y fuentes", live: ["knowledge."],
  async render() {
    const docs = await GET("/api/knowledge");
    const depOpts = `<option value="ALL">Toda la empresa</option>${Object.values(S.deps).sort((a, b) => a.name.localeCompare(b.name)).map(d => `<option value="${d.code}">${esc(d.name)}</option>`).join("")}`;
    return `<div class="grid g3"><div class="col">
      <div class="card"><h3>Añadir documentos</h3><form id="up"><div class="drop" id="drop">Arrastra aquí PDF, DOCX, TXT o Markdown<br><span class="small">o</span><br><input type="file" name="files" multiple accept=".pdf,.docx,.txt,.md,.markdown,.csv" style="margin-top:8px"></div>
        <div class="grid g2" style="margin-top:10px"><div class="field"><label>Acceso</label><select name="department">${depOpts}</select></div><div class="field"><label>Categoría</label><input name="category" placeholder="Procedimientos, FAQ…"></div></div>
        <div class="field"><label>Etiquetas (comas)</label><input name="tags"></div><button class="btn primary">Subir e indexar</button></form></div>
      <div class="card"><form id="tx"><h3>Escribir un documento <span class="sp"></span><button type="button" class="btn sm gold" data-ai="document:*">✨ IA</button></h3>
        <div class="field"><label>Título</label><input name="title">${aiField("document", "title")}</div><div class="field"><label>Texto</label><textarea name="text" style="min-height:120px"></textarea>${aiField("document", "text", 1)}</div>
        <div class="field"><label>Acceso</label><select name="department">${depOpts}</select></div><button class="btn">Guardar e indexar</button></form></div>
    </div><div class="card span2"><h3>Biblioteca (${docs.length}) <span class="sp"></span>${menu("Mantenimiento", [{ icon: "♻️", label: "Reindexar todo", fn: (b) => act(b, () => POST("/api/knowledge/reindex"), (r) => `${r.reindexed} documentos reindexados`) }])}</h3>
      <form id="sq" class="row" style="margin-bottom:12px"><input name="q" placeholder="Pregunta o busca por significado (p. ej. «cómo cambiar una reserva»)"><button class="btn">Buscar</button></form><div id="sres"></div>
      ${docs.length ? `<table><tr><th>Documento</th><th>Acceso</th><th>Versión</th><th>Tamaño</th><th></th></tr>${docs.map(d => `<tr><td><a href="javascript:docView(${d.id})"><b>${esc(d.title)}</b></a><div class="small dim">${esc(d.category || "")} ${d.tags.map(t => "#" + esc(t)).join(" ")}</div></td><td>${d.department === "ALL" ? "Toda la empresa" : esc(depName(d.department))}</td><td>v${d.version}</td><td>${Math.round(d.chars / 1000)}k car.</td>
        <td>${menu("⋯", [{ icon: "👁", label: "Ver", fn: () => docView(d.id) }, { icon: "🗑", label: "Eliminar", danger: true, fn: async (b) => { if (await confirmBox(`¿Eliminar «${esc(d.title)}» de la biblioteca?`)) act(b, () => DEL(`/api/knowledge/${d.id}`), "Eliminado").then(render); } }])}</td></tr>`).join("")}</table>` : '<div class="empty">La biblioteca está vacía. Sube políticas, procedimientos, catálogos o FAQ: los agentes los consultarán y citarán.</div>'}</div></div>`;
  },
  after(el) {
    const up = $("#up", el), drop = $("#drop", el);
    ["dragenter", "dragover"].forEach(ev => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
    ["dragleave", "drop"].forEach(ev => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
    drop.addEventListener("drop", (e) => { up.files.files = e.dataTransfer.files; toast(`${e.dataTransfer.files.length} archivo(s) listo(s) para subir`); });
    up.onsubmit = async (e) => { e.preventDefault(); if (!up.files.files.length) return toast("Elige al menos un archivo", "warn");
      const fd = new FormData(); [...up.files.files].forEach(f => fd.append("files", f)); fd.append("department", up.department.value); fd.append("category", up.category.value); fd.append("tags", up.tags.value);
      await act(up.querySelector("button"), () => api("/api/knowledge/upload", { method: "POST", body: fd }), (r) => `${r.length} documento(s) indexado(s)`); render(); };
    const tx = $("#tx", el); tx.onsubmit = async (e) => { e.preventDefault();
      await act(tx.querySelector("button.btn:not(.gold):not(.ai)"), () => POST("/api/knowledge/text", { title: tx.title.value.trim(), text: tx.text.value, department: tx.department.value }), "Documento guardado"); render(); };
    const sq = $("#sq", el); sq.onsubmit = async (e) => { e.preventDefault(); const r = await act(sq.querySelector("button"), () => GET(`/api/knowledge/search?q=${encodeURIComponent(sq.q.value)}`));
      $("#sres").innerHTML = r.length ? r.map(x => `<div class="card" style="margin-bottom:8px;padding:10px 14px"><b>${esc(x.title)}</b> <span class="small dim">fragmento ${x.chunk_no + 1}</span><div class="small muted">${esc(x.text.slice(0, 400))}</div></div>`).join("") : '<div class="dim small" style="margin-bottom:10px">Sin resultados.</div>'; };
  } };
async function docView(id) { const d = await GET(`/api/knowledge/${id}`); modal(`<h2>${esc(d.title)}<span class="sp"></span><button class="btn sm ghost" onclick="closeModal()">✕</button></h2><div class="small dim" style="margin-bottom:10px">v${d.version} · ${d.chunks} fragmentos · ${esc(d.filename || "texto")}</div><div class="deliv" style="white-space:pre-wrap">${esc(d.text)}</div>`, "wide"); }

// ============ MEMORIA ============
const SC = { company: "Empresa", department: "Departamento", agent: "Agente", client: "Cliente", project: "Proyecto", task: "Tarea" };
VIEWS.memoria = { title: "Memoria", crumb: "Lo que la empresa recuerda (puedes revisarlo y borrarlo)", live: ["memory."],
  async render() {
    const sc = S.memScope || "", q = S.memQ || "";
    const mems = await GET(`/api/memory?scope=${sc}&q=${encodeURIComponent(q)}`);
    return `<div class="grid g3"><div class="card"><form id="mf"><h3>Añadir memoria <span class="sp"></span><button type="button" class="btn sm gold" data-ai="memory:content">✨ IA</button></h3>
      <div class="field"><label>Ámbito</label><select name="scope">${Object.entries(SC).sort((a, b) => a[1].localeCompare(b[1])).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select></div>
      <div class="field"><label>Referencia (código de departamento, ID de agente, proyecto o cliente)</label><input name="scope_ref"></div>
      <div class="field"><label>Contenido</label><textarea name="content"></textarea></div>
      <div class="field"><label>Caduca en (días, opcional)</label><input name="ttl" inputmode="numeric"></div><button class="btn primary">Guardar</button></form>
      <p class="small dim">Si guardas algo que contradice una memoria anterior, la anterior queda sustituida automáticamente.</p></div>
    <div class="card span2"><div class="row" style="margin-bottom:12px"><select id="msc" style="max-width:200px"><option value="">Todos los ámbitos</option>${Object.entries(SC).sort((a, b) => a[1].localeCompare(b[1])).map(([k, v]) => `<option value="${k}" ${k === sc ? "selected" : ""}>${v}</option>`).join("")}</select><input id="mq" placeholder="Buscar…" value="${esc(q)}" style="max-width:300px"></div>
      ${mems.length ? `<table>${mems.map(m => `<tr><td style="width:120px"><span class="tag">${SC[m.scope]}</span><div class="small dim">${esc(m.scope_ref ? who(m.scope_ref) : "")}</div></td><td>${esc(m.content)}<div class="small dim">${esc(who(m.source))} · ${ago(m.updated_at)}${m.expires_at ? " · caduca " + fmtD(m.expires_at) : ""}</div></td>
        <td style="width:70px">${menu("⋯", [{ icon: "✏️", label: "Editar", fn: () => memEdit(m) }, { icon: "🗑", label: "Borrar", danger: true, fn: async (b) => { if (await confirmBox("¿Borrar esta memoria?")) act(b, () => DEL(`/api/memory/${m.id}`), "Borrada").then(render); } }])}</td></tr>`).join("")}</table>` : '<div class="empty">Sin memorias. Los agentes guardan aquí los datos duraderos que descubren al trabajar.</div>'}</div></div>`;
  },
  after(el) {
    const f = $("#mf", el);
    f.onsubmit = async (e) => { e.preventDefault(); const r = await act(f.querySelector("button.primary"), () => POST("/api/memory", { scope: f.scope.value, scope_ref: f.scope_ref.value.trim() || null, content: f.content.value.trim(), ttl_days: f.ttl.value ? +f.ttl.value : null }));
      toast(r.duplicate ? "Ya existía una memoria igual" : r.conflict_with ? `Guardada; sustituye a la memoria #${r.conflict_with}` : "Memoria guardada", r.duplicate ? "warn" : "ok"); render(); };
    $("#msc", el).onchange = (e) => { S.memScope = e.target.value; render(); };
    const q = $("#mq", el); q.oninput = () => { S.memQ = q.value; clearTimeout(q._t); q._t = setTimeout(() => render().then(() => { const n = $("#mq"); n.focus(); n.setSelectionRange(n.value.length, n.value.length); }), 350); };
  } };
function memEdit(m) {
  const md_ = modal(`<h2>Editar memoria</h2><div class="field"><textarea id="mc">${esc(m.content)}</textarea></div><div class="row"><span class="right"></span><button class="btn primary" id="ok">Guardar</button></div>`);
  $("#ok", md_).onclick = (e) => act(e.target, () => PUT(`/api/memory/${m.id}`, { content: $("#mc", md_).value }), "Actualizada").then(() => { closeModal(); render(); });
}

// ============ AUTOMATIZACIONES ============
VIEWS.automatizaciones = { title: "Automatizaciones", crumb: "Programadas y por evento, conectadas al motor de tareas", live: ["automation.", "proposal."],
  async render() {
    const [autos, props] = await Promise.all([GET("/api/automations"), GET("/api/proposals")]);
    const sch = (a) => { const p = (a.schedule || "").split(" "); if (a.trigger === "event") return `Al ocurrir «${a.schedule}»`; if (p[0] === "every") return `Cada ${p[1]} min`; if (p[0] === "daily") return `Cada día a las ${p[1]}`; if (p[0] === "weekly") return `Cada ${["", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"][+p[1]]} a las ${p[2]}`; return a.schedule; };
    return `<div class="card" style="margin-bottom:16px"><table><tr><th>Automatización</th><th>Cuándo</th><th>Estado</th><th>Última ejecución</th><th>Resultado</th><th></th></tr>
      ${autos.map(a => `<tr><td><b>${esc(a.name)}</b><div class="small dim">${a.runs} ejecuciones</div></td><td class="small">${esc(sch(a))}</td>
        <td><label class="check"><input type="checkbox" data-auto="${a.id}" ${a.enabled ? "checked" : ""}> ${a.enabled ? "Activa" : "Pausada"}</label></td><td class="small">${ago(a.last_run)}</td><td class="small muted">${esc(a.last_result || "—")}</td>
        <td>${a.trigger === "schedule" ? `<button class="btn sm" data-run="${a.id}">▶ Ejecutar ahora</button>` : ""}</td></tr>`).join("")}</table></div>
      <div class="card"><h3>Propuestas de mejora de los agentes</h3><p class="small dim">Los agentes analizan su rendimiento real y proponen mejoras. Nunca cambian permisos ni seguridad: tú decides.</p>
      ${props.length ? props.map(p => acc("pr-" + p.id, `${tag(p.status === "PROPOSED" ? "WAITING" : p.status === "APPROVED" ? "COMPLETED" : "CANCELLED", { WAITING: "Propuesta", COMPLETED: "Aprobada", CANCELLED: "Rechazada" })} ${esc(p.title)} <span class="dim small">${esc(who(p.agent_id))} · ${ago(p.created_at)}</span>`,
        `${md(p.body)}${p.status === "PROPOSED" ? `<div class="row" style="margin-top:10px"><button class="btn primary sm" data-pd="${p.id}:1">Aprobar</button><button class="btn sm" data-pd="${p.id}:0">Rechazar</button></div>` : ""}`)).join("") : '<div class="dim small">Sin propuestas. Ejecuta «Análisis de rendimiento» para generar una.</div>'}</div>`;
  },
  after(el) {
    $$("[data-auto]", el).forEach(c => c.onchange = () => act(null, () => PUT(`/api/automations/${c.dataset.auto}`, { enabled: c.checked }), c.checked ? "Activada" : "Pausada").then(render));
    $$("[data-run]", el).forEach(b => b.onclick = () => act(b, () => POST(`/api/automations/${b.dataset.run}/run`), (r) => r.last_result).then(render));
    $$("[data-pd]", el).forEach(b => b.onclick = () => { const [id, ok] = b.dataset.pd.split(":"); act(b, () => POST(`/api/proposals/${id}/decide`, { approve: ok === "1" }), ok === "1" ? "Aprobada y guardada en memoria" : "Rechazada").then(render); });
  } };

// ============ ANALÍTICA ============
VIEWS.analitica = { title: "Analítica", crumb: "Rendimiento real (no se mide por número de mensajes)", live: ["task.completed", "task.failed"],
  async render() {
    const a = await GET("/api/analytics");
    const maxD = Math.max(1, ...a.departments.map(d => d.total));
    const days = []; for (let i = 13; i >= 0; i--) { const d = new Date(Date.now() - i * 86400000); const k = d.toISOString().slice(0, 10); days.push([k, (a.completed_by_day.find(x => x.day === k) || {}).n || 0]); }
    const maxDay = Math.max(1, ...days.map(d => d[1]));
    return `<div class="grid g4" style="margin-bottom:16px">
      <div class="card kpi green"><div class="l">Tareas completadas</div><div class="v">${a.departments.reduce((s, d) => s + (d.completed || 0), 0)}</div></div>
      <div class="card kpi red"><div class="l">Fallidas</div><div class="v">${a.departments.reduce((s, d) => s + (d.failed || 0), 0)}</div></div>
      <div class="card kpi"><div class="l">Llamadas a la IA local</div><div class="v">${a.model_calls}</div><div class="s">Coste de API: 0 € (solo electricidad)</div></div>
      <div class="card kpi gold"><div class="l">Llamadas telefónicas</div><div class="v">${a.calls.total || 0}</div><div class="s">${a.calls.transferred || 0} transferidas · media ${dur(a.calls.avg_s)}</div></div></div>
    <div class="grid g2"><div class="card"><h3>Completadas por día (14 días)</h3><div class="chartbars">${days.map(([k, n]) => `<div title="${k}: ${n}"><i style="height:${n / maxDay * 100}%"></i><span>${k.slice(8)}</span></div>`).join("")}</div></div>
      <div class="card"><h3>Por departamento</h3>${a.departments.length ? a.departments.map(d => `<div class="hbar"><span>${esc(depName(d.department))}</span><div class="bar"><i style="width:${(d.completed || 0) / maxD * 100}%"></i></div><span class="small">${d.completed || 0}/${d.total}</span></div>`).join("") : '<div class="dim small">Sin datos aún.</div>'}</div></div>
    <div class="card" style="margin-top:16px"><h3>Por agente</h3>${a.agents.length ? `<table><tr><th>Agente</th><th>Tareas</th><th>Completadas</th><th>Fallidas</th><th>Tiempo medio</th><th>Llamadas IA</th><th>Delegaciones</th><th>Mensajes</th></tr>${a.agents.map(r => `<tr class="click" onclick="go('agentes/${r.agent_id}')"><td><b>${esc(r.name || r.agent_id)}</b><div class="small dim">${esc(depName(r.department))}</div></td><td>${r.total}</td><td>${r.completed || 0}</td><td>${r.failed || 0}</td><td>${dur(r.avg_s)}</td><td>${r.model_calls || 0}</td><td>${r.delegations}</td><td>${r.messages}</td></tr>`).join("")}</table>` : '<div class="dim small">Sin datos aún.</div>'}</div>`;
  } };

// ============ MONITOR ============
VIEWS.monitor = { title: "Monitor del sistema", crumb: "Recursos y servicios medidos en tu Mac",
  async render() {
    const s = await GET("/api/system"); const m = s.metrics, sv = s.services;
    const svc = (ok, name, info) => `<div class="row" style="margin-bottom:8px"><span class="dot ${ok ? "ok" : "bad"}"></span><b>${name}</b><span class="right small muted">${info || (ok ? "En marcha" : "Detenido")}</span></div>`;
    return `<div class="grid g4" style="margin-bottom:16px">
      <div class="card gauge"><span class="muted small">CPU (${m.cpu_count} núcleos)</span><span class="v" id="g-cpu">${Math.round(m.cpu)} %</span><div class="bar"><i id="b-cpu" style="width:${m.cpu}%"></i></div></div>
      <div class="card gauge"><span class="muted small">RAM</span><span class="v" id="g-ram">${m.ram_used_gb} / ${m.ram_total_gb} GB</span><div class="bar"><i id="b-ram" style="width:${m.ram_percent}%"></i></div></div>
      <div class="card gauge"><span class="muted small">Disco (datos)</span><span class="v">${m.disk_free_gb} GB libres</span><div class="bar"><i style="width:${m.disk_percent}%"></i></div></div>
      <div class="card gauge"><span class="muted small">Tiempo encendida</span><span class="v">${dur(m.uptime_s)}</span><span class="small dim">${esc(m.platform)} · Python ${esc(m.python)}</span></div></div>
    <div class="grid g3"><div class="card"><h3>Servicios</h3>${svc(sv.backend, "API central")}${svc(sv.database, "Base de datos", `${m.db_size_mb} MB`)}${svc(sv.ollama, "IA local (Ollama)")}${svc(sv.agent_runtime, "Motor de agentes", `${s.running_tasks.length} trabajos`)}
      ${svc(S.wsOk, "Tiempo real", `${sv.websocket_clients} conexión(es)`)}${svc(sv.automations, "Automatizaciones")}${svc(sv.voice.tts, "Voz de salida", sv.voice.tts ? "macOS say" : "No disponible")}${svc(sv.voice.stt, "Reconocimiento de voz", sv.voice.stt ? "faster-whisper " + sv.voice.stt_model : "No instalado")}${svc(sv.voice.sip, "SIP / Asterisk", sv.voice.sip ? "Instalado" : "No instalado (opcional)")}</div>
      <div class="card"><h3>Modelos cargados en memoria</h3>${s.running_models.length ? s.running_models.map(r => `<div class="row"><b class="mono">${esc(r.name)}</b><span class="right small">${gb(r.size)}</span></div>`).join("") : '<div class="dim small">Ningún modelo cargado ahora (se cargan al recibir trabajo).</div>'}
        <h3 style="margin-top:16px">Equipo</h3><div class="small">${esc(s.hardware.machine)} · ${s.hardware.ram_gb} GB RAM · ${s.hardware.cpus} núcleos<br><span class="muted">${esc(s.hardware.advice)}</span><br>Datos: <span class="mono">${esc(s.data_dir)}</span><br>Copias: <span class="mono">${esc(s.backup_dir)}</span></div></div>
      <div class="card"><h3>Errores recientes</h3>${s.errors.length ? `<div class="feed">${s.errors.map(e => evRow(e)).join("")}</div>` : '<div class="dim small">Sin errores.</div>'}</div></div>`;
  },
  onEvent(e) {
    if (e.type !== "system.metrics") return; const m = e.data;
    const set = (id, v) => { const x = $("#" + id); if (x) x.textContent = v; }; const w = (id, v) => { const x = $("#" + id); if (x) x.style.width = v + "%"; };
    set("g-cpu", Math.round(m.cpu) + " %"); w("b-cpu", m.cpu); set("g-ram", `${m.ram_used_gb} / ${m.ram_total_gb} GB`); w("b-ram", m.ram_percent);
  } };

// ============ MODELOS IA ============
VIEWS.modelos = { title: "Modelos IA", crumb: "IA local con Ollama · sin claves ni suscripciones", live: ["model."],
  async render() {
    const m = await GET("/api/models");
    const inst = new Set(m.models.map(x => x.name)); const run = new Set(m.running.map(x => x.name));
    return `${!m.online ? `<div class="err" style="margin-bottom:14px">Ollama no está en marcha. ${m.ollama_installed ? "" : "Tampoco está instalado: ejecuta <span class='mono'>scripts/install.sh</span>."}</div>` : ""}
    <div class="grid g3"><div class="card"><h3>Motor local</h3><div class="row"><span class="dot ${m.online ? "ok" : "bad"}"></span><b>Ollama</b><span class="right small muted">${m.online ? "v" + esc(m.version) : "apagado"}</span></div>
      <div class="small dim" style="margin:8px 0">${esc(m.ollama_url)}</div>
      ${!m.online ? `<button class="btn primary" id="startol">▶ Arrancar IA</button>` : ""}
      <h3 style="margin-top:16px">Tu Mac</h3><div class="small">${m.hardware.ram_gb} GB RAM · ${esc(m.hardware.machine)}<br><span class="muted">${esc(m.hardware.advice)}</span><br>Recomendado: <b class="mono">${esc(m.hardware.recommended_model)}</b></div>
      <h3 style="margin-top:16px">Modelo compartido</h3><div class="mono">${esc(m.default)}</div><p class="small dim">Todos los agentes lo usan salvo que les asignes otro.</p></div>
    <div class="card span2"><h3>Instalados (${m.models.length})</h3>${m.models.length ? `<table><tr><th>Modelo</th><th>Tamaño</th><th>Estado</th><th></th></tr>${m.models.map(x => `<tr><td><b class="mono">${esc(x.name)}</b><div class="small dim">${esc(x.family || "")} ${esc(x.params || "")}</div></td><td>${gb(x.size)}</td>
        <td>${x.name === m.default ? '<span class="tag" style="color:var(--gold)">Compartido</span> ' : ""}${run.has(x.name) ? '<span class="tag st-ACTIVE">En memoria</span>' : '<span class="tag">En disco</span>'}</td>
        <td>${menu("⋯", [x.name !== m.default ? { icon: "⭐", label: "Usar como modelo compartido", fn: (b) => act(b, () => POST("/api/models/default", { name: x.name }), "Modelo compartido actualizado").then(() => { loadTop(); render(); }) } : null,
          run.has(x.name) ? { icon: "⏏", label: "Descargar de la memoria", fn: (b) => act(b, () => POST("/api/models/unload", { name: x.name }), "Liberado").then(render) } : { icon: "⚡", label: "Cargar en memoria", fn: (b) => act(b, () => POST("/api/models/load", { name: x.name }), "Cargado").then(render) },
          { sep: true }, { icon: "🗑", label: "Borrar del disco", danger: true, fn: async (b) => { const w = await confirmBox(`Se borrará ${esc(x.name)} del disco.`, "BORRAR"); if (w) act(b, () => DEL(`/api/models/${encodeURIComponent(x.name)}?confirm=${w}`), "Borrado").then(render); } }].filter(Boolean))}</td></tr>`).join("")}</table>` : '<div class="empty">No hay modelos descargados.</div>'}
      <h3 style="margin-top:18px">Recomendados para tu equipo</h3>${[...m.recommended, { name: m.embed_model, size_gb: 0.27, ram_gb: 1, note: "Opcional: búsqueda semántica real en Conocimiento." }].map(r => { const p = m.pulls[r.name];
        return `<div class="row" style="margin-bottom:10px"><div style="flex:1"><b class="mono">${esc(r.name)}</b> <span class="small dim">≈ ${r.size_gb} GB en disco · ${r.ram_gb} GB RAM</span><div class="small muted">${esc(r.note)}</div>
          ${p && !p.done ? `<div class="bar" style="margin-top:6px"><i id="pull-${esc(r.name).replace(/[^a-z0-9]/gi, "")}" style="width:${p.total ? p.completed / p.total * 100 : 3}%"></i></div><div class="small dim" id="pulls-${esc(r.name).replace(/[^a-z0-9]/gi, "")}">${esc(p.status)}</div>` : p && p.error ? `<div class="small p1">${esc(p.error)}</div>` : ""}</div>
          ${inst.has(r.name) ? '<span class="tag st-COMPLETED">Instalado</span>' : `<button class="btn sm primary" data-pull="${esc(r.name)}" ${!m.online ? "title='Arranca Ollama primero'" : ""}>⬇ Descargar</button>`}</div>`; }).join("")}
      <form id="pullf" class="row" style="margin-top:10px"><input name="n" placeholder="Otro modelo de ollama.com (p. ej. mistral:7b)"><button class="btn">Descargar</button></form></div></div>`;
  },
  after(el) {
    const s = $("#startol", el); if (s) s.onclick = () => act(s, () => POST("/api/ollama/start"), (r) => r.online ? "IA local en marcha" : "Arrancando…").then(() => { loadTop(); render(); });
    $$("[data-pull]", el).forEach(b => b.onclick = () => act(b, () => POST("/api/models/pull", { name: b.dataset.pull }), "Descarga iniciada").then(render));
    const f = $("#pullf", el); f.onsubmit = (e) => { e.preventDefault(); if (f.n.value.trim()) act(f.querySelector("button"), () => POST("/api/models/pull", { name: f.n.value.trim() }), "Descarga iniciada").then(render); };
  },
  onEvent(e) {
    if (e.type === "model.pull_progress") { const k = e.data.model.replace(/[^a-z0-9]/gi, ""); const b = $("#pull-" + k); if (b && e.data.total) b.style.width = (e.data.completed / e.data.total * 100) + "%"; const t = $("#pulls-" + k); if (t) t.textContent = `${e.data.status} · ${gb(e.data.completed)} / ${gb(e.data.total)}`; }
    else if (e.type.startsWith("model.")) { loadTop(); liveRefresh(); }
  } };

// ============ SEGURIDAD ============
VIEWS.seguridad = { title: "Seguridad", crumb: "Permisos, aprobaciones, auditoría y parada de emergencia", live: ["security.", "approval.", "task.approval_required"],
  async render() {
    const s = await GET("/api/security"); const st = s.settings;
    const toolNames = Object.keys(s.tools).sort();
    return `<div class="grid g3"><div class="col">
      <div class="card"><h3>Parada de emergencia</h3><p class="small muted">Detiene de verdad la ejecución de agentes, cancela los trabajos en curso (vuelven a la cola), bloquea automatizaciones y llamadas IA. No borra ni corrompe datos.</p>
        <button class="stop ${S.stop ? "on" : ""}" style="width:100%;padding:14px" onclick="$('#stopbtn').click()">${S.stop ? "▶ REANUDAR OFICINA" : "■ PARADA DE EMERGENCIA"}</button>
        <div class="row" style="margin-top:12px"><label class="check"><input type="checkbox" id="calls_en" ${st.calls_enabled === "1" ? "checked" : ""}> Llamadas IA permitidas</label><label class="check"><input type="checkbox" id="auto_en" ${st.automations_enabled === "1" ? "checked" : ""}> Automatizaciones permitidas</label></div></div>
      <div class="card"><h3>Aprobaciones pendientes (${s.approvals.length})</h3>${s.approvals.length ? s.approvals.map(t => `<div class="row" style="margin-bottom:8px"><a href="javascript:openTask('${t.id}')">${esc(t.id)}</a><span class="small">${esc(t.title)}</span><span class="tag st-APPROVAL_REQUIRED right">${esc(t.approval_action)}</span></div>`).join("") + `<button class="btn sm primary" onclick="nextApproval()">Revisar una a una</button>` : '<div class="dim small">Nada pendiente.</div>'}</div>
      <div class="card"><h3>Siempre requieren tu autorización</h3><div class="small">${toolNames.filter(k => s.tools[k].level >= 4).map(k => `<div class="row" style="margin-bottom:4px"><span class="tag ${s.tools[k].level >= 5 ? "st-FAILED" : "st-WAITING"}">${s.tools[k].level >= 5 ? "Prohibida a agentes" : "Con aprobación"}</span>${esc(s.tools[k].desc)}</div>`).join("")}</div></div>
    </div><div class="card span2">
      ${acc("sec-matrix", "Matriz de permisos por agente", `<div style="overflow-x:auto"><table class="small"><tr><th>Agente</th>${toolNames.filter(k => s.tools[k].level < 5).map(k => `<th title="${esc(s.tools[k].desc)}" style="writing-mode:vertical-rl;transform:rotate(180deg);height:130px">${esc(k)}</th>`).join("")}</tr>
        ${s.matrix.map(a => `<tr><td><a href="#agentes/${a.id}">${esc(a.name)}</a><div class="dim">${esc(depName(a.department))}</div></td>${toolNames.filter(k => s.tools[k].level < 5).map(k => `<td style="text-align:center">${a.tools.includes(k) ? (s.tools[k].level >= 4 ? "🟡" : "🟢") : "·"}</td>`).join("")}</tr>`).join("")}</table></div><p class="small dim">🟢 permitida · 🟡 permitida con tu aprobación · edita las herramientas desde la ficha del agente.</p>`, true)}
      ${acc("sec-audit", "Auditoría de seguridad", s.audit.length ? `<div class="feed">${s.audit.map(e => evRow(e)).join("")}</div>` : '<div class="dim small">Sin eventos.</div>')}
      ${acc("sec-access", "Acceso a la oficina", `<p class="small">La oficina solo escucha en este Mac (127.0.0.1) y exige una clave privada generada en la instalación (<span class="mono">data/owner.token</span>, permisos 600). Los intentos sin clave se bloquean y quedan registrados. Los agentes no pueden leer archivos arbitrarios, ejecutar comandos del sistema ni acceder a credenciales: esas herramientas no existen en su catálogo.</p>`)}
    </div></div>`;
  },
  after(el) {
    const save = (k, v) => act(null, () => PUT("/api/security/settings", { values: { [k]: v } }), "Ajuste guardado");
    $("#calls_en", el).onchange = (e) => save("calls_enabled", e.target.checked ? "1" : "0");
    $("#auto_en", el).onchange = (e) => save("automations_enabled", e.target.checked ? "1" : "0");
  } };

// ============ REGISTRO ============
VIEWS.registro = { title: "Registro", crumb: "Toda la actividad, con búsqueda y filtros",
  async render() {
    const f = S.logF || { q: "", type: "", outcome: "", page: 0 };
    const r = await GET(`/api/events?q=${encodeURIComponent(f.q)}&type=${f.type}&outcome=${f.outcome}&limit=100&offset=${f.page * 100}`);
    const types = ["agent", "approval", "automation", "backup", "call", "chat", "knowledge", "memory", "message", "model", "project", "security", "system", "task"];
    return `<div class="row" style="margin-bottom:12px"><input id="lq" placeholder="Buscar en detalles o ID de tarea…" value="${esc(f.q)}" style="max-width:320px">
      <select id="lt" style="max-width:180px"><option value="">Todos los tipos</option>${types.map(t => `<option ${t === f.type ? "selected" : ""}>${t}</option>`).join("")}</select>
      <select id="lo" style="max-width:180px"><option value="">Cualquier resultado</option>${[["blocked", "Bloqueado"], ["error", "Error"], ["ok", "Correcto"], ["warning", "Aviso"]].map(([k, v]) => `<option value="${k}" ${k === f.outcome ? "selected" : ""}>${v}</option>`).join("")}</select>
      <span class="right small dim">${r.total} eventos</span><button class="btn sm" id="lp" ${f.page ? "" : "disabled"}>‹</button><span class="small">Página ${f.page + 1}</span><button class="btn sm" id="ln" ${(f.page + 1) * 100 >= r.total ? "disabled" : ""}>›</button></div>
      <div class="card" style="padding:6px 8px"><table><tr><th>Hora</th><th>Tipo</th><th>Actor</th><th>Detalle</th><th>Resultado</th></tr>${r.items.map(e => `<tr><td class="mono small">${fmtD(e.ts)}</td><td class="small"><span class="tag">${esc(e.type)}</span></td><td class="small">${esc(who(e.actor))}${e.agent && e.agent !== e.actor ? " · " + esc(who(e.agent)) : ""}</td><td class="small">${describeEvent(e)}</td><td class="small">${esc(e.outcome || "")}</td></tr>`).join("")}</table></div>`;
  },
  after(el) {
    const f = S.logF = S.logF || { q: "", type: "", outcome: "", page: 0 };
    const q = $("#lq", el); q.oninput = () => { f.q = q.value; f.page = 0; clearTimeout(q._t); q._t = setTimeout(() => render().then(() => { const n = $("#lq"); n.focus(); n.setSelectionRange(n.value.length, n.value.length); }), 350); };
    $("#lt", el).onchange = (e) => { f.type = e.target.value; f.page = 0; render(); }; $("#lo", el).onchange = (e) => { f.outcome = e.target.value; f.page = 0; render(); };
    $("#lp", el).onclick = () => { f.page = Math.max(0, f.page - 1); render(); }; $("#ln", el).onclick = () => { f.page++; render(); };
  } };

// ============ COPIAS DE SEGURIDAD ============
VIEWS.copias = { title: "Copias de seguridad", crumb: "Base de datos, agentes, tareas, proyectos y memoria", live: ["backup."],
  async render() {
    const b = await GET("/api/backups");
    return `<div class="grid g3"><div class="card"><h3>Copia ahora</h3><p class="small muted">Se guarda en <span class="mono">${esc(b.dir)}</span>. Si conectas el disco T5, las copias van allí automáticamente.</p>
      <button class="btn primary" id="bk">💾 Crear copia</button> <button class="btn" id="ex">⬇ Exportar datos (JSON)</button>
      <p class="small dim" style="margin-top:12px">Copia automática diaria a las 23:30 (Automatizaciones). Restaurar crea antes una copia de seguridad de lo actual.</p></div>
    <div class="card span2"><h3>Historial (${b.items.length})</h3>${b.items.length ? `<table><tr><th>Copia</th><th>Fecha</th><th>Tamaño</th><th></th></tr>${b.items.map(x => `<tr><td class="mono small">${esc(x.name)}</td><td>${fmtD(x.created)}</td><td>${x.size_mb} MB</td>
      <td>${menu("⋯", [{ icon: "⏪", label: "Restaurar esta copia", danger: true, fn: async (bt) => { const w = await confirmBox(`Los datos actuales se sustituirán por la copia <b>${esc(x.name)}</b> (antes se guarda una copia de lo actual).`, "RESTAURAR"); if (w) act(bt, () => POST("/api/backups/restore", { name: x.name, confirm: w }), "Copia restaurada").then(() => { loadBoot(); render(); }); } }])}</td></tr>`).join("")}</table>` : '<div class="empty">Aún no hay copias.</div>'}</div></div>`;
  },
  after(el) {
    $("#bk", el).onclick = (e) => act(e.target, () => POST("/api/backups"), (r) => `Copia creada: ${r.name}`).then(render);
    $("#ex", el).onclick = async (e) => { const d = await act(e.target, () => GET("/api/export")); const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(d, null, 2)], { type: "application/json" })); a.download = `island_crew_office_${new Date().toISOString().slice(0, 10)}.json`; a.click(); };
  } };

// ============ AJUSTES ============
VIEWS.ajustes = { title: "Ajustes", crumb: "Voces, idiomas, integraciones y datos",
  async render() {
    const [vs, voices, sys] = await Promise.all([GET("/api/voice/status"), GET("/api/voice/voices"), GET("/api/system")]);
    const byLang = {}; voices.forEach(v => (byLang[v.lang] = byLang[v.lang] || []).push(v.name));
    return `<div class="grid g3"><div class="card"><h3>Voces de los agentes</h3>${vs.tts ? `<p class="small muted">Voces nativas de macOS (gratis, sin internet). Asígnalas en la ficha de cada agente.</p>
      <form id="vt"><div class="field"><label>Voz</label><select name="voice">${Object.keys(byLang).sort().map(l => `<optgroup label="${esc(l)}">${byLang[l].sort().map(n => `<option>${esc(n)}</option>`).join("")}</optgroup>`).join("")}</select></div>
      <div class="field"><label>Texto</label><input name="text" value="Hola, gracias por llamar a ${esc(window.BRAND ? BRAND.company_name : "Island Crew")}. ¿En qué puedo ayudarte?"></div><button class="btn primary">🔊 Probar voz</button></form>
      <p class="small dim">¿Quieres más voces? Ajustes del Sistema → Accesibilidad → Contenido leído → Voz del sistema → Gestionar voces.</p>` : '<div class="dim small">La voz de salida usa el comando «say» de macOS y no está disponible en este sistema.</div>'}</div>
    <div class="card"><h3>Idiomas</h3><p class="small">Los agentes responden en español de España (tuteo) por defecto y cambian al idioma de quien les habla. Puedes fijar otro idioma por agente (es, en, de, it).</p>
      <h3 style="margin-top:16px">Integraciones externas</h3><p class="small muted">Todas desactivadas por defecto: la oficina funciona sin internet y sin claves de pago. Ninguna está conectada.</p>
      <div class="small">${["API de pago de IA", "Correo saliente", "Redes sociales", "Proveedor SIP / número público"].sort().map(n => `<div class="row"><span class="dot"></span>${n}<span class="right dim">Desactivada</span></div>`).join("")}</div></div>
    <div class="card"><h3>Datos y versión</h3><div class="small">Versión ${esc(sys.version)}<br>Datos: <span class="mono">${esc(sys.data_dir)}</span><br>Copias: <span class="mono">${esc(sys.backup_dir)}</span></div>
      <h3 style="margin-top:16px">Organigrama</h3><p class="small muted">${Object.keys(S.deps).length} departamentos y ${Object.keys(S.agents).length} agentes. Se edita desde Agentes y Departamentos.</p></div></div>`;
  },
  after(el) { const f = $("#vt", el); if (f) f.onsubmit = (e) => { e.preventDefault(); act(f.querySelector("button"), () => POST("/api/voice/test", { text: f.text.value, voice: f.voice.value }), "Reproduciendo…"); }; } };

// Estado REAL del micrófono en el panel de la llamada (se actualiza solo cuando macOS conecta o pierde el del iPhone)
async function micChip() {
  const el = $("#micchip"); if (!el) return;
  try { const r = await GET("/api/voice/mics"); const d = r.devices.find(x => x.name === r.selected) || r.devices.find(x => x.default) || r.devices[0];
    el.innerHTML = d ? `<span class="dot ok"></span> ${esc(d.name)}` : '<span class="dot bad"></span> Sin micrófono: desbloquea el iPhone cerca del Mac o conecta uno';
  } catch (e) { el.textContent = ""; }
}
