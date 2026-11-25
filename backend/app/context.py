"""Contexto de llamada e identidad/permisos (Fase 1). Lo decide la APLICACIÓN (agente de la extensión + configuración), nunca el modelo.
Reutiliza el sistema de herramientas por agente (agents.TOOLS/can_use) y solo añade un límite explícito y verificable.
Seguro por defecto: un contexto desconocido, mal formado o «personal» (inactivo en esta fase) NO tiene ningún permiso."""
import os
from dataclasses import dataclass
from typing import Any, Dict, FrozenSet, Optional

from . import agents, brand, db, events

PERSONAL_ENABLED = False  # el representante personal sigue INACTIVO: ninguna llamada externa puede llegar a información personal
DEPLOYMENT = os.environ.get("ICO_DEPLOYMENT", "island-crew")
BUSINESS_NAME = os.environ.get("ICO_BUSINESS_NAME", "Island Crew")

READS = ("public", "business_knowledge", "restricted_internal", "personal_professional")
ACTIONS = ("answer", "collect_info", "create_lead", "create_task", "offer_appointment", "notify", "transfer", "consult", "external_service")
# Herramienta del agente -> permiso. Lo que no esté aquí no concede nada.
TOOL_PERMS = {"transferir_llamada": "transfer", "consultar_especialista": "consult", "buscar_conocimiento": "read:business_knowledge"}
BASE_BUSINESS = ("read:public", "answer", "collect_info", "create_lead", "create_task", "notify")  # lo que ya hacían todos los agentes de negocio


class PermissionDenied(Exception):
    pass


@dataclass(frozen=True)
class CallContext:
    deployment: str
    business: str
    kind: str                      # "business" | "personal" | "denied"
    purpose: str
    agent_id: str
    department: str
    call_id: str
    language: Optional[str]
    permissions: FrozenSet[str]
    capabilities: FrozenSet[str]
    reason: str = ""

    def public(self) -> Dict[str, Any]:
        return {"deployment": self.deployment, "business": self.business, "kind": self.kind, "agent": self.agent_id, "department": self.department,
                "permissions": sorted(self.permissions), "reason": self.reason}


def _denied(reason: str, call_id: str = "", agent_id: str = "") -> CallContext:
    return CallContext(DEPLOYMENT, BUSINESS_NAME, "denied", "none", agent_id, "", call_id, None, frozenset(), frozenset(), reason)


def for_call(agent: Optional[Dict[str, Any]], call: Optional[Dict[str, Any]], kind: str = "business") -> CallContext:
    """Contexto nuevo en cada turno, derivado solo del agente de la extensión y de la configuración. Nunca hereda permisos de otra llamada ni del texto."""
    try:
        if not agent or not call or not agent.get("id") or not agent.get("department") or not call.get("id"):
            return _denied("contexto incompleto")
        if kind != "business":
            return _denied("el perfil personal está inactivo" if kind == "personal" and not PERSONAL_ENABLED else "perfil desconocido", call["id"], agent["id"])
        tools = frozenset(t for t in (agent.get("tools") and db.jload(agent["tools"], []) or []) if agents.can_use(agent, t))
        perms = set(BASE_BUSINESS) | {TOOL_PERMS[t] for t in tools if t in TOOL_PERMS}
        lang = ((call.get("metrics") or {}).get("convo") or {}).get("lang")
        return CallContext(DEPLOYMENT, brand.name(), "business", "inbound_call", agent["id"], agent["department"], call["id"], lang, frozenset(perms), tools)
    except Exception as e:  # noqa: BLE001 — ante cualquier fallo: sin permisos
        return _denied(f"error: {type(e).__name__}")


def allowed(ctx: Optional[CallContext], perm: str) -> bool:
    ok = bool(ctx) and ctx.kind == "business" and perm in ctx.permissions
    if not ok and ctx is not None:
        try:
            events.emit("permission.denied", agent=ctx.agent_id, details={"perm": perm, "kind": ctx.kind, "call": ctx.call_id}, outcome="denied")
        except Exception:  # noqa: BLE001
            pass
    return ok


def authorize(ctx: Optional[CallContext], perm: str) -> None:
    if not allowed(ctx, perm):
        raise PermissionDenied(perm)
