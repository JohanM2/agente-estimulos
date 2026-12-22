"""Trámites de varios pasos dentro del chat: radicar y consultar solicitudes.

Mientras un flujo está activo, cada mensaje es la respuesta a lo que el agente
acaba de pedir. Los datos personales NUNCA se envían al modelo.
"""
import re

import agente as A

MAX_FALLOS = 5
_CANCELAR = r"^(cancelar|cancela|cancelo|salir|olvidalo|ya no|no quiero)\b"
_SI = r"^(si|sii+|claro|confirmo|confirmar|correcto|de acuerdo|dale|listo|ok)\b"
_NO = r"^(no|nop|negativo|incorrecto)\b"
_RADICADO = r"\best-\d{4}-[a-z0-9]{6}\b"
_SIN_RADICADO = r"no (lo )?(tengo|se|recuerdo|encuentro)|perdi|olvide|se me (perdio|olvido)"
_NOMBRE = r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ' ]{5,120}"
_CORREO = r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}"

ESTADOS = {"radicada": "Radicada", "en_revision": "En revisión",
           "aprobada": "Aprobada", "rechazada": "No aprobada",
           "finalizada": "Finalizada"}
_TONOS = {"aprobada": "ok", "finalizada": "ok", "rechazada": "no"}

AVISO_DATOS = ("Tus datos se guardan únicamente para tramitar esta solicitud "
               "ante Bienestar Universitario.")
_SALIR = " (Escribe «cancelar» para salir.)"


def _fecha(valor):
    """Acepta date o datetime."""
    return valor.date() if hasattr(valor, "date") else valor


def _cedula_en(texto):
    """Número de documento (6 a 11 dígitos), con o sin puntos."""
    compacto = re.sub(r"(?<=\d)[.\s](?=\d{3}(\D|$))", "", texto)
    hallazgo = re.search(r"(?<!\d)(\d{6,11})(?!\d)", compacto)
    return hallazgo.group(1) if hallazgo else None


# Radicar una solicitud
def iniciar_radicacion(sesion, catalogo, estimulo, datos, hoy):
    if estimulo is None:
        abiertos = [e for e in catalogo
                    if A.convocatoria_vigente(e, hoy)[1] in A.RADICABLE]
        if not abiertos:
            return A._respuesta("En este momento no hay convocatorias abiertas.",
                                sugerencias=["¿Qué estímulos hay?"])
        return A._respuesta(
            "¿Cuál estímulo quieres solicitar? Escribe «Quiero solicitar» y su "
            "nombre. Estos reciben solicitudes ahora:\n"
            + "\n".join(f"• {e['nombre']}" for e in abiertos),
            sugerencias=[f"Quiero solicitar {e['nombre']}" for e in abiertos[:4]])

    convocatoria, estado = A.convocatoria_vigente(estimulo, hoy)
    if estado not in A.RADICABLE:
        return A._respuesta(
            f"No puedo radicar «{estimulo['nombre']}» ahora. "
            + A.texto_convocatoria(estimulo, hoy),
            sugerencias=["¿A cuáles puedo aplicar?"])

    sesion["flujo"] = {"tipo": "radicar", "paso": "perfil",
                       "estimulo_id": estimulo["id"],
                       "convocatoria_id": convocatoria["id"],
                       "preguntados": set()}
    return _paso_perfil(sesion, estimulo, hoy)


