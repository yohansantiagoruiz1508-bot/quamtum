from functools import wraps

from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for

from app.database import get_db
from app.services.auth_service import create_user, find_user_by_id, verify_user
from app.services.chat_service import (
    answer_question,
    get_conversation_history,
    get_recent_conversations,
    search_public,
)
from app.services.physics_service import is_physics_question


bp = Blueprint("main", __name__)


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return find_user_by_id(user_id)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user():
            if request.path.startswith("/api/"):
                return jsonify({"ok": False, "error": "Debes iniciar sesion para usar esta funcion."}), 401
            return redirect(url_for("main.login_page"))
        return view(*args, **kwargs)

    return wrapped


@bp.get("/")
def index():
    return render_template("index.html")


@bp.get("/login")
def login_page():
    return render_template("login.html")


@bp.get("/admin")
@login_required
def admin():
    return render_template("admin.html")


@bp.get("/api/status")
def status():
    db = get_db()
    topics = db.execute("SELECT COUNT(*) AS total FROM topics").fetchone()["total"]
    items = db.execute("SELECT COUNT(*) AS total FROM knowledge_items").fetchone()["total"]
    conversations = db.execute(
        "SELECT COUNT(DISTINCT conversation_id) AS total FROM chat_messages"
    ).fetchone()["total"]
    return jsonify(
        {
            "ok": True,
            "service": "Chatbot de Fisica",
            "database": "SQLite",
            "topics": topics,
            "knowledge_items": items,
            "conversations": conversations,
            "user": current_user(),
        }
    )


@bp.get("/api/auth/status")
def auth_status():
    return jsonify({"ok": True, "user": current_user()})


@bp.post("/api/auth/register")
def register():
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""

    if len(name) < 2 or "@" not in email or len(password) < 6:
        return jsonify(
            {
                "ok": False,
                "error": "Ingresa nombre, correo valido y una contrasena de minimo 6 caracteres.",
            }
        ), 400

    try:
        user_id = create_user(name, email, password)
    except Exception:
        return jsonify({"ok": False, "error": "Ese correo ya esta registrado."}), 400

    session["user_id"] = user_id
    return jsonify({"ok": True, "user": current_user()})


@bp.post("/api/auth/login")
def login():
    payload = request.get_json(silent=True) or {}
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""
    user = verify_user(email, password)
    if not user:
        return jsonify({"ok": False, "error": "Correo o contrasena incorrectos."}), 401
    session["user_id"] = user["id"]
    return jsonify({"ok": True, "user": user})


@bp.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify({"ok": True})


def build_attachment_context(files):
    notes = []
    for uploaded in files:
        if not uploaded or not uploaded.filename:
            continue
        filename = uploaded.filename
        content_type = uploaded.mimetype or "archivo"
        if content_type.startswith("text/") or filename.lower().endswith((".txt", ".csv", ".md")):
            raw = uploaded.read(6000)
            text = raw.decode("utf-8", errors="ignore").strip()
            if text:
                notes.append(f"Contenido del archivo {filename}:\n{text[:4000]}")
            else:
                notes.append(f"Archivo recibido: {filename}.")
        elif content_type.startswith("image/"):
            notes.append(
                f"Imagen recibida: {filename}. El sistema puede registrarla como material de apoyo, "
                "pero la pregunta debe describir el ejercicio o concepto de fisica que aparece en la imagen."
            )
        else:
            notes.append(f"Archivo recibido: {filename} ({content_type}).")
    return "\n\n".join(notes)


@bp.post("/api/chat")
def chat():
    if request.content_type and request.content_type.startswith("multipart/form-data"):
        question = (request.form.get("message") or "").strip()
        conversation_id = (request.form.get("conversation_id") or "").strip() or None
        attachment_context = build_attachment_context(request.files.getlist("files"))
    else:
        payload = request.get_json(silent=True) or {}
        question = (payload.get("message") or "").strip()
        conversation_id = (payload.get("conversation_id") or "").strip() or None
        attachment_context = ""

    if not question and not attachment_context:
        return jsonify({"ok": False, "error": "Escribe una pregunta para continuar."}), 400

    if attachment_context:
        question = "\n\n".join(part for part in [question, attachment_context] if part)

    response = answer_question(question, conversation_id)
    return jsonify({"ok": True, **response})


@bp.get("/api/search")
def search():
    query = (request.args.get("q") or "").strip()
    if not query:
        return jsonify({"ok": False, "error": "El parametro q es obligatorio."}), 400
    return jsonify({"ok": True, "results": search_public(query)})


