"""Exporta a JSON el contenido del agente que vive en MySQL.

  python exportar_json.py

Genera la carpeta `json/` con el catálogo de estímulos, convocatorias,
preguntas frecuentes y el trámite. NO exporta solicitudes ni casos, porque
contienen datos personales (cédulas, nombres y correos).
"""
import json
import os
from datetime import date, datetime
from decimal import Decimal

from dotenv import load_dotenv

load_dotenv()

import datos  # noqa: E402

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "json")


def _convertir(valor):
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return float(valor)
    if isinstance(valor, set):
        return sorted(valor)
    raise TypeError(f"No se puede convertir {type(valor).__name__}")


def guardar(nombre, contenido):
    ruta = os.path.join(CARPETA, nombre)
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(contenido, archivo, ensure_ascii=False, indent=2,
                  default=_convertir)
        archivo.write("\n")
    print(f"  {nombre}")


def principal():
    os.makedirs(CARPETA, exist_ok=True)
    catalogo = datos.cargar_catalogo()
    preguntas = datos.listar_faq()
    for pregunta in preguntas:
        pregunta["activa"] = bool(pregunta["activa"])
    procedimientos = datos.obtener_procedimientos("estimulos")

    print(f"Exportando a {CARPETA}:")
    guardar("estimulos.json", catalogo)
    guardar("convocatorias.json", datos.listar_convocatorias())
    guardar("preguntas_frecuentes.json", preguntas)
    guardar("procedimientos.json", procedimientos)
    guardar("agente_uniespinal.json", {
        "institucion": "UniEspinal",
        "exportado": datetime.now().isoformat(timespec="seconds"),
        "estimulos": catalogo,
        "preguntas_frecuentes": preguntas,
        "procedimientos": procedimientos,
    })


if __name__ == "__main__":
    principal()
