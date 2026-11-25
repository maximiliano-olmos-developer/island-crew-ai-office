/* Centralita real (Asterisk): panel en vivo, extensiones, llamadas, devoluciones, softphones, pruebas y ajustes. */
"use strict";

const PBX_ST = { CONNECTED: ["ok", "CONECTADA"], DISCONNECTED: ["bad", "DESCONECTADA"], NOT_INSTALLED: ["bad", "NO INSTALADA"] };
const CALL_ST = { ACTIVE: "En curso", ENDED: "Finalizada", INTERRUPTED: "Interrumpida", QUEUED: "En cola" };
const CB_ST = { REQUESTED: "Solicitada", ASSIGNED: "Asignada", IN_PROGRESS: "En curso", COMPLETED: "Completada", FAILED: "Fallida" };
const OUT = { RESOLVED: "Atendida", TRANSFERRED: "Transferida", MESSAGE: "Mensaje / devolución", ABANDONED: "Colgada sin atender", FAILED: "Error técnico", HUMAN: "Pasada a una persona" };
const CC_TABS = [["agentesvoz", "Agentes de voz"], ["ajustes", "Ajustes"], ["bitacora", "Bitácora"], ["conversacion", "Conversación"], ["devoluciones", "Devoluciones"], ["equipo", "Equipo humano"], ["extensiones", "Extensiones"], ["llamadas", "Llamadas"], ["clientes", "Llamantes y pedidos"], ["panel", "Panel en vivo"], ["pruebas", "Pruebas"], ["softphones", "Softphones"]];
const AG_ST = { IDLE: "Disponible", THINKING: "Pensando", CONSULTING: "Consultando", ON_CALL: "En llamada", TRANSFERRING: "Transfiriendo", WORKING: "Trabajando", WAITING: "Esperando", OFFLINE: "Desconectado", ERROR: "Error", REVIEWING: "Revisando", COMMUNICATING: "Comunicando" };
let ccTab = "conversacion", ccPoll = null;

VIEWS.centralita = { title: "Centralita", crumb: "Centralita real con Asterisk y agentes de voz IA",
  async render(arg) {
    if (arg && /^\d+$/.test(arg)) ccTab = "extensiones";
    clearInterval(ccPoll);
    const body = await ({ panel: ccPanel, extensiones: ccExt, llamadas: ccCalls, devoluciones: ccCallbacks, bitacora: ccBitacora, conversacion: ccConversacion, clientes: ccClientes, softphones: ccSoft, pruebas: ccTests, ajustes: ccSettings, agentesvoz: ccVoiceAgents, equipo: ccStaff }[ccTab])(arg);
    // Pestañas principales como en el diseño (Conversación, Llamadas, Contactos, Historial, Panel); el resto, en «Más»
    const MAIN = [["conversacion", "💬 Conversación"], ["llamadas", "📞 Llamadas"], ["clientes", "👥 Contactos"], ["bitacora", "🕘 Historial"], ["panel", "📊 Panel"]];
    const mainKeys = MAIN.map(x => x[0]); const more = CC_TABS.filter(([k]) => !mainKeys.includes(k));
    return `<div class="tabs">${MAIN.map(([k, l]) => `<button class="${k === ccTab ? "on" : ""}" data-cctab="${k}">${l}</button>`).join("")}
      <details class="tabsmore"><summary class="${mainKeys.includes(ccTab) ? "" : "on"}">⋯ Más</summary><div>${more.map(([k, l]) => `<button class="${k === ccTab ? "on" : ""}" data-cctab="${k}">${l}</button>`).join("")}</div></details></div><div id="cc">${body}</div>`;
  },
  after(el, arg) {
    ccTabBadge(el);
    $$("[data-cctab]", el).forEach(b => b.onclick = () => { ccTab = b.dataset.cctab; render(); });
    if (ccTab === "panel") ccPoll = setInterval(() => { if (S.view === "centralita" && ccTab === "panel" && !$("#modal")) refreshPanel(); else clearInterval(ccPoll); }, 4000);
    if ((ccTab === "extensiones" || ccTab === "conversacion") && activeCall) callPanel(activeCall);
    const f = $("#ccf", el); if (f) f.onsubmit = (e) => { e.preventDefault(); S.ccQ = Object.fromEntries(new FormData(f)); render(); };
    const sf = $("#ccset", el); if (sf) sf.onsubmit = saveCcSettings;
    const mn = $("#micnow", el); if (mn) GET("/api/voice/mics").then(r => { const d = r.devices.find(x => x.name === r.selected) || r.devices.find(x => x.default) || r.devices[0];
      mn.textContent = d ? d.name + (r.selected ? "" : " (predeterminado)") : "ninguno conectado"; }).catch(() => { mn.textContent = "no disponible"; });
  },
  onEvent(e) {
    if (e.type === "call.handsfree" && e.data && e.data.call_id === activeCall) hfShow(e.data);
    if (e.type === "call.utterance" && e.data.call_id === activeCall) appendUtt(e.data);
    else if (e.type === "call.transferred" && activeCall && (ccTab === "extensiones" || ccTab === "conversacion")) callPanel(activeCall);
    else if ((e.type.startsWith("pbx.") || e.type.startsWith("call.started") || e.type.startsWith("call.ended")) && ccTab !== "panel") liveRefresh();
    if (e.type === "pbx.test" && ccTab === "pruebas") liveRefresh();
    if ((e.type === "agent.status" || e.type.startsWith("call.")) && (ccTab === "agentesvoz" || ccTab === "equipo") && !$("#modal")) liveRefresh();
    if (["pbx.started", "pbx.stopped", "pbx.restarted", "pbx.error", "pbx.building", "pbx.starting"].includes(e.type)) { toast(describeEvent(e) + (e.details ? "" : ""), e.outcome === "error" ? "bad" : ""); if (ccTab === "panel") refreshPanel(); }
  } };

