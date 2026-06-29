# Quantum

Aplicacion web academica para responder consultas de fisica a partir de una base de conocimiento propia. Incluye chat, historial, favoritos, panel de administracion y registro de cuenta para agregar nuevos temas.

## Caracteristicas

- Interfaz oscura profesional.
- Respuestas limitadas a temas de fisica.
- Base de datos SQLite con temas, preguntas, respuestas, formulas y ejemplos.
- Panel para agregar contenido protegido por inicio de sesion.
- Historial de conversaciones.
- Favoritos guardados en el navegador.
- Validacion para evitar registrar temas que no sean de fisica.
- Borrado de historial desde la interfaz.
- Perfil de cuenta visible desde el chat.
- Adjuntar imagenes o archivos como material de apoyo.
- Graficas integradas para relaciones comunes de fisica.

## Instalacion

```bash
cd chatbot_fisica_profesional
python -m venv .venv
```

En Windows PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\activate
```

En Linux o Mac:

```bash
source .venv/bin/activate
```

Luego instala y ejecuta:

```bash
pip install -r requirements.txt
python run.py
```

Abre el sistema en:

```text
http://127.0.0.1:5000
```

Panel para agregar temas:

```text
http://127.0.0.1:5000/admin
```

Si no has iniciado sesion, el sistema te enviara primero a:

```text
http://127.0.0.1:5000/login
```

## Rutas principales

| Metodo | Ruta | Funcion |
|---|---|---|
| POST | `/api/chat` | Responder preguntas de fisica |
| GET | `/api/topics` | Listar temas registrados |
| GET | `/api/history` | Consultar historial |
| DELETE | `/api/history` | Borrar historial |
| POST | `/api/feedback` | Guardar valoracion |
| POST | `/api/auth/register` | Registrar cuenta |
| POST | `/api/auth/login` | Iniciar sesion |
| POST | `/api/auth/logout` | Cerrar sesion |
| POST | `/api/admin/knowledge` | Agregar tema protegido |
| DELETE | `/api/admin/knowledge/<id>` | Eliminar tema protegido |

## Seguridad

El archivo `.env` no debe compartirse. Usa `.env.example` como plantilla y cambia `SECRET_KEY` en tu computadora.
