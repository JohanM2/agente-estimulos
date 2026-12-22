-- Catálogo de estímulos de UniEspinal según sus formatos y el reglamento 2026.
-- Fuentes:
--   * Reglamento Operativo v7, Política de Gratuidad en la Matrícula (MEN, marzo 2026)
--   * Carta de solicitud de estímulo Política de Gratuidad 2026 (nuevos y antiguos)
--   * Carta de solicitud de estímulo Política de Gratuidad, modalidad articulación 2026
--   * Carta de solicitud para la asignación de estímulos educativos institucionales
--   * Compromiso del padre de familia o acudiente
-- Lo que esos documentos no dicen (porcentajes, promedios mínimos y fechas)
-- queda "por confirmar" y lo completa Bienestar.

USE agente_uniespinal;

-- Los 4 estímulos de ejemplo dejan de mostrarse.
UPDATE estimulos SET activo = FALSE WHERE id BETWEEN 1 AND 4;

-- Estímulos
SET @fuente_gratuidad = 'Reglamento Operativo v7, Política de Gratuidad (MEN, marzo 2026) y cartas de solicitud UniEspinal 2026';
SET @fuente_inst = 'Carta de solicitud de estímulos educativos institucionales UniEspinal y Reglamento Estudiantil (Acuerdo 046 de 2024, art. 101)';
SET @beneficio_inst = 'Beneficio sobre la matrícula que fija el Consejo Directivo en el Acuerdo vigente para cada periodo académico (valor por confirmar con Bienestar Universitario).';
SET @renovacion_inst = 'Es temporal: se otorga por acto administrativo para el periodo académico. Para tenerlo de nuevo hay que volver a solicitarlo y cumplir el Acuerdo vigente.';
SET @renovacion_gratuidad = 'Se renueva cada periodo si sigues matriculado en pregrado, no obtienes un título profesional universitario y no incurres en causales de terminación (acceder con información falsa, perder la calidad de estudiante o cumplir la duración del beneficio). Aplazar el semestre no la hace perder si conservas la calidad de estudiante. La duración depende de los créditos que te faltan, más 1 periodo adicional en programas técnicos o tecnológicos y hasta 2 en profesionales.';

INSERT INTO estimulos (id, orden, nombre, tipo, beneficio, descripcion, palabras_clave,
    condiciones_renovacion, fuente, responsable_fuente, fecha_verificacion,
    verificado, origen_registro, activo) VALUES
(101, 1, 'Política de Gratuidad en la Matrícula', 'Política de Gratuidad (Gobierno Nacional)',
 'El Gobierno Nacional paga la matrícula ordinaria neta de un programa de pregrado. No cubre otros derechos pecuniarios: inscripción, habilitaciones, derechos de grado, cursos intersemestrales ni cobros extraordinarios o extemporáneos.',
 'Gratuidad en la matrícula para estudiantes nuevos y antiguos de pregrado (técnico profesional, tecnológico o universitario) de instituciones públicas como UniEspinal (Ley 2307 de 2023 y Decreto 2271 de 2023). Incluye a quienes venían de Generación E o Matrícula Cero. Cubre un solo programa.',
 'gratuidad,politica de gratuidad,gratuidad en la matricula,matricula cero,generacion e,matricula gratis',
 @renovacion_gratuidad, @fuente_gratuidad, 'Ministerio de Educación Nacional / G.I.T Bienestar Universitario',
 CURDATE(), TRUE, 'PROCESO_VERIFICADO', TRUE),
(102, 2, 'Política de Gratuidad, modalidad articulación', 'Política de Gratuidad (Gobierno Nacional)',
 'El Gobierno Nacional paga la matrícula ordinaria neta del programa técnico profesional. No cubre otros derechos pecuniarios.',
 'Gratuidad en la matrícula para estudiantes nuevos y antiguos de programas técnicos profesionales en modalidad de articulación con la media.',
 'gratuidad articulacion,gratuidad modalidad articulacion,gratuidad en articulacion,gratuidad para articulacion,gratuidad de articulacion',
 @renovacion_gratuidad, @fuente_gratuidad, 'Ministerio de Educación Nacional / G.I.T Bienestar Universitario',
 CURDATE(), TRUE, 'PROCESO_VERIFICADO', TRUE),
