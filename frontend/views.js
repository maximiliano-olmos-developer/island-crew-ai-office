/* Vistas: Sede, Oficina virtual, CEO, Orquestador, Agentes, Departamentos, Tareas, Proyectos. */
"use strict";

function describeEvent(e) {
  let d = e.details; try { if (d && d[0] === "{") d = JSON.parse(d); } catch (x) { /* texto */ }
  const t = e.task_id ? `<a href="javascript:openTask('${esc(e.task_id)}')">${esc(e.task_id)}</a>` : "";
  const map = {
    "task.created": () => `${esc(who(e.actor))} crea ${t}${d && d.title ? ": " + esc(d.title) : ""}`,
    "task.completed": () => `${t} completada y verificada`, "task.failed": () => `${t} ha fallado · ${esc(typeof d === "string" ? d : "")}`,
    "task.in_progress": () => `${esc(who(e.agent))} trabaja en ${t}`, "task.waiting": () => `${t} espera a otro departamento`,
    "task.review": () => `${t} en revisión`, "task.approval_required": () => `${t} necesita tu aprobación`,
    "task.pending": () => `${t} en cola${typeof d === "string" && d ? " · " + esc(d) : ""}`, "task.cancelled": () => `${t} cancelada`,
    "task.assigned": () => `${t} asignada`, "task.blocked": () => `${t} bloqueada`,
    "message.sent": () => `${esc(who(e.actor))} → ${esc(who(d && d.to))}: ${esc(MT[d && d.type] || "")} ${t}`,
    "chat.message": () => `Mensaje de ${esc(who(e.actor))} en el chat`,
    "call.started": () => `Llamada ${esc(d && d.call)} a la ext. ${esc(d && d.ext)}`, "call.transferred": () => `Llamada transferida ${esc(d && d.from)} → ${esc(d && d.to)}`,
    "call.ended": () => `Llamada ${esc(d && d.call)} finalizada (${dur(d && d.duration_s)})`,
    "security.denied": () => `Acceso no autorizado bloqueado: ${esc(typeof d === "string" ? d : "")}`, "security.blocked": () => `Acción bloqueada: ${esc(typeof d === "string" ? d : JSON.stringify(d))}`,
    "security.emergency_stop": () => `⛔ Parada de emergencia · ${esc(d)}`, "security.resumed": () => "Oficina reanudada",
    "memory.stored": () => `Memoria guardada (${esc(d && d.scope)})`, "knowledge.indexed": () => `Documento indexado: ${esc(d && d.title)}`,
    "backup.created": () => "Copia de seguridad creada", "automation.run": () => `Automatización ${esc(d && d.id)}: ${esc(d && d.result)}`,
    "pbx.starting": () => "Arrancando la centralita…", "pbx.building": () => "Construyendo Asterisk (solo la primera vez, unos minutos)…",
    "pbx.started": () => `Centralita arrancada${d && d.ip ? " en " + esc(d.ip) : ""}`, "pbx.stopped": () => "Centralita parada", "pbx.restarted": () => "Asterisk reiniciado",
    "pbx.error": () => `Centralita: ${esc(d)}`, "pbx.test": () => `Prueba ${esc(d && d.test)}: ${esc(d && d.result)} · ${esc(d && d.detail)}`,
    "pbx.route": () => `Enrutado ext ${esc(d && d.ext)} → ${esc(d && d.route)}`, "pbx.reloaded": () => "Configuración de la centralita recargada",
    "call.queued": () => `Llamada ${esc(d && d.call)} en cola (todas las líneas IA ocupadas)`, "call.voicemail": () => `Mensaje de voz de ${esc(d && d.from)} → ${t}`,
    "call.fallback": () => `Llamada ${esc(d && d.call)}: respuesta de contingencia (IA no disponible)`, "callback.requested": () => `Devolución de llamada solicitada ${t}`,
    "call.transfer_failed": () => `Transferencia fallida a ${esc(d && d.to)}`, "call.barge_in": () => "El llamante interrumpió al agente",
    "company.seeded": () => `Organigrama creado: ${esc(d && d.agents)} agentes`, "system.started": () => `Oficina arrancada · ${esc(d)}`, "system.alert": () => `⚠️ ${esc(d)}`, "agent.error": () => `${esc(who(e.agent))}: ${esc(d)}`,
  };
  return (map[e.type] || (() => `${esc(e.type)} ${t} ${typeof d === "string" ? esc(d) : ""}`))();
}
const evIcon = (ty) => ({ task: "✅", message: "✉️", call: "📞", security: "🛡️", agent: "🤖", memory: "🧠", knowledge: "📚", backup: "💾", automation: "⏱️", system: "🛰️", model: "🧩", chat: "💬", project: "📁", approval: "✍️" }[ty.split(".")[0]] || "•");
const evRow = (e, isNew) => `<div class="ev ${isNew ? "new" : ""}"><span class="t">${fmtT(e.ts)}</span><span>${evIcon(e.type)}</span><span>${describeEvent(e)}</span></div>`;

