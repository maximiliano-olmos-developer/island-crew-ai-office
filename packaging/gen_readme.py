# Genera README.md (EN), README.es.md (ES) y README.de.md (DE). Uso: python3 packaging/gen_readme.py
REL = "https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/tag/v1.3.0"
DIR = "https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/"
FILES = {"en": "README.md", "es": "README.es.md", "de": "README.de.md"}
ROWS = [("📞", "Recepción", "Reception", "Empfang", 100, 1), ("🏛️", "Dirección", "Management", "Geschäftsleitung", 101, 2),
        ("📈", "Ventas", "Sales", "Vertrieb", 200, 5), ("🛟", "Atención al cliente", "Support", "Kundenservice", 300, 5),
        ("📣", "Marketing", "Marketing", "Marketing", 400, 7), ("📱", "Redes sociales", "Social media", "Soziale Medien", 410, 1),
        ("🎯", "Publicidad", "Ads", "Werbung", 420, 1), ("🎨", "Diseño y marca", "Design & brand", "Design & Marke", 430, 1),
        ("🎬", "Vídeo y audiovisual", "Video", "Video", 440, 1), ("💻", "Desarrollo", "Development", "Entwicklung", 500, 7),
        ("🌐", "Web y soluciones digitales", "Web", "Web & Digitales", 510, 1), ("🔬", "Investigación", "Research", "Forschung", 600, 5),
        ("📋", "Administración", "Admin", "Verwaltung", 700, 4), ("👥", "Recursos humanos", "HR", "Personal", 800, 4),
        ("💰", "Finanzas", "Finance", "Finanzen", 900, 4), ("⚙️", "Operaciones", "Operations", "Betrieb", 950, 4)]
IDX = {"es": 1, "en": 2, "de": 3}
SHOTS = ["ui-crew-command", "ui-conocimiento", "ui-ceo", "ui-monitor", "ui-seguridad", "ui-oficina-virtual"]

