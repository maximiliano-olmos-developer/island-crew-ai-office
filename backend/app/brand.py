"""Marca e identidad por INSTALACIÓN (White Label, Fase 2). Se guarda en <carpeta de datos>/brand.json, así viaja con los datos y cada instalación
tiene la suya. Sin archivo = valores de Island Crew (compatibilidad total). Todo se valida; un archivo roto vuelve a los valores por defecto."""
import json
import re
from pathlib import Path
from typing import Any, Dict, List

from . import config

DEFAULT: Dict[str, Any] = {
    "company_name": "Island Crew", "brand_title": "ISLAND CREW IA", "brand_subtitle": "CALL CENTER SOFTWARE AND HARDWARE", "tagline": "Your island. Your workflow. Your crew.",
    "welcome": "", "business_description": "",
    "primary": "#278cff", "secondary": "#00d5ff", "accent": "#ffc928",
    "languages": ["es", "en", "de"], "contact_email": "", "contact_phone": "", "business_hours": "", "timezone": "",
    "show_powered_by": False, "powered_by_text": "",
}
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
LANGS = {"es", "en", "de", "it", "fr", "pt", "ca"}
MAXLEN = {"company_name": 60, "brand_title": 40, "brand_subtitle": 40, "tagline": 100, "welcome": 240, "business_description": 1200,
          "contact_email": 120, "contact_phone": 40, "business_hours": 160, "timezone": 60, "powered_by_text": 80}
FILE = lambda: config.DATA_DIR / "brand.json"  # noqa: E731
LOGO_DIR = lambda: config.DATA_DIR / "brand"  # noqa: E731
LOGO_TYPES = {b"\x89PNG\r\n\x1a\n": "png", b"\xff\xd8\xff": "jpg", b"RIFF": "webp"}  # sin SVG: puede llevar scripts


def validate(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("configuración de marca inválida")
    out = dict(DEFAULT)
    for k, v in data.items():
        if k not in DEFAULT:
            raise ValueError(f"campo desconocido: {k}")
        if k in MAXLEN:
            if not isinstance(v, str) or len(v) > MAXLEN[k] or re.search(r"[<>]", v):
                raise ValueError(f"«{k}» no es válido (texto sin < >, máx. {MAXLEN[k]} caracteres)")
            out[k] = v.strip()
        elif k in ("primary", "secondary", "accent"):
            if not isinstance(v, str) or not HEX.match(v):
                raise ValueError(f"«{k}» debe ser un color #RRGGBB")
            out[k] = v.lower()
        elif k == "languages":
            if not isinstance(v, list) or not v or any(x not in LANGS for x in v):
                raise ValueError("idiomas no válidos")
            out[k] = list(dict.fromkeys(v))
        elif k == "show_powered_by":
            out[k] = bool(v)
    if not out["company_name"]:
        raise ValueError("el nombre de la empresa es obligatorio")
    if "@" not in out["contact_email"] and out["contact_email"]:
        raise ValueError("email de contacto inválido")
    return out


def load() -> Dict[str, Any]:
    p = FILE()
    if not p.exists():
        return dict(DEFAULT)
    try:
        return validate(json.loads(p.read_text(encoding="utf-8")))
    except (ValueError, OSError):
        return dict(DEFAULT)  # archivo roto o manipulado: nunca dejar la app sin marca


def save(data: Dict[str, Any]) -> Dict[str, Any]:
    merged = {**load(), **data}
    v = validate(merged)
    FILE().write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")
    return v


def name() -> str:
    return load()["company_name"]


def is_default() -> bool:
    return name() == DEFAULT["company_name"]


def t(text: str) -> str:
    """Sustituye el nombre de Island Crew por el de la empresa en textos de cara al público."""
    n = name()
    return text if n == DEFAULT["company_name"] else text.replace("Island Crew", n).replace("ISLAND CREW", n.upper())


def logo_path() -> Path:
    for ext in ("png", "jpg", "webp"):
        p = LOGO_DIR() / f"logo.{ext}"
        if p.exists():
            return p
    return config.ROOT / "frontend" / "assets" / "icon_128.png"


def set_logo(content: bytes) -> str:
    if not content or len(content) > 1_000_000:
        raise ValueError("el logo debe pesar menos de 1 MB")
    ext = next((e for sig, e in LOGO_TYPES.items() if content.startswith(sig)), None)
    if ext == "webp" and content[8:12] != b"WEBP":
        ext = None
    if not ext:
        raise ValueError("formato no admitido: usa PNG, JPG o WebP")
    LOGO_DIR().mkdir(parents=True, exist_ok=True)
    for old in LOGO_DIR().glob("logo.*"):
        old.unlink()
    (LOGO_DIR() / f"logo.{ext}").write_bytes(content)
    return ext


def public() -> Dict[str, Any]:
    return {**load(), "is_default": is_default(), "has_logo": any(LOGO_DIR().glob("logo.*")) if LOGO_DIR().exists() else False}


def readiness() -> List[str]:
    """Avisos honestos de lo que falta para entregar la instalación a otra empresa."""
    b, w = load(), []
    if is_default():
        return ["Aún se usa la marca de Island Crew."]
    for k, label in (("business_description", "descripción del negocio"), ("contact_email", "email de contacto"), ("contact_phone", "teléfono"), ("business_hours", "horario")):
        if not b[k]:
            w.append(f"Falta {label}: el asistente no la inventará.")
    w.append("Los departamentos y agentes son la plantilla de Island Crew: revisa sus instrucciones y el catálogo/precios en Clientes y ventas antes de entregar.")
    return w
