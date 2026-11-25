/* Traducción de la interfaz: español (original), inglés y alemán.
   Los textos están escritos en español en el código; aquí se sustituyen al vuelo con los diccionarios /static/i18n/en.json y de.json
   (frases enteras o trozos). Se recuerda el original para poder volver a español, y se vigilan los cambios de la pantalla. */
(function () {
  "use strict";
  const LANGS = ["es", "en", "de"];
  const QLANG = (() => { try { return new URLSearchParams(location.search).get("lang"); } catch (e) { return null; } })();
  let lang = "es", re = null, dict = {}, obs = null;
  const orig = new WeakMap();           // nodo de texto → { es, tr }
  const attrOrig = new WeakMap();       // elemento → { attr: { es, tr } }
  const ATTRS = ["title", "placeholder", "aria-label", "alt"];
  const SKIP = new Set(["SCRIPT", "STYLE", "TEXTAREA", "CODE", "PRE"]);

  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  function build() {
    const keys = Object.keys(dict).filter((k) => dict[k] && dict[k] !== k).sort((a, b) => b.length - a.length);
    re = keys.length ? new RegExp("(?<![\\p{L}\\p{N}])(" + keys.map(esc).join("|") + ")(?![\\p{L}\\p{N}])", "gu") : null;
  }
  function tr(s) {
    if (!re || !s || !/\S/.test(s)) return s;
    re.lastIndex = 0;
    const lead = s.match(/^\s*/)[0], trail = s.match(/\s*$/)[0];
    return lead + s.trim().replace(re, (m) => dict[m] || m) + trail;
  }
  function doText(n) {
    const rec = orig.get(n);
    let es = n.nodeValue;
    if (rec && n.nodeValue === rec.tr) es = rec.es;   // lo que hay es nuestra traducción: se parte del original
    if (lang === "es") { if (rec && n.nodeValue === rec.tr) n.nodeValue = rec.es; orig.delete(n); return; }
    const t = tr(es);
    orig.set(n, { es, tr: t });
    if (t !== n.nodeValue) n.nodeValue = t;
  }
  function doAttrs(el) {
    let rec = attrOrig.get(el);
    for (const a of ATTRS) {
      if (!el.hasAttribute || !el.hasAttribute(a)) continue;
      const cur = el.getAttribute(a);
      const r = rec && rec[a];
      let es = r && cur === r.tr ? r.es : cur;
      if (lang === "es") { if (r && cur === r.tr) el.setAttribute(a, r.es); continue; }
      const t = tr(es);
      if (!rec) { rec = {}; attrOrig.set(el, rec); }
      rec[a] = { es, tr: t };
      if (t !== cur) el.setAttribute(a, t);
    }
  }
  function walk(root) {
    if (!root) return;
    if (root.nodeType === 3) { if (!SKIP.has(root.parentNode && root.parentNode.tagName)) doText(root); return; }
    if (root.nodeType !== 1 || SKIP.has(root.tagName)) return;
    doAttrs(root);
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {
      acceptNode: (n) => (n.nodeType === 1 && SKIP.has(n.tagName)) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT });
    let n; while ((n = w.nextNode())) { if (n.nodeType === 3) doText(n); else doAttrs(n); }
  }
  function observe() {
    if (obs) obs.disconnect();
    obs = new MutationObserver((muts) => {
      obs.disconnect();
      try {
        for (const m of muts) {
          if (m.type === "characterData") walk(m.target);
          else if (m.type === "attributes") doAttrs(m.target);
          else m.addedNodes.forEach(walk);
        }
      } finally { start(); }
    });
    start();
  }
  function start() { obs.observe(document.documentElement, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS }); }

  async function setLang(l, save) {
    if (!LANGS.includes(l)) l = "es";
    if (l !== "es") {
      try { dict = await (await fetch(`/static/i18n/${l}.json?v=${Date.now()}`)).json(); } catch (e) { dict = {}; }
    } else dict = {};
    lang = l; build();
    document.documentElement.lang = l;
    if (save) { try { localStorage.setItem("ico_lang", l); } catch (e) { /* */ } }
    const sel = document.getElementById("langsel"); if (sel) sel.value = l;
    if (obs) obs.disconnect();
    walk(document.body);
    observe();
    document.title = (window.BRAND ? BRAND.brand_title + " " + BRAND.brand_subtitle : "ISLAND CREW AI OFFICE");
  }
  window.I18N = { set: (l) => setLang(l, true), get: () => lang, t: (s) => tr(s) };
  window.t = (s) => tr(s);

  document.addEventListener("DOMContentLoaded", () => {
    let l = "es"; try { l = QLANG || localStorage.getItem("ico_lang") || "es"; } catch (e) { /* */ }
    const sel = document.getElementById("langsel");
    if (sel) sel.addEventListener("change", () => setLang(sel.value, true));
    setLang(l, false);
  });
})();
