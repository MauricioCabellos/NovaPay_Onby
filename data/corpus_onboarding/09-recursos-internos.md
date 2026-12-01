# Recursos Internos — NovaPay

Última actualización: Enero 2026.

---

## 1. Plataformas y Herramientas

###  Intranet — NovaSpace

- **URL:** https://intranet.novapay.cl
- **Descripción:** Portal central de la empresa. Aquí se encuentra toda la documentación, políticas, comunicados internos, y herramientas.
- **Acceso:** Con credenciales de Okta (mismo usuario y contraseña que el correo corporativo).
- **Secciones principales:**
  - **Documentos:** Políticas, manuales, procedimientos.
  - **Comunicados:** Avisos de la gerencia, eventos, comunicados oficiales.
  - **Directorio:** Buscador de colaboradores por nombre, departamento o rol.
  - **Solicitudes:** Formulario para solicitar beneficios, vacaciones, licencias, y recursos.
  - **Biblioteca:** Artículos, videos, y materiales de aprendizaje.

###  Slack — Comunicación Interna

- **URL:** https://novapay.slack.com
- **Descripción:** Plataforma de mensajería para comunicación diaria entre equipos.
- **Credenciales:** Se configuran automáticamente al crear la cuenta de Okta.
- **Canales principales:**

| Canal | Descripción | Miembros obligatorios |
|---|---|---|
| #general | Anuncios generales de la empresa | Todos los colaboradores |
| #tecnologia | Discusiones técnicas, arquitectura, DevOps | Ingeniería, QA, Data |
| #producto | Discusiones de producto, roadmap, lanzamientos | Producto, Ingeniería, Diseño |
| #ventas | Pipeline, objetivos, seguimiento de clientes | Ventas, Marketing |
| #marketing | Campañas, redes sociales, contenido | Marketing |
| #legal | Consultas legales, contratos, cumplimiento | Legal, RRHH |
| #finanzas | Presupuestos, reportes financieros, nómina | Finanzas |
| #operaciones | Procesos operativos, soporte al cliente | Operaciones |
| #rrhh | Comunicados de RRHH, beneficios, eventos | RRHH |
| #soporte-tecnico | Reporte de incidentes técnicos (ver 09-gestion-problemas.md) | Ingeniería, QA |
| #incidentes | Canal de emergencia para P1/P2 (ver 09-gestion-problemas.md) | IRT |
| #eventos | Planificación de eventos internos | Todos |
| #random | Conversaciones informales, memes, fotos de mascotas | Todos |
| #onboarding | Preguntas y guía para nuevos colaboradores | Todos los nuevos ingresos (primeros 90 días) |

###  GSuite (Google Workspace)

- **URL:** https://workspace.novapay.com
- **Descripción:** Suite de herramientas de Google para la empresa.
- **Credenciales:** Correo corporativo `nombre.apellido@novapay.cl` (Santiago y remoto distribuido en todo Chile).
- **Herramientas incluidas:**

| Herramienta | URL | Descripción |
|---|---|---|
| Gmail | https://mail.novapay.com | Correo corporativo |
| Google Drive | https://drive.novapay.com | Almacenamiento de archivos (2 TB por empleado) |
| Google Calendar | https://calendar.novapay.com | Calendario corporativo (feriados, eventos, vacaciones) |
| Google Docs | https://docs.novapay.com | Documentos colaborativos |
| Google Sheets | https://sheets.novapay.com | Hojas de cálculo colaborativas |
| Google Slides | https://slides.novapay.com | Presentaciones |
| Google Meet | https://meet.novapay.com | Videollamadas (máximo 100 participantes) |
| Google Chat | https://chat.novapay.com | Chat integrado con Gmail |

---

## 2. Sistemas de Gestión

###  ServiceNow — Gestión de Tickets

> **Acceso:** Disponible para todos los colaboradores. Solo RRHH, Legal y Finanzas pueden crear tickets en las categorías correspondientes.

- **URL:** https://novapay.service-now.com
- **Descripción:** Plataforma de gestión de tickets para soporte técnico, RRHH, Legal, Finanzas, y operaciones.
- **Tipos de tickets:**
  - **Soporte TI:** Problemas con equipos, software, acceso a sistemas. (Todos los colaboradores)
  - **RRHH:** Solicitud de certificaciones, cartas de referencia, beneficios. (Solo colaboradores de RRHH y altos gerentes)
  - **Legal:** Revisión de contratos, consultas legales. (Solo equipo Legal y altos gerentes)
  - **Finanzas:** Solicitud de pagos, reembolsos, presupuestos. (Solo equipo de Finanzas y altos gerentes)
  - **Operaciones:** Solicitud de recursos, permisos especiales. (Solo equipo de Operaciones)
- **SLA de respuesta:**
  | Prioridad | Tiempo de respuesta | Tiempo de resolución |
  |---|---|---|
  | Crítica (P1) | 15 minutos | 4 horas |
  | Alta (P2) | 1 hora | 1 día hábil |
  | Media (P3) | 4 horas | 3 días hábiles |
  | Baja (P4) | 1 día hábil | 5 días hábiles |