// ---------- Panel en vivo ----------
async function ccPanel() {
  const hero = `<div class="hero"><img class="hero-goat" src="/static/assets/goat_desk.png" alt="Island Crew"><div><h2>Centralita Island Crew</h2>
    <p class="muted">Tu equipo de cabras IA atiende, clasifica y apunta cada llamada. Todo queda en la Bitácora y en el Excel.</p></div></div>`;
  return `${hero}<div id="ccpanel">${await panelHtml()}</div>`;
}
async function refreshPanel() { const b = $("#ccpanel"); if (b) b.innerHTML = await panelHtml(); }
async function panelHtml() {
  const s = await GET("/api/pbx/status");
  const [dot, label] = PBX_ST[s.state] || ["bad", s.state];
  const st = s.stats_24h || {};
  const ringing = s.channels.filter(c => /Ring/.test(c.state)).length;
  const onhold = s.channels.filter(c => c.app === "MusicOnHold").length;
  const queued = s.office_calls.filter(c => c.status === "QUEUED").length + s.queues.reduce((n, q) => n + q.waiting, 0);
  const active = s.office_calls.filter(c => c.status === "ACTIVE").length;
  const onCall = Object.values(S.agents).filter(a => a.status === "ON_CALL").length;
  const avail = Object.values(S.agents).filter(a => a.active && !a.paused && a.status !== "ON_CALL" && a.status !== "OFFLINE").length;
  const ctl = menu("Centralita", [
    { icon: "▶", label: "Arrancar centralita", fn: (b) => act(b, () => POST("/api/pbx/control/start"), "Centralita arrancada").then(refreshPanel) },
    { icon: "↻", label: "Recargar configuración", fn: (b) => act(b, () => POST("/api/pbx/control/reload"), "Configuración recargada").then(refreshPanel) },
    { icon: "⟲", label: "Reiniciar Asterisk", fn: (b) => act(b, () => POST("/api/pbx/control/restart"), "Asterisk reiniciado").then(refreshPanel) },
    { sep: true },
    { icon: "■", label: "Parar centralita", danger: true, fn: async (b) => { if (await confirmBox("Se cortarán las llamadas en curso y la centralita quedará DESCONECTADA. ¿Parar?")) act(b, () => POST("/api/pbx/control/stop"), "Centralita parada").then(refreshPanel); } }]);
  return `${s.state === "NOT_INSTALLED" ? `<div class="err" style="margin-bottom:14px">La centralita no está instalada en este Mac. Ejecuta en Terminal: <span class="mono">bash scripts/install_telephony.sh</span></div>` : ""}
  ${s.state === "CONNECTED" && s.error ? `<div class="err" style="margin-bottom:14px">${esc(s.error)}</div>` : ""}
  ${s.state === "DISCONNECTED" ? `<div class="err" style="margin-bottom:14px">DESCONECTADA: ${esc(s.error || "Asterisk no responde")}. Menú <b>Centralita</b> → <b>Arrancar centralita</b>.</div>` : ""}
  ${!s.voice.stt ? `<div class="note" style="margin-bottom:14px">Falta el reconocimiento de voz: las llamadas no podrán entender al llamante. Ejecuta <span class="mono">bash scripts/install_voice.sh</span>.</div>` : ""}
  <div class="grid g4" style="margin-bottom:16px">
    <div class="card"><div class="row"><span class="dot ${dot}"></span><b style="font-size:20px">${label}</b><span class="right">${ctl}</span></div>
      <div class="small muted" style="margin-top:8px">${s.asterisk_version ? esc(s.asterisk_version) : "Asterisk —"} · IP ${esc(s.vm_ip || "—")}<br>Activa ${s.uptime != null ? dur(s.uptime) : "—"} · AudioSocket ${s.audiosocket ? "✓" : "✗"} · Enlace con la oficina ${s.office_link == null ? "—" : s.office_link ? "✓" : "✗"}<br>Comprobado ${fmtT(s.checked_at)}</div></div>
    <div class="card kpi"><div class="l">Llamadas en curso</div><div class="v">${active}</div><div class="s">${s.ai_sessions} con audio IA · máx. ${s.max_ai_calls} simultáneas · ${ringing} sonando · ${onhold} en espera</div></div>
    <div class="card kpi gold"><div class="l">En cola</div><div class="v">${queued}</div><div class="s">Espera media 24 h: ${dur(st.avg_wait)}</div></div>
    <div class="card kpi"><div class="l">Agentes</div><div class="v">${onCall}</div><div class="s">en llamada · ${avail} disponibles</div></div></div>
  <div class="grid g6" style="margin-bottom:16px">${[["Llamadas 24 h", st.total || 0], ["Perdidas", st.missed || 0], ["Transferidas", st.transferred || 0], ["A una persona", st.human || 0], ["Mensajes", st.messages || 0], ["Transf. fallidas", st.failed_transfers || 0]]
    .map(([l, v]) => `<div class="card kpi"><div class="l">${l}</div><div class="v" style="font-size:24px">${v}</div></div>`).join("")}</div>
  <div class="grid g3"><div class="card"><h3>Registro SIP</h3>${s.endpoints.length ? s.endpoints.map(e => `<div class="row" style="margin-bottom:8px"><span class="dot ${e.registered ? "ok" : "bad"}"></span><b class="mono">${esc(e.username)}</b><span class="small">${esc(e.label)}</span><span class="right small muted">${e.registered ? `${e.rtt_ms ?? "?"} ms` : "No registrado"}</span></div>`).join("") : '<div class="dim small">Sin datos (centralita desconectada).</div>'}</div>
    <div class="card"><h3>Canales activos en Asterisk</h3>${s.channels.length ? `<table class="small">${s.channels.map(c => `<tr><td class="mono">${esc(c.channel)}</td><td>${esc(c.state)}</td><td>${esc(c.app)}</td><td>${dur(c.duration_s)}</td></tr>`).join("")}</table>` : '<div class="dim small">Ningún canal activo.</div>'}
      <h3 style="margin-top:14px">Llamadas atendidas por la IA</h3>${s.office_calls.length ? s.office_calls.map(c => `<div class="row small" style="margin-bottom:6px"><a href="javascript:callDetail('${c.id}')">${esc(c.id)}</a>${tag(c.status === "QUEUED" ? "WAITING" : "ACTIVE", { WAITING: "En cola", ACTIVE: "En curso" })}<span>${esc(c.caller_name || c.caller_number || "")} → ${esc(c.extension)}</span><span class="right">${dur(Date.now() / 1000 - c.started_at)}</span></div>`).join("") : '<div class="dim small">Ninguna.</div>'}</div>
    <div class="card"><h3>Colas de personas</h3>${s.queues.length ? s.queues.map(q => `<div class="small" style="margin-bottom:8px"><b>${esc(q.name)}</b> · ${q.waiting} esperando · ${q.members.length ? q.members.map(m => `${esc(m.iface)} (${esc(m.state)})`).join(", ") : "sin personas: atiende la IA"}</div>`).join("") : '<div class="dim small">Sin datos.</div>'}
      <h3 style="margin-top:14px">Alertas</h3>${s.alerts.length ? `<div class="feed">${s.alerts.map(e => evRow(e)).join("")}</div>` : '<div class="dim small">Sin alertas.</div>'}</div></div>`;
}

