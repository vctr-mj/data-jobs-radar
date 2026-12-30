"""Genera datos/publico/ a partir de datos/procesado/ y datos/anotacion/.

Las condiciones de la API de Get on Board no permiten entregar los avisos como
conjunto de datos. Por eso aquí solo se exportan identificadores, enlaces, huellas
y resultados propios: ni el texto del aviso ni las líneas de evidencia.

Uso: python exportar_publico.py
"""
import csv
import json
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parent / "datos"
SALIDA = BASE / "publico"
CAMPOS_AVISO = ["id", "url", "sha1_texto", "idioma_detectado", "abierto_a_peru",
                "primera_vez", "ultima_vez", "estado", "n_palabras", "n_tecnologias"]
CAMPOS_EXTRACCION = ["id", "concepto", "familia", "inicio", "fin"]


def leer(ruta: Path) -> list[dict]:
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def escribir(ruta: Path, filas: list[dict], campos: list[str]):
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)
    print(f"{ruta.relative_to(BASE.parent)}: {len(filas)} filas")


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    escribir(SALIDA / "avisos.csv", leer(BASE / "procesado" / "avisos_resumen.csv"), CAMPOS_AVISO)
    escribir(SALIDA / "extracciones_c1.csv", leer(BASE / "procesado" / "extracciones_reglas.csv"), CAMPOS_EXTRACCION)
    escribir(SALIDA / "piloto_ids.csv", leer(BASE / "anotacion" / "piloto_resumen.csv"), ["id", "idioma", "n_preanotaciones"])
    shutil.copy(BASE / "procesado" / "estadisticas.json", SALIDA / "estadisticas.json")
    # comprobación: ninguna línea de evidencia larga debe aparecer en lo exportado
    publico = "".join(p.read_text(encoding="utf-8") for p in SALIDA.glob("*.*"))
    avisos = [json.loads(l) for l in (BASE / "procesado" / "avisos_limpios.jsonl").read_text(encoding="utf-8").splitlines()]
    fugas = sum(linea in publico for a in avisos for linea in a["texto"].split("\n") if len(linea) > 40)
    if fugas:
        raise SystemExit(f"ERROR: {fugas} fragmentos de avisos en datos/publico")
    print("Sin fragmentos de avisos en datos/publico")


if __name__ == "__main__":
    main()
