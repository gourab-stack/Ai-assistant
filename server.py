from flask import Flask, request, jsonify
import os

app = Flask(__name__)

@app.route("/")
def home():
    return "AI Assistant Backend is running!"

@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    question = data.get("text", "")

    if not question:
        return jsonify({"error": "No text provided"}), 400

    # AI processing will be connected here
    return jsonify({
        "reply": "Your backend received: " + question
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)