(103, 3, 'Desempeño Académico Estudiantes Nuevos', 'Estímulo educativo institucional', @beneficio_inst,
 'Estímulo institucional por desempeño académico para estudiantes nuevos (admitidos).',
 'desempeno academico estudiantes nuevos,desempeno academico nuevos,desempeno academico para nuevos,estimulo academico para nuevos',
 @renovacion_inst, @fuente_inst, 'G.I.T Bienestar Universitario', CURDATE(), TRUE, 'PROCESO_VERIFICADO', TRUE),
(104, 4, 'Desempeño Académico Estudiantes Antiguos', 'Estímulo educativo institucional', @beneficio_inst,
 'Estímulo institucional por desempeño académico para estudiantes antiguos.',
 'desempeno academico estudiantes antiguos,desempeno academico antiguos,desempeno academico,estimulo academico,buen promedio,mejor promedio,excelencia academica',
 @renovacion_inst, @fuente_inst, 'G.I.T Bienestar Universitario', CURDATE(), TRUE, 'PROCESO_VERIFICADO', TRUE),
(105, 5, 'Matrícula de Honor', 'Estímulo educativo institucional', @beneficio_inst,
 'Reconocimiento académico institucional de UniEspinal.',
 'matricula de honor,matricula honor',
 @renovacion_inst, @fuente_inst, 'G.I.T Bienestar Universitario', CURDATE(), TRUE, 'PROCESO_VERIFICADO', TRUE),
(106, 6, 'Factor Socioeconómico Estudiantes Nuevos y Antiguos', 'Estímulo educativo institucional', @beneficio_inst,
 'Estímulo institucional por factor socioeconómico para estudiantes nuevos y antiguos.',
 'factor socioeconomico,socioeconomico,situacion economica,apoyo economico,bajos recursos',
 @renovacion_inst, @fuente_inst, 'G.I.T Bienestar Universitario', CURDATE(), TRUE, 'PROCESO_VERIFICADO', TRUE),
(107, 7, 'Promoción Social', 'Estímulo educativo institucional', @beneficio_inst,
 'Estímulo institucional de promoción social.',
 'promocion social',
 @renovacion_inst, @fuente_inst, 'G.I.T Bienestar Universitario', CURDATE(), TRUE, 'PROCESO_VERIFICADO', TRUE),
(108, 8, 'Desplazados, Reinsertados o Desmovilizados', 'Estímulo educativo institucional', @beneficio_inst,
 'Estímulo institucional para estudiantes nuevos y antiguos en condición de desplazamiento, reinserción o desmovilización.',
 'desplazados,desplazado,reinsertados,reinsertado,desmovilizados,desmovilizado',
 @renovacion_inst, @fuente_inst, 'G.I.T Bienestar Universitario', CURDATE(), TRUE, 'PROCESO_VERIFICADO', TRUE),
(109, 9, 'Figuración Académica, Investigativa, Cultural o Deportiva', 'Estímulo educativo institucional', @beneficio_inst,
 'Para estudiantes nuevos o antiguos con figuración académica, investigativa, cultural o deportiva a nivel nacional o internacional.',
 'figuracion,deportiva,deportivo,deportista,deporte,atleta,atletismo,cultural,investigativa,investigacion,representacion nacional,seleccion',
 @renovacion_inst, @fuente_inst, 'G.I.T Bienestar Universitario', CURDATE(), TRUE, 'PROCESO_VERIFICADO', TRUE),
