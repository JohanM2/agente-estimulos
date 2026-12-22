import csv
import hmac
import io
import os
import re
import secrets
import time
from functools import wraps

import mysql.connector
from dotenv import load_dotenv
from flask import (Flask, Response, abort, jsonify, redirect, render_template,
                   request, session, url_for)

load_dotenv()

import agente  # noqa: E402  (lee OLLAMA_MODEL después de cargar .env)
import datos  # noqa: E402
import flujos  # noqa: E402


def _activo(nombre):
    return os.getenv(nombre, "").strip().lower() in ("1", "true", "si", "sí")


app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or None

# Solo con TRUST_PROXY=1, cuando la aplicación está detrás de un proxy.
DETRAS_DE_PROXY = _activo("TRUST_PROXY")
if DETRAS_DE_PROXY:
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

PANEL_CLAVE = os.getenv("PANEL_CLAVE", "")
PANEL_PUBLICO = _activo("PANEL_PUBLICO")
app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SECURE=PANEL_PUBLICO,
                  MAX_CONTENT_LENGTH=64 * 1024)

_SESION_VALIDA = re.compile(r"^[A-Za-z0-9-]{8,64}$")


# Chat del estudiante
_MENSAJES_POR_MINUTO = 30
_actividad = {}


def _excede_limite(cliente):
    ahora = time.time()
    if len(_actividad) > 5000:
        _actividad.clear()
    recientes = [t for t in _actividad.get(cliente, ()) if ahora - t < 60]
    recientes.append(ahora)
    _actividad[cliente] = recientes
    return len(recientes) > _MENSAJES_POR_MINUTO


@app.after_request
def cabeceras(respuesta):
    respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
    respuesta.headers.setdefault("X-Frame-Options", "DENY")
    respuesta.headers.setdefault("Referrer-Policy", "no-referrer")
    if request.path.startswith(("/panel", "/api")):
        respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


@app.get("/")
def inicio():
    return render_template("index.html")


@app.post("/api/chat")
def chat():
    cliente = request.remote_addr or "desconocido"
    if _excede_limite(cliente):
        return jsonify(error="Vas muy rápido. Espera un momento e intenta "
                             "de nuevo."), 429
    cuerpo = request.get_json(silent=True)
    if not isinstance(cuerpo, dict):
        return jsonify(error="Envíe un JSON con 'sesion' y 'mensaje'."), 400
    sesion, mensaje = cuerpo.get("sesion"), cuerpo.get("mensaje")
    if not isinstance(sesion, str) or not _SESION_VALIDA.match(sesion):
        return jsonify(error="Identificador de sesión no válido."), 400
    if not isinstance(mensaje, str) or not (1 <= len(mensaje.strip()) <= 500):
        return jsonify(error="Escriba entre 1 y 500 caracteres."), 400

    try:
        salida = agente.responder(sesion, mensaje.strip(), datos, cliente=cliente)
    except (mysql.connector.Error, KeyError) as error:
        # KeyError: falta una variable de conexión en .env
        print(f"ERROR DE BASE DE DATOS: {type(error).__name__}")
        return jsonify(error="No fue posible consultar la base de datos."), 503

    return jsonify(salida)


@app.post("/api/reiniciar")
def reiniciar():
    cuerpo = request.get_json(silent=True) or {}
    sesion = cuerpo.get("sesion") if isinstance(cuerpo, dict) else None
    if isinstance(sesion, str):
        agente.SESIONES.pop(sesion, None)
    return jsonify(ok=True)


# Panel de Bienestar
_fallos_panel = []


def _panel_disponible():
    """Devuelve una respuesta de error si el panel no debe atender, o None."""
    if not PANEL_PUBLICO and request.headers.get("X-Forwarded-For"):
        abort(404)
    if not (app.secret_key and PANEL_CLAVE):
        return ("El panel está desactivado: defina SECRET_KEY y PANEL_CLAVE "
                "en .env.", 503)
    return None


def panel_requerido(vista):
    @wraps(vista)
    def envoltura(*args, **kwargs):
        error = _panel_disponible()
        if error:
            return error
        if not session.get("panel"):
            return redirect(url_for("panel_entrar"))
        if request.method == "POST" and not hmac.compare_digest(
                request.form.get("csrf", ""), session.get("csrf", "")):
            abort(400)
        return vista(*args, **kwargs)
    return envoltura


@app.context_processor
def para_plantillas():
    return {"estados": flujos.ESTADOS}


@app.route("/panel/entrar", methods=["GET", "POST"])
def panel_entrar():
    error = _panel_disponible()
    if error:
        return error
    mensaje = None
    if request.method == "POST":
        ahora = time.time()
        _fallos_panel[:] = [t for t in _fallos_panel if ahora - t < 600]
        if len(_fallos_panel) >= 5:
            mensaje = "Demasiados intentos. Espere 10 minutos."
        elif hmac.compare_digest(request.form.get("clave", "").encode(),
                                 PANEL_CLAVE.encode()):
            session.clear()
            session["panel"] = True
            session["csrf"] = secrets.token_urlsafe(24)
            return redirect(url_for("panel"))
        else:
            _fallos_panel.append(ahora)
            mensaje = "Clave incorrecta."
    return render_template("panel_entrar.html", error=mensaje)


@app.post("/panel/salir")
@panel_requerido
def panel_salir():
    session.clear()
    return redirect(url_for("panel_entrar"))


