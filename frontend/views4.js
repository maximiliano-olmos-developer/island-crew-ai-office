/* CREW COMMAND — pantalla de mando. Solo datos reales: si no hay datos, se muestra vacío, nunca cifras inventadas. */
VIEWS.crew = { title: "Crew Command", crumb: "Qué pasa hoy en tu empresa", live: ["task.", "call.", "pbx.", "system.alert", "agent.error"],
  async render() {
    const safe = async (u, d) => { try { return await GET(u); } catch (e) { return d; } };
    const [d, pbx, leads, cbs, evs] = await Promise.all([
      safe("/api/dashboard", null), safe("/api/pbx/status", null), safe("/api/crm/leads", []),
      safe("/api/callbacks", []), safe("/api/events?limit=8", [])]);
    S.dash = d || S.dash;
    const day = Date.now() / 1000 - 86400;
    const st = (pbx && pbx.stats_24h) || {};
    const live = (pbx && pbx.office_calls) || [];
    const hot = (leads || []).filter(l => l.hot && l.status !== "CERRADO" && l.status !== "PERDIDO");
    const today = (leads || []).filter(l => l.ts > day);
    const openCb = (cbs || []).filter(c => ["REQUESTED", "ASSIGNED", "IN_PROGRESS"].includes(c.status));
    const t = (d && d.tasks) || {};
    const pend = (t.PENDING || 0) + (t.ASSIGNED || 0) + (t.INBOX || 0);
    const pbxOk = pbx && pbx.state === "CONNECTED";
    const llmOk = d && d.llm && d.llm.online && d.llm.installed;
    const kpi = (l, v, s, href) => `<a class="card kpi" ${href ? `href="#${href}"` : ""} style="text-decoration:none;color:inherit"><div class="l">${l}</div><div class="v">${v}</div><div class="s">${s}</div></a>`;
    // Acciones recomendadas: derivadas de datos reales, ninguna inventada.
    const acts = [];
    if (!llmOk) acts.push(["⚠️", "La IA local no está lista", "Sin ella, las llamadas y tareas no funcionan.", "modelos"]);
    if (!pbxOk) acts.push(["📞", "La centralita no está conectada", "Las llamadas reales no entrarán hasta arrancarla.", "centralita"]);
    if (hot.length) acts.push(["🔥", `${hot.length} oportunidad(es) caliente(s) sin cerrar`, "Contacta cuanto antes.", "centralita"]);
    if (openCb.length) acts.push(["↩️", `${openCb.length} devolución(es) de llamada pendiente(s)`, "Clientes esperando que les llamen.", "centralita"]);
    if (pend) acts.push(["📝", `${pend} tarea(s) en cola`, "Esperando agente.", "tareas"]);
    if (st.failed_transfers) acts.push(["🔀", `${st.failed_transfers} transferencia(s) fallida(s) en 24 h`, "Revisa las extensiones.", "centralita"]);
    const actHtml = acts.length ? acts.map(a => `<a class="card" href="#${a[3]}" style="display:flex;gap:12px;padding:12px;margin-bottom:8px;text-decoration:none;color:inherit"><span style="font-size:20px">${a[0]}</span><span><b>${esc(a[1])}</b><br><span class="mut">${esc(a[2])}</span></span></a>`).join("")
      : `<div class="card" style="padding:14px"><span class="mut">Nada urgente ahora mismo.</span></div>`;
    const liveHtml = live.length ? live.map(c => `<div class="card" style="padding:10px;margin-bottom:6px"><b>${esc(c.caller_name || c.caller_number || "Desconocido")}</b> · ${esc(c.status)} · ext ${esc(c.extension || "-")}</div>`).join("")
      : `<div class="card" style="padding:14px"><span class="mut">Ninguna llamada en curso.</span></div>`;
    const leadHtml = today.length ? today.slice(0, 6).map(l => `<div class="card" style="padding:10px;margin-bottom:6px">${l.hot ? "🔥 " : ""}<b>${esc(l.name || l.phone || "Sin nombre")}</b> · ${esc(l.service || "—")}<br><span class="mut">${esc(l.next_step || l.request || "")}</span></div>`).join("")
      : `<div class="card" style="padding:14px"><span class="mut">Sin pedidos ni oportunidades en las últimas 24 h.</span></div>`;
    const evHtml = (evs || []).length ? (evs || []).map(e => `<div class="mut" style="padding:4px 0;font-size:12.5px">${new Date(e.ts * 1000).toLocaleTimeString()} · ${esc(e.type)}</div>`).join("")
      : `<span class="mut">Sin actividad registrada.</span>`;
    return `<div class="grid g6" style="margin-bottom:16px">
      ${kpi("Llamadas 24 h", st.total || 0, `${st.missed || 0} perdidas · ${st.transferred || 0} transferidas`, "centralita")}
      ${kpi("En curso ahora", live.length, pbxOk ? "Centralita conectada" : "Centralita desconectada", "centralita")}
      ${kpi("Oportunidades 24 h", today.length, `${hot.length} calientes abiertas`, "centralita")}
      ${kpi("Devoluciones pendientes", openCb.length, "clientes por llamar", "centralita")}
      ${kpi("Tareas en cola", pend, `${(d && d.agents_active) || 0} agentes activos`, "tareas")}
      ${kpi("IA local", llmOk ? "OK" : "Parada", d && d.llm ? esc(d.llm.model || "") : "", "modelos")}
    </div>
    <div class="grid g2" style="gap:16px">
      <div><h3>Acciones recomendadas</h3>${actHtml}<h3 style="margin-top:18px">Llamadas ahora</h3>${liveHtml}</div>
      <div><h3>Pedidos y oportunidades recientes</h3>${leadHtml}<h3 style="margin-top:18px">Actividad reciente</h3><div class="card" style="padding:10px">${evHtml}</div></div>
    </div>`;
  }
};


