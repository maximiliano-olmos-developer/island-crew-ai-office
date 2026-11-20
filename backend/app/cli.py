"""Comandos de mantenimiento sin interfaz: python -m app.cli backup|restore <nombre>|list|status"""
import json
import sys

from . import agents, automations, config, db, system


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "status"
    db.connect()
    agents.seed()
    automations.seed()
    if cmd == "backup":
        r = system.create_backup("script")
        print(f"Copia creada: {r['file']} ({r['size_mb']} MB)")
    elif cmd == "list":
        for b in system.list_backups():
            print(f"{b['name']}\t{b['size_mb']} MB")
    elif cmd == "restore":
        if len(argv) < 3:
            print("Uso: restore <nombre_de_copia>")
            return 2
        word = input("Se sustituirán los datos actuales. Escribe RESTAURAR para continuar: ").strip()
        r = system.restore_backup(argv[2], word)
        print(f"Restaurada {r['restored']} (copia previa guardada como {r['safety_copy']})")
    elif cmd in ("pbx-start", "pbx-stop", "pbx-status"):
        import asyncio
        from . import pbx
        from .main import owner_token
        pbx.seed_accounts()
        fn = {"pbx-start": lambda: pbx.start(owner_token()), "pbx-stop": pbx.stop, "pbx-status": lambda: pbx.status(force=True)}[cmd]
        st = asyncio.run(fn())
        print(f"Centralita: {st['state']} · IP {st.get('vm_ip')} · {st.get('asterisk_version') or ''} · AudioSocket {'sí' if st.get('audiosocket') else 'no'}")
        for e in st.get("endpoints", []):
            print(f"  {e['username']:5} {e['label']:30} {'REGISTRADO' if e['registered'] else 'sin registrar'}")
        if st.get("error"):
            print("  Aviso:", st["error"])
        return 0 if st["state"] == "CONNECTED" or cmd != "pbx-start" else 1
    elif cmd == "pbx-accounts":
        from . import pbx
        pbx.seed_accounts()
        for a in pbx.accounts():
            print(f"{a['username']}\t{a['password']}\t{a['label']}")
    elif cmd == "status":
        print(json.dumps({"version": config.VERSION, "db": str(config.DB_PATH),
                          "agents": db.scalar("SELECT COUNT(*) FROM agents"),
                          "tasks": {r["status"]: r["n"] for r in db.query("SELECT status, COUNT(*) n FROM tasks GROUP BY status")},
                          "hardware": system.hardware(), "metrics": system.metrics()}, ensure_ascii=False, indent=2))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
