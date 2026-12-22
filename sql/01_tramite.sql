-- Base de datos y pasos del trámite. Ejecutar una sola vez.

CREATE DATABASE IF NOT EXISTS agente_uniespinal
CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE agente_uniespinal;

CREATE TABLE IF NOT EXISTS procedimientos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    categoria VARCHAR(30) NOT NULL,
    titulo VARCHAR(160) NOT NULL,
    descripcion TEXT NOT NULL,
    pasos TEXT NOT NULL,
    fuente VARCHAR(255) NOT NULL,
    responsable_fuente VARCHAR(120) NOT NULL,
    fecha_verificacion DATE NULL,
    verificado BOOLEAN NOT NULL DEFAULT FALSE,
    origen_registro ENUM('SINTETICO','PROCESO_VERIFICADO') NOT NULL DEFAULT 'SINTETICO',
    INDEX idx_categoria (categoria)
);

-- Pasos del trámite.
INSERT INTO procedimientos
(categoria, titulo, descripcion, pasos, fuente, responsable_fuente,
fecha_verificacion, verificado, origen_registro) VALUES
(
    'estimulos',
    'Fase 1: Radicación de solicitud y requisitos (Virtual)',
    'Trámite 100% virtual. El estudiante foráneo o local envía sus documentos sin necesidad de acercarse a la universidad.',
    '1. Descargar el formato de solicitud de estímulo del portal. 2. Diligenciarlo y adjuntar el certificado de notas. 3. Enviar todo por correo electrónico al área de Bienestar.',
    'Reglamento de Bienestar Universitario',
    'Dirección de Bienestar',
    CURDATE(), TRUE, 'PROCESO_VERIFICADO'
),
(
    'estimulos',
    'Fase 2: Evaluación y seguimiento (Virtual)',
    'Fase interna y virtual. El comité evalúa las solicitudes radicadas y publica los resultados. El estudiante solo debe consultar el estado en línea.',
    '1. El comité se reúne y evalúa promedios. 2. Publicación de lista de pre-aprobados en la página web. 3. Notificación al correo institucional del estudiante.',
    'Reglamento de Bienestar Universitario',
    'Comité de Estímulos',
    CURDATE(), TRUE, 'PROCESO_VERIFICADO'
),
(
    'estimulos',
    'Fase 3: Aceptación y firma (ÚNICO PASO PRESENCIAL)',
    'Este es el único procedimiento que el estudiante debe realizar físicamente en las instalaciones de la universidad para oficializar la entrega del estímulo.',
    '1. Acercarse a la oficina de Bienestar Universitario con el documento de identidad original. 2. Leer las condiciones del estímulo otorgado. 3. Firmar el acta de aceptación presencialmente.',
    'Oficina de Bienestar Universitario',
    'Secretaría de Bienestar',
    CURDATE(), TRUE, 'PROCESO_VERIFICADO'
);
