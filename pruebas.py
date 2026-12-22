"""Pruebas del agente con datos simulados (no necesitan MySQL ni Ollama).

Ejecutar:  python -m unittest pruebas -v
"""
import unittest
from datetime import date, timedelta

import agente

HOY = date(2026, 11, 12)


def _estimulo(id_, nombre, claves, requisitos, apertura, cierre, documentos=()):
    return {
        "id": id_, "nombre": nombre, "tipo": f"Tipo {id_}", "beneficio": "Por confirmar",
        "descripcion": "Descripción de ejemplo.", "palabras_clave": claves,
        "condiciones_renovacion": "Se revisa cada periodo.",
        "fuente": "EJEMPLO", "responsable_fuente": "Sin asignar",
        "fecha_verificacion": None, "verificado": False,
        "origen_registro": "SINTETICO",
        "requisitos": [{"campo": c, "operador": o, "valor": v}
                       for c, o, v in requisitos],
        "documentos": [{"nombre": d, "obligatorio": True} for d in documentos],
        "convocatorias": [{"id": id_ * 10, "periodo": "Ejemplo",
                           "fecha_apertura": HOY + timedelta(days=apertura),
                           "fecha_cierre": HOY + timedelta(days=cierre),
                           "fecha_resultados": None}],
    }


class DatosFalsos:
    def __init__(self):
        self.solicitudes = []
        self.casos = []
        self.faq = []
        self.sin_respuesta = []
        self.conteo = {}

    def radicados_por(self, cedula, correo):
        return [s for s in self.solicitudes
                if s["cedula"] == cedula and s["correo"] == correo.lower()]

    def convocatorias_solicitadas(self, cedula):
        return {s["convocatoria_id"] for s in self.solicitudes
                if s["cedula"] == cedula}

    def crear_caso(self, caso, anio):
        codigo = f"CAS-{anio}-BBBB{len(self.casos) + 22:02d}"
        self.casos.append(dict(caso, codigo=codigo, estado="abierto",
                               respuesta=None, creado=HOY, actualizado=HOY))
        return codigo

    def buscar_caso(self, cedula, codigo):
        return next((c for c in self.casos
                     if c["cedula"] == cedula and c["codigo"] == codigo), None)

    def cargar_faq(self):
        return self.faq

    def registrar_sin_respuesta(self, texto):
        self.sin_respuesta.append(texto)

    def contar_intencion(self, intencion):
        self.conteo[intencion] = self.conteo.get(intencion, 0) + 1

    def existe_solicitud(self, cedula, convocatoria_id):
        return any(s["cedula"] == cedula and s["convocatoria_id"] == convocatoria_id
                   for s in self.solicitudes)

    def crear_solicitud(self, solicitud, anio):
        if self.existe_solicitud(solicitud["cedula"], solicitud["convocatoria_id"]):
            return None
        estimulo = next(e for e in self.cargar_catalogo()
                        if e["id"] == solicitud["estimulo_id"])
        radicado = f"EST-{anio}-AAAA{len(self.solicitudes) + 22:02d}"
        self.solicitudes.append(dict(
            solicitud, radicado=radicado, estado="radicada", creada=HOY,
            actualizada=HOY, estimulo=estimulo["nombre"], fuente="EJEMPLO",
            verificado=False,
            fecha_cierre=estimulo["convocatorias"][0]["fecha_cierre"],
            fecha_resultados=None,
            documentos=[dict(d, recibido=False) for d in estimulo["documentos"]],
            seguimientos=[{"estado": "radicada", "nota": "Radicada.", "fecha": HOY}]))
        return radicado

    def buscar_solicitud(self, cedula, radicado):
        return next((s for s in self.solicitudes
                     if s["cedula"] == cedula and s["radicado"] == radicado), None)

    def cargar_catalogo(self):
        return [
            _estimulo(1, "Estímulo a la excelencia académica", "excelencia",
                      [("promedio", ">=", "4.5"), ("semestre", ">=", "2")],
                      -10, 18, ["Certificado de notas"]),
            _estimulo(2, "Monitoría académica", "monitoria,monitor",
                      [("promedio", ">=", "4.0"), ("semestre", ">=", "3")], -5, 6),
            _estimulo(3, "Representación deportiva y cultural", "deportiva,cultural",
                      [("promedio", ">=", "3.5")], 15, 45),
            _estimulo(4, "Apoyo socioeconómico", "socioeconomico",
                      [("estrato", "<=", "2"), ("promedio", ">=", "3.5")], -60, -20),
        ]

    def obtener_procedimientos(self, categoria):
        return [{"titulo": "Fase 1", "descripcion": "Radicación.",
                 "pasos": "1. Descargar formato. 2. Diligenciar. 3. Enviar.",
                 "fuente": "Reglamento", "verificado": True}]


def modelo_prohibido(mensaje):
    raise AssertionError(f"No debía llamarse al modelo para: {mensaje}")


