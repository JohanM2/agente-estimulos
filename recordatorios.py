"""Recordatorios por correo. Pensado para ejecutarse una vez al día.

  python recordatorios.py            -> solo muestra qué enviaría
  python recordatorios.py --enviar   -> envía y registra

Avisa en dos casos, una sola vez por solicitud:
  - cierre:    faltan documentos y la convocatoria cierra en 3 días o menos.
  - resultado: la solicitud quedó aprobada o no aprobada.

Para enviar hay que definir en .env: SMTP_HOST, SMTP_PORT, SMTP_USER,
SMTP_PASSWORD y SMTP_FROM.
"""
import os
import smtplib
import sys
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()

import datos  # noqa: E402
from agente import fecha_larga  # noqa: E402
from flujos import ESTADOS  # noqa: E402


def redactar(aviso):
    """Devuelve (asunto, cuerpo). No incluye el número de documento."""
    saludo = f"Hola, {aviso['nombre'].split()[0]}:"
    pie = ("\n\nPuedes consultar tu solicitud en el asistente de estímulos con "
           "tu documento y tu radicado.\n\nBienestar Universitario")
    if aviso["tipo"] == "cierre":
        asunto = f"Te faltan documentos para tu solicitud {aviso['radicado']}"
        cuerpo = (
            f"{saludo}\n\nLa convocatoria de «{aviso['estimulo']}» cierra el "
            f"{fecha_larga(aviso['fecha_cierre'])} y aún no hemos recibido:\n\n"
            + "\n".join(f"  - {d}" for d in aviso["faltantes"].split("; ")))
    else:
        estado = ESTADOS.get(aviso["estado"], aviso["estado"]).lower()
        asunto = f"Hay novedades en tu solicitud {aviso['radicado']}"
        cuerpo = (f"{saludo}\n\nTu solicitud de «{aviso['estimulo']}» ahora "
                  f"está en estado: {estado}.")
    return asunto, cuerpo + pie


def enviar(destinatario, asunto, cuerpo):
    mensaje = EmailMessage()
    mensaje["From"] = os.environ["SMTP_FROM"]
    mensaje["To"] = destinatario
    mensaje["Subject"] = asunto
    mensaje.set_content(cuerpo)
    with smtplib.SMTP(os.environ["SMTP_HOST"],
                      int(os.getenv("SMTP_PORT", "587")), timeout=20) as servidor:
        servidor.starttls()
        servidor.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        servidor.send_message(mensaje)


def principal(argumentos):
    de_verdad = "--enviar" in argumentos
    if de_verdad and not os.getenv("SMTP_HOST"):
        print("Falta configurar SMTP_HOST y demás variables SMTP_* en .env.")
        return 1
    avisos = datos.recordatorios_pendientes()
    if not avisos:
        print("No hay recordatorios pendientes.")
        return 0
    for aviso in avisos:
        asunto, cuerpo = redactar(aviso)
        if not de_verdad:
            print(f"--- [SIMULACIÓN] {aviso['tipo']} -> {aviso['correo']}\n"
                  f"Asunto: {asunto}\n{cuerpo}\n")
            continue
        try:
            enviar(aviso["correo"], asunto, cuerpo)
        except (smtplib.SMTPException, OSError) as error:
            print(f"No se pudo enviar {aviso['radicado']}: {error}")
            continue
        datos.registrar_recordatorio(aviso["solicitud_id"], aviso["tipo"], "correo")
        print(f"Enviado: {aviso['tipo']} de {aviso['radicado']}")
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
