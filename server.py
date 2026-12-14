import os
import io
import json
import base64
import wave

from flask import Flask, request, jsonify, Response
from google import genai
from google.genai import types

app = Flask(__name__)

# ================= GEMINI SETTINGS =================

API_KEY = os.environ.get("GEMINI_API_KEY")

# Audio understanding and answer generation
CHAT_MODEL = "gemini-3.8-flash"

# Text-to-speech
TTS_MODEL = "gemini-3.8-flash-tts"

client = None

if API_KEY:
    client = genai.Client(
        api_key=API_KEY,
        http_options={"api_version": "v1beta"}
    )


# ================= HOME / HEALTH =================

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "ESP32 Gemini Assistant backend is running",
        "api_key_configured": client is not None
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "OK",
        "gemini_connected": client is not None
    })


# ================= AUDIO QUESTION =================

@app.route("/ask", methods=["POST"])
def ask():

    if client is None:
        return jsonify({"error": "GEMINI_API_KEY is missing"}), 500

    try:
        # ESP32 sends raw 16-bit PCM audio
        audio_bytes = request.get_data()

        if not audio_bytes:
            return jsonify({"error": "No audio received"}), 400

        if len(audio_bytes) % 2 != 0:
            return jsonify({"error": "Invalid 16-bit PCM audio length"}), 400

        if len(audio_bytes) > 500000:
            return jsonify({"error": "Audio is too large"}), 413

        # Interpret audio and generate an answer
        audio_part = types.Part.from_bytes(
            data=audio_bytes,
            mime_type="audio/pcm"
        )

        prompt = """
        Listen carefully to the supplied audio recording.

        First, transcribe exactly what the user said.
        Then answer the user's question helpfully and clearly.

        Return ONLY valid JSON in this format:
        {
            "text": "The user's recognized question",
            "answer": "Your answer to the question"
        }

        If the recording contains no understandable speech,
        set text to an empty string and explain that the speech
        could not be understood in answer.
        """

        result = client.models.generate_content(
            model=CHAT_MODEL,
            contents=[audio_part, prompt]
        )

        raw_text = result.text or ""

        # Extract JSON safely
        start = raw_text.find("{")
        end = raw_text.rfind("}")

        if start == -1 or end == -1:
            raise ValueError("Gemini did not return the expected JSON")

        data = json.loads(raw_text[start:end + 1])

        question = str(data.get("text", "")).strip()
        answer = str(data.get("answer", "")).strip()

        if not answer:
            answer = "Sorry, I could not generate an answer."

        return jsonify({
            "text": question,
            "answer": answer
        })

    except Exception as e:
        app.logger.exception("Error in /ask")
        return jsonify({"error": str(e)}), 500


# ================= TEXT TO SPEECH =================

@app.route("/tts", methods=["POST"])
def tts():

    if client is None:
        return jsonify({"error": "GEMINI_API_KEY is missing"}), 500

    try:
        body = request.get_json(silent=True) or {}
        text_to_speak = str(body.get("text", "")).strip()

        if not text_to_speak:
            return jsonify({"error": "No text provided"}), 400

        if len(text_to_speak) > 4000:
            return jsonify({"error": "Text is too long"}), 413

        # Generate speech using Gemini TTS
        result = client.interactions.create(
            model=TTS_MODEL,
            input=[{
                "type": "user_input","content": [{
                    "type": "text",
                    "text": text_to_speak
                }]
            }],
            response_format={"type": "audio"},
            generation_config={
                "speech_config": [
                    {"voice": "Kore"}
                ]
            }
        )

        if not result.output_audio or not result.output_audio.data:
            raise ValueError("Gemini returned no audio")

        # Decode the generated WAV file
        wav_bytes = base64.b64decode(result.output_audio.data)

        # Extract raw PCM from WAV
        with wave.open(io.BytesIO(wav_bytes), "rb") as wav_file:

            channels = wav_file.getnchannels()
            sample_width = wav_file.getsampwidth()
            sample_rate = wav_file.getframerate()

            if channels != 1 or sample_width != 2 or sample_rate != 24000:
                raise ValueError(
                    "Unexpected TTS audio format: "
                    f"{channels} channels, {sample_width * 8} bits, "
                    f"{sample_rate} Hz"
                )

            pcm_audio = wav_file.readframes(
                wav_file.getnframes()
            )

        return Response(
            pcm_audio,
            status=200,
            mimetype="application/octet-stream",
            headers={
                "X-Audio-Sample-Rate": "24000",
                "X-Audio-Bits": "16",
                "X-Audio-Channels": "1"
            }
        )

    except Exception as e:
        app.logger.exception("Error in /tts")
        return jsonify({"error": str(e)}), 500


# ================= START =================

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