def _paso_perfil(sesion, estimulo, hoy):
    perfil = sesion["perfil"]
    flujo = sesion["flujo"]
    # Cada dato se pide una sola vez; si no lo da, Bienestar lo verificará.
    faltan = [c for c in A.CAMPOS if c in A.necesarios_para([estimulo])
              and c not in perfil and c not in flujo["preguntados"]]
    if faltan:
        sesion["pendientes"] = faltan
        flujo["preguntados"].update(faltan)
        return A._respuesta(A.pedir_datos(
            faltan, f"Para radicar «{estimulo['nombre']}» necesito saber")
            + _SALIR)

    sesion["pendientes"] = []
    estado, tarjeta = A.tarjeta_evaluacion(estimulo, perfil, hoy)
    if estado == "no_cumple":
        sesion["flujo"] = None
        return A._respuesta(
            f"Con lo que declaraste no cumples los requisitos de "
            f"«{estimulo['nombre']}», así que no radiqué la solicitud. Si algún "
            "dato está mal, corrígelo y vuelve a intentarlo.",
            [tarjeta], ["¿A cuáles puedo aplicar?"], orientacion=True)

    sesion["flujo"]["paso"] = "cedula"
    if estado == "cumple":
        intro = (f"Con lo que declaraste ({A._perfil_en_texto(perfil)}) "
                 f"cumples los requisitos de «{estimulo['nombre']}». "
                 "Bienestar lo validará con tus documentos.")
    elif estado == "consultar":
        intro = (f"Los criterios de «{estimulo['nombre']}» los define el "
                 "Acuerdo vigente del Consejo Directivo; Bienestar los "
                 "revisará con tus documentos.")
    else:
        intro = ("Me faltó algún dato para confirmar los requisitos; Bienestar "
                 "los revisará con tus documentos.")
    return A._respuesta(
        f"{intro}\n\nPara radicar necesito tres datos. {AVISO_DATOS}\n\n"
        "¿Cuál es tu número de cédula o tarjeta de identidad?" + _SALIR)


def _continuar_radicacion(sesion, mensaje, texto, catalogo, datos, hoy):
    flujo = sesion["flujo"]
    estimulo = next((e for e in catalogo if e["id"] == flujo["estimulo_id"]), None)
    if estimulo is None:
        sesion["flujo"] = None
        return A._respuesta("Ese estímulo ya no está disponible.")
    paso = flujo["paso"]

    if paso == "perfil":
        return _paso_perfil(sesion, estimulo, hoy)

    if paso == "cedula":
        cedula = _cedula_en(texto)
        if not cedula:
            return A._respuesta("No reconocí el número. Escríbelo solo con "
                                "dígitos, por ejemplo 1234567890." + _SALIR)
        if datos.existe_solicitud(cedula, flujo["convocatoria_id"]):
            sesion["flujo"] = None
            return A._respuesta(
                "Ya hay una solicitud con ese documento para esta "
                "convocatoria. Puedes consultarla con tu número de radicado.",
                sugerencias=["¿Cómo va mi solicitud?"])
        flujo["cedula"] = cedula
        flujo["paso"] = "nombre"
        return A._respuesta("¿Cuál es tu nombre completo?")

    if paso == "nombre":
        nombre = " ".join(mensaje.split())
        if not re.fullmatch(_NOMBRE, nombre) or len(nombre.split()) < 2:
            return A._respuesta("Escribe tu nombre y apellido, solo con "
                                "letras." + _SALIR)
        flujo["nombre"] = nombre
        flujo["paso"] = "correo"
        return A._respuesta("¿A qué correo te deben escribir? "
                            "(preferiblemente el institucional)")

    if paso == "correo":
        correo = mensaje.strip().lower()
        if not re.fullmatch(_CORREO, correo) or len(correo) > 160:
            return A._respuesta("Ese correo no parece válido. Ejemplo: "
                                "nombre@correo.edu.co." + _SALIR)
        flujo["correo"] = correo
        flujo["paso"] = "confirmar"
        return A._respuesta(
            "Revisa antes de radicar:\n"
            f"• Estímulo: {estimulo['nombre']}\n"
            f"• Documento: {flujo['cedula']}\n"
            f"• Nombre: {flujo['nombre']}\n"
            f"• Correo: {flujo['correo']}\n"
            f"• Datos declarados: {A._perfil_en_texto(sesion['perfil'])}\n\n"
            "¿Confirmas que radique la solicitud?",
            sugerencias=["Sí, radicar", "Cancelar"])

    # paso == "confirmar"
    if re.match(_NO, texto):
        sesion["flujo"] = None
        return A._respuesta("No radiqué nada y no guardé tus datos.",
                            sugerencias=["¿Qué estímulos hay?"])
    if not re.match(_SI, texto):
        return A._respuesta("Responde «sí» para radicar o «cancelar» para salir.",
                            sugerencias=["Sí, radicar", "Cancelar"])

    perfil = sesion["perfil"]
    radicado = datos.crear_solicitud({
        "cedula": flujo["cedula"], "nombre": flujo["nombre"],
        "correo": flujo["correo"], "estimulo_id": flujo["estimulo_id"],
        "convocatoria_id": flujo["convocatoria_id"],
        "semestre": perfil.get("semestre"), "promedio": perfil.get("promedio"),
        "estrato": perfil.get("estrato"), "programa": perfil.get("programa"),
        "titulo_profesional": perfil.get("titulo"),
        "condiciones": (",".join(sorted(perfil["condiciones"]))
                        if perfil.get("condiciones") is not None else None),
    }, hoy.year)
    sesion["flujo"] = None
    if radicado is None:
        return A._respuesta(
            "Ya hay una solicitud con ese documento para esta convocatoria.",
            sugerencias=["¿Cómo va mi solicitud?"])

    convocatoria, _ = A.convocatoria_vigente(estimulo, hoy)
    lineas = [f"Número de radicado: {radicado}"]
    lineas += [f"☐ {A.nombre_documento(d)}" for d in estimulo["documentos"]]
    plazo = (f"antes del {A.fecha_larga(convocatoria['fecha_cierre'])}"
             if convocatoria.get("fecha_cierre")
             else "dentro de las fechas que fije Bienestar")
    lineas.append(f"Entrega estos documentos a Bienestar {plazo}. Mira "
                  "«¿Cómo solicito un estímulo?» para el paso a paso.")
    return A._respuesta(
        f"Listo. Tu solicitud quedó radicada con el número {radicado}.\n"
        "Guárdalo: lo necesitas junto con tu documento para consultar el estado.",
        [A._tarjeta(estimulo, lineas, "Radicada", "duda")],
        ["¿Cómo va mi solicitud?", "¿Cómo solicito un estímulo?"])


