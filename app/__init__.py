import os

from flask import Flask

from .database import close_db, init_database
from .routes import bp


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        DATABASE=app.instance_path + "/chatbot.db",
        JSON_SORT_KEYS=False,
        SECRET_KEY=os.getenv("SECRET_KEY", "cambia-esta-clave-en-produccion"),
    )

    app.teardown_appcontext(close_db)
    app.register_blueprint(bp)

    with app.app_context():
        init_database()

    return app
