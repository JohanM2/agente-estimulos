-- Catálogo de estímulos, requisitos, convocatorias y documentos.

USE agente_uniespinal;

CREATE TABLE IF NOT EXISTS estimulos (
    id INT PRIMARY KEY,
    nombre VARCHAR(160) NOT NULL,
    tipo VARCHAR(60) NOT NULL,
    beneficio VARCHAR(500) NOT NULL,
    descripcion TEXT NOT NULL,
    -- Palabras separadas por coma con las que un estudiante suele nombrarlo.
    palabras_clave VARCHAR(255) NOT NULL,
    condiciones_renovacion TEXT NULL,
    fuente VARCHAR(255) NOT NULL,
    responsable_fuente VARCHAR(120) NOT NULL,
    fecha_verificacion DATE NULL,
    verificado BOOLEAN NOT NULL DEFAULT FALSE,
    origen_registro ENUM('SINTETICO','PROCESO_VERIFICADO') NOT NULL DEFAULT 'SINTETICO',
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    orden INT NOT NULL DEFAULT 100
);

-- Cada requisito es una regla que el código evalúa (no el modelo).
--   campo:    dato del estudiante que se compara
--   operador: >=, <=, = (números o texto) o 'en' (lista separada por comas)
CREATE TABLE IF NOT EXISTS requisitos (
    id INT PRIMARY KEY,
    estimulo_id INT NOT NULL,
    campo ENUM('promedio','semestre','estrato','programa','titulo',
               'condicion','nota') NOT NULL,
    operador ENUM('>=','<=','=','en','info') NOT NULL,
    valor VARCHAR(500) NOT NULL,
    -- Los requisitos con el mismo grupo se cumplen con uno de ellos.
    grupo VARCHAR(30) NULL,
    FOREIGN KEY (estimulo_id) REFERENCES estimulos(id)
);

CREATE TABLE IF NOT EXISTS convocatorias (
    id INT PRIMARY KEY,
    estimulo_id INT NOT NULL,
    periodo VARCHAR(40) NOT NULL,
    fecha_apertura DATE NULL,
    fecha_cierre DATE NULL,
    fecha_resultados DATE NULL,
    FOREIGN KEY (estimulo_id) REFERENCES estimulos(id)
);

CREATE TABLE IF NOT EXISTS documentos_requeridos (
    id INT PRIMARY KEY,
    estimulo_id INT NOT NULL,
    nombre VARCHAR(500) NOT NULL,
    obligatorio BOOLEAN NOT NULL DEFAULT TRUE,
    FOREIGN KEY (estimulo_id) REFERENCES estimulos(id)
);

-- Datos de ejemplo (sintéticos): no son información oficial.
INSERT IGNORE INTO estimulos
(id, nombre, tipo, beneficio, descripcion, palabras_clave,
 condiciones_renovacion, fuente, responsable_fuente) VALUES
(1, 'Estímulo a la excelencia académica', 'Reconocimiento académico',
 'Descuento en la matrícula del siguiente periodo (porcentaje por confirmar)',
 'Reconoce a los estudiantes con el mejor desempeño académico de cada programa.',
 'excelencia,excelencia academica,mejor promedio,matricula de honor',
 'Se otorga por un periodo. Para recibirlo de nuevo hay que volver a cumplir el promedio y postularse.',
 'EJEMPLO: pendiente del reglamento oficial', 'Sin asignar'),
(2, 'Monitoría académica', 'Programa de apoyo',
 'Descuento en matrícula a cambio de horas de monitoría (valor por confirmar)',
 'Estudiantes destacados apoyan a sus compañeros en asignaturas de semestres anteriores.',
 'monitoria,monitor,monitora,monitorias',
 'Depende de la evaluación del docente a cargo y de mantener el promedio mínimo.',
 'EJEMPLO: pendiente del reglamento oficial', 'Sin asignar'),
(3, 'Representación deportiva y cultural', 'Reconocimiento',
 'Descuento en matrícula por representar a la institución (porcentaje por confirmar)',
 'Para integrantes de selecciones deportivas o grupos culturales que representan a la institución.',
 'deportiva,deportivo,deporte,cultural,cultura,seleccion,grupo representativo,representacion',
 'Requiere seguir activo en el grupo o selección y mantener el promedio mínimo.',
 'EJEMPLO: pendiente del reglamento oficial', 'Sin asignar'),
(4, 'Apoyo socioeconómico', 'Programa de apoyo',
 'Apoyo económico para la permanencia (valor por confirmar)',
 'Dirigido a estudiantes con dificultades económicas que mantienen un buen desempeño.',
 'socioeconomico,apoyo economico,ayuda economica,bajos recursos,permanencia',
 'Se revisa cada periodo según la situación económica y el promedio.',
 'EJEMPLO: pendiente del reglamento oficial', 'Sin asignar');

INSERT IGNORE INTO requisitos (id, estimulo_id, campo, operador, valor) VALUES
(1, 1, 'promedio', '>=', '4.5'),
(2, 1, 'semestre', '>=', '2'),
(3, 2, 'promedio', '>=', '4.0'),
(4, 2, 'semestre', '>=', '3'),
(5, 3, 'promedio', '>=', '3.5'),
(6, 4, 'estrato',  '<=', '2'),
(7, 4, 'promedio', '>=', '3.5');

-- Fechas relativas a hoy para que siempre haya una abierta, una próxima y una cerrada.
INSERT IGNORE INTO convocatorias
(id, estimulo_id, periodo, fecha_apertura, fecha_cierre, fecha_resultados) VALUES
(1, 1, 'Periodo de ejemplo', CURDATE() - INTERVAL 10 DAY, CURDATE() + INTERVAL 18 DAY, CURDATE() + INTERVAL 30 DAY),
(2, 2, 'Periodo de ejemplo', CURDATE() - INTERVAL 5 DAY,  CURDATE() + INTERVAL 6 DAY,  CURDATE() + INTERVAL 15 DAY),
(3, 3, 'Periodo de ejemplo', CURDATE() + INTERVAL 15 DAY, CURDATE() + INTERVAL 45 DAY, CURDATE() + INTERVAL 60 DAY),
(4, 4, 'Periodo de ejemplo', CURDATE() - INTERVAL 60 DAY, CURDATE() - INTERVAL 20 DAY, CURDATE() - INTERVAL 5 DAY);

INSERT IGNORE INTO documentos_requeridos (id, estimulo_id, nombre, obligatorio) VALUES
(1, 1, 'Formato de solicitud de estímulo diligenciado', TRUE),
(2, 1, 'Certificado de notas del periodo anterior', TRUE),
(3, 2, 'Formato de solicitud de estímulo diligenciado', TRUE),
(4, 2, 'Certificado de notas del periodo anterior', TRUE),
(5, 2, 'Aval del docente de la asignatura', TRUE),
(6, 3, 'Formato de solicitud de estímulo diligenciado', TRUE),
(7, 3, 'Constancia del entrenador o director del grupo', TRUE),
(8, 4, 'Formato de solicitud de estímulo diligenciado', TRUE),
(9, 4, 'Recibo de servicio público donde conste el estrato', TRUE),
(10, 4, 'Carta que explique la situación económica', FALSE);
