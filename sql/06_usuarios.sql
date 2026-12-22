-- Usuarios de la aplicación. Cambie las dos claves antes de ejecutarlo
-- y ponga las mismas en .env. Ninguno de los dos puede borrar registros.

CREATE USER IF NOT EXISTS 'agente_lectura'@'localhost' IDENTIFIED BY 'CAMBIE_ESTA_CLAVE';
CREATE USER IF NOT EXISTS 'agente_escritura'@'localhost' IDENTIFIED BY 'CAMBIE_ESTA_OTRA_CLAVE';

GRANT SELECT ON agente_uniespinal.* TO 'agente_lectura'@'localhost';
GRANT SELECT ON agente_uniespinal.* TO 'agente_escritura'@'localhost';
GRANT INSERT, UPDATE ON agente_uniespinal.solicitudes TO 'agente_escritura'@'localhost';
GRANT INSERT, UPDATE ON agente_uniespinal.seguimientos TO 'agente_escritura'@'localhost';
GRANT INSERT, UPDATE ON agente_uniespinal.documentos_solicitud TO 'agente_escritura'@'localhost';
GRANT INSERT, UPDATE ON agente_uniespinal.recordatorios TO 'agente_escritura'@'localhost';
GRANT INSERT, UPDATE ON agente_uniespinal.casos TO 'agente_escritura'@'localhost';
GRANT INSERT, UPDATE ON agente_uniespinal.preguntas_frecuentes TO 'agente_escritura'@'localhost';
GRANT INSERT, UPDATE ON agente_uniespinal.preguntas_sin_respuesta TO 'agente_escritura'@'localhost';
GRANT INSERT, UPDATE ON agente_uniespinal.estadisticas TO 'agente_escritura'@'localhost';
GRANT INSERT, UPDATE ON agente_uniespinal.convocatorias TO 'agente_escritura'@'localhost';
