"""Acceso a MySQL.

Dos usuarios: el de LECTURA (catálogo y trámite) y el de ESCRITURA, que solo
puede insertar y actualizar en las tablas de solicitudes. Ninguno puede borrar.
"""
import os
import secrets

import mysql.connector

ESTADOS = ("radicada", "en_revision", "aprobada", "rechazada", "finalizada")
_ALFABETO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"   # sin 0/O/1/I/L para dictarlo


def _conectar(escritura=False):
    if escritura:
        usuario = os.environ["MYSQL_USER_ESCRITURA"]
        clave = os.environ["MYSQL_PASSWORD_ESCRITURA"]
    else:
        usuario = os.getenv("MYSQL_USER", "agente_lectura")
        clave = os.environ["MYSQL_PASSWORD"]
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=usuario,
        password=clave,
        database=os.getenv("MYSQL_DATABASE", "agente_uniespinal"),
        connection_timeout=5,
    )


def _consultar(sql, parametros=()):
    conexion = _conectar()
    cursor = conexion.cursor(dictionary=True)
    try:
        cursor.execute(sql, parametros)
        return cursor.fetchall()
    finally:
        cursor.close()
        conexion.close()


def _escribir(operacion):
    """Ejecuta operacion(cursor) en una transacción con el usuario de escritura."""
    conexion = _conectar(escritura=True)
    cursor = conexion.cursor(dictionary=True)
    try:
        resultado = operacion(cursor)
        conexion.commit()
        return resultado
    except Exception:
        conexion.rollback()
        raise
    finally:
        cursor.close()
        conexion.close()


# Catálogo y trámite (solo lectura)
def cargar_catalogo():
    """Devuelve los estímulos con sus requisitos, documentos y convocatorias."""
    estimulos = _consultar(
        "SELECT id, nombre, tipo, beneficio, descripcion, palabras_clave, "
        "condiciones_renovacion, fuente, responsable_fuente, "
        "fecha_verificacion, verificado, origen_registro "
        "FROM estimulos WHERE activo ORDER BY orden, id"
    )
    por_id = {}
    for estimulo in estimulos:
        estimulo["verificado"] = bool(estimulo["verificado"])
        estimulo["requisitos"] = []
        estimulo["documentos"] = []
        estimulo["convocatorias"] = []
        por_id[estimulo["id"]] = estimulo

    hijos = (
        ("requisitos",
         "SELECT estimulo_id, campo, operador, valor, grupo FROM requisitos "
         "ORDER BY id"),
        ("documentos",
         "SELECT estimulo_id, nombre, obligatorio FROM documentos_requeridos "
         "ORDER BY obligatorio DESC, id"),
        ("convocatorias",
         "SELECT id, estimulo_id, periodo, fecha_apertura, fecha_cierre, "
         "fecha_resultados FROM convocatorias ORDER BY fecha_cierre"),
    )
    for clave, sql in hijos:
        for fila in _consultar(sql):
            padre = por_id.get(fila.pop("estimulo_id"))
            if padre is not None:
                padre[clave].append(fila)
    return estimulos


def obtener_procedimientos(categoria):
    """Pasos del trámite, primero los verificados."""
    filas = _consultar(
        "SELECT titulo, descripcion, pasos, fuente, responsable_fuente, "
        "fecha_verificacion, verificado, origen_registro FROM procedimientos "
        "WHERE categoria = %s ORDER BY verificado DESC, id ASC LIMIT 5",
        (categoria,),
    )
    for fila in filas:
        fila["verificado"] = bool(fila["verificado"])
    return filas


# Solicitudes
_SELECT_SOLICITUD = (
    "SELECT s.id, s.radicado, s.cedula, s.nombre, s.correo, s.estado, "
    "s.creada, s.actualizada, s.semestre, s.promedio, s.estrato, s.programa, "
    "s.titulo_profesional, s.condiciones, "
    "s.estimulo_id, e.nombre AS estimulo, e.fuente, e.verificado, "
    "c.periodo, c.fecha_cierre, c.fecha_resultados "
    "FROM solicitudes s JOIN estimulos e ON e.id = s.estimulo_id "
    "JOIN convocatorias c ON c.id = s.convocatoria_id "
)


