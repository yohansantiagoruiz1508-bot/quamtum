from uuid import uuid4

from app.database import get_db
from app.services.ai_service import answer_physics_general, build_local_answer, improve_answer_with_groq
from app.services.physics_service import is_physics_question
from app.services.search_service import get_best_match, search_knowledge


OUT_OF_SCOPE_MESSAGE = (
    "Este tutor esta configurado solo para temas de fisica. "
    "Puedo ayudarte con formulas, ejercicios, conceptos, unidades y problemas relacionados con fisica."
)

NO_LOCAL_RESULT_MESSAGE = (
    "El tema pertenece a fisica, pero aun no esta registrado con suficiente detalle en la base. "
    "Agrega ese contenido desde el panel de conocimiento para mejorar la respuesta local."
)


def save_message(conversation_id, role, content, topic="", confidence=0):
    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO chat_messages (conversation_id, role, content, topic, confidence)
        VALUES (?, ?, ?, ?, ?)
        """,
        (conversation_id, role, content, topic, confidence),
    )
    db.commit()
    return cursor.lastrowid


def build_graph_payload(question, topic=""):
    text = f"{question} {topic}".lower()
    wants_graph = any(term in text for term in ["grafica", "gráfica", "desmos", "plano", "curva"])
    if not wants_graph:
        return None

    if "mruv" in text or "aceleracion" in text or "aceleración" in text:
        return {
            "title": "Movimiento uniformemente variado",
            "xLabel": "tiempo (s)",
            "yLabel": "posición (m)",
            "points": [{"x": x, "y": 0.5 * 2 * x * x} for x in range(0, 11)],
        }
    if "hooke" in text or "resorte" in text:
        return {
            "title": "Ley de Hooke",
            "xLabel": "deformación (m)",
            "yLabel": "fuerza (N)",
            "points": [{"x": x / 100, "y": 200 * (x / 100)} for x in range(0, 11)],
        }
    if "ohm" in text or "voltaje" in text or "corriente" in text:
        return {
            "title": "Ley de Ohm",
            "xLabel": "corriente (A)",
            "yLabel": "voltaje (V)",
            "points": [{"x": x, "y": 4 * x} for x in range(0, 11)],
        }
    if "energia cinetica" in text or "energía cinética" in text:
        return {
            "title": "Energía cinética",
            "xLabel": "velocidad (m/s)",
            "yLabel": "energía (J)",
            "points": [{"x": x, "y": 0.5 * 2 * x * x} for x in range(0, 11)],
        }
    return {
        "title": "Movimiento rectilíneo uniforme",
        "xLabel": "tiempo (s)",
        "yLabel": "posición (m)",
        "points": [{"x": x, "y": 2 * x} for x in range(0, 11)],
    }


def answer_question(question, conversation_id=None):
    conversation_id = conversation_id or str(uuid4())
    save_message(conversation_id, "user", question)

    if not is_physics_question(question):
        message_id = save_message(conversation_id, "assistant", OUT_OF_SCOPE_MESSAGE, confidence=1)
        return {
            "conversation_id": conversation_id,
            "message_id": message_id,
            "answer": OUT_OF_SCOPE_MESSAGE,
            "topic": "Solo fisica",
            "examples": [],
            "graph": None,
        }

    best_match, alternatives = get_best_match(question)
    if not best_match or best_match["score"] < 0.12:
        generated_answer = answer_physics_general(question)
        final_answer = generated_answer or NO_LOCAL_RESULT_MESSAGE
        message_id = save_message(
            conversation_id,
            "assistant",
            final_answer,
            topic="Fisica general",
            confidence=0.82,
        )
        return {
            "conversation_id": conversation_id,
            "message_id": message_id,
            "answer": final_answer,
            "topic": "Fisica general",
            "examples": [],
            "graph": build_graph_payload(question, "Fisica general"),
        }

    ai_answer = improve_answer_with_groq(question, best_match)
    final_answer = ai_answer or build_local_answer(best_match)
    confidence = max(0.82, best_match["score"])
    message_id = save_message(
        conversation_id,
        "assistant",
        final_answer,
        topic=best_match["topic_name"],
        confidence=confidence,
    )

    return {
        "conversation_id": conversation_id,
        "message_id": message_id,
        "answer": final_answer,
        "confidence": confidence,
        "topic": best_match["topic_name"],
        "examples": [
            {
                "topic": item["topic_name"],
                "question": item["question"],
                "example": item["example"],
                "formula": item["formula"],
            }
            for item in [best_match, *alternatives]
            if item.get("example") or item.get("formula")
        ],
        "graph": build_graph_payload(question, best_match["topic_name"]),
    }


def get_conversation_history(conversation_id):
    rows = get_db().execute(
        """
        SELECT id, role, content, topic, confidence, created_at
        FROM chat_messages
        WHERE conversation_id = ?
        ORDER BY id ASC
        """,
        (conversation_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def get_recent_conversations(limit=12):
    rows = get_db().execute(
        """
        SELECT
            conversation_id,
            MAX(created_at) AS last_message_at,
            COUNT(*) AS message_count
        FROM chat_messages
        GROUP BY conversation_id
        ORDER BY last_message_at DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [dict(row) for row in rows]


def search_public(query):
    return search_knowledge(query, limit=6)