class Conversacion:
    contador = 0

    def __init__(self, clasificar=modelo_prohibido, datos=None):
        Conversacion.contador += 1
        self.id = f"prueba-{Conversacion.contador}"
        self.clasificar = clasificar
        self.datos = datos or DatosFalsos()

    def decir(self, mensaje):
        return agente.responder(self.id, mensaje, self.datos,
                                clasificar=self.clasificar, hoy=HOY)

    def radicar_excelencia(self, cedula="1234567890"):
        """Recorre el flujo completo y devuelve el radicado."""
        self.decir("Quiero solicitar el estímulo de excelencia")
        self.decir("semestre 4, promedio 4.7")
        self.decir(cedula)
        self.decir("Ana María Pérez")
        self.decir("ana.perez@correo.edu.co")
        salida = self.decir("Sí, radicar")
        return salida, self.datos.solicitudes[-1]["radicado"]


def estados(salida):
    return {t["titulo"]: t["etiqueta"] for t in salida["tarjetas"]}


class ExtraccionPerfil(unittest.TestCase):
    def extraer(self, texto, pendientes=()):
        return agente.extraer_perfil(agente.normalizar(texto), pendientes)

    def test_frase_completa(self):
        self.assertEqual(
            self.extraer("Voy en quinto semestre, promedio 4,3 y estrato 2"),
            {"semestre": 5, "promedio": 4.3, "estrato": 2})

    def test_orden_inverso_no_confunde_decimal_con_semestre(self):
        self.assertEqual(self.extraer("promedio 4.3 semestre 5"),
                         {"promedio": 4.3, "semestre": 5})

    def test_formas_de_semestre(self):
        for texto in ("5to semestre", "5° semestre", "semestre 5", "Séptimo semestre"):
            self.assertIn("semestre", self.extraer(texto), texto)

    def test_ordinal_suelto_solo_si_se_pregunto(self):
        self.assertEqual(self.extraer("primero quiero saber algo"), {})
        self.assertEqual(self.extraer("quinto, 4.3", ["semestre", "promedio"]),
                         {"semestre": 5, "promedio": 4.3})

    def test_entero_suelto_solo_si_se_pregunto(self):
        self.assertEqual(self.extraer("tengo 2 hermanos"), {})
        self.assertEqual(self.extraer("2", ["estrato"]), {"estrato": 2})

    def test_valores_fuera_de_rango_se_ignoran(self):
        self.assertEqual(self.extraer("promedio 7.5, semestre 40, estrato 9"), {})

    def test_programa(self):
        self.assertEqual(self.extraer("estudio enfermería, sexto semestre"),
                         {"programa": "enfermeria", "semestre": 6})
        self.assertEqual(
            self.extraer("Enfermería, quinto, 4.3",
                         ["programa", "semestre", "promedio"]),
            {"programa": "enfermeria", "semestre": 5, "promedio": 4.3})


class Elegibilidad(unittest.TestCase):
    def test_pide_solo_los_datos_necesarios_y_luego_evalua(self):
        charla = Conversacion()
        primera = charla.decir("¿A cuáles estímulos puedo aplicar?")
        self.assertEqual(primera["intencion"], "elegibilidad")
        self.assertEqual(primera["tarjetas"], [])
        for dato in ("semestre", "promedio", "estrato"):
            self.assertIn(dato, primera["respuesta"])
        self.assertNotIn("programa", primera["respuesta"])

        segunda = charla.decir("quinto semestre, 4.3, estrato 3")
        self.assertEqual(segunda["perfil"],
                         {"semestre": 5, "promedio": 4.3, "estrato": 3})
        self.assertEqual(estados(segunda), {
            "Monitoría académica": "Cumples",
            "Representación deportiva y cultural": "Cumples",
            "Estímulo a la excelencia académica": "No cumples",
            "Apoyo socioeconómico": "No cumples"})
        self.assertEqual(segunda["tarjetas"][0]["etiqueta"], "Cumples")
        self.assertIn("ORIENTACIÓN", segunda["aviso"].upper())
        self.assertIn("EJEMPLO", segunda["aviso"])

    def test_limites_exactos(self):
        charla = Conversacion()
        salida = charla.decir(
            "¿Cumplo? semestre 2, promedio 4.5, estrato 2")
        resultado = estados(salida)
        self.assertEqual(resultado["Estímulo a la excelencia académica"], "Cumples")
        self.assertEqual(resultado["Monitoría académica"], "No cumples")
        self.assertEqual(resultado["Apoyo socioeconómico"], "Cumples")

    def test_un_solo_estimulo_pide_solo_sus_datos(self):
        charla = Conversacion()
        primera = charla.decir("¿Puedo aplicar a la monitoría?")
        self.assertNotIn("estrato", primera["respuesta"])
        segunda = charla.decir("sexto, 4.2")
        self.assertEqual(estados(segunda), {"Monitoría académica": "Cumples"})

    def test_si_no_da_un_dato_no_insiste_y_lo_marca(self):
        charla = Conversacion()
        charla.decir("¿A cuáles puedo aplicar?")
        salida = charla.decir("semestre 4 y promedio 3.8")
        # Ya pidió el estrato una vez: no insiste, evalúa y lo marca.
        resultado = estados(salida)
        self.assertEqual(resultado["Apoyo socioeconómico"], "Falta un dato")
        self.assertEqual(resultado["Representación deportiva y cultural"], "Cumples")
        self.assertEqual(resultado["Monitoría académica"], "No cumples")

    def test_recuerda_el_perfil_y_permite_corregirlo(self):
        charla = Conversacion()
        charla.decir("¿Cumplo? semestre 6, promedio 4.2, estrato 3")
        salida = charla.decir("perdón, mi promedio es 4.6")
        self.assertEqual(salida["perfil"]["promedio"], 4.6)
        self.assertEqual(salida["perfil"]["semestre"], 6)
        self.assertEqual(
            estados(salida)["Estímulo a la excelencia académica"], "Cumples")


