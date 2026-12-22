-- Casos, preguntas frecuentes, preguntas sin respuesta y estadísticas.

USE agente_uniespinal;

-- Reclamos y casos particulares que el agente no puede resolver.
CREATE TABLE IF NOT EXISTS casos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    codigo VARCHAR(20) NOT NULL,
    cedula VARCHAR(12) NOT NULL,
    correo VARCHAR(160) NOT NULL,
    descripcion TEXT NOT NULL,
    estado ENUM('abierto','resuelto') NOT NULL DEFAULT 'abierto',
    respuesta TEXT NULL,
    creado DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    actualizado DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_codigo (codigo),
    INDEX idx_cedula (cedula)
);

-- Respuestas que Bienestar escribe desde el panel.
CREATE TABLE IF NOT EXISTS preguntas_frecuentes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    pregunta VARCHAR(255) NOT NULL,
    respuesta TEXT NOT NULL,
    palabras_clave VARCHAR(255) NOT NULL DEFAULT '',
    activa BOOLEAN NOT NULL DEFAULT TRUE,
    actualizada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Lo que el agente no supo contestar (sin números largos ni correos).
CREATE TABLE IF NOT EXISTS preguntas_sin_respuesta (
    id INT AUTO_INCREMENT PRIMARY KEY,
    texto VARCHAR(300) NOT NULL,
    veces INT NOT NULL DEFAULT 1,
    primera DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ultima DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atendida BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE KEY uq_texto (texto)
);

-- Conteo diario de consultas por tipo. No guarda mensajes ni personas.
CREATE TABLE IF NOT EXISTS estadisticas (
    fecha DATE NOT NULL,
    intencion VARCHAR(30) NOT NULL,
    total INT NOT NULL DEFAULT 0,
    PRIMARY KEY (fecha, intencion)
);