// ============ SEDE ============
VIEWS.sede = { title: "Sede", crumb: "Estado real de la empresa", live: ["task.", "call.", "security.", "system.alert", "agent.error"],
  async render() {
    const d = await GET("/api/dashboard"); S.dash = d;
    const t = d.tasks, m = d.metrics, ag = d.agents;
    const inprog = (t.IN_PROGRESS || 0) + (t.REVIEW || 0);
    const pend = (t.PENDING || 0) + (t.ASSIGNED || 0) + (t.INBOX || 0);
    const workingN = ["THINKING", "WORKING", "REVIEWING", "COMMUNICATING", "ON_CALL"].reduce((s, k) => s + (ag[k] || 0), 0);
    const llmMsg = !d.llm.online ? `<div class="note">La IA local (Ollama) está apagada: las tareas esperan en cola. <a href="#modelos">Ir a Modelos IA</a> para arrancarla.</div>`
      : !d.llm.installed ? `<div class="note">Ollama funciona pero falta el modelo <b>${esc(d.llm.model)}</b>. <a href="#modelos">Descárgalo en Modelos IA</a>.</div>` : "";
    return `${llmMsg}
    <div class="grid g6" style="margin:${llmMsg ? "14px" : 0} 0 16px">
      <div class="card kpi"><div class="l">Agentes activos</div><div class="v">${d.agents_active}</div><div class="s">${workingN} trabajando ahora · ${d.agents_total} en plantilla</div></div>
      <div class="card kpi"><div class="l">Tareas en curso</div><div class="v">${inprog}</div><div class="s">${pend} en cola · ${t.WAITING || 0} esperando</div></div>
      <div class="card kpi green"><div class="l">Completadas</div><div class="v">${t.COMPLETED || 0}</div><div class="s">Verificadas con entregable</div></div>
      <div class="card kpi red"><div class="l">Fallidas / bloqueadas</div><div class="v">${(t.FAILED || 0) + (t.BLOCKED || 0)}</div><div class="s"><a href="#tareas/FAILED,BLOCKED">Revisar</a></div></div>
      <div class="card kpi gold"><div class="l">Tu aprobación</div><div class="v">${d.approvals}</div><div class="s"><a href="#tareas/APPROVAL_REQUIRED">Abrir cola</a></div></div>
      <div class="card kpi"><div class="l">Llamadas</div><div class="v">${d.calls_active}</div><div class="s">${d.calls_today} en 24 h</div></div>
    </div>
    <div class="grid g3">
      <div class="card span2"><h3>Actividad reciente <span class="sp"></span><span class="pill"><span class="dot ${S.wsOk ? "ok" : "bad"}"></span>en directo</span></h3>
        <div class="feed" id="feed">${d.recent.length ? d.recent.map(e => evRow(e)).join("") : '<div class="empty">Aún no hay actividad. Da tu primera instrucción en el chat o crea una tarea.</div>'}</div></div>
      <div class="col">
        <div class="card"><h3>Dar una instrucción a la empresa</h3>
          <form id="quickorder"><textarea name="text" placeholder="Ej.: Investiga los restaurantes de Lanzarote y prepara una campaña para captar 50 clientes." style="min-height:90px"></textarea>
          <div class="row" style="margin-top:8px"><span class="small dim">La CEO y el orquestador lo reparten</span><button class="btn primary right">Enviar</button></div></form></div>
        <div class="card"><h3>Salud del sistema</h3>
          <div class="col small">
            <div class="row"><span class="dot ${d.llm.online && d.llm.installed ? "ok" : "bad"}"></span>IA local<span class="right muted">${esc(d.llm.model)}${d.llm.running.length ? " · cargado" : ""}</span></div>
            <div class="row"><span class="dot ok"></span>Base de datos<span class="right muted">${m.db_size_mb} MB</span></div>
            <div class="row"><span class="dot ${S.wsOk ? "ok" : "bad"}"></span>Tiempo real</div>
            <div>CPU ${Math.round(m.cpu)} %<div class="bar"><i style="width:${m.cpu}%"></i></div></div>
            <div>RAM ${m.ram_used_gb} / ${m.ram_total_gb} GB<div class="bar"><i style="width:${m.ram_percent}%"></i></div></div>
            <div>Disco libre ${m.disk_free_gb} GB<div class="bar"><i style="width:${m.disk_percent}%"></i></div></div>
          </div></div>
        <div class="card"><h3>Alertas</h3>${d.alerts.length ? `<div class="feed">${d.alerts.map(e => evRow(e)).join("")}</div>` : '<div class="dim small">Sin alertas.</div>'}</div>
      </div>
    </div>`;
  },
  after(el) {
    const f = $("#quickorder", el);
    f.onsubmit = async (e) => { e.preventDefault(); const text = f.text.value.trim(); if (!text) return toast("Escribe una instrucción", "warn");
      const r = await act(f.querySelector("button"), () => POST("/api/chat/company", { text: "@CEO " + text }), (r) => `Recibido: ${r.task_id}`); f.text.value = ""; };
  },
  onEvent(e) {
    if (["agent.status", "system.metrics", "task.progress"].includes(e.type)) return;
    const feed = $("#feed"); if (feed) { feed.insertAdjacentHTML("afterbegin", evRow(e, true)); while (feed.children.length > 60) feed.lastChild.remove(); }
    if (["task.completed", "task.failed", "task.created", "call.started", "call.ended", "task.approval_required"].includes(e.type)) liveRefresh();
  } };

// ============ OFICINA VIRTUAL ============
VIEWS.oficina = { title: "Oficina virtual", crumb: "Cada sala refleja el estado real de sus agentes",
  async render() {
    const deps = await GET("/api/departments"); const ags = await GET("/api/agents");
    ags.forEach(a => S.agents[a.id] = a);
    return `<div class="office">${deps.map(d => {
      const list = ags.filter(a => a.department === d.code);
      const busy = list.some(a => working(a.status));
      return `<div class="room ${busy ? "busy" : ""} ${d.paused ? "paused" : ""}" data-dep="${d.code}">
        <div class="hd"><div class="em">${d.emoji}</div><div><b>${esc(d.name)}</b><div class="small dim">Jefe: ${esc(d.manager || "—")}</div></div><span class="ext">EXT ${esc(d.extension)}</span></div>
        <div class="desks">${list.map(a => `<span class="desk" title="${esc(a.position)} · ${esc(AS[a.status] || a.status)} · ${esc(a.activity || "")}" data-agent="${a.id}">${avatar(a)}<span class="dot ${dotFor(a.status)}" data-dot="${a.id}"></span>${esc(a.name)}</span>`).join("")}</div>
        <div class="act" id="act-${d.code}">${esc(list.filter(a => working(a.status)).map(a => `${a.name}: ${a.activity}`)[0] || (d.paused ? "Departamento en pausa" : ""))}</div>
        <div class="row small dim" style="margin-top:8px"><span>${d.stats.open || 0} abiertas</span><span>· ${d.stats.completed || 0} completadas</span>${d.stats.failed ? `<span class="p1">· ${d.stats.failed} fallidas</span>` : ""}</div>
      </div>`; }).join("")}</div>`;
  },
  after(el) {
    $$(".room", el).forEach(r => r.onclick = (e) => { const ag = e.target.closest("[data-agent]"); if (ag) return go("agentes/" + ag.dataset.agent); go("departamentos/" + r.dataset.dep); });
  },
  onEvent(e) {
    if (e.type === "agent.status" && S.agents[e.agent]) {
      const a = S.agents[e.agent]; const dot = $(`[data-dot="${e.agent}"]`); if (dot) dot.className = `dot ${dotFor(a.status)}`;
      const box = $(`#act-${a.department}`); if (box) box.textContent = working(a.status) ? `${a.name}: ${a.activity}` : "";
      const room = box && box.closest(".room"); if (room) room.classList.toggle("busy", Object.values(S.agents).some(x => x.department === a.department && working(x.status)));
    } else if (["task.completed", "task.failed", "department.paused", "department.resumed"].includes(e.type)) liveRefresh();
  }, live: [] };

// ============ CEO ============
VIEWS.ceo = { title: "CEO", crumb: "Aurora · dirección general", live: ["task.completed"],
  async render() {
    const reports = await GET("/api/tasks?agent=ceo&status=COMPLETED&limit=20");
    const proposals = await GET("/api/proposals");
    const pend = proposals.filter(p => p.status === "PROPOSED");
    return `<div class="grid g3"><div class="card span2" style="padding:0"><div id="ceochat" style="padding:16px"></div></div>
      <div class="col">
        <div class="card"><h3>Informes <span class="sp"></span>${menu("Generar", [
          { icon: "🌅", label: "Briefing matutino ahora", fn: (b) => act(b, () => POST("/api/automations/morning_briefing/run"), "Briefing en preparación") },
          { icon: "📅", label: "Informe diario ahora", fn: (b) => act(b, () => POST("/api/automations/daily_report/run"), "Informe en preparación") },
          { icon: "🗓️", label: "Informe semanal ahora", fn: (b) => act(b, () => POST("/api/automations/weekly_report/run"), "Informe en preparación") }])}</h3>
          ${reports.length ? `<table>${reports.map(r => `<tr class="click" onclick="openTask('${r.id}')"><td><b>${esc(r.title)}</b><div class="small dim">${esc(r.id)} · ${ago(r.updated_at)}</div></td></tr>`).join("")}</table>` : '<div class="dim small">Sin informes todavía.</div>'}</div>
        <div class="card"><h3>Propuestas de mejora</h3>${pend.length ? pend.map(p => `<div class="row" style="margin-bottom:6px"><a href="#automatizaciones">${esc(p.title)}</a></div>`).join("") : '<div class="dim small">Ninguna pendiente.</div>'}</div>
      </div></div>`;
  },
  after() { chatPanel($("#ceochat"), "ceo", "Escribe a la CEO: objetivos, preguntas sobre la empresa o proyectos…"); },
  onEvent(e) { chatOnEvent(e); } };