T = {
"es": dict(
 tag="Tu oficina virtual de IA y centralita telefónica con recepcionista de voz — en tu propio Mac.",
 banner="banner-es.jpg", bcap="Imagen promocional conceptual: pantallas y cifras ilustrativas.",
 nav=["Qué es", "Cómo funciona", "Hardware", "Capturas", "Descargas", "Centralita", "Estado"],
 what_h="¿Qué es?",
 what="**Island Crew IA CALL CENTER SOFTWARE AND HARDWARE** es un software que convierte tu ordenador en una **oficina virtual con inteligencia artificial** y en una **centralita telefónica con recepcionista de voz**. Una CEO IA y un orquestador reciben tus instrucciones y las reparten entre **16 departamentos y 53 agentes**; los agentes trabajan, se piden ayuda, sus entregables se verifican y todo queda registrado. Además, **Maya** (extensión 100) atiende las llamadas, entiende lo que necesita quien llama y lo pasa al especialista adecuado.",
 hi=["🏢 **Oficina completa**: CEO, orquestador, tareas, proyectos, memoria y conocimiento.", "📞 **Centralita real** (Asterisk) con softphone y agentes de voz con transferencias.", "🔒 **Local y privada**: los datos viven en tu equipo; parada de emergencia y auditoría.", "🗣️ **Voz en español, inglés y alemán** con respuesta en streaming.", "💶 **Software gratuito**: la nube usa planes gratuitos con límites."],
 how_h="Cómo funciona", how_in="1️⃣ Llama alguien", how_ai="2️⃣ Maya escucha y entiende", how_do="3️⃣ El agente adecuado resuelve",
 how_t=["Una persona llama (hoy, por softphone interno).", "Maya transcribe, razona y responde con voz natural en el idioma de quien llama.", "Si hace falta, transfiere a un agente especialista con un resumen; lo no resuelto se convierte en tarea."],
 seq=("Llamante", "Asterisk", "Maya", "Agente del departamento", "Llama a la ext. 100", "Audio en tiempo real (AudioSocket)", "Voz → texto → IA → voz", "Responde con voz natural", "Transfiere con resumen", "Continúa la llamada"),
 pie="53 agentes por departamento",
 hw_h="🔌 Próximamente: el hardware", hw_badge="PRÓXIMAMENTE",
 hw="Estamos diseñando una **caja Island Crew AI Call Center**: un equipo dedicado, siempre encendido, que lleva la centralita y a Maya sin depender de tu ordenador, con entrada para **SIM y SIP** para recibir llamadas de teléfonos externos. Está en **fase de diseño**: la imagen es un concepto, todavía no hay unidades ni precio.",
 hw_cap="Concepto del hardware Island Crew (no es un producto disponible).",
 st_h="Funciones y estado", st_cols="| Función | Estado |\n|---|---|", st_leg="✅ disponible · 🟡 parcial · 🔜 en desarrollo / planificado",
 st=[("Recepción de llamadas (interna)", "✅"), ("Agente IA Maya (ES / EN)", "✅"), ("Alemán en llamada real", "🟡 probado solo con voces sintéticas"), ("Informes y trazabilidad (registro, informes diarios)", "🟡"), ("Cumplimiento RGPD (avisos de grabación, retención)", "🟡 revisión legal pendiente"), ("Emails con el resumen de la llamada", "🟡 listo; el envío necesita configurar tu correo SMTP"), ("Agenda y citas (con invitación .ics)", "🟡 se registran al colgar la llamada"), ("Llamadas desde teléfonos externos (SIM / SIP)", "🔜"), ("Sincronización en la nube", "🔜"), ("Hardware Island Crew", "🔜 concepto")],
 road=["✅ Ahora|Oficina · 53 agentes · centralita interna · Maya ES/EN · instaladores Mac y Windows", "🔜 Siguiente|Citas en vivo durante la llamada · número SIP para llamadas externas", "🔜 Hardware|Caja Island Crew con SIM/SIP", "🔜 Después|Revisión RGPD · sincronización en la nube · versión empresa"],
 shh="Capturas", shcap=["Crew Command: el panel de mando", "Conocimiento: documentos que los agentes citan", "CEO: chat que crea y reparte proyectos", "Monitor del sistema: CPU, RAM, modelos y servicios", "Seguridad: parada de emergencia y permisos", "Oficina virtual: departamentos y agentes"],
 dl_h="Descargas", dl_t="Versión **1.3.0**. El repositorio es privado: necesitas acceso para descargar.", dl_mac="Mac (chip Apple)", dl_win="Windows 10/11",
 dl_w="⚠️ **Windows está sin probar en un PC real** y no incluye la centralita. Los instaladores no están firmados: macOS y Windows pueden avisar de «desarrollador no verificado».",
 pbx_h="Cómo está construida la centralita",
 pbx="Asterisk **no corre de forma nativa y fiable en macOS**, así que vive en una **VM Linux ligera (Colima, 2 CPU · 2 GB)** en el mismo Mac. La oficina (FastAPI) corre en el Mac y Asterisk le habla por HTTP (registro y enrutado) y por **AudioSocket** (audio en tiempo real).",
 pbxl=["**Asterisk 20** con PJSIP, colas, buzón de voz y grabación opcional.", "**Red vzNAT**: el softphone del Mac habla directo con la VM, sin reenvío de puertos UDP.", "**AudioSocket** en lugar de un motor de voz extra: el cerebro y las transferencias ya son de la oficina.", "**Cada departamento** tiene cola de personas; si nadie contesta en 25 s, atiende su **agente de voz IA**."],
 mer=("Softphone (Mac)", "Máquina virtual Linux", "Oficina (FastAPI)", "Servidor AudioSocket", "registro y enrutado", "audio 8 kHz", "voz→texto→IA→voz"),
 numh="Plan de numeración", num="| Ext. | Destino |\n|---|---|\n| 100 | Recepción (Maya) |\n| 101 | Dirección |\n| 200–950 | Departamentos |\n| 0 | Una persona (softphone del propietario) |\n| 1001–1099 | Softphones |\n| *97 | Buzón de voz |",
 callh="Qué puede hacer un agente en una llamada", calll=["Transferir a otro agente IA con un resumen.", "Consultar a otro especialista sin transferir (máx. 3 por llamada).", "Pasar a una persona real si su softphone está conectado y en horario.", "Crear un brief con lo que dijo el cliente; lo desconocido queda «pendiente».", "Convertir lo no atendido en una tarea de seguimiento al colgar.", "Si el departamento no está disponible: toma mensaje y pide devolución."],
 test="`scripts/test_telephony.sh` ejecuta pruebas reales (A–I): registro SIP, llamada interna, recepción IA, transferencia, departamento no disponible, varias llamadas, IA caída, registro y reinicio. Nada se marca PASS por existir un archivo de configuración.",
 mayah="📞 Maya: la recepcionista de voz", maya_flow="Phone → Asterisk → AudioSocket (8 kHz PCM) → VAD → STT → LLM (streaming) → TTS → caller".replace("Phone", "Teléfono").replace("caller", "llamante"),
 mayal=["**STT**: Whisper (nube Groq, respaldo local MLX / faster-whisper), detección automática ES/EN/DE.", "**Cerebro**: modelos en la nube con rotación y respaldo local en Ollama.", "**Voz**: Kokoro / voces del sistema; la primera frase sale en streaming.", "**Robustez**: filtro de zumbidos, fin de turno, caché caliente del modelo.", "Maya conoce la web (islandcrew.es) y explica cómo subir el CV."],
 agh="🧑‍💼 Los 53 agentes por departamento", agcols="| Ext. | Departamento | Agentes |\n|---|---|---|", agtot="Total: 53 agentes. Maya (ext. 100) los transfiere con contexto.",
 insth="🚀 Instalación desde el código", inst="Abre **Terminal** y pega:", instl=["Voz (opcional): `bash scripts/install_voice.sh`", "Centralita: `bash scripts/install_telephony.sh` — ver `docs/TELEFONIA.md`"],
 useh="🖥️ Uso diario", use="Doble clic en el icono **Island Crew IA CALL CENTER SOFTWARE AND HARDWARE**. Al cerrar la ventana, la oficina se apaga de forma ordenada.",
 usec_h="| Acción | Comando |", usec=[("Arrancar (con ventana)", "scripts/start.sh"), ("Servicio 24/7", "scripts/start.sh --sin-ventana"), ("Apagar", "scripts/stop.sh"), ("Estado / salud", "scripts/status.sh"), ("Copia de seguridad", "scripts/backup.sh"), ("Pruebas automáticas", "scripts/test.sh"), ("Pruebas reales de la centralita", "scripts/test_telephony.sh")],
 usec_a="Dirección local: `http://127.0.0.1:8765` (solo accesible desde este equipo).",
 insideh="📦 Qué hay dentro", inside=["**Sede**: estado real de tareas, agentes, llamadas y salud.", "**CEO / Orquestador**: objetivos por departamento con dependencias e informe final.", "**Agentes y Departamentos**: plantilla editable, herramientas y permisos.", "**Tareas y Proyectos**: tablero, hitos, aprobaciones y memoria.", "**Chat interno** con la empresa, la CEO, un departamento o un agente.", "**Conocimiento**: PDF/DOCX/TXT/MD con búsqueda y citas.", "**Memoria** por empresa, agente, cliente y proyecto.", "**Automatizaciones** e informes diarios/semanales.", "**Seguridad**: parada de emergencia, límites, permisos y auditoría."],
 stath="🧭 Limitaciones honestas", statl=["Las llamadas desde teléfonos externos requieren un operador SIP de pago y un número (ver `docs/TELEFONIA.md`); no está configurado.", "El alemán solo se probó con voces sintéticas.", "Maya aún no envía emails ni agenda citas.", "El instalador de Windows no está probado en un PC real; en Windows no hay centralita.", "Revisión legal pendiente de un componente de voz (espeak-ng, GPL-3.0) antes de distribuir comercialmente."],
 costh="💶 Costes", cost="Software 0 €; solo electricidad. La nube (Groq) usa su plan gratuito con límites. Un número público tendría coste del operador.",
 docsh="📚 Documentación", foot="Tu isla. Tu oficina. Tu crew."),
"en": dict(
 tag="Your AI virtual office and phone switchboard with a voice receptionist — on your own computer.",
 banner="banner-en.jpg", bcap="Conceptual promotional image: screens and figures are illustrative.",
 nav=["What is it", "How it works", "Hardware", "Screenshots", "Downloads", "Switchboard", "Status"],
 what_h="What is it?",
 what="**Island Crew IA CALL CENTER SOFTWARE AND HARDWARE** turns your computer into an **AI-powered virtual office** and a **phone switchboard with a voice receptionist**. An AI CEO and an orchestrator take your instructions and split them across **16 departments and 53 agents**; the agents work, ask each other for help, their deliverables are verified and everything is logged. On top of that, **Maya** (extension 100) answers calls, understands what the caller needs and passes them to the right specialist.",
 hi=["🏢 **Full office**: CEO, orchestrator, tasks, projects, memory and knowledge.", "📞 **Real PBX** (Asterisk) with softphone and voice agents with transfers.", "🔒 **Local and private**: data lives on your machine; emergency stop and audit log.", "🗣️ **Voice in Spanish, English and German** with streaming replies.", "💶 **Free software**: the cloud uses free tiers with limits."],
 how_h="How it works", how_in="1️⃣ Someone calls", how_ai="2️⃣ Maya listens and understands", how_do="3️⃣ The right agent solves it",
 how_t=["A person calls (today, via the internal softphone).", "Maya transcribes, reasons and answers in a natural voice, in the caller's language.", "If needed she transfers to a specialist agent with a summary; anything unresolved becomes a task."],
 seq=("Caller", "Asterisk", "Maya", "Department agent", "Calls ext. 100", "Real-time audio (AudioSocket)", "Voice → text → AI → voice", "Replies in a natural voice", "Transfers with a summary", "Continues the call"),
 pie="53 agents by department",
 hw_h="🔌 Coming soon: the hardware", hw_badge="COMING SOON",
 hw="We are designing an **Island Crew AI Call Center box**: a dedicated, always-on device that runs the switchboard and Maya without depending on your computer, with **SIM and SIP** support to receive calls from external phones. It is in the **design phase**: the picture is a concept, there are no units or price yet.",
 hw_cap="Island Crew hardware concept (not an available product).",
 st_h="Features and status", st_cols="| Feature | Status |\n|---|---|", st_leg="✅ available · 🟡 partial · 🔜 in development / planned",
 st=[("Call reception (internal)", "✅"), ("AI agent Maya (ES / EN)", "✅"), ("German in a real call", "🟡 tested only with synthetic voices"), ("Reports and traceability (call log, daily reports)", "🟡"), ("GDPR compliance (recording notices, retention)", "🟡 legal review pending"), ("Emails with the call summary", "🟡 ready; sending needs your SMTP mailbox configured"), ("Schedule and appointments (.ics invitations)", "🟡 booked after the call ends"), ("Calls from external phones (SIM / SIP)", "🔜"), ("Cloud sync", "🔜"), ("Island Crew hardware", "🔜 concept")],
 road=["✅ Now|Office · 53 agents · internal PBX · Maya ES/EN · Mac and Windows installers", "🔜 Next|Live appointments during the call · SIP number for external calls", "🔜 Hardware|Island Crew box with SIM/SIP", "🔜 Later|GDPR review · cloud sync · business edition"],
 shh="Screenshots", shcap=["Crew Command: the control panel", "Knowledge: documents agents cite", "CEO: chat that creates and assigns projects", "System monitor: CPU, RAM, models and services", "Security: emergency stop and permissions", "Virtual office: departments and agents"],
 dl_h="Downloads", dl_t="Version **1.3.0**. The repository is private: you need access to download.", dl_mac="Mac (Apple silicon)", dl_win="Windows 10/11",
 dl_w="⚠️ **Windows is untested on a real PC** and does not include the PBX. Installers are unsigned: macOS and Windows may warn about an \"unverified developer\".",
 pbx_h="How the PBX is built",
 pbx="Asterisk **does not run natively or reliably on macOS**, so it lives in a **lightweight Linux VM (Colima, 2 CPU · 2 GB)** on the same Mac. The office (FastAPI) runs on the Mac and Asterisk talks to it over HTTP (registration and routing) and **AudioSocket** (real-time audio).",
 pbxl=["**Asterisk 20** with PJSIP, queues, voicemail and optional recording.", "**vzNAT network**: the Mac softphone talks straight to the VM, no UDP port forwarding.", "**AudioSocket** instead of an extra voice engine: the brain and transfers already live in the office.", "**Each department** has a human queue; if nobody answers in 25 s, its **AI voice agent** takes over."],
 mer=("Softphone (Mac)", "Linux VM", "Office (FastAPI)", "AudioSocket server", "registration and routing", "8 kHz audio", "voice→text→AI→voice"),
 numh="Numbering plan", num="| Ext. | Destination |\n|---|---|\n| 100 | Reception (Maya) |\n| 101 | Management |\n| 200–950 | Departments |\n| 0 | A person (owner softphone) |\n| 1001–1099 | Softphones |\n| *97 | Voicemail |",
 callh="What an agent can do during a call", calll=["Transfer to another AI agent with a summary.", "Consult another specialist without transferring (max. 3 per call).", "Hand over to a real person if their softphone is online and in hours.", "Create a brief from what the client said; unknowns stay \"pending\".", "Turn unattended needs into a follow-up task at hang-up.", "If the department is unavailable: take a message and ask for a callback."],
 test="`scripts/test_telephony.sh` runs real tests (A–I): SIP registration, internal call, AI reception, transfer, unavailable department, simultaneous calls, AI down, call log and restart. Nothing is marked PASS just because a config file exists.",
 mayah="📞 Maya: the voice receptionist", maya_flow="Phone → Asterisk → AudioSocket (8 kHz PCM) → VAD → STT → LLM (streaming) → TTS → caller",
 mayal=["**STT**: Whisper (Groq cloud, local MLX / faster-whisper fallback), automatic ES/EN/DE detection.", "**Brain**: cloud models with rotation and a local Ollama fallback.", "**Voice**: Kokoro / system voices; the first sentence is streamed.", "**Robustness**: hum filtering, end-of-turn detection, warm model cache.", "Maya knows the website (islandcrew.es) and explains how to upload a CV."],
 agh="🧑‍💼 The 53 agents by department", agcols="| Ext. | Department | Agents |\n|---|---|---|", agtot="Total: 53 agents. Maya (ext. 100) transfers calls with context.",
 insth="🚀 Install from source", inst="Open **Terminal** and paste:", instl=["Voice (optional): `bash scripts/install_voice.sh`", "PBX: `bash scripts/install_telephony.sh` — see `docs/TELEFONIA.md`"],
 useh="🖥️ Daily use", use="Double-click the **Island Crew IA CALL CENTER SOFTWARE AND HARDWARE** icon. Closing the window shuts the office down cleanly.",
 usec_h="| Action | Command |", usec=[("Start (with window)", "scripts/start.sh"), ("Run as 24/7 service", "scripts/start.sh --sin-ventana"), ("Stop", "scripts/stop.sh"), ("Status / health", "scripts/status.sh"), ("Backup", "scripts/backup.sh"), ("Automated tests", "scripts/test.sh"), ("Real PBX tests", "scripts/test_telephony.sh")],
 usec_a="Local address: `http://127.0.0.1:8765` (reachable only from this machine).",
 insideh="📦 What's inside", inside=["**HQ**: real status of tasks, agents, calls and health.", "**CEO / Orchestrator**: goals per department with dependencies and a final report.", "**Agents & Departments**: editable roster, tools and permissions.", "**Tasks & Projects**: board, milestones, approvals and memory.", "**Internal chat** with the company, the CEO, a department or an agent.", "**Knowledge**: PDF/DOCX/TXT/MD with search and citations.", "**Memory** per company, agent, client and project.", "**Automations** and daily/weekly reports.", "**Security**: emergency stop, limits, permissions and audit log."],
 stath="🧭 Honest limitations", statl=["Calls from external phones require a paid SIP provider and a number (see `docs/TELEFONIA.md`); not configured.", "German was only tested with synthetic voices.", "Maya does not yet send emails or schedule appointments.", "The Windows installer is untested on a real PC; Windows has no PBX.", "Legal review pending for a voice component (espeak-ng, GPL-3.0) before commercial distribution."],
 costh="💶 Costs", cost="Software €0; electricity only. The cloud (Groq) uses its free tier with limits. A public phone number would carry carrier costs.",
 docsh="📚 Documentation", foot="Your island. Your workflow. Your crew."),
"de": dict(
 tag="Dein virtuelles KI-Büro und deine Telefonanlage mit Sprach-Rezeption — auf deinem eigenen Computer.",
 banner="banner-en.jpg", bcap="Konzeptbild: Bildschirme und Zahlen sind nur zur Illustration.",
 nav=["Was ist das", "So funktioniert es", "Hardware", "Screenshots", "Downloads", "Telefonanlage", "Status"],
 what_h="Was ist das?",
 what="**Island Crew IA CALL CENTER SOFTWARE AND HARDWARE** macht aus deinem Computer ein **virtuelles Büro mit künstlicher Intelligenz** und eine **Telefonanlage mit Sprach-Rezeption**. Eine KI-Chefin und ein Orchestrator nehmen deine Anweisungen entgegen und verteilen sie auf **16 Abteilungen und 53 Agenten**; die Agenten arbeiten, bitten sich gegenseitig um Hilfe, ihre Ergebnisse werden geprüft und alles wird protokolliert. Zusätzlich nimmt **Maya** (Durchwahl 100) Anrufe an, versteht das Anliegen und leitet an die passende Fachkraft weiter.",
 hi=["🏢 **Komplettes Büro**: CEO, Orchestrator, Aufgaben, Projekte, Gedächtnis und Wissen.", "📞 **Echte Telefonanlage** (Asterisk) mit Softphone und Sprachagenten mit Weiterleitung.", "🔒 **Lokal und privat**: Die Daten bleiben auf deinem Gerät; Notfall-Stopp und Prüfprotokoll.", "🗣️ **Sprache auf Spanisch, Englisch und Deutsch** mit Streaming-Antworten.", "💶 **Kostenlose Software**: Die Cloud nutzt kostenlose Tarife mit Limits."],
 how_h="So funktioniert es", how_in="1️⃣ Jemand ruft an", how_ai="2️⃣ Maya hört zu und versteht", how_do="3️⃣ Der passende Agent löst es",
 how_t=["Eine Person ruft an (heute über das interne Softphone).", "Maya transkribiert, denkt nach und antwortet mit natürlicher Stimme in der Sprache des Anrufers.", "Bei Bedarf leitet sie mit Zusammenfassung an einen Fachagenten weiter; Ungelöstes wird zur Aufgabe."],
 seq=("Anrufer", "Asterisk", "Maya", "Abteilungsagent", "Ruft Durchwahl 100 an", "Echtzeit-Audio (AudioSocket)", "Sprache → Text → KI → Sprache", "Antwortet mit natürlicher Stimme", "Leitet mit Zusammenfassung weiter", "Setzt das Gespräch fort"),
 pie="53 Agenten pro Abteilung",
 hw_h="🔌 Demnächst: die Hardware", hw_badge="DEMNÄCHST",
 hw="Wir entwerfen eine **Island Crew AI Call Center Box**: ein dediziertes, immer eingeschaltetes Gerät, das die Telefonanlage und Maya betreibt, ohne von deinem Computer abzuhängen, mit **SIM- und SIP**-Anschluss für Anrufe von externen Telefonen. Sie befindet sich in der **Entwurfsphase**: Das Bild ist ein Konzept, es gibt noch keine Geräte und keinen Preis.",
 hw_cap="Hardware-Konzept von Island Crew (noch kein verfügbares Produkt).",
 st_h="Funktionen und Status", st_cols="| Funktion | Status |\n|---|---|", st_leg="✅ verfügbar · 🟡 teilweise · 🔜 in Entwicklung / geplant",
 st=[("Anrufannahme (intern)", "✅"), ("KI-Agentin Maya (ES / EN)", "✅"), ("Deutsch im echten Anruf", "🟡 nur mit synthetischen Stimmen getestet"), ("Berichte und Nachverfolgung (Anrufprotokoll, Tagesberichte)", "🟡"), ("DSGVO-Konformität (Aufzeichnungshinweise, Aufbewahrung)", "🟡 rechtliche Prüfung offen"), ("E-Mails mit der Gesprächszusammenfassung", "🟡 bereit; Versand erfordert dein SMTP-Postfach"), ("Terminplanung (.ics-Einladungen)", "🟡 wird nach dem Anruf gebucht"), ("Anrufe von externen Telefonen (SIM / SIP)", "🔜"), ("Cloud-Synchronisierung", "🔜"), ("Island-Crew-Hardware", "🔜 Konzept")],
 road=["✅ Jetzt|Büro · 53 Agenten · interne Telefonanlage · Maya ES/EN · Installer für Mac und Windows", "🔜 Als Nächstes|Termine live im Gespräch · SIP-Nummer für externe Anrufe", "🔜 Hardware|Island-Crew-Box mit SIM/SIP", "🔜 Später|DSGVO-Prüfung · Cloud-Sync · Business-Edition"],
 shh="Screenshots", shcap=["Crew Command: das Kontrollzentrum", "Wissen: Dokumente, die die Agenten zitieren", "CEO: Chat, der Projekte anlegt und verteilt", "Systemmonitor: CPU, RAM, Modelle und Dienste", "Sicherheit: Notfall-Stopp und Berechtigungen", "Virtuelles Büro: Abteilungen und Agenten"],
 dl_h="Downloads", dl_t="Version **1.3.0**. Das Repository ist privat: Zum Herunterladen brauchst du Zugriff.", dl_mac="Mac (Apple Silicon)", dl_win="Windows 10/11",
 dl_w="⚠️ **Windows wurde auf keinem echten PC getestet** und enthält keine Telefonanlage. Die Installer sind nicht signiert: macOS und Windows können vor einem „nicht verifizierten Entwickler“ warnen.",
 pbx_h="So ist die Telefonanlage aufgebaut",
 pbx="Asterisk **läuft unter macOS nicht nativ und zuverlässig**, deshalb lebt es in einer **schlanken Linux-VM (Colima, 2 CPU · 2 GB)** auf demselben Mac. Das Büro (FastAPI) läuft auf dem Mac, und Asterisk spricht per HTTP (Registrierung und Routing) und per **AudioSocket** (Echtzeit-Audio) mit ihm.",
 pbxl=["**Asterisk 20** mit PJSIP, Warteschlangen, Mailbox und optionaler Aufzeichnung.", "**vzNAT-Netz**: Das Softphone des Macs spricht direkt mit der VM, ohne UDP-Portweiterleitung.", "**AudioSocket** statt einer zusätzlichen Sprach-Engine: Gehirn und Weiterleitungen liegen bereits im Büro.", "**Jede Abteilung** hat eine Personen-Warteschlange; nimmt niemand innerhalb von 25 s ab, übernimmt ihr **KI-Sprachagent**."],
 mer=("Softphone (Mac)", "Linux-VM", "Büro (FastAPI)", "AudioSocket-Server", "Registrierung und Routing", "8-kHz-Audio", "Sprache→Text→KI→Sprache"),
 numh="Rufnummernplan", num="| Durchwahl | Ziel |\n|---|---|\n| 100 | Empfang (Maya) |\n| 101 | Geschäftsleitung |\n| 200–950 | Abteilungen |\n| 0 | Eine Person (Softphone des Inhabers) |\n| 1001–1099 | Softphones |\n| *97 | Mailbox |",
 callh="Was ein Agent im Gespräch tun kann", calll=["An einen anderen KI-Agenten mit Zusammenfassung weiterleiten.", "Eine andere Fachkraft konsultieren, ohne weiterzuleiten (max. 3 pro Anruf).", "An eine echte Person übergeben, wenn ihr Softphone online ist und sie Dienst hat.", "Aus den Aussagen des Kunden ein Briefing erstellen; Unbekanntes bleibt „offen“.", "Nicht Erledigtes nach dem Auflegen in eine Folgeaufgabe umwandeln.", "Ist die Abteilung nicht erreichbar: Nachricht aufnehmen und Rückruf erbitten."],
 test="`scripts/test_telephony.sh` führt echte Tests (A–I) aus: SIP-Registrierung, interner Anruf, KI-Empfang, Weiterleitung, nicht erreichbare Abteilung, parallele Anrufe, KI-Ausfall, Anrufprotokoll und Neustart. Nichts wird als PASS gewertet, nur weil eine Konfigurationsdatei existiert.",
 mayah="📞 Maya: die Sprach-Rezeptionistin", maya_flow="Telefon → Asterisk → AudioSocket (8 kHz PCM) → VAD → STT → LLM (Streaming) → TTS → Anrufer",
 mayal=["**STT**: Whisper (Groq-Cloud, lokaler Fallback MLX / faster-whisper), automatische ES/EN/DE-Erkennung.", "**Gehirn**: Cloud-Modelle mit Rotation und lokalem Ollama-Fallback.", "**Stimme**: Kokoro / Systemstimmen; der erste Satz wird gestreamt.", "**Robustheit**: Brummfilter, Erkennung des Sprechendes, vorgewärmter Modell-Cache.", "Maya kennt die Website (islandcrew.es) und erklärt, wie man den Lebenslauf hochlädt."],
 agh="🧑‍💼 Die 53 Agenten pro Abteilung", agcols="| Durchwahl | Abteilung | Agenten |\n|---|---|---|", agtot="Insgesamt 53 Agenten. Maya (Durchwahl 100) leitet mit Kontext weiter.",
 insth="🚀 Installation aus dem Quellcode", inst="Öffne das **Terminal** und füge ein:", instl=["Sprache (optional): `bash scripts/install_voice.sh`", "Telefonanlage: `bash scripts/install_telephony.sh` — siehe `docs/TELEFONIA.md`"],
 useh="🖥️ Tägliche Nutzung", use="Doppelklick auf das Symbol **Island Crew IA CALL CENTER SOFTWARE AND HARDWARE**. Beim Schließen des Fensters wird das Büro geordnet beendet.",
 usec_h="| Aktion | Befehl |", usec=[("Starten (mit Fenster)", "scripts/start.sh"), ("24/7-Dienst", "scripts/start.sh --sin-ventana"), ("Beenden", "scripts/stop.sh"), ("Status / Gesundheit", "scripts/status.sh"), ("Sicherung", "scripts/backup.sh"), ("Automatische Tests", "scripts/test.sh"), ("Echte Telefonanlagen-Tests", "scripts/test_telephony.sh")],
 usec_a="Lokale Adresse: `http://127.0.0.1:8765` (nur von diesem Gerät erreichbar).",
 insideh="📦 Was drin ist", inside=["**Zentrale**: realer Status von Aufgaben, Agenten, Anrufen und Gesundheit.", "**CEO / Orchestrator**: Ziele pro Abteilung mit Abhängigkeiten und Abschlussbericht.", "**Agenten & Abteilungen**: editierbare Belegschaft, Werkzeuge und Berechtigungen.", "**Aufgaben & Projekte**: Board, Meilensteine, Freigaben und Gedächtnis.", "**Interner Chat** mit dem Unternehmen, der CEO, einer Abteilung oder einem Agenten.", "**Wissen**: PDF/DOCX/TXT/MD mit Suche und Quellenangaben.", "**Gedächtnis** pro Unternehmen, Agent, Kunde und Projekt.", "**Automatisierungen** und Tages-/Wochenberichte.", "**Sicherheit**: Notfall-Stopp, Limits, Berechtigungen und Prüfprotokoll."],
 stath="🧭 Ehrliche Einschränkungen", statl=["Anrufe von externen Telefonen erfordern einen kostenpflichtigen SIP-Anbieter und eine Nummer (siehe `docs/TELEFONIA.md`); nicht eingerichtet.", "Deutsch wurde nur mit synthetischen Stimmen getestet.", "Maya sendet noch keine E-Mails und plant keine Termine.", "Der Windows-Installer ist auf keinem echten PC getestet; unter Windows gibt es keine Telefonanlage.", "Vor kommerzieller Verbreitung steht eine rechtliche Prüfung einer Sprachkomponente (espeak-ng, GPL-3.0) aus."],
 costh="💶 Kosten", cost="Software 0 €; nur Strom. Die Cloud (Groq) nutzt ihren kostenlosen Tarif mit Limits. Eine öffentliche Rufnummer verursacht Anbieterkosten.",
 docsh="📚 Dokumentation", foot="Deine Insel. Dein Büro. Deine Crew."),
}


