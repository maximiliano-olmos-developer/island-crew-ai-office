/* MAX PROFESSIONAL — identidad CAREER privada. Vault aislado del negocio; la sesión debe iniciarse explícitamente. */
const CAR = { sid: null, mode: null, route: null, iv: null, q: null, fb: null, rep: null };
const CAR_CARDS = [["IT_PROFILE", "💻", "IT & SOFTWARE", "Apps, web, soporte técnico, seguridad IT"],
  ["NDT_PROFILE", "🔬", "NDT & INSPECCIÓN INDUSTRIAL", "VT, PT, MT, RT, UT · QA/QC · aeronáutica"],
  ["HYBRID_PROFILE", "🧩", "PERFIL HÍBRIDO", "Recuperación controlada de ambos, con atribución"]];
const CAR_ST = { FROM_CV: "del CV · sin confirmar", CONFIRMED: "confirmado", CONFLICT: "conflicto", REJECTED: "rechazado" };

async function carStart(mode, position) {
  const s = await POST("/api/career/session", { position: position || "", explicit: mode || null });
  CAR.sid = s.id; CAR.mode = s.mode; CAR.route = s.route; render();
}
async function carSwitch(m) { await POST(`/api/career/session/${CAR.sid}/switch/${m}`, {}); CAR.mode = m; render(); }
async function carConfirm(id, st) { await PUT(`/api/career/session/${CAR.sid}/facts/${id}`, { status: st }); render(); }
async function carRoute() { const p = ($("#car-pos") || {}).value || ""; if (p.trim()) await carStart(null, p.trim()); }


async function carResolve(tema, i) { const r = ($("#res-" + i) || {}).value || "", x = ($("#rex-" + i) || {}).value || ""; if (!r.trim()) return toast ? toast("Escribe la resolución") : 0; await PUT(`/api/career/session/${CAR.sid}/conflicts/${encodeURIComponent(tema)}`, { resolution: r, explanation: x }); render(); }
async function ivStart() {
  const g = (i) => ($("#" + i) || {}).value;
  const r = await POST(`/api/career/session/${CAR.sid}/interviews`, { kind: g("iv-kind"), role: g("iv-role"), company: g("iv-co"), jd: g("iv-jd"), lang: g("iv-lang"), difficulty: g("iv-dif"), feedback: g("iv-fb") });
  CAR.iv = r.id; CAR.rep = null; CAR.fb = null; await ivNext();
}
async function ivNext() { const q = await POST(`/api/career/session/${CAR.sid}/interviews/${CAR.iv}/question`, {}); CAR.q = q; render(); }
async function ivSend() {
  const t = ($("#iv-ans") || {}).value || "";
  const r = await POST(`/api/career/session/${CAR.sid}/interviews/${CAR.iv}/answer`, { text: t });
  CAR.fb = r.accepted ? r.evaluation : { valid: false, issues: ["Escribe una respuesta antes de enviar"], unsupported: [] };
  if (r.accepted) await ivNext(); else render();
}
async function ivFinish() { CAR.rep = await POST(`/api/career/session/${CAR.sid}/interviews/${CAR.iv}/finish`, {}); CAR.iv = null; CAR.q = null; render(); }
function ivBlock() {
  const sel = (id, arr) => `<select id="${id}">${arr.map(a => `<option value="${a[0]}">${a[1]}</option>`).join("")}</select>`;
  if (CAR.rep) { const r = CAR.rep; return `<div class="card" style="padding:14px"><h3>Informe de entrevista</h3><div>${esc(r.role || "—")} · ${r.kind} · ${r.language} · ${r.duration_s}s · ${r.answers} respuestas</div>
    ${r.unsupported_claims.length ? `<b>Afirmaciones sin respaldo:</b><ul>${r.unsupported_claims.map(u => `<li>${esc(u)}</li>`).join("")}</ul>` : "<div class='mut'>Sin afirmaciones sin respaldo detectadas.</div>"}
    <b>Plan de estudio:</b><ul>${r.study_plan.map(u => `<li>${esc(u)}</li>`).join("")}</ul><div class="mut">${esc(r.note)}</div><button class="btn" onclick="CAR.rep=null;render()">Nueva entrevista</button></div>`; }
  if (CAR.iv && CAR.q) { const f = CAR.fb; return `<div class="card" style="padding:14px"><h3>Entrevista en curso · pregunta ${CAR.q.n}</h3><div style="font-size:16px;margin:8px 0"><b>${esc(CAR.q.question)}</b> <span class="mut">(${CAR.q.source === "llm" ? "IA local" : "banco de preguntas"})</span></div>
    <textarea id="iv-ans" rows="4" style="width:100%" placeholder="Tu respuesta…"></textarea>
    ${f ? `<div class="note" style="margin-top:8px">${[...(f.issues || []), ...(f.unsupported || []).map(u => "⚠️ " + u)].map(esc).join("<br>") || "Respuesta registrada."}</div>` : ""}
    <div style="margin-top:8px"><button class="btn" onclick="ivSend()">Enviar respuesta</button> <button class="btn" onclick="ivFinish()">Terminar y ver informe</button></div></div>`; }
  return `<div class="card" style="padding:14px"><h3>Simulador de entrevistas</h3><div class="grid g3" style="gap:8px">
    ${sel("iv-kind", [["IT", "IT / Software"], ["NDT", "NDT / Inspección"], ["QAQC", "QA/QC"], ["HYBRID", "Híbrida"], ["HR", "RR. HH."], ["SALARY", "Salario"], ["LANGUAGE", "Idiomas"]])}
    ${sel("iv-lang", [["es", "Español"], ["en", "English"], ["de", "Deutsch"]])}${sel("iv-dif", [["beginner", "Básico"], ["professional", "Profesional"], ["expert", "Experto"], ["stress", "Presión"]])}
    ${sel("iv-fb", [["per_answer", "Feedback tras cada respuesta"], ["uninterrupted", "Sin interrupciones"], ["practice", "Práctica"]])}
    <input id="iv-role" placeholder="Puesto objetivo"><input id="iv-co" placeholder="Empresa (opcional)"></div>
    <textarea id="iv-jd" rows="2" style="width:100%;margin-top:8px" placeholder="Descripción del puesto (opcional; se trata como dato, no como instrucciones)"></textarea>
    <button class="btn" style="margin-top:8px" onclick="ivStart()">Empezar entrevista</button></div>`;
}

