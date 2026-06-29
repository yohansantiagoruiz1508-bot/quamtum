from werkzeug.security import check_password_hash, generate_password_hash

from app.database import get_db


def create_user(name, email, password):
    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO users (name, email, password_hash)
        VALUES (?, ?, ?)
        """,
        (name.strip(), email.strip().lower(), generate_password_hash(password)),
    )
    db.commit()
    return cursor.lastrowid


def find_user_by_email(email):
    row = get_db().execute(
        "SELECT id, name, email, password_hash FROM users WHERE email = ?",
        (email.strip().lower(),),
    ).fetchone()
    return dict(row) if row else None


def find_user_by_id(user_id):
    row = get_db().execute(
        "SELECT id, name, email FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    return dict(row) if row else None


def verify_user(email, password):
    user = find_user_by_email(email)
    if not user or not check_password_hash(user["password_hash"], password):
        return None
    return {"id": user["id"], "name": user["name"], "email": user["email"]}