# Límite de intentos (por conversación y por visitante)
def _demasiados(sesion):
    return (sesion["fallos_estado"] >= MAX_FALLOS
            or A.cliente_bloqueado(sesion.get("cliente")))


def _fallo(sesion):
    sesion["fallos_estado"] += 1
    A.registrar_fallo(sesion.get("cliente"))


def _bloqueado():
    return A._respuesta(
        "Hubo demasiados intentos fallidos. Por seguridad no puedo seguir "
        "consultando; acércate a Bienestar Universitario con tu documento.")


# Consultar una solicitud o un caso (documento + código)
_CODIGO = r"\b(?:est|cas)-\d{4}-[a-z0-9]{6}\b"


def iniciar_estado(sesion, texto, catalogo, datos, hoy):
    if _demasiados(sesion):
        return _bloqueado()
    # Si ya recuperó su radicado en esta conversación, no se le vuelve a
    # pedir el documento.
    sesion["flujo"] = {"tipo": "estado", "radicado": None,
                       "cedula": sesion.get("cedula_verificada")}
    return _paso_estado(sesion, texto, catalogo, datos, hoy, primera=True)


def _paso_estado(sesion, texto, catalogo, datos, hoy, primera=False):
    flujo = sesion["flujo"]
    hallazgo = re.search(_CODIGO, texto)
    encontro = False
    if hallazgo:
        flujo["radicado"] = hallazgo.group().upper()
        texto = texto.replace(hallazgo.group(), " ")
        encontro = True
    cedula = _cedula_en(texto)
    if cedula:
        flujo["cedula"] = cedula
        encontro = True

    if not hallazgo and re.search(_SIN_RADICADO, texto):
        return iniciar_recuperacion(sesion, "", "", datos, flujo["cedula"])
    if not encontro and not primera:
        sesion["flujo"] = None
        return None                     # cambió de tema: se atiende normal

    olvido = ["No me acuerdo del radicado"]
    if not flujo["cedula"] and not flujo["radicado"]:
        return A._respuesta(
            "Para mostrarte tu solicitud necesito dos datos: tu número de "
            "documento y tu número de radicado (ejemplo: EST-2026-AB12CD).",
            sugerencias=olvido)
    if not flujo["radicado"]:
        return A._respuesta("Ahora dime tu número de radicado "
                            "(ejemplo: EST-2026-AB12CD).", sugerencias=olvido)
    if not flujo["cedula"]:
        return A._respuesta("Ahora dime tu número de documento.")

    es_caso = flujo["radicado"].startswith("CAS")
    buscar = datos.buscar_caso if es_caso else datos.buscar_solicitud
    encontrado = buscar(flujo["cedula"], flujo["radicado"])
    if encontrado is None:
        _fallo(sesion)
        if _demasiados(sesion):
            sesion["flujo"] = None
            return _bloqueado()
        flujo["cedula"] = flujo["radicado"] = None
        return A._respuesta(
            "No encontré nada con ese documento y ese código. Revisa los dos "
            "datos y escríbelos de nuevo.", sugerencias=olvido)

    sesion["flujo"] = None
    if es_caso:
        estado = "Resuelto" if encontrado["estado"] == "resuelto" else "Abierto"
        return A._respuesta(
            f"Tu caso {encontrado['codigo']} está: {estado.lower()}.",
            [tarjeta_caso(encontrado)])

    estimulo = next((e for e in catalogo
                     if e["id"] == encontrado["estimulo_id"]), None)
    estado = ESTADOS.get(encontrado["estado"], encontrado["estado"])
    tarjetas = [tarjeta_solicitud(encontrado, hoy, estimulo)]
    otras = _otras_convocatorias(encontrado, catalogo, datos, hoy)
    sugerencias = [f"Quiero solicitar {e['nombre']}" for e in otras[:2]]
    if otras:
        tarjetas.append({
            "titulo": "Otras convocatorias abiertas para ti",
            "lineas": [f"{e['nombre']}: {A.texto_convocatoria(e, hoy)}"
                       for e in otras],
            "etiqueta": "Cumples", "tono": "ok",
            "fuente": "Calculado con los datos que declaraste al radicar",
            "verificado": all(e["verificado"] for e in otras)})
    return A._respuesta(
        f"Tu solicitud {encontrado['radicado']} está en estado: {estado}.",
        tarjetas, sugerencias + ["¿Cómo solicito un estímulo?"])


