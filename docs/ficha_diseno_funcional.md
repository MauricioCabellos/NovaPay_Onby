# Ficha de Diseño Funcional

## 1. Problema de negocio
El equipo de RRHH y Soporte Técnico de NovaPay atiende unas 50 consultas semanales (estimación) de nuevos colaboradores sobre procesos de inducción, manuales internos, políticas de la empresa y configuración de herramientas. Actualmente, cada consulta se responde de forma manual buscando en múltiples documentos desestructurados, lo que toma cerca de 10 minutos por respuesta y genera inconsistencias según quién responda. Este proyecto espera que cualquier colaborador u operador tenga acceso a una respuesta automatizada, precisa y respaldada con su fuente documental en menos de 30 segundo para liberar la carga de consultas de RRHH y Soporte Técnico, y agilizar la resolución de dudas de los nuevos colaboradores.


## 2. Requerimientos y alcance (MVP)

### Requerimientos funcionales
- RF-01: El colaborador envía una pregunta de texto a un endpoint de consulta y recibe una respuesta estructurada en formato JSON.
- RF-02: Cada respuesta generada incluye explícitamente al menos una fuente citada correspondiente a los documentos indexados de onboarding o responde que no conocer la información.
- RF-03: El sistema recupera los fragmentos más relevantes de la base documental aplicando RAG con filtrado o búsqueda por similitud.

### Requerimientos no funcionales
- RNF-01: El endpoint responde con un tiempo total inferior a 5 segundos en al menos 9 de cada 10 consultas de prueba.
- RNF-02: En los registros de auditoría y trazas de las consultas, no se expone contenido sensible de los documentos ni preguntas completas.
- RNF-03: El servicio se empaqueta y levanta desde cero en un contenedor siguiendo el README en menos de 10 minutos.

### Alcance
Imprescindible: RF-01, RF-02, RF-03, RNF-01, RNF-02
Deseable: Implementación de memoria de contexto entre interacciones conversacionales sucesivas.
Fuera de alcance original: conexión en tiempo real con sistemas ERP o de planillas reales de la empresa (se utilizan datos y corpus simulados). La interfaz gráfica web, inicialmente fuera de alcance, se incorporó como valor agregado con el diseño entregado (`frontend/index.html`), autenticación simulada por correo corporativo y visualización de fuentes.

## 3. Arquitectura de la solución (actualizada a la entrega final)

El diagrama vigente y el flujo de una consulta están en [`docs/arquitectura.md`](./arquitectura.md).
- **Modelo:** gemini-3.5-flash-lite (seleccionado por su estabilidad, balance de latencia y costo controlado).
- **Framework:** LangChain (`ChatGoogleGenerativeAI`, `ChatPromptTemplate`, `@tool`, retriever sobre ChromaDB, `RecursiveCharacterTextSplitter`).
- **Vector Store:** ChromaDB con persistencia local (y volumen Docker) para el almacenamiento e indexación del corpus de onboarding (242 fragmentos, chunks de 500 caracteres, solapamiento 50, filtro por área, k=3).
- **Orquestación:** Agente con 4 herramientas (`buscar_en_documentacion_onboarding`, `consultar_directorio_empleados`, `calcular_vacaciones`, `consultar_cursos_rol`) y bucle explícito de tool calls con streaming.
- **Exposición:** Servicio FastAPI con `/salud`, `/api/auth`, `/api/chat`, `/api/chat/stream` y documentación en `/docs`; además sirve el frontend en la raíz.
- **Seguridad:** 3 capas contra prompt injection + redacción de datos sensibles en logs.
- **Observabilidad:** `logs/onboarding_audit.jsonl` con una línea JSON por consulta (fecha, pregunta redactada, latencia por etapa, tokens de entrada/salida y costo estimado).
- **Empaquetado:** Imagen Docker con `docker compose up` y el índice vectorial montado como volumen.

## 4. Criterios de aceptación
- CA-01 (RF-01): Al enviar la pregunta "¿Cuáles son los beneficios de la empresa?" al endpoint de consulta, la respuesta se entrega en formato JSON estructurado con los campos de respuesta y metadatos.
- CA-02 (RF-02): Para esa misma pregunta, el sistema incluye explícitamente las fuentes citadas con su identificador de documento de onboarding correspondiente.
- CA-03 (RF-02): Ante una pregunta sobre un tema no cubierto por los manuales de onboarding, el asistente responde explícitamente que no cuenta con información en vez de inventar datos.
- CA-04 (RF-03): El flujo RAG realiza correctamente la búsqueda semántica en la base vectorial ChromaDB persistida utilizando los embeddings configurados.
- CA-05 (RNF-01): En una batería de 10 consultas de prueba automatizadas, al menos 9 responden de punta a punta en menos de 5 segundos.
- CA-06 (RNF-02): Tras la ejecución de las pruebas, los registros de auditoría y logs (`trace_id`) no exponen el contenido completo ni sensible de las preguntas o fragmentos documentales.
- CA-07 (RNF-03): Siguiendo estrictamente las instrucciones del README en un entorno limpio, el servicio se instala, indexa el corpus y responde a una consulta en menos de 10 minutos.

## 5. Plan de construcción por hitos
Horas disponibles: 20 h
Margen de imprevistos: 4 h
- H1 (3 h): Configuración del servicio base en Python y endpoint de consulta de texto con formato JSON. Cubre: RF-01. Se comprueba con: CA-01.
- H2 (3 h): Integración del flujo RAG completo con ChromaDB persistido, recuperación semántica y citación de fuentes. Cubre: RF-02, RF-03. Se comprueba con: CA-02, CA-03, CA-04.
- H3 (3 h): Instrumentación de latencia, costos por token (`usageMetadata`) y logging estructurado con `trace_id`. Cubre: RNF-02. Se comprueba con: CA-06.
- H4 (3 h): Empaquetado del servicio en contenedor (Docker) y verificación de despliegue reproducible. Cubre: RNF-03. Se comprueba con: CA-07.
- H5 (8 h): Ejecución de pruebas de rendimiento y latencia, validación de la matriz de riesgos, refinamiento de documentación (README) y ensayo de defensa. Cubre: RNF-01. Se comprueba con: CA-05.