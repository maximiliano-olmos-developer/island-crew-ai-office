# Fase 0 — auditoría para «un cerebro / multi-contexto / White Label» (por lectura de código; sin cambios aún)
Existe: 53 agentes en 16 departamentos; la identidad de una llamada la fija la EXTENSIÓN (agents.get(c["agent_id"])), no el modelo (bien).
Conversación: convo.py (estado/referencias/guardas) compartido por phone.say para todos los agentes de voz. Cada agente aún tiene su propio call_prompt/persona.
Conocimiento: knowledge.py filtra por departamento y memories por scope; NO hay tenant. Max Professional (career.db) está aislado con cortafuegos y sesión explícita.
Perfil personal: career.py guarda el perfil verificado, pero NO está conectado a las llamadas entrantes (hoy un reclutador que llama no llega a ese perfil, y es lo correcto hasta crear un perfil de permisos explícito).
Calendario: no hay integración; no puede comprobar disponibilidad ni confirmar entrevistas (solo proponer y avisar).
Multi-tenant: 0 referencias a tenant/org en db.py; una sola base office.db por instalación.
Marca: 43 apariciones de «Island Crew» en 23 archivos (backend/frontend/scripts/docs) codificadas a mano; no hay configuración de marca.
=> Modelo de despliegue recomendado: instalación independiente por organización (carpeta de datos propia), no multi-tenant en un servidor: es seguro con la arquitectura actual y sin coste.
# Siguiente paso mínimo propuesto (no implementado)
1. brand.json por instalación (nombre, colores, logo, textos) leído por config + sustitución en frontend/prompt/documentos; lista honesta de lo que quede fijo.
2. Perfil de identidad+permisos por llamada («business» / «personal») que decide qué dominios de conocimiento puede ver; el perfil personal solo con permiso explícito del propietario.
3. Pruebas de aislamiento: mensajes maliciosos, cruce de dominios, dos carpetas de datos.
4. Calendario: solo si el propietario autoriza una integración (hoy: proponer horas y avisar).
