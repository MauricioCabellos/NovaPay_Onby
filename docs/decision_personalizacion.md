# Decision de personalizacion
 
## 1. El problema
El asistente debe revisar la documentación de onboarding cargada, encontrar colaboradores en la base de datos corporativa, revisar la cantidad de vacaciones acumuladas en el año en curso y consultar la base de cursos obligatorios según rol del colaborador.
 
## 2. Técnica elegida
Debido a que el contenido que debe utilizar el asistente de onboarding es **principalmente estático** (expeto por la base de dato de colaboradores, al cual puede tener variaciones, pero mantiene la misma estructura), se define que el modelo de **RAG** es el necesario para este agente.
Este modelo no necesita ser entrenado ni aprender dinámicas nuevas, basta con que sea capaz de revisar la base de información entregada y responder con el contenido que tiene disponible. La simpleza del proyecto solo busca ser un asistente para nuevos empleados.

## 4. Que necesitarias para ejecutarla
Corpus completo:
- Información básica de la empresa
- Base de dato de colaboradores
- Guía de onboarding
- Listado de cursos e-learning
- Beneficios para colaboradores
- Calendario de hitos anuales de la empresa
- Listado de softwares y su política de uso
- Información legal que debe cumplir la empresa
- Pautas de gestión de problemas
- Recursos internos