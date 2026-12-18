# Onby — asistente de onboarding de NovaPay

Onby es el asistente virtual de onboarding de la empresa ficticia NovaPay. Responde dudas sobre políticas, beneficios, vacaciones, cursos, personas y procesos internos combinando dos cosas: búsqueda semántica (RAG) sobre 11 manuales internos simulados y un agente con 4 herramientas para datos que no viven en los documentos (directorio de 148 colaboradores, cálculo de vacaciones y cursos por área).

Cada respuesta cita su fuente, los intentos de manipular las instrucciones se bloquean antes de llegar al modelo y cada consulta deja registro de latencia, tokens y costo. Proyecto de la Especialización en Desarrollo con IA Generativa (Accenture / Skillnest).

## Video de demostración

El video que explica cómo funciona Onby está en YouTube: **https://youtu.be/KzWg95_sVXg**

Como alternativa sin conexión, el archivo también está en el repositorio: [`docs/MauricioCabellos_Onby.mp4`](docs/MauricioCabellos_Onby.mp4) (4 min 43 s).

## Cómo ingresar

Abre **http://localhost:8000** e ingresa con el correo **`mauricio.cabellos@novapay.cl`**. No requiere contraseña: la autenticación es simulada y valida que el correo exista en el directorio de NovaPay.

## Levantar todo con Docker

Necesitas Docker Desktop abierto y una API key de Google Gemini (se obtiene gratis en Google AI Studio).

```bash
git clone https://github.com/MauricioCabellos/NovaPay_Onby.git
cd NovaPay_Onby

cp .env.example .env
# edita .env y pon tu clave real en GEMINI_API_KEY

docker compose up --build
```

Luego abre **http://localhost:8000** e ingresa con `mauricio.cabellos@novapay.cl`. El mismo contenedor sirve la página y la API, así que no hay que levantar nada más ni configurar CORS.

Detalles a tener en cuenta:

- La primera vez el contenedor indexa el corpus (242 fragmentos). Con la cuota gratuita de embeddings esto puede tardar unos 5 minutos; el healthcheck espera ese tiempo. En los arranques siguientes el índice ya está en el volumen `chroma_db` y parte en segundos.
- Para comprobar que quedó arriba: `docker compose ps` y `curl http://localhost:8000/salud`.
- Los logs de auditoría quedan en el volumen `audit_logs`. Para ver los últimos: `docker compose exec onby tail -n 5 /app/logs/onboarding_audit.jsonl`.
- Para detener: `docker compose down` (sin `-v`, para no borrar los volúmenes).

Usuarios de prueba (el correo tiene que existir en `data/colaboradores.json`):

| Correo | Nombre | Área |
|---|---|---|
| `mauricio.cabellos@novapay.cl` | Mauricio Cabellos | TI |
| `valentina.munoz@novapay.cl` | Valentina Muñoz | Marketing |
| `daniela.osorio@novapay.cl` | Daniela Osorio | TI |

Un correo de otro dominio devuelve `400` y uno `@novapay.cl` que no esté en el directorio devuelve `401`.

## Instalación local

Necesitas Python 3.10 o superior (lo probé con 3.12), Git y una API key de Gemini.

```bash
python3 -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# edita .env y coloca tu GEMINI_API_KEY real
```

`python3 -m src.main` y listo, queda en http://localhost:8000. Si prefieres levantar el frontend por separado durante el desarrollo (por ejemplo en el puerto 5500), la página detecta ese caso y consume la API en `http://localhost:8000`.

### Indexar el corpus y probar la búsqueda

```bash
# Indexa solo si la base está vacía; si lo corres de nuevo no duplica fragmentos
python3 -m src.rag_indexer indexar

# Reconstruir desde cero después de cambiar algún manual
python3 -m src.rag_indexer indexar --forzar

# Búsqueda de prueba: muestra los fragmentos recuperados y su fuente
python3 -m src.rag_indexer buscar "¿Cuántos días de vacaciones tengo?" --area TI --k 3
```

