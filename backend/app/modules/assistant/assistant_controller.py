"""Request validation and response handling for the assistant route."""

from flask import jsonify, request

from app.services.ai_client_service import AIServiceError, request_fashion_chat

MAX_MESSAGE_CHARS = 4000
MAX_HISTORY_MESSAGES = 12


def chat():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400

    message = body.get("message")
    history = body.get("history", [])
    if not isinstance(message, str) or not message.strip():
        return jsonify({"error": "message must be a non-empty string"}), 400
    if len(message) > MAX_MESSAGE_CHARS:
        return jsonify({"error": "message exceeds the maximum length"}), 400
    if not isinstance(history, list) or len(history) > MAX_HISTORY_MESSAGES:
        return jsonify({"error": "history must contain at most 12 turns"}), 400

    normalized_history = []
    for turn in history:
        if not isinstance(turn, dict):
            return jsonify({"error": "each history turn must be an object"}), 400
        role = turn.get("role")
        content = turn.get("content")
        if role not in {"user", "assistant"}:
            return jsonify({"error": "history roles must be user or assistant"}), 400
        if not isinstance(content, str) or not content.strip() or len(content) > MAX_MESSAGE_CHARS:
            return jsonify({"error": "history content is invalid"}), 400
        normalized_history.append({"role": role, "content": content})

    payload = {"message": message.strip(), "history": normalized_history}
    try:
        result = request_fashion_chat(payload)
    except AIServiceError:
        return jsonify({"error": "Fashion assistant is temporarily unavailable"}), 502

    return jsonify(result), 200