// ============ ORQUESTADOR ============
VIEWS.orquestador = { title: "Orquestador", crumb: "Planificación, delegación y dependencias", live: ["task.", "message."],
  async render() {
    const roots = await GET("/api/tasks?limit=40&q=");
    const rootList = roots.filter(t => t.kind === "ROOT" || t.kind === "REPORT");
    const msgs = await GET("/api/messages?limit=40");
    const sec = await GET("/api/security");
    const s = sec.settings;
    const trees = await Promise.all(rootList.slice(0, 12).map(r => GET(`/api/tasks/${r.id}`)));
    return `<div class="grid g3"><div class="card span2"><h3>Proyectos orquestados</h3>
      ${trees.length ? trees.map(t => acc("orq-" + t.id, `${tag(t.status)} <b>${esc(t.title)}</b> <span class="dim small">${esc(t.id)} · ${ago(t.updated_at)}</span>`,
        `<div class="small muted" style="white-space:pre-wrap">${esc(t.summary || "")}</div><div class="tree">${t.children.map(c => `<div class="row" style="margin:6px 0">${tag(c.status)}<a href="javascript:openTask('${c.id}')">${esc(c.id)}</a> ${esc(depName(c.department))} → ${esc(c.title)} <span class="dim small">${esc(who(c.agent_id))}</span>${JSON.parse(c.depends_on || "[]").length ? `<span class="small dim">· depende de ${JSON.parse(c.depends_on).join(", ")}</span>` : ""}</div>`).join("") || '<span class="dim small">Sin subtareas (respuesta directa).</span>'}</div>
        <div class="row" style="margin-top:8px"><button class="btn sm" onclick="openTask('${t.id}')">Abrir</button></div>`, trees[0] === t)).join("") : '<div class="empty">Aún no hay peticiones orquestadas. Escribe a la CEO o crea una tarea sin departamento.</div>'}</div>
      <div class="col"><div class="card"><h3>Límites anti-caos</h3>
        <form id="limits">${[["max_workers", "Trabajos IA en paralelo"], ["max_delegation_depth", "Profundidad máx. de delegación"], ["max_tasks_per_root", "Tareas máx. por proyecto"], ["max_retries", "Reintentos por tarea"], ["max_messages_per_task", "Mensajes máx. por tarea"], ["llm_timeout_s", "Tiempo máx. por llamada IA (s)"]]
          .map(([k, l]) => `<div class="field"><label>${l}</label><input name="${k}" value="${esc(s[k])}" inputmode="numeric"></div>`).join("")}
        <button class="btn primary">Guardar límites</button></form></div>
        <div class="card"><h3>Bus de mensajes</h3><div class="feed">${msgs.map(m => `<div class="ev"><span class="t">${fmtT(m.ts)}</span><span>✉️</span><span><b>${esc(who(m.sender))}</b> → <b>${esc(who(m.recipient))}</b> <span class="tag">${esc(MT[m.type] || m.type)}</span> ${m.task_id ? `<a href="javascript:openTask('${m.task_id}')">${esc(m.task_id)}</a>` : ""}<div class="small muted">${esc((m.subject || m.content).slice(0, 140))}</div></span></div>`).join("") || '<div class="dim small">Sin mensajes.</div>'}</div></div></div></div>`;
  },
  after(el) {
    const f = $("#limits", el); f.onsubmit = async (e) => { e.preventDefault(); const values = {}; $$("input", f).forEach(i => values[i.name] = i.value.trim());
      await act(f.querySelector("button"), () => PUT("/api/security/settings", { values }), "Límites guardados"); };
  } };

// ============ AGENTES ============
VIEWS.agentes = { title: "Agentes", crumb: "Plantilla de empleados IA", live: ["agent.created", "agent.deleted", "agent.config", "task.completed", "task.failed"],
  async render(arg) {
    if (arg) return agentWorkspace(arg);
    const ags = await GET("/api/agents"); ags.forEach(a => S.agents[a.id] = a);
    const q = (S.agentFilter || ""); const dep = S.agentDep || "";
    const list = ags.filter(a => (!dep || a.department === dep) && (!q || (a.name + a.position + a.role).toLowerCase().includes(q.toLowerCase())));
    return `<div class="row" style="margin-bottom:14px"><input id="aq" placeholder="Buscar por nombre, puesto o función…" style="max-width:320px" value="${esc(q)}">
      <select id="ad" style="max-width:240px"><option value="">Todos los departamentos</option>${Object.values(S.deps).sort((a, b) => a.name.localeCompare(b.name)).map(d => `<option value="${d.code}" ${d.code === dep ? "selected" : ""}>${esc(d.name)}</option>`).join("")}</select>
      <span class="right"></span>${menu("Gestionar", [{ icon: "➕", label: "Crear agente", fn: () => agentForm() }])}</div>
      <div class="card" style="padding:6px 8px"><table><tr><th>Agente</th><th>Departamento</th><th>Estado</th><th>Actividad</th><th>Modelo</th><th>Cola</th></tr>
      ${list.map(a => `<tr class="click" onclick="go('agentes/${a.id}')"><td><div class="row">${avatar(a)}<div><b>${esc(a.name)}</b>${a.is_manager ? ' <span class="tag" style="color:var(--gold)">Jefe</span>' : ""}<div class="small dim">${esc(a.position)}</div></div></div></td>
        <td>${esc(depName(a.department))}</td><td>${a.paused ? '<span class="tag st-OFFLINE">En pausa</span>' : !a.active ? '<span class="tag st-OFFLINE">Desactivado</span>' : tag(a.status, AS)}</td>
        <td class="small muted">${esc(a.activity || "")}</td><td class="mono">${esc(a.model_effective)}</td><td>${a.queue}</td></tr>`).join("")}</table></div>`;
  },
  after(el, arg) {
    if (arg) return agentAfter(el, arg);
    const q = $("#aq", el), d = $("#ad", el);
    q.oninput = () => { S.agentFilter = q.value; clearTimeout(q._t); q._t = setTimeout(() => { render().then(() => { const n = $("#aq"); n.focus(); n.setSelectionRange(n.value.length, n.value.length); }); }, 300); };
    d.onchange = () => { S.agentDep = d.value; render(); };
  } };