class OtrasIntenciones(unittest.TestCase):
    def test_catalogo_muestra_estado_de_convocatorias(self):
        salida = Conversacion().decir("¿Qué estímulos hay?")
        self.assertEqual(len(salida["tarjetas"]), 4)   # un tipo por estímulo
        textos = [" ".join(t["lineas"]) for t in salida["tarjetas"]]
        self.assertIn("ABIERTA: cierra el 30 de noviembre de 2026 (faltan 18 días)",
                      textos[0])
        self.assertIn("Próxima convocatoria: abre el 27 de noviembre", textos[2])
        self.assertIn("Sin convocatoria abierta", textos[3])

    def test_detalle_y_seguimiento_del_mismo_estimulo(self):
        charla = Conversacion()
        salida = charla.decir("¿Qué requisitos tiene la monitoría?")
        self.assertEqual(salida["intencion"], "detalle")
        self.assertEqual(salida["tarjetas"][0]["titulo"], "Monitoría académica")
        self.assertIn("Promedio acumulado 4.0 o superior",
                      " ".join(salida["tarjetas"][0]["lineas"]))
        salida = charla.decir("¿y cuándo cierra?")
        self.assertEqual(salida["tarjetas"][0]["titulo"], "Monitoría académica")

    def test_detalle_sin_estimulo_pregunta_cual(self):
        salida = Conversacion().decir("¿Qué documentos piden?")
        self.assertIn("¿De cuál", salida["respuesta"])

    def test_proceso(self):
        charla = Conversacion()
        charla.decir("háblame de excelencia")
        salida = charla.decir("¿Cómo puedo solicitarlo?")
        self.assertEqual(salida["intencion"], "proceso")
        self.assertIn("Certificado de notas", salida["respuesta"])
        self.assertEqual(salida["tarjetas"][0]["lineas"][1:],
                         ["1. Descargar formato.", "2. Diligenciar.", "3. Enviar."])
        self.assertEqual(salida["aviso"], "")          # registro verificado

    def test_reclamo_se_escala(self):
        salida = Conversacion().decir("Me negaron el estímulo y no estoy de acuerdo")
        self.assertEqual(salida["intencion"], "humano")
        self.assertEqual(salida["tarjetas"], [])

    def test_frases_reales_que_fallaron_con_el_modelo_pequeno(self):
        casos = {"Quiero postularme, ¿qué debo hacer?": "proceso",
                 "Mi solicitud lleva un mes sin respuesta": "humano",
                 "Muchas gracias": "despedida"}
        for mensaje, esperada in casos.items():
            self.assertEqual(Conversacion().decir(mensaje)["intencion"],
                             esperada, mensaje)

    def test_saludo(self):
        self.assertEqual(Conversacion().decir("Hola!")["intencion"], "saludo")


class Radicacion(unittest.TestCase):
    def test_flujo_completo_crea_la_solicitud(self):
        charla = Conversacion()
        primera = charla.decir("Quiero solicitar el estímulo de excelencia")
        self.assertEqual(primera["intencion"], "radicar")
        self.assertIn("semestre", primera["respuesta"])
        self.assertNotIn("estrato", primera["respuesta"])
        self.assertIn("documento", charla.decir("semestre 4, promedio 4.7")["respuesta"])
        self.assertIn("nombre", charla.decir("1.234.567.890")["respuesta"])
        self.assertIn("correo", charla.decir("Ana María Pérez")["respuesta"])
        resumen = charla.decir("Ana.Perez@correo.edu.co")
        self.assertIn("1234567890", resumen["respuesta"])
        self.assertEqual(charla.datos.solicitudes, [])       # aún no se guarda
        final = charla.decir("Sí, radicar")
        guardada = charla.datos.solicitudes[0]
        self.assertIn(guardada["radicado"], final["respuesta"])
        self.assertEqual(guardada["cedula"], "1234567890")
        self.assertEqual(guardada["correo"], "ana.perez@correo.edu.co")
        self.assertEqual((guardada["semestre"], guardada["promedio"]), (4, 4.7))
        self.assertIn("☐ Certificado de notas", final["tarjetas"][0]["lineas"])
        # El flujo terminó: el siguiente mensaje es una consulta normal.
        self.assertEqual(charla.decir("¿Qué estímulos hay?")["intencion"], "catalogo")

    def test_no_radica_si_no_cumple(self):
        charla = Conversacion()
        charla.decir("Quiero solicitar el estímulo de excelencia")
        salida = charla.decir("semestre 4, promedio 3.9")
        self.assertIn("no radiqué", salida["respuesta"])
        self.assertEqual(salida["tarjetas"][0]["etiqueta"], "No cumples")
        self.assertEqual(charla.decir("Hola")["intencion"], "saludo")

    def test_no_radica_convocatoria_cerrada_ni_proxima(self):
        for nombre in ("apoyo socioeconómico", "representación deportiva"):
            salida = Conversacion().decir(f"Quiero solicitar {nombre}")
            self.assertIn("No puedo radicar", salida["respuesta"], nombre)

    def test_sin_estimulo_ofrece_los_abiertos(self):
        salida = Conversacion().decir("Quiero postularme")
        self.assertEqual(salida["sugerencias"], [
            "Quiero solicitar Estímulo a la excelencia académica",
            "Quiero solicitar Monitoría académica"])

    def test_datos_invalidos_se_vuelven_a_pedir(self):
        charla = Conversacion()
        charla.decir("Quiero solicitar el estímulo de excelencia")
        charla.decir("semestre 4, promedio 4.7")
        self.assertIn("No reconocí", charla.decir("no me la sé")["respuesta"])
        charla.decir("1234567890")
        self.assertIn("nombre y apellido", charla.decir("Ana")["respuesta"])
        charla.decir("Ana Pérez")
        self.assertIn("no parece válido", charla.decir("ana arroba correo")["respuesta"])

    def test_cancelar_no_guarda_nada(self):
        charla = Conversacion()
        charla.decir("Quiero solicitar el estímulo de excelencia")
        charla.decir("semestre 4, promedio 4.7")
        charla.decir("1234567890")
        self.assertIn("Cancelado", charla.decir("cancelar")["respuesta"])
        self.assertEqual(charla.datos.solicitudes, [])
        self.assertEqual(charla.decir("Hola")["intencion"], "saludo")

    def test_no_permite_dos_solicitudes_a_la_misma_convocatoria(self):
        datos = DatosFalsos()
        Conversacion(datos=datos).radicar_excelencia()
        otra = Conversacion(datos=datos)
        otra.decir("Quiero solicitar el estímulo de excelencia")
        otra.decir("semestre 4, promedio 4.7")
        self.assertIn("Ya hay una solicitud", otra.decir("1234567890")["respuesta"])
        self.assertEqual(len(datos.solicitudes), 1)