La API también indexa sola al arrancar si encuentra la base vacía, así que estos comandos son opcionales.

## Uso de la API

La documentación interactiva está en **http://localhost:8000/docs**.

| Método | Ruta | Para qué sirve |
|---|---|---|
| GET | `/salud` | Ver disponibilidad (también existen `/api/health` y `/health`) |
| POST | `/api/auth` | Valida el correo corporativo y devuelve nombre, área y cargo |
| POST | `/api/chat` | Hace una consulta y devuelve la respuesta completa en JSON |
| POST | `/api/chat/stream` | La misma consulta, pero por partes usando Server-Sent Events |
| GET | `/docs` | Swagger generado por FastAPI |
| GET | `/` | La página web |

Ejemplos con `curl`:

```bash
curl http://localhost:8000/salud

curl -X POST http://localhost:8000/api/auth \
  -H "Content-Type: application/json" \
  -d '{"email":"mauricio.cabellos@novapay.cl"}'

curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"email":"mauricio.cabellos@novapay.cl","pregunta":"¿Cuántos días de vacaciones tengo?"}'

# Streaming (cada evento viene como "data: {...}")
curl -N -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"email":"mauricio.cabellos@novapay.cl","pregunta":"¿Quién es el VP de Ingeniería?"}'
```

Los cuerpos de entrada se validan con Pydantic. Todos los errores devuelven el mismo formato JSON, por ejemplo:

```json
{
  "estado": "error",
  "codigo": "CORREO_NO_CORPORATIVO",
  "detail": "Debes ingresar un correo corporativo terminado en @novapay.cl.",
  "respuesta": "Debes ingresar un correo corporativo terminado en @novapay.cl.",
  "trace_id": "trace-1a2b3c4d5e",
  "fuentes": []
}
```

En una consulta normal `estado` puede ser `exito` (200), `bloqueado` (200, seguridad), `rechazado` (401) o `error` (500). Los códigos de error propios son `CORREO_NO_CORPORATIVO`, `PREGUNTA_VACIA`, `VALIDACION`, `ACCESO_DENEGADO`, `DIRECTORIO_NO_DISPONIBLE`, `NO_ENCONTRADO` y `ERROR_INTERNO`. El contrato detallado y los eventos del streaming están en [`frontend/README.md`](frontend/README.md).

## Pruebas

```bash
python3 -m pytest -v
```

Las pruebas no llaman al modelo real ni generan embeddings: usan modelos, retrievers y Chroma simulados, así que corren rápido y no gastan cuota. Están repartidas por tema (autenticación, seguridad, pipeline de texto, herramientas, agente, API, auditoría y streaming). Además:

- `tests/test_flujo_completo.py` cubre plantillas system/human, las tres capas contra prompt injection, indexación idempotente y búsqueda, `/salud`, errores uniformes y la línea de auditoría con latencias, tokens y costo.
- `tests/test_criterios_aceptacion.py` verifica los cuatro criterios no negociables del proyecto: sin excepciones sin control, citación de fuentes, logs sin datos sensibles y auditoría por usuario.

## Arquitectura y decisiones

El diagrama de arquitectura, el flujo de una consulta (ambos en Mermaid) y la justificación de las decisiones están en [`docs/arquitectura_final.md`](docs/arquitectura_final.md). En resumen:

- **RAG + agente** en vez de una cadena fija: los manuales se buscan en ChromaDB con embeddings de Gemini y un filtro por área; los datos dinámicos se resuelven con herramientas `@tool` que el modelo decide usar.
- **Modelo `gemini-3.5-flash-lite`**: la comparación de costo, latencia y estabilidad entre los candidatos está en [`docs/decision_arquitectura.md`](docs/decision_arquitectura.md).
- **Chunks de 500 caracteres con 50 de solapamiento y `k=3`**: el detalle del porqué está en `docs/arquitectura_final.md`.
- **LangChain**: `ChatGoogleGenerativeAI`, `ChatPromptTemplate`, `@tool`, `Chroma` con `GoogleGenerativeAIEmbeddings` y `RecursiveCharacterTextSplitter`.
- **Seguridad**: mensajes system y human separados, contexto delimitado con `<contexto>`, detección de patrones sospechosos antes de llamar al LLM y redacción de datos sensibles en los logs.

