import os
from flask import Flask, request, jsonify
from openai import OpenAI

app = Flask(__name__)

# Load API key from Render Environment Variables
api_key = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=api_key) if api_key else None


@app.route("/", methods=["GET"])
def home():
    return "AI Assistant Backend is running!", 200


@app.route("/ask", methods=["POST"])
def ask():
    try:
        # Check API key
        if client is None:
            return jsonify({
                "error": "OPENAI_API_KEY is not configured"
            }), 500

        # Get JSON data
        data = request.get_json(silent=True)

        if not data:
            return jsonify({
                "error": "Invalid JSON request"
            }), 400

        # Get user's question
        question = data.get("text", "").strip()

        if not question:
            return jsonify({
                "error": "Text is empty"
            }), 400

        # Send question to AI
        response = client.responses.create(
            model="gpt-5.5",
            input=question
        )

        answer = response.output_text

        # Send AI response
        return jsonify({
            "reply": answer
        }), 200

    except Exception:
        app.logger.exception("AI request failed")

        return jsonify({
            "error": "AI request failed. Check Render logs."
        }), 500


if __name__ == "main":
    app.run(host="0.0.0.0", port=10000)
