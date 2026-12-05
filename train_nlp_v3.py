import json
import re
import sys
import unicodedata
from pathlib import Path
import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.svm import SVC

ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from intents_dataset_v3 import CORPUS_INTENCIONES_V3
from nlp_engine import asegurar_recursos_nltk
from nltk.corpus import stopwords
from nltk.stem import SnowballStemmer
from nltk.tokenize import word_tokenize

NEGACIONES = {"no", "sin", "nunca", "ni", "jamas"}


def main():
    asegurar_recursos_nltk()
    stemmer = SnowballStemmer("spanish")
    stop_words = set(stopwords.words("spanish")) - NEGACIONES

    def preprocesar(texto: str) -> str:
        t = texto.lower()
        t = unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode("utf-8")
        t = re.sub(r"[^a-z0-9\-\s]", " ", t)
        t = re.sub(r"\s+", " ", t).strip()
        tokens = word_tokenize(t, language="spanish")
        return " ".join(stemmer.stem(tok) for tok in tokens if tok not in stop_words and len(tok) > 1)

    textos_raw, etiquetas = [], []
    for intent, frases in CORPUS_INTENCIONES_V3.items():
        for frase in frases:
            textos_raw.append(frase)
            etiquetas.append(intent)

    textos_proc = [preprocesar(x) for x in textos_raw]

    X_train, X_test, y_train, y_test = train_test_split(
        textos_proc, etiquetas, test_size=0.25, stratify=etiquetas, random_state=42
    )

    vec = TfidfVectorizer(ngram_range=(1, 2))
    X_train_vec = vec.fit_transform(X_train)
    X_test_vec = vec.transform(X_test)

    clf = SVC(kernel="linear", C=1.0, probability=True, random_state=42)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(clf, X_train_vec, y_train, cv=skf, scoring="f1_macro")

    clf.fit(X_train_vec, y_train)
    y_pred = clf.predict(X_test_vec)

    acc = accuracy_score(y_test, y_pred)
    f1_mac = f1_score(y_test, y_pred, average="macro")
    reporte_dict = classification_report(y_test, y_pred, output_dict=True, zero_division=0)

    vec_full = TfidfVectorizer(ngram_range=(1, 2))
    X_full_vec = vec_full.fit_transform(textos_proc)
    clf_full = SVC(kernel="linear", C=1.0, probability=True, random_state=42)
    clf_full.fit(X_full_vec, etiquetas)

    art_dir = ROOT_DIR / "artifacts"
    art_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(vec_full, art_dir / "tfidf_vectorizer.joblib", compress=3)
    joblib.dump(clf_full, art_dir / "svm_intent_clf.joblib", compress=3)

    metadata = {
        "clases_nlp": list(clf_full.classes_),
        "clases_visuales": ["consola_error", "diagrama_arquitectura", "formulario_aprobacion"],
        "umbral_nlp": 0.35,
        "min_cobertura_vocab": 0.35,
        "img_size": [224, 224],
        "negaciones_preservadas": sorted(list(NEGACIONES)),
    }
    with open(art_dir / "model_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    pruebas_altas = [
        "dar de alta a un desarrollador con rol viewer en el proyecto existente",
        "dar de alta una service account s6-pagos-api para cloud run",
        "dar de alta una instancia cloud sql postgres en us-east4",
        "dar de alta un bucket en cloud storage y dataset en bigquery",
        "dar de alta un proyecto gcp nuevo con centro de costos y billing",
    ]
    resultados_altas = []
    for p in pruebas_altas:
        v = vec_full.transform([preprocesar(p)])
        probs = clf_full.predict_proba(v)[0]
        idx = int(np.argmax(probs))
        resultados_altas.append({
            "frase": p,
            "prediccion": str(clf_full.classes_[idx]),
            "confianza": round(float(probs[idx]), 4),
        })

    resumen_metricas = {
        "total_muestras": len(textos_raw),
        "num_clases": len(CORPUS_INTENCIONES_V3),
        "cv_5fold_f1_macro_mean": round(float(np.mean(cv_scores)), 4),
        "cv_5fold_f1_macro_std": round(float(np.std(cv_scores)), 4),
        "holdout_accuracy": round(float(acc), 4),
        "holdout_f1_macro": round(float(f1_mac), 4),
        "pruebas_desambiguacion_altas": resultados_altas,
        "classification_report": reporte_dict,
    }
    with open(art_dir / "nlp_metrics_v3.json", "w", encoding="utf-8") as f:
        json.dump(resumen_metricas, f, indent=2, ensure_ascii=False)

    print("=== NLP V3 ENTRENADO Y SERIALIZADO ===")
    print(f"Muestras: {len(textos_raw)} | Clases: {len(CORPUS_INTENCIONES_V3)}")
    print(f"CV 5-Fold F1-Macro: {np.mean(cv_scores):.4f} (+/- {np.std(cv_scores):.4f})")
    print(f"Test Accuracy: {acc:.4f} | Test F1-Macro: {f1_mac:.4f}")
    print("\n--- Prueba de Desambiguacion de 'Tipos de Alta' ---")
    for r in resultados_altas:
        print(f"  [{r['prediccion']} | {r['confianza']:.2f}] <- {r['frase']}")


if __name__ == "__main__":
    main()