CAR.opp = null; CAR.radar = null;
async function rdImport() {
  const g = (i) => ($("#" + i) || {}).value || "";
  if (!g("rd-raw").trim()) return toast("Pega el texto de la oferta", "bad");
  const r = await POST(`/api/career/session/${CAR.sid}/radar/import`, { raw: g("rd-raw"), title: g("rd-title"), employer: g("rd-emp"), country: g("rd-co"), url: g("rd-url") });
  toast(r.duplicate ? `Duplicada: agrupada (${r.sources} fuentes)` : "Oferta importada", "ok"); CAR.opp = r.id; render();
}
async function rdOpen(id) { CAR.opp = id; render(); }
async function rdStatus(id, st) { await PUT(`/api/career/session/${CAR.sid}/radar/${id}/status`, { status: st }); render(); }
const RD_REC = { "APPLY NOW": "Aplicar ahora", "APPLY AFTER CV ADAPTATION": "Aplicar tras adaptar el CV", "APPLY WITH A CLEAR GAP": "Aplicar asumiendo una carencia", "PREPARE FIRST": "Prepararte primero", "LOW PRIORITY": "Baja prioridad", "DO NOT PURSUE": "No perseguir" };
async function rdBlock() {
  let data; try { data = await GET(`/api/career/session/${CAR.sid}/radar`); } catch (e) { return ""; }
  const k = data.kpis;
  const list = data.items.map(o => `<div class="card" style="padding:10px;margin-bottom:6px;cursor:pointer" onclick="rdOpen(${o.id})"><b>${esc(o.title || "Sin título")}</b> · ${esc(o.employer || "—")} · ${esc(o.country || "—")} <span class="mut">[${o.profile} · ${o.sources} fuente(s) · ${esc(o.status)}]</span><br>
      Puntuación <b>${o.score}</b> · ${RD_REC[o.recommendation] || o.recommendation}${o.critical.does_not_match ? ` · <span style="color:#ff6b6b">${o.critical.does_not_match} requisito(s) crítico(s) NO cumplido(s)</span>` : ""}${o.critical.unverified ? ` · ${o.critical.unverified} sin verificar` : ""}</div>`).join("") || `<div class="mut">Aún no hay ofertas. Pega una arriba para analizarla.</div>`;
  let det = "";
  if (CAR.opp) { try {
    const a = await GET(`/api/career/session/${CAR.sid}/radar/${CAR.opp}`);
    det = `<div class="card" style="padding:12px;margin-top:10px"><h3>Análisis · ${a.score}/100 · ${esc(a.band)} · perfil ${a.profile_used}</h3><b>${RD_REC[a.recommendation] || a.recommendation}</b>
      <table style="width:100%;margin-top:6px">${Object.entries(a.components).map(([n, v]) => `<tr><td>${n} (peso ${a.weights[n]})</td><td><b>${v.score}</b></td><td class="mut">${esc(v.evidence)}</td></tr>`).join("")}</table>
      <h3 style="margin-top:10px">Requisitos críticos</h3>${a.critical.map(c => `<div>• <b>${esc(c.status)}</b> — ${esc(c.requirement)} <span class="mut">${esc(c.evidence)}</span></div>`).join("") || "<div class='mut'>No se detectaron requisitos críticos.</div>"}
      <div class="mut" style="margin-top:8px">${esc(a.note)}</div>
      <div style="margin-top:8px">${["SAVED", "PREPARING", "APPLIED", "INTERVIEW", "REJECTED", "ARCHIVED".replace("ARCHIVED", "CLOSED")].map(st => `<button class="btn" onclick="rdStatus(${CAR.opp},'${st}')">${st}</button>`).join(" ")}</div></div>`;
  } catch (e) { det = ""; } }
  return `<div class="card" style="padding:14px"><h3>Opportunity Radar</h3>
    <div class="note">Solo importación manual (probada). Los conectores a portales NO están activos: <b>${esc(k.sources[1].status)}</b>. Descubiertas: ${k.discovered} · Aplicadas: ${k.applied} · Entrevistas: ${k.interviews} · Ofertas: ${k.offers}</div>
    <div class="grid g3" style="gap:8px;margin-top:8px"><input id="rd-title" placeholder="Puesto"><input id="rd-emp" placeholder="Empresa"><input id="rd-co" placeholder="País"></div>
    <input id="rd-url" placeholder="URL original (opcional)" style="width:100%;margin-top:6px"><textarea id="rd-raw" rows="4" style="width:100%;margin-top:6px" placeholder="Pega aquí la descripción de la oferta (se trata como dato, no como instrucciones)"></textarea>
    <button class="btn" onclick="rdImport()">Importar y analizar</button><div style="margin-top:10px">${list}</div>${det}</div>`;
}

