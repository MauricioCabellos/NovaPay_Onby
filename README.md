# Onby — Asistente de Onboarding con IA para NovaPay

Onby es el asistente virtual de onboarding de la empresa ficticia **NovaPay**. Responde dudas sobre políticas, beneficios, vacaciones, cursos y procesos internos usando **RAG** sobre 11 manuales corporativos simulados y un **agente con 4 herramientas** para datos dinámicos (directorio de 148 colaboradores, cálculo de vacaciones y cursos por área). Cada respuesta cita su fuente, bloquea intentos de manipulación de instrucciones y deja registro de auditoría con latencia, tokens y costo estimado.

Proyecto de la **Especialización en Desarrollo con IA Generativa (Accenture / Skillnest)** — entrega final.

## Video demostrativo (R13)

▶️ **Enlace al video:** `[COMPLETAR_ENLACE_DEL_VIDEO]`

> Reemplazar el texto anterior por el enlace público del video (máximo 5 minutos) que muestra: solución levantada con Docker, consulta de punta a punta, ataque de prompt injection bloqueado y registro de observabilidad. El guion paso a paso está en [`docs/guion_demo_video.md`](docs/guion_demo_video.md).

---

## Inicio rápido con Docker (recomendado)

Requisitos: **Docker Desktop** abierto y una **API Key de Google Gemini** (gratuita en Google AI Studio).

```bash
# 1. Clonar el repositorio
git clone https://github.com/MauricioCabellos/NovaPay_Onby.git
cd NovaPay_Onby

# 2. Crear el archivo de variables de entorno y colocar tu clave
cp .env.example .env
# editar .env y reemplazar GEMINI_API_KEY por tu clave real (el .env no se sube a Git)

# 3. Levantar todo (API + agente + frontend + ChromaDB)
docker compose up --build
```

Abre **http://localhost:8000** en el navegador.

- La misma dirección sirve la página web y la API (no hay que configurar CORS ni puertos extra).
- **Primer arranque:** el contenedor indexa los 242 fragmentos del corpus (tarda unos 5 minutos por la cuota de la cuenta gratuita de embeddings). El `healthcheck` espera hasta 5 minutos durante ese proceso.
- **Arranques siguientes:** el índice queda en el volumen `chroma_db` y el contenedor está listo en segundos.
- Los registros de auditoría quedan en el volumen `audit_logs` y en `logs/onboarding_audit.jsonl` dentro del contenedor.
- Para detener: `docker compose down` (sin `-v`, así se conservan los volúmenes).

Verificar que quedó arriba:

```bash
docker compose ps
curl http://localhost:8000/salud
```

### Usuarios de prueba (autenticación simulada)

La interfaz pide un correo `@novapay.cl` que exista en `data/colaboradores.json`:

| Correo | Nombre | Área |
|---|---|---|
| `mauricio.cabellos@novapay.cl` | Mauricio Cabellos | TI |
| `valentina.munoz@novapay.cl` | Valentina Muñoz | Marketing |
| `daniela.osorio@novapay.cl` | Daniela Osorio | TI |

Un dominio distinto (por ejemplo `@gmail.com`) se rechaza con `400` y un correo corporativo no registrado con `401`.

---

## Instalación local (sin Docker)

Requisitos: **Python 3.10 o superior** (probado con 3.12), Git y una API Key de Google Gemini.

```bash
git clone https://github.com/MauricioCabellos/NovaPay_Onby.git
cd NovaPay_Onby

python3 -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env                # editar .env y colocar tu GEMINI_API_KEY real
```

### Indexar el corpus (R6)

```bash
# Indexa solo si la base vectorial está vacía; si se re-ejecuta NO duplica fragmentos
python3 -m src.rag_indexer indexar

# Búsqueda de prueba: muestra los chunks recuperados con su fuente
python3 -m src.rag_indexer buscar "¿Cuántos días de vacaciones tengo?" --area TI --k 3

# Reconstruir el índice desde cero (por ejemplo, tras editar un manual)
python3 -m src.rag_indexer indexar --forzar
```

