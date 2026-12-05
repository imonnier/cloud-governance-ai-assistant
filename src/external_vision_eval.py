import hashlib
from pathlib import Path
from typing import Dict, Optional, Set, Tuple
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, classification_report, confusion_matrix
from vision_engine import CloudAttachmentVisionEngine

EXTENSIONES_VALIDAS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def calcular_hashes_entrenamiento(directorio_entrenamiento: Optional[Path]) -> Set[str]:
    hashes = set()
    if not directorio_entrenamiento or not directorio_entrenamiento.exists():
        return hashes
    for archivo in directorio_entrenamiento.rglob("*"):
        if archivo.is_file() and archivo.suffix.lower() in EXTENSIONES_VALIDAS:
            with Image.open(archivo) as img:
                rgb = img.convert("RGB").resize((224, 224), Image.Resampling.LANCZOS)
                hashes.add(hashlib.md5(rgb.tobytes()).hexdigest())
    return hashes


def evaluar_imagenes_externas(
    vision_engine: CloudAttachmentVisionEngine,
    directorio_externo: Path,
    directorio_entrenamiento_original: Optional[Path] = None,
) -> Tuple[Dict[str, float], pd.DataFrame, np.ndarray]:
    hashes_conocidos = calcular_hashes_entrenamiento(directorio_entrenamiento_original)
    clases = vision_engine.clases_visuales
    mapa_clases = {c: idx for idx, c in enumerate(clases)}

    y_true, y_pred, registros = [], [], []
    omitidas_leakage = 0

    for nombre_clase in clases:
        carpeta = directorio_externo / nombre_clase
        if not carpeta.exists():
            raise FileNotFoundError(f"Falta la subcarpeta de clase externa: {carpeta}")

        for ruta_img in sorted(carpeta.iterdir()):
            if not ruta_img.is_file() or ruta_img.suffix.lower() not in EXTENSIONES_VALIDAS:
                continue

            with Image.open(ruta_img) as pil_check:
                rgb_check = pil_check.convert("RGB").resize(vision_engine.img_size, Image.Resampling.LANCZOS)
                img_hash = hashlib.md5(rgb_check.tobytes()).hexdigest()

            if img_hash in hashes_conocidos:
                omitidas_leakage += 1
                continue

            resultado = vision_engine.clasificar_imagen(ruta_img)
            pred_nombre = resultado["clase_visual"]
            y_true.append(mapa_clases[nombre_clase])
            y_pred.append(mapa_clases[pred_nombre])

            probs = np.array(list(resultado["distribucion_probabilidades"].values()), dtype=np.float64)
            entropia = float(-np.sum(probs * np.log(np.clip(probs, 1e-12, 1.0))))

            registros.append({
                "archivo": ruta_img.name,
                "clase_real": nombre_clase,
                "clase_predicha": pred_nombre,
                "acierto": nombre_clase == pred_nombre,
                "confianza": resultado["confianza"],
                "entropia": round(entropia, 4),
                "alerta_baja_confianza": resultado["baja_confianza_ood"],
            })

    if not registros:
        raise ValueError("No se encontraron imagenes externas validas para evaluar.")

    df_detalle = pd.DataFrame(registros)
    acc = accuracy_score(y_true, y_pred)
    prec, rec, f1, _ = precision_recall_fscore_support(y_true, y_pred, average="macro", zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=list(range(len(clases))))

    metricas = {
        "total_evaluadas": len(df_detalle),
        "omitidas_por_leakage": omitidas_leakage,
        "external_accuracy": round(float(acc), 4),
        "external_precision_macro": round(float(prec), 4),
        "external_recall_macro": round(float(rec), 4),
        "external_f1_macro": round(float(f1), 4),
        "confianza_media": round(float(df_detalle["confianza"].mean()), 4),
        "tasa_baja_confianza": round(float(df_detalle["alerta_baja_confianza"].mean()), 4),
    }

    print(classification_report(y_true, y_pred, target_names=clases, zero_division=0))
    return metricas, df_detalle, cm