/* LIBERAR ESPACIO Y DISCO EXTERNO — tarjeta añadida al Monitor del sistema */
const HK = { days: 30 };
async function hkHtml() {
  let h; try { h = await GET("/api/housekeeping?days=" + HK.days); } catch (e) { return `<div class="card" style="margin-top:16px"><h3>Liberar espacio</h3><div class="err">${esc(e.message)}</div></div>`; }
  const mb = b => (b / 1e6).toFixed(1) + " MB";
  const loc = h.location;
  const vols = h.volumes.map(v => `<div class="row" style="margin-bottom:6px"><b>${esc(v.name)}</b><span class="small dim">${v.free_gb} GB libres de ${v.total_gb} GB</span>
      <span class="right">${v.writable ? `<button class="btn sm primary" data-hkmig="${esc(v.path)}">Trasladar datos aquí</button>` : '<span class="small p1">Sin permiso de escritura</span>'}</span></div>`).join("");
  return `<div class="grid g3" style="margin-top:16px">
    <div class="card span2"><h3>Liberar espacio (datos viejos)</h3>
      <div class="small muted" style="margin-bottom:8px">Disco interno: ${h.disk_free_gb} GB libres de ${h.disk_total_gb} GB · datos de la app: ${h.data_mb} MB. Antigüedad mínima:
        <select id="hkdays">${[7, 14, 30, 60, 90].map(d => `<option value="${d}" ${d === h.days ? "selected" : ""}>${d} días</option>`).join("")}</select></div>
      ${h.categories.map(c => `<label class="row" style="margin-bottom:6px"><input type="checkbox" data-hkcat="${c.id}" ${c.items ? "" : "disabled"}> <span>${esc(c.label)}</span>
        <span class="right small ${c.items ? "" : "dim"}">${c.items} elementos${c.bytes ? " · " + mb(c.bytes) : ""}</span></label>`).join("")}
      <div class="row" style="margin-top:10px"><button class="btn danger" id="hkclean">🧹 Limpiar lo marcado</button><button class="btn" id="hkall">Marcar todo lo limpiable</button></div>
      <p class="small dim">Nunca se borran tus bases de datos, Max Professional, conocimiento ni el token. ${esc(h.note)}</p></div>
    <div class="card"><h3>Disco externo</h3>
      <div class="small">Datos ahora en: <span class="mono">${esc(loc.data_dir)}</span><br>${loc.external ? '<span class="tag st-COMPLETED">Trabajando desde el disco externo</span>' : '<span class="tag">Disco interno</span>'}</div>
      ${loc.fallback ? `<div class="err" style="margin:8px 0">El disco externo configurado (${esc(loc.fallback)}) no está conectado: se usan los datos internos. Conéctalo y reinicia.</div>` : ""}
      <h3 style="margin-top:14px">Discos conectados</h3>${vols || '<div class="dim small">No hay discos externos conectados.</div>'}
      <div id="hkjob" class="small" style="margin-top:8px"></div>
      ${loc.pointer ? '<button class="btn sm" id="hkint" style="margin-top:8px">Volver al disco interno</button>' : ""}
      <p class="small dim">El traslado copia y comprueba las bases de datos; la copia original no se borra. Después reinicia la app.</p></div></div>`;
}
function hkBind(el) {
  const d = $("#hkdays", el); if (d) d.onchange = () => { HK.days = parseInt(d.value, 10); render(); };
  const all = $("#hkall", el); if (all) all.onclick = () => $$("[data-hkcat]:not(:disabled)", el).forEach(c => c.checked = true);
  const cl = $("#hkclean", el);
  if (cl) cl.onclick = async () => {
    const ids = $$("[data-hkcat]:checked", el).map(c => c.dataset.hkcat);
    if (!ids.length) return toast("Marca qué quieres limpiar");
    const w = await confirmBox(`Se borrarán de forma permanente los elementos marcados (${ids.length} categorías) con más de ${HK.days} días. No se puede deshacer.`, "LIMPIAR");
    if (w) act(cl, () => POST("/api/housekeeping/clean", { categories: ids, days: HK.days }), r => `Liberados ${r.freed_mb} MB · ${r.removed} elementos`).then(render);
  };
  $$("[data-hkmig]", el).forEach(b => b.onclick = async () => {
    const w = await confirmBox(`Se copiarán tus datos a ${esc(b.dataset.hkmig)}/IslandCrew/AI_OFFICE_DATA y se usará ese disco al reiniciar. El disco debe quedar conectado.`, "TRASLADAR");
    if (!w) return;
    await act(b, () => POST("/api/housekeeping/migrate", { volume: b.dataset.hkmig }), "Traslado iniciado");
    const box = $("#hkjob"); const t = setInterval(async () => {
      const j = await GET("/api/housekeeping/migrate"); if (box) box.textContent = j.state === "running" ? `Copiando ${j.done}/${j.total}: ${j.detail}` : (j.error ? "Error: " + j.error : j.detail);
      if (j.state !== "running") { clearInterval(t); if (!j.error) toast("Traslado terminado. Reinicia la app.", "ok"); }
    }, 1000);
  });
  const it = $("#hkint", el); if (it) it.onclick = () => act(it, () => POST("/api/housekeeping/internal"), r => r.note).then(render);
}
(function () {
  const m = VIEWS.monitor, r0 = m.render, a0 = m.after;
  m.render = async function () { return (await r0.call(this)) + await hkHtml(); };
  m.after = function (el) { if (a0) a0.call(this, el); hkBind(el); };
})();


