"""
Data Jobs Radar - pipeline mínimo funcional (v0.2, semana 14)

Etapas implementadas:
  E1  recolectar   Descarga una instantánea diaria desde la API pública de Get on Board.
  E1  consolidar   Une las instantáneas en un corpus histórico (primera y última vez vista, estado).
  E1  procesar     Limpia el texto (HTML, PII, segmentación, idioma), filtra el dominio datos/IA y deduplica.
  E2  procesar     Extrae tecnologías por diccionario (v0.2) con posición y fragmento de evidencia.
  --  particionar  Asigna cada aviso a desarrollo o prueba, agrupando por empresa publicadora.
  --  preparar     Selecciona el piloto de anotación y lo exporta a Label Studio con pre-anotaciones.
  E4  verificar_evidencia()  Comprueba que una cita devuelta por el LLM exista en el aviso
                             y contenga la tecnología (probado con tests; E3 aún no se ejecuta).

Uso (desde la carpeta del repositorio):
  python data_jobs_radar.py recolectar  --salida datos/raw/getonbrd_AAAA-MM-DD.json
  python data_jobs_radar.py consolidar  --entradas datos/raw/*.json --salida datos/corpus_historico.json
  python data_jobs_radar.py procesar    --entrada datos/corpus_historico.json --salida datos/procesado
  python data_jobs_radar.py particionar --entrada datos/procesado/avisos_limpios.jsonl --salida datos/procesado
  python data_jobs_radar.py preparar    --entrada datos/procesado/avisos_limpios.jsonl --salida datos/anotacion --n 20
  python -m unittest tests/test_verificacion.py

Requisitos: Python 3.10+; "requests" solo para recolectar.
"""
import argparse
import csv
import glob
import hashlib
import html
import json
import random
import re
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
API = "https://www.getonbrd.com/api/v0"
CATEGORIAS = ["data-science-analytics", "machine-learning-ai"]
CONSULTAS_PE = [
    "datos", "data", "analista de datos", "data engineer", "ingeniero de datos",
    "data scientist", "cientifico de datos", "machine learning", "inteligencia artificial",
    "business intelligence", "power bi", "analytics", "sql", "python", "bi", "mlops", "ia",
]
CATEGORIAS_DATOS = {"Data Science / Analytics", "Machine Learning / AI"}
SEMILLA = 13
PROPORCION_DESARROLLO = 0.2


# ---------------------------------------------------------------------------
# Utilidades de texto
# ---------------------------------------------------------------------------
def normalizar(texto: str) -> str:
    """Minúsculas y sin tildes, conservando la longitud (para mapear posiciones)."""
    salida = []
    for ch in texto:
        base = "".join(c for c in unicodedata.normalize("NFD", ch) if unicodedata.category(c) != "Mn")
        salida.append((base or ch)[0].lower())
    return "".join(salida)


def normalizar_espacios(texto: str) -> str:
    return re.sub(r"\s+", " ", normalizar(texto)).strip()


def limpiar_html(fragmento: str) -> str:
    if not fragmento:
        return ""
    t = re.sub(r"<\s*(br|/p|/li|/h\d|/div)\s*/?>", "\n", fragmento, flags=re.I)
    t = re.sub(r"<li[^>]*>", "- ", t, flags=re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t)
    t = re.sub(r"[ \t\u00a0]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n", t)
    return t.strip()


RE_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
RE_TELEFONO = re.compile(r"(?<![\d$])(?:\+?\d[\d\s-]{7,}\d)(?!\d)")


def anonimizar(texto: str) -> tuple[str, int]:
    n = len(RE_EMAIL.findall(texto)) + len(RE_TELEFONO.findall(texto))
    return RE_TELEFONO.sub("[TELEFONO]", RE_EMAIL.sub("[EMAIL]", texto)), n


def segmentar(texto: str) -> list[str]:
    partes = re.split(r"\n|(?<=[.;:!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡-])", texto)
    return [p.strip(" -") for p in partes if len(p.strip(" -")) > 2]


PALABRAS_EN = {"the", "and", "with", "experience", "you", "will", "our", "of", "to", "in", "for", "skills", "team"}
PALABRAS_ES = {"el", "la", "de", "y", "con", "experiencia", "en", "para", "los", "las", "del", "conocimientos", "equipo"}


def idioma(texto: str) -> str:
    tokens = re.findall(r"[a-záéíóúñ]+", texto.lower())
    en = sum(t in PALABRAS_EN for t in tokens)
    es = sum(t in PALABRAS_ES for t in tokens)
    if es == 0 and en == 0:
        return "desconocido"
    return "es" if es >= en else "en"