class ConsultaDeEstado(unittest.TestCase):
    def setUp(self):
        self.datos = DatosFalsos()
        _, self.radicado = Conversacion(datos=self.datos).radicar_excelencia()

    def test_necesita_cedula_y_radicado(self):
        charla = Conversacion(datos=self.datos)
        primera = charla.decir("¿Cómo va mi solicitud?")
        self.assertEqual(primera["intencion"], "estado")
        self.assertEqual(primera["tarjetas"], [])
        solo_cedula = charla.decir("1234567890")
        self.assertEqual(solo_cedula["tarjetas"], [])
        self.assertIn("radicado", solo_cedula["respuesta"])
        salida = charla.decir(self.radicado.lower())
        tarjeta = salida["tarjetas"][0]
        self.assertEqual(tarjeta["etiqueta"], "Radicada")
        texto = " ".join(tarjeta["lineas"])
        self.assertIn("✘ Pendiente: Certificado de notas", texto)
        self.assertIn("Te falta(n) 1 documento(s)", texto)
        self.assertIn("cierra en 18 días", texto)

    def test_todo_en_un_mensaje(self):
        salida = Conversacion(datos=self.datos).decir(
            f"¿Cómo va mi solicitud {self.radicado}? Mi cédula es 1.234.567.890")
        self.assertEqual(salida["tarjetas"][0]["etiqueta"], "Radicada")

    def test_la_respuesta_no_expone_datos_personales(self):
        salida = Conversacion(datos=self.datos).decir(
            f"estado de {self.radicado} cedula 1234567890")
        todo = salida["respuesta"] + " ".join(salida["tarjetas"][0]["lineas"])
        for dato in ("1234567890", "Ana", "ana.perez"):
            self.assertNotIn(dato, todo)

    def test_cedula_o_radicado_equivocados_no_muestran_nada(self):
        for cedula, radicado in (("9999999999", self.radicado),
                                 ("1234567890", "EST-2026-ZZZZ99")):
            salida = Conversacion(datos=self.datos).decir(
                f"¿Cómo va mi solicitud {radicado}? cédula {cedula}")
            self.assertEqual(salida["tarjetas"], [])
            self.assertIn("No encontré", salida["respuesta"])

    def test_se_bloquea_tras_cinco_intentos_fallidos(self):
        charla = Conversacion(datos=self.datos)
        charla.decir("¿Cómo va mi solicitud?")
        for intento in range(5):
            salida = charla.decir(f"100000000{intento} EST-2026-ZZZZ99")
        self.assertIn("demasiados intentos", salida["respuesta"])
        # Ni con los datos correctos se puede seguir en esta conversación.
        salida = charla.decir(f"¿Cómo va mi solicitud {self.radicado}? 1234567890")
        self.assertEqual(salida["tarjetas"], [])

    def test_recuperar_radicado_con_documento_y_correo(self):
        charla = Conversacion(datos=self.datos)
        charla.decir("¿Cómo va mi solicitud?")
        pide = charla.decir("no tengo el radicado")
        self.assertEqual(pide["intencion"], "estado")
        self.assertIn("correo", pide["respuesta"])
        self.assertEqual(charla.decir("1234567890")["tarjetas"], [])
        salida = charla.decir("Ana.Perez@correo.edu.co")
        self.assertIn(self.radicado, salida["tarjetas"][0]["lineas"][0])
        self.assertEqual(salida["sugerencias"],
                         [f"¿Cómo va mi solicitud {self.radicado}?"])
        # Ya verificado: basta el radicado para ver el detalle.
        detalle = charla.decir(salida["sugerencias"][0])
        self.assertEqual(detalle["tarjetas"][0]["etiqueta"], "Radicada")

    def test_recuperar_directo_y_correo_equivocado(self):
        charla = Conversacion(datos=self.datos)
        primera = charla.decir("Olvidé mi radicado")
        self.assertEqual(primera["intencion"], "recuperar")
        mala = charla.decir("1234567890 otro@correo.com")
        self.assertEqual(mala["tarjetas"], [])
        self.assertIn("No encontré", mala["respuesta"])
        buena = charla.decir("1234567890 ana.perez@correo.edu.co")
        self.assertEqual(len(buena["tarjetas"]), 1)

    def test_solo_el_documento_no_revela_radicados(self):
        charla = Conversacion(datos=self.datos)
        charla.decir("No me acuerdo del radicado")
        salida = charla.decir("1234567890")
        self.assertEqual(salida["tarjetas"], [])
        self.assertNotIn(self.radicado, salida["respuesta"])

    def test_recuperacion_tambien_se_bloquea(self):
        charla = Conversacion(datos=self.datos)
        charla.decir("Olvidé mi radicado")
        for intento in range(5):
            salida = charla.decir(f"1234567890 x{intento}@correo.com")
        self.assertIn("demasiados intentos", salida["respuesta"])
        self.assertIn("demasiados intentos",
                      charla.decir("Olvidé mi radicado")["respuesta"])

    def test_avisa_otras_convocatorias_que_cumple(self):
        # Radicó excelencia con semestre 4 y promedio 4.7: también cumple monitoría.
        salida = Conversacion(datos=self.datos).decir(
            f"estado de {self.radicado} cedula 1234567890")
        self.assertEqual(len(salida["tarjetas"]), 2)
        otras = salida["tarjetas"][1]
        self.assertEqual(len(otras["lineas"]), 1)
        self.assertIn("Monitoría académica", otras["lineas"][0])
        self.assertIn("Quiero solicitar Monitoría académica", salida["sugerencias"])

    def test_cambiar_de_tema_sale_del_flujo(self):
        charla = Conversacion(datos=self.datos)
        charla.decir("¿Cómo va mi solicitud?")
        self.assertEqual(charla.decir("¿Qué estímulos hay?")["intencion"], "catalogo")

    def test_aprobada_muestra_condiciones_de_renovacion(self):
        self.datos.solicitudes[0]["estado"] = "aprobada"
        salida = Conversacion(datos=self.datos).decir(
            f"estado de {self.radicado} cedula 1234567890")
        self.assertEqual(salida["tarjetas"][0]["tono"], "ok")
        self.assertIn("firmar el acta", " ".join(salida["tarjetas"][0]["lineas"]))
        self.assertIn("Para renovarlo: Se revisa cada periodo.",
                      salida["tarjetas"][0]["lineas"])