/* MARCA / WHITE LABEL — se aplica la marca de esta instalación y se edita desde Ajustes */
async function applyBrand() {
  try { window.BRAND = await GET("/api/brand"); } catch (e) { return; }
  const b = BRAND, r = document.documentElement.style;
  r.setProperty("--blue", b.primary); r.setProperty("--blue2", b.primary); r.setProperty("--cyan", b.secondary); r.setProperty("--aqua", b.secondary); r.setProperty("--gold", b.accent);
  const set = (id, v) => { const x = $("#" + id); if (x) x.textContent = v; };
  set("brandtitle", b.brand_title); set("brandsub", b.brand_subtitle); set("brandtag", b.tagline);
  document.title = b.brand_title + " " + b.brand_subtitle;
  const l = $("#brandlogo"); if (l && b.has_logo) l.src = "/api/brand/logo?t=" + encodeURIComponent(S.token) + "&v=" + Date.now();
}
window.addEventListener("DOMContentLoaded", () => setTimeout(applyBrand, 600));
async function brandCard() {
  let b; try { b = await GET("/api/brand"); } catch (e) { return ""; }
  const f = (k, l, t = "text") => `<div class="field"><label>${l}</label><input data-br="${k}" type="${t}" value="${esc(b[k] || "")}"></div>`;
  return `<div class="card" style="margin-top:16px"><h3>Marca de esta instalación (White Label)</h3>
    <div class="grid g3">${f("company_name", "Nombre de la empresa")}${f("brand_title", "Título del menú")}${f("brand_subtitle", "Subtítulo")}${f("tagline", "Lema")}
      ${f("primary", "Color principal", "color")}${f("secondary", "Color secundario", "color")}${f("accent", "Color de acento", "color")}${f("contact_email", "Email de contacto")}${f("contact_phone", "Teléfono")}${f("business_hours", "Horario")}${f("timezone", "Zona horaria")}${f("welcome", "Saludo de las llamadas (usa {name} para el asistente)")}</div>
    <div class="field"><label>Descripción del negocio (el asistente solo usará lo que escribas aquí)</label><textarea data-br="business_description" rows="3">${esc(b.business_description || "")}</textarea></div>
    <div class="row"><input type="file" id="brlogo" accept="image/png,image/jpeg,image/webp"><button class="btn primary" id="brsave">Guardar marca</button></div>
    ${b.warnings.length ? `<ul class="small muted">${b.warnings.map(w => `<li>${esc(w)}</li>`).join("")}</ul>` : ""}
    <p class="small dim">Se guarda en esta instalación. Los departamentos y agentes son la plantilla de Island Crew: edítalos antes de entregar el sistema.</p></div>`;
}
function brandBind(el) {
  const s = $("#brsave", el); if (!s) return;
  s.onclick = async () => {
    const data = {}; $$("[data-br]", el).forEach(i => data[i.dataset.br] = i.value);
    await act(s, async () => {
      await fetch("/api/brand", { method: "PUT", headers: { "content-type": "application/json", "x-owner-token": S.token }, body: JSON.stringify(data) }).then(async r => { if (!r.ok) throw new Error((await r.json()).detail || "Error"); });
      const f = $("#brlogo", el).files[0];
      if (f) { const fd = new FormData(); fd.append("file", f); const r = await fetch("/api/brand/logo", { method: "POST", headers: { "x-owner-token": S.token }, body: fd }); if (!r.ok) throw new Error((await r.json()).detail || "Logo no válido"); }
    }, "Marca guardada");
    await applyBrand(); render();
  };
}
(function () {
  const m = VIEWS.ajustes, r0 = m.render, a0 = m.after;
  m.render = async function () { return (await r0.call(this)) + await brandCard(); };
  m.after = function (el) { if (a0) a0.call(this, el); brandBind(el); };
})();
