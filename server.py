import os
from flask import Flask, request, jsonify
from google import genai

app = Flask(__name__)

# Connect to Gemini
client = genai.Client(
    api_key=os.environ.get("GEMINI_API_KEY")
)

# Home route
@app.route("/", methods=["GET"])
def home():
    return "Gemini Voice Assistant is running!"

# AI question route
@app.route("/ask", methods=["POST"])
def ask():
    try:
        data = request.get_json(silent=True) or {}

        question = data.get("text") or data.get("question")

        if not question:
            return jsonify({
                "error": "No question received"
            }), 400

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=question
        )

        return jsonify({
            "answer": response.text
        })

    except Exception as e:
        print("Gemini Error:", str(e))

        return jsonify({
            "error": str(e)
        }), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