Otros documentos: [`docs/ficha_diseno_funcional.md`](docs/ficha_diseno_funcional.md) (problema y requisitos), [`docs/limites_autonomia_agente.md`](docs/limites_autonomia_agente.md) (riesgo de cada herramienta), [`docs/decision_personalizacion.md`](docs/decision_personalizacion.md) y [`frontend/README.md`](frontend/README.md).

## Observabilidad

Cada consulta agrega una línea JSON a `logs/onboarding_audit.jsonl` (dentro de Docker, `/app/logs/onboarding_audit.jsonl` en el volumen `audit_logs`). Ejemplo de una consulta exitosa:

```json
{"timestamp":"2026-12-17T04:00:17.028302Z","level":"INFO","evento":"CONSULTA_EXITOSA","trace_id":"trace-87d1a3602a","usuario_email":"mauricio.cabellos@novapay.cl","usuario_area":"TI","estado_seguridad":"APROBADO","pregunta":"¿Cuántos días de vacaciones acumulé?","tipo_ejecucion":"Gemini Tool Binding Directo (streaming)","herramientas_ejecutadas":1,"fuentes":["Calendario Laboral y Vacaciones"],"modelo":"gemini-3.5-flash-lite","latencias_ms":{"autenticacion":0.4,"seguridad":1.0,"herramientas":2.5,"modelo":3456.2,"total":3460.9},"tokens_entrada":1964,"tokens_salida":171,"costo_estimado_usd":0.000265}
```

- `latencias_ms` separa autenticación, seguridad, herramientas, modelo y total.
- `tokens_entrada` y `tokens_salida` suman todas las rondas del agente en esa consulta (se leen de `usage_metadata`).
- `costo_estimado_usd` se calcula con las tarifas configurables `COSTO_ENTRADA_POR_MILLON_USD` (0.10 por defecto) y `COSTO_SALIDA_POR_MILLON_USD` (0.40 por defecto). Es una estimación, no la factura real de Google.
- Las consultas bloqueadas o rechazadas también escriben su línea, con tokens y costo en 0.
- Antes de guardar la pregunta y los detalles se enmascaran RUT, tarjetas, correos y teléfonos.

## Docker y secretos

- `Dockerfile`: parte de `python:3.12-slim`, instala `requirements.txt`, copia `src/`, `data/` y `frontend/`, corre como usuario `onby` sin privilegios y tiene `HEALTHCHECK` contra `/api/health`.
- `docker-compose.yml`: un solo servicio (`onby`), puerto `${API_PORT:-8000}:8000`, variables desde `.env` en tiempo de ejecución, volúmenes `chroma_db` y `audit_logs` y `start_period` de 300 s para el primer indexado.
- `.dockerignore` deja fuera `venv/`, `.env`, `.git/`, `chroma_db/`, `logs/`, `tests/`, `docs/` y archivos locales.
- `.env` está en `.gitignore`; en el repositorio solo va `.env.example` con valores de ejemplo. La clave nunca se hornea en la imagen: se pasa al contenedor al arrancar.

## Estructura