async function agentWorkspace(id) {
  const a = await GET(`/api/agents/${encodeURIComponent(id)}`); S.agents[id] = a;
  $("#title").textContent = a.name; $("#crumb").textContent = `${a.position} · ${depName(a.department)}`;
  const st = a.stats || {};
  const items = [
    { icon: "💬", label: "Chatear", fn: () => go("chat/agent:" + id) },
    { icon: "📞", label: "Llamar a su extensión", fn: () => { const ext = S.deps[a.department].extension; go("centralita/" + ext); } },
    { icon: "✅", label: "Asignar tarea", fn: () => taskForm({ agent_id: id, department: a.department }) },
    { sep: true },
    a.paused ? { icon: "▶", label: "Reanudar", fn: (b) => act(b, () => POST(`/api/agents/${id}/resume`), "Reanudado").then(render) }
      : { icon: "⏸", label: "Pausar", fn: (b) => act(b, () => POST(`/api/agents/${id}/pause`), "En pausa").then(render) },
    { icon: "⏹", label: "Detener trabajo en curso", fn: (b) => act(b, () => POST(`/api/agents/${id}/stop`), "Detenido").then(render) },
    a.active ? { icon: "⭘", label: "Desactivar", fn: (b) => act(b, () => POST(`/api/agents/${id}/deactivate`), "Desactivado").then(render) }
      : { icon: "⏻", label: "Activar", fn: (b) => act(b, () => POST(`/api/agents/${id}/activate`), "Activado").then(render) },
    { sep: true },
    { icon: "✏️", label: "Editar configuración", fn: () => agentForm(a) },
    { icon: "🧬", label: "Clonar", fn: (b) => act(b, () => POST(`/api/agents/${id}/clone`), "Clonado").then(n => go("agentes/" + n.id)) },
    { icon: "🗑", label: "Borrar", danger: true, fn: async () => { const w = await confirmBox(`Se borrará a ${esc(a.name)} y se cancelarán sus tareas abiertas.`, "BORRAR"); if (w) act(null, () => DEL(`/api/agents/${id}?confirm=${encodeURIComponent(w)}`), "Agente borrado").then(() => go("agentes")); } },
  ];
  return `<div class="grid g3"><div class="card"><div class="row">${avatar(a, true)}<div><h2 style="margin:0">${esc(a.name)}</h2><div class="muted">${esc(a.position)}</div></div></div>
      <div class="row" style="margin:12px 0">${a.paused ? '<span class="tag st-OFFLINE">En pausa</span>' : tag(a.status, AS)}<span class="small muted">${esc(a.activity || "")}</span></div>
      <div class="row">${menu("Acciones", items, "left")}<button class="btn sm" onclick="go('agentes')">← Plantilla</button></div>
      <table style="margin-top:14px" class="small">
        <tr><td class="dim">Departamento</td><td>${esc(depName(a.department))}</td></tr><tr><td class="dim">Responde a</td><td>${esc(who(a.manager_id))}</td></tr>
        <tr><td class="dim">Modelo</td><td class="mono">${esc(a.model_effective)}</td></tr><tr><td class="dim">Voz</td><td>${esc(a.voice || "Predeterminada")}</td></tr>
        <tr><td class="dim">Idioma</td><td>${esc(a.language)}</td></tr><tr><td class="dim">Autonomía</td><td>Nivel ${a.autonomy}</td></tr>
        <tr><td class="dim">Concurrencia</td><td>${a.max_concurrent} · delegación ${a.max_depth} · ${a.timeout_s} s</td></tr>
        <tr><td class="dim">Versión config.</td><td>v${a.config_version}</td></tr>
        <tr><td class="dim">Rendimiento</td><td>${st.completed || 0} completadas · ${st.failed || 0} fallidas · media ${dur(st.avg_s)}</td></tr></table></div>
    <div class="card span2">
      ${acc("ag-role", "Función e instrucciones", `<p>${esc(a.role)}</p><p class="muted">Personalidad: ${esc(a.personality || "—")} · Estilo: ${esc(a.style || "—")}</p>${a.instructions ? md(a.instructions) : '<div class="dim small">Sin instrucciones adicionales.</div>'}`, true)}
      ${acc("ag-tasks", `Tareas (${a.tasks.length})`, a.tasks.length ? `<table>${a.tasks.map(t => `<tr class="click" onclick="openTask('${t.id}')"><td>${tag(t.status)}</td><td><b>${esc(t.title)}</b><div class="small dim">${esc(t.id)} · ${ago(t.updated_at)}</div></td></tr>`).join("")}</table>` : '<div class="dim small">Sin tareas.</div>')}
      ${acc("ag-tools", "Herramientas y permisos", `<div class="row">${a.tools.map(t => `<span class="tag">${esc(t)}${S.boot.tools[t] && S.boot.tools[t].level >= 4 ? " · aprobación" : ""}</span>`).join("")}</div><p class="small muted">Memoria accesible: ${esc(a.memory_access.join(", "))}</p><p class="small muted">Restringido: ${esc((a.permissions.restricted || []).join(", "))}</p>`)}
      ${acc("ag-msgs", `Mensajes (${a.messages.length})`, a.messages.length ? a.messages.map(m => `<div class="small" style="margin-bottom:6px"><b>${esc(who(m.sender))}</b> → <b>${esc(who(m.recipient))}</b> <span class="tag">${esc(MT[m.type] || m.type)}</span> <span class="dim">${fmtD(m.ts)}</span><div class="muted">${esc(m.content.slice(0, 240))}</div></div>`).join("") : '<div class="dim small">Sin mensajes.</div>')}
      ${acc("ag-mem", `Memoria (${a.memories.length})`, a.memories.length ? a.memories.map(m => `<div class="small" style="margin-bottom:6px">• ${esc(m.content)} <span class="dim">${ago(m.updated_at)}</span></div>`).join("") : '<div class="dim small">Sin memorias propias.</div>')}
      ${acc("ag-log", "Registro de actividad", a.events.length ? `<div class="feed">${a.events.map(e => evRow(e)).join("")}</div>` : '<div class="dim small">Sin eventos.</div>')}
    </div></div>`;
}
function agentAfter() { /* acciones mediante menús */ }