def _completar(solicitud):
    solicitud["verificado"] = bool(solicitud["verificado"])
    solicitud["documentos"] = _consultar(
        "SELECT id, nombre, obligatorio, recibido, fecha_recibido "
        "FROM documentos_solicitud WHERE solicitud_id = %s "
        "ORDER BY obligatorio DESC, id", (solicitud["id"],))
    for documento in solicitud["documentos"]:
        documento["obligatorio"] = bool(documento["obligatorio"])
        documento["recibido"] = bool(documento["recibido"])
    solicitud["seguimientos"] = _consultar(
        "SELECT estado, nota, fecha FROM seguimientos "
        "WHERE solicitud_id = %s ORDER BY fecha, id", (solicitud["id"],))
    return solicitud


def _nuevo_codigo(prefijo, anio):
    return f"{prefijo}-{anio}-" + "".join(
        secrets.choice(_ALFABETO) for _ in range(6))


def _nuevo_radicado(anio):
    return _nuevo_codigo("EST", anio)


def existe_solicitud(cedula, convocatoria_id):
    return bool(_consultar(
        "SELECT 1 FROM solicitudes WHERE cedula = %s AND convocatoria_id = %s",
        (cedula, convocatoria_id)))


def crear_solicitud(solicitud, anio):
    """Crea la solicitud y devuelve su radicado, o None si ya existía una
    de la misma persona para esa convocatoria."""
    def operacion(cursor):
        for _ in range(5):
            radicado = _nuevo_radicado(anio)
            try:
                cursor.execute(
                    "INSERT INTO solicitudes (radicado, cedula, nombre, correo, "
                    "estimulo_id, convocatoria_id, semestre, promedio, estrato, "
                    "programa, titulo_profesional, condiciones) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    (radicado, solicitud["cedula"], solicitud["nombre"],
                     solicitud["correo"], solicitud["estimulo_id"],
                     solicitud["convocatoria_id"], solicitud.get("semestre"),
                     solicitud.get("promedio"), solicitud.get("estrato"),
                     solicitud.get("programa"),
                     solicitud.get("titulo_profesional"),
                     solicitud.get("condiciones")))
                break
            except mysql.connector.IntegrityError as error:
                if "uq_radicado" in str(error):
                    continue            # radicado repetido: se genera otro
                if "uq_cedula_convocatoria" in str(error):
                    return None
                raise
        else:
            raise RuntimeError("No fue posible generar un radicado único")
        identificador = cursor.lastrowid
        cursor.execute(
            "INSERT INTO seguimientos (solicitud_id, estado, nota) "
            "VALUES (%s, 'radicada', 'Solicitud radicada desde el asistente.')",
            (identificador,))
        cursor.execute(
            "INSERT INTO documentos_solicitud (solicitud_id, nombre, obligatorio) "
            "SELECT %s, nombre, obligatorio FROM documentos_requeridos "
            "WHERE estimulo_id = %s ORDER BY id",
            (identificador, solicitud["estimulo_id"]))
        return radicado
    return _escribir(operacion)


def buscar_solicitud(cedula, radicado):
    """Solo devuelve la solicitud si coinciden cédula Y radicado."""
    filas = _consultar(
        _SELECT_SOLICITUD + "WHERE s.radicado = %s AND s.cedula = %s",
        (radicado, cedula))
    return _completar(filas[0]) if filas else None


# Panel de Bienestar
def listar_solicitudes(estado=None):
    sql = (
        "SELECT s.id, s.radicado, s.cedula, s.nombre, s.estado, s.creada, "
        "s.actualizada, e.nombre AS estimulo, c.fecha_cierre, "
        "(SELECT COUNT(*) FROM documentos_solicitud d WHERE d.solicitud_id = s.id "
        " AND d.obligatorio AND NOT d.recibido) AS faltantes "
        "FROM solicitudes s JOIN estimulos e ON e.id = s.estimulo_id "
        "JOIN convocatorias c ON c.id = s.convocatoria_id ")
    if estado in ESTADOS:
        return _consultar(sql + "WHERE s.estado = %s ORDER BY s.actualizada DESC",
                          (estado,))
    return _consultar(sql + "ORDER BY s.actualizada DESC")


