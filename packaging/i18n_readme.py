# Banners animados en 7 idiomas + barra de idiomas + páginas resumen por idioma.
# Uso (desde la raíz del repositorio): python3 <carpeta>/i18n_readme.py <clave-del-repo>
import os, re, sys, urllib.parse as up
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import readme_kit as K
from i18n_data import R, LANGS, COMMON, LI

FLAG = {"en": "🇬🇧", "es": "🇪🇸", "de": "🇩🇪", "pt": "🇵🇹", "zh": "🇨🇳", "pl": "🇵🇱", "ru": "🇷🇺"}


def files_for(cfg):
    return {l: cfg["files"].get(l, f"README.{l}.md") for l, _ in LANGS}


def lang_bar(cur, files):
    out = []
    for l, name in LANGS:
        col = "00D9FF" if l == cur else "161B22"
        out.append(f'<a href="{files[l]}"><img src="https://img.shields.io/badge/{up.quote(FLAG[l] + " " + name, safe="")}-{col}?style=for-the-badge&labelColor=07132D" alt="{name}"></a>')
    return '<p>' + " ".join(out) + '</p>'


def hero_tag(cfg, l):
    return f'<img src="{cfg["ui"]}/hero-{l}.svg" alt="{" ".join(cfg["title"])}" width="100%">'


def anim_tag(cfg):
    return f'<img src="{cfg["anim"]}" alt="{" ".join(cfg["title"])}" width="100%">' if cfg.get("anim") else ""


def compact(key, cfg, l, files):
    t = cfg["t"][l]; c = COMMON[l]
    full = " · ".join(f'[{FLAG[x]} {n}]({files[x]})' for x, n in LANGS if x in cfg["files"])
    o = ['<div align="center">\n', lang_bar(l, files) + "\n", hero_tag(cfg, l) + "\n", f"<h3>{t['tag']}</h3>\n",
         f'<img src="{cfg["ui"]}/pulse.svg" alt="" width="100%">\n', "</div>\n",
         f"\n## ✨ {c['feat']}\n", "\n".join(f"- {b}" for b in t["b"]) + "\n",
         ('\n<div align="center">' + anim_tag(cfg) + '</div>\n') if cfg.get("anim") else "",
         f"\n## 🔗 {c['links']}\n", "\n".join(f"- [{a}]({u})" for a, u in cfg["links"]) + "\n",
         f"\n> {c['note']} {full}\n",
         f'\n<img src="{cfg["ui"]}/pulse.svg" alt="" width="100%">\n\n<div align="center">\n\n{c["by"]} **[Maximiliano Olmos Sánchez]({LI})** · Island Crew Marketing<br>\n**hola@islandcrew.es** · <b>{c["made"]}</b>\n\n</div>\n']
    return "\n".join(o)


def run(key):
    cfg = R[key]; files = files_for(cfg)
    K.OUT = cfg["ui"]; K.pulse()
    for l, _ in LANGS:
        t = cfg["t"][l]
        K.hero_banner(f"hero-{l}.svg", cfg["imgs"], cfg["title"], t["s"], t["c"], kicker=t["k"], eq=cfg.get("eq", False), mascot=cfg.get("mascot"))
    for l, f in cfg["files"].items():
        s = open(f, encoding="utf-8").read()
        bar = lang_bar(l, files)
        if re.search(r'<p>\U0001F310.*?</p>', s, re.S):
            s = re.sub(r'<p>\U0001F310.*?</p>', lambda m: bar, s, count=1, flags=re.S)
        elif 'alt="Русский"></a>' in s:
            s = re.sub(r'<p><a href="README[^\n]*Русский"></a></p>', lambda m: bar, s, count=1)
        else:
            s = '<div align="center">\n\n' + bar + '\n\n</div>\n\n' + s
        if f'hero-{l}.svg' not in s:
            if cfg.get("insert"):
                s = re.sub(cfg["banner_re"], lambda m: hero_tag(cfg, l) + "\n\n", s, count=1)
            else:
                s, n = re.subn(cfg["banner_re"], lambda m: hero_tag(cfg, l), s, count=1)
                if not n: print("  aviso: banner no encontrado en", f)
        if cfg.get("anim"):
            s = s.replace("\n\n" + anim_tag(cfg), "").replace('<div align="center">' + anim_tag(cfg) + '</div>\n\n', "")
            secs = list(re.finditer(r'(?:<a id="[^"]*"></a>\n\n)?<img src="' + re.escape(cfg["ui"]) + r'/section-' + l + r'-\d+\.svg"', s))
            if secs:
                m = secs[len(secs) // 2]
                s = s[:m.start()] + '<div align="center">' + anim_tag(cfg) + '</div>\n\n' + s[m.start():]
        open(f, "w", encoding="utf-8").write(s)
    for l, _ in LANGS:
        if l not in cfg["files"]:
            open(files[l], "w", encoding="utf-8").write(compact(key, cfg, l, files))
    print(key, "→ banners y páginas en", len(LANGS), "idiomas")


if __name__ == "__main__":
    run(sys.argv[1])