// ---------- Extensiones (llamadas desde la app) ----------
async function ccExt(ext) {
  const [exts, vs, cfg] = await Promise.all([GET("/api/phone/extensions"), GET("/api/voice/status"), GET("/api/pbx/accounts")]);
  const voiceReady = vs.stt && vs.mic;
  return `<div class="note" style="margin-bottom:14px">Para llamadas telefónicas reales usa un softphone (pestaña <b>Softphones</b>) y marca la extensión. Desde aquí puedes llamar también con el micrófono del Mac o por texto (misma IA, mismas transferencias).</div>
  <div class="callbox"><div class="card"><h3>Extensiones configuradas en la centralita</h3><div class="grid g4">${exts.map(x => `<div class="card" style="padding:12px;${x.extension === ext ? "border-color:var(--gold)" : ""}">
      <div class="row"><span style="font-size:18px">${x.emoji}</span><b class="mono" style="color:var(--gold)">${x.extension}</b><span class="right dot ${x.active_calls.length ? "work" : x.available ? "ok" : "bad"}"></span></div>
      <div class="small" style="margin:4px 0 8px"><b>${esc(x.name)}</b><div class="dim">${esc(x.agent_name || "—")}${x.voice ? " · voz " + esc(x.voice) : ""}${x.active_calls.length ? ` · ${x.active_calls.length} en llamada` : ""}</div>
      <div class="dim">Personas: ${cfg.accounts.filter(a => a.departments.includes(x.department)).map(a => a.username).join(", ") || "ninguna (IA)"}</div></div>
      ${menu("📞 Llamar", [{ icon: "⌨️", label: "Desde la app · texto", fn: (b) => startCall(x.extension, "TEXT", b) }, { icon: "🎙️", label: voiceReady ? "Desde la app · micrófono del Mac" : "Micrófono (instala la voz)", fn: (b) => startCall(x.extension, "VOICE", b) }], "left")}</div>`).join("")}</div></div>
    <div class="card" id="callpanel"><h3>Llamada desde la app</h3><div class="empty"><span class="ring">📞</span><br>Elige una extensión.</div></div></div>`;
}
// startCall / callPanel / appendUtt vienen de views2.js y siguen sirviendo para las llamadas desde la app
startCall = async function (ext, mode, btn) { const c = await act(btn, () => POST("/api/phone/calls", { extension: ext, mode }), "Llamada conectada"); activeCall = c.id; ccTab = (ccTab === "extensiones" ? "extensiones" : "conversacion"); await render();
  const p = $("#callpanel"); if (p) setTimeout(() => p.scrollIntoView({ behavior: "smooth", block: "start" }), 250); };

// ---------- Llamadas (historial y ficha) ----------
async function ccCalls() {
  const f = S.ccQ || {};
  const qs = new URLSearchParams({ limit: 200, q: f.q || "", status: f.status || "", mode: f.mode || "", outcome: f.outcome || "" });
  const calls = await GET("/api/phone/calls?" + qs);
  const sel = (name, opts, cur) => `<select name="${name}" style="max-width:190px"><option value="">${{ status: "Cualquier estado", mode: "Cualquier canal", outcome: "Cualquier resultado" }[name]}</option>${opts.map(([k, v]) => `<option value="${k}" ${k === cur ? "selected" : ""}>${v}</option>`).join("")}</select>`;
  return `<form id="ccf" class="row" style="margin-bottom:12px"><input name="q" value="${esc(f.q || "")}" placeholder="Buscar número, nombre, ID o texto de la conversación" style="max-width:340px">
    ${sel("status", Object.entries(CALL_ST).sort((a, b) => a[1].localeCompare(b[1])), f.status)}${sel("mode", [["SIP", "Teléfono (SIP)"], ["TEXT", "App · texto"], ["VOICE", "App · micrófono"]].sort((a, b) => a[1].localeCompare(b[1])), f.mode)}
    ${sel("outcome", Object.entries(OUT).sort((a, b) => a[1].localeCompare(b[1])), f.outcome)}<button class="btn">Filtrar</button><span class="right small dim">${calls.length} llamadas</span></form>
  <div class="card" style="padding:6px 8px">${calls.length ? `<table><tr><th>Llamada</th><th>Llamante</th><th>Destino</th><th>Inicio</th><th>Duración</th><th>Estado</th><th>Resultado</th><th>Transferencias</th></tr>
    ${calls.map(c => `<tr class="click" onclick="callDetail('${c.id}')"><td class="mono small">${esc(c.id)}<div class="dim">${c.mode === "SIP" ? "📞 SIP" : c.mode === "VOICE" ? "🎙️ app" : "⌨️ app"}</div></td>
      <td class="small">${esc(c.caller_name || c.caller)}<div class="dim mono">${esc(c.caller_number || "")}</div></td><td class="mono">${esc(c.extension)}</td><td class="small">${fmtD(c.started_at)}</td>
      <td>${dur((c.ended_at || Date.now() / 1000) - c.started_at)}</td><td>${tag(c.status === "ACTIVE" ? "ACTIVE" : c.status === "QUEUED" ? "WAITING" : c.status, { ...CALL_ST, WAITING: "En cola" })}</td>
      <td class="small">${esc(OUT[c.outcome] || "—")}</td><td class="small">${c.transfers.map(t => `${t.from}→${t.to === "0" ? "persona" : t.to}`).join(", ") || "—"}</td></tr>`).join("")}</table>` : '<div class="empty">Sin llamadas con estos filtros.</div>'}</div>`;
}

async function callDetail(id) {
  const c = await GET(`/api/phone/calls/${id}`);
  const m = c.metrics || {};
  const avg = (k) => Array.isArray(m[k]) && m[k].length ? Math.round(m[k].reduce((a, b) => a + b, 0) / m[k].length) + " ms" : "—";
  const rec = c.uuid ? `/api/phone/recordings/${c.uuid}.wav` : null;
  modal(`<h2>${esc(c.id)} ${tag(c.status === "ACTIVE" ? "ACTIVE" : c.status, CALL_ST)}<span class="sp"></span>${menu("Acciones", [
      { icon: "🔁", label: "Crear seguimiento / devolución", fn: (b) => act(b, () => POST(`/api/phone/calls/${id}/followup`), (t) => `Creada ${t.id}`).then(() => callDetail(id)) },
      c.task_id ? { icon: "✅", label: `Abrir tarea ${c.task_id}`, fn: () => openTask(c.task_id) } : null,
      c.status === "ACTIVE" && c.mode !== "SIP" ? { icon: "✖", label: "Colgar", danger: true, fn: (b) => act(b, () => POST(`/api/phone/calls/${id}/end`), "Colgada").then(() => callDetail(id)) } : null].filter(Boolean))}<button class="btn sm ghost" onclick="closeModal()">✕</button></h2>
    <div class="grid g3 small" style="margin-bottom:12px">
      <div><span class="dim">Llamante</span><br><b>${esc(c.caller_name || c.caller)}</b> <span class="mono">${esc(c.caller_number || "")}</span></div>
      <div><span class="dim">Dirección / canal</span><br>${esc({ INTERNAL: "Interna", INBOUND: "Entrante", APP: "Desde la app" }[c.direction] || c.direction)} · ${esc(c.mode)}</div>
      <div><span class="dim">Destino actual</span><br>ext ${esc(c.extension)} · ${esc(who(c.agent_id))}</div>
      <div><span class="dim">Inicio · contestada · fin</span><br>${fmtD(c.started_at)} · ${fmtT(c.answered_at)} · ${fmtT(c.ended_at)}</div>
      <div><span class="dim">Duración · espera en cola</span><br>${dur((c.ended_at || Date.now() / 1000) - c.started_at)} · ${dur(c.queue_wait_s)}</div>
      <div><span class="dim">Resultado · idioma · urgencia</span><br>${esc(OUT[c.outcome] || "—")} · ${esc(c.language || "—")} · ${esc({ low: "baja", normal: "normal", high: "alta" }[c.urgency] || "—")}</div>
      <div><span class="dim">Latencia media (voz→respuesta)</span><br>${avg("turn_ms")}</div><div><span class="dim">Reconocimiento · IA · síntesis</span><br>${avg("stt_ms")} · ${avg("llm_ms")} · ${avg("tts_ms")}</div>
      <div><span class="dim">Tarea</span><br>${c.task_id ? `<a href="javascript:openTask('${c.task_id}')">${esc(c.task_id)}</a>` : "—"}</div></div>
    ${acc("cl-sum", "Resumen", `<p>${esc(c.summary || "Se genera al terminar la llamada.")}</p>${c.context ? `<p class="small muted">Contexto entregado en transferencias: ${esc(c.context)}</p>` : ""}`, true)}
    ${acc("cl-tr", `Transcripción (${c.transcript.length})`, `<div class="transcript">${c.transcript.map(u => u.who === "system" ? `<div class="small dim">— ${esc(u.text)} (ext ${esc(u.ext)})</div>` : uttRow(u)).join("") || '<div class="dim small">Sin transcripción (o eliminada por retención).</div>'}</div>`)}
    ${acc("cl-tf", `Transferencias (${c.transfers.length})`, c.transfers.map(t => `<div class="small" style="margin-bottom:6px">${fmtT(t.ts)} · ${esc(t.from)} → ${esc(t.to === "0" ? "persona" : t.to)}${t.human ? " (persona)" : ""} · por ${esc(who(t.by))}<div class="muted">${esc(t.summary || "")}</div></div>`).join("") || '<div class="dim small">Sin transferencias.</div>')}
    ${rec ? acc("cl-rec", "Grabación", `<audio controls preload="none" style="width:100%" src="${rec}?t=${encodeURIComponent(S.token)}"></audio><p class="small dim">Solo existe si la grabación estaba activada (Ajustes). <a href="javascript:delRec('${c.uuid}','${id}')">Eliminar grabación</a></p>`) : ""}`, "wide");
}
async function delRec(uuid, id) { if (await confirmBox("¿Eliminar la grabación de esta llamada?")) { await act(null, () => DEL(`/api/phone/recordings/${uuid}.wav`), "Grabación eliminada"); callDetail(id); } }