(110, 10, 'Comunidades Indígenas', 'Estímulo educativo institucional', @beneficio_inst,
 'Estímulo institucional para estudiantes que pertenecen a comunidades indígenas.',
 'comunidades indigenas,indigenas,indigena,estimulo indigena',
 @renovacion_inst, @fuente_inst, 'G.I.T Bienestar Universitario', CURDATE(), TRUE, 'PROCESO_VERIFICADO', TRUE),
(111, 11, 'Situación de Discapacidad', 'Estímulo educativo institucional', @beneficio_inst,
 'Estímulo institucional para estudiantes en situación de discapacidad.',
 'situacion de discapacidad,discapacidad',
 @renovacion_inst, @fuente_inst, 'G.I.T Bienestar Universitario', CURDATE(), TRUE, 'PROCESO_VERIFICADO', TRUE),
(112, 12, 'Sector Rural de El Espinal y Corregimiento de Chicoral', 'Estímulo educativo institucional', @beneficio_inst,
 'Estímulo institucional para estudiantes del sector rural de El Espinal y del corregimiento de Chicoral.',
 'sector rural,zona rural,rural,chicoral,vereda',
 @renovacion_inst, @fuente_inst, 'G.I.T Bienestar Universitario', CURDATE(), TRUE, 'PROCESO_VERIFICADO', TRUE),
(113, 13, 'Articulación con la Media Técnica', 'Estímulo educativo institucional', @beneficio_inst,
 'Estímulo institucional para estudiantes en articulación con la media técnica.',
 'articulacion con la media,articulacion con la media tecnica,media tecnica,articulacion',
 @renovacion_inst, @fuente_inst, 'G.I.T Bienestar Universitario', CURDATE(), TRUE, 'PROCESO_VERIFICADO', TRUE),
(114, 14, 'Egresados', 'Estímulo educativo institucional', @beneficio_inst,
 'Estímulo institucional para egresados de UniEspinal.',
 'egresados,egresado,estimulo de egresados',
 @renovacion_inst, @fuente_inst, 'G.I.T Bienestar Universitario', CURDATE(), TRUE, 'PROCESO_VERIFICADO', TRUE)
ON DUPLICATE KEY UPDATE orden = VALUES(orden), nombre = VALUES(nombre), tipo = VALUES(tipo),
    beneficio = VALUES(beneficio), descripcion = VALUES(descripcion),
    palabras_clave = VALUES(palabras_clave), condiciones_renovacion = VALUES(condiciones_renovacion),
    fuente = VALUES(fuente), responsable_fuente = VALUES(responsable_fuente),
    verificado = VALUES(verificado), origen_registro = VALUES(origen_registro), activo = TRUE;

-- Requisitos
-- campo 'nota' = requisito informativo (Bienestar lo valida, el agente no).
-- Los requisitos con el mismo 'grupo' se cumplen con UNO de ellos.
DELETE FROM requisitos WHERE estimulo_id BETWEEN 101 AND 114;
SET @grupos_gratuidad = 'sisben_abc,indigena,rrom,narp,victima,discapacidad,campesina,privada_libertad';
SET @nota_inst = 'Ser admitido o estudiante de un programa de pregrado o posgrado de UniEspinal.';
SET @nota_acuerdo = 'Los demás criterios (promedio, porcentaje y cupos) los fija el Acuerdo vigente del Consejo Directivo.';

