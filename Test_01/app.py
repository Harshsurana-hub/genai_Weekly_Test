import json
from pathlib import Path
from flask import Flask, jsonify, render_template, request

import config
from rag import answer, _get_collection

app = Flask(__name__)

QUESTIONS_PATH = Path(config.BASE_DIR) / "questions.json"


def _load_questions():
    if QUESTIONS_PATH.exists():
        return json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    return []


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/info")
def api_info():
    try:
        collection = _get_collection()
        chunk_count = collection.count()
    except Exception:
        chunk_count = 0

    return jsonify(
        {
            "pdf_name": Path(config.PDF_PATH).name,
            "chunk_count": chunk_count,
            "collection": config.CHROMA_COLLECTION,
            "provider": config.LLM_PROVIDER,
            "model": config.GEMINI_MODEL if config.LLM_PROVIDER == "gemini" else config.OPENAI_MODEL,
            "questions": _load_questions(),
        }
    )


@app.route("/api/ask", methods=["POST"])
def api_ask():
    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()
    if not question:
        return jsonify({"error": "Question is required."}), 400

    try:
        result = answer(question)
        return jsonify(result)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/eval", methods=["POST"])
def api_eval():
    questions = _load_questions()
    if not questions:
        return jsonify({"error": "questions.json not found."}), 404

    results = []
    for item in questions:
        qid = item.get("id", "")
        q = item.get("question", "")
        res = answer(q)
        results.append({"id": qid, "question": q, **res})
    return jsonify({"results": results})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