def det(summary, body):
    return f"<details>\n<summary><b>{summary}</b></summary>\n\n{body}\n\n</details>\n\n"


def bullets(xs):
    return "\n".join("- " + x for x in xs)


# ---------------------------------------------------------------------------
# Estilo visual: SVG animados en docs/assets/ui (packaging/readme_kit.py)
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import readme_kit as K

LI = "https://www.linkedin.com/in/maximiliano-olmos-sanchez/"
ME = f"[Maximiliano Olmos Sánchez]({LI})"
DMG = DIR + "Island-Crew-IA-Call-Center-1.3.0.dmg"
EXE = DIR + "Island-Crew-IA-Call-Center-Setup-1.3.0.exe"
NAVK = ["what", "features", "shots", "download", "arch", "hardware"]
ANCH = ["a-what", "a-feat", "a-shots", "a-dl", "a-pbx", "a-hw"]

X = {
"en": dict(nav=["WHAT IT IS", "FEATURES", "SCREENS", "DOWNLOAD", "ARCHITECTURE", "HARDWARE"],
  sec=[("WHAT IT IS", "an AI office and a phone switchboard in one app"), ("HOW A CALL FLOWS", "from the first ring to the right specialist"),
       ("FEATURES & STATUS", "what works today, honestly labelled"), ("SCREENSHOTS", "the office, live on your computer"),
       ("DOWNLOAD", "installers for Mac and Windows"), ("ARCHITECTURE", "PBX, voice pipeline and 53 agents"),
       ("TECH STACK", "what it is built with"), ("HARDWARE", "the Island Crew box, in design"), ("RUN & DOCS", "install, daily use, limits and costs")],
  stats=[("53", "AI AGENTS"), ("16", "DEPARTMENTS"), ("3", "VOICE LANGUAGES"), ("€0", "SOFTWARE")],
  ticker=["v1.3.0 RELEASED", "MAC · WINDOWS", "MAYA ONLINE · EXT 100", "ASTERISK 20 PBX", "100% LOCAL DATA", "VOICE ES · EN · DE", "MADE IN THE CANARY ISLANDS"],
  pipe=(["CALL", "ASTERISK", "AUDIOSOCKET", "SPEECH→TEXT", "AI BRAIN", "VOICE"], ["ext. 100", "PJSIP · queues", "8 kHz PCM", "Whisper", "cloud + Ollama", "reply · transfer"]),
  cards=[("office", "AI OFFICE", "CEO, orchestrator, 16 departments and 53 agents that verify their work."),
         ("phone", "REAL PBX", "Asterisk with softphones, queues, voicemail and transfers."),
         ("mic", "MAYA, VOICE AGENT", "Answers calls in ES, EN and DE and routes them with context."),
         ("book", "KNOWLEDGE & MEMORY", "Documents with citations and memory per client and project."),
         ("shield", "SECURITY", "Emergency stop, permissions, limits and a full audit log."),
         ("chart", "AUTOMATIONS", "Daily and weekly reports, follow-ups and approvals.")],
  dlb=("Download for Mac", "Download for Windows"), stack_h="Tech stack",
  credit=f"Created by **{ME}** for Island Crew Marketing", rights="All rights reserved.", made="Made in the Canary Islands 🌴",
  hw_t="Hardware", run_t="Run & docs", feat_t="Features and status", arch_t="Architecture", what_t="What it is", how_t="How a call flows"),
"es": dict(nav=["QUÉ ES", "FUNCIONES", "CAPTURAS", "DESCARGA", "ARQUITECTURA", "HARDWARE"],
  sec=[("QUÉ ES", "una oficina de IA y una centralita en una sola app"), ("CÓMO FLUYE UNA LLAMADA", "del primer tono al especialista adecuado"),
       ("FUNCIONES Y ESTADO", "lo que funciona hoy, contado con honestidad"), ("CAPTURAS", "la oficina, en vivo en tu ordenador"),
       ("DESCARGA", "instaladores para Mac y Windows"), ("ARQUITECTURA", "centralita, voz y 53 agentes"),
       ("TECNOLOGÍA", "con qué está construida"), ("HARDWARE", "la caja Island Crew, en diseño"), ("USO Y DOCUMENTACIÓN", "instalación, día a día, límites y costes")],
  stats=[("53", "AGENTES IA"), ("16", "DEPARTAMENTOS"), ("3", "IDIOMAS DE VOZ"), ("0 €", "SOFTWARE")],
  ticker=["v1.3.0 PUBLICADA", "MAC · WINDOWS", "MAYA EN LÍNEA · EXT 100", "CENTRALITA ASTERISK 20", "DATOS 100% LOCALES", "VOZ ES · EN · DE", "HECHO EN CANARIAS"],
  pipe=(["LLAMADA", "ASTERISK", "AUDIOSOCKET", "VOZ→TEXTO", "CEREBRO IA", "VOZ"], ["ext. 100", "PJSIP · colas", "PCM 8 kHz", "Whisper", "nube + Ollama", "resp. · transfer."]),
  cards=[("office", "OFICINA IA", "CEO, orquestador, 16 departamentos y 53 agentes que verifican su trabajo."),
         ("phone", "CENTRALITA REAL", "Asterisk con softphones, colas, buzón de voz y transferencias."),
         ("mic", "MAYA, AGENTE DE VOZ", "Atiende en ES, EN y DE y pasa la llamada con contexto."),
         ("book", "CONOCIMIENTO", "Documentos con citas y memoria por cliente y proyecto."),
         ("shield", "SEGURIDAD", "Parada de emergencia, permisos, límites y auditoría completa."),
         ("chart", "AUTOMATIZACIONES", "Informes diarios y semanales, seguimientos y aprobaciones.")],
  dlb=("Descargar para Mac", "Descargar para Windows"), stack_h="Tecnología",
  credit=f"Creado por **{ME}** para Island Crew Marketing", rights="Todos los derechos reservados.", made="Hecho en Canarias 🌴",
  hw_t="Hardware", run_t="Uso y documentación", feat_t="Funciones y estado", arch_t="Arquitectura", what_t="Qué es", how_t="Cómo fluye una llamada"),
"de": dict(nav=["WAS ES IST", "FUNKTIONEN", "SCREENSHOTS", "DOWNLOAD", "ARCHITEKTUR", "HARDWARE"],
  sec=[("WAS ES IST", "KI-Büro und Telefonanlage in einer App"), ("SO LÄUFT EIN ANRUF", "vom ersten Klingeln zur richtigen Fachkraft"),
       ("FUNKTIONEN & STATUS", "was heute funktioniert, ehrlich gekennzeichnet"), ("SCREENSHOTS", "das Büro, live auf deinem Computer"),
       ("DOWNLOAD", "Installer für Mac und Windows"), ("ARCHITEKTUR", "Telefonanlage, Sprache und 53 Agenten"),
       ("TECHNOLOGIE", "womit es gebaut ist"), ("HARDWARE", "die Island-Crew-Box, im Entwurf"), ("BETRIEB & DOKU", "Installation, Alltag, Grenzen und Kosten")],
  stats=[("53", "KI-AGENTEN"), ("16", "ABTEILUNGEN"), ("3", "SPRACHEN"), ("0 €", "SOFTWARE")],
  ticker=["v1.3.0 VERÖFFENTLICHT", "MAC · WINDOWS", "MAYA ONLINE · DW 100", "ASTERISK 20", "DATEN 100% LOKAL", "STIMME ES · EN · DE", "MADE IN DEN KANAREN"],
  pipe=(["ANRUF", "ASTERISK", "AUDIOSOCKET", "SPRACHE→TEXT", "KI-GEHIRN", "STIMME"], ["DW 100", "PJSIP · Queues", "8 kHz PCM", "Whisper", "Cloud + Ollama", "Antwort · Weiterl."]),
  cards=[("office", "KI-BÜRO", "CEO, Orchestrator, 16 Abteilungen und 53 Agenten, die ihre Arbeit prüfen."),
         ("phone", "ECHTE ANLAGE", "Asterisk mit Softphones, Queues, Mailbox und Weiterleitung."),
         ("mic", "MAYA, SPRACHAGENTIN", "Nimmt Anrufe auf ES, EN und DE an und leitet mit Kontext weiter."),
         ("book", "WISSEN", "Dokumente mit Quellen und Gedächtnis pro Kunde und Projekt."),
         ("shield", "SICHERHEIT", "Notfall-Stopp, Berechtigungen, Limits und Prüfprotokoll."),
         ("chart", "AUTOMATISIERUNG", "Tages- und Wochenberichte, Nachfassen und Freigaben.")],
  dlb=("Download für Mac", "Download für Windows"), stack_h="Technologie",
  credit=f"Erstellt von **{ME}** für Island Crew Marketing", rights="Alle Rechte vorbehalten.", made="Made in den Kanaren 🌴",
  hw_t="Hardware", run_t="Betrieb & Doku", feat_t="Funktionen und Status", arch_t="Architektur", what_t="Was es ist", how_t="So läuft ein Anruf"),
}
STACK = [("Python", "FastAPI", "3776AB", "python"), ("SQLite", "storage", "003B57", "sqlite"), ("Asterisk", "20 · PJSIP", "F68F1E", None),
         ("Colima", "Linux VM", "00D9FF", None), ("Ollama", "local AI", "873DFF", "ollama"), ("Whisper", "STT", "FFB52E", None),
         ("Kokoro", "TTS", "FF6B47", None), ("pywebview", "desktop", "00D9FF", None), ("WebSocket", "real time", "873DFF", None),
         ("macOS", "Apple silicon", "FFB52E", "apple"), ("Windows", "10 / 11", "00D9FF", None)]


