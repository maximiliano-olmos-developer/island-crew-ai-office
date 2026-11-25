# Centralita IA real (Asterisk)

## Arquitectura elegida (y por qué)

```mermaid
flowchart LR
  SP["Softphone en el Mac<br/>(Linphone 1001)"] -- SIP/RTP UDP --> AST
  subgraph VM["VM Linux ligera (Colima, 2 CPU · 2 GB)"]
    AST["Asterisk 20 (Alpine)<br/>PJSIP · colas · buzón · grabación"]
  end
  AST -- "CURL 192.168.5.2:8765<br/>registro · enrutado · siguiente destino" --> API
  AST -- "AudioSocket TCP 192.168.5.2:9092<br/>audio 8 kHz en tiempo real" --> AS
  subgraph Mac["Mac (127.0.0.1)"]
    API["Oficina (FastAPI)"] --- AS["Servidor AudioSocket<br/>VAD → Whisper → Ollama → voz macOS"]
  end
```

- **Asterisk no corre de forma nativa y fiable en macOS** (no hay paquete oficial; las compilaciones manuales en macOS reciben fallos al arrancar). Por eso corre en una VM Linux de **Colima** (MIT, gratis) con el CLI de **Docker** (gratis), sin Docker Desktop.
- La VM usa red **vzNAT** (`--network-address`): el softphone del Mac habla directamente con la IP de la VM, sin reenvío de puertos UDP (que en Lima/Colima no es fiable para SIP/RTP).
- Desde la VM, el `127.0.0.1` del Mac se alcanza en **192.168.5.2** (`host.lima.internal`). La oficina sigue escuchando solo en local.
- **AudioSocket** (módulo estándar de Asterisk) en vez de AVA: AVA (MIT) es muy completo pero añade su propio motor y contenedores; aquí el cerebro y las transferencias ya son de la oficina, así que basta el transporte de audio. Helix no se pudo verificar.
- Síntesis de voz: voces de macOS (`say`) en lugar de Piper/Kokoro: ya están en el Mac, son gratis y no requieren descargar modelos. Reconocimiento: **faster-whisper** local.

## Plan de numeración (configurado en `infrastructure/asterisk/conf/extensions.conf`)

| Ext. | Destino | Ext. | Destino |
|---|---|---|---|
| 100 | Recepción (Lucía) | 600 | Investigación |
| 101 | Dirección (Aurora) | 700 | Administración |
| 200 | Ventas | 800 | Recursos humanos |
| 300 | Atención al cliente | 900 | Finanzas |
| 400 | Marketing | 950 | Operaciones |
| 500 | Desarrollo | 0 | Una persona (softphone del propietario) |
| 1001–1099 | Softphones | *97 | Buzón de voz |

Cada departamento: cola de personas (`dept-<ext>`) si hay alguien asignado, conectado y en horario; si no contestan en 25 s o no hay nadie, atiende su **agente de voz IA**. Si la IA está al límite de llamadas simultáneas, la llamada espera en cola con música; si espera demasiado, buzón. Si la oficina no responde, locución y buzón: **nunca se queda muda**. Los mensajes de voz se transcriben y crean una tarea y una devolución.

## Instalación

```bash
cd ~/callcenter/ISLAND_CREW_AI_OFFICE && bash scripts/install_telephony.sh
```

Instala (con Homebrew) Colima y Docker, la voz local, crea la VM, construye Asterisk (la construcción falla con un mensaje claro si falta algún módulo: AudioSocket, CURL, PJSIP o colas) y muestra las cuentas SIP.

## Softphone (Linphone, gratis)

1. Descarga Linphone para Mac en linphone.org.
2. «Usar cuenta SIP»: usuario `1001`, contraseña (Centralita → Softphones → ver), dominio = IP de la centralita (Panel en vivo), transporte UDP.
3. Marca `100`. Lucía se presenta como asistente de IA. Di «quiero hablar con ventas» y te pasa a la 200 con el contexto. Pulsa `0` para hablar con una persona.
4. Para la prueba entre dos teléfonos, configura `1002` en un segundo softphone (Zoiper gratuito) y llama de una a otra.

**Teléfonos de la red Wi-Fi (iPhone):** la VM solo es accesible desde el Mac. Para dispositivos de la red haría falta red puenteada de Colima (`--network-mode bridged`, requiere permisos de administrador). Queda como opción, no incluida.

## Pruebas (Centralita → Pruebas, o `bash scripts/test_telephony.sh`)

| Prueba | Cómo se verifica | Automática |
|---|---|---|
| A Registro SIP | `pjsip show contacts` muestra el softphone «Avail» | Necesita tu softphone |
| B Llamada interna | Llamada real desde 10xx con transcripción y respuesta | Necesita que llames tú |
| C Recepción IA | Llamada real en Asterisk: un llamante de prueba habla por la línea; se comprueba que la IA lo transcribe, responde y que el llamante **oye** la respuesta (se graba y se transcribe lo que oyó) | Sí |
| D Transferencia | «Quiero hablar con ventas» → transferencia 100→200, Ventas saluda con el contexto | Sí |
| E Departamento no disponible | Marketing en pausa → no se transfiere; mensaje y devolución | Sí |
| F Varias llamadas | N llamadas a la vez con frases distintas; contextos independientes y latencias medidas | Sí |
| G IA caída | IA desconectada a propósito → disculpa hablada, tarea y devolución | Sí |
| H Registro | Campos de la última llamada (inicio, contestada, fin, duración, resultado…) | Sí |
| I Reinicio | Reinicio de Asterisk; cuentas y llamadas conservadas | Sí |

