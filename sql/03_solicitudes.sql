-- Solicitudes radicadas desde el chat, seguimiento y recordatorios.

USE agente_uniespinal;

CREATE TABLE IF NOT EXISTS solicitudes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    radicado VARCHAR(20) NOT NULL,
    cedula VARCHAR(12) NOT NULL,
    nombre VARCHAR(120) NOT NULL,
    correo VARCHAR(160) NOT NULL,
    estimulo_id INT NOT NULL,
    convocatoria_id INT NOT NULL,
    -- Datos DECLARADOS por el estudiante; Bienestar los valida con los documentos.
    semestre TINYINT NULL,
    promedio DECIMAL(3,2) NULL,
    estrato TINYINT NULL,
    programa VARCHAR(120) NULL,
    titulo_profesional BOOLEAN NULL,
    condiciones VARCHAR(255) NULL,
    estado ENUM('radicada','en_revision','aprobada','rechazada','finalizada')
        NOT NULL DEFAULT 'radicada',
    creada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    actualizada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_radicado (radicado),
    -- Una sola solicitud por persona en cada convocatoria.
    UNIQUE KEY uq_cedula_convocatoria (cedula, convocatoria_id),
    FOREIGN KEY (estimulo_id) REFERENCES estimulos(id),
    FOREIGN KEY (convocatoria_id) REFERENCES convocatorias(id)
);

-- Historial: una fila por cada cambio de estado u observación.
CREATE TABLE IF NOT EXISTS seguimientos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    solicitud_id INT NOT NULL,
    estado VARCHAR(20) NOT NULL,
    nota TEXT NULL,
    fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (solicitud_id) REFERENCES solicitudes(id)
);

-- Copia de los documentos requeridos al momento de radicar.
CREATE TABLE IF NOT EXISTS documentos_solicitud (
    id INT AUTO_INCREMENT PRIMARY KEY,
    solicitud_id INT NOT NULL,
    nombre VARCHAR(500) NOT NULL,
    obligatorio BOOLEAN NOT NULL DEFAULT TRUE,
    recibido BOOLEAN NOT NULL DEFAULT FALSE,
    fecha_recibido DATETIME NULL,
    FOREIGN KEY (solicitud_id) REFERENCES solicitudes(id)
);

-- Avisos ya enviados, para no repetirlos.
CREATE TABLE IF NOT EXISTS recordatorios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    solicitud_id INT NOT NULL,
    tipo VARCHAR(40) NOT NULL,
    canal VARCHAR(20) NOT NULL,
    enviado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_solicitud_tipo (solicitud_id, tipo),
    FOREIGN KEY (solicitud_id) REFERENCES solicitudes(id)
);