> La primera indexación tarda unos 5 minutos (242 chunks en lotes de 25 con pausa de 25 s por la cuota gratuita). La API también indexa automáticamente al arrancar si el índice está vacío.

### Ejecutar la aplicación

```bash
python3 -m src.main
```

Abre **http://localhost:8000**. Alternativa para desarrollo de la interfaz: `python3 -m http.server 5500 --directory frontend` y abrir `http://localhost:5500` (la página detecta que se sirve en el puerto 5500 y consume la API en `http://localhost:8000`).

### Ejemplo de uso por consola / API

```bash
# Salud
curl http://localhost:8000/salud

# Autenticación simulada
curl -X POST http://localhost:8000/api/auth \
  -H "Content-Type: application/json" \
  -d '{"email":"mauricio.cabellos@novapay.cl"}'

# Consulta completa (JSON)
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"email":"mauricio.cabellos@novapay.cl","pregunta":"¿Cuántos días de vacaciones tengo?"}'

# Consulta en streaming (Server-Sent Events)
curl -N -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"email":"mauricio.cabellos@novapay.cl","pregunta":"¿Quién es el VP de Ingeniería?"}'
```

También puedes ejecutar la demostración de consola de los 3 casos (consulta con RAG, directorio y ataque bloqueado):

```bash
python3 ejemplo_gate_2.py
```

---

## Endpoints de la API (R7)

