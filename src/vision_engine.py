from pathlib import Path
from typing import Dict, List, Tuple, Union
import numpy as np
from PIL import Image
import tensorflow as tf
from tensorflow.keras.applications.resnet50 import preprocess_input
from tensorflow.keras.layers import Dense

# Monkey-patch para ignorar quantization_config en modelos entrenados con Keras anterior
_original_dense_from_config = Dense.from_config

@classmethod
def _safe_dense_from_config(cls, config):
    config.pop("quantization_config", None)
    return _original_dense_from_config(config)

Dense.from_config = _safe_dense_from_config

class CloudAttachmentVisionEngine:
    """Clasificador de evidencias visuales para tickets Cloud mediante ResNet50."""
    GUIA_CLASE_VISUAL = {
        "diagrama_arquitectura": "Diagrama de Arquitectura Cloud valido. Corrobora que muestre claramente la VPC y las subredes correspondientes.",
        "consola_error": "Captura de pantalla de Consola / Terminal de error detectada. Util como contexto técnico suplementario.",
        "formulario_aprobacion": "Formato / Formulario de Aprobacion institucional detectado. Valido como evidencia de gobernanza y control.",
    }

    def __init__(
        self,
        model_path: Path,
        clases_visuales: List[str] = None,
        img_size: Tuple[int, int] = (224, 224),
        umbral_confianza_vis: float = 0.55,
    ):
        self.model = tf.keras.models.load_model(model_path, compile=False)
        self.clases_visuales = clases_visuales or [
            "consola_error",
            "diagrama_arquitectura",
            "formulario_aprobacion",
        ]
        self.img_size = img_size
        self.umbral_confianza_vis = umbral_confianza_vis

    def preprocesar_imagen(self, ruta_imagen: Union[str, Path]) -> np.ndarray:
        ruta = Path(ruta_imagen)
        if not ruta.exists():
            raise FileNotFoundError(f"No se encontro la imagen: {ruta}")

        with Image.open(ruta) as pil_img:
            # Corrección de fondo para transparencias PNG (RGBA)
            if pil_img.mode in ("RGBA", "LA") or (pil_img.mode == "P" and "transparency" in pil_img.info):
                rgba = pil_img.convert("RGBA")
                fondo = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                img_rgb = Image.alpha_composite(fondo, rgba).convert("RGB")
            else:
                img_rgb = pil_img.convert("RGB")

            img_resized = img_rgb.resize(self.img_size, Image.Resampling.LANCZOS)
            arr = np.expand_dims(np.array(img_resized, dtype=np.float32), axis=0)

        return preprocess_input(arr)

    def clasificar_imagen(self, ruta_imagen: Union[str, Path]) -> Dict[str, Union[str, float, bool, Dict[str, float]]]:
        tensor_entrada = self.preprocesar_imagen(ruta_imagen)
        probs = self.model(tensor_entrada, training=False).numpy()[0]
        idx_max = int(np.argmax(probs))
        clase_predicha = self.clases_visuales[idx_max]
        confianza = float(probs[idx_max])
        baja_confianza = confianza < self.umbral_confianza_vis

        return {
            "clase_visual": clase_predicha,
            "confianza": round(confianza, 4),
            "baja_confianza_ood": baja_confianza,
            "guia": (
                "Advertencia: El archivo adjunto muestra baja similitud con las clases entrenadas. Verifica su legibilidad."
                if baja_confianza
                else self.GUIA_CLASE_VISUAL.get(clase_predicha, "")
            ),
            "distribucion_probabilidades": {
                c: round(float(p), 4) for c, p in zip(self.clases_visuales, probs)
            },
        }