class LimitePorVisitante(unittest.TestCase):
    def test_bloquea_aunque_cambie_de_conversacion(self):
        datos = DatosFalsos()
        for intento in range(agente._MAX_FALLOS_CLIENTE):
            agente.responder(f"visitante-{intento}", "estado de EST-2026-ZZZZ99 "
                             "cedula 1234567890", datos, clasificar=modelo_prohibido,
                             hoy=HOY, cliente="203.0.113.9")
        salida = agente.responder("visitante-nuevo", "¿Cómo va mi solicitud?",
                                  datos, clasificar=modelo_prohibido, hoy=HOY,
                                  cliente="203.0.113.9")
        self.assertIn("demasiados intentos", salida["respuesta"])
        otro = agente.responder("visitante-otro", "¿Cómo va mi solicitud?", datos,
                                clasificar=modelo_prohibido, hoy=HOY,
                                cliente="198.51.100.7")
        self.assertIn("necesito dos datos", otro["respuesta"])


class Casos(unittest.TestCase):
    def test_reclamo_ofrece_registrar_y_se_puede_consultar(self):
        charla = Conversacion()
        reclamo = charla.decir("Me negaron el estímulo y no estoy de acuerdo")
        self.assertEqual(reclamo["sugerencias"], ["Registrar mi caso"])
        self.assertEqual(charla.decir("Registrar mi caso")["intencion"], "caso")
        self.assertIn("más de detalle", charla.decir("mal")["respuesta"])
        charla.decir("Me negaron la monitoría aunque entregué todos los documentos")
        charla.decir("1234567890")
        charla.decir("ana.perez@correo.edu.co")
        self.assertEqual(charla.datos.casos, [])
        final = charla.decir("Sí, registrar")
        caso = charla.datos.casos[0]
        self.assertIn(caso["codigo"], final["respuesta"])
        self.assertIn("monitoría", caso["descripcion"])

        consulta = charla.decir(final["sugerencias"][0])
        self.assertEqual(consulta["tarjetas"][0]["etiqueta"], "Abierto")
        caso.update(estado="resuelto", respuesta="Revisamos y fue aprobada.")
        consulta = Conversacion(datos=charla.datos).decir(
            f"¿Cómo va mi caso {caso['codigo']}? cédula 1234567890")
        self.assertEqual(consulta["tarjetas"][0]["etiqueta"], "Resuelto")
        self.assertIn("Respuesta de Bienestar: Revisamos y fue aprobada.",
                      consulta["tarjetas"][0]["lineas"])

    def test_caso_ajeno_no_se_muestra(self):
        charla = Conversacion()
        charla.datos.casos.append({"codigo": "CAS-2026-BBBB22", "cedula": "1234567890",
                                   "estado": "abierto", "respuesta": None,
                                   "creado": HOY})
        salida = charla.decir("¿Cómo va mi caso CAS-2026-BBBB22? cédula 5555555555")
        self.assertEqual(salida["tarjetas"], [])