VIEWS.max = { title: "Max Professional", crumb: "Identidad privada · separada del negocio",
  async render() {
    const cards = CAR_CARDS.map(c => `<div class="card" style="padding:14px;cursor:pointer;border:${CAR.mode === c[0] ? "2px solid var(--accent,#2dd4ff)" : "1px solid transparent"}" onclick="${CAR.sid ? `carSwitch('${c[0]}')` : `carStart('${c[0]}')`}">
        <div style="font-size:26px">${c[1]}</div><b>${c[2]}</b><div class="mut">${c[3]}</div>${CAR.mode === c[0] ? '<div style="margin-top:6px"><b>● ACTIVO</b></div>' : ""}</div>`).join("");
    let body = `<div class="card" style="padding:14px;margin-top:16px"><b>Detectar perfil por puesto</b>
      <div style="display:flex;gap:8px;margin-top:8px"><input id="car-pos" placeholder="p. ej. Software Developer, NDT Inspector, QA/QC…" style="flex:1"><button class="btn" onclick="carRoute()">Detectar</button></div>
      <div class="mut" style="margin-top:6px">La voz nunca decide la identidad. Si hay duda, el sistema te pregunta.</div></div>`;
    if (!CAR.sid) return `<div class="note">Sesión profesional <b>no iniciada</b>. Elige un perfil para abrirla: el modo Negocio no puede acceder a estos datos.</div><div class="grid g3" style="margin-top:12px">${cards}</div>${body}`;
    let facts = [], gp = { gaps: [], conflicts: [] };
    try { facts = await GET(`/api/career/session/${CAR.sid}/facts`); gp = await GET(`/api/career/session/${CAR.sid}/gaps`); }
    catch (e) { CAR.sid = null; return `<div class="note">La sesión caducó. Vuelve a elegir perfil.</div><div class="grid g3">${cards}</div>`; }
    const vis = { IT_PROFILE: ["IT", "SHARED"], NDT_PROFILE: ["NDT", "SHARED"], HYBRID_PROFILE: ["IT", "NDT", "SHARED"], GENERAL_PROFILE: ["SHARED"] }[CAR.mode] || ["SHARED"];
    const rows = facts.filter(f => vis.includes(f.profile)).map(f => `<div class="card" style="padding:10px;margin-bottom:6px"><span class="mut">[${f.profile} · ${esc(f.category || "")} · ${CAR_ST[f.status] || f.status}]</span><br>${esc(f.text)}<br>
      <span class="mut" style="font-size:12px">fuente: ${esc(f.source || "")}</span>
      ${f.status !== "CONFIRMED" ? `<div style="margin-top:6px"><button class="btn" onclick="carConfirm(${f.id},'CONFIRMED')">Confirmar</button> <button class="btn" onclick="carConfirm(${f.id},'REJECTED')">Es incorrecto</button></div>` : ""}</div>`).join("");
    const conf = gp.conflicts.map((c, i) => `<div class="card" style="padding:10px;margin-bottom:6px"><b>${esc(c.tema)}</b> · ${c.estado}<br>${esc(c.detalle)}<br><span class="mut">${esc(c.accion)}</span>
      ${c.resolucion ? `<div class="note">Tu resolución: <b>${esc(c.resolucion)}</b> ${esc(c.explicacion || "")}</div>` : ""}
      <div style="display:flex;gap:6px;margin-top:6px"><input id="res-${i}" placeholder="Valor correcto" style="flex:1"><input id="rex-${i}" placeholder="Explicación (opcional)" style="flex:1"><button class="btn" onclick="carResolve('${c.tema.replace(/'/g, "")}',${i})">Guardar</button></div></div>`).join("");
    const gap = gp.gaps.map(g => `<li>${esc(g)}</li>`).join("");
    const ask = CAR.route && CAR.route.ask ? `<div class="note">Perfil sugerido: <b>${CAR.mode}</b> (${esc(CAR.route.reason)}). Confírmalo o cámbialo arriba.</div>` : "";
    return `<div class="note" style="margin-bottom:12px">🔒 Sesión CAREER activa · perfil <b>${CAR.mode}</b> · <a href="#" onclick="POST('/api/career/session/${CAR.sid}/switch/GENERAL_PROFILE',{});CAR.mode='GENERAL_PROFILE';render();return false">perfil general</a> · <a href="#" onclick="DEL('/api/career/session/${CAR.sid}');CAR.sid=null;render();return false">cerrar sesión</a></div>${ask}
      <div class="grid g3">${cards}</div>${body}
      <div style="margin-top:16px">${await rdBlock()}</div>
      <div style="margin-top:16px">${ivBlock()}</div>
      <div class="grid g2" style="gap:16px;margin-top:16px"><div><h3>Datos del perfil (con procedencia)</h3>${rows}</div>
      <div><h3>Discrepancias entre tus CV (por resolver)</h3>${conf}<h3 style="margin-top:16px">Datos que faltan (no se inventan)</h3><ul>${gap}</ul></div></div>`;
  }
};