function agentForm(a) {
  const isEdit = !!a; a = a || { name: "", department: "SALES", position: "", role: "", instructions: "", personality: "", style: "", language: "es", model: "", temperature: 0.4, voice: "", tools: ["buscar_conocimiento", "crear_tarea", "guardar_memoria", "pedir_ayuda_departamento", "redactar_entregable"], memory_access: ["company", "department", "agent", "project"], autonomy: 2, max_concurrent: 1, max_depth: 2, timeout_s: 240, voice_rate: 0, call_prompt: "", transfer_targets: [] };
  a.transfer_targets = a.transfer_targets || [];
  const tools = Object.entries(S.boot.tools).sort((x, y) => x[0].localeCompare(y[0]));
  const m = modal(`<form id="af"><h2>${isEdit ? "Editar " + esc(a.name) : "Crear agente"}<span class="sp"></span><button type="button" class="btn sm gold" data-ai="agent:*">✨ Rellenar todo con IA</button></h2>
    <div class="grid g2"><div class="field"><label>Nombre</label><input name="name" value="${esc(a.name)}" required>${aiField("agent", "name")}</div>
    <div class="field"><label>Departamento</label><select name="department">${Object.values(S.deps).sort((x, y) => x.name.localeCompare(y.name)).map(d => `<option value="${d.code}" ${d.code === a.department ? "selected" : ""}>${esc(d.name)}</option>`).join("")}</select></div></div>
    <div class="field"><label>Puesto</label><input name="position" value="${esc(a.position)}" required>${aiField("agent", "position")}</div>
    <div class="field"><label>Función</label><textarea name="role" required>${esc(a.role)}</textarea>${aiField("agent", "role", 1)}</div>
    <div class="field"><label>Instrucciones específicas</label><textarea name="instructions">${esc(a.instructions || "")}</textarea>${aiField("agent", "instructions", 1)}</div>
    <div class="grid g2"><div class="field"><label>Personalidad</label><input name="personality" value="${esc(a.personality || "")}">${aiField("agent", "personality")}</div>
    <div class="field"><label>Estilo de comunicación</label><input name="style" value="${esc(a.style || "")}">${aiField("agent", "style")}</div></div>
    <div class="grid g4"><div class="field"><label>Idioma</label><select name="language">${["de", "en", "es", "it"].map(l => `<option ${l === a.language ? "selected" : ""}>${l}</option>`).join("")}</select></div>
    <div class="field"><label>Modelo (vacío = compartido)</label><input name="model" value="${esc(a.model || "")}" placeholder="${esc(S.llm ? S.llm.model : "")}"></div>
    <div class="field"><label>Temperatura</label><input name="temperature" value="${a.temperature}"></div>
    <div class="field"><label>Voces (macOS, por orden de preferencia)</label><input name="voice" value="${esc(a.voice || "")}" placeholder="Jorge,Juan,Mónica"></div></div>
    <details class="acc" data-key="af-call"><summary><b>📞 Llamadas: rol al teléfono, velocidad de voz y transferencias</b></summary>
    <div class="grid g4" style="margin-top:10px"><div class="field"><label>Velocidad de voz (palabras/min, 0 = normal)</label><input name="voice_rate" value="${a.voice_rate || 0}"></div></div>
    <div class="field"><label>Rol al teléfono (prompt de llamada)</label><textarea name="call_prompt" rows="4">${esc(a.call_prompt || "")}</textarea>${aiField("agent", "call_prompt", 1)}</div>
    <label>Puede transferir a (vacío = a cualquiera)</label><div class="grid g3" style="margin-bottom:12px">${Object.values(S.deps).sort((x, y) => x.name.localeCompare(y.name)).map(d => `<label class="check"><input type="checkbox" name="tt" value="${d.code}" ${a.transfer_targets.includes(d.code) ? "checked" : ""}>${esc(d.name)} (${d.extension})</label>`).join("")}</div></details>
    <div class="grid g4"><div class="field"><label>Autonomía (1-5)</label><input name="autonomy" value="${a.autonomy}"></div><div class="field"><label>Tareas simultáneas</label><input name="max_concurrent" value="${a.max_concurrent}"></div>
    <div class="field"><label>Delegación máx.</label><input name="max_depth" value="${a.max_depth}"></div><div class="field"><label>Tiempo máx. (s)</label><input name="timeout_s" value="${a.timeout_s}"></div></div>
    <label>Herramientas</label><div class="grid g3" style="margin-bottom:12px">${tools.map(([k, t]) => `<label class="check" title="${esc(t.desc)}"><input type="checkbox" name="tool" value="${k}" ${a.tools.includes(k) ? "checked" : ""} ${t.level >= 5 ? "disabled" : ""}>${esc(k)}${t.level >= 5 ? ' <span class="dim small">(solo propietario)</span>' : t.level >= 4 ? ' <span class="small" style="color:var(--amber)">(con aprobación)</span>' : ""}</label>`).join("")}</div>
    <label>Acceso a memoria</label><div class="row" style="margin-bottom:14px">${["agent", "client", "company", "department", "project", "task"].map(s => `<label class="check"><input type="checkbox" name="mem" value="${s}" ${a.memory_access.includes(s) ? "checked" : ""}>${s}</label>`).join("")}</div>
    <div class="row"><span class="right"></span><button type="button" class="btn" onclick="closeModal()">Cancelar</button><button class="btn primary">${isEdit ? "Guardar (nueva versión)" : "Crear agente"}</button></div></form>`, "wide");
  const f = $("#af", m);
  f.onsubmit = async (e) => {
    e.preventDefault();
    const body = { name: f.name.value.trim(), department: f.department.value, position: f.position.value.trim(), role: f.role.value.trim(), instructions: f.instructions.value,
      personality: f.personality.value, style: f.style.value, language: f.language.value, model: f.model.value.trim() || null, temperature: parseFloat(f.temperature.value) || 0.4,
      voice: f.voice.value.trim(), tools: $$("[name=tool]:checked", f).map(x => x.value), memory_access: $$("[name=mem]:checked", f).map(x => x.value),
      autonomy: +f.autonomy.value || 2, max_concurrent: +f.max_concurrent.value || 1, max_depth: +f.max_depth.value || 0, timeout_s: +f.timeout_s.value || 240, manager_id: a.manager_id || null,
      voice_rate: Math.max(0, Math.min(320, +f.voice_rate.value || 0)), call_prompt: f.call_prompt.value, transfer_targets: $$("[name=tt]:checked", f).map(x => x.value) };
    if (body.role.length < 5) return toast("Describe la función (mínimo 5 caracteres)", "warn");
    const r = await act(f.querySelector("button.primary"), () => isEdit ? PUT(`/api/agents/${a.id}`, body) : POST("/api/agents", body), isEdit ? "Configuración guardada" : "Agente creado");
    S.agents[r.id] = r; closeModal(); go("agentes/" + r.id);
  };
}

// ============ DEPARTAMENTOS ============
VIEWS.departamentos = { title: "Departamentos", crumb: "Unidades funcionales de la empresa", live: ["task.completed", "task.failed", "task.created", "department."],
  async render(code) {
    if (code) return deptDetail(code);
    const deps = await GET("/api/departments");
    return `<div class="grid g3">${deps.sort((a, b) => a.name.localeCompare(b.name)).map(d => `<div class="card click" style="cursor:pointer" onclick="go('departamentos/${d.code}')">
      <div class="row"><span style="font-size:22px">${d.emoji}</span><div><b>${esc(d.name)}</b><div class="small dim">${esc(d.description)}</div></div><span class="right mono" style="color:var(--gold)">${esc(d.extension)}</span></div>
      <div class="row small" style="margin-top:12px"><span class="tag">${d.agents} agentes</span><span class="tag st-IN_PROGRESS">${d.working} trabajando</span><span class="tag">${d.stats.open || 0} abiertas</span><span class="tag st-COMPLETED">${d.stats.completed || 0} hechas</span>${d.paused ? '<span class="tag st-WAITING">En pausa</span>' : ""}</div>
      <div class="small muted" style="margin-top:8px">${esc(d.activity[0] || "")}</div></div>`).join("")}</div>`;
  } };

async function deptDetail(code) {
  const d = await GET(`/api/departments/${code}`);
  $("#title").textContent = `${d.emoji} ${d.name}`; $("#crumb").textContent = `Extensión ${d.extension} · ${d.description}`;
  return `<div class="row" style="margin-bottom:14px"><button class="btn sm" onclick="go('departamentos')">← Departamentos</button><span class="right"></span>
    ${menu("Acciones", [
      { icon: "✅", label: "Asignar tarea al departamento", fn: () => taskForm({ department: code }) },
      { icon: "💬", label: "Escribir al departamento", fn: () => go("chat/dept:" + code) },
      { icon: "📞", label: `Llamar a la extensión ${d.extension}`, fn: () => go("centralita/" + d.extension) },
      { icon: "👑", label: "Cambiar jefe de departamento", fn: () => managerForm(d) },
      { sep: true },
      d.paused ? { icon: "▶", label: "Reanudar departamento", fn: (b) => act(b, () => POST(`/api/departments/${code}/resume`), "Reanudado").then(render) }
        : { icon: "⏸", label: "Pausar departamento", fn: (b) => act(b, () => POST(`/api/departments/${code}/pause`), "En pausa").then(render) }])}</div>
    <div class="grid g3"><div class="card"><h3>Equipo</h3>${d.agents.map(a => `<div class="row click" style="cursor:pointer;margin-bottom:8px" onclick="go('agentes/${a.id}')">${avatar(a)}<div><b>${esc(a.name)}</b>${a.id === d.manager_id ? ' <span class="tag" style="color:var(--gold)">Jefe</span>' : ""}<div class="small dim">${esc(a.position)}</div></div><span class="right">${tag(a.status, AS)}</span></div>`).join("")}</div>
    <div class="card span2">
      ${acc("dp-tasks", `Tareas (${d.tasks.length})`, d.tasks.length ? `<table>${d.tasks.map(t => `<tr class="click" onclick="openTask('${t.id}')"><td>${tag(t.status)}</td><td><b>${esc(t.title)}</b><div class="small dim">${esc(t.id)} · ${esc(who(t.agent_id))} · ${ago(t.updated_at)}</div></td></tr>`).join("")}</table>` : '<div class="dim small">Sin tareas.</div>', true)}
      ${acc("dp-inbox", `Bandeja de mensajes (${d.inbox.length})`, d.inbox.length ? d.inbox.map(m => `<div class="small" style="margin-bottom:8px"><b>${esc(who(m.sender))}</b> → <b>${esc(who(m.recipient))}</b> <span class="tag">${esc(MT[m.type] || m.type)}</span> ${m.task_id ? `<a href="javascript:openTask('${m.task_id}')">${m.task_id}</a>` : ""} <span class="dim">${fmtD(m.ts)}</span><div class="muted">${esc(m.content.slice(0, 260))}</div></div>`).join("") : '<div class="dim small">Bandeja vacía.</div>')}
      ${acc("dp-ev", "Actividad", d.events.length ? `<div class="feed">${d.events.map(e => evRow(e)).join("")}</div>` : '<div class="dim small">Sin actividad.</div>')}
    </div></div>`;
}
function managerForm(d) {
  const m = modal(`<h2>Jefe de ${esc(d.name)}</h2><div class="field"><select id="mg">${d.agents.map(a => `<option value="${a.id}" ${a.id === d.manager_id ? "selected" : ""}>${esc(a.name)} · ${esc(a.position)}</option>`).join("")}</select></div>
    <div class="row"><span class="right"></span><button class="btn primary" id="ok">Guardar</button></div>`);
  $("#ok", m).onclick = (e) => act(e.target, () => PUT(`/api/departments/${d.code}`, { manager_id: $("#mg", m).value }), "Jefe actualizado").then(() => { closeModal(); loadBoot(); render(); });
}

