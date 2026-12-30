# Data Jobs Radar

Extracción de requisitos técnicos y clasificación de roles en ofertas laborales de datos e IA en español.
Cada requisito se guarda con el fragmento del aviso que lo sustenta.

Proyecto de tesis de Victor Fernando Montes Jaramillo. Maestría en Inteligencia Artificial, FIIS-UNI.
Curso MIA-303, Proyecto de Investigación I, 2026-2.

## Estado (v0.2, diciembre de 2026)

| Etapa | Qué hace | Estado |
|---|---|---|
| E1 | Recolección, consolidación y limpieza | Ejecutada con dos instantáneas |
| E2 | Extracción por reglas (configuración C1) | Ejecutada; sin validar con anotación |
| E3 | Extracción con LLM y cita literal | Prompt diseñado; no ejecutada |
| E4 | Verificación de la cita | Programada y probada con 8 casos construidos |
| E5, E6, E7 | Fusión, clasificación del rol, perfiles por empresa | Pendientes |

Todavía no hay avisos anotados, así que no se reporta precisión, recall ni F1.

## Contenido
- `data_jobs_radar.py`: pipeline con cinco subcomandos.
- `diccionario_tecnologias_v0.2.json`: 89 tecnologías y 228 variantes.
- `taxonomia_roles_v0.json`: 5 familias y 18 subroles.
- `guia_anotacion_v0.md` y `prompt_extraccion_llm.md`: diseño de la anotación y de E3.
- `exportar_publico.py`: genera `datos/publico/` sin el texto de los avisos.
- `tests/`: pruebas de E4 y del diccionario.
- `datos/`: ver [datos/README.md](datos/README.md).
- `docs/ejecucion_2026-12-17.log`: registro de la ejecución original.

## Uso
Requiere Python 3.10 o superior.

```bash
python -m pip install -r requirements.txt
python tests/test_verificacion.py

python data_jobs_radar.py recolectar  --salida datos/raw/getonbrd_AAAA-MM-DD.json
python data_jobs_radar.py consolidar  --entradas "datos/raw/*.json" --salida datos/corpus_historico.json
python data_jobs_radar.py procesar    --entrada datos/corpus_historico.json --salida datos/procesado
python data_jobs_radar.py particionar --entrada datos/procesado/avisos_limpios.jsonl --salida datos/procesado
python data_jobs_radar.py preparar    --entrada datos/procesado/avisos_limpios.jsonl --salida datos/anotacion --n 20
python exportar_publico.py
```

Las cifras del plan de tesis se reproducen con las dos instantáneas de diciembre, que son privadas.
Una descarga nueva dará otras cifras, porque la API solo devuelve avisos abiertos.

La partición de 24 y 123 avisos que genera `particionar` es provisional: el diccionario se ajustó mirando
todos los avisos, y la prueba final se formará solo con avisos posteriores al congelamiento de versiones.

## Fuente de los avisos
[Get on Board](https://www.getonbrd.com). Este proyecto no está afiliado a Get on Board ni cuenta con su respaldo.