Resultados posibles: **PASS** (verificado en una prueba real), **FAIL**, **NOT TESTED**, **BLOCKED** (falta algo externo). Nada se marca PASS por existir un archivo de configuración.

## Red telefónica pública

| Tipo | Estado | Coste |
|---|---|---|
| Llamadas internas IA (100–950) | Incluido | 0 € |
| Entre softphones del Mac (1001↔1002) | Incluido | 0 € |
| Entrantes desde números públicos | No configurado: requiere un operador SIP (trunk) y un número | De pago (operador) |
| Salientes a números públicos | No configurado | De pago (operador) |

## Centro de atención entrante (v1.2)

Solo llamadas **entrantes**: ningún agente tiene herramienta para llamar hacia fuera (lo comprueba una prueba automática).

| Ext. | Agente | Especialidad |
|---|---|---|
| 100 | Maya | Recepción: entiende qué necesitas y te pasa al especialista |
| 101 | Aurora | Dirección: peticiones complejas y escalados |
| 200 | Marc | Consultor de clientes (Ventas) |
| 300 | Olivia | Clientes actuales, proyectos y soporte |
| 400 | Alex | Estrategia de marketing |
| 410 | Sofía | Redes sociales |
| 420 | Julián | Publicidad |
| 430 | Emma | Diseño y marca |
| 440 | Lucas | Vídeo y audiovisual |
| 510 | Noah | Webs y soluciones digitales |
| 800 | Patricia | Empleo y selección (candidatos y restaurantes) |

Qué hace cada agente durante una llamada (todo real y registrado):

- **Transferir a otro agente IA** con un resumen: el siguiente no vuelve a preguntar lo ya dicho.
- **Consultar a otro especialista sin transferir** (el llamante oye «dame un momento…»); máximo 3 consultas por llamada, con tiempo límite, y quedan en Mensajes.
- **Pasar a una persona real** de *Centralita → Equipo humano*: solo si su softphone está conectado y está en horario. Si no contesta en 25 s, la llamada vuelve al agente IA, que ofrece devolución.
- **Crear un brief** (web, vídeo, marketing, redes, publicidad, diseño, selección…) solo con lo que dijo el cliente; lo desconocido queda como «pendiente».
- **Varias necesidades en una llamada**: lo que no se atendió en la llamada se convierte en una tarea de seguimiento para su departamento al colgar.
- **Departamento no disponible**: toma el mensaje y pide la devolución para ese departamento; nunca transfiere a otro sin permiso.

Rol al teléfono, voces (lista por preferencia), velocidad y destinos de transferencia: **Agentes → ficha → Editar → 📞 Llamadas**. Resumen en **Centralita → Agentes de voz**.

Voces: se usan las voces gratuitas de macOS. Con solo Mónica y Paulina instaladas varios agentes comparten voz (cambia la velocidad). Para que cada uno suene distinto descarga más voces en español: *Ajustes del Sistema → Accesibilidad → Contenido leído → Voz del sistema → Gestionar voces*.

## Grabación y privacidad

Desactivada por defecto. Si la activas (Centralita → Ajustes), por defecto se avisa al llamante. Retención configurable de grabaciones y transcripciones; acceso y borrado auditados. Antes de grabar o transcribir llamadas de clientes revisa RGPD/LOPDGDD (información y base legal).

## Problemas frecuentes

- **Panel: DESCONECTADA** → menú Centralita → Arrancar. Si falla, mira `colima status -p ico` y `docker --context colima-ico logs ico-asterisk`.
- **«Asterisk no alcanza la oficina en 192.168.5.2»** → la oficina debe estar abierta. Si sigue fallando, prueba en `.env` `ICO_PBX_HOST_FROM_VM=host.lima.internal` y reinicia la oficina.
- **El softphone dice «llamada fallida» y Asterisk no ve nada** (`pjsip show history` vacío) → el softphone no tiene micrófono. El Mac mini no trae micro: conecta unos AirPods o un micro y elígelo en los ajustes de audio del softphone; permite el micrófono en Ajustes del Sistema → Privacidad.
- **Linphone no registra** → comprueba la IP del Panel (cambia si se recrea la VM) y que el transporte sea UDP.
- **Se oye a la IA pero no te entiende** → instala la voz: `bash scripts/install_voice.sh`.
- **Respuestas lentas** → mira la latencia por llamada (Llamadas → ficha). Baja «Llamadas IA simultáneas» a 1 o usa el modelo de 3B.
- Consola de Asterisk: `docker --context colima-ico exec -it ico-asterisk asterisk -rvvv`.
