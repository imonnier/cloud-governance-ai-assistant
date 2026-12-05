import json
from pathlib import Path
from typing import Tuple, Dict, Any
import joblib
import tensorflow as tf

ROOT_DIR = Path(__file__).resolve().parent.parent
ARTIFACT_DIR = ROOT_DIR / "artifacts"


def exportar_artefactos(
    mejor_vec_nlp,
    mejor_clf_nlp,
    modelo_cnn: tf.keras.Model,
    clases_visuales: list,
    umbral_nlp: float = 0.40,
    min_cobertura: float = 0.35,
    img_size: Tuple[int, int] = (224, 224),
    directorio: Path = ARTIFACT_DIR,
) -> None:
    """Serializa los artefactos entrenados en el notebook hacia disco."""
    directorio.mkdir(parents=True, exist_ok=True)

    # 1. Guardar Pipeline NLP
    joblib.dump(mejor_vec_nlp, directorio / "tfidf_vectorizer.joblib", compress=3)
    joblib.dump(mejor_clf_nlp, directorio / "svm_intent_clf.joblib", compress=3)

    # 2. Guardar Modelo CNN ResNet50
    modelo_cnn.save(directorio / "resnet50_attachment_clf.keras")

    # 3. Guardar Metadatos operativos
    metadata = {
        "clases_nlp": list(mejor_clf_nlp.classes_),
        "clases_visuales": clases_visuales,
        "umbral_nlp": umbral_nlp,
        "min_cobertura_vocab": min_cobertura,
        "img_size": list(img_size),
        "negaciones_preservadas": ["no", "sin", "nunca", "ni", "jamas"],
    }
    with open(directorio / "model_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    print(f"🎉 [OK] Artefactos exportados exitosamente en: {directorio.resolve()}")


def cargar_artefactos(directorio: Path = ARTIFACT_DIR) -> Tuple[Any, Any, tf.keras.Model, Dict[str, Any]]:
    """Carga en memoria los artefactos serializados para utilizarlos en inferencia."""
    if not (directorio / "tfidf_vectorizer.joblib").exists():
        raise FileNotFoundError(
            f"No se encontraron los modelos en '{directorio.resolve()}'. "
            "Por favor, ejecuta primero el script de exportación."
        )

    vec_nlp = joblib.load(directorio / "tfidf_vectorizer.joblib")
    clf_nlp = joblib.load(directorio / "svm_intent_clf.joblib")
    modelo_cnn = tf.keras.models.load_model(directorio / "resnet50_attachment_clf.keras", compile=False)

    with open(directorio / "model_metadata.json", "r", encoding="utf-8") as f:
        metadata = json.load(f)

    return vec_nlp, clf_nlp, modelo_cnn, metadata