# ---------------------------------------------------------------------------
# Diccionario (E2)
# ---------------------------------------------------------------------------
def cargar_diccionario(ruta: Path = BASE / "diccionario_tecnologias_v0.2.json"):
    d = json.loads(ruta.read_text(encoding="utf-8"))
    patrones = []
    for concepto, info in d["conceptos"].items():
        excl = info.get("excluir_si_sigue", [])
        cola = "".join(rf"(?!\s+{re.escape(normalizar(e))}\b)" for e in excl)
        for v in info["variantes"]:
            p = re.compile(r"(?<![\w.#/+-])" + re.escape(normalizar(v)) + r"(?![\w#+])" + cola)
            patrones.append((concepto, info["familia"], p))
    return d["version"], d["conceptos"], patrones


def extraer_reglas(texto: str, patrones) -> list[dict]:
    """Primera mención de cada concepto, con posición y línea de evidencia."""
    tn = normalizar(texto)
    hallados = {}
    for concepto, familia, patron in patrones:
        for m in patron.finditer(tn):
            ini, fin = m.span()
            if concepto in hallados and hallados[concepto]["inicio"] <= ini:
                break
            c_ini = texto.rfind("\n", 0, ini) + 1
            c_fin = texto.find("\n", fin)
            c_fin = len(texto) if c_fin == -1 else c_fin
            if c_fin - c_ini > 300:  # línea larga: ventana alrededor de la mención
                c_ini, c_fin = max(c_ini, ini - 140), min(c_fin, fin + 140)
            hallados[concepto] = {"concepto": concepto, "familia": familia, "mencion": texto[ini:fin],
                                  "inicio": ini, "fin": fin, "evidencia": texto[c_ini:c_fin].strip()}
            break
    return sorted(hallados.values(), key=lambda e: e["inicio"])


# ---------------------------------------------------------------------------
# Verificación de evidencia (E4)
# ---------------------------------------------------------------------------
def verificar_evidencia(texto: str, tecnologia: str, cita: str, variantes: list[str] | None = None) -> dict:
    """Comprueba (1) que la cita exista literalmente en el aviso, ignorando mayúsculas,
    tildes y espacios, y (2) que la cita mencione la tecnología o una de sus variantes."""
    t, c = normalizar_espacios(texto), normalizar_espacios(cita or "")
    if not c:
        return {"valida": False, "motivo": "sin_cita"}
    if c not in t:
        return {"valida": False, "motivo": "cita_no_encontrada"}
    nombres = [tecnologia] + list(variantes or [])
    for n in nombres:
        nn = normalizar_espacios(n)
        if nn and re.search(r"(?<![\w.#/+-])" + re.escape(nn) + r"(?![\w#+])", c):
            return {"valida": True, "motivo": "ok"}
    return {"valida": False, "motivo": "tecnologia_no_en_cita"}


# ---------------------------------------------------------------------------
# E1: recolección y consolidación
# ---------------------------------------------------------------------------
def recolectar(salida: Path):
    import requests

    s = requests.Session()
    s.headers["User-Agent"] = "DataJobsRadar/0.2 (investigacion academica UNI)"
    ofertas, origen = {}, defaultdict(set)

    def guardar(items, etiqueta):
        for it in items:
            ofertas[it["id"]] = it
            origen[it["id"]].add(etiqueta)

    for cat in CATEGORIAS:
        pagina = 1
        while True:
            r = s.get(f"{API}/categories/{cat}/jobs", params={"per_page": 100, "page": pagina, "expand": '["company"]'}, timeout=30)
            r.raise_for_status()
            datos = r.json().get("data", [])
            guardar(datos, "categoria")
            if len(datos) < 100:
                break
            pagina += 1
            time.sleep(1)
    for q in CONSULTAS_PE:
        pagina = 1
        while True:
            r = s.get(f"{API}/search/jobs", params={"query": q, "per_page": 50, "page": pagina, "country_code": "PE", "expand": '["company"]'}, timeout=30)
            r.raise_for_status()
            datos = r.json().get("data", [])
            guardar(datos, "busqueda_PE")
            if len(datos) < 50:
                break
            pagina += 1
            time.sleep(1)
    paquete = {"extraido": datetime.now(timezone.utc).isoformat(), "fuente": "Get on Board API publica v0",
               "ofertas": [{"origen": sorted(origen[k]), **v} for k, v in ofertas.items()]}
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(paquete, ensure_ascii=False), encoding="utf-8")
    print(f"{len(ofertas)} ofertas guardadas en {salida}")