###  Jira — Gestión de Proyectos

- **URL:** https://novapay.atlassian.net/jira
- **Descripción:** Herramienta de gestión de proyectos ágil para equipos de Ingeniería, Producto, y Diseño.
- **Proyectos principales:**
  - **NOVA:** Plataforma principal de NovaPay (backend, frontend, mobile).
  - **PAY:** Sistema de pagos y transferencias.
  - **KYC:** Proceso de identidad de clientes.
  - **DESIGN:** Diseño UX/UI de la plataforma.
  - **MKT:** Campañas de marketing digital.
  - **SOP:** Soporte al cliente (operaciones).

###  Confluence — Documentación

- **URL:** https://novapay.atlassian.net/wiki
- **Descripción:** Wiki corporativa para documentación de proyectos, procedimientos, y políticas.
- **Espacios principales:**
  - **Engineering:** Arquitectura, APIs, guías de desarrollo.
  - **Producto:** Roadmap, especificaciones, user stories.
  - **Legal:** Contratos, políticas, regulaciones.
  - **RRHH:** Políticas de humanos, manuales, procedimientos.
  - **Finanzas:** Presupuestos, reportes, proyecciones.
  - **Operaciones:** Procedimientos operativos, manuales de proceso.
  - **Onboarding:** Documentación para nuevos colaboradores.

###  Tableau — Analíticas

- **URL:** https://tableau.novapay.com
- **Descripción:** Plataforma de visualización de datos y analíticas para todos los departamentos.
- **Dashboards principales:**
  - **Dashboard Ejecutivo:** KPIs generales de la empresa (ingresos, clientes activos, transacciones).
  - **Dashboard de Ventas:** Pipeline, conversiones, objetivos por vendedor.
  - **Dashboard de Producto:** Uso de la plataforma, features más usadas, bugs reportados.
  - **Dashboard de RRHH:** Rotación, satisfacción, diversidad, ausentismo.
  - **Dashboard de Finanzas:** Ingresos, gastos, proyecciones, nómina.
  - **Dashboard de Operaciones:** Tickets abiertos/cerrados, tiempos de respuesta, satisfacción del cliente.

---

## 3. Recursos Humanos

###  Portal de RRHH — NovaPeople

> **Acceso:** Solo colaboradores de RRHH con permisos administrativos y los propios colaboradores para consultar su información personal.

- **URL:** https://novapeople.novapay.com
- **Descripción:** Portal de gestión de recursos humanos.
- **Funcionalidades:**
  - **Solicitud de vacaciones:** Formulario para solicitar días de vacaciones (legales, extra, progresivas). (Todos los colaboradores para sí mismos)
  - **Certificaciones:** Solicitud de certificaciones de ingresos, contratos, y cartas de referencia. (Solo colaboradores de RRHH con permisos administrativos)
  - **Beneficios:** Gestión de beneficios (seguro médico, bonos, vacaciones). (Todos los colaboradores para sí mismos)
  - **Evaluaciones de desempeño:** Acceso a evaluaciones anuales y seguimiento de objetivos. (Todos los colaboradores para sí mismos; RRHH y altos gerentes para equipos a su cargo)
  - **Nómina:** Estado de pagos, certificados de ingresos, y declaraciones de impuestos. (Todos los colaboradores para sí mismos; RRHH y Finanzas para gestión completa)

###  Plataforma de E-Learning — NovaLearn

- **URL:** https://internal.novapay.cl/learn
- **Descripción:** Plataforma de aprendizaje en línea para cursos obligatorios y optativos.
- **Cursos disponibles:** Ver [04-cursos-elearning.md](04-cursos-elearning.md) para el catálogo completo.
- **Funcionalidades:**
  - **Cursos obligatorios:** Seguimiento de avance, fechas límite, y calificaciones.
  - **Cursos optativos:** Catálogo de cursos disponibles para desarrollo profesional.
  - **Certificaciones:** Descarga de certificados de cursos completados.
  - **Evaluaciones:** Resultados de evaluaciones y retroalimentación.

---

## 4. Plantillas y Formatos

###  Plantillas de Documentos

| Documento | URL en Confluence | Descripción |
|---|---|---|
| Contrato de trabajo | https://novapay.atlassian.net/wiki/contracts | Contrato estándar de trabajo (plazo indefinido, hora completa) |
| Contrato de prestador | https://novapay.atlassian.net/wiki/contractors | Contrato de prestación de servicios (terceros) |
| Carta de oferta | https://novapay.atlassian.net/wiki/offers | Carta de oferta de empleo (estándar) |
| Carta de referencia | https://novapay.atlassian.net/wiki/references | Carta de referencia laboral |
| Certificado de ingresos | https://novapay.atlassian.net/wiki/income | Certificado de ingresos y retenciones |
| Solicitud de vacaciones | https://novapay.atlassian.net/wiki/vacations | Formulario de solicitud de vacaciones |
| Solicitud de licencia | https://novapay.atlassian.net/wiki/licenses | Formulario de solicitud de licencia médica o familiar |
| Solicitud de compra | https://novapay.atlassian.net/wiki/purchases | Formulario de solicitud de compra de equipos o software |
| Solicitud de presupuesto | https://novapay.atlassian.net/wiki/budgets | Formulario de solicitud de presupuesto por departamento |
| Acta de reunión | https://novapay.atlassian.net/wiki/meetings | Plantilla de acta de reunión (estándar) |
| Presentación corporativa | https://novapay.atlassian.net/wiki/presentations | Plantilla de presentación corporativa (logo, colores, tipografía) |