INSERT INTO requisitos (id, estimulo_id, campo, operador, valor, grupo) VALUES
(1011, 101, 'nota', 'info', 'Estar matriculado en un programa de pregrado (técnico profesional, tecnológico o universitario) registrado en el SNIES.', NULL),
(1012, 101, 'nota', 'info', 'Tener título de bachiller y haber presentado el examen de Estado.', NULL),
(1013, 101, 'titulo', '=', 'no', NULL),
(1014, 101, 'estrato', '<=', '3', 'poblacion'),
(1015, 101, 'condicion', 'en', @grupos_gratuidad, 'poblacion'),
(1016, 101, 'nota', 'info', 'Cumplir con el 100% de los créditos pre-matriculados.', NULL),
(1021, 102, 'nota', 'info', 'Estar matriculado en un programa técnico profesional en modalidad de articulación, registrado en el SNIES.', NULL),
(1022, 102, 'condicion', 'en', 'articulacion', NULL),
(1023, 102, 'titulo', '=', 'no', NULL),
(1024, 102, 'estrato', '<=', '3', 'poblacion'),
(1025, 102, 'condicion', 'en', @grupos_gratuidad, 'poblacion'),
(1026, 102, 'nota', 'info', 'Cumplir con el 100% de los créditos pre-matriculados.', NULL),
(1031, 103, 'nota', 'info', @nota_inst, NULL), (1032, 103, 'nota', 'info', @nota_acuerdo, NULL),
(1041, 104, 'nota', 'info', @nota_inst, NULL), (1042, 104, 'nota', 'info', @nota_acuerdo, NULL),
(1051, 105, 'nota', 'info', @nota_inst, NULL), (1052, 105, 'nota', 'info', @nota_acuerdo, NULL),
(1061, 106, 'nota', 'info', @nota_inst, NULL), (1062, 106, 'nota', 'info', @nota_acuerdo, NULL),
(1071, 107, 'nota', 'info', @nota_inst, NULL), (1072, 107, 'nota', 'info', @nota_acuerdo, NULL),
(1081, 108, 'condicion', 'en', 'desplazado', NULL),
(1082, 108, 'nota', 'info', @nota_inst, NULL), (1083, 108, 'nota', 'info', @nota_acuerdo, NULL),
(1091, 109, 'nota', 'info', 'Figuración académica, investigativa, cultural o deportiva a nivel nacional o internacional.', NULL),
(1092, 109, 'nota', 'info', @nota_inst, NULL), (1093, 109, 'nota', 'info', @nota_acuerdo, NULL),
(1101, 110, 'condicion', 'en', 'indigena', NULL),
(1102, 110, 'nota', 'info', @nota_inst, NULL), (1103, 110, 'nota', 'info', @nota_acuerdo, NULL),
(1111, 111, 'condicion', 'en', 'discapacidad', NULL),
(1112, 111, 'nota', 'info', @nota_inst, NULL), (1113, 111, 'nota', 'info', @nota_acuerdo, NULL),
(1121, 112, 'condicion', 'en', 'rural_espinal', NULL),
(1122, 112, 'nota', 'info', @nota_inst, NULL), (1123, 112, 'nota', 'info', @nota_acuerdo, NULL),
(1131, 113, 'condicion', 'en', 'articulacion', NULL),
(1132, 113, 'nota', 'info', @nota_inst, NULL), (1133, 113, 'nota', 'info', @nota_acuerdo, NULL),
(1141, 114, 'condicion', 'en', 'egresado', NULL),
(1142, 114, 'nota', 'info', @nota_acuerdo, NULL);

-- Documentos
DELETE FROM documentos_requeridos WHERE estimulo_id BETWEEN 101 AND 114;
SET @soporte_grupo = 'Soporte de tu grupo poblacional: recibo de servicio público del núcleo familiar (estrato), Sisbén actualizado, certificado del Ministerio del Interior (indígena, Rrom o afro), certificado del RUV (víctima), certificado del Ministerio de Salud (discapacidad), diploma de bachiller de colegio rural (campesino) o certificación del INPEC';
SET @acudiente = 'Compromiso del padre de familia o acudiente y copia de su cédula (si eres menor de edad; si el acudiente no es el padre o la madre, documento de custodia)';
SET @soportes_inst = 'Soportes que exija el Acuerdo vigente para este estímulo';