// ---------- Devoluciones ----------
async function ccCallbacks() {
  const cbs = await GET("/api/callbacks");
  return `<div class="card" style="padding:6px 8px">${cbs.length ? `<table><tr><th>Llamante</th><th>Motivo</th><th>Departamento</th><th>Prioridad</th><th>Estado</th><th>Tarea</th><th>Creada</th></tr>${cbs.map(c => `<tr><td class="small"><b>${esc(c.caller_name || "—")}</b><div class="mono dim">${esc(c.caller_number || "")}</div></td><td class="small">${esc(c.reason.slice(0, 160))}${c.call_id ? `<div><a href="javascript:callDetail('${c.call_id}')">${esc(c.call_id)}</a></div>` : ""}</td>
    <td class="small">${esc(depName(c.department))}</td><td class="p${c.priority}">● ${PRI[c.priority]}</td>
    <td><select data-cb="${c.id}" style="max-width:150px">${Object.entries(CB_ST).sort((a, b) => a[1].localeCompare(b[1])).map(([k, v]) => `<option value="${k}" ${k === c.status ? "selected" : ""}>${v}</option>`).join("")}</select></td>
    <td>${c.task_id ? `<a href="javascript:openTask('${c.task_id}')">${esc(c.task_id)}</a>` : "—"}</td><td class="small">${ago(c.created_at)}</td></tr>`).join("")}</table>` : '<div class="empty">No hay devoluciones pendientes. Se crean solas cuando una llamada no se puede resolver o alguien deja un mensaje de voz.</div>'}</div>`;
}
document.addEventListener("change", (e) => { const s = e.target.closest("[data-cb]"); if (s) act(null, () => PUT(`/api/callbacks/${s.dataset.cb}`, { status: s.value }), "Devolución actualizada"); });



// ---------- Conversación: consola de llamada (cabra · chat · estado de la oficina) ----------
async function ccConversacion() {
  const [exts, st, vs] = await Promise.all([GET("/api/phone/extensions"), GET("/api/pbx/status"), GET("/api/voice/status")]);
  const voiceReady = vs.stt && vs.mic, stats = st.stats_24h || {};
  const queued = st.office_calls.filter(c => c.status === "QUEUED").length;
  const stop = S.boot && S.boot.emergency_stop;
  const start = `<div class="cv-start"><h3>Nueva llamada</h3><p class="muted small">Elige con quién hablar. Puedes usar el micrófono del Mac (o del iPhone) o escribir.</p>
    <div class="cv-exts">${exts.map(x => `<div class="cv-ext"><div class="row">${avatar(S.agents[x.agent_id] || { id: x.extension, name: x.name, department: x.department })}<b>${esc(x.name)}</b><span class="right dot ${x.active_calls.length ? "work" : x.available ? "ok" : "bad"}"></span></div>
      <div class="small dim" style="margin:3px 0 8px">Ext. ${esc(x.extension)} · ${esc(x.agent_name || "—")}</div>
      ${menu("📞 Llamar", [{ icon: "🎙️", label: voiceReady ? "Hablar con el micrófono" : "Micrófono (instala la voz)", fn: (b) => startCall(x.extension, "VOICE", b) }, { icon: "⌨️", label: "Escribir", fn: (b) => startCall(x.extension, "TEXT", b) }], "left")}</div>`).join("")}</div></div>`;
  const side = `<aside class="cv-side">
    <div class="card"><h3>Estado de la oficina</h3><div class="row"><span class="dot ${stop ? "bad" : st.state === "CONNECTED" ? "ok" : "warn"}"></span><b style="font-size:20px">${stop ? "Detenida" : st.state === "CONNECTED" ? "Operativa" : "Centralita parada"}</b></div>
      <div class="small muted" style="margin-top:6px">${queued} llamadas en cola · ${st.office_calls.filter(c => c.status === "ACTIVE").length} en curso</div></div>
    <div class="card"><h3>Departamentos</h3>${exts.map(x => `<div class="row small" style="margin-bottom:7px"><span>${x.emoji}</span><span>${esc(x.name)}</span><span class="right dot ${x.active_calls.length ? "work" : x.available ? "ok" : "bad"}"></span><span class="dim">${x.active_calls.length ? x.active_calls.length + " en llamada" : x.available ? "En línea" : "No disponible"}</span></div>`).join("")}</div>
    <div class="card"><h3>Resumen de hoy</h3><div class="ring-wrap"><div class="ring-pct" style="--p:${stats.total ? Math.round(100 * (stats.total - (stats.missed || 0)) / stats.total) : 100}">${stats.total ? Math.round(100 * (stats.total - (stats.missed || 0)) / stats.total) : 100}%</div><div class="small dim">atendidas</div></div><div class="small" style="margin-top:8px"><div class="row" style="margin-bottom:5px">Llamadas atendidas <b class="right">${stats.total || 0}</b></div><div class="row" style="margin-bottom:5px">Perdidas <b class="right">${stats.missed || 0}</b></div><div class="row">Transferidas <b class="right">${stats.transferred || 0}</b></div></div></div></aside>`;
  return `<div class="cv"><div class="cv-hero"><img src="/static/assets/hero_goat.jpg" alt="Island Crew"><div class="cv-name" id="cv-name"></div></div>
    <div class="cv-main"><div class="card" id="callpanel">${activeCall ? '<div class="empty">Cargando la llamada…</div>' : start}</div></div>${side}</div>
    <div class="cv-actions"><button onclick="activeCall=null;render()"><span class="i">📞</span>Nueva llamada</button>
      <button onclick="cvAction('transfer')"><span class="i">⇄</span>Transferir llamada</button>
      <button onclick="cvAction('transfer')"><span class="i">📨</span>Enviar a departamento</button>
      <button class="ai" onclick="cvResume(this)"><span class="i">🤖</span>Activar agentes IA</button></div>
    <div class="brandfoot"><img src="/static/assets/footer_brand.jpg" alt="Island Crew · Tu isla. Tu flujo de trabajo. Tu crew."></div>`;
}
setInterval(() => { document.querySelectorAll("[data-t0]").forEach(el => { const s = Math.max(0, Math.floor(Date.now() / 1000 - Number(el.dataset.t0)));
  el.textContent = [Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60].map(n => String(n).padStart(2, "0")).join(":"); }); }, 1000);

