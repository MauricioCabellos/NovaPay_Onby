# Gestión de Problemas e Incidentes — NovaPay

Última actualización: Enero 2026.

---

## 1. Clasificación de Incidentes

### Nivel 1 — Crítico (P1)

- **Definición:** Caída total del servicio, brecha de seguridad, o impacto directo en clientes con pérdida de fondos.
- **Ejemplos:**
  - Plataforma NovaPay completamente inaccesible.
  - Brecha de datos de clientes confirmada.
  - Transacciones bloqueadas para todos los usuarios.
- **Tiempo de respuesta:** Inmediato (menos de 15 minutos).
- **Escalación:** CTO + Gerente de Operaciones + Legal (si aplica).

### Nivel 2 — Alto (P2)

- **Definición:** Funcionalidad crítica afectada, pero el servicio principal opera parcialmente.
- **Ejemplos:**
  - Transferencias internales con errores intermitentes.
  - App móvil no disponible para iOS o Android (no ambos).
  - Sistema de KYC caído (afecta altas de nuevos clientes).
- **Tiempo de respuesta:** Menos de 1 hora.
- **Escalación:** Gerente de Tecnología + Gerente de Operaciones.

### Nivel 3 — Medio (P3)

- **Definición:** Funcionalidad no crítica afectada, no impacta al cliente final directamente.
- **Ejemplos:**
  - Error en reportes internos.
  - Problemas con dashboard de analíticas.
  - Bug en interfaz administrativa.
- **Tiempo de respuesta:** Menos de 4 horas hábiles.
- **Escalación:** Líder de equipo correspondiente.

### Nivel 4 — Bajo (P4)

- **Definición:** Bugs menores, mejoras de UX, o solicitudes de funcionalidad.
- **Ejemplos:**
  - Error tipográfico en la app.
  - Solicitud de nueva funcionalidad menor.
  - Problema estético en la plataforma.
- **Tiempo de respuesta:** Menos de 5 días hábiles.
- **Escalación:** Líder de equipo correspondiente.

---

## 2. Proceso de Gestión de Incidentes

### Paso 1: Detección y Reporte

1. El colaborador que detecta el incidente lo reporta en Slack en el canal **#soporte-tecnico**.
2. Se crea un ticket en ServiceNow con la clasificación de prioridad (P1-P4).
3. Se asigna un **Owner del Incidente** (primera persona que toma el ticket).

### Paso 2: Contención

1. El Owner del Incidente evalúa la situación y determina si se requiere contención inmediata.
2. Si es P1 o P2, se activa el **Equipo de Respuesta a Incidentes** (IRT).
3. Se comunica al equipo de Comunicación Interna para preparar mensajes a clientes (si aplica).

### Paso 3: Diagnóstico y Resolución

1. El equipo técnico diagnostica la causa raíz.
2. Se implementa la solución o workaround.
3. Se verifica que la solución funcione en ambiente de staging antes de producción.

### Paso 4: Comunicación

| Prioridad | Comunicación interna | Comunicación externa |
|---|---|---|
| P1 | Slack #incidentes (tiempo real) + llamada de emergencia | Email a clientes afectados + post en status.novapay.com |
| P2 | Slack #incidentes (cada 30 minutos) | Email a clientes afectados (si aplica) |
| P3 | Slack #soporte-tecnico (actualización diaria) | No se notifica a clientes |
| P4 | Slack #soporte-tecnico | No se notifica a clientes |

### Paso 5: Post-Mortem

1. **Reunión de post-mortem:** Se realiza dentro de los 5 días hábiles siguientes al cierre del incidente (obligatorio para P1 y P2).
2. **Documento de post-mortem:** Se redacta en Confluence con la siguiente estructura:
   - Descripción del incidente.
   - Linea de tiempo (cuándo se detectó, cuándo se contuvo, cuándo se resolvió).
   - Causa raíz.
   - Impacto en clientes y negocio.
   - Acciones correctivas.
   - Acciones preventivas.
   - Lecciones aprendidas.
3. **Seguimiento:** Las acciones correctivas se asignan como tickets en Jira con responsables y fechas límite.

---

## 3. Equipo de Respuesta a Incidentes (IRT)

### Miembros del IRT

| Rol | Nombre | Responsabilidad |
|---|---|---|
| CTO | Roberto Silva Morales | Decisor final en decisiones técnicas de P1/P2 |
| Gerente de Operaciones | Carolina Aravena Torres | Coordinación operativa y comunicación a clientes |
| Líder de Ingeniería | Diego Muñoz Contreras | Diagnóstico técnico y resolución |
| Líder de QA | Valentina Reyes Pinto | Verificación de solución en staging y producción |
| Abogado Corporativo | Andrea Guzmán López | Asesoría legal (si hay impacto en datos de clientes) |
| Comunicación Interna | Francisca López Soto | Mensajes a clientes y stakeholders |

### Contacto de Emergencia 24/7

- **Teléfono de emergencias TI:** +56 9 5678 1234 (CTO o Líder de Ingeniería).
- **Slack de emergencias:** #incidentes (se envía notificación push a todos los miembros del IRT).
- **Conferencia de emergencia:** Link de Google Meet se comparte automáticamente en Slack cuando se declara un P1.

---

## 4. Métricas de Gestión de Incidentes

### KPIs

| Métrica | Definición | Meta |
|---|---|---|
| MTTR (Mean Time to Resolve) | Tiempo promedio desde detección hasta resolución | P1: < 2 horas, P2: < 8 horas, P3: < 2 días, P4: < 5 días |
| MTTD (Mean Time to Detect) | Tiempo promedio desde que ocurre el incidente hasta que se detecta | < 30 minutos para P1/P2 |
| Número de incidentes P1/P2 por trimestre | Conteo de incidentes críticos | < 2 por trimestre |
| Tasa de reincidencia | Incidentes que vuelven a ocurrir en los 30 días siguientes | 0% |

### Reporte Trimestral

- Se presenta un reporte de incidentes al Comité de Tecnología cada trimestre.
- Incluye: cantidad de incidentes por prioridad, MTTR, MTTD, lecciones aprendidas, y tendencias.

---

## 5. Plan de Continuidad de Negocio

### Objetivos

- **RTO (Recovery Time Objective):** 4 horas máximas para restaurar servicios críticos.
- **RPO (Recovery Point Objective):** 1 hora máxima de pérdida de datos aceptable.

### Backups

- **Base de datos:** Backups automáticos cada 1 hora (retención de 30 días).
- **Archivos y documentos:** Backups diarios (retención de 90 días).
- **Logs de auditoría:** Backups continuos (retención de 1 año).

### Pruebas de recuperación

- **Frecuencia:** 2 veces al año (abril y octubre).
- **Tipo:** Simulación de caída completa de la plataforma.
- **Participantes:** Todo el IRT + equipos de soporte al cliente.
- **Resultado:** Documento de hallazgos y plan de mejora en Confluence.