def consolidar(entradas: list[Path], salida: Path):
    """Corpus histórico: conserva el texto de avisos que ya cerraron y registra su vigencia."""
    instantaneas = sorted((json.loads(p.read_text(encoding="utf-8")) for p in entradas), key=lambda d: d["extraido"])
    corpus, log = {}, []
    for snap in instantaneas:
        fecha = snap["extraido"][:10]
        vistos = set()
        for o in snap["ofertas"]:
            vistos.add(o["id"])
            previo = corpus.get(o["id"])
            tiene_texto = bool(o["attributes"].get("description") or o["attributes"].get("functions"))
            if previo is None:
                corpus[o["id"]] = {**o, "primera_vez": fecha, "ultima_vez": fecha}
            else:
                previo["ultima_vez"] = fecha
                previo["origen"] = sorted(set(previo["origen"]) | set(o["origen"]))
                if tiene_texto:
                    previo["attributes"] = o["attributes"]
        abiertos = sum(1 for v in corpus.values() if v["ultima_vez"] == fecha)
        log.append({"fecha": fecha, "en_instantanea": len(vistos), "acumulado": len(corpus), "abiertos": abiertos})
    ultima = instantaneas[-1]["extraido"][:10]
    for v in corpus.values():
        v["estado"] = "abierto" if v["ultima_vez"] == ultima else "cerrado"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps({"instantaneas": log, "ofertas": list(corpus.values())}, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(log, ensure_ascii=False))


# ---------------------------------------------------------------------------
# E1 + E2: procesamiento
# ---------------------------------------------------------------------------
def procesar(entrada: Path, carpeta: Path):
    d = json.loads(entrada.read_text(encoding="utf-8"))
    crudas = d["ofertas"]
    version, conceptos, patrones = cargar_diccionario()
    carpeta.mkdir(parents=True, exist_ok=True)
    avisos, extracciones, vistos = [], [], {}
    control = Counter()
    for o in crudas:
        a = o["attributes"]
        control["ofertas_crudas"] += 1
        if a.get("category_name") not in CATEGORIAS_DATOS:
            control["fuera_de_dominio"] += 1
            continue
        secciones = [a.get("description"), a.get("functions"), a.get("desirable"), a.get("projects")]
        crudo = "\n".join(s for s in secciones if s)
        texto = "\n".join(limpiar_html(s) for s in secciones if s)
        if not texto:
            control["sin_texto"] += 1
            continue
        control["html_residual"] += int(bool(re.search(r"<[a-z/][^>]*>|&[a-z]+;", texto)))
        texto, n_pii = anonimizar(texto)
        clave = normalizar_espacios(texto)[:600]
        if clave in vistos:
            control["duplicados_por_texto"] += 1
            continue
        vistos[clave] = o["id"]
        empresa = (((a.get("company") or {}).get("data") or {}).get("attributes") or {}).get("name", "")
        paises = a.get("countries") or []
        ext = extraer_reglas(texto, patrones)
        for e in ext:
            e["id"] = o["id"]
        aviso = {
            "id": o["id"], "titulo": a.get("title", ""), "empresa": empresa,
            "paises": "/".join(paises), "abierto_a_peru": "Peru" in paises or "busqueda_PE" in o.get("origen", []),
            "modalidad": a.get("remote_modality", ""), "categoria": a.get("category_name", ""),
            "publicado": datetime.fromtimestamp(a["published_at"], timezone.utc).date().isoformat(),
            "primera_vez": o.get("primera_vez", ""), "ultima_vez": o.get("ultima_vez", ""), "estado": o.get("estado", ""),
            "idioma_api": a.get("lang", ""), "idioma_detectado": idioma(texto),
            "n_caracteres_html": len(crudo), "n_palabras": len(texto.split()), "n_oraciones": len(segmentar(texto)),
            "pii_enmascarada": n_pii, "n_tecnologias": len(ext),
            "url": f"https://www.getonbrd.com/jobs/{o['id']}",
            "sha1_texto": hashlib.sha1(texto.encode("utf-8")).hexdigest()[:12],
            "texto": texto,
        }
        avisos.append(aviso)
        extracciones.extend(ext)

    with open(carpeta / "avisos_limpios.jsonl", "w", encoding="utf-8") as f:
        for av in avisos:
            f.write(json.dumps(av, ensure_ascii=False) + "\n")
    campos = [k for k in avisos[0] if k != "texto"]
    with open(carpeta / "avisos_resumen.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(avisos)
    with open(carpeta / "extracciones_reglas.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "concepto", "familia", "mencion", "inicio", "fin", "evidencia"])
        w.writeheader()
        w.writerows(extracciones)

    n = len(avisos)
    frec = Counter(e["concepto"] for e in extracciones)
    por_empresa = Counter(a["empresa"] for a in avisos)
    # verificación interna: cada evidencia de reglas debe pasar el verificador E4
    ok_e4 = sum(verificar_evidencia(av["texto"], e["mencion"], e["evidencia"])["valida"]
                for av in avisos for e in extracciones if e["id"] == av["id"])
    titulos_repetidos = Counter((a["empresa"], normalizar_espacios(a["titulo"])) for a in avisos)
    stats = {
        "diccionario_version": version, "conceptos_diccionario": len(conceptos),
        "variantes_diccionario": sum(len(c["variantes"]) for c in conceptos.values()),
        **control, "avisos_datos_ia": n,
        "abiertos_a_peru": sum(a["abierto_a_peru"] for a in avisos),
        "estado": Counter(a["estado"] for a in avisos).most_common(),
        "paises": Counter(p for a in avisos for p in a["paises"].split("/")).most_common(),
        "categorias": Counter(a["categoria"] for a in avisos).most_common(),
        "modalidad": Counter(a["modalidad"] for a in avisos).most_common(),
        "idioma_detectado": Counter(a["idioma_detectado"] for a in avisos).most_common(),
        "idioma_api_no_especificado": sum(a["idioma_api"] == "lang_not_specified" for a in avisos),
        "publicado_min": min(a["publicado"] for a in avisos), "publicado_max": max(a["publicado"] for a in avisos),
        "palabras_promedio": round(sum(a["n_palabras"] for a in avisos) / n, 1),
        "palabras_min": min(a["n_palabras"] for a in avisos), "palabras_max": max(a["n_palabras"] for a in avisos),
        "avisos_menos_de_100_palabras": sum(a["n_palabras"] < 100 for a in avisos),
        "pii_enmascarada_total": sum(a["pii_enmascarada"] for a in avisos),
        "empresas_distintas": len(por_empresa), "top_empresas": por_empresa.most_common(6),
        "titulos_repetidos_misma_empresa": sum(c - 1 for c in titulos_repetidos.values() if c > 1),
        "extracciones_total": len(extracciones), "tecnologias_promedio_por_aviso": round(len(extracciones) / n, 2),
        "avisos_sin_tecnologias": sum(a["n_tecnologias"] == 0 for a in avisos),
        "conceptos_distintos": len(frec), "top_tecnologias": frec.most_common(20),
        "evidencias_reglas_que_pasan_E4": f"{ok_e4}/{len(extracciones)}",
    }
    (carpeta / "estadisticas.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: stats[k] for k in ["ofertas_crudas", "avisos_datos_ia", "abiertos_a_peru",
                                           "extracciones_total", "conceptos_distintos"]}, ensure_ascii=False))