@bp.get("/api/topics")
def topics():
    rows = get_db().execute(
        """
        SELECT
            topics.id,
            topics.name,
            topics.description,
            COUNT(knowledge_items.id) AS items
        FROM topics
        LEFT JOIN knowledge_items ON knowledge_items.topic_id = topics.id
        GROUP BY topics.id
        ORDER BY topics.name
        """
    ).fetchall()
    return jsonify({"ok": True, "topics": [dict(row) for row in rows]})


@bp.get("/api/history")
def history():
    conversation_id = (request.args.get("conversation_id") or "").strip()
    if conversation_id:
        return jsonify(
            {
                "ok": True,
                "conversation_id": conversation_id,
                "messages": get_conversation_history(conversation_id),
            }
        )
    return jsonify({"ok": True, "conversations": get_recent_conversations()})


@bp.delete("/api/history")
def clear_history():
    conversation_id = (request.args.get("conversation_id") or "").strip()
    db = get_db()
    if conversation_id:
        db.execute("DELETE FROM feedback WHERE conversation_id = ?", (conversation_id,))
        db.execute("DELETE FROM chat_messages WHERE conversation_id = ?", (conversation_id,))
    else:
        db.execute("DELETE FROM feedback")
        db.execute("DELETE FROM chat_messages")
    db.commit()
    return jsonify({"ok": True})


@bp.post("/api/feedback")
def feedback():
    payload = request.get_json(silent=True) or {}
    rating = payload.get("rating")
    conversation_id = (payload.get("conversation_id") or "").strip()
    message_id = payload.get("message_id")
    comment = (payload.get("comment") or "").strip()

    if rating not in {"positive", "negative"}:
        return jsonify({"ok": False, "error": "rating debe ser positive o negative."}), 400
    if not conversation_id:
        return jsonify({"ok": False, "error": "conversation_id es obligatorio."}), 400

    db = get_db()
    db.execute(
        """
        INSERT INTO feedback (message_id, conversation_id, rating, comment)
        VALUES (?, ?, ?, ?)
        """,
        (message_id, conversation_id, rating, comment),
    )
    db.commit()
    return jsonify({"ok": True, "message": "Gracias por la retroalimentacion."})


@bp.get("/api/admin/knowledge")
@login_required
def list_knowledge():
    rows = get_db().execute(
        """
        SELECT
            knowledge_items.id,
            topics.name AS topic,
            knowledge_items.question,
            knowledge_items.answer,
            knowledge_items.formula,
            knowledge_items.example,
            knowledge_items.keywords,
            knowledge_items.updated_at
        FROM knowledge_items
        JOIN topics ON topics.id = knowledge_items.topic_id
        ORDER BY knowledge_items.updated_at DESC
        """
    ).fetchall()
    return jsonify({"ok": True, "items": [dict(row) for row in rows]})


@bp.post("/api/admin/knowledge")
@login_required
def create_knowledge():
    payload = request.get_json(silent=True) or {}
    topic_name = (payload.get("topic") or "").strip()
    question = (payload.get("question") or "").strip()
    answer = (payload.get("answer") or "").strip()
    formula = (payload.get("formula") or "").strip()
    example = (payload.get("example") or "").strip()
    keywords = (payload.get("keywords") or "").strip()

    if not topic_name or not question or not answer:
        return jsonify({"ok": False, "error": "Tema, pregunta y respuesta son obligatorios."}), 400
    if not is_physics_question(" ".join([topic_name, question, answer, formula, example, keywords])):
        return jsonify({"ok": False, "error": "Solo se pueden registrar temas relacionados con fisica."}), 400

    db = get_db()
    db.execute(
        "INSERT OR IGNORE INTO topics (name, description) VALUES (?, ?)",
        (topic_name, "Tema agregado desde el panel de administracion."),
    )
    topic = db.execute("SELECT id FROM topics WHERE name = ?", (topic_name,)).fetchone()
    cursor = db.execute(
        """
        INSERT INTO knowledge_items
            (topic_id, question, answer, formula, example, keywords)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (topic["id"], question, answer, formula, example, keywords),
    )
    db.commit()
    return jsonify({"ok": True, "id": cursor.lastrowid})


@bp.delete("/api/admin/knowledge/<int:item_id>")
@login_required
def delete_knowledge(item_id):
    db = get_db()
    db.execute("DELETE FROM knowledge_items WHERE id = ?", (item_id,))
    db.commit()
    return jsonify({"ok": True})
