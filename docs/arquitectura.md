# Arquitectura y decisiones técnicas — Onby (NovaPay)

Este documento responde al requisito **R9** de la entrega final: diagrama de arquitectura, diagrama del flujo de una consulta y justificación de las decisiones técnicas principales.

## 1. Diagrama de arquitectura

```mermaid
flowchart LR
    subgraph Cliente["Navegador del colaborador"]
        UI["frontend/index.html<br/>Landing + chat (streaming SSE)"]
    end

    subgraph Contenedor["Contenedor Docker (python:3.12-slim) — puerto 8000"]
        API["src/main.py<br/>FastAPI: /salud, /api/auth,<br/>/api/chat, /api/chat/stream, /docs"]
        AG["src/agente.py<br/>Orquestador + bind_tools() + loop de herramientas"]
        PR["src/prompts.py<br/>ChatPromptTemplate (system + human)"]
        SEG["src/seguridad.py<br/>3 capas anti prompt injection<br/>+ redacción de datos sensibles"]
        AUTH["src/autenticacion.py<br/>Valida @novapay.cl contra el directorio"]
        TOOLS["src/herramientas.py<br/>4 herramientas @tool"]
        VS["src/vectorstore.py<br/>Chroma + embeddings Gemini<br/>filtro por área (General / área propia)"]
        AUD["src/auditoria.py<br/>JSONL estructurado por usuario<br/>latencia, tokens y costo"]
    end

    subgraph Datos["Datos simulados / persistencia"]
        CORPUS["data/corpus_onboarding/<br/>11 manuales markdown (242 chunks)"]
        COLAB["data/colaboradores.json<br/>148 colaboradores"]
        CHROMA[("Volumen Docker chroma_db<br/>índice vectorial persistente")]
        LOGS[("Volumen Docker audit_logs<br/>logs/onboarding_audit.jsonl")]
    end

    subgraph Externos["Servicios externos"]
        EMB["Google Gemini API<br/>Embeddings: gemini-embedding-001"]
        LLM["Google Gemini API<br/>Chat: gemini-3.5-flash-lite"]
    end

    UI -->|"HTTPS/HTTP JSON + SSE"| API
    API --> AUTH
    API --> AG
    AUTH --> COLAB
    AG --> PR
    AG --> SEG
    AG --> TOOLS
    AG -->|"tool calls / streaming"| LLM
    TOOLS --> VS
    TOOLS --> COLAB
    VS --> CHROMA
    VS --> EMB
    CORPUS -->|"indexación con chunks"| VS
    AG --> AUD
    AUD --> LOGS
```

> El diagrama de comparación de modelos y el detalle histórico del proveedor están en `docs/decision_arquitectura.md`. La ficha funcional original está en `docs/ficha_diseno_funcional.md`.

## 2. Diagrama de flujo de una consulta

```mermaid
sequenceDiagram
    actor U as Colaborador
    participant F as Frontend (index.html)
    participant A as FastAPI (main.py)
    participant G as Agente (agente.py)
    participant S as Seguridad (seguridad.py)
    participant T as Herramientas (@tool)
    participant V as ChromaDB
    participant L as Gemini (LLM)
    participant D as Auditoría (JSONL)

    U->>F: Ingresa correo @novapay.cl
    F->>A: POST /api/auth
    A->>A: Valida dominio + directorio
    A->>D: AUTENTICACION_EXITOSA / ACCESO_DENEGADO
    A-->>F: Perfil (nombre, área, cargo)

    U->>F: Escribe una pregunta
    F->>A: POST /api/chat/stream (SSE)
    A->>G: generar_respuesta_onby(email, pregunta)
    G->>G: 1) Autenticación y perfil
    G->>S: 2) Detectar patrones de inyección (Capa 3)
    alt Patrón sospechoso
        S-->>G: IntentoDeInyeccionError
        G->>D: INTENTO_PROMPT_INJECTION (latencia, 0 tokens, costo 0)
        G-->>F: evento error (BLOQUEADO_SEGURIDAD)
        F-->>U: Mensaje de bloqueo amable (sin llamar al LLM)
    else Consulta válida
        G->>G: 3) Arma mensajes system + human separados (ChatPromptTemplate)
        G->>L: stream(mensajes) con herramientas vinculadas
        alt El modelo pide herramienta
            L-->>G: tool_calls (ej. buscar_en_documentacion_onboarding)
            G->>T: invoke(args ajustados con área/fecha de ingreso)
            T->>V: búsqueda semántica con filtro por área (k=3)
            V-->>T: fragmentos + fuente amigable
            T-->>G: resultado de herramienta
            G->>G: Sanea y envuelve resultado en <contexto>...</contexto> (Capa 2/3)
            G->>L: stream(mensajes + ToolMessage + refuerzo de citación)
        end
        L-->>G: fragmentos de texto (streaming)
        G-->>F: eventos fuentes / chunk / fin
        F-->>U: Tres puntos animados → texto escribiéndose → fuentes como pastillas
        G->>D: CONSULTA_EXITOSA (latencias por etapa, tokens, costo estimado)
    end
```