// ---------- Bitácora diaria, llamantes y pedidos (CRM + Excel) ----------
const LEAD_ST = { PENDIENTE: "Pendiente", CONTACTADO: "Contactado", PROPUESTA: "Propuesta enviada", GANADO: "Ganado", PERDIDO: "Perdido" };
let bitDay = new Date().toISOString().slice(0, 10);
function crmButtons() {
  return `<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px"><button class="btn" onclick="act(null,()=>POST('/api/crm/excel/open',{}),'Excel abierto')">Abrir Excel</button>
    <a class="btn" href="/api/crm/excel?t=${encodeURIComponent(S.token)}">Descargar Excel</a><span class="small dim" style="align-self:center">El Excel se actualiza solo al terminar cada llamada.</span></div>`;
}
async function ccBitacora() {
  const rows = await GET("/api/crm/bitacora?day=" + encodeURIComponent(bitDay));
  return `${crmButtons()}<div class="card" style="padding:8px 10px;margin-bottom:10px"><label class="small">Día <input type="date" id="bitday" value="${bitDay}"></label> <span class="small dim">${rows.length} llamadas</span></div>
    <div class="card" style="padding:6px 8px">${rows.length ? `<table><tr><th>Hora</th><th>Número / cliente</th><th>Agente</th><th>Resultado</th><th>Qué quiere</th><th>Siguiente paso</th><th>Duración</th></tr>${rows.map(r => `<tr><td class="small">${esc((r.when || "").slice(11))}</td>
    <td class="small"><b>${esc(r.cname || r.caller_name || "—")}</b>${r.business ? " · " + esc(r.business) : ""}<br>${esc(r.caller_number || "app")}${r.whatsapp ? " · WA " + esc(r.whatsapp) : ""}${r.calls > 1 ? " · " + r.calls + " llamadas" : ""}</td>
    <td class="small">${esc(r.agent_id || "")} (ext ${esc(r.extension)})</td><td class="small">${esc(OUT[r.outcome] || r.outcome || "")}${r.hot ? " 🔥" : ""}</td>
    <td class="small">${esc(r.request || r.summary || "")}${r.service ? "<br><i>" + esc(r.service) + "</i>" : ""}</td><td class="small">${esc(r.next_step || "")}</td><td class="small">${r.dur_s}s</td></tr>`).join("")}</table>` : '<div class="empty">No hay llamadas ese día. Cada llamada queda aquí con su resumen.</div>'}</div>`;
}
document.addEventListener("change", (e) => { if (e.target && e.target.id === "bitday") { bitDay = e.target.value || bitDay; render(); } });
async function ccClientes() {
  const [leads, cts] = await Promise.all([GET("/api/crm/leads"), GET("/api/crm/contacts")]);
  return `${crmButtons()}${acc("crm-leads", `Pedidos (${leads.length})`, leads.length ? `<table><tr><th>Fecha</th><th>Cliente</th><th>WhatsApp</th><th>Servicio</th><th>Qué pide</th><th>Estado</th></tr>${leads.map(l => `<tr><td class="small">${fmtT(l.ts)}</td>
    <td class="small"><b>${esc(l.name || "—")}</b>${l.business ? " · " + esc(l.business) : ""}<br>${esc(l.phone || "")}</td><td class="small">${esc(l.whatsapp || "")}</td><td class="small">${esc(l.service || "")}${l.hot ? " 🔥" : ""}</td>
    <td class="small">${esc(l.request || "")}<br><i>${esc(l.next_step || "")}</i></td><td><select data-lead="${l.id}">${Object.entries(LEAD_ST).map(([k, v]) => `<option value="${k}" ${k === l.status ? "selected" : ""}>${v}</option>`).join("")}</select></td></tr>`).join("")}</table>` : '<div class="empty">Aún no hay pedidos.</div>')}
    ${acc("crm-cts", `Llamantes (${cts.length})`, cts.length ? `<table><tr><th>Teléfono</th><th>Nombre</th><th>Negocio</th><th>WhatsApp</th><th>Llamadas</th><th>Última</th><th>Estado</th></tr>${cts.map(k => `<tr><td class="small">${esc(k.phone)}</td><td class="small">${esc(k.name || "—")}</td>
    <td class="small">${esc(k.business || "")}</td><td class="small">${esc(k.whatsapp || "")}</td><td class="small">${k.calls}</td><td class="small">${ago(k.last_call)}</td><td class="small">${esc(k.status)}</td></tr>`).join("")}</table>` : '<div class="empty">Aún no hay llamantes registrados.</div>')}`;
}
document.addEventListener("change", (e) => { const s = e.target.closest("[data-lead]"); if (s) act(null, () => PUT(`/api/crm/leads/${s.dataset.lead}`, { status: s.value }), "Pedido actualizado"); });

