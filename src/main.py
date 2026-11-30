from flask import Flask

from src.api import api_v1
from src.dependencies import Container
from src.exceptions import register_error_handlers


def create_app() -> Flask:
    app: Flask = Flask(__name__, static_folder=None)
    app.container = Container()

    register_error_handlers(app)

    app.register_blueprint(api_v1)

    return app


app: Flask = create_app()