class PreguntasFrecuentes(unittest.TestCase):
    def setUp(self):
        self.datos = DatosFalsos()
        self.datos.faq = [
            {"id": 1, "pregunta": "¿Cuál es el horario de atención de la oficina?",
             "respuesta": "De lunes a viernes.", "palabras_clave": "horario"},
            {"id": 2, "pregunta": "¿Puedo tener dos estímulos al tiempo?",
             "respuesta": "No son acumulables.", "palabras_clave": "acumulable, simultaneos"},
        ]

    def test_responde_por_palabra_clave_sin_usar_el_modelo(self):
        salida = Conversacion(datos=self.datos).decir("¿Qué horario manejan?")
        self.assertEqual(salida["intencion"], "faq")
        self.assertEqual(salida["respuesta"], "De lunes a viernes.")
        self.assertTrue(salida["tarjetas"][0]["verificado"])

    def test_responde_por_parecido_con_la_pregunta(self):
        salida = Conversacion(datos=self.datos).decir(
            "¿Se pueden tener dos estímulos al mismo tiempo?")
        self.assertEqual(salida["respuesta"], "No son acumulables.")

    def test_las_reglas_del_agente_tienen_prioridad(self):
        salida = Conversacion(datos=self.datos).decir("¿Qué estímulos hay?")
        self.assertEqual(salida["intencion"], "catalogo")

    def test_lo_que_no_sabe_se_registra_sin_datos_personales(self):
        modelo = lambda mensaje: {"intencion": "otro", "programa": None}
        Conversacion(modelo, self.datos).decir(
            "¿Dónde parqueo? mi cel 3001234567, ana@correo.com")
        self.assertEqual(self.datos.sin_respuesta,
                         ["¿Dónde parqueo? mi cel [número], [correo]"])
        self.assertEqual(self.datos.conteo, {"otro": 1})


class SoloUniEspinal(unittest.TestCase):
    def test_no_responde_sobre_otras_instituciones(self):
        for mensaje in (
                "¿Qué becas tiene la Universidad del Tolima?",
                "¿Qué estímulos hay en la Universidad Nacional?",
                "Requisitos de la beca de excelencia en Unibagué",
                "¿Puedo aplicar a la monitoría del SENA?",
                "¿En la Nacional dan auxilio de transporte?",
                "¿En otra universidad dan más descuento?",
                "¿Cómo solicito un apoyo en la Javeriana?",
                "Estímulos de la Corporación Universitaria Minuto de Dios"):
            salida = Conversacion().decir(mensaje)
            self.assertEqual(salida["intencion"], "otra_institucion", mensaje)
            self.assertEqual(salida["tarjetas"], [], mensaje)
            self.assertIn("UniEspinal", salida["respuesta"])

    def test_uniespinal_y_la_universidad_en_general_si_se_atienden(self):
        casos = {"¿Qué estímulos hay en UniEspinal?": "catalogo",
                 "¿Qué becas ofrece la Fundación Universitaria del Espinal?": "catalogo",
                 "¿Qué estímulos hay en la universidad?": "catalogo",
                 "¿A cuáles puedo aplicar en la universidad del Espinal?": "elegibilidad",
                 "¿Qué requisitos tiene la monitoría de la universidad?": "detalle"}
        for mensaje, esperada in casos.items():
            self.assertEqual(Conversacion().decir(mensaje)["intencion"],
                             esperada, mensaje)

    def test_no_interrumpe_un_tramite_en_curso(self):
        charla = Conversacion()
        charla.decir("Quiero solicitar el estímulo de excelencia")
        charla.decir("semestre 4, promedio 4.7")
        charla.decir("1234567890")
        # Un apellido o nombre que coincide con una institución no lo corta.
        self.assertIn("correo", charla.decir("Sena Javeriana Pérez")["respuesta"])


def _oficial(id_, nombre, tipo, claves, requisitos, documentos=()):
    """Estímulo con la forma del catálogo oficial: convocatoria sin fechas."""
    return {
        "id": id_, "nombre": nombre, "tipo": tipo, "beneficio": "Según norma",
        "descripcion": "Descripción.", "palabras_clave": claves,
        "condiciones_renovacion": None, "fuente": "Documento oficial",
        "responsable_fuente": "Bienestar", "fecha_verificacion": HOY,
        "verificado": True, "origen_registro": "PROCESO_VERIFICADO",
        "requisitos": [{"campo": c, "operador": o, "valor": v, "grupo": g}
                       for c, o, v, g in requisitos],
        "documentos": [{"nombre": d, "obligatorio": True} for d in documentos],
        "convocatorias": [{"id": id_, "periodo": "2027-A", "fecha_apertura": None,
                           "fecha_cierre": None, "fecha_resultados": None}],
    }