```text
.
├── Dockerfile / docker-compose.yml / .dockerignore
├── requirements.txt / pytest.ini / .env.example / .gitignore
├── README.md
├── api/main.py                 # entrada alternativa: uvicorn api.main:app
├── data/
│   ├── colaboradores.json      # 148 colaboradores simulados
│   └── corpus_onboarding/      # 11 manuales markdown
├── docs/                       # arquitectura, decisiones y ficha funcional
├── frontend/
│   ├── index.html              # landing + chat
│   └── assets/                 # logo, Onby flotante y avatar
├── src/
│   ├── main.py                 # API FastAPI y montaje del frontend
│   ├── agente.py               # agente, loop de herramientas, streaming y métricas
│   ├── prompts.py              # ChatPromptTemplate system/human
│   ├── seguridad.py            # capas anti prompt injection y redacción
│   ├── autenticacion.py        # validación del correo corporativo
│   ├── pipeline_texto.py       # carga y chunking del corpus
│   ├── vectorstore.py          # ChromaDB, embeddings y retriever con filtro por área
│   ├── rag_indexer.py          # CLI para indexar y buscar
│   ├── herramientas.py         # 4 herramientas @tool
│   ├── auditoria.py            # log JSONL estructurado
│   ├── config.py               # variables de entorno y tarifas
│   └── cliente_llm.py          # cliente HTTP del módulo 1 (referencia)
└── tests/                      # pruebas automáticas sin llamadas reales al LLM
```

## Cobertura de los requisitos

| Requisito | Dónde está |
|---|---|
| R1 — app funcional y ejecutable | README (Docker y local), `frontend/index.html`, `src/main.py` |
| R2 — uso de LangChain | `src/agente.py`, `src/prompts.py`, `src/herramientas.py`, `src/vectorstore.py`, `src/pipeline_texto.py` |
| R3 — al menos 2 de 3 técnicas | RAG (`src/vectorstore.py`) + agentes (`src/agente.py`); justificación en `docs/arquitectura_final.md` |
| R4 — prompts system/human y respuesta en texto | `src/prompts.py`; pruebas en `tests/test_flujo_completo.py` (`test_prompt_separa_mensajes_de_sistema_y_usuario`, `test_agente_envia_mensajes_separados_y_devuelve_texto`) |
| R5 — 3 capas anti prompt injection | `src/prompts.py`, `src/seguridad.py`, `src/agente.py`; pruebas en `tests/test_seguridad.py` y `tests/test_flujo_completo.py` |
| R6 — corpus, indexación idempotente y búsqueda | `data/corpus_onboarding/`, `src/rag_indexer.py`, `src/vectorstore.py`; pruebas en `tests/test_flujo_completo.py` |
| R7 — API FastAPI, `/salud`, validación, errores uniformes, `/docs` | `src/main.py` y `api/main.py`; pruebas en `tests/test_api.py` y `tests/test_flujo_completo.py` |
| R8 — pruebas sin LLM real | `python3 -m pytest -v`; `tests/` |
| R9 — README, diagramas y justificación de decisiones | Este README, `docs/arquitectura_final.md` y `docs/decision_arquitectura.md` |
| R10 — sin secretos en el repo | `.gitignore`, `.env.example`; prueba en `tests/test_flujo_completo.py` |
| R11 — Docker con volumen para el vector store | `Dockerfile`, `docker-compose.yml`, `.dockerignore` |
| R12 — observabilidad por consulta | `src/agente.py`, `src/auditoria.py`, `logs/onboarding_audit.jsonl`; pruebas en `tests/test_auditoria.py` y `tests/test_flujo_completo.py` |
| R13 — video de máximo 5 minutos | YouTube: https://youtu.be/KzWg95_sVXg — copia local opcional en `docs/MauricioCabellos_Onby.mp4` |

## Limitaciones

- La autenticación es simulada: se valida el correo contra el directorio ficticio y la sesión vive en `localStorage`. No hay contraseña ni sesión de servidor.
- Cada pregunta es independiente; el chat no guarda memoria de la conversación anterior.
- El cálculo de vacaciones es estimado (1,25 días por mes) y solo recomienda coordinar con la jefatura; no modifica ningún sistema de RRHH.
- El frontend carga Tailwind y Google Fonts por CDN, así que necesita internet para verse con el diseño completo. La API funciona sin eso.
- El costo en los logs es una estimación con tarifas configurables, no el cobro real del proveedor.
- Los manuales, colaboradores y correos son datos inventados para el curso.