###  Plantillas de Reportes

| Reporte | URL en Confluence | Frecuencia | Responsable |
|---|---|---|---|
| Reporte de ventas | https://novapay.atlassian.net/wiki/sales-reports | Mensual | Gerente de Ventas |
| Reporte financiero | https://novapay.atlassian.net/wiki/financial-reports | Mensual | Gerente de Finanzas |
| Reporte de incidentes | https://novapay.atlassian.net/wiki/incident-reports | Trimestral | CTO |
| Reporte de RRHH | https://novapay.atlassian.net/wiki/hr-reports | Trimestral | Gerente de RRHH |
| Reporte de cumplimiento | https://novapay.atlassian.net/wiki/compliance-reports | Semestral | Abogado Corporativo |
| Reporte de satisfacción del cliente | https://novapay.atlassian.net/wiki/customer-satisfaction | Mensual | Gerente de Operaciones |

---

## 5. Redes Sociales Internas

###  NovaConnect — Red Social Interna

- **URL:** https://novaconnect.novapay.com
- **Descripción:** Red social interna para conectar a los colaboradores, compartir logros, eventos, y momentos especiales.
- **Funcionalidades:**
  - **Feed:** Publicaciones de la empresa, equipos, y colaboradores.
  - **Grupos:** Grupos por interés (deportes, música, tecnología, mascotas, etc.).
  - **Eventos:** Eventos organizados por RRHH (cumpleaños, fiestas, team building).
  - **Logros:** Reconocimientos y logros de colaboradores (employee of the month, etc.).
  - **Galería:** Fotos de eventos, team building, y actividades sociales.

###  NovaBuzz — Boletín Interno

- **URL:** https://novabuzz.novapay.com
- **Descripción:** Boletín interno mensual con noticias de la empresa, logros, y eventos.
- **Frecuencia:** Mensual (último viernes de cada mes).
- **Canal de distribución:** Email a todos los colaboradores + publicado en NovaSpace y NovaConnect.

---

## 6. Soporte y Contacto

###  Línea de Soporte TI

- **Teléfono:** +56 2 2888 7000 (ext. 1234)
- **Email:** soporte.tecnico@novapay.cl
- **Horario:** Lunes a viernes, 09:00 a 18:00 (Santiago, Chile).
- **Emergencias 24/7:** +56 9 5678 1234 (CTO o Líder de Ingeniería).

###  Contactos por Departamento

| Departamento | Email | Teléfono | Responsable |
|---|---|---|---|
| Soporte TI | soporte.tecnico@novapay.cl | +56 2 2888 7000 ext. 1234 | Diego Muñoz Contreras |
| RRHH | rrhh@novapay.cl | +56 2 2888 7000 ext. 2345 | Carolina Aravena Torres |
| Legal | legal@novapay.cl | +56 2 2888 7000 ext. 3456 | Andrea Guzmán López |
| Finanzas | finanzas@novapay.cl | +56 2 2888 7000 ext. 4567 | Roberto Silva Morales |
| Operaciones | operaciones@novapay.cl | +56 2 2888 7000 ext. 5678 | Carolina Aravena Torres |
| Ventas | ventas@novapay.cl | +56 2 2888 7000 ext. 6789 | Francisco Vergara Silva |
| Marketing | marketing@novapay.cl | +56 2 2888 7000 ext. 7890 | Francisca López Soto |

---

## 7. Políticas de Uso de Recursos Internos

1. **Credenciales:** No compartir credenciales de acceso con terceros. Cambiar contraseña cada 90 días (ver [07-software-politica.md](07-software-politica.md)).
2. **Datos confidenciales:** No compartir datos de clientes o información confidencial de la empresa a través de canales no autorizados.
3. **Acceso remoto:** El acceso remoto a sistemas corporativos solo se permite desde dispositivos autorizados (MacBook Pro o MacBook Air proporcionados por la empresa, o BYOD registrado).
4. **Uso personal:** El uso de recursos internos para fines personales está permitido de manera moderada y no debe interferir con las responsabilidades laborales.
5. **Reporte de incidencias:** Cualquier problema con acceso, seguridad, o funcionamiento de sistemas debe reportarse inmediatamente en Slack en el canal #soporte-tecnico o mediante un ticket en ServiceNow.
6. **Respaldo de información:** Toda información laboral debe almacenarse en Google Drive o Confluence. No almacenar información laboral en dispositivos personales sin autorización.

---

*Todos los documentos son ficticios y creados para fines de desarrollo del proyecto de Asistente de Onboarding con IA.*