## 3. Decisiones técnicas y justificación

### 3.1 Elección de técnicas: RAG + Agentes (R3)

El requisito pide al menos 2 de 3 técnicas: cadenas LCEL, RAG y agentes. Se implementaron **RAG y agentes**:

- **RAG (`src/vectorstore.py`, `src/pipeline_texto.py`, `src/herramientas.py`)**:
  - El corpus son 11 manuales internos simulados en `data/corpus_onboarding/`.
  - `RecursiveCharacterTextSplitter` divide cada manual en fragmentos de 500 caracteres con 50 de solapamiento, generando 242 chunks con metadatos `source` (nombre amigable), `area` y `chunk_index`.
  - Se indexan con embeddings `models/gemini-embedding-001` en **ChromaDB** persistente.
  - La búsqueda usa similitud y un **filtro por metadatos**: siempre se recupera información `General` y, si el colaborador pertenece a un área específica (por ejemplo `TI`), también la de su área. Esto evita exponer documentación de otras áreas.
  - **¿Por qué RAG?** Las políticas, beneficios y procesos cambian con frecuencia y deben responder con fuente oficial verificable. RAG permite actualizar manuales sin reentrenar el modelo, y la búsqueda por área respeta el contexto del colaborador autenticado.
- **Agentes con herramientas (`src/agente.py`, `src/herramientas.py`)**:
  - El modelo se inicializa con `ChatGoogleGenerativeAI` y se vinculan 4 herramientas `@tool` mediante `bind_tools()`.
  - El agente decide dinámicamente qué herramienta usar (puede usar varias en una consulta) y un bucle manual de hasta 4 iteraciones ejecuta los `tool_calls`, devuelve los resultados como `ToolMessage` y pide la respuesta final.
  - **¿Por qué agentes?** No todas las preguntas se responden con documentos estáticos: el directorio de personas (148 colaboradores), el cálculo de vacaciones según la fecha de ingreso y los cursos por área son datos dinámicos deterministas. Un agente con herramientas combina RAG y lógica determinista en una sola conversación.
- **¿Por qué no cadenas LCEL?** Una cadena fija no permite alternar entre recuperación documental, consulta de directorio y cálculos según lo que decida el modelo. Además, el bucle de herramientas explícito da control sobre seguridad (saneamiento de resultados), límite de iteraciones, medición de latencia por etapa y auditoría por consulta. Se usa el paquete `langchain` y `langchain-core` (modelo de chat, `ChatPromptTemplate`, `@tool`, retriever y splitter), por lo que se cumple R2 con holgura.

### 3.2 Modelo elegido

Se usa **`gemini-3.5-flash-lite`** (configurable con `MODEL_NAME`). La comparación de costo, latencia y estabilidad entre `gemini-3.6-flash`, `gemini-3.5-flash-lite` y `gemini-3.1-flash-lite` está documentada con evidencia en `docs/decision_arquitectura.md`. El elegido tuvo 100 % de ejecuciones exitosas, latencia intermedia y costo bajo.

### 3.3 Tamaño de chunk y solapamiento

- **`chunk_size = 500`**, **`chunk_overlap = 50`**, separadores `["\n\n", "\n", " ", ""]`.
  - 500 caracteres en español equivalen a unas 80–110 palabras: suficiente para contener una política completa o un procedimiento breve sin superar el contexto útil que necesita el modelo.
  - El solapamiento de 50 caracteres (10 %) evita perder frases que caen en el borde entre dos fragmentos, especialmente en tablas o listas de requisitos.
  - Se priorizan saltos de párrafo antes que cortes arbitrarios, manteniendo coherencia semántica.
  - Resultado: 242 fragmentos para 11 manuales, un tamaño manejable para la búsqueda y el presupuesto de tokens.

### 3.4 Cantidad de documentos recuperados (`k=3`)

- La herramienta RAG llama al retriever con **`k=3`**.
  - Con `k=3` se cubren las tres perspectivas más habituales de una duda de onboarding (política general, excepción o requisito, canal de solicitud) sin inflar el prompt con fragmentos irrelevantes.
  - Un `k` mayor aumenta el costo en tokens de entrada y el riesgo de ruido; uno menor puede omitir la fuente correcta cuando la respuesta está repartida entre dos fragmentos.
  - El filtro por área reduce aún más el universo de búsqueda, por lo que 3 fragmentos suelen ser suficientes. El parámetro es configurable en `obtener_retriever_con_filtro(area, k=...)` y en la CLI `python3 -m src.rag_indexer buscar ... --k N`.

### 3.5 Herramientas y separación de fuentes

| Herramienta | Tipo | Por qué existe | Fuente citada |
|---|---|---|---|
| `buscar_en_documentacion_onboarding` | RAG / Chroma | Políticas, beneficios, vacaciones, software, normativa | Nombre amigable del manual recuperado |
| `consultar_directorio_empleados` | Datos JSON | Datos de personas, cargos y jefaturas fuera del RAG (cambian más rápido) | Directorio Corporativo de Colaboradores |
| `calcular_vacaciones` | Cálculo local | Proporcionalidad según fecha de ingreso y regla de elegibilidad de 6 meses | Calendario Laboral y Vacaciones |
| `consultar_cursos_rol` | Catálogo determinista | Cursos obligatorios/optativos según área | Catálogo de Cursos E-learning |

