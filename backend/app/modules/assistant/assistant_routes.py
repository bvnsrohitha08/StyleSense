"""Public Flask routes for the fashion assistant."""

from flask import Blueprint
from flask_jwt_extended import jwt_required

from app.modules.assistant.assistant_controller import chat

assistant_blueprint = Blueprint("assistant", __name__, url_prefix="/api/assistant")
assistant_blueprint.add_url_rule("/chat", view_func=jwt_required()(chat), methods=["POST"])
