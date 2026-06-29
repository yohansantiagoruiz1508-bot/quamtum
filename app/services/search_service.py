import math
import re
import unicodedata
from collections import Counter

from app.database import get_db


STOPWORDS = {
    "a", "al", "con", "como", "cual", "cuando", "de", "del", "el", "en",
    "es", "esta", "la", "las", "lo", "los", "me", "para", "por", "que",
    "se", "si", "un", "una", "y"
}


def normalize_text(text):
    normalized = unicodedata.normalize("NFKD", text.lower())
    without_accents = "".join(char for char in normalized if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9\s]", " ", without_accents)


def tokenize(text):
    return [
        token
        for token in normalize_text(text).split()
        if len(token) > 1 and token not in STOPWORDS
    ]


def cosine_similarity(left, right):
    common = set(left) & set(right)
    numerator = sum(left[token] * right[token] for token in common)
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    if not left_norm or not right_norm:
        return 0
    return numerator / (left_norm * right_norm)


def build_document(item):
    return " ".join(
        [
            item["question"],
            item["answer"],
            item["formula"],
            item["example"],
            item["keywords"],
            item["topic_name"],
        ]
    )


def get_knowledge_items():
    rows = get_db().execute(
        """
        SELECT
            knowledge_items.id,
            knowledge_items.question,
            knowledge_items.answer,
            knowledge_items.formula,
            knowledge_items.example,
            knowledge_items.keywords,
            topics.name AS topic_name
        FROM knowledge_items
        JOIN topics ON topics.id = knowledge_items.topic_id
        ORDER BY knowledge_items.updated_at DESC
        """
    ).fetchall()
    return [dict(row) for row in rows]


def search_knowledge(query, limit=5):
    query_tokens = Counter(tokenize(query))
    items = get_knowledge_items()
    scored = []

    for item in items:
        document_tokens = Counter(tokenize(build_document(item)))
        score = cosine_similarity(query_tokens, document_tokens)
        if score > 0:
            scored.append({**item, "score": round(score, 4)})

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:limit]


def get_best_match(query):
    results = search_knowledge(query, limit=3)
    if not results:
        return None, []
    return results[0], results[1:]