def obtener_solicitud(identificador):
    filas = _consultar(_SELECT_SOLICITUD + "WHERE s.id = %s", (identificador,))
    return _completar(filas[0]) if filas else None


def cambiar_estado(identificador, estado, nota):
    if estado not in ESTADOS:
        raise ValueError("Estado no admitido")

    def operacion(cursor):
        cursor.execute(
            "UPDATE solicitudes SET estado = %s, actualizada = NOW() WHERE id = %s",
            (estado, identificador))
        cursor.execute(
            "INSERT INTO seguimientos (solicitud_id, estado, nota) VALUES (%s,%s,%s)",
            (identificador, estado, nota or None))
    _escribir(operacion)


def marcar_documento(documento_id, recibido):
    """Marca un documento y devuelve el id de su solicitud (o None)."""
    def operacion(cursor):
        cursor.execute(
            "SELECT solicitud_id FROM documentos_solicitud WHERE id = %s",
            (documento_id,))
        fila = cursor.fetchone()
        if not fila:
            return None
        cursor.execute(
            "UPDATE documentos_solicitud SET recibido = %s, "
            "fecha_recibido = IF(%s, NOW(), NULL) WHERE id = %s",
            (bool(recibido), bool(recibido), documento_id))
        cursor.execute(
            "UPDATE solicitudes SET actualizada = NOW() WHERE id = %s",
            (fila["solicitud_id"],))
        return fila["solicitud_id"]
    return _escribir(operacion)


# Recordatorios
def recordatorios_pendientes(dias_antes=3):
    """Avisos que tocan hoy y que aún no se han enviado."""
    cierre = _consultar(
        "SELECT s.id AS solicitud_id, 'cierre' AS tipo, s.radicado, s.nombre, "
        "s.correo, e.nombre AS estimulo, c.fecha_cierre, s.estado, "
        "(SELECT GROUP_CONCAT(d.nombre SEPARATOR '; ') FROM documentos_solicitud d "
        " WHERE d.solicitud_id = s.id AND d.obligatorio AND NOT d.recibido) AS faltantes "
        "FROM solicitudes s JOIN estimulos e ON e.id = s.estimulo_id "
        "JOIN convocatorias c ON c.id = s.convocatoria_id "
        "WHERE s.estado IN ('radicada','en_revision') "
        "AND c.fecha_cierre BETWEEN CURDATE() AND CURDATE() + INTERVAL %s DAY "
        "AND NOT EXISTS (SELECT 1 FROM recordatorios r "
        "                WHERE r.solicitud_id = s.id AND r.tipo = 'cierre') "
        "HAVING faltantes IS NOT NULL", (dias_antes,))
    resultado = _consultar(
        "SELECT s.id AS solicitud_id, 'resultado' AS tipo, s.radicado, s.nombre, "
        "s.correo, e.nombre AS estimulo, c.fecha_cierre, s.estado, NULL AS faltantes "
        "FROM solicitudes s JOIN estimulos e ON e.id = s.estimulo_id "
        "JOIN convocatorias c ON c.id = s.convocatoria_id "
        "WHERE s.estado IN ('aprobada','rechazada') "
        "AND NOT EXISTS (SELECT 1 FROM recordatorios r "
        "                WHERE r.solicitud_id = s.id AND r.tipo = 'resultado')")
    return cierre + resultado


def registrar_recordatorio(solicitud_id, tipo, canal):
    def operacion(cursor):
        cursor.execute(
            "INSERT IGNORE INTO recordatorios (solicitud_id, tipo, canal) "
            "VALUES (%s,%s,%s)", (solicitud_id, tipo, canal))
    _escribir(operacion)


