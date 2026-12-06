"""Flask application factory."""

from flask import Flask
from flask_cors import CORS

from app.config.settings import Settings
from app.extensions import jwt
from app.modules.assistant.assistant_routes import assistant_blueprint


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Settings)
    jwt.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": app.config["CLIENT_URL"]}})
    app.register_blueprint(assistant_blueprint)
    return app