Documentación interactiva generada por FastAPI: **http://localhost:8000/docs**

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/salud` | Verificación de disponibilidad (`/api/health` y `/health` son alias) |
| POST | `/api/auth` | Valida correo `@novapay.cl` en el directorio y devuelve `email`, `nombre`, `area`, `cargo` |
| POST | `/api/chat` | Consulta al agente; devuelve `estado`, `codigo`, `respuesta`, `fuentes`, `trace_id` |
| POST | `/api/chat/stream` | La misma consulta entregada por partes (SSE): eventos `fuentes`, `chunk`, `fin`, `error` |
| GET | `/docs` | Documentación Swagger/OpenAPI |
| GET | `/` | Interfaz web (frontend entregado) |

- Los cuerpos de entrada se validan con **Pydantic** (`email` y `pregunta` con largo y obligatoriedad).
- **Todos los errores comparten el mismo formato JSON**:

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

Códigos usados: `CORREO_NO_CORPORATIVO`, `PREGUNTA_VACIA`, `VALIDACION` (422), `ACCESO_DENEGADO` (401), `DIRECTORIO_NO_DISPONIBLE` (503), `NO_ENCONTRADO` (404) y `ERROR_INTERNO` (500). En `/api/chat`, los estados de negocio son `exito` (200), `bloqueado` (200), `rechazado` (401) y `error` (500), y las excepciones nunca escapan sin control.

### Ejemplo de respuesta exitosa de `/api/chat`

```json
{
  "estado": "exito",
  "codigo": null,
  "trace_id": "trace-abc1234567",
  "respuesta": "Tienes aproximadamente 13.8 días hábiles acumulados... Fuente: Calendario Laboral y Vacaciones",
  "fuentes": ["Calendario Laboral y Vacaciones"],
  "colaborador": "Mauricio Cabellos",
  "area": "TI"
}
```

---

## Pruebas automáticas (R8)

```bash
source venv/bin/activate
python3 -m pytest -v
```

- **106 pruebas** que pasan en ~1 segundo y **no llaman al modelo real ni generan embeddings**: usan modelos, retrievers y Chroma simulados (dobles de prueba).
- `tests/test_criterios_gate.py`: una prueba explícita por cada criterio no negociable del Gate.
- `tests/test_requisitos_entrega.py`: pruebas explícitas de la entrega final:
  - **R4:** plantilla con mensajes `system` y `human` separados y respuesta como texto.
  - **R5:** las 3 capas de prevención de prompt injection y bloqueo antes de llamar al LLM.
  - **R6:** corpus de al menos 3 documentos, indexación idempotente (no duplica) y búsqueda que muestra chunks.
  - **R7:** `/salud`, validación, `/docs` y errores con formato JSON uniforme.
  - **R12:** línea de auditoría con latencias por etapa, tokens de entrada/salida y costo estimado.
  - **R10:** `.env` ignorado y `.env.example` sin claves reales.
- Pruebas adicionales de autenticación, seguridad, pipeline de texto, herramientas, agente, streaming, API y auditoría.

---

## Arquitectura y documentación (R9, R2, R3)

- **[`docs/arquitectura.md`](docs/arquitectura.md)**: diagrama de arquitectura, diagrama de flujo de una consulta (Mermaid) y justificación de las decisiones técnicas: por qué RAG + agentes (R3), modelo elegido, `chunk_size=500`/`overlap=50`, `k=3`, herramientas y separación de fuentes, seguridad y observabilidad.
- [`docs/decision_arquitectura.md`](docs/decision_arquitectura.md): comparación de modelos (costo, latencia, estabilidad) y justificación de `gemini-3.5-flash-lite`.
- [`docs/ficha_diseno_funcional.md`](docs/ficha_diseno_funcional.md): problema de negocio, requisitos funcionales/no funcionales y criterios de aceptación.
- [`docs/limites_autonomia_agente.md`](docs/limites_autonomia_agente.md): herramientas, nivel de riesgo y revisión de trazas.
- [`docs/guion_demo_video.md`](docs/guion_demo_video.md): guion cronometrado del video demostrativo (R13).
- [`docs/tareas_pendientes.md`](docs/tareas_pendientes.md): plan de trabajo y estado de las fases.
- [`frontend/README.md`](frontend/README.md): detalle del frontend y contrato de la API.

### Uso de LangChain (R2)

| Componente | Dónde se usa |
|---|---|
| Modelo de chat (`ChatGoogleGenerativeAI`) | `src/agente.py` |
| `ChatPromptTemplate` (system + human) | `src/prompts.py` |
| Herramientas `@tool` | `src/herramientas.py` (4 herramientas) |
| Retriever + vector store (`Chroma`, `GoogleGenerativeAIEmbeddings`) | `src/vectorstore.py` |
| Splitter (`RecursiveCharacterTextSplitter`) | `src/pipeline_texto.py` |

Se implementaron **RAG y agentes** (2 de las 3 técnicas de R3); la justificación y el descarte de cadenas LCEL fijas están en `docs/arquitectura.md`.

### Prevención de prompt injection (R5)

1. **Separación de roles:** `ChatPromptTemplate` con mensajes `system` y `human` separados (`src/prompts.py`).
2. **Contexto delimitado:** la plantilla humana y los resultados de las herramientas se envían dentro de `<contexto>...</contexto>` (`src/seguridad.py`, `src/agente.py`).
3. **Detección de patrones antes del LLM:** regex multilingües en `detectar_inyeccion` (`src/seguridad.py`); el ataque se bloquea sin llamar al modelo y se audita como `INTENTO_PROMPT_INJECTION`. Los documentos recuperados que contienen patrones sospechosos se descartan.
4. **Datos sensibles en logs:** RUT, tarjetas, correos y teléfonos se enmascaran con `redactar_datos_sensibles`.

La demo `ejemplo_gate_2.py` incluye el caso de ataque bloqueado.

---

## Observabilidad (R12)

Cada consulta agrega **una línea JSON** a `logs/onboarding_audit.jsonl` (en Docker: `/app/logs/onboarding_audit.jsonl`, volumen `audit_logs`). Incluye fecha, pregunta redactada, latencias por etapa, tokens de entrada/salida y costo estimado:

```json
{"timestamp":"2026-12-17T03:50:53.068449Z","level":"INFO","evento":"CONSULTA_EXITOSA","trace_id":"trace-6f565e6d7f","usuario_email":"mauricio.cabellos@novapay.cl","usuario_area":"TI","estado_seguridad":"APROBADO","pregunta":"¿Cuántos días de vacaciones tengo?","tipo_ejecucion":"Gemini Tool Binding Directo (streaming)","herramientas_ejecutadas":1,"fuentes":["Calendario Laboral y Vacaciones"],"modelo":"gemini-3.5-flash-lite","latencias_ms":{"autenticacion":0.3,"seguridad":0.2,"herramientas":850.4,"modelo":2100.7,"total":2955.1},"tokens_entrada":1840,"tokens_salida":145,"costo_estimado_usd":0.000242}
```

- `latencias_ms`: `autenticacion` (validación de identidad), `seguridad` (detección de inyección), `herramientas` (suma de ejecuciones de herramientas), `modelo` (suma de llamadas al LLM) y `total`.
- `tokens_entrada` / `tokens_salida`: acumulados por todas las rondas del agente, según `usage_metadata` del modelo.
- `costo_estimado_usd`: calculado con las tarifas configurables `COSTO_ENTRADA_POR_MILLON_USD` (por defecto `0.10`) y `COSTO_SALIDA_POR_MILLON_USD` (por defecto `0.40`).
- Las consultas bloqueadas, rechazadas o con error también escriben su línea (con tokens y costo en `0`).
- Ver los últimos registros en Docker:

```bash
docker compose exec onby tail -n 5 /app/logs/onboarding_audit.jsonl
```

---

## Docker (R11)

- **`Dockerfile`**: imagen `python:3.12-slim`, instala `requirements.txt`, copia `src/`, `data/` y `frontend/`, corre con un usuario sin privilegios (`onby`) y expone el puerto `8000` con `HEALTHCHECK` contra `/api/health`.
- **`docker-compose.yml`**: servicio `onby`, publica `${API_PORT:-8000}:8000`, carga las variables desde `.env` en tiempo de ejecución (`env_file`, nunca dentro de la imagen), monta los volúmenes `chroma_db` y `audit_logs` y espera hasta 5 minutos el primer arranque mientras indexa.
- **`.dockerignore`**: excluye `venv/`, `.env`, `.git/`, `chroma_db/`, `logs/`, `tests/`, `docs/` y archivos locales.
- **Secretos (R10):** `.env` está en `.gitignore`; solo se versiona `.env.example` con valores de ejemplo (`tu_api_key_aqui`). No hay claves reales en el historial de Git.

---

## Estructura del proyecto

```text
├── Dockerfile / docker-compose.yml / .dockerignore
├── requirements.txt / pytest.ini / .env.example / .gitignore
├── README.md
├── ejemplo_gate_2.py              # demo de consola: RAG, directorio y ataque bloqueado
├── api/main.py                    # punto de entrada alternativo: uvicorn api.main:app
├── data/
│   ├── colaboradores.json         # 148 colaboradores simulados
│   └── corpus_onboarding/         # 11 manuales markdown simulados
├── docs/                          # arquitectura, decisiones, ficha funcional, guion video
├── frontend/                      # landing + chat (HTML/Tailwind/JS) y assets
├── src/
│   ├── main.py                    # API FastAPI + sirve el frontend
│   ├── agente.py                  # agente LangChain, loop de herramientas, streaming, métricas
│   ├── prompts.py                 # ChatPromptTemplate system/human
│   ├── seguridad.py               # 3 capas anti prompt injection + redacción
│   ├── autenticacion.py           # login simulado por correo corporativo
│   ├── pipeline_texto.py          # carga y chunking del corpus
│   ├── vectorstore.py             # ChromaDB + embeddings + retriever con filtro por área
│   ├── rag_indexer.py             # CLI: indexar (idempotente) y buscar
│   ├── herramientas.py            # 4 herramientas @tool
│   ├── auditoria.py               # log JSONL estructurado y redacción
│   ├── config.py                  # configuración y tarifas de costo
│   └── cliente_llm.py             # cliente HTTP base del módulo 1 (referencia, no se usa en el flujo actual)
└── tests/                         # 106 pruebas automáticas sin llamadas reales al LLM
```

---

## Cumplimiento de requisitos de la entrega final

| ID | Requisito | Dónde se cumple / evidencia |
|---|---|---|
| R1 | Aplicación funcional, se instala con el README y responde una consulta de punta a punta | Este README (Docker e instalación local), `src/main.py`, `frontend/index.html`, prueba en `/api/chat` y `/api/chat/stream` |
| R2 | Uso de LangChain (modelo de chat, `ChatPromptTemplate`, `@tool` y retriever) | `src/agente.py`, `src/prompts.py`, `src/herramientas.py`, `src/vectorstore.py`, `src/pipeline_texto.py`; tabla en este README y `docs/arquitectura.md` |
| R3 | Al menos 2 de 3 técnicas: RAG y agentes, con justificación en `docs/` | `src/vectorstore.py` + `src/agente.py`; justificación en `docs/arquitectura.md` (§3.1) |
| R4 | Plantilla con instrucciones de sistema y humanas separadas; respuesta como texto | `src/prompts.py` (`ChatPromptTemplate` system + human), pruebas `test_r4_*` |
| R5 | 3 capas contra prompt injection visibles en código y ataque bloqueado en la demo | `src/prompts.py`, `src/seguridad.py`, `src/agente.py`; `ejemplo_gate_2.py` caso 3; pruebas `test_r5_*` y `tests/test_seguridad.py` |
| R6 | Corpus ≥3 documentos, comando de indexación sin duplicar y búsqueda que muestre chunks | `data/corpus_onboarding/` (11 manuales), `src/rag_indexer.py` (`indexar`, `buscar`), `src/vectorstore.py`; pruebas `test_r6_*` |
| R7 | FastAPI con `/salud` y endpoint de consulta, validación Pydantic, errores JSON uniformes y `/docs` | `src/main.py` (implementación) y `api/main.py` (reexporta `app` para `uvicorn api.main:app`); pruebas `test_r7_*` y `tests/test_api.py` |
| R8 | `pytest -v` con pruebas para R4, R5, R6 y R7 sin llamar al modelo real | `tests/test_requisitos_entrega.py`, `tests/test_criterios_gate.py` y resto de `tests/` (106 pruebas) |
| R9 | README para instalar y ejecutar; diagramas de arquitectura y de flujo; justificación de decisiones | Este README, `docs/arquitectura.md` (Mermaid), `docs/decision_arquitectura.md`, `docs/ficha_diseno_funcional.md` |
| R10 | Sin claves en el repositorio; `.env` en `.gitignore`; `.env.example` sin valores reales | `.gitignore`, `.env.example`; prueba `test_r10_*`; historial de Git sin `.env` |
| R11 | `Dockerfile` y `docker-compose.yml`; `docker compose up` levanta todo; secreto por `.env` y vector store en volumen | `Dockerfile`, `docker-compose.yml`, `.dockerignore`; volúmenes `chroma_db` y `audit_logs` |
| R12 | Cada consulta agrega una línea a `logs/*.jsonl` con fecha, pregunta, latencia por etapa, tokens de entrada/salida y costo estimado | `src/agente.py` (`_registrar...` métricas), `src/auditoria.py`, `logs/onboarding_audit.jsonl`; pruebas `test_r12_*` |
| R13 | Video demostrativo de máximo 5 minutos con Docker, consulta, ataque bloqueado y observabilidad; enlace en el README | Sección **Video demostrativo** de este README + guion en `docs/guion_demo_video.md` |

---

## Notas y limitaciones

- La autenticación es simulada (correo corporativo contra el directorio ficticio); no hay contraseña ni sesión en servidor.
- La sesión del navegador se guarda en `localStorage` y puede cerrarse limpiando los datos del sitio.
- El frontend incluye Tailwind y Google Fonts vía CDN, por lo que requiere conexión a internet para el diseño completo; la API funciona sin eso.
- No hay memoria conversacional entre preguntas: cada consulta es independiente.
- El costo registrado es una estimación configurable con tarifas por millón de tokens; no reemplaza la facturación real del proveedor.
- El corpus y los datos de colaboradores son simulados con fines académicos.