INSERT INTO documentos_requeridos (id, estimulo_id, nombre, obligatorio) VALUES
(1011, 101, 'Carta de solicitud de estímulo Política de Gratuidad 2026 (nuevos y antiguos), diligenciada y firmada', TRUE),
(1012, 101, @soporte_grupo, TRUE),
(1013, 101, @acudiente, FALSE),
(1021, 102, 'Carta de solicitud de estímulo Política de Gratuidad, modalidad articulación 2026, diligenciada y firmada', TRUE),
(1022, 102, @soporte_grupo, TRUE),
(1023, 102, @acudiente, FALSE);

INSERT INTO documentos_requeridos (id, estimulo_id, nombre, obligatorio)
SELECT e.id * 10 + 1, e.id,
       CONCAT('Carta de solicitud para la asignación de estímulos educativos institucionales, marcando «', e.nombre, '», diligenciada y firmada'), TRUE
FROM estimulos e WHERE e.id BETWEEN 103 AND 114;
INSERT INTO documentos_requeridos (id, estimulo_id, nombre, obligatorio)
SELECT e.id * 10 + 2, e.id, @soportes_inst, TRUE FROM estimulos e WHERE e.id BETWEEN 103 AND 114;
INSERT INTO documentos_requeridos (id, estimulo_id, nombre, obligatorio)
SELECT e.id * 10 + 3, e.id, @acudiente, FALSE FROM estimulos e WHERE e.id BETWEEN 103 AND 114;

-- Convocatorias
-- Periodo 2027-A sin fechas: Bienestar las fija desde el panel.
INSERT IGNORE INTO convocatorias (id, estimulo_id, periodo, fecha_apertura, fecha_cierre, fecha_resultados)
SELECT id, id, '2027-A', NULL, NULL, NULL FROM estimulos WHERE id BETWEEN 101 AND 114;

-- Procedimiento
UPDATE procedimientos SET
  titulo = 'Fase 1: Diligenciar la carta y radicar (Virtual)',
  descripcion = 'El estudiante diligencia la carta oficial de su estímulo, dirigida al Rector de UniEspinal, y la envía con sus soportes sin necesidad de ir a la universidad.',
  pasos = '1. Descargar la carta que corresponde: Carta de solicitud de estímulos educativos institucionales (pregrado y posgrado), Carta de solicitud de estímulo Política de Gratuidad 2026 o Carta de Gratuidad modalidad articulación 2026. 2. Diligenciarla con nombre, documento, programa, tipo de estímulo y datos de correspondencia (dirección, ciudad, teléfono y correo), y firmarla. 3. Adjuntar los soportes; si eres menor de edad, el compromiso del padre de familia o acudiente con copia de su cédula. 4. Enviar todo por correo electrónico al área de Bienestar Universitario.',
  fuente = 'Formatos oficiales de solicitud UniEspinal 2026 y Reglamento de Bienestar Universitario',
  responsable_fuente = 'G.I.T Bienestar Universitario', fecha_verificacion = CURDATE()
WHERE id = 1;

UPDATE procedimientos SET
  titulo = 'Fase 2: Validación y resultados (Virtual)',
  descripcion = 'Bienestar revisa la solicitud. En los estímulos institucionales aplica el Acuerdo vigente del Consejo Directivo; en la gratuidad, el Ministerio de Educación valida los requisitos con lo que UniEspinal reporta en el SNIES.',
  pasos = '1. Bienestar revisa la carta y los soportes. 2. Gratuidad: UniEspinal reporta la caracterización en el SNIES durante el mes siguiente al cierre de la matrícula financiera y el Ministerio la valida con Sisbén, RUV, Registraduría y otras fuentes. 3. Publicación de resultados en la página web y notificación al correo institucional del estudiante. 4. Si la gratuidad no es aprobada, el estudiante debe pagar la matrícula del semestre.',
  fuente = 'Reglamento Operativo v7 (arts. 12 y 13), cartas de solicitud 2026 y Reglamento de Bienestar Universitario',
  responsable_fuente = 'G.I.T Bienestar Universitario / Ministerio de Educación Nacional', fecha_verificacion = CURDATE()
