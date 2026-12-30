# Mapa de datos

Fuente: [Get on Board](https://www.getonbrd.com), API pública v0. Descargas del 10/12, 17/12 y 30/12/2026.

```
raw/ (3 instantáneas) -> corpus_historico.json -> procesado/ -> anotacion/
                                                        \-> publico/ (sin textos)
```

| Archivo | Contenido | Lo genera | SHA-256 (inicio) |
|---|---|---|---|
| `raw/getonbrd_2026-12-10.json` | Instantánea del 10/12/2026: 168 ofertas devueltas por la API | `recolectar` | `d5f27ff5f013` |
| `raw/getonbrd_2026-12-17.json` | Instantánea del 17/12/2026: 171 ofertas vigentes; detalle descargado solo para las 18 nuevas | `recolectar` | `83134a393ae2` |
| `raw/getonbrd_2026-12-30.json` | Instantánea del 30/12/2026: 110 ofertas; detalle de los 85 avisos de datos e IA | navegador | `931e7ff24f46` |
| `corpus_historico.json` | 204 ofertas acumuladas, con primera y última fecha vista y estado | `consolidar` | `b69270ced3be` |
| `procesado/avisos_limpios.jsonl` | 160 avisos de datos e IA: texto limpio y metadatos | `procesar` | `7d4b696c71ac` |
| `procesado/avisos_resumen.csv` | Los mismos 160 avisos sin el texto | `procesar` | `5ffcfc9e9760` |
| `procesado/extracciones_reglas.csv` | 1 119 pares (aviso, tecnología) de las reglas v0.2, con posición y evidencia | `procesar` | `a79aa148956d` |
| `procesado/particion.csv` | Partición provisional; queda sin efecto (ver README principal) | `particionar` | `93db4e19ed55` |
| `procesado/particion_resumen.json` | Resumen de la partición provisional | `particionar` | `4cc544fca729` |
| `procesado/estadisticas.json` | Diagnóstico de la muestra | `procesar` | `0a4e1fe1c01e` |
| `anotacion/piloto_label_studio.json` | Piloto de 20 avisos con 185 pre-anotaciones, importable en Label Studio | `preparar` | `f38c79358036` |
| `anotacion/piloto_resumen.csv` | Lista del piloto | `preparar` | `6891ab89b3a3` |
| `anotacion/label_studio_config.xml` | Configuración de etiquetado | `preparar` | `570c8c70ea20` |
| `publico/` | Identificadores, enlaces, huellas y extracciones, sin texto ni evidencia | `exportar_publico.py` | |

Las extracciones no están validadas con anotación humana.

## Huellas completas de las instantáneas
- `raw/getonbrd_2026-12-10.json`: `d5f27ff5f013e3add6fd2dfb8b8f7ecf68d52d8ebc82993e28973716686eb966`
- `raw/getonbrd_2026-12-17.json`: `83134a393ae253ff8123b320eecec9682af7f3c5d5bda44ec68a5e86ce3eff58`
- `raw/getonbrd_2026-12-30.json`: `931e7ff24f4615be10ddb84a0708eb3028ad89b3f05dca994dd877f66d48724a`

## Mantener este repositorio en privado
`raw/`, `corpus_historico.json`, `procesado/` y `anotacion/` contienen textos de avisos. Las
[condiciones de la API](https://www.getonbrd.com/help/how-can-i-use-get-on-board-public-api-to-show-jobs-on-my-site)
prohíben entregarlos como conjunto de datos y entrenar modelos con ellos.
Borrar los archivos no basta para hacerlo público, porque los textos quedan en el historial de Git:
habría que crear un repositorio nuevo solo con el código y `publico/`.
