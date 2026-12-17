# Plan de Tareas Pendientes — NovaPay Onby

Este documento detalla el orden secuencial de las etapas próximas para la evolución del proyecto **NovaPay - Onby**.

---

### Fase 1: Frontend (Diseño e Interfaz)

- [x] **Etapa 1:** Propuesta de Wireframe y estructura visual de la interfaz de chat de Onby.
- [x] **Etapa 2:** Diseño visual entregado (landing NovaSpace / Onby) e incorporado al proyecto.
- [x] **Etapa 3:** Implementación del Frontend en `frontend/index.html`:
  - Autenticación simulada por correo corporativo (`@novapay.cl`).
  - Sesión persistida en `localStorage`, nombre e iniciales dinámicas.
  - Chat integrado con el contrato de la API (`/api/auth` y `/api/chat`).
  - Render seguro de respuestas y visualización de fuentes citadas.
  - Modo demo activo (`DEMO_MODE: true`) hasta que exista el backend.
- [x] **Etapa 4:** `DEMO_MODE` en `false` con el backend FastAPI operativo e integración real verificada end-to-end.

### Fase 2: Exposición de Servicios (Backend API)

- [x] **Creación del servidor FastAPI (`src/main.py`):**
  - Endpoint `POST /api/auth` para validar el correo y devolver el perfil del colaborador.
  - Endpoint `POST /api/chat` para procesar preguntas con el agente, retornar respuesta + `fuentes` + `trace_id`.
  - Middleware CORS habilitado para el frontend (`http://localhost:5500`).
  - Endpoint `GET /api/health` para verificación de disponibilidad.
  - Manejo controlado de errores: toda respuesta mantiene el mismo formato (sin excepciones sin control).

### Fase 3: Pruebas y Validación (`tests/`)

- [x] **Suite de Pruebas Automatizadas con `pytest`** (`python3 -m pytest -v`):
  - 106 pruebas que no llaman al modelo real (usan dobles de prueba), por lo que son rápidas y no consumen cuota.
  - Pruebas unitarias para autenticación, seguridad, procesamiento del corpus, herramientas RAG y auditoría.
  - Pruebas del agente: citación de fuentes, uso de varias herramientas, bloqueo de inyección, streaming y fallos controlados.
  - Pruebas de los endpoints de FastAPI: `/salud`, códigos de respuesta, errores JSON uniformes, CORS y manejo de excepciones.
  - `tests/test_criterios_gate.py`: una prueba explícita por cada criterio no negociable del Gate.
  - `tests/test_requisitos_entrega.py`: pruebas explícitas de R4, R5, R6, R7, R10 y R12 de la entrega final.

### Fase 4: Contenedorización y Despliegue (`Dockerfile` & `docker-compose.yml`)

- [x] **Empaquetado Completo en Docker:**
  - Un solo contenedor con FastAPI + ChromaDB + frontend estático (misma dirección para página y API).
  - Orquestación con `docker compose up --build` (la página queda en `http://localhost:8000`).
  - Volúmenes persistentes para `chroma_db` (base vectorial) y `audit_logs` (auditoría).
  - Secretos leídos desde `.env` en tiempo de ejecución (nunca dentro de la imagen) y `.dockerignore` excluye `.env`, `venv/` y datos locales.
  - Healthcheck con espera de hasta 5 minutos en el primer arranque (indexación inicial del corpus).

### Fase 5: Requisitos de Entrega Final (R1–R13)

- [x] **R1–R3:** Aplicación de punta a punta, uso de LangChain (modelo de chat, `ChatPromptTemplate`, `@tool`, retriever) con RAG + agentes justificados en `docs/arquitectura.md`.
- [x] **R4–R5:** Plantilla `system`/`human` separada en `src/prompts.py`, 3 capas anti prompt injection visibles y ataque bloqueado en la demo.
- [x] **R6:** Corpus de 11 manuales, comando idempotente `python3 -m src.rag_indexer indexar` y búsqueda de prueba `python3 -m src.rag_indexer buscar "..." --area TI`.
- [x] **R7:** FastAPI con `/salud`, `/api/auth`, `/api/chat`, `/api/chat/stream`, validación Pydantic, errores con formato JSON uniforme y documentación en `/docs`.
- [x] **R8:** Pruebas pytest para R4, R5, R6 y R7 (y R10/R12) sin llamar al modelo real; `pytest -v` en verde.
- [x] **R9:** README actualizado + `docs/arquitectura.md` con diagramas Mermaid y justificación de decisiones.
- [x] **R10:** `.env` ignorado en Git, `.env.example` sin valores reales y sin claves en el historial.
- [x] **R11:** `Dockerfile` y `docker-compose.yml` funcionando con `docker compose up`.
- [x] **R12:** Observabilidad por consulta en `logs/onboarding_audit.jsonl` (fecha, pregunta redactada, latencias por etapa, tokens de entrada/salida y costo estimado).
- [x] **R9/R13:** Guion del video demostrativo en `docs/guion_demo_video.md` y espacio para el enlace en el README (el video debe grabarlo el autor y pegar el enlace).