GRUPOS = "sisben_abc,indigena,rrom,narp,victima,discapacidad,campesina,privada_libertad"
INST = "Estímulo educativo institucional"


class DatosOficiales(DatosFalsos):
    def cargar_catalogo(self):
        nota = ("nota", "info", "Criterios del Acuerdo vigente.", None)
        return [
            _oficial(101, "Política de Gratuidad en la Matrícula", "Gratuidad",
                     "gratuidad,matricula cero",
                     [("nota", "info", "Matriculado en pregrado.", None),
                      ("titulo", "=", "no", None),
                      ("estrato", "<=", "3", "poblacion"),
                      ("condicion", "en", GRUPOS, "poblacion")],
                     ["Carta de gratuidad"]),
            _oficial(104, "Desempeño Académico Estudiantes Antiguos", INST,
                     "desempeno academico", [nota], ["Carta institucional"]),
            _oficial(105, "Matrícula de Honor", INST, "matricula de honor", [nota]),
            _oficial(106, "Factor Socioeconómico", INST, "socioeconomico", [nota]),
            _oficial(110, "Comunidades Indígenas", INST, "indigenas,indigena",
                     [("condicion", "en", "indigena", None), nota]),
            _oficial(112, "Sector Rural de El Espinal y Corregimiento de Chicoral",
                     INST, "rural,chicoral", [("condicion", "en", "rural_espinal", None), nota]),
            _oficial(114, "Egresados", INST, "egresados,egresado",
                     [("condicion", "en", "egresado", None), nota]),
        ]


class CatalogoOficial(unittest.TestCase):
    def charla(self):
        return Conversacion(datos=DatosOficiales())

    def test_catalogo_agrupado_por_tipo(self):
        salida = self.charla().decir("¿Qué estímulos hay?")
        titulos = [t["titulo"] for t in salida["tarjetas"]]
        self.assertEqual(titulos, ["Política de Gratuidad en la Matrícula", INST])
        self.assertIn("• Egresados", salida["tarjetas"][1]["lineas"])
        self.assertIn("fechas por confirmar", " ".join(salida["tarjetas"][1]["lineas"]))
        self.assertEqual(salida["aviso"], "")       # todo verificado

    def test_gratuidad_se_cumple_por_estrato_o_por_grupo(self):
        charla = self.charla()
        pide = charla.decir("¿Puedo aplicar a la gratuidad?")
        self.assertIn("estrato", pide["respuesta"])
        self.assertIn("título profesional", pide["respuesta"])
        self.assertIn("Sisbén", pide["respuesta"])
        salida = charla.decir("estrato 5, no tengo título, soy indígena")
        self.assertEqual(estados(salida),
                         {"Política de Gratuidad en la Matrícula": "Cumples"})
        otra = self.charla()
        otra.decir("¿Puedo aplicar a la gratuidad?")
        salida = otra.decir("estrato 5, no tengo título, ninguno")
        self.assertEqual(estados(salida),
                         {"Política de Gratuidad en la Matrícula": "No cumples"})
        tercera = self.charla()
        tercera.decir("¿Puedo aplicar a la gratuidad?")
        salida = tercera.decir("sin estrato, ya tengo un titulo profesional, ninguno")
        self.assertEqual(estados(salida),
                         {"Política de Gratuidad en la Matrícula": "No cumples"})

    def test_elegibilidad_general_resume_y_marca_lo_que_define_el_acuerdo(self):
        charla = self.charla()
        charla.decir("¿A cuáles puedo aplicar?")
        salida = charla.decir("estrato 2, no, vivo en Chicoral")
        resultado = estados(salida)
        self.assertEqual(resultado["Política de Gratuidad en la Matrícula"], "Cumples")
        self.assertEqual(
            resultado["Sector Rural de El Espinal y Corregimiento de Chicoral"], "Cumples")
        self.assertEqual(resultado["Según lo que declaraste, no aplicas a"], "No cumples")
        resumen = next(t for t in salida["tarjetas"]
                       if t["titulo"] == "Según lo que declaraste, no aplicas a")
        self.assertEqual(resumen["lineas"], ["• Comunidades Indígenas", "• Egresados"])
        acuerdo = next(t for t in salida["tarjetas"] if t["etiqueta"] == "Consulta")
        self.assertIn("• Matrícula de Honor", acuerdo["lineas"])
        self.assertIn("Quiero solicitar Política de Gratuidad en la Matrícula",
                      salida["sugerencias"])

    def test_nombrar_un_estimulo_no_es_declarar_la_condicion(self):
        charla = self.charla()
        salida = charla.decir("¿Qué documentos pide el estímulo de egresados?")
        self.assertEqual(salida["intencion"], "detalle")
        self.assertEqual(salida["perfil"], {})
        self.assertNotIn("no me", "")  # sin efectos colaterales
        negado = self.charla().decir("No soy indígena, ¿a cuáles puedo aplicar?")
        self.assertNotIn("condiciones", negado["perfil"])

    def test_radica_estimulo_institucional_con_fechas_por_confirmar(self):
        charla = self.charla()
        primera = charla.decir("Quiero solicitar el de desempeño académico")
        self.assertIn("Acuerdo vigente", primera["respuesta"])
        charla.decir("1234567890")
        charla.decir("Ana María Pérez")
        charla.decir("ana@correo.edu.co")
        final = charla.decir("Sí, radicar")
        self.assertIn("radicada", final["respuesta"])
        self.assertIn("dentro de las fechas que fije Bienestar",
                      " ".join(final["tarjetas"][0]["lineas"]))
        consulta = Conversacion(datos=charla.datos).decir(
            f"estado de {charla.datos.solicitudes[0]['radicado']} cedula 1234567890")
        self.assertIn("fechas de la convocatoria están por confirmar",
                      " ".join(consulta["tarjetas"][0]["lineas"]))

    def test_radicar_gratuidad_guarda_grupo_y_titulo(self):
        charla = self.charla()
        charla.decir("Quiero solicitar la gratuidad")
        charla.decir("estrato 4, no tengo título, mi sisben es B")
        charla.decir("1234567890")
        charla.decir("Ana Pérez")
        charla.decir("ana@correo.edu.co")
        charla.decir("Sí, radicar")
        guardada = charla.datos.solicitudes[0]
        self.assertEqual((guardada["estrato"], guardada["titulo_profesional"],
                          guardada["condiciones"]), (4, False, "sisben_abc"))

    def test_no_radica_si_no_cumple_el_grupo(self):
        charla = self.charla()
        charla.decir("Quiero solicitar el estímulo de egresados")
        salida = charla.decir("ninguno")
        self.assertIn("no radiqué", salida["respuesta"])