# ---------------------------------------------------------------------------
# Partición desarrollo / prueba agrupada por empresa publicadora
# ---------------------------------------------------------------------------
def particion_empresa(empresa: str) -> str:
    h = int(hashlib.sha1(normalizar_espacios(empresa).encode("utf-8")).hexdigest()[:8], 16) / 0xFFFFFFFF
    return "desarrollo" if h < PROPORCION_DESARROLLO else "prueba"


def particionar(entrada: Path, carpeta: Path):
    avisos = [json.loads(l) for l in entrada.read_text(encoding="utf-8").splitlines()]
    filas = [{"id": a["id"], "empresa": a["empresa"], "particion": particion_empresa(a["empresa"])} for a in avisos]
    with open(carpeta / "particion.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "empresa", "particion"])
        w.writeheader()
        w.writerows(filas)
    c = Counter(r["particion"] for r in filas)
    e = Counter((r["particion"], r["empresa"]) for r in filas)
    resumen = {"avisos": dict(c), "empresas": dict(Counter(p for p, _ in e))}
    (carpeta / "particion_resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(resumen, ensure_ascii=False))


# ---------------------------------------------------------------------------
# Piloto de anotación: selección estratificada y exportación a Label Studio
# ---------------------------------------------------------------------------
CONFIG_LABEL_STUDIO = """<View>
  <Header value="$titulo — $empresa"/>
  <Labels name="tecnologia" toName="texto">
    <Label value="TECNOLOGIA" background="#4C9BE8"/>
  </Labels>
  <Text name="texto" value="$texto"/>
  <Choices name="familia" toName="texto" choice="single" showInLine="true">
    <Choice value="Análisis de datos y BI"/>
    <Choice value="Ingeniería de datos"/>
    <Choice value="Ciencia de datos y analítica avanzada"/>
    <Choice value="Ingeniería de ML e IA"/>
    <Choice value="Arquitectura, gobierno y gestión de datos"/>
    <Choice value="Fuera de dominio"/>
  </Choices>
  <TextArea name="subrol" toName="texto" placeholder="Subrol (ver taxonomia_roles_v0.json)" maxSubmissions="1"/>
</View>
"""


def preparar(entrada: Path, carpeta: Path, n: int, max_por_empresa: int = 2):
    avisos = [json.loads(l) for l in entrada.read_text(encoding="utf-8").splitlines()]
    _, _, patrones = cargar_diccionario()
    rnd = random.Random(SEMILLA)
    rnd.shuffle(avisos)
    elegidos, por_empresa = [], Counter()

    def tomar(cond, cupo):
        for a in avisos:
            if len([x for x in elegidos if cond(x)]) >= cupo or len(elegidos) >= n:
                return
            if a in elegidos or por_empresa[a["empresa"]] >= max_por_empresa or not cond(a):
                continue
            elegidos.append(a)
            por_empresa[a["empresa"]] += 1

    tomar(lambda a: a["abierto_a_peru"], n // 2)                 # mitad abiertos a Perú
    tomar(lambda a: a["idioma_detectado"] == "en", max(3, n // 5))  # al menos ~20 % en inglés
    tomar(lambda a: a["categoria"] == "Machine Learning / AI", n // 3)
    tomar(lambda a: True, n)                                     # completar
    carpeta.mkdir(parents=True, exist_ok=True)
    tareas = []
    for a in elegidos:
        ext = extraer_reglas(a["texto"], patrones)
        tareas.append({
            "data": {"id": a["id"], "titulo": a["titulo"], "empresa": a["empresa"], "texto": a["texto"]},
            "predictions": [{"model_version": "reglas_v0.2", "result": [
                {"from_name": "tecnologia", "to_name": "texto", "type": "labels",
                 "value": {"start": e["inicio"], "end": e["fin"], "text": e["mencion"], "labels": ["TECNOLOGIA"]}}
                for e in ext]}],
        })
    (carpeta / "piloto_label_studio.json").write_text(json.dumps(tareas, ensure_ascii=False, indent=1), encoding="utf-8")
    (carpeta / "label_studio_config.xml").write_text(CONFIG_LABEL_STUDIO, encoding="utf-8")
    with open(carpeta / "piloto_resumen.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "titulo", "empresa", "abierto_a_peru", "idioma", "categoria", "n_preanotaciones", "particion"])
        for t, a in zip(tareas, elegidos):
            w.writerow([a["id"], a["titulo"], a["empresa"], a["abierto_a_peru"], a["idioma_detectado"],
                        a["categoria"], len(t["predictions"][0]["result"]), particion_empresa(a["empresa"])])
    print(f"{len(tareas)} tareas; Perú={sum(a['abierto_a_peru'] for a in elegidos)}; "
          f"en={sum(a['idioma_detectado']=='en' for a in elegidos)}; empresas={len(por_empresa)}")


def main():
    ap = argparse.ArgumentParser(description="Data Jobs Radar v0.2")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("recolectar"); p.add_argument("--salida", type=Path, required=True)
    p = sub.add_parser("consolidar"); p.add_argument("--entradas", nargs="+", required=True); p.add_argument("--salida", type=Path, required=True)
    p = sub.add_parser("procesar"); p.add_argument("--entrada", type=Path, required=True); p.add_argument("--salida", type=Path, required=True)
    p = sub.add_parser("particionar"); p.add_argument("--entrada", type=Path, required=True); p.add_argument("--salida", type=Path, required=True)
    p = sub.add_parser("preparar"); p.add_argument("--entrada", type=Path, required=True); p.add_argument("--salida", type=Path, required=True); p.add_argument("--n", type=int, default=20)
    a = ap.parse_args()
    if a.cmd == "recolectar":
        recolectar(a.salida)
    elif a.cmd == "consolidar":
        rutas = [Path(x) for patron in a.entradas for x in sorted(glob.glob(patron))]
        consolidar(rutas, a.salida)
    elif a.cmd == "procesar":
        procesar(a.entrada, a.salida)
    elif a.cmd == "particionar":
        particionar(a.entrada, a.salida)
    else:
        preparar(a.entrada, a.salida, a.n)


if __name__ == "__main__":
    main()