def _otras_convocatorias(solicitud, catalogo, datos, hoy):
    """Estímulos con convocatoria abierta que la persona cumple y no ha pedido."""
    perfil = {}
    for campo in ("semestre", "promedio", "estrato"):
        if solicitud.get(campo) is not None:
            perfil[campo] = float(solicitud[campo])
    if solicitud.get("programa"):
        perfil["programa"] = solicitud["programa"]
    if solicitud.get("titulo_profesional") is not None:
        perfil["titulo"] = bool(solicitud["titulo_profesional"])
    if solicitud.get("condiciones") is not None:
        perfil["condiciones"] = {c for c in solicitud["condiciones"].split(",") if c}
    ya_pedidas = datos.convocatorias_solicitadas(solicitud["cedula"])
    otras = []
    for estimulo in catalogo:
        convocatoria, estado = A.convocatoria_vigente(estimulo, hoy)
        if (estado in A.RADICABLE and convocatoria["id"] not in ya_pedidas
                and A.evaluar_estimulo(estimulo, perfil)[0] == "cumple"):
            otras.append(estimulo)
    return otras


def tarjeta_solicitud(solicitud, hoy, estimulo=None):
    """Estado, documentos, avisos e historial. Sin datos personales."""
    estado = solicitud["estado"]
    lineas = [f"Radicada el {A.fecha_larga(_fecha(solicitud['creada']))}. "
              f"Último cambio: {A.fecha_larga(_fecha(solicitud['actualizada']))}."]

    faltantes = [d for d in solicitud["documentos"]
                 if d["obligatorio"] and not d["recibido"]]
    abierta = estado in ("radicada", "en_revision")
    cierre = solicitud.get("fecha_cierre")
    dias = (cierre - hoy).days if cierre else None
    if abierta and faltantes and dias is None:
        lineas.append(f"⚠ Te falta(n) {len(faltantes)} documento(s). Las "
                      "fechas de la convocatoria están por confirmar.")
    elif abierta and faltantes and dias >= 0:
        plazo = "hoy" if dias == 0 else (
            "mañana" if dias == 1 else f"en {dias} días")
        lineas.append(
            f"⚠ Te falta(n) {len(faltantes)} documento(s) y la convocatoria "
            f"cierra {plazo} ({A.fecha_larga(solicitud['fecha_cierre'])}).")
    elif abierta and faltantes:
        lineas.append("⚠ La convocatoria ya cerró y hay documentos sin "
                      "recibir. Comunícate con Bienestar.")
    if abierta and solicitud.get("fecha_resultados"):
        lineas.append("Resultados previstos: "
                      f"{A.fecha_larga(solicitud['fecha_resultados'])}.")
    if estado == "aprobada":
        lineas.append("Siguiente paso: firmar el acta de aceptación en la "
                      "oficina de Bienestar con tu documento original.")
    if (estado in ("aprobada", "finalizada") and estimulo
            and estimulo.get("condiciones_renovacion")):
        lineas.append("Para renovarlo: " + estimulo["condiciones_renovacion"])

    for documento in solicitud["documentos"]:
        marca = "✔ Recibido" if documento["recibido"] else "✘ Pendiente"
        lineas.append(f"{marca}: {A.nombre_documento(documento)}")

    for paso in solicitud["seguimientos"]:
        fecha = _fecha(paso["fecha"])
        nota = f": {paso['nota']}" if paso.get("nota") else ""
        lineas.append(f"{fecha.day} {A.MESES[fecha.month - 1][:3]} · "
                      f"{ESTADOS.get(paso['estado'], paso['estado'])}{nota}")

    return {"titulo": solicitud["estimulo"], "lineas": lineas,
            "etiqueta": ESTADOS.get(estado, estado),
            "tono": _TONOS.get(estado, "duda"),
            "fuente": solicitud["fuente"], "verificado": solicitud["verificado"]}


