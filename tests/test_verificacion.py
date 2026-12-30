"""Casos de prueba de la etapa E4 (verificación literal de evidencia).
Las citas simulan salidas de un LLM sobre un fragmento real de un aviso
(Data Engineer, Guinea Mobile SAC, Get on Board, descargado el 10/12/2026)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data_jobs_radar import verificar_evidencia, extraer_reglas, cargar_diccionario  # noqa: E402

AVISO = ("- SQL avanzado.\n"
         "- Experiencia sólida con Python para procesamiento y automatización de datos.\n"
         "- Experiencia trabajando con Google BigQuery.\n"
         "- Git y experiencia trabajando con pull requests/code review.")

CASOS = [
    # (tecnologia, cita devuelta por el LLM, variantes, valida esperada, motivo esperado)
    ("BigQuery", "Experiencia trabajando con Google BigQuery.", None, True, "ok"),
    ("Python", "experiencia SOLIDA con python para procesamiento", None, True, "ok"),          # mayúsculas y tildes
    ("Python", "Experiencia sólida   con Python\npara procesamiento", None, True, "ok"),       # espacios y saltos
    ("Airflow", "Experiencia con Airflow para orquestar pipelines", None, False, "cita_no_encontrada"),  # alucinación
    ("Spark", "Experiencia trabajando con Google BigQuery.", None, False, "tecnologia_no_en_cita"),     # cita real, tecnología inventada
    ("GCP", "Experiencia trabajando con Google BigQuery.", ["google cloud"], False, "tecnologia_no_en_cita"),  # inferencia no literal
    ("Git", "Git y experiencia trabajando con pull requests", None, True, "ok"),
    ("Git", "", None, False, "sin_cita"),
]


class TestVerificacion(unittest.TestCase):
    def test_casos(self):
        for tec, cita, var, valida, motivo in CASOS:
            with self.subTest(tecnologia=tec, cita=cita):
                r = verificar_evidencia(AVISO, tec, cita, var)
                self.assertEqual(r["valida"], valida)
                self.assertEqual(r["motivo"], motivo)


class TestDiccionario(unittest.TestCase):
    def setUp(self):
        _, _, self.patrones = cargar_diccionario()

    def conceptos(self, texto):
        return {e["concepto"] for e in extraer_reglas(texto, self.patrones)}

    def test_fabric_ambiguo(self):
        self.assertNotIn("Microsoft Fabric", self.conceptos("Experiencia con Stratio Data Fabric"))
        self.assertIn("Microsoft Fabric", self.conceptos("Experiencia con Microsoft Fabric y Power BI"))

    def test_copilot_no_es_git(self):
        c = self.conceptos("Uso de GitHub Copilot en el día a día")
        self.assertNotIn("Git", c)
        self.assertIn("GitHub Copilot", c)

    def test_variantes(self):
        self.assertIn("Power BI", self.conceptos("Manejo de PBI y DAX"))
        self.assertIn("Terraform", self.conceptos("IaC con Terrafor"))
        self.assertIn("Talend", self.conceptos("ETL en Talend o Pentaho"))
        self.assertNotIn("Excel", self.conceptos("Somos un equipo excelente"))

    def test_informatica_carrera(self):
        self.assertNotIn("Informatica", self.conceptos("Título en Ingeniería Informática o afines"))
        self.assertIn("Informatica", self.conceptos("ETL con Informatica PowerCenter"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