def make_svgs():
    K.OUT = "docs/assets/ui"
    K.pulse()
    for L, x in X.items():
        for k, lab, col in zip(NAVK, x["nav"], [K.CY, K.VI, K.SU, K.CY, K.VI, K.CO]):
            K.nav(f"{L}-{k}", lab, col)
        for n, (a, b) in enumerate(x["sec"]):
            K.section(f"section-{L}-{n+1}.svg", f"{n+1:02d}", a, b)
        K.stats(f"stats-{L}.svg", [(a, b, c) for (a, b), c in zip(x["stats"], [K.CY, K.VI, K.SU, K.CO])])
        K.ticker(f"ticker-{L}.svg", x["ticker"])
        K.pipeline(f"pipeline-{L}.svg", *x["pipe"])
        K.donut(f"agents-{L}.svg", T[L]["pie"].upper(), [(r[IDX[L]], r[5]) for r in ROWS], {"en": "AI AGENTS", "es": "AGENTES IA", "de": "KI-AGENTEN"}[L])
        for n, (ic, ti, tx) in enumerate(x["cards"]):
            K.card(f"feature-{L}-{n+1}.svg", ic, ti, K.wrap(tx), [K.CY, K.VI, K.SU, K.CO, K.CY, K.VI][n])


def render(L):
    t = T[L]; x = X[L]; i = IDX[L]; o = []
    a = o.append
    U = "docs/assets/ui/"

    def H(n, anchor=None, title=""):
        if anchor:
            a(f'\n<a id="{anchor}"></a>\n')
        a(f'\n<img src="{U}section-{L}-{n}.svg" alt="{x["sec"][n-1][0]}" width="100%">\n\n## {title}\n\n')

    a('<div align="center">\n\n')
    langs = [("en", "English", "README.md"), ("es", "Espa%C3%B1ol", "README.es.md"), ("de", "Deutsch", "README.de.md")]
    a("<p>🌐 " + " ".join(f'<a href="{f}"><img src="https://img.shields.io/badge/{n}-{"00D9FF" if c == L else "161B22"}?style=flat-square&labelColor=07132D" alt="{n}"></a>' for c, n, f in langs) + "</p>\n\n")
    a('<img src="docs/assets/header-celeste.png" alt="Island Crew IA CALL CENTER SOFTWARE AND HARDWARE" width="100%">\n\n')
    a(" ".join(f'<a href="#{an}"><img src="{U}nav-{L}-{k}.svg" alt="{lab}" height="44"></a>' for k, an, lab in zip(NAVK, ANCH, x["nav"])) + "\n\n")
    a(f"<h3>{t['tag']}</h3>\n\n")
    a(f'<img src="docs/assets/{t["banner"]}" alt="Island Crew" width="100%">\n\n<sub>{t["bcap"]}</sub>\n\n')
    a(f'<a href="{DMG}"><img src="{K.badge(x["dlb"][0], "Apple silicon", "00D9FF", "apple")}" alt="{x["dlb"][0]}"></a>&nbsp;<a href="{EXE}"><img src="{K.badge(x["dlb"][1], "10 / 11", "873DFF")}" alt="{x["dlb"][1]}"></a>\n\n')
    a(f'<img src="{U}ticker-{L}.svg" alt="status" width="100%">\n<img src="{U}pulse.svg" alt="" width="100%">\n\n</div>\n')

    # 01 Qué es
    H(1, "a-what", "✨ " + x["what_t"])
    a(t["what"] + "\n\n" + bullets(t["hi"]) + f'\n\n<img src="{U}stats-{L}.svg" alt="stats" width="100%">\n\n')
    a('<div align="center"><img src="docs/assets/equipo.jpg" alt="Island Crew" width="100%"></div>\n')
    # 02 Cómo fluye
    H(2, "a-how", "🧭 " + x["how_t"])
    a(f'<img src="{U}pipeline-{L}.svg" alt="pipeline" width="100%">\n\n')
    a(f"| {t['how_in']} | {t['how_ai']} | {t['how_do']} |\n|---|---|---|\n| " + " | ".join(t["how_t"]) + " |\n\n")
    s = t["seq"]
    a(f"```mermaid\nsequenceDiagram\n  participant C as {s[0]}\n  participant A as {s[1]}\n  participant M as {s[2]}\n  participant D as {s[3]}\n  C->>A: {s[4]}\n  A->>M: {s[5]}\n  M->>M: {s[6]}\n  M-->>C: {s[7]}\n  M->>D: {s[8]}\n  D-->>C: {s[9]}\n```\n")
    # 03 Funciones
    H(3, "a-feat", "⚡ " + x["feat_t"])
    a("<table>\n" + "".join(f'<tr><td width="50%"><img src="{U}feature-{L}-{r+1}.svg" width="100%"></td><td width="50%"><img src="{U}feature-{L}-{r+2}.svg" width="100%"></td></tr>\n' for r in (0, 2, 4)) + "</table>\n\n")
    a(t["st_cols"] + "\n" + "\n".join(f"| {f} | {e} |" for f, e in t["st"]) + f"\n\n<sub>{t['st_leg']}</sub>\n\n")
    nodes = [r.split("|") for r in t["road"]]
    a("```mermaid\nflowchart LR\n" + "\n".join(f'  n{k}["<b>{p}</b><br/>{q}"]' for k, (p, q) in enumerate(nodes)) + "\n  n0 --> n1 --> n2 --> n3\n  style n0 fill:#0B1B3F,color:#fff,stroke:#2BFF88\n  style n1 fill:#0B1B3F,color:#fff,stroke:#00D9FF\n  style n2 fill:#0B1B3F,color:#fff,stroke:#873DFF\n  style n3 fill:#0B1B3F,color:#fff,stroke:#FFB52E\n```\n")
    # 04 Capturas
    H(4, "a-shots", "📸 " + t["shh"])
    a("<table>\n")
    for r in range(0, 6, 2):
        a("<tr>\n" + "".join(f'<td width="50%"><img src="docs/assets/{SHOTS[j]}.jpg" alt="{t["shcap"][j]}"><br><sub><b>{t["shcap"][j]}</b></sub></td>\n' for j in (r, r + 1)) + "</tr>\n")
    a("</table>\n\n")
    _D = {"es": ("Centralita: conversación con la cabra, estado de la oficina y acciones rápidas", "Vista de conversación en curso"),
          "en": ("Switchboard: conversation with the goat, office status and quick actions", "Live conversation view"),
          "de": ("Telefonanlage: Gespräch mit der Ziege, Bürostatus und Schnellaktionen", "Ansicht eines laufenden Gesprächs")}[L]
    a(f'<table>\n<tr><td width="50%"><img src="docs/assets/diseno-centralita-1.jpg" alt="{_D[0]}"><br><sub><b>{_D[0]}</b></sub></td><td width="50%"><img src="docs/assets/diseno-centralita-2.jpg" alt="{_D[1]}"><br><sub><b>{_D[1]}</b></sub></td></tr>\n</table>\n')
    # 05 Descarga
    H(5, "a-dl", "⬇️ " + t["dl_h"])
    a(f'<p align="center"><a href="{DMG}"><img src="{K.badge(x["dlb"][0], "Apple silicon", "00D9FF", "apple")}"></a>&nbsp;<a href="{EXE}"><img src="{K.badge(x["dlb"][1], "10 / 11", "873DFF")}"></a></p>\n\n')
    a(f'<img src="docs/assets/promo-centralita.jpg" alt="Island Crew Centralita" width="100%">\n\n{t["dl_t"]}\n\n| | |\n|---|---|\n| 🍎 **{t["dl_mac"]}** | [Island-Crew-IA-Call-Center-1.3.0.dmg]({DMG}) |\n| 🪟 **{t["dl_win"]}** | [Island-Crew-IA-Call-Center-Setup-1.3.0.exe]({EXE}) |\n| 🔐 SHA-256 | [SHA256.txt]({DIR}SHA256.txt) |\n\n[➡️ Releases / v1.3.0]({REL})\n\n> {t["dl_w"]}\n')
    # 06 Arquitectura
    m = t["mer"]
    H(6, "a-pbx", "🏗️ " + t["pbx_h"])
    a(f"{t['pbx']}\n\n")
    a(f'''```mermaid
flowchart LR
  SP["{m[0]}<br/>ext 1001"] -- "SIP / RTP (UDP)" --> AST
  subgraph VM["{m[1]}"]
    AST["Asterisk 20<br/>PJSIP · queues · voicemail"]
  end
  AST -- "HTTP: {m[4]}" --> API
  AST -- "AudioSocket TCP 9092<br/>{m[5]}" --> AS
  subgraph Mac["Mac"]
    API["{m[2]}"] --- AS["{m[3]}<br/>VAD → STT → LLM → TTS"]
  end
```

{bullets(t['pbxl'])}

''')
    a(det("☎️ " + t["numh"], t["num"]))
    a(det("🔀 " + t["callh"], bullets(t["calll"]) + "\n\n" + t["test"]))
    a(det(t["mayah"], f"```\n{t['maya_flow']}\n```\n\n<img src=\"docs/assets/mascota.png\" align=\"right\" width=\"180\" alt=\"Maya\">\n\n{bullets(t['mayal'])}"))
    a(f'<img src="{U}agents-{L}.svg" alt="{t["pie"]}" width="100%">\n\n')
    tb = t["agcols"] + "\n" + "\n".join(f"| {r[4]} | {r[0]} {r[i]} | {r[5]} |" for r in ROWS) + f"\n\n{t['agtot']}"
    a(det("📋 " + t["agh"][3:], tb))
    # 07 Tecnología
    H(7, None, "🛠️ " + x["stack_h"])
    a('<p align="center">\n' + "\n".join(f'<img src="{K.badge(n, mm, c, l)}" alt="{n}">' for n, mm, c, l in STACK) + "\n</p>\n")
    # 08 Hardware
    H(8, "a-hw", t["hw_h"])
    a(f'<p align="center"><img src="{K.badge(t["hw_badge"], "v2", "FFB52E")}" alt="{t["hw_badge"]}"></p>\n\n{t["hw"]}\n\n<div align="center">\n\n<img src="docs/assets/hardware.jpg" alt="Island Crew hardware" width="100%">\n\n<sub>{t["hw_cap"]}</sub>\n\n</div>\n')
    # 09 Uso y documentación
    H(9, "a-status", "🧰 " + x["run_t"])
    a(det(t["insth"], f"{t['inst']}\n\n```bash\ncd ~/callcenter/ISLAND_CREW_AI_OFFICE && bash scripts/install.sh\n```\n\n{bullets(t['instl'])}"))
    a(det(t["useh"], f"{t['use']}\n\n{t['usec_h']}\n|---|---|\n" + "\n".join(f"| {p} | `{c}` |" for p, c in t["usec"]) + f"\n\n{t['usec_a']}"))
    a(det(t["insideh"], bullets(t["inside"])))
    a(det(t["stath"], bullets(t["statl"])))
    a(det(t["costh"], t["cost"]))
    a(det(t["docsh"], "`docs/ARQUITECTURA.md` · `docs/GUIA.md` · `docs/TELEFONIA.md` · `ESTADO.md`"))
    # Pie
    a(f'\n<img src="{U}pulse.svg" alt="" width="100%">\n\n<div align="center">\n\n<img src="docs/assets/mascota.png" width="150" alt="Island Crew">\n\n')
    a(f"<sub><i>{t['foot']}</i></sub>\n\n{x['credit']}<br>\n© 2026 {ME} para Island Crew Marketing · {x['rights']}<br>\n**hola@islandcrew.es** · <b>{x['made']}</b>\n\n</div>\n")
    return "".join(o)


if __name__ == "__main__":
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    make_svgs()
    for L, f in FILES.items():
        open(f, "w", encoding="utf-8").write(render(L))
        print("escrito", f)