def tarjeta_caso(caso):
    resuelto = caso["estado"] == "resuelto"
    lineas = [f"Registrado el {A.fecha_larga(_fecha(caso['creado']))}."]
    if caso.get("respuesta"):
        lineas.append("Respuesta de Bienestar: " + caso["respuesta"])
    else:
        lineas.append("Bienestar aún no ha respondido.")
    return {"titulo": f"Caso {caso['codigo']}", "lineas": lineas,
            "etiqueta": "Resuelto" if resuelto else "Abierto",
            "tono": "ok" if resuelto else "duda",
            "fuente": "Registro de casos de Bienestar", "verificado": True}


# Recuperar el radicado (documento + correo registrado)
def iniciar_recuperacion(sesion, mensaje, texto, datos, cedula=None):
    if _demasiados(sesion):
        sesion["flujo"] = None
        return _bloqueado()
    sesion["flujo"] = {"tipo": "recuperar", "cedula": cedula, "correo": None}
    return _paso_recuperar(sesion, texto, datos, primera=True)


def _paso_recuperar(sesion, texto, datos, primera=False):
    flujo = sesion["flujo"]
    encontro = False
    correo = re.search(_CORREO, texto)
    if correo:
        flujo["correo"] = correo.group()
        texto = texto.replace(correo.group(), " ")
        encontro = True
    cedula = _cedula_en(texto)
    if cedula:
        flujo["cedula"] = cedula
        encontro = True
    if not encontro and not primera:
        sesion["flujo"] = None
        return None

    if not flujo["cedula"] and not flujo["correo"]:
        return A._respuesta(
            "Puedo mostrarte tus radicados. Para confirmar que eres tú, dime "
            "tu número de documento y el correo que diste al radicar." + _SALIR)
    if not flujo["correo"]:
        return A._respuesta("Ahora dime el correo que diste al radicar.")
    if not flujo["cedula"]:
        return A._respuesta("Ahora dime tu número de documento.")

    filas = datos.radicados_por(flujo["cedula"], flujo["correo"])
    if not filas:
        _fallo(sesion)
        if _demasiados(sesion):
            sesion["flujo"] = None
            return _bloqueado()
        flujo["cedula"] = flujo["correo"] = None
        return A._respuesta(
            "No encontré solicitudes con ese documento y ese correo. Revisa "
            "los dos datos y escríbelos de nuevo, o pide ayuda en Bienestar.")

    sesion["flujo"] = None
    sesion["cedula_verificada"] = flujo["cedula"]
    lineas = [f"{f['radicado']} · {f['estimulo']} · "
              f"{ESTADOS.get(f['estado'], f['estado'])}" for f in filas]
    return A._respuesta(
        "Estos son tus radicados. Toca uno para ver cómo va:",
        [{"titulo": "Tus radicados", "lineas": lineas, "etiqueta": None,
          "tono": None, "fuente": "Registro de solicitudes de Bienestar",
          "verificado": True}],
        [f"¿Cómo va mi solicitud {f['radicado']}?" for f in filas[:3]])


