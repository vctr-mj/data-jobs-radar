"""Genera figuras/top_tecnologias.png a partir de datos/publico/estadisticas.json."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent


def main():
    d = json.loads((BASE / "datos/publico/estadisticas.json").read_text(encoding="utf-8"))
    n, top = d["avisos_datos_ia"], d["top_tecnologias"][:15][::-1]
    fig, ax = plt.subplots(figsize=(8, 5.25), dpi=160)
    barras = ax.barh([t for t, _ in top], [c for _, c in top], color="#2a78d6", height=0.7)
    ax.bar_label(barras, [f"{c} ({c / n:.0%})".replace("%", " %") for _, c in top], padding=3, fontsize=8, color="#555")
    ax.set_xlabel(f"Avisos que mencionan la tecnología (n = {n})", fontsize=9, color="#444")
    ax.tick_params(length=0, labelsize=9)
    ax.grid(axis="x", color="#ddd", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.margins(x=0.12)
    ax.spines[:].set_visible(False)
    fig.tight_layout()
    (BASE / "figuras").mkdir(exist_ok=True)
    fig.savefig(BASE / "figuras/top_tecnologias.png")


if __name__ == "__main__":
    main()
