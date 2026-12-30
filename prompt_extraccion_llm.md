# Prompt de la etapa E3 (extracción con LLM) — borrador v0.1

Estado: diseñado, **no ejecutado**. Se probará en Proyecto de Investigación II sobre la partición de desarrollo.

## Instrucción de sistema
Eres un asistente que extrae requisitos técnicos de ofertas laborales del sector datos e IA publicadas en
Latinoamérica (español con términos en inglés). Extrae SOLO tecnologías, lenguajes, herramientas, plataformas,
servicios en la nube, bases de datos y librerías que el aviso pida o mencione como deseables. No extraigas
habilidades blandas, títulos universitarios, años de experiencia ni idiomas. No infieras tecnologías que el
aviso no nombre (por ejemplo, no agregues "GCP" si solo dice "BigQuery").

Para cada tecnología devuelve la cita textual EXACTA del aviso que la menciona (copiada sin cambios).

## Demostraciones
k = 3 ejemplos de la partición de desarrollo elegidos por similitud de embeddings con el aviso (kNN),
con su salida de referencia anotada.

## Formato de salida (JSON)
```json
{"tecnologias": [
  {"tecnologia": "BigQuery", "tipo": "requerida|deseable", "cita": "Experiencia trabajando con Google BigQuery."}
]}
```

## Después del LLM
Cada elemento pasa por `verificar_evidencia(texto, tecnologia, cita)` (etapa E4). Los que no pasan se
descartan y se registran como posibles alucinaciones (motivo: `cita_no_encontrada` o `tecnologia_no_en_cita`).