WHERE id = 2;

-- Preguntas frecuentes
CREATE TEMPORARY TABLE faq_oficial (pregunta VARCHAR(255), respuesta TEXT, palabras_clave VARCHAR(255));
INSERT INTO faq_oficial VALUES
('¿Qué cubre la gratuidad?',
 'Cubre el valor de la matrícula ordinaria neta de un programa de pregrado, es decir, lo que queda después de descuentos, becas u otros apoyos. No cubre otros derechos pecuniarios: inscripción, exámenes de habilitación, derechos de grado, cursos intersemestrales ni cobros complementarios, extraordinarios o extemporáneos; esos los asume el estudiante. (Reglamento Operativo v7, arts. 9 y 18)',
 'cubre la gratuidad,que paga la gratuidad,que incluye la gratuidad,derechos de grado,intersemestral,habilitacion,derechos pecuniarios'),
('¿Cuántos semestres cubre la gratuidad?',
 'El Ministerio calcula los periodos que te faltan con la fórmula (créditos del programa − créditos aprobados) ÷ créditos promedio por periodo, redondeando hacia arriba. Además cubre hasta 1 periodo adicional por rezago en programas técnicos o tecnológicos y hasta 2 en programas profesionales. (Reglamento Operativo v7, art. 10)',
 'cuantos semestres,cuantos periodos,cuanto dura la gratuidad,duracion de la gratuidad,rezago,semestres cubre'),
('¿Puedo tener gratuidad en dos programas a la vez?',
 'No. La gratuidad cubre un solo programa de pregrado; si cursas más de uno, los demás los pagas tú. Si estás en dos, se asigna al de mayor valor neto de matrícula, y para cambiarla debes pedirlo por carta a la institución. (Reglamento Operativo v7, arts. 9 y 12)',
 'dos programas,dos carreras,doble programa,otra carrera al tiempo,doble titulacion'),
('¿Cuándo se pierde la gratuidad?',
 'Se termina al cumplir la duración del beneficio, si accediste con información falsa o documentos adulterados, si pierdes la calidad de estudiante, si obtienes un título profesional universitario o por fallecimiento. En los casos de información falsa o pérdida de la calidad de estudiante puedes retomarla al volver a matricularte, por los periodos que te queden. (Reglamento Operativo v7, art. 15)',
 'pierdo la gratuidad,perder la gratuidad,quitan la gratuidad,terminacion del beneficio,causales de terminacion,se pierde la gratuidad'),
('¿Cómo renuevo la gratuidad?',
 'Debes seguir matriculado en pregrado en una institución pública, no tener título profesional universitario y no tener causales de terminación. UniEspinal reporta tu información en el SNIES y el Ministerio valida la renovación cada periodo. La carta de gratuidad 2026 sirve para asignación o renovación. (Reglamento Operativo v7, art. 13)',
 'renovar la gratuidad,renuevo la gratuidad,renovacion de la gratuidad,renovar gratuidad,renovar mi gratuidad'),
('Soy menor de edad, ¿qué debo presentar?',
 'Además de tu carta, tu padre, madre o acudiente debe diligenciar el formato «Compromiso padre de familia o acudiente» y anexar copia de su cédula. Con ese formato se compromete a pagar la matrícula si no cumples los requisitos. Si el acudiente no es el padre o la madre, debe anexar el documento de custodia o un documento autenticado que lo acredite.',
 'menor de edad,acudiente,padre de familia,soy menor,tarjeta de identidad'),
('¿Qué pasa si no me aprueban la gratuidad?',
 'Al firmar la carta te comprometes a pagar la matrícula financiera del programa antes de terminar el semestre si no cumples los requisitos o si el Ministerio niega el beneficio. Si la información que diste no corresponde a la realidad, también deberás pagar el semestre cursado.',
 'no me aprueban la gratuidad,niegan la gratuidad,no quedo en gratuidad,si no me aprueban,no me sale la gratuidad,me niegan la gratuidad'),
