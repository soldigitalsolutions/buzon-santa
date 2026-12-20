import os, time
from flask import Flask, render_template, request, jsonify
from google import genai
from google.genai import types
from google.cloud import firestore

app = Flask(__name__)

MOCK = os.environ.get("MOCK_MODE", "false").lower() == "true"
KEY = os.environ.get("GEMINI_API_KEY")
MODELS = ["gemini-3.8-flash", "gemini-3.8-flash-lite", "gemini-3.5-flash"]
PROMPT = (
    "Eres Santa Claus en el Polo Norte. Responde con calidez, magia navideña, "
    "mencionando tu taller, elfos o renos, en maximo 2 parrafos y cierra con un "
    "deseo para el proximo ano."
)

client = genai.Client(api_key=KEY) if KEY else None

try:
    db = firestore.Client()
except Exception:
    db = None


def guardar_carta(carta, respuesta, modo):
    if not db:
        return
    try:
        db.collection("cartas").add({
            "carta": carta,
            "respuesta": respuesta,
            "modo": modo,
            "fecha": firestore.SERVER_TIMESTAMP,
        })
    except Exception:
        pass


@app.route("/")
def index():
    return render_template("index.html", mock_mode=MOCK)


@app.route("/enviar", methods=["POST"])
def enviar():
    c = ((request.get_json(silent=True) or {}).get("carta") or "").strip()
    if not c:
        return jsonify({"ok": False, "error": "Escribe tu carta."}), 400

    if MOCK:
        time.sleep(3)
        respuesta = (
            "¡Ho, ho, ho! Recibí tu carta en el Polo Norte. Los elfos ya revisan "
            "tu lista y los renos están listos.\n\n"
            "¡Te deseo una Navidad llena de paz y alegría!"
        )
        guardar_carta(c, respuesta, "mock")
        return jsonify({"ok": True, "modo": "mock", "respuesta": respuesta})

    if not client:
        return jsonify({"ok": False, "error": "Falta GEMINI_API_KEY."}), 500

    for m in MODELS:
        try:
            r = client.models.generate_content(
                model=m,
                contents=c,
                config=types.GenerateContentConfig(
                    system_instruction=PROMPT, temperature=0.8
                ),
            )
            guardar_carta(c, r.text, m)
            return jsonify({"ok": True, "modo": m, "respuesta": r.text})
        except Exception:
            pass

    return jsonify({"ok": False, "error": "Problema en el taller."}), 500


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8080)),
        debug=True,
    )