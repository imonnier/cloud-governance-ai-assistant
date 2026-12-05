import base64
import json
import logging
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, Optional
from flask import Flask, jsonify, request
from PIL import Image, UnidentifiedImageError
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename

ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from nlp_engine import CloudGovernanceNLPEngine
from vision_engine import CloudAttachmentVisionEngine
from coordinator_agent import CloudPreValidationCoordinatorAgent

ARTIFACT_DIR = ROOT_DIR / "artifacts"
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
EXTENSIONES_PERMITIDAS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("/tmp/api_monitor.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("cloud_governance_api")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

STATE = {
    "nlp_engine": None,
    "vision_engine": None,
    "metadata": {},
    "eval_summary": {},
    "sessions": {},
    "metrics": {
        "started_at": time.time(),
        "total_requests": 0,
        "successful_requests": 0,
        "failed_requests": 0,
        "avg_latency_ms": 0.0,
    },
}


def validar_api_key() -> bool:
    expected = os.environ.get("API_KEY", "").strip()
    if not expected:
        return True
    recibida = request.headers.get("X-API-Key", "").strip()
    return recibida == expected


def verificar_binario_imagen(ruta: Path) -> bool:
    try:
        with Image.open(ruta) as img_check:
            img_check.verify()
        return True
    except (UnidentifiedImageError, Exception):
        return False


DEFAULT_HF_REPO = "imonnier/cloud-governance-models"


def obtener_ruta_keras() -> Optional[Path]:
    local_p = ARTIFACT_DIR / "resnet50_attachment_clf.keras"
    if local_p.exists():
        return local_p
    tmp_p = Path("/tmp/artifacts/resnet50_attachment_clf.keras")
    if tmp_p.exists():
        return tmp_p
    repo_id = os.environ.get("HF_MODEL_REPO", DEFAULT_HF_REPO).strip()
    if repo_id:
        from huggingface_hub import hf_hub_download
        Path("/tmp/artifacts").mkdir(parents=True, exist_ok=True)
        descargado = hf_hub_download(
            repo_id=repo_id,
            filename=    local_dir="/tmp/artifacts",
        )
        return Path(descargado)
    return None


def archivos_faltantes() -> list:
    requeridos = [
        "tfidf_vectorizer.joblib",
        "svm_intent_clf.joblib",
        "model_metadata.json",
    ]
    faltan = [f for f in requeridos if not (ARTIFACT_DIR / f).exists()]
    if obtener_ruta_keras() is None:
        faltan.append("resnet50_attachment_clf.keras")
    return faltan


def inicializar_motores() -> Optional[str]:
    if STATE["nlp_engine"] is not None and STATE["vision_engine"] is not None:
        return None

    faltantes = archivos_faltantes()
    if faltantes:
        return f"Artefactos pendientes en artifacts/: {', '.join(faltantes)}"

    with open(ARTIFACT_DIR / "model_metadata.json", "r", encoding="utf-8") as f:
        meta = json.load(f)

    resumen_path = ARTIFACT_DIR / "final_metrics_summary.json"
    if resumen_path.exists():
        with open(resumen_path, "r", encoding="utf-8") as f:
            STATE["eval_summary"] = json.load(f)

    STATE["metadata"] = meta
    STATE["nlp_engine"] = CloudGovernanceNLPEngine(
        vectorizer_path=ARTIFACT_DIR / "tfidf_vectorizer.joblib",
        classifier_path=ARTIFACT_DIR / "svm_intent_clf.joblib",
        umbral_confianza=float(meta.get("umbral_nlp", 0.35)),
        min_cobertura=float(meta.get("min_cobertura_vocab", 0.35)),
    )
    STATE["vision_engine"] = CloudAttachmentVisionEngine(
        model_path=ARTIFACT_DIR / clases_visuales=meta.get("clases_visuales"),
        img_size=tuple(meta.get("img_size", [224, 224])),
    )
    logger.info("Motores NLP, Vision y Agente inicializados correctamente.")
    return None


def obtener_agente(session_id: str) -> CloudPreValidationCoordinatorAgent:
    if session_id not in STATE["sessions"]:
        if len(STATE["sessions"]) >= 200:
            oldest_key = next(iter(STATE["sessions"]))
            STATE["sessions"].pop(oldest_key, None)
        STATE["sessions"][session_id] = CloudPreValidationCoordinatorAgent(
            nlp_engine=STATE["nlp_engine"],
            vision_engine=STATE["vision_engine"],
        )
    return STATE["sessions"][session_id]


def registrar_latencia(inicio: float, exito: bool) -> float:
    lat_ms = round((time.time() - inicio) * 1000, 2)
    m = STATE["metrics"]
    m["total_requests"] += 1
    if exito:
        m["successful_requests"] += 1
        n = m["successful_requests"]
        m["avg_latency_ms"] = round(((m["avg_latency_ms"] * (n - 1)) + lat_ms) / n, 2)
    else:
        m["failed_requests"] += 1
    return lat_ms


@app.errorhandler(RequestEntityTooLarge)
def manejar_archivo_grande(_e):
    STATE["metrics"]["total_requests"] += 1
    STATE["metrics"]["failed_requests"] += 1
    logger.warning("Rechazo HTTP 413: archivo adjunto supera 5 MB.")
    return jsonify({
        "ok": False,
        "error": "Payload Too Large: El archivo supera el limite de seguridad de 5 MB.",
    }), 413


@app.route("/health", methods=["GET"])
def health():
    err = inicializar_motores()
    m = STATE["metrics"]
    return jsonify({
        "ok": err is None,
        "status": "healthy" if err is None else "degraded",
        "detail": "Motores NLP, Vision y Agente operativos." if err is None else err,
        "uptime_sec": round(time.time() - m["started_at"], 1),
        "metrics": m,
        "active_sessions": len(STATE["sessions"]),
        "metadata": STATE["metadata"],
    }), (200 if err is None else 503)


@app.route("/metrics", methods=["GET"])
def metrics():
    inicializar_motores()
    return jsonify({
        "ok": True,
        "runtime_metrics": STATE["metrics"],
        "offline_evaluation": {
            "nlp_v3_comparativa": STATE["eval_summary"].get("nlp_v3_comparativa", []),
            "vision_internal_test": STATE["eval_summary"].get("vision_internal_test", {}),
            "vision_external_ood": {
                k: v for k, v in STATE["eval_summary"].get("vision_external_ood", {}).items() if k != "report"
            },
        },
    }), 200


@app.route("/reset", methods=["POST"])
def reset_session():
    if not validar_api_key():
        return jsonify({"ok": False, "error": "No autorizado (API Key invalida)."}), 401
    payload = request.get_json(silent=True) or {}
    session_id = str(payload.get("session_id", "default"))
    STATE["sessions"].pop(session_id, None)
    logger.info("Sesion reiniciada: %s", session_id)
    return jsonify({"ok": True, "session_id": session_id, "message": "Sesion reiniciada."}), 200


@app.route("/predict", methods=["POST"])
def predict():
    inicio = time.time()
    if not validar_api_key():
        registrar_latencia(inicio, exito=False)
        return jsonify({"ok": False, "error": "No autorizado (API Key invalida)."}), 401

    err = inicializar_motores()
    if err:
        registrar_latencia(inicio, exito=False)
        return jsonify({"ok": False, "error": err}), 503

    tmp_path: Optional[Path] = None
    try:
        texto_usuario = ""
        session_id = "default"

        if request.content_type and "multipart/form-data" in request.content_type:
            texto_usuario = (request.form.get("texto") or "").strip()
            session_id = (request.form.get("session_id") or "default").strip()
            archivo = request.files.get("imagen")
            if archivo and archivo.filename:
                nombre_limpio = secure_filename(archivo.filename)
                ext = Path(nombre_limpio).suffix.lower()
                if ext not in EXTENSIONES_PERMITIDAS:
                    registrar_latencia(inicio, exito=False)
                    return jsonify({
                        "ok": False,
                        "error": f"Formato '{ext}' no soportado. Usa PNG, JPG, WEBP o BMP.",
                    }), 400
                fd, tmp_name = tempfile.mkstemp(suffix=ext)
                os.close(fd)
                tmp_path = Path(tmp_name)
                archivo.save(tmp_path)
        else:
            payload: Dict = request.get_json(silent=True) or {}
            texto_usuario = str(payload.get("texto") or "").strip()
            session_id = str(payload.get("session_id") or "default").strip()
            img_b64 = payload.get("imagen_base64")
            if img_b64:
                nombre_limpio = secure_filename(str(payload.get("filename", "upload.png")))
                ext = Path(nombre_limpio).suffix.lower() or ".png"
                if ext not in EXTENSIONES_PERMITIDAS:
                    registrar_latencia(inicio, exito=False)
                    return jsonify({"ok": False, "error": f"Formato '{ext}' no soportado."}), 400
                fd, tmp_name = tempfile.mkstemp(suffix=ext)
                os.close(fd)
                tmp_path = Path(tmp_name)
                tmp_path.write_bytes(base64.b64decode(img_b64))

        if tmp_path is not None and not verificar_binario_imagen(tmp_path):
            registrar_latencia(inicio, exito=False)
            logger.warning("Rechazo HTTP 400: archivo adjunto con binario invalido o corrupto.")
            return jsonify({
                "ok": False,
                "error": "El archivo adjunto no es una imagen binaria valida o esta corrupto.",
            }), 400

        if not texto_usuario and tmp_path is None:
            registrar_latencia(inicio, exito=False)
            return jsonify({
                "ok": False,
                "error": "Debes enviar al menos un requerimiento en texto o una imagen adjunta.",
            }), 400

        agente = obtener_agente(session_id)
        resultado = agente.procesar_turno(
            texto_usuario=texto_usuario or None,
            ruta_imagen=str(tmp_path) if tmp_path else None,
        )
        lat_ms = registrar_latencia(inicio, exito=True)
        logger.info(
            "OK | session=%s | modo=%s | intent=%s | vis=%s | apto=%s | lat=%sms",
            session_id,
            resultado["modo_ruteo"],
            resultado["intencion_nlp"],
            resultado["clase_visual"],
            resultado["apto_servicenow"],
            lat_ms,
        )
        return jsonify({
            "ok": True,
            "session_id": session_id,
            "latency_ms": lat_ms,
            "data": resultado,
        }), 200

    except Exception as exc:
        registrar_latencia(inicio, exito=False)
        logger.exception("Excepcion en /predict: %s", exc)
        return jsonify({
            "ok": False,
            "error": f"Error interno procesando la solicitud: {str(exc)}",
        }), 500
    finally:
        if tmp_path and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