# Recuperar radicado y avisos de otras convocatorias
def radicados_por(cedula, correo):
    """Radicados de una persona. Exige documento Y correo registrado."""
    return _consultar(
        "SELECT s.radicado, s.estado, s.creada, e.nombre AS estimulo "
        "FROM solicitudes s JOIN estimulos e ON e.id = s.estimulo_id "
        "WHERE s.cedula = %s AND LOWER(s.correo) = %s ORDER BY s.creada DESC",
        (cedula, correo.lower()))


def convocatorias_solicitadas(cedula):
    filas = _consultar(
        "SELECT convocatoria_id FROM solicitudes WHERE cedula = %s", (cedula,))
    return {fila["convocatoria_id"] for fila in filas}


# Casos para Bienestar
def crear_caso(caso, anio):
    def operacion(cursor):
        for _ in range(5):
            codigo = _nuevo_codigo("CAS", anio)
            try:
                cursor.execute(
                    "INSERT INTO casos (codigo, cedula, correo, descripcion) "
                    "VALUES (%s,%s,%s,%s)",
                    (codigo, caso["cedula"], caso["correo"], caso["descripcion"]))
                return codigo
            except mysql.connector.IntegrityError as error:
                if "uq_codigo" not in str(error):
                    raise
        raise RuntimeError("No fue posible generar un código único")
    return _escribir(operacion)


def buscar_caso(cedula, codigo):
    filas = _consultar(
        "SELECT codigo, estado, respuesta, creado, actualizado FROM casos "
        "WHERE codigo = %s AND cedula = %s", (codigo, cedula))
    return filas[0] if filas else None


def listar_casos(estado=None):
    sql = ("SELECT id, codigo, cedula, correo, descripcion, estado, respuesta, "
           "creado, actualizado FROM casos ")
    if estado in ("abierto", "resuelto"):
        return _consultar(sql + "WHERE estado = %s ORDER BY creado DESC", (estado,))
    return _consultar(sql + "ORDER BY estado, creado DESC")


def obtener_caso(identificador):
    filas = _consultar("SELECT * FROM casos WHERE id = %s", (identificador,))
    return filas[0] if filas else None


def responder_caso(identificador, respuesta, estado):
    if estado not in ("abierto", "resuelto"):
        raise ValueError("Estado no admitido")

    def operacion(cursor):
        cursor.execute(
            "UPDATE casos SET respuesta = %s, estado = %s, actualizado = NOW() "
            "WHERE id = %s", (respuesta or None, estado, identificador))
    _escribir(operacion)


# Preguntas frecuentes y preguntas sin respuesta
def cargar_faq():
    return _consultar(
        "SELECT id, pregunta, respuesta, palabras_clave "
        "FROM preguntas_frecuentes WHERE activa ORDER BY id")


def listar_faq():
    return _consultar(
        "SELECT id, pregunta, respuesta, palabras_clave, activa, actualizada "
        "FROM preguntas_frecuentes ORDER BY activa DESC, id")


def guardar_faq(identificador, pregunta, respuesta, palabras_clave, activa):
    def operacion(cursor):
        if identificador:
            cursor.execute(
                "UPDATE preguntas_frecuentes SET pregunta = %s, respuesta = %s, "
                "palabras_clave = %s, activa = %s, actualizada = NOW() "
                "WHERE id = %s",
                (pregunta, respuesta, palabras_clave, bool(activa), identificador))
        else:
            cursor.execute(
                "INSERT INTO preguntas_frecuentes (pregunta, respuesta, "
                "palabras_clave, activa) VALUES (%s,%s,%s,%s)",
                (pregunta, respuesta, palabras_clave, bool(activa)))
    _escribir(operacion)


def registrar_sin_respuesta(texto):
    def operacion(cursor):
        cursor.execute(
            "INSERT INTO preguntas_sin_respuesta (texto) VALUES (%s) "
            "ON DUPLICATE KEY UPDATE veces = veces + 1, ultima = NOW(), "
            "atendida = FALSE", (texto[:300],))
    _escribir(operacion)


