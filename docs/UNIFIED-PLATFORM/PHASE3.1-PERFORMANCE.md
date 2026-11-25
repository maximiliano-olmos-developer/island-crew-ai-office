# Fase 3.1 — Latencia: informe de rendimiento

Máquina: Mac mini M4, 16 GB, macOS (Darwin). Ollama 0.40.11, modelo `qwen2.5:7b` (Q4_K_M, ~5,0 GB en memoria), cuyos
ficheros están en el disco externo T5 EVO. Todas las cifras son medidas con ese Ollama real, con BD temporal y datos
sintéticos (no se tocó ningún dato tuyo ni se crearon clientes/leads reales). Sin cambiar modelo, sin descargar nada.

Herramientas creadas: `scripts/latency_probe.py` (separa carga / lectura del prompt / generación / aplicación),
`scripts/latency_failures.py` (fallos y concurrencia), y una traza `llm.TRACE` (una entrada por petición a Ollama con las cifras
que devuelve el propio Ollama). Datos en bruto: `perf_antes_all.json`, `perf_despues_all.json`, `perf_despues_app_*.json`,
`perf_fallos.json`, `bench_fase31_base.json` y `bench_fase31_nuevo.json` (esta carpeta).

## 1. Las cinco cifras

| Métrica | Antes | Después | Notas |
|---|---:|---:|---|
| **Primera respuesta en frío** (modelo descargado, sonda directa, n=3) | 30,7 / 46,5 / 47,0 s | 11,2 / 12,4 / 14,6 s | La carga del modelo depende de la caché de disco de macOS (ver §2, **no comparable**). |
| **Primer turno de una llamada** (en la app, n=3) | mediana 26,8 s (20,8–32,5) | 11,0 s si el cliente habla al instante · **3,1 s** (3,0–3,6) con 8 s de saludo + habla del cliente | Los 8 s son una suposición mía de lo que tarda un saludo real; no se midió con llamadas reales. |
| **Primera respuesta en caliente** (turnos 2-4 en la app, n=9) | mediana 4,96 s (máx. 54,0 s) | mediana **3,26 s** (máx. 3,36 s) | Sonda directa a Ollama: 2,85 → 2,25 s. |
| **Tiempo hasta el primer token** | directo caliente 143 ms · en la app 1,80 s (mediana) | directo 123 ms · en la app 1,37 s | Es el `{` del JSON; en la app incluye leer ~300 tokens nuevos del turno (prefill 1,78 → 1,35 s). |
| **Primera frase lista para hablar** (app, caliente) | mediana 3,48 s | mediana **2,22 s** | Es lo que se pasa al TTS. |
| **Primera voz audible** | **no medida** | **no medida** | Solo sé sus partes: frase lista 2,2 s + síntesis Kokoro 0,75 s de mediana (n=6; 0,55–2,9 s) ≈ **3 s estimados**; falta arranque del audio (altavoz / AudioSocket). No he probado ninguna llamada con sonido real. |
| **Llamadas al modelo por turno** | 1 | 1 | Sin cambios en turnos normales. Por llamada: +1 de precalentamiento (no genera respuesta) y +2 al colgar (resumen y extracción del CRM). |

Conjunto de los 8 escenarios de conversación (54 turnos por lado, mismo modelo y mismos guiones):

| | Antes | Después |
|---|---:|---:|
| Mediana por turno | 3,92 s | 3,50 s |
| p90 por turno | 45,7 s | 9,7 s |
| Máximo | 49,0 s | 10,8 s |
| Turnos de más de 10 s | 17 de 54 | 5 de 54 |
| Primer turno de cada conversación (n=8), mediana | 30,2 s | 9,1 s |
| Primera frase, mediana / p90 | 2,54 / 43,9 s | 2,23 / 8,8 s |
| Fallos de calidad detectados por las comprobaciones automáticas | 4 | 5 |

