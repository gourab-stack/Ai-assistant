from flask import Flask, request, jsonify
from openai import OpenAI
import os

app = Flask(__name__)

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

@app.route("/")
def home():
    return "AI Assistant Backend is running!"

@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    question = data.get("text", "").strip()

    if not question:
        return jsonify({"error": "No text provided"}), 400

    try:
        response = client.responses.create(
            model="gpt-5.5",
            input=question,
            max_output_tokens=300
        )

        return jsonify({"reply": response.output_text})

   except Exception:
    app.logger.exception("AI request failed")
    return jsonify({"error": "AI request failed. Check server logs."}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