// ---------- Softphones ----------
async function ccSoft() {
  const d = await GET("/api/pbx/accounts"); const st = await GET("/api/pbx/status");
  const reg = Object.fromEntries((st.endpoints || []).map(e => [e.username, e]));
  return `<div class="grid g3"><div class="card span2"><h3>Cuentas SIP <span class="sp"></span>${menu("Cuentas", [{ icon: "➕", label: "Añadir cuenta", fn: () => accountForm() }])}</h3>
    <table><tr><th>Extensión</th><th>Nombre</th><th>Contraseña</th><th>Atiende en</th><th>Estado</th><th></th></tr>${d.accounts.map(a => `<tr><td class="mono"><b>${esc(a.username)}</b>${a.is_owner ? ' <span class="tag" style="color:var(--gold)">Propietario</span>' : ""}</td><td>${esc(a.label)}</td>
      <td class="mono small"><span class="pw" data-pw="${esc(a.password)}">••••••••</span> <a href="javascript:void 0" onclick="const s=this.previousElementSibling;s.textContent=s.textContent.startsWith('•')?s.dataset.pw:'••••••••'">ver</a></td>
      <td class="small">${a.departments.map(x => esc(S.deps[x] ? S.deps[x].name : x)).join(", ") || "—"}</td>
      <td>${reg[a.username] && reg[a.username].registered ? '<span class="tag st-COMPLETED">Registrado</span>' : '<span class="tag">Sin registrar</span>'}</td>
      <td>${menu("⋯", [{ icon: "✏️", label: "Editar", fn: () => accountForm(a) }, { icon: "🔑", label: "Nueva contraseña", fn: (b) => act(b, () => POST(`/api/pbx/accounts/${a.username}/password`), "Contraseña cambiada").then(render) },
        { icon: "🗑", label: "Borrar", danger: true, fn: async (b) => { const w = await confirmBox(`Se borrará la cuenta ${a.username}.`, "BORRAR"); if (w) act(b, () => DEL(`/api/pbx/accounts/${a.username}?confirm=${w}`), "Cuenta borrada").then(render); } }])}</td></tr>`).join("")}</table></div>
    <div class="card"><h3>Configurar un softphone (gratis)</h3><ol class="small" style="padding-left:18px">
      <li>Instala <b>Telephone</b> (App Store, gratis) o Linphone. El Mac mini no tiene micrófono: conecta unos AirPods o un micro y elígelo en los ajustes de audio del softphone.</li><li>Cuenta → <b>Usuario</b>: ${esc(d.accounts[0] ? d.accounts[0].username : "1001")} · <b>Contraseña</b>: la de la tabla · <b>Dominio</b>: <span class="mono">${esc(d.server || "(arranca la centralita)")}</span> · <b>Transporte</b>: UDP.</li>
      <li>Cuando ponga «Disponible», marca <b>100</b> y habla con Maya.</li><li>Para probar entre dos teléfonos, configura la 1002 en un segundo softphone (p. ej. Zoiper gratuito) y llama de una a otra.</li></ol>
      <p class="small dim">Servidor: ${esc(d.server || "—")}:${d.port} · Solo accesible desde este Mac (red interna de la VM). Teléfonos de la red Wi-Fi: ver docs/TELEFONIA.md.</p></div></div>`;
}
function accountForm(a) {
  a = a || { username: "", label: "", departments: [], is_owner: false };
  const m = modal(`<form id="acf"><h2>${a.username ? "Cuenta " + esc(a.username) : "Nueva cuenta SIP"}</h2>
    <div class="grid g2"><div class="field"><label>Extensión (1000-1099)</label><input name="username" value="${esc(a.username)}" ${a.username ? "readonly" : ""} required pattern="10\\d\\d"></div>
    <div class="field"><label>Nombre</label><input name="label" value="${esc(a.label)}" required></div></div>
    <label>Departamentos que atiende esta persona (cola humana; si no contesta, sigue la IA)</label><div class="grid g3" style="margin-bottom:12px">${Object.values(S.deps).sort((x, y) => x.name.localeCompare(y.name)).map(d => `<label class="check"><input type="checkbox" name="dep" value="${d.code}" ${a.departments.includes(d.code) ? "checked" : ""}>${esc(d.name)} (${d.extension})</label>`).join("")}</div>
    <label class="check" style="margin-bottom:14px"><input type="checkbox" name="owner" ${a.is_owner ? "checked" : ""}> Es el teléfono del propietario (recibe «hablar con una persona» y el buzón)</label>
    <div class="row"><span class="right"></span><button type="button" class="btn" onclick="closeModal()">Cancelar</button><button class="btn primary">Guardar</button></div></form>`);
  const f = $("#acf", m);
  f.onsubmit = async (e) => { e.preventDefault(); await act(f.querySelector("button.primary"), () => POST("/api/pbx/accounts", { username: f.username.value.trim(), label: f.label.value.trim(), departments: $$("[name=dep]:checked", f).map(x => x.value), is_owner: f.owner.checked }), "Cuenta guardada"); closeModal(); render(); };
}

// ---------- Pruebas ----------
async function ccTests() {
  const r = await GET("/api/pbx/tests"); const RC = { PASS: "COMPLETED", FAIL: "FAILED", "NOT TESTED": "CANCELLED", BLOCKED: "WAITING" };
  const c = r.concurrency;
  return `<div class="row" style="margin-bottom:12px"><span class="small muted">Las pruebas C–G hacen llamadas reales dentro de Asterisk: un llamante de prueba habla por la línea y se graba lo que oye.</span><span class="right"></span>
    ${r.running ? `<span class="tag st-IN_PROGRESS">Ejecutando prueba ${esc(r.current || "")}…</span>` : menu("Pruebas", [{ icon: "▶", label: "Ejecutar todas (A–I)", fn: (b) => act(b, () => POST("/api/pbx/tests", {}), "Pruebas en marcha (unos 4 min)").then(render) },
      ...r.tests.map(t => ({ icon: "•", label: `Solo ${t.id} · ${t.name}`, fn: (b) => act(b, () => POST("/api/pbx/tests", { only: [t.id] }), `Prueba ${t.id} en marcha`).then(render) }))])}</div>
  <div class="card" style="padding:6px 8px"><table><tr><th>Prueba</th><th>Resultado</th><th>Evidencia</th><th>Fecha</th></tr>${r.tests.map(t => `<tr><td><b>${t.id}</b> · ${esc(t.name)}</td><td>${tag(RC[t.result] || "CANCELLED", { [RC[t.result] || "CANCELLED"]: t.result })}</td>
    <td class="small">${esc(t.detail)}${t.call ? ` · <a href="javascript:callDetail('${t.call}')">ver llamada</a>` : ""}</td><td class="small">${t.at ? fmtD(t.at) : "—"}</td></tr>`).join("")}</table></div>
  ${c ? `<div class="card" style="margin-top:16px"><h3>Concurrencia medida</h3><p class="small">${c.simultaneous} llamadas a la vez (límite configurado ${c.max_ai_calls}): ${c.answered} atendidas · latencia por turno ${esc(JSON.stringify(c.turn_ms))} ms · espera en cola ${esc(JSON.stringify(c.queue_wait_s))} s.</p></div>` : ""}`;
}

// ---------- Ajustes de llamadas ----------
async function ccSettings() {
  const s = (await GET("/api/security")).settings;
  const num = (k, l, h) => `<div class="field"><label>${l}</label><input name="${k}" value="${esc(s[k])}" inputmode="numeric"><div class="small dim">${h || ""}</div></div>`;
  const chk = (k, l) => `<label class="check" style="margin-bottom:10px"><input type="checkbox" name="${k}" ${s[k] === "1" ? "checked" : ""}> ${l}</label>`;
  return `<form id="ccset"><div class="grid g3"><div class="card"><h3>Capacidad</h3>${num("max_ai_calls", "Llamadas IA simultáneas", "En un Mac mini M4 de 16 GB empieza con 2 y súbelo solo si la prueba F lo confirma.")}${num("call_max_minutes", "Duración máxima de llamada (min)")}${chk("pbx_autostart", "Arrancar la centralita al abrir la oficina")}</div>
    <div class="card"><h3>Grabación y privacidad</h3>${chk("recording_enabled", "Grabar las llamadas (desactivado por defecto)")}${chk("recording_disclosure", "Avisar al llamante de que se graba")}${num("recording_retention_days", "Conservar grabaciones (días)")}${num("transcript_retention_days", "Conservar transcripciones (días, 0 = no guardar archivo)")}
      <p class="small dim">Antes de grabar o transcribir llamadas de clientes, revisa la normativa aplicable (en España, RGPD y LOPDGDD: informar y tener base legal). Los accesos y borrados de grabaciones quedan auditados.</p></div>
    <div class="card"><h3>Atención humana</h3><div class="field"><label>Horario de las colas de personas</label><input name="human_hours" value="${esc(s.human_hours)}"><div class="small dim">Formato «1-5 09:00-18:00» (días 1=lunes … 7=domingo). Fuera de horario atiende la IA.</div></div>
      <p class="small dim">La IA siempre se presenta como asistente de inteligencia artificial. Pulsar 0 durante la llamada pasa con el propietario; si no contesta, buzón de voz → tarea y devolución.</p></div>
    <div class="card"><h3>Micrófono de la oficina <span class="sp"></span>${menu("Micrófono", [{ icon: "🎚", label: "Elegir y probar micrófono", fn: () => micPicker() }])}</h3>
      <p class="small">En uso: <b id="micnow">comprobando…</b></p><p class="small dim">Es el que se usa en las llamadas desde la app (botón «🎙️ Hablar»). Las llamadas por softphone usan el micrófono que elijas en el propio softphone.</p></div></div>
    <div class="row" style="margin-top:12px"><span class="right"></span><button class="btn primary">Guardar ajustes de llamadas</button></div></form>`;
}
async function saveCcSettings(e) {
  e.preventDefault(); const f = e.target; const values = {};
  ["max_ai_calls", "call_max_minutes", "recording_retention_days", "transcript_retention_days", "human_hours"].forEach(k => values[k] = f[k].value.trim());
  ["recording_enabled", "recording_disclosure", "pbx_autostart"].forEach(k => values[k] = f[k].checked ? "1" : "0");
  await act(f.querySelector("button.primary"), () => PUT("/api/security/settings", { values }), "Ajustes guardados");
}