Los 5 turnos "largos" de después son primeros turnos del benchmark, que lanza el primer mensaje al instante y por eso espera
a que termine el precalentamiento (8–10 s). En una llamada real ese tiempo se solapa con el saludo, pero no lo he verificado con una.

## 2. De dónde venían los 14–45 s

Primer turno con el modelo descargado, prompt real de Recepción (2.277 tokens), n=3, valores de Ollama:

| Parte | Antes | Qué es |
|---|---:|---|
| Carga del modelo en memoria | 17,4–33,9 s (≈ 56–73 %) | Ollama |
| Lectura del prompt (prefill) | 10,9–11,4 s (≈ 24–36 %) | Ollama, ~200–235 tokens/s |
| Generación de la respuesta | 1,6–1,8 s (≈ 4 %) | Ollama, ~18–20 tokens/s |
| Aplicación (Python, construir prompt, filtros) | ~25–36 ms por turno (≈ 1 %) | La app. Solo la primera construcción del prompt tardó 1,4 s (no he determinado por qué; sospecho del modelo de embeddings, sin verificar). |

Aviso de método: la carga de 17–34 s se midió con los ficheros del modelo fuera de la caché de disco de macOS; las medidas
"después" se hicieron con la caché ya caliente (0,8–4 s). No puedo vaciar esa caché sin privilegios, así que **esa parte de la mejora no
es atribuible a mis cambios**. Sí lo es lo siguiente, que es lo que realmente provocaba los 20–50 s repetidos en mitad del uso:

1. **Cambio de contexto = recarga del modelo.** La llamada pedía `num_ctx=4096` y todo lo demás (resumen al colgar, extracción del
   CRM, tareas de la oficina) `8192`. Cada vez que se alternaban, Ollama recargaba el modelo: medido **14–17 s por cambio** y otros
   ~11 s releyendo el prompt (caché perdida), es decir 26–30 s para la siguiente petición de la llamada. Ocurría en cada llamada,
   porque al colgar se lanzan el resumen y el CRM justo antes de que entre la siguiente.
2. **El precalentamiento no funcionaba desde la Fase 3.** Construía el prompt con un diccionario sin `metrics`, lanzaba `KeyError` y
   un `except: pass` se lo tragaba; además calentaba el prompt largo de TEXT, no el corto de voz. Lo medido antes lo confirma: la
   lectura del prompt del primer turno era de 11–12 s en todas las repeticiones.
3. **Trabajos de fondo compitiendo con quien habla** (Ollama atiende en serie): un resumen de 3–5 s retrasa el primer turno de la
   llamada siguiente.

El prompt de 7.500 caracteres **no era la causa principal**: sin caché cuesta ~11 s, con la parte fija en caché cuesta ~0,1 s.

## 3. Cambios hechos

- `llm.py`: un único `num_ctx` (ajuste `llm_num_ctx`, 8192) y un único `keep_alive` (ajuste `llm_keep_alive`, 12 h, se renueva con
  cada petición; antes eran 60 min y 20 min según la ruta y se pisaban). Resultado medido: alternar chat y llamada pasa de 14–17 s de
  recarga por cambio a 0–2 ms (n=3).
- `llm.yield_to_calls`: resumen al colgar, CRM y tareas de la oficina esperan a que no haya llamada de voz en curso, con 5 s de
  calma y tope de 120 s (nunca bloquea para siempre). El proveedor de pruebas no espera.
- `phone.prewarm` (y el de arranque en `main.py`): usa el modo real de la llamada (prompt corto de voz) y deja de fallar en silencio.
  Efecto medido: la lectura del prompt del primer turno pasa de ~12 s a 0,7 s.
- `phone._turn_prompt`: corregido un error mío de la Fase 3 (`ctx` se sobrescribía con el objeto de permisos): el prompt llevaba el
  volcado `CallContext(...)` como «contexto de la transferencia» y el contexto real (cliente conocido, resumen al transferir) nunca
  llegaba al modelo. Ahora llega. Lista de transferencias más compacta (sin cargo, descripción a 48 caracteres).