# Registrar un caso para Bienestar
def iniciar_caso(sesion):
    sesion["flujo"] = {"tipo": "caso", "paso": "descripcion"}
    return A._respuesta(
        "Cuéntame en un solo mensaje qué pasó. Incluye el estímulo y, si lo "
        "tienes, tu radicado. Lo que escribas lo leerá el personal de "
        "Bienestar." + _SALIR)


def _continuar_caso(sesion, mensaje, texto, datos, hoy):
    flujo = sesion["flujo"]
    paso = flujo["paso"]

    if paso == "descripcion":
        descripcion = " ".join(mensaje.split())
        if len(descripcion) < 15:
            return A._respuesta("Dame un poco más de detalle para que "
                                "Bienestar pueda ayudarte." + _SALIR)
        flujo["descripcion"] = descripcion
        flujo["paso"] = "cedula"
        return A._respuesta("¿Cuál es tu número de documento? " + AVISO_DATOS)

    if paso == "cedula":
        cedula = _cedula_en(texto)
        if not cedula:
            return A._respuesta("No reconocí el número. Escríbelo solo con "
                                "dígitos." + _SALIR)
        flujo["cedula"] = cedula
        flujo["paso"] = "correo"
        return A._respuesta("¿A qué correo te deben responder?")

    if paso == "correo":
        correo = mensaje.strip().lower()
        if not re.fullmatch(_CORREO, correo) or len(correo) > 160:
            return A._respuesta("Ese correo no parece válido. Ejemplo: "
                                "nombre@correo.edu.co." + _SALIR)
        flujo["correo"] = correo
        flujo["paso"] = "confirmar"
        return A._respuesta(
            "Voy a registrar este caso:\n"
            f"• {flujo['descripcion']}\n"
            f"• Documento: {flujo['cedula']}\n"
            f"• Correo: {flujo['correo']}\n\n¿Lo registro?",
            sugerencias=["Sí, registrar", "Cancelar"])

    if re.match(_NO, texto):
        sesion["flujo"] = None
        return A._respuesta("No registré nada y no guardé tus datos.")
    if not re.match(_SI, texto):
        return A._respuesta("Responde «sí» para registrar o «cancelar» para salir.",
                            sugerencias=["Sí, registrar", "Cancelar"])
    codigo = datos.crear_caso({"cedula": flujo["cedula"],
                               "correo": flujo["correo"],
                               "descripcion": flujo["descripcion"]}, hoy.year)
    sesion["flujo"] = None
    sesion["cedula_verificada"] = flujo["cedula"]
    return A._respuesta(
        f"Tu caso quedó registrado con el código {codigo}.\n"
        "Bienestar lo revisará. Puedes ver la respuesta aquí mismo con tu "
        "documento y ese código.",
        sugerencias=[f"¿Cómo va mi caso {codigo}?"])


def continuar(sesion, mensaje, texto, catalogo, datos, hoy):
    """Atiende el mensaje dentro del flujo activo. Devuelve None si el
    mensaje no pertenece al flujo y debe tratarse como una consulta normal."""
    tipo = sesion["flujo"]["tipo"]
    if re.match(_CANCELAR, texto):
        sesion["flujo"] = None
        sesion["pendientes"] = []
        mensaje_salida = ("Cancelado. No guardé nada."
                          if tipo in ("radicar", "caso") else "Cancelado.")
        return A._respuesta(mensaje_salida, sugerencias=["¿Qué estímulos hay?"])
    if tipo == "radicar":
        return _continuar_radicacion(sesion, mensaje, texto, catalogo, datos, hoy)
    if tipo == "caso":
        return _continuar_caso(sesion, mensaje, texto, datos, hoy)
    if tipo == "recuperar":
        return _paso_recuperar(sesion, texto, datos)
    return _paso_estado(sesion, texto, catalogo, datos, hoy)
