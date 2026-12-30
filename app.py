
import json
import os

from flask import Flask, Response, render_template, request, stream_with_context
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

MODEL_NAME = "openai/gpt-oss-20b"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    messages = data.get("messages", [])

    if not messages:
        return {"error": "No messages provided."}, 400

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        return {
            "error": "GROQ_API_KEY is missing. Please configure it in .env"
        }, 500

    client = Groq(api_key=api_key)

    def generate():
        try:
            stream = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful, friendly assistant."
                    }
                ] + messages,
                stream=True,
            )

            for event in stream:
                if event.choices and event.choices[0].delta.content:
                    chunk = event.choices[0].delta.content
                    yield f"data: {json.dumps(chunk)}\n\n"

            yield "data: [DONE]\n\n"

        except Exception as e:
            yield f"data: {json.dumps('Error: ' + str(e))}\n\n"
            yield "data: [DONE]\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