// ============ TAREAS ============
const KCOLS = [["INBOX,PENDING,ASSIGNED", "En cola"], ["IN_PROGRESS", "En curso"], ["WAITING,BLOCKED", "Esperando / bloqueadas"], ["REVIEW", "En revisión"], ["APPROVAL_REQUIRED", "Requiere aprobación"], ["COMPLETED", "Completadas"], ["FAILED,CANCELLED", "Fallidas / canceladas"]];
VIEWS.tareas = { title: "Tareas", crumb: "Centro de trabajo de toda la oficina", live: ["task."],
  async render(arg) {
    const q = S.taskQ || "", dep = S.taskDep || "";
    const tasks = await GET(`/api/tasks?limit=400&q=${encodeURIComponent(q)}&department=${dep}${arg ? "&status=" + arg : ""}`);
    const running = new Set(S.running);
    const card = (t) => `<div class="tcard ${running.has(t.id) ? "running" : ""}" onclick="openTask('${t.id}')"><div class="row small"><span class="mono dim">${esc(t.id)}</span><span class="right p${t.priority}">● ${PRI[t.priority]}</span></div>
      <div class="ti">${esc(t.title)}</div><div class="small muted">${esc(depName(t.department))} · ${esc(who(t.agent_id))}</div>
      ${running.has(t.id) ? '<div class="bar indet" style="margin-top:8px"><i></i></div>' : ""}${t.approval_action && t.status === "APPROVAL_REQUIRED" ? `<div class="small" style="color:var(--amber);margin-top:4px">Acción: ${esc(t.approval_action)}</div>` : ""}</div>`;
    return `<div class="row" style="margin-bottom:14px"><input id="tq" placeholder="Buscar por título o ID…" style="max-width:300px" value="${esc(q)}">
      <select id="td" style="max-width:220px"><option value="">Todos los departamentos</option>${Object.values(S.deps).sort((a, b) => a.name.localeCompare(b.name)).map(d => `<option value="${d.code}" ${d.code === dep ? "selected" : ""}>${esc(d.name)}</option>`).join("")}</select>
      ${arg ? `<span class="tag">Filtro: ${esc(arg.split(",").map(s => TS[s] || s).join(", "))}</span><a href="#tareas">Quitar filtro</a>` : ""}
      <span class="right"></span>${menu("Tareas", [{ icon: "➕", label: "Nueva tarea", fn: () => taskForm() }, { icon: "✍️", label: "Revisar aprobaciones pendientes", fn: () => nextApproval() }])}</div>
      <div class="kanban">${KCOLS.map(([sts, label]) => { const list = tasks.filter(t => sts.split(",").includes(t.status));
        return `<div class="kcol"><h4>${label}<span>${list.length}</span></h4>${list.slice(0, 60).map(card).join("") || '<div class="dim small" style="padding:8px">—</div>'}</div>`; }).join("")}</div>`;
  },
  after(el) {
    const q = $("#tq", el); q.oninput = () => { S.taskQ = q.value; clearTimeout(q._t); q._t = setTimeout(() => render().then(() => { const n = $("#tq"); n.focus(); n.setSelectionRange(n.value.length, n.value.length); }), 350); };
    $("#td", el).onchange = (e) => { S.taskDep = e.target.value; render(); };
  } };

function taskForm(pre = {}) {
  const ags = Object.values(S.agents).sort((a, b) => a.name.localeCompare(b.name));
  const m = modal(`<form id="tf"><h2>Nueva tarea<span class="sp"></span><button type="button" class="btn sm gold" data-ai="task:*">✨ Rellenar todo con IA</button></h2>
    <div class="field"><label>Título *</label><input name="title" required minlength="3" maxlength="200" value="${esc(pre.title || "")}">${aiField("task", "title")}</div>
    <div class="field"><label>Descripción</label><textarea name="description">${esc(pre.description || "")}</textarea>${aiField("task", "description", 1)}</div>
    <div class="grid g3"><div class="field"><label>Departamento (vacío = lo decide el orquestador)</label><select name="department"><option value="">Orquestador decide</option>${Object.values(S.deps).sort((a, b) => a.name.localeCompare(b.name)).map(d => `<option value="${d.code}" ${d.code === pre.department ? "selected" : ""}>${esc(d.name)}</option>`).join("")}</select></div>
    <div class="field"><label>Agente (opcional)</label><select name="agent_id"><option value="">Selección automática</option>${ags.map(a => `<option value="${a.id}" ${a.id === pre.agent_id ? "selected" : ""}>${esc(a.name)} · ${esc(a.position)}</option>`).join("")}</select></div>
    <div class="field"><label>Prioridad</label><select name="priority">${[1, 2, 3, 4, 5].map(p => `<option value="${p}" ${p === 3 ? "selected" : ""}>${p} · ${PRI[p]}</option>`).join("")}</select></div></div>
    <div class="field"><label>Entregables esperados (uno por línea)</label><textarea name="expected" style="min-height:60px"></textarea>${aiField("task", "expected", 1)}</div>
    <div class="field"><label>Criterios de aceptación</label><input name="criteria">${aiField("task", "criteria")}</div>
    <div class="field"><label>Depende de (IDs separados por comas)</label><input name="depends_on" placeholder="IC-2026-00001"></div>
    <div class="row"><span class="right"></span><button type="button" class="btn" onclick="closeModal()">Cancelar</button><button class="btn primary">Crear tarea</button></div></form>`, "wide");
  const f = $("#tf", m);
  f.agent_id.onchange = () => { const a = S.agents[f.agent_id.value]; if (a) f.department.value = a.department; };
  f.onsubmit = async (e) => {
    e.preventDefault();
    const title = f.title.value.trim(); if (title.length < 3) return toast("El título necesita al menos 3 caracteres", "warn");
    const body = { title, description: f.description.value.trim(), department: f.department.value || null, agent_id: f.agent_id.value || null, priority: +f.priority.value,
      expected: f.expected.value.split("\n").map(s => s.trim()).filter(Boolean), criteria: f.criteria.value.trim(),
      depends_on: f.depends_on.value.split(",").map(s => s.trim()).filter(Boolean), project_id: pre.project_id || null };
    const t = await act(f.querySelector("button.primary"), () => POST("/api/tasks", body), (t) => `Creada ${t.id}`);
    closeModal(); openTask(t.id);
  };
}