# Solicitudes
@app.get("/panel")
@panel_requerido
def panel():
    estado = request.args.get("estado")
    estado = estado if estado in datos.ESTADOS else None
    return render_template("panel_lista.html", seccion="solicitudes",
                           estado=estado,
                           solicitudes=datos.listar_solicitudes(estado))


@app.get("/panel/solicitud/<int:identificador>")
@panel_requerido
def panel_solicitud(identificador):
    solicitud = datos.obtener_solicitud(identificador)
    if solicitud is None:
        abort(404)
    return render_template("panel_detalle.html", seccion="solicitudes",
                           s=solicitud)


@app.post("/panel/solicitud/<int:identificador>/estado")
@panel_requerido
def panel_estado(identificador):
    estado = request.form.get("estado", "")
    nota = request.form.get("nota", "").strip()[:1000]
    if estado not in datos.ESTADOS or datos.obtener_solicitud(identificador) is None:
        abort(400)
    datos.cambiar_estado(identificador, estado, nota)
    return redirect(url_for("panel_solicitud", identificador=identificador))


@app.post("/panel/documento/<int:documento_id>")
@panel_requerido
def panel_documento(documento_id):
    solicitud_id = datos.marcar_documento(
        documento_id, request.form.get("recibido") == "1")
    if solicitud_id is None:
        abort(404)
    return redirect(url_for("panel_solicitud", identificador=solicitud_id))


@app.get("/panel/exportar.csv")
@panel_requerido
def panel_exportar():
    filas = datos.exportar_solicitudes()
    salida = io.StringIO()
    if filas:
        escritor = csv.DictWriter(salida, fieldnames=list(filas[0]), delimiter=";")
        escritor.writeheader()
        escritor.writerows(filas)
    # utf-8-sig y punto y coma: así Excel en español lo abre bien.
    return Response(
        salida.getvalue().encode("utf-8-sig"), mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=solicitudes.csv"})


# Casos
@app.get("/panel/casos")
@panel_requerido
def panel_casos():
    return render_template("panel_casos.html", seccion="casos",
                           casos=datos.listar_casos())


@app.post("/panel/caso/<int:identificador>")
@panel_requerido
def panel_caso(identificador):
    estado = request.form.get("estado", "")
    if estado not in ("abierto", "resuelto") or datos.obtener_caso(identificador) is None:
        abort(400)
    datos.responder_caso(identificador,
                         request.form.get("respuesta", "").strip()[:2000], estado)
    return redirect(url_for("panel_casos") + f"#caso-{identificador}")


# Preguntas frecuentes y sin respuesta
@app.get("/panel/preguntas")
@panel_requerido
def panel_preguntas():
    return render_template("panel_preguntas.html", seccion="preguntas",
                           preguntas=datos.listar_faq(),
                           pendientes=datos.listar_sin_respuesta(),
                           sugerida=request.args.get("pregunta", "")[:255])


@app.post("/panel/preguntas")
@panel_requerido
def panel_guardar_pregunta():
    pregunta = request.form.get("pregunta", "").strip()[:255]
    respuesta = request.form.get("respuesta", "").strip()[:4000]
    if not pregunta or not respuesta:
        abort(400)
    identificador = request.form.get("id", type=int)
    datos.guardar_faq(identificador, pregunta, respuesta,
                      request.form.get("palabras_clave", "").strip()[:255],
                      request.form.get("activa") == "1")
    return redirect(url_for("panel_preguntas"))


@app.post("/panel/sin-respuesta/<int:identificador>")
@panel_requerido
def panel_sin_respuesta(identificador):
    datos.atender_sin_respuesta(identificador)
    return redirect(url_for("panel_preguntas") + "#pendientes")


# Convocatorias
def _fecha_form(nombre):
    valor = request.form.get(nombre, "").strip()
    if not valor:
        return None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", valor):
        abort(400)
    return valor


@app.get("/panel/convocatorias")
@panel_requerido
def panel_convocatorias():
    return render_template("panel_convocatorias.html", seccion="convocatorias",
                           convocatorias=datos.listar_convocatorias(),
                           estimulos=datos.listar_estimulos_activos())


@app.post("/panel/convocatorias")
@panel_requerido
def panel_guardar_convocatoria():
    periodo = request.form.get("periodo", "").strip()[:40]
    if not periodo:
        abort(400)
    apertura, cierre = _fecha_form("fecha_apertura"), _fecha_form("fecha_cierre")
    resultados = _fecha_form("fecha_resultados")
    if apertura and cierre and apertura > cierre:
        abort(400)
    datos.guardar_convocatoria(request.form.get("id", type=int),
                               request.form.get("estimulo_id", type=int),
                               periodo, apertura, cierre, resultados)
    return redirect(url_for("panel_convocatorias"))


# Reportes
@app.get("/panel/reportes")
@panel_requerido
def panel_reportes():
    return render_template("panel_reportes.html", seccion="reportes",
                           r=datos.reportes())


if __name__ == "__main__":
    puerto = int(os.getenv("PORT", "5000"))
    try:
        from waitress import serve
    except ImportError:
        app.run(host="127.0.0.1", port=puerto, debug=False)
    else:
        print(f"Asistente de estímulos en http://127.0.0.1:{puerto}  "
              f"(panel: /panel){'  [detrás de proxy]' if DETRAS_DE_PROXY else ''}")
        serve(app, host="127.0.0.1", port=puerto, threads=8)