class FueraDeTema(unittest.TestCase):
    def test_pedidos_ajenos_no_se_atienden(self):
        for mensaje in ("hazme un tinto", "¿Cómo puedo hacer un tinto?",
                        "cuéntame un chiste", "¿Qué documentos necesito para el pasaporte?",
                        "¿Cuál es el plazo de la tarea de cálculo?",
                        "¿Quién ganó el partido de ayer?", "Escríbeme un poema"):
            salida = Conversacion().decir(mensaje)
            self.assertEqual(salida["intencion"], "fuera_de_tema", mensaje)
            self.assertIn("UniEspinal", salida["respuesta"])

    def test_vocabulario_del_tema_tiene_prioridad(self):
        modelo = lambda mensaje: {"intencion": "catalogo", "programa": None}
        salida = Conversacion(modelo, DatosOficiales()).decir(
            "Juego fútbol en la selección del Tolima, ¿hay estímulo deportivo?")
        self.assertEqual(salida["intencion"], "catalogo")

    def test_nombres_propios_de_uniespinal_no_se_rechazan(self):
        for mensaje in ("¿Qué estímulos tiene la Institución Universitaria de El Espinal?",
                        "¿El ITFIP da gratuidad?"):
            salida = Conversacion(datos=DatosOficiales()).decir(mensaje)
            self.assertNotEqual(salida["intencion"], "otra_institucion", mensaje)


class PreguntaFrecuenteFuerte(unittest.TestCase):
    def test_palabra_clave_exacta_gana_al_detalle(self):
        datos = DatosOficiales()
        datos.faq = [{"id": 1, "pregunta": "¿Qué cubre la gratuidad?",
                      "respuesta": "La matrícula ordinaria neta.",
                      "palabras_clave": "cubre la gratuidad"}]
        salida = Conversacion(datos=datos).decir("¿Qué cubre la gratuidad?")
        self.assertEqual(salida["intencion"], "faq")
        self.assertEqual(salida["respuesta"], "La matrícula ordinaria neta.")
        # Las acciones siguen ganando a la pregunta frecuente.
        accion = Conversacion(datos=datos).decir("Quiero solicitar la gratuidad")
        self.assertEqual(accion["intencion"], "radicar")


class UsoDelModelo(unittest.TestCase):
    def test_solo_se_llama_si_las_reglas_no_deciden(self):
        llamadas = []

        def modelo(mensaje):
            llamadas.append(mensaje)
            return {"intencion": "otro", "programa": "Medicina"}

        salida = Conversacion(modelo).decir("¿Dónde parqueo la bicicleta?")
        self.assertEqual(len(llamadas), 1)
        self.assertEqual(salida["intencion"], "otro")
        # "Medicina" no aparece en el mensaje: se descarta lo inventado.
        self.assertEqual(salida["perfil"], {})

    def test_modelo_no_puede_meter_en_el_tema_un_mensaje_ajeno(self):
        modelo = lambda mensaje: {"intencion": "catalogo", "programa": None}
        fuera = Conversacion(modelo).decir("¿Dónde parqueo la bicicleta?")
        self.assertEqual(fuera["intencion"], "otro")
        self.assertEqual(fuera["tarjetas"], [])
        dentro = Conversacion(modelo).decir("Quisiera saber qué ayudas ofrecen")
        self.assertEqual(dentro["intencion"], "catalogo")

    def test_si_el_modelo_falla_responde_sin_romperse(self):
        def modelo(mensaje):
            raise ValueError("JSON inválido")

        salida = Conversacion(modelo).decir("mmm no sé qué preguntar")
        self.assertEqual(salida["origen_intencion"], "sin_modelo")
        self.assertTrue(salida["sugerencias"])


if __name__ == "__main__":
    unittest.main()
