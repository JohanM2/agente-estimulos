# Agente de estímulos

Asistente en español para que los estudiantes de UniEspinal consulten los estímulos educativos de Bienestar, revisen si cumplen los requisitos, radiquen su solicitud y le hagan seguimiento. Incluye un panel para que Bienestar atienda las solicitudes.

> Prototipo académico. No es un canal oficial de la institución y la información puede haber cambiado.

![Chat](docs/capturas/radicar.png)

## Qué hace

**Chat del estudiante**

- Muestra los estímulos, sus requisitos, documentos y fechas.
- Dice a cuáles puede aplicar según los datos que declara.
- Radica la solicitud paso a paso y entrega un número de radicado.
- Consulta el estado con el documento y el radicado.
- Registra casos particulares y responde preguntas frecuentes.

**Panel de Bienestar**

- Solicitudes con sus documentos, estados y observaciones.
- Convocatorias, casos y preguntas frecuentes.
- Preguntas que el agente no supo responder.
- Reportes y descarga para Excel.

![Panel](docs/capturas/panel.png)

## Cómo funciona

El modelo de lenguaje solo ayuda a entender lo que se pregunta. Los requisitos, las fechas y la elegibilidad salen de la base de datos y de reglas en el código, para que el modelo no los invente.

1. Las reglas intentan reconocer la consulta.
2. Si no alcanza, un modelo local (Ollama) la clasifica.
3. El código busca los datos en MySQL, evalúa los requisitos y arma la respuesta.

Los datos personales de una solicitud no se envían al modelo. Si Ollama no está disponible, el agente sigue atendiendo lo que reconocen las reglas.

## Tecnologías

Python, Flask, MySQL, Ollama (`llama3.2:3b`), HTML, CSS y JavaScript.

## Archivos

| Archivo | Contenido |
|---|---|
| `app.py` | Servidor web, API del chat y panel |
| `agente.py` | Interpretación de la consulta y evaluación de requisitos |
| `flujos.py` | Trámites de varios pasos: radicar, consultar y registrar casos |
| `datos.py` | Acceso a MySQL |
| `recordatorios.py` | Avisos por correo |
| `exportar_json.py` | Exporta el catálogo a JSON |
| `pruebas.py` | Pruebas con datos simulados |
| `sql/` | Tablas, datos y usuarios de MySQL |

## Cómo ejecutarlo

Necesita Python 3.10 o superior, MySQL 8 y [Ollama](https://ollama.com).

1. En MySQL, como administrador, ejecute en orden los archivos de `sql/`. En `06_usuarios.sql` cambie antes las dos claves.
2. Copie `.env.example` como `.env` y ponga esas mismas claves, un `SECRET_KEY` y la clave del panel. El `SECRET_KEY` se genera así:

   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

3. Instale y ejecute:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ollama pull llama3.2:3b
   python app.py
   ```

   En Linux o macOS se activa con `source .venv/bin/activate`.

El chat queda en <http://127.0.0.1:5000> y el panel en <http://127.0.0.1:5000/panel>.

## Pruebas

```bash
python -m unittest pruebas -v
```

Son 62 pruebas y no necesitan MySQL ni Ollama.

## Autor

Johan Matallana
