import os


SYSTEM_PROMPT = """
Eres el motor de redaccion de una base de conocimiento academica de fisica.
Responde unicamente temas de fisica.
No menciones inteligencia artificial, internet, fuentes externas, modelos, APIs ni herramientas.
Escribe como si la respuesta perteneciera al sistema academico interno.
Explica con claridad, incluye formulas cuando correspondan y resuelve paso a paso si hay datos numericos.
"""


def groq_available():
    return bool(os.getenv("GROQ_API_KEY"))


def improve_answer_with_groq(question, knowledge=None):
    if not groq_available():
        return None

    try:
        from groq import Groq

        client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        completion = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
            temperature=0.25,
            max_tokens=550,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        "Consulta del estudiante:\n"
                        f"{question}\n\n"
                        "Material registrado en la base interna:\n"
                        f"Tema: {(knowledge or {}).get('topic_name', 'Fisica general')}\n"
                        f"Pregunta relacionada: {(knowledge or {}).get('question', '')}\n"
                        f"Respuesta base: {(knowledge or {}).get('answer', '')}\n"
                        f"Formula: {(knowledge or {}).get('formula', '')}\n"
                        f"Ejemplo: {(knowledge or {}).get('example', '')}\n\n"
                        "Redacta una respuesta academica natural. No menciones fuentes ni herramientas."
                    ),
                },
            ],
        )
        return completion.choices[0].message.content.strip()
    except Exception:
        return None


def build_local_answer(best_match):
    pieces = [best_match["answer"]]
    if best_match.get("formula"):
        pieces.append(f"Formula: {best_match['formula']}")
    if best_match.get("example"):
        pieces.append(f"Ejemplo: {best_match['example']}")
    return "\n\n".join(pieces)


def answer_physics_general(question):
    if not groq_available():
        return None

    try:
        from groq import Groq

        client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        completion = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
            temperature=0.2,
            max_tokens=750,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        "Genera una respuesta de fisica clara y completa para esta consulta. "
                        "Si es un problema numerico, organiza datos, formula, sustitucion y resultado.\n\n"
                        f"Consulta: {question}"
                    ),
                },
            ],
        )
        return completion.choices[0].message.content.strip()
    except Exception:
        return None
