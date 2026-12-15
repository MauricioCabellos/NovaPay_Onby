# Frontend — NovaSpace / Onby

Interfaz web del asistente de onboarding **Onby** para NovaPay, construida a partir del diseño tipo *landing* (Stitch) y adaptada para integrarse con el backend.

## Estructura

```text
frontend/
├── index.html            # Landing + chat de Onby (Tailwind CDN, un solo archivo)
└── assets/
    ├── np_logo.svg       # Logo NovaPay del navbar
    └── onby_perfil.png   # Foto de perfil de Onby (avatar del chat)
```

## Cómo ejecutarlo

No requiere instalación ni build. Basta con servir la carpeta:

```bash
python3 -m http.server 5500 --directory frontend
```

Luego abre: http://localhost:5500

> También puedes abrir `frontend/index.html` directamente en el navegador.

## Modo de operación

El archivo define un bloque `CONFIG` al inicio del script:

```js
const CONFIG = {
  API_BASE_URL: 'http://localhost:8000',
  DEMO_MODE: true,
  SESSION_KEY: 'novapay_onby_session'
};
```

| Modo | `DEMO_MODE` | Comportamiento |
|---|---|---|
| Demo | `true` | Respuestas simuladas locales. No necesita backend. |
| Integrado | `false` | Consume `POST /api/auth` y `POST /api/chat` del backend FastAPI. |

## Autenticación simulada

La interfaz pide un correo corporativo (`@novapay.cl`) antes de habilitar el chat.
En modo demo están habilitados:

- `mauricio.cabellos@novapay.cl` — Mauricio Cabellos (TI)
- `valentina.munoz@novapay.cl` — Valentina Muñoz (Marketing)
- `daniela.osorio@novapay.cl` — Daniela Osorio (TI)

La sesión se guarda en `localStorage` y puede cerrarse limpiando los datos del sitio.

## Contrato esperado con el backend (FastAPI)

### `POST /api/auth`

```json
{ "email": "mauricio.cabellos@novapay.cl" }
```

Respuesta:

```json
{ "email": "mauricio.cabellos@novapay.cl", "nombre": "Mauricio Cabellos", "area": "TI" }
```

### `POST /api/chat`

```json
{ "email": "mauricio.cabellos@novapay.cl", "pregunta": "¿Cuántos días de vacaciones tengo?" }
```

Respuesta:

```json
{
  "estado": "exito",
  "respuesta": "Te corresponden 15 días hábiles...",
  "fuentes": ["Documento de Beneficios y Compensaciones"],
  "trace_id": "trace-abc123"
}
```

## Notas

- El HTML incluye Tailwind y Google Fonts vía CDN: requiere conexión a internet.
- Las respuestas del backend se renderizan con `textContent` (sin `innerHTML`) para evitar XSS.
- Las fuentes se muestran como chips bajo cada respuesta del asistente.