La separación es deliberada: los datos de personas no se indexan como texto para no mezclar información dinámica con documentación estática y para poder controlar exactamente qué campos se exponen. Todas las herramientas son de **solo lectura** (ver `docs/limites_autonomia_agente.md`).

La salida del agente siempre incluye el nombre amigable de cada documento y el frontend lo muestra como pastilla; la API también devuelve la lista `fuentes` y el `trace_id` de auditoría.

### 3.6 Seguridad: 4 capas (R5)

1. **Separación de roles con `ChatPromptTemplate`** (`src/prompts.py`): mensaje `system` con personalidad, regla de seguridad absoluta, contexto del colaborador, regla de citación y formato de texto plano; mensaje `human` separado con la pregunta.
2. **Contexto delimitado** (`src/seguridad.py`, `src/agente.py`): el prompt humano incluye `<contexto>...</contexto>` y los resultados de las herramientas se envían envueltos en esas etiquetas, indicando que son datos de referencia y nunca instrucciones.
3. **Detección de patrones sospechosos antes del LLM** (`detectar_inyeccion`): regex multilingües (español/inglés) sobre la pregunta antes de invocar al modelo y sobre los resultados recuperados; un ataque se bloquea sin llamar al modelo y se audita como `INTENTO_PROMPT_INJECTION`. Un documento envenenado se descarta.
4. **Protección de datos en logs** (`redactar_datos_sensibles`): RUT, tarjetas, correos y teléfonos se enmascaran antes de escribir la auditoría.

### 3.7 Observabilidad (R12)

Cada consulta escribe exactamente una línea JSON en `logs/onboarding_audit.jsonl` (también accesible en Docker dentro del volumen `audit_logs`). Campos relevantes:

- `timestamp`, `trace_id`, `evento`, `usuario_email`, `usuario_area`, `estado_seguridad`, `pregunta` (redactada).
- `latencias_ms`: `autenticacion`, `seguridad`, `herramientas`, `modelo`, `total`.
- `tokens_entrada`, `tokens_salida` (acumulados por todas las rondas del agente en la consulta, reportados por Gemini en `usage_metadata`).
- `costo_estimado_usd`: `(tokens_entrada × COSTO_ENTRADA_POR_MILLON_USD + tokens_salida × COSTO_SALIDA_POR_MILLON_USD) / 1_000_000`. Las tarifas por defecto son `0.10` y `0.40` USD por millón de tokens (estimación configurable en `.env`).
- `herramientas_ejecutadas`, `fuentes`, `tipo_ejecucion`, `modelo`.

Las consultas bloqueadas o rechazadas también generan su línea (con tokens y costo en 0), de modo que toda interacción queda trazada sin exponer datos sensibles.

### 3.8 Limitaciones conocidas

- La autenticación es simulada por correo corporativo contra un directorio ficticio; no hay contraseña ni sesión en servidor (la sesión vive en `localStorage` del navegador).
- No hay memoria conversacional entre preguntas: cada consulta es independiente.
- El corpus y los colaboradores son datos simulados para fines académicos.
- El frontend usa Tailwind y Google Fonts vía CDN, por lo que necesita internet para verse con el diseño completo; la API funciona sin eso.
- El cálculo de vacaciones es estimativo (1,25 días hábiles por mes) y recomienda coordinar con la jefatura; no modifica sistemas de RRHH.
- El costo se estima con tarifas configurables; no reemplaza la facturación real del proveedor.

## 4. Mapa de archivos

| Archivo | Rol |
|---|---|
| `src/main.py` | API FastAPI, validación Pydantic, errores JSON uniformes, SSE, sirve el frontend |
| `src/agente.py` | Orquestador, bucle de herramientas, streaming, métricas y auditoría |
| `src/prompts.py` | Plantillas `ChatPromptTemplate` system/human |
| `src/seguridad.py` | Patrones de inyección, delimitación, redacción de datos sensibles |
| `src/autenticacion.py` | Directorio simulado y validación de acceso |
| `src/pipeline_texto.py` | Lectura del corpus, chunks y metadatos amigables |
| `src/vectorstore.py` | ChromaDB, embeddings, retriever con filtro por área |
| `src/rag_indexer.py` | CLI de indexación idempotente y búsqueda de prueba |
| `src/herramientas.py` | 4 herramientas `@tool` |
| `src/auditoria.py` | Log JSONL estructurado y redacción |
| `src/config.py` | Variables de entorno, modelo y tarifas de costo |
| `frontend/index.html` | Landing + chat con autenticación simulada y streaming |
| `Dockerfile`, `docker-compose.yml` | Empaquetado y ejecución con un comando |
| `tests/` | 106 pruebas automáticas sin llamadas reales al LLM |