('¿Puedo cambiar de programa sin perder la gratuidad?',
 'Sí. Puedes cambiar de programa o de institución pública sin perder la continuidad, pero los periodos ya financiados se descuentan. Si pasas a un programa más largo se habilitan periodos adicionales y si es más corto se reducen. (Reglamento Operativo v7, art. 14)',
 'cambiar de programa,cambio de programa,cambiar de carrera,cambio de carrera,trasladarme,transferencia'),
('Ya pagué la matrícula, ¿me devuelven el dinero si me asignan la gratuidad?',
 'Sí. Si pagaste con recursos propios la matrícula neta antes de que el Ministerio te asignara la gratuidad, la institución debe reintegrarte el valor completo según sus procedimientos internos. (Reglamento Operativo v7, art. 19)',
 'me devuelven,devolucion,reintegro,ya pague la matricula,reembolso'),
('¿Aplazar el semestre afecta la gratuidad?',
 'No, siempre que conserves la calidad de estudiante según el reglamento de UniEspinal. La renovación no tiene en cuenta las veces que aplaces, pero la duración total del beneficio no cambia. (Reglamento Operativo v7, art. 13)',
 'aplazar,aplazo,aplazamiento,congelar el semestre,congelar'),
('¿La gratuidad aplica para posgrado?',
 'No. La gratuidad es solo para programas de pregrado (técnico profesional, tecnológico o universitario). Los estímulos educativos institucionales de UniEspinal sí pueden solicitarse en pregrado y en posgrado.',
 'posgrado,especializacion,maestria'),
('Si ya tengo un título, ¿puedo recibir la gratuidad?',
 'Si tienes título profesional universitario, no. Si fuiste beneficiario en un programa técnico o tecnológico y terminaste, puedes acceder hasta dos veces más para cursar un programa de un nivel de formación diferente, cumpliendo de nuevo todos los requisitos. (Reglamento Operativo v7, arts. 10 y 11)',
 'ya tengo un titulo,ya soy tecnologo,ya soy tecnico,segunda carrera,profesionalizacion'),
('¿Qué es un estímulo educativo en UniEspinal?',
 'Según el Reglamento Estudiantil (Acuerdo 046 de 2024, art. 101), es un beneficio temporal que la institución otorga sola o en convenio con otras entidades, por acto administrativo, como parte de su política de bienestar, a estudiantes sobresalientes en lo académico, investigativo, institucional, cultural, social, comunitario o deportivo, o con una condición especial.',
 'que es un estimulo,que son los estimulos,definicion de estimulo,que es un estimulo educativo'),
('¿Dónde queda UniEspinal y cómo me comunico?',
 'Institución Universitaria de El Espinal - UniEspinal: Calle 18 Carrera 1, barrio Arkabal, El Espinal, Tolima. Página web: www.uniespinal.edu.co. Correo: info@itfip.edu.co.',
 'donde queda uniespinal,donde queda la universidad,direccion de la universidad,direccion de uniespinal,ubicacion de la universidad,correo de la universidad,pagina web de la universidad,contacto de la universidad'),
('¿A quién va dirigida la carta de solicitud?',
 'Las cartas de solicitud se dirigen al Rector de UniEspinal y llevan el visto bueno del Asesor Jurídico y del Coordinador del G.I.T de Bienestar Universitario.',
 'a quien va dirigida,a quien dirijo,dirigida la carta,nombre del rector,quien es el rector');

INSERT INTO preguntas_frecuentes (pregunta, respuesta, palabras_clave, activa)
SELECT f.pregunta, f.respuesta, f.palabras_clave, TRUE FROM faq_oficial f
WHERE NOT EXISTS (SELECT 1 FROM preguntas_frecuentes p WHERE p.pregunta = f.pregunta);
DROP TEMPORARY TABLE faq_oficial;
