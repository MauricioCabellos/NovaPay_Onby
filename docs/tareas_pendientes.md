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

- [x] **Suite de Pruebas Automatizadas con `pytest`** (`python3 -m pytest`):
  - 86 pruebas que no llaman al modelo real (usan dobles de prueba), por lo que son rápidas y no consumen cuota.
  - Pruebas unitarias para autenticación, seguridad, procesamiento del corpus, herramientas RAG y auditoría.
  - Pruebas del agente: citación de fuentes, uso de varias herramientas, bloqueo de inyección y fallos controlados.
  - Pruebas de los endpoints de FastAPI: códigos de respuesta, CORS y manejo de excepciones.
  - Archivo `tests/test_criterios_gate.py` con una prueba explícita por cada criterio no negociable del Gate.

### Fase 4: Contenedorización y Despliegue (`Dockerfile` & `docker-compose.yml`)

- [ ] **Empaquetado Completo en Docker:**
  - Contenedor del backend (FastAPI + ChromaDB).
  - Contenedor del frontend (servidor estático ligero).
  - Orquestación con `docker compose up`.
