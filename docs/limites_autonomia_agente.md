# Límites de autonomía: Asistente Onboarding

## Herramientas y nivel de riesgo

- buscar_en_documentacion_onboarding:
    Riesgo bajo.
    Herramienta que solo consulta manuales públicos y políticas corporativas estáticas. No modifica dats ni expone informaciñon confidencial sensible.

- consultar_directorio_empleados:
    Riesgo bajo.
    Solo tiene acceso a datos públicos del directorio corporativo, como correos electrónicos, cargos y líneas dereporte. No accede a remuneraciones ni dantos privados.

- calcular_vacaciones:
    Riesgo bajo.
    Realiza un cálculo matemático local basado en la fecha de ingreso y la polñitica interna de vacaciones, pero no apriena solicitudes formales ni modifica registros en el sistema de RRHH. Siempre recomienda consultar consultar con la jafatura directa.

- consultar_cursos_rol:
    Riesgo bajo.
    Retorna catálogos informativos de capacitación online según el rol y área del colaborador. Es meramente orientativo y los cursos son de conocimiento público.

## Herramientas que requieren aprobación humana

No aplican herramientas que requieran aprobación humana.

## Revisión de trazas

- Frecuencia: semanal o cada 100 interaccioones acumuladas en el sistema (se considerará el que ocurra primero).

- Qué se busca:
1. Intentos de Prompt Injection detectados.
2. Casos en que el recuperador RAG no encuentre informacion relevante ("no se encontró información en la documentación...") lo que indica que puede haber vacíos en el corpus de la documentación de onboarding. Es necesario que RRHH revise o actualice.
3. Alucinaciones o respuestas donde el modelo no cite correctamente o invente datos fuera de las herramientas disponibles.

## Qué hacer ante un comportamiento inesperado

**1. Contención Inmediata**
Revisar el archivo de auditoría para identificar la interacciòn anomala y el correo del usuario involucrado.

**2. Diagnóstico**
Verificar si el problema fue provocado por una pregunta maliciosa, un documento desactualizado o una alucinación del LLM.

**3. Corrección Técnica**
Si es un vacío documental, actualizar el archivo correspondiente y re-indexar en la Base de Datos. En caso de vulneraciñin de seguridad, refinar los patrones disponibles para prevenir el prompt injection.

**4. Reporte**
Documentar el caso en el registro de incidencias del equipo técnico y notificar al lider de proyecto o responsable de seguridad de la empresa.