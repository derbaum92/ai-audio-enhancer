# -*- coding: utf-8 -*-
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import os, tempfile, uuid
from procesadores import cargar_audio, guardar_audio, procesar_cadena

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

@app.route("/", methods=["GET"])
def index():
    return jsonify({"status": "AI Audio Enhancer API v1.0", "online": True})

@app.route("/procesar", methods=["POST"])
def procesar():
    if "audio" not in request.files:
        return jsonify({"error": "No se envio archivo de audio"}), 400

    archivo = request.files["audio"]
    fmt     = request.form.get("formato", "wav")

    # Parametros de procesamiento
    params = {
        "ruido":       float(request.form.get("ruido", 75)),
        "reverb":      float(request.form.get("reverb", 40)),
        "autotune":    request.form.get("autotune", "false") == "true",
        "escala":      request.form.get("escala", "Mayor"),
        "vel_at":      float(request.form.get("vel_at", 80)),
        "eq_voz":      request.form.get("eq_voz", "true") == "true",
        "presencia":   float(request.form.get("presencia", 30)),
        "eq10":        [float(x) for x in request.form.get("eq10", "0,0,0,0,0,0,0,0,0,0").split(",")],
        "comp":        request.form.get("comp", "false") == "true",
        "comp_thresh": float(request.form.get("comp_thresh", -20)),
        "comp_ratio":  float(request.form.get("comp_ratio", 4.0)),
        "gate":        request.form.get("gate", "false") == "true",
        "gate_thresh": float(request.form.get("gate_thresh", -40)),
        "limit_db":    float(request.form.get("limit_db", -1.0)),
    }

    # Guardar archivo subido
    uid       = str(uuid.uuid4())[:8]
    ext       = os.path.splitext(archivo.filename)[1] or ".wav"
    ruta_in   = os.path.join(UPLOAD_FOLDER, f"{uid}{ext}")
    ruta_out  = os.path.join(OUTPUT_FOLDER, f"{uid}_mejorado.{fmt}")
    archivo.save(ruta_in)

    try:
        audio, sr = cargar_audio(ruta_in)
        audio     = procesar_cadena(audio, sr, params)
        guardar_audio(ruta_out, audio, sr, fmt)
        return send_file(ruta_out, as_attachment=True,
                         download_name=f"audio_mejorado.{fmt}")
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        try: os.remove(ruta_in)
        except: pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