let taskModalId = null;
async function openTask(id) {
  taskModalId = id;
  let t;
  try { t = await GET(`/api/tasks/${id}`); } catch (e) { return toast(e.message, "bad"); }
  if (taskModalId !== id) return;
  const rev = t.review && typeof t.review === "object" ? t.review : null;
  const items = [];
  if (t.status === "APPROVAL_REQUIRED") { items.push({ icon: "✅", label: "Aprobar", fn: (b) => decide(t.id, true, b) }, { icon: "↩️", label: "Rechazar y pedir cambios", fn: (b) => decide(t.id, false, b) }); }
  if (["FAILED", "BLOCKED", "CANCELLED"].includes(t.status)) items.push({ icon: "🔁", label: "Reintentar", fn: (b) => act(b, () => POST(`/api/tasks/${id}/retry`), "Reintentando").then(() => openTask(id)) });
  if (!["COMPLETED", "FAILED", "CANCELLED", "IN_PROGRESS", "REVIEW"].includes(t.status)) items.push({ icon: "👤", label: "Reasignar", fn: () => reassignForm(t) });
  if (!["COMPLETED", "FAILED", "CANCELLED"].includes(t.status)) items.push({ icon: "✖", label: "Cancelar", danger: true, fn: async (b) => { if (await confirmBox(`¿Cancelar ${id} y sus subtareas?`)) act(b, () => POST(`/api/tasks/${id}/cancel`), "Cancelada").then(() => openTask(id)); } });
  if (t.status === "COMPLETED") items.push({ icon: "⬇", label: "Descargar entregable (.md)", fn: () => downloadDeliverable(id) });
  if (t.project_id) items.push({ icon: "📁", label: "Ver proyecto", fn: () => { closeModal(); go("proyectos/" + t.project_id); } });
  const live = t.running || ["IN_PROGRESS", "REVIEW"].includes(t.status);
  const html = `<h2>${tag(t.status)} ${esc(t.title)}<span class="sp"></span>${items.length ? menu("Acciones", items) : ""}<button class="btn sm ghost" onclick="closeModal()">✕</button></h2>
    <div class="row small muted" style="margin-bottom:12px"><span class="mono">${esc(t.id)}</span><span>· ${esc(depName(t.department))}</span><span>· ${esc(who(t.agent_id))}</span><span class="p${t.priority}">· ${PRI[t.priority]}</span><span>· creada por ${esc(who(t.creator))} ${ago(t.created_at)}</span><span>· intentos ${t.attempts}</span><span>· llamadas IA ${t.model_calls}</span></div>
    ${live ? '<div class="bar indet" style="margin-bottom:12px"><i></i></div>' : ""}
    ${t.failure ? `<div class="err" style="margin-bottom:12px">${esc(t.failure)}</div>` : ""}
    ${t.status === "APPROVAL_REQUIRED" ? `<div class="note" style="margin-bottom:12px">El agente necesita tu aprobación para <b>${esc(t.approval_action)}</b>. Nada se ha publicado ni enviado: revisa el borrador y decide.
      <div class="row" style="margin-top:8px"><button class="btn primary sm" id="apr">✅ Aprobar</button><button class="btn sm" id="rej">↩️ Rechazar y pedir cambios</button></div></div>` : ""}
    ${acc("t-del", "Entregable", t.deliverable ? `<div class="deliv">${md(t.deliverable)}</div>` : '<div class="dim small">Todavía no hay entregable.</div>', true)}
    ${acc("t-desc", "Encargo", `<p>${esc(t.description || "—")}</p><p class="small muted">Entregables esperados: ${esc((t.expected || []).join(", ") || "—")}<br>Criterios: ${esc(t.criteria || "—")}${t.depends_on.length ? `<br>Depende de: ${t.depends_on.map(d => `<a href="javascript:openTask('${d}')">${d}</a>`).join(", ")}` : ""}${t.parent_id ? `<br>Tarea padre: <a href="javascript:openTask('${t.parent_id}')">${t.parent_id}</a>` : ""}</p>${t.summary ? `<div class="small" style="white-space:pre-wrap">${esc(t.summary)}</div>` : ""}`)}
    ${acc("t-rev", "Verificación", rev ? `<p>${rev.approved ? "✅ Aprobado" : "❌ No aprobado"} por ${esc(who(rev.reviewer))}</p><p class="small muted">${esc(rev.feedback || "")}${rev.missing && rev.missing.length ? "<br>Falta: " + esc(rev.missing.join(", ")) : ""}</p>` : '<div class="dim small">Sin revisión todavía.</div>')}
    ${acc("t-sub", `Subtareas (${t.children.length})`, t.children.length ? t.children.map(c => `<div class="row" style="margin-bottom:6px">${tag(c.status)}<a href="javascript:openTask('${c.id}')">${c.id}</a> ${esc(depName(c.department))} · ${esc(c.title)}</div>`).join("") : '<div class="dim small">Sin subtareas.</div>')}
    ${acc("t-msg", `Comunicación interna (${t.messages.length})`, t.messages.length ? t.messages.map(m => `<div class="small" style="margin-bottom:8px"><b>${esc(who(m.sender))}</b> → <b>${esc(who(m.recipient))}</b> <span class="tag">${esc(MT[m.type] || m.type)}</span> <span class="dim">${fmtT(m.ts)}</span><div class="muted" style="white-space:pre-wrap">${esc(m.content.slice(0, 600))}</div></div>`).join("") : '<div class="dim small">Sin mensajes.</div>')}
    ${acc("t-log", `Registro (${t.logs.length})`, `<div class="feed">${t.logs.map(l => `<div class="ev"><span class="t">${fmtT(l.ts)}</span><span>${l.level === "warning" ? "⚠️" : "•"}</span><span>${esc(l.text)}</span></div>`).join("")}</div>`)}`;
  const existing = $("#modal .modal");
  if (existing && existing.dataset.task === id) { existing.innerHTML = html; } else { const m = modal(html, "wide"); m.dataset.task = id; taskModalId = id; }
  const box = $("#modal .modal");
  const a = $("#apr", box), r = $("#rej", box);
  if (a) a.onclick = () => decide(id, true, a); if (r) r.onclick = () => decide(id, false, r);
}
S.listeners.push((e) => { if (taskModalId && e.task_id === taskModalId && $("#modal .modal[data-task]") && e.type.startsWith("task.") && e.type !== "task.progress") openTask(taskModalId); });
const _close = closeModal;
closeModal = function () { taskModalId = null; _close(); };

async function decide(id, approve, btn) {
  let feedback = "";
  if (!approve) { const v = await promptBox("¿Qué debe cambiar el agente?"); if (v === null) return; feedback = v; }
  await act(btn, () => POST(`/api/tasks/${id}/${approve ? "approve" : "reject"}`, { feedback }), approve ? "Aprobada" : "Devuelta al agente con tus indicaciones");
  nextApproval(id);
}
async function nextApproval(skip) {
  const list = (await GET("/api/tasks?status=APPROVAL_REQUIRED")).filter(t => t.id !== skip);
  if (list.length) openTask(list[list.length - 1].id); else { closeModal(); toast("No quedan aprobaciones pendientes", "ok"); }
  render();
}
function promptBox(text) {
  return new Promise((res) => {
    const m = modal(`<h2>${esc(text)}</h2><div class="field"><textarea id="pv"></textarea></div><div class="row"><span class="right"></span><button class="btn" id="cn">Cancelar</button><button class="btn primary" id="ok">Enviar</button></div>`);
    $("#cn", m).onclick = () => { closeModal(); res(null); }; $("#ok", m).onclick = () => { const v = $("#pv", m).value; closeModal(); res(v); };
  });
}
function reassignForm(t) {
  const ags = Object.values(S.agents).filter(a => a.active).sort((a, b) => a.department.localeCompare(b.department) || a.name.localeCompare(b.name));
  const m = modal(`<h2>Reasignar ${esc(t.id)}</h2><div class="field"><select id="ra">${ags.map(a => `<option value="${a.id}" ${a.id === t.agent_id ? "selected" : ""}>${esc(depName(a.department))} · ${esc(a.name)} (${esc(a.position)})</option>`).join("")}</select></div>
    <div class="row"><span class="right"></span><button class="btn primary" id="ok">Reasignar</button></div>`);
  $("#ok", m).onclick = (e) => act(e.target, () => POST(`/api/tasks/${t.id}/reassign`, { agent_id: $("#ra", m).value }), "Reasignada").then(() => openTask(t.id));
}
async function downloadDeliverable(id) {
  const r = await fetch(`/api/tasks/${id}/deliverable`, { headers: { "x-owner-token": S.token } });
  if (!r.ok) return toast("Sin entregable", "bad");
  const blob = await r.blob(); const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `${id}.md`; a.click();
}

