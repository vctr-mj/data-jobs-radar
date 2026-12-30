# Guía de anotación v0 — Data Jobs Radar

Versión 0 (17/12/2026). Se calibrará con el piloto de 20 avisos antes de anotar el corpus.

## 1. Qué se anota
En cada aviso se anotan dos cosas:

1. **TECNOLOGIA** (span): cada mención de una tecnología que el aviso pide o señala como deseable.
2. **Familia de rol** (una por aviso, entre 5 familias) y **subrol** (uno de los 18 de `taxonomia_roles_v0.json`).

## 2. Qué cuenta como TECNOLOGIA
Sí:
- Lenguajes (Python, SQL, R, Scala), librerías y frameworks (pandas, PyTorch, LangChain).
- Plataformas y servicios en la nube (AWS, GCP, Azure, BigQuery, SageMaker, Glue).
- Bases de datos, herramientas ETL/orquestación (PostgreSQL, Airflow, dbt, Talend).
- Herramientas de BI y ofimática usadas como requisito (Power BI, Tableau, Excel).
- Conceptos técnicos nombrados como requisito concreto: LLM, RAG, CI/CD, MCP.

No:
- Habilidades blandas, idiomas, años de experiencia, títulos universitarios ("Ingeniería Informática").
- Tecnologías que aparecen solo como descripción de la empresa o del producto y no como requisito
  ("nuestros clientes usan SAP" sin pedir conocimiento de SAP). En la duda, anotar y marcar comentario.
- Nombres de empresas o productos que no son tecnología del puesto (por ejemplo, "Data Fabric" de un cliente).

## 3. Límites del span
- Se marca el nombre mínimo de la tecnología: "Google **BigQuery**" → span "BigQuery"; "**Power BI**".
- Listas separadas por comas o barras: un span por tecnología ("PyTorch/TensorFlow" → dos spans).
- Variantes y siglas se marcan tal como aparecen ("PBI", "Terrafor"); la normalización la hace el diccionario.
- Si una tecnología aparece varias veces, se marcan todas las menciones (la evaluación usa el conjunto por aviso).

## 4. Pre-anotaciones
Las tareas traen pre-anotaciones del diccionario v0.2 (modelo `reglas_v0.2`). El anotador debe:
corregir límites, borrar falsos positivos y agregar lo que falte. En la partición de prueba, el segundo
anotador trabajará **sin** pre-anotaciones para medir el sesgo de anclaje.

## 5. Casos difíciles registrados
| Caso | Decisión v0 |
|---|---|
| "Ingeniería Informática" | No es tecnología (carrera) |
| "Stratio Data Fabric" | No es Microsoft Fabric; no se anota salvo que sea requisito |
| "GitHub Copilot" | Se anota como GitHub Copilot, no como Git |
| "Transformers" | Se anota solo si se refiere a la librería de Hugging Face |
| "Excel" como fuente de datos ("datos dispersos en Excel") | No se anota; sí si se pide manejo de Excel |
| "experiencia en nube" (sin proveedor) | No se anota (no hay tecnología concreta) |

## 6. Acuerdo
Dos anotadores independientes sobre el mismo subconjunto. Acuerdo de spans: F1 entre anotadores (exacto y
con solapamiento); familia de rol: kappa de Cohen. Umbral para pasar a anotación completa: F1 ≥ 0,80 y κ ≥ 0,70.
