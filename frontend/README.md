# Frontend — NovaSpace / Onby

Interfaz web del asistente de onboarding **Onby** para NovaPay, construida a partir del diseño tipo *landing* (Stitch) y adaptada para integrarse con el backend.

## Estructura

```text
frontend/
├── index.html              # Landing + chat de Onby (Tailwind CDN)
└── assets/
    ├── np_logo.svg         # Logo NovaPay del navbar
    ├── onby_flotante.png   # Personaje 3D de Onby que flota en la portada (1024x1024)
    └── onby_perfil.png     # Foto de perfil de Onby (avatar del chat)
```

## Cómo ejecutarlo

Requiere dos procesos: el **backend** (agente Onby) y el **frontend** (página web).

### 1. Backend (API)

```bash
source venv/bin/activate
python3 -m src.main
```

Queda disponible en `http://localhost:8000` (documentación interactiva en `/docs`).
La primera ejecución indexa el corpus en ChromaDB y puede tardar unos minutos.

### 2. Frontend

```bash
python3 -m http.server 5500 --directory frontend
```

Luego abre: http://localhost:5500

> También puedes abrir `frontend/index.html` directamente en el navegador, siempre que la API esté corriendo.

## Modo de operación

El archivo define un bloque `CONFIG` al inicio del script:

```js
const CONFIG = {
  API_BASE_URL: 'http://localhost:8000',
  DEMO_MODE: false,
  SESSION_KEY: 'novapay_onby_session'
};
```

| Modo | `DEMO_MODE` | Comportamiento |
|---|---|---|
| Integrado (actual) | `false` | Consume `POST /api/auth` y `POST /api/chat/stream` del backend FastAPI. |
| Demo | `true` | Respuestas simuladas locales. No necesita backend. |

## Autenticación simulada

La interfaz pide un correo corporativo (`@novapay.cl`) antes de habilitar el chat.
El correo debe existir en el directorio (`data/colaboradores.json`). Para pruebas:

- `mauricio.cabellos@novapay.cl` — Mauricio Cabellos (TI)
- `valentina.munoz@novapay.cl` — Valentina Muñoz (Marketing)
- `daniela.osorio@novapay.cl` — Daniela Osorio (TI)

La sesión se guarda en `localStorage` y puede cerrarse limpiando los datos del sitio.

## Contrato esperado con el backend (FastAPI)

### `POST /api/auth`

```json
{ "email": "mauricio.cabellos@novapay.cl" }
```

Respuesta `200`:

```json
{
  "email": "mauricio.cabellos@novapay.cl",
  "nombre": "Mauricio Cabellos",
  "area": "TI",
  "cargo": "Developer Fullstack (Evaluación)"
}
```

Errores: `400` si el dominio no es `@novapay.cl`, `401` si el correo no está registrado.

### `POST /api/chat`

```json
{ "email": "mauricio.cabellos@novapay.cl", "pregunta": "¿Cuántos días de vacaciones tengo?" }
```

Respuesta `200`:

```json
{
  "estado": "exito",
  "codigo": null,
  "respuesta": "Te corresponden 15 días hábiles...",
  "fuentes": ["Calendario Laboral y Vacaciones"],
  "trace_id": "trace-abc123",
  "colaborador": "Mauricio Cabellos",
  "area": "TI"
}
```

Estados posibles:

| `estado` | HTTP | Significado |
|---|---|---|
| `exito` | 200 | Respuesta generada con fuentes citadas. |
| `bloqueado` | 200 | Consulta detenida por los protocolos de seguridad. |
| `rechazado` | 401 | El correo no está registrado (acceso denegado). |
| `error` | 500 | Fallo técnico controlado; se informa `trace_id` para auditoría. |

### `POST /api/chat/stream`

La interfaz usa esta variante de `/api/chat` para mostrar la respuesta mientras se escribe (Server-Sent Events). Recibe el mismo cuerpo y valida igual (`400` si el correo no es corporativo o la pregunta está vacía). Devuelve `text/event-stream` con eventos `data: {...}`:

| `tipo` | Contenido | Uso en la interfaz |
|---|---|---|
| `fuentes` | `{ "fuentes": ["Documento", ...] }` | Documentos detectados; se guardan para los chips. |
| `chunk` | `{ "texto": "..." }` | Fragmento que se agrega a la burbuja de Onby. |
| `fin` | `{ "resultado": { ... } }` | Resultado final (mismo contrato que `/api/chat`). |
| `error` | `{ "resultado": { ... } }` | Consulta bloqueada, rechazada o con fallo técnico. |

Mientras espera el primer fragmento, la interfaz muestra tres puntos animados. `/api/chat` sigue disponible y devuelve la respuesta completa de una sola vez.

## Notas

- El HTML incluye Tailwind y Google Fonts vía CDN: requiere conexión a internet.
- Las respuestas del backend se renderizan con `textContent` (sin `innerHTML`) para evitar XSS.
- Las fuentes se muestran como chips bajo cada respuesta del asistente, con el nombre del documento corporativo (nunca el nombre técnico del archivo). Las líneas "Fuente: ..." que el agente incluye en el texto se eliminan al mostrarlo, para no duplicar la información.