// ============ PROYECTOS ============
VIEWS.proyectos = { title: "Proyectos", crumb: "Trabajo multidepartamento con informe final", live: ["task.", "project."],
  async render(pid) {
    if (pid) return projectDetail(pid);
    const ps = await GET("/api/projects");
    return `<div class="row" style="margin-bottom:14px"><span class="right"></span>${menu("Proyectos", [{ icon: "➕", label: "Nuevo proyecto", fn: () => projectForm() }])}</div>
      ${ps.length ? `<div class="grid g3">${ps.map(p => `<div class="card" style="cursor:pointer" onclick="go('proyectos/${p.id}')"><div class="row"><b>${esc(p.name)}</b><span class="right">${tag(p.status === "ACTIVE" ? "IN_PROGRESS" : p.status, { IN_PROGRESS: "Activo", COMPLETED: "Completado" })}</span></div>
        <div class="small muted" style="margin:8px 0">${esc(p.objective.slice(0, 160))}</div><div class="bar"><i style="width:${p.progress}%"></i></div><div class="small dim" style="margin-top:6px">${p.progress} % · ${p.tasks_total} tareas · ${esc(p.id)}</div></div>`).join("")}</div>`
      : '<div class="empty">No hay proyectos. Crea uno y la oficina lo planificará y repartirá entre departamentos.</div>'}`;
  } };

function projectForm() {
  const m = modal(`<form id="pf"><h2>Nuevo proyecto<span class="sp"></span><button type="button" class="btn sm gold" data-ai="project:*">✨ Rellenar todo con IA</button></h2>
    <div class="field"><label>Nombre *</label><input name="name" required minlength="3">${aiField("project", "name")}</div>
    <div class="field"><label>Objetivo * (qué quieres conseguir)</label><textarea name="objective" required minlength="10" style="min-height:120px"></textarea>${aiField("project", "objective", 1)}</div>
    <div class="field"><label>Hitos (uno por línea)</label><textarea name="milestones" style="min-height:60px"></textarea>${aiField("project", "milestones", 1)}</div>
    <label class="check" style="margin-bottom:14px"><input type="checkbox" name="launch" checked> Lanzarlo ahora (el orquestador lo planifica y reparte)</label>
    <div class="row"><span class="right"></span><button type="button" class="btn" onclick="closeModal()">Cancelar</button><button class="btn primary">Crear proyecto</button></div></form>`);
  const f = $("#pf", m);
  f.onsubmit = async (e) => { e.preventDefault();
    if (f.objective.value.trim().length < 10) return toast("Describe el objetivo (mínimo 10 caracteres)", "warn");
    const p = await act(f.querySelector("button.primary"), () => POST("/api/projects", { name: f.name.value.trim(), objective: f.objective.value.trim(), milestones: f.milestones.value.split("\n").map(s => s.trim()).filter(Boolean), launch: f.launch.checked }), "Proyecto creado");
    closeModal(); go("proyectos/" + p.id); };
}

async function projectDetail(pid) {
  const p = await GET(`/api/projects/${pid}`);
  $("#title").textContent = p.name; $("#crumb").textContent = `${p.id} · ${p.status === "COMPLETED" ? "Completado" : "Activo"}`;
  const work = p.tasks.filter(t => t.kind === "WORK"); const done = work.filter(t => t.status === "COMPLETED").length;
  const pct = work.length ? Math.round(done / work.length * 100) : 0;
  const t0 = Math.min(...p.tasks.map(t => t.created_at), Date.now() / 1000), t1 = Math.max(...p.tasks.map(t => t.finished_at || Date.now() / 1000), t0 + 1);
  const span = t1 - t0;
  return `<div class="row" style="margin-bottom:14px"><button class="btn sm" onclick="go('proyectos')">← Proyectos</button><span class="right"></span>
    ${menu("Acciones", [{ icon: "✅", label: "Añadir tarea al proyecto", fn: () => taskForm({ project_id: pid }) }, { icon: "🚀", label: "Relanzar planificación", fn: (b) => act(b, () => POST(`/api/projects/${pid}/launch`), "Relanzado").then(render) }])}</div>
    <div class="grid g3"><div class="card span2">
      <h3>Objetivo</h3><p>${esc(p.objective)}</p>${p.milestones.length ? `<div class="row">${p.milestones.map(m => `<span class="tag">🏁 ${esc(m)}</span>`).join("")}</div>` : ""}
      <div class="row" style="margin:14px 0 6px"><b>${pct} %</b><span class="dim small">${done} de ${work.length} tareas verificadas</span></div><div class="bar"><i style="width:${pct}%"></i></div>
      <h3 style="margin-top:18px">Cronograma</h3>${p.tasks.map(t => { const l = (t.created_at - t0) / span * 100, w = Math.max(2, ((t.finished_at || Date.now() / 1000) - t.created_at) / span * 100);
        return `<div class="hbar"><a class="small" href="javascript:openTask('${t.id}')" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(depName(t.department))}</a><div class="bar" style="position:relative"><i style="margin-left:${l}%;width:${Math.min(w, 100 - l)}%;${t.status === "FAILED" ? "background:var(--red)" : t.status === "COMPLETED" ? "background:var(--green)" : ""}"></i></div><span class="small">${tag(t.status)}</span></div>`; }).join("")}
      ${acc("pr-rep", "Informe final", p.report ? `<div class="deliv">${md(p.report)}</div>` : '<div class="dim small">Se generará cuando todos los departamentos entreguen.</div>', !!p.report)}
      ${acc("pr-msg", `Comunicación entre departamentos (${p.messages.length})`, p.messages.map(m => `<div class="small" style="margin-bottom:8px"><b>${esc(who(m.sender))}</b> → <b>${esc(who(m.recipient))}</b> <span class="tag">${esc(MT[m.type] || m.type)}</span> <span class="dim">${fmtT(m.ts)}</span><div class="muted">${esc(m.content.slice(0, 300))}</div></div>`).join("") || '<div class="dim small">Sin mensajes.</div>')}
      ${acc("pr-mem", `Memoria del proyecto (${p.memories.length})`, p.memories.map(m => `<div class="small">• ${esc(m.content)}</div>`).join("") || '<div class="dim small">Sin memorias.</div>')}
    </div><div class="card" style="padding:0"><div id="pchat" style="padding:16px"></div></div></div>`;
}
VIEWS.proyectos.after = (el, pid) => { if (pid) chatPanel($("#pchat"), `project:${pid}`, "Mensaje para el proyecto (usa @Departamento)…", true); };
