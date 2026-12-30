# Datos

Fuente: [Get on Board](https://www.getonbrd.com), API pública v0. Descargas del 10/12, 17/12 y 30/12/2026.

| Descarga | Ofertas | Datos e IA vigentes | Acumulado de datos e IA |
|---|---|---|---|
| 10/12/2026 | 168 | 139 | 139 |
| 17/12/2026 | 171 | 135 | 147 |
| 30/12/2026 | 110 | 85 | 160 |

La del 30/12 se hizo desde el navegador con las mismas consultas de `recolectar`. En las del 17/12 y del 30/12,
los avisos nuevos fuera del dominio se guardaron solo con su categoría.

## Qué hay en este repositorio
`publico/` contiene resultados propios, sin el texto de los avisos:

| Archivo | Contenido |
|---|---|
| `avisos.csv` | 160 avisos: identificador, enlace, huella SHA-1 del texto limpio, idioma, vigencia y conteos |
| `extracciones_c1.csv` | 1 119 pares (aviso, tecnología) de las reglas v0.2, con su posición en el texto limpio |
| `piloto_ids.csv` | Los 20 avisos del piloto de anotación |
| `estadisticas.json` | Diagnóstico de la muestra |

Las extracciones **no están validadas** con anotación humana.

## Qué no hay, y por qué
Las instantáneas y los textos no se publican. Las
[condiciones de la API](https://www.getonbrd.com/help/how-can-i-use-get-on-board-public-api-to-show-jobs-on-my-site)
prohíben entregar los avisos como conjunto de datos y entrenar modelos con ellos.
Las instantáneas se conservan en una carpeta privada; estas huellas permiten comprobar que no cambiaron:

| Archivo | SHA-256 |
|---|---|
| `raw/getonbrd_2026-12-10.json` | `d5f27ff5f013e3add6fd2dfb8b8f7ecf68d52d8ebc82993e28973716686eb966` |
| `raw/getonbrd_2026-12-17.json` | `83134a393ae253ff8123b320eecec9682af7f3c5d5bda44ec68a5e86ce3eff58` |
| `raw/getonbrd_2026-12-30.json` | `931e7ff24f4615be10ddb84a0708eb3028ad89b3f05dca994dd877f66d48724a` |