def listar_sin_respuesta():
    return _consultar(
        "SELECT id, texto, veces, ultima FROM preguntas_sin_respuesta "
        "WHERE NOT atendida ORDER BY veces DESC, ultima DESC LIMIT 200")


def atender_sin_respuesta(identificador):
    def operacion(cursor):
        cursor.execute(
            "UPDATE preguntas_sin_respuesta SET atendida = TRUE WHERE id = %s",
            (identificador,))
    _escribir(operacion)


# Convocatorias (fechas que fija Bienestar)
def listar_convocatorias():
    return _consultar(
        "SELECT c.id, c.estimulo_id, e.nombre AS estimulo, c.periodo, "
        "c.fecha_apertura, c.fecha_cierre, c.fecha_resultados "
        "FROM convocatorias c JOIN estimulos e ON e.id = c.estimulo_id "
        "WHERE e.activo ORDER BY e.orden, e.id, c.id")


def listar_estimulos_activos():
    return _consultar("SELECT id, nombre FROM estimulos WHERE activo "
                      "ORDER BY orden, id")


def guardar_convocatoria(identificador, estimulo_id, periodo, apertura,
                         cierre, resultados):
    def operacion(cursor):
        if identificador:
            cursor.execute(
                "UPDATE convocatorias SET periodo = %s, fecha_apertura = %s, "
                "fecha_cierre = %s, fecha_resultados = %s WHERE id = %s",
                (periodo, apertura, cierre, resultados, identificador))
        else:
            cursor.execute(
                "SELECT COALESCE(MAX(id), 0) + 1 AS siguiente FROM convocatorias")
            siguiente = cursor.fetchone()["siguiente"]
            cursor.execute(
                "INSERT INTO convocatorias (id, estimulo_id, periodo, "
                "fecha_apertura, fecha_cierre, fecha_resultados) "
                "VALUES (%s,%s,%s,%s,%s,%s)",
                (siguiente, estimulo_id, periodo, apertura, cierre, resultados))
    _escribir(operacion)


# Estadísticas y reportes
def contar_intencion(intencion):
    def operacion(cursor):
        cursor.execute(
            "INSERT INTO estadisticas (fecha, intencion, total) "
            "VALUES (CURDATE(), %s, 1) ON DUPLICATE KEY UPDATE total = total + 1",
            (intencion[:30],))
    _escribir(operacion)


def reportes():
    return {
        "solicitudes": _consultar(
            "SELECT e.nombre AS estimulo, s.estado, COUNT(*) AS total "
            "FROM solicitudes s JOIN estimulos e ON e.id = s.estimulo_id "
            "GROUP BY e.nombre, s.estado ORDER BY e.nombre, s.estado"),
        "consultas": _consultar(
            "SELECT intencion, SUM(total) AS total FROM estadisticas "
            "WHERE fecha >= CURDATE() - INTERVAL 30 DAY "
            "GROUP BY intencion ORDER BY total DESC"),
        "casos": _consultar(
            "SELECT estado, COUNT(*) AS total FROM casos GROUP BY estado"),
        "sin_respuesta": _consultar(
            "SELECT COUNT(*) AS total FROM preguntas_sin_respuesta "
            "WHERE NOT atendida")[0]["total"],
    }


def exportar_solicitudes():
    return _consultar(
        "SELECT s.radicado, s.cedula, s.nombre, s.correo, e.nombre AS estimulo, "
        "c.periodo, s.estado, s.estrato, s.titulo_profesional, s.condiciones, "
        "s.semestre, s.promedio, s.programa, "
        "s.creada, s.actualizada, "
        "(SELECT COUNT(*) FROM documentos_solicitud d WHERE d.solicitud_id = s.id "
        " AND d.obligatorio AND NOT d.recibido) AS documentos_faltantes "
        "FROM solicitudes s JOIN estimulos e ON e.id = s.estimulo_id "
        "JOIN convocatorias c ON c.id = s.convocatoria_id ORDER BY s.creada")