- Prompt de Recepción: sistema 7.052 → 6.681 caracteres (−5 %), parte del turno 848 → 241 caracteres, 2.277 → 2.015 tokens (−11,5 %).
  Es un recorte modesto; no quité catálogo ni persona porque no tengo una forma de hacerlo sin romper la caché ni la calidad.

## 4. Probado y descartado

- **Tamaño de lote de Ollama** (`num_batch` 256/1024/2048): sin mejora en lectura de prompt (233 → 222 tokens/s). Descartado.
- **Reordenar el prompt para aprovechar más caché** (conversación antes y estado al final): ahorraba ~0,5–1 s por turno, pero con el modelo real
  el escenario `correcciones_es` repitió respuestas en **6 de 6** ejecuciones frente a **0 de 6** con el orden original. Revertido, con
  una nota en el código. Es la prueba de por qué no se aceptan ahorros de latencia sin medir la calidad.

## 5. Fallos y concurrencia (`perf_fallos.json`)

| Caso | Resultado |
|---|---|
| Ollama apagado | Falla en 15–21 ms; el cliente oye el mensaje de problema técnico y se crea la devolución de llamada. |
| Modelo inexistente | 12 ms; mensaje claro («no está descargado»). No hay cambio silencioso a otro modelo. |
| Se cuelga durante la inferencia | El turno termina sin excepción y la llamada queda `ENDED`. |
| Dos llamadas a la vez | Turnos de 2,8–7,1 s (Ollama las atiende en serie; con más llamadas simultáneas la latencia crece). |
| Modelos en memoria | `qwen2.5:7b` (ctx 8192, caduca en 12 h) y `nomic-embed-text` (336 MB, de la búsqueda de conocimiento; su caducidad de 5 min no la controla la app). Sin duplicados. |

Si Ollama se cuelga sin cerrar, el turno espera 45 s antes del mensaje de problema técnico (límite existente, no lo he tocado).

## 6. Recursos (muestreo cada 5 s)

`llama-server` ~5,0–5,25 GB de RAM; CPU ~0,1 % en reposo y ~22–27 % de media mientras infiere (no es medida de GPU/Metal); app Python
43–53 MB; `ollama serve` ~25 MB. El modelo queda residente 12 h tras el último uso (configurable en `llm_keep_alive`); no hay descarga
al cerrar la app.

## 7. Calidad (mismo benchmark antes/después)

Los 8 escenarios (es/en/de) con el código anterior (copia con los ficheros `.antes_fase31`) y el nuevo: sin errores en ninguno de los dos; mismas
clases de fallo menores (muletillas iniciales, doble pregunta), 4 frente a 5 en una ejecución por escenario, diferencia dentro del ruido.
Cálculo de precio, idioma, rol, no inventar y no filtrar datos personales: sin diferencias. Las comprobaciones son heurísticas
automáticas, no una evaluación humana. Tests: 138 pasan (131 + 7 nuevos), 1 excluido como antes.

## 8. Qué no está probado

Llamadas reales con voz; audio audible de extremo a extremo; latencia con TTS y modelo trabajando a la vez; interrupción (barge-in);
carga con la caché de disco realmente fría tras mis cambios; reinicio de Ollama; memoria bajo presión; cuánto de la carga lenta se debe
a que el modelo está en el T5 (habría que copiarlo al disco interno, que está casi lleno, y no lo he hecho); interfaz; Windows.
No he cambiado variables del servidor de Ollama (flash attention, paralelismo) ni el modelo.

## 9. Siguiente palanca, si se quiere seguir

Los ~300 tokens que cambian en cada turno (estado, documentos de conocimiento) cuestan ~1,35 s de lectura antes del primer token; recortarlos
con A/B de calidad es el siguiente paso medible. La generación (1,4–2,4 s) es el límite del modelo en este hardware: un modelo de 3B la
reduciría pero cambia la calidad y requiere tu decisión. Y falta una prueba con llamadas reales.