// ---------- Agentes de voz (registro de transferencias) ----------
async function ccVoiceAgents() {
  const r = await GET("/api/voicecenter/registry");
  const voices = r.installed_voices || [];
  const rows = r.ai.slice().sort((a, b) => a.extension.localeCompare(b.extension));
  return `<div class="note" style="margin-bottom:14px">Cada agente atiende su extensión con su propio rol al teléfono, su voz y su velocidad, y puede transferir a otros agentes, consultarles sin transferir o pasar la llamada a una persona del <b>Equipo humano</b>. Solo llamadas entrantes: ningún agente puede llamar hacia fuera.
    Voces en español instaladas en este Mac: <b>${voices.length ? voices.map(esc).join(", ") : "ninguna"}</b>${voices.length < 4 ? ` — con tan pocas voces, varios agentes comparten voz y se distinguen por la velocidad. Para que cada uno suene distinto descarga más voces gratis en <b>Ajustes del Sistema → Accesibilidad → Contenido leído → Voz del sistema → Gestionar voces → Español</b> (Jorge, Juan, Diego, Marisol, Francisca, Angélica…).` : ""}</div>
  <div class="card" style="padding:6px 8px"><table><tr><th>Ext.</th><th>Agente</th><th>Departamento</th><th>Voz real</th><th>Estado</th><th>Transfiere a</th><th></th></tr>${rows.map(a => `<tr>
    <td class="mono"><b style="color:var(--gold)">${esc(a.extension)}</b></td>
    <td><b>${esc(a.agent_name)}</b><div class="small dim">${esc(a.position)}${a.agent_code ? " · " + esc(a.agent_code) : ""}</div></td>
    <td class="small">${esc(a.department)}</td>
    <td class="small">${a.voice_effective ? esc(a.voice_effective) : '<span class="dim">—</span>'}${a.voice_rate ? ` · ${a.voice_rate} p/min` : ""}<div class="dim">${esc(a.voice || "")}</div></td>
    <td><span class="dot ${a.available ? (a.status === "ON_CALL" || a.status === "CONSULTING" || a.status === "THINKING" ? "work" : "ok") : "bad"}"></span> <span class="small">${a.available ? esc(AG_ST[a.status] || a.status) : "No disponible"}</span></td>
    <td class="small">${a.transfer_targets.length ? a.transfer_targets.map(c => esc(S.deps[c] ? S.deps[c].name : c)).sort().join(", ") : '<span class="dim">Cualquiera</span>'}</td>
    <td>${menu("⋯", [{ icon: "✏️", label: "Editar rol, voz y transferencias", fn: () => go("agentes/" + a.agent_id) },
      { icon: "🔊", label: "Escuchar su voz", fn: (b) => act(b, () => POST("/api/voice/test", { text: `Hola, soy ${a.agent_name}, ${a.position.toLowerCase()} de Island Crew. ¿En qué puedo ayudarte?`, voice: a.voice_rate ? `${a.voice}@${a.voice_rate}` : a.voice }), "Reproduciendo en el Mac") }])}</td></tr>`).join("")}</table></div>`;
}

// ---------- Equipo humano (destinos reales de transferencia) ----------
async function ccStaff() {
  const [list, acc] = await Promise.all([GET("/api/staff"), GET("/api/pbx/accounts")]);
  return `<div class="grid g3"><div class="card span2"><h3>Personas a las que la IA puede pasar llamadas <span class="sp"></span>${menu("Equipo", [{ icon: "➕", label: "Añadir persona", fn: () => staffForm(null, acc.accounts) }])}</h3>
    ${list.length ? `<table><tr><th>Nombre</th><th>Puesto</th><th>Departamento</th><th>Teléfono</th><th>Disponibilidad real</th><th></th></tr>${list.map(h => `<tr>
      <td><b>${esc(h.name)}</b></td><td class="small">${esc(h.role || "—")}</td><td class="small">${esc(h.department && S.deps[h.department] ? S.deps[h.department].name : "—")}</td>
      <td class="mono small">${esc(h.extension || "—")}</td>
      <td><span class="dot ${h.available ? "ok" : "bad"}"></span> <span class="small">${h.available ? "Disponible ahora" : esc(h.why || "No disponible")}</span></td>
      <td>${menu("⋯", [{ icon: "✏️", label: "Editar", fn: () => staffForm(h, acc.accounts) },
        { icon: h.enabled ? "⏸" : "▶", label: h.enabled ? "Desactivar" : "Activar", fn: (b) => act(b, () => PUT(`/api/staff/${h.id}`, { name: h.name, role: h.role || "", department: h.department, sip_username: h.extension, enabled: !h.enabled, hours: h.hours || "" }), "Guardado").then(render) },
        { sep: true }, { icon: "🗑", label: "Quitar", danger: true, fn: async (b) => { if (await confirmBox(`${esc(h.name)} dejará de recibir llamadas transferidas por la IA.`)) act(b, () => DEL(`/api/staff/${h.id}`), "Quitado").then(render); } }])}</td></tr>`).join("")}</table>`
      : '<div class="dim small">Nadie todavía.</div>'}</div>
    <div class="card"><h3>Cómo funciona</h3><ol class="small" style="padding-left:18px">
      <li>Cada persona necesita un softphone con su cuenta SIP (pestaña <b>Softphones</b>).</li>
      <li>Cuando quien llama pide hablar con alguien, el agente comprueba de verdad si su teléfono está conectado y dentro de su horario.</li>
      <li>Si está disponible, suena su teléfono con un resumen de la llamada. Si no contesta en 25 s, la llamada vuelve al agente IA, que ofrece una devolución.</li>
      <li>Nunca se inventan personas ni números: solo se usan las de esta lista.</li></ol></div></div>`;
}
function staffForm(h, accounts) {
  h = h || { name: "", role: "", department: "", extension: "", enabled: true, hours: "" };
  const m = modal(`<form id="stf"><h2>${h.id ? "Editar " + esc(h.name) : "Añadir persona"}<span class="sp"></span><button type="button" class="btn sm gold" data-ai="staff:*">✨ Rellenar todo con IA</button></h2>
    <div class="grid g2"><div class="field"><label>Nombre</label><input name="name" value="${esc(h.name)}" required>${aiField("staff", "name")}</div>
    <div class="field"><label>Puesto</label><input name="role" value="${esc(h.role || "")}">${aiField("staff", "role")}</div></div>
    <div class="grid g3"><div class="field"><label>Departamento</label><select name="department"><option value="">—</option>${Object.values(S.deps).sort((x, y) => x.name.localeCompare(y.name)).map(d => `<option value="${d.code}" ${d.code === h.department ? "selected" : ""}>${esc(d.name)}</option>`).join("")}</select></div>
    <div class="field"><label>Su teléfono (cuenta SIP)</label><select name="sip_username"><option value="">—</option>${accounts.slice().sort((x, y) => x.username.localeCompare(y.username)).map(a => `<option value="${a.username}" ${a.username === h.extension ? "selected" : ""}>${esc(a.username)} · ${esc(a.label)}</option>`).join("")}</select></div>
    <div class="field"><label>Horario (vacío = el general)</label><input name="hours" value="${esc(h.hours || "")}" placeholder="1-5 09:00-18:00"></div></div>
    <label class="check" style="margin-bottom:14px"><input type="checkbox" name="enabled" ${h.enabled ? "checked" : ""}> Activa (la IA puede pasarle llamadas)</label>
    <div class="row"><span class="right"></span><button type="button" class="btn" onclick="closeModal()">Cancelar</button><button class="btn primary">Guardar</button></div></form>`);
  const f = $("#stf", m);
  f.onsubmit = async (e) => { e.preventDefault();
    const body = { name: f.name.value.trim(), role: f.role.value.trim(), department: f.department.value || null, sip_username: f.sip_username.value || null, hours: f.hours.value.trim(), enabled: f.enabled.checked };
    await act(f.querySelector("button.primary"), () => h.id ? PUT(`/api/staff/${h.id}`, body) : POST("/api/staff", body), "Guardado"); closeModal(); render(); };
}


// ---------- Elegir y probar el micrófono (llamadas desde la app) ----------
async function micPicker() {
  const r = await GET("/api/voice/mics");
  const devs = r.devices.slice().sort((a, b) => a.name.localeCompare(b.name));
  const m = modal(`<h2>🎚 Micrófono de la oficina</h2>
    ${devs.length ? `<div class="small dim" style="margin-bottom:10px">Micrófonos que macOS ofrece ahora mismo a la oficina. Si acabas de conectar unos AirPods o un micro, pulsa «Actualizar lista».</div>
    <label class="check" style="margin-bottom:8px"><input type="radio" name="mic" value="" ${!r.selected ? "checked" : ""}> Predeterminado del sistema${devs.find(d => d.default) ? ` (${esc(devs.find(d => d.default).name)})` : " (no hay ninguno: elige uno de la lista)"}</label>
    ${devs.map(d => `<label class="check" style="margin-bottom:8px"><input type="radio" name="mic" value="${esc(d.name)}" ${r.selected === d.name ? "checked" : ""}> ${esc(d.name)} <span class="small dim">· ${d.channels} canal${d.channels > 1 ? "es" : ""}</span></label>`).join("")}`
      : `<div class="err">macOS no ofrece ningún micrófono a la oficina.<br>1) Conecta unos AirPods, auriculares con micro o un micro USB.<br>2) Elígelo en Ajustes del Sistema → Sonido → Entrada.<br>3) Permite el micrófono en Ajustes del Sistema → Privacidad y seguridad → Micrófono (Terminal / Python / Island Crew AI Office).<br>4) Pulsa «Actualizar lista».</div>`}
    <div class="card" style="margin:12px 0;padding:12px"><div class="row"><b>Prueba real</b><span class="sp right"></span></div>
      <div class="small dim">Pulsa «Probar» y habla 3 segundos. Verás el nivel que llega de verdad.</div>
      <div style="height:12px;border-radius:6px;background:var(--line);margin-top:10px;overflow:hidden"><div id="miclvl" style="height:100%;width:0;background:var(--green,#2ecc71);transition:width .3s"></div></div>
      <div class="small" id="micres" style="margin-top:6px"></div></div>
    <div class="row"><button class="btn" id="micref">↻ Actualizar lista</button><span class="right"></span><button class="btn" id="mictest">🎙️ Probar (3 s)</button><button class="btn primary" id="micsave">Usar este micrófono</button></div>`);
  const chosen = () => { const x = $("input[name=mic]:checked", m); return x ? x.value : ""; };
  $("#micref", m).onclick = () => micPicker();
  $("#micsave", m).onclick = async (e) => { await act(e.target, () => PUT("/api/voice/mic", { name: chosen() }), "Micrófono guardado"); closeModal(); if (S.view === "centralita") render(); };
  $("#mictest", m).onclick = async (e) => {
    await act(null, () => PUT("/api/voice/mic", { name: chosen() }));
    e.target.textContent = "🔴 Habla ahora…"; $("#micres", m).textContent = "";
    try { const t = await act(e.target, () => POST("/api/voice/mic-test"));
      $("#miclvl", m).style.width = Math.min(100, Math.round(t.peak / 30)) + "%";
      $("#micres", m).innerHTML = t.voice_detected ? `✅ <b>${esc(t.device)}</b> te oye bien (nivel ${t.peak}).` : t.silent ? `❌ <b>${esc(t.device)}</b> no recibe sonido (nivel ${t.peak}). Revisa el permiso de micrófono o elige otro.` : `⚠️ <b>${esc(t.device)}</b> te oye muy bajo (nivel ${t.peak}, hace falta 400). Acércate o elige otro.`;
    } catch (er) { $("#micres", m).textContent = "❌ " + er.message; } finally { e.target.textContent = "🎙️ Probar (3 s)"; } };
}

// Acciones de la barra inferior (las dos de transferir abren el menú real de la llamada en curso)
function cvAction(kind) {
  const box = $("#callpanel"); const btn = box && [...box.querySelectorAll("button")].find(b => /Transferir/.test(b.textContent));
  if (!btn) return toast("Primero inicia o abre una llamada en curso", "warn");
  btn.click();
}
async function cvResume(b) {
  if (!S.stop) return toast("Los agentes IA ya están activos", "ok");
  const r = await act(b, () => POST("/api/security/emergency", { on: false }), "Agentes IA activados"); S.stop = r.emergency_stop; pills();
}
// Insignia con las llamadas en curso/en cola en la pestaña «Llamadas»
async function ccTabBadge(el) {
  try { const st = await GET("/api/pbx/status"); const n = st.office_calls.filter(c => c.status === "ACTIVE" || c.status === "QUEUED").length;
    const b = $('[data-cctab="llamadas"]', el); if (b && n) b.insertAdjacentHTML("beforeend", `<span class="tabbadge">${n}</span>`); } catch (e) { /* sin datos */ }
}
