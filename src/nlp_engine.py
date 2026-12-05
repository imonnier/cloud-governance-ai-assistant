import re
import unicodedata
from pathlib import Path
from typing import List, Tuple, Dict, Any
import joblib
import numpy as np
import nltk
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from nltk.stem import SnowballStemmer

def asegurar_recursos_nltk() -> None:
    for recurso, ruta in [
        ("punkt", "tokenizers/punkt"),
        ("punkt_tab", "tokenizers/punkt_tab"),
        ("stopwords", "corpora/stopwords"),
    ]:
        try:
            nltk.data.find(ruta)
        except LookupError:
            nltk.download(recurso, quiet=True)

class CloudGovernanceNLPEngine:
    """Motor de preprocesamiento NLP, clasificacion de intenciones (TF-IDF + SVM) y Pre-Submit Gates."""
    NEGACIONES = {"no", "sin", "nunca", "ni", "jamas"}

    RESPUESTAS_BASE = {
        "saludo": "Hola. Soy el Asistente Multimodal Cloud de Whirlpool. Puedo pre-validar tu requerimiento en texto y clasificar tus evidencias visuales (diagramas, consolas o aprobaciones).",
        "iam_grant_permisos": "Flujo de Alta/Asignacion IAM detectado. Especifica: 1) Identidad (Grupo o SA), 2) Project ID exacto y 3) Rol estandar (formato roles/*) bajo menor privilegio.",
        "crear_service_account": "Flujo de Alta de Service Account detectado. Recuerda: prefijo obligatorio s6-, solo minusculas/numeros/guiones, maximo 30 caracteres y sin llaves JSON.",
        "aprovisionar_computo_bd": "Flujo de Alta de Computo/Base de Datos detectado. Incluye parametros minimos para Terraform: Region (ej. us-east4), VPC/Subred y sizing (CPU/RAM/Tier/Engine).",
        "aprovisionar_datos_storage": "Flujo de Alta de Almacenamiento/Datos/Mensajeria detectado. Especifica: Region, clase de storage o dataset BigQuery, retencion y politica KMS/VPC-SC.",
        "aprovisionar_recurso": "Flujo de Infraestructura detectado. Incluye parametros minimos para Terraform: Region (ej. us-east4), VPC/Subred y sizing (CPU/RAM/Tier/Engine).",
        "crear_proyecto_gcp": "Flujo de Alta de Proyecto GCP detectado. Indica naming institucional, ambiente unico (Dev, QA o Prod), grupo Google ACL y Centro de Costos.",
        "consultar_politicas": "Politicas clave: 1) Un solo ambiente por ticket, 2) Prohibido roles/owner, roles/editor y llaves JSON, 3) Prefijo s6- y <=30 caracteres en SAs.",
        "validar_adjunto_visual": "Flujo de Validacion Visual detectado.",
        "despedida": "Validacion concluida. Incluye estos parametros y evidencias en tu ticket de ServiceNow para aprobacion First-Time-Right.",
        "fallback": "No identifique una intencion valida de nube. Indica si requieres: 1) Permisos IAM, 2) Service Account, 3) Infraestructura (Computo/BD/Storage), 4) Nuevo Proyecto o 5) Validar imagen adjunta.",
    }

    def __init__(
        self,
        vectorizer_path: Path,
        classifier_path: Path,
        umbral_confianza: float = 0.40,
        min_cobertura: float = 0.35,
    ):
        asegurar_recursos_nltk()
        self.stemmer = SnowballStemmer("spanish")
        self.stop_words = set(stopwords.words("spanish")) - self.NEGACIONES
        self.vectorizer = joblib.load(vectorizer_path)
        self.classifier = joblib.load(classifier_path)
        self.vocabulario_conocido = set(self.vectorizer.vocabulary_.keys())
        self.umbral_confianza = umbral_confianza
        self.min_cobertura = min_cobertura

    def preprocesar_texto(self, texto: str) -> str:
        if not texto or not isinstance(texto, str):
            return ""
        texto_norm = texto.lower()
        texto_norm = unicodedata.normalize("NFD", texto_norm).encode("ascii", "ignore").decode("utf-8")
        texto_norm = re.sub(r"[^a-z0-9\-\s]", " ", texto_norm)
        texto_norm = re.sub(r"\s+", " ", texto_norm).strip()
        tokens = word_tokenize(texto_norm, language="spanish")
        stems = [self.stemmer.stem(t) for t in tokens if t not in self.stop_words and len(t) > 1]
        return " ".join(stems)

    def predecir_intencion(self, texto_usuario: str) -> Dict[str, Any]:
        texto_proc = self.preprocesar_texto(texto_usuario)
        tokens_proc = texto_proc.split()
        if not tokens_proc:
            return {"intencion": "fallback", "confianza": 0.0, "cobertura_vocab": 0.0}

        conocidos = sum(1 for t in tokens_proc if t in self.vocabulario_conocido)
        cobertura = conocidos / len(tokens_proc) if len(tokens_proc) > 0 else 0
        if cobertura < self.min_cobertura:
            return {"intencion": "fallback", "confianza": 0.0, "cobertura_vocab": round(cobertura, 3)}

        vec = self.vectorizer.transform([texto_proc])
        probs = self.classifier.predict_proba(vec)[0]
        idx_max = int(np.argmax(probs))
        confianza = float(probs[idx_max])

        if confianza < self.umbral_confianza:
            return {"intencion": "fallback", "confianza": round(confianza, 3), "cobertura_vocab": round(cobertura, 3)}

        return {
            "intencion": str(self.classifier.classes_[idx_max]),
            "confianza": round(confianza, 3),
            "cobertura_vocab": round(cobertura, 3),
        }

    @staticmethod
    def validar_reglas_negocio(texto_original: str) -> List[str]:
        if not texto_original:
            return []
        alertas = []
        texto_lower = texto_original.lower()

        # Regla 1: Aislamiento de Entornos
        ambientes = ["dev", "qa", "prod", "produccion"]
        mencionados = [amb for amb in ambientes if re.search(rf"\b{amb}\b", texto_lower)]
        ambientes_unicos = set(["prod" if a == "produccion" else a for a in mencionados])
        if len(ambientes_unicos) > 1:
            alertas.append("[ALERTA - Aislamiento] Multiples entornos simultaneos. Levanta un ticket exclusivo por ambiente.")
        if "prod" in ambientes_unicos and re.search(r"-dev\b|-qa\b", texto_lower):
            alertas.append("[ALERTA - Aislamiento] Ambiente Produccion no coincide con Project ID inferior (-dev/-qa).")

        # Regla 2: Menor Privilegio y Llaves JSON
        if re.search(r"\broles/(owner|editor)\b|\bowner\b|\beditor\b", texto_lower) and "por que" not in texto_lower:
            alertas.append("[ALERTA - Menor Privilegio] Roles primitivos (owner/editor) prohibidos.")
        if re.search(r"(json key|llave json|private key)", texto_lower) and "permitido" not in texto_lower:
            alertas.append("[ALERTA - Seguridad] Prohibida descarga de llaves JSON. Usa Workload Identity Federation.")
        if re.search(r"\.admin\b", texto_lower) and "prod" in ambientes_unicos:
            alertas.append("[ALERTA - Seguridad] Roles .admin no permitidos en Produccion sin aprobacion InfoSec.")

        # Regla 3: Nomenclatura Service Accounts
        if re.search(r"\b(service account|cuenta de servicio|sa)\b", texto_lower):
            palabras = re.findall(r"\b[a-z0-9\-]{5,}\b", texto_lower)
            ignorar = {
                "service", "account", "cuenta", "servicio", "crear", "favor", "proyecto",
                "nueva", "quiero", "necesito", "llamada", "generada", "enviame",
                "aplicacion", "limites", "supera",
            }
            candidatos = [p for p in palabras if p not in ignorar and ("-" in p or p.startswith("s6"))]
            for sa in candidatos:
                if not sa.startswith("s6-"):
                    alertas.append(f"[ALERTA - Nomenclatura SA] '{sa}' invalido. Debe iniciar con 's6-'.")
                if len(sa) > 30:
                    alertas.append(f"[ALERTA - Limite GCP] '{sa}' tiene {len(sa)} caracteres (maximo permitido: 30).")

        # Regla 4: Sintaxis de Roles y Parametros IaC
        if re.search(r"\b(executesql|databasesconsole|transfers\.get|[a-z]+\.[a-z]+\.[a-z]+)\b", texto_lower) and "roles/" not in texto_lower:
            alertas.append("[ALERTA - Sintaxis Roles] Permiso crudo detectado. Usa formato estandar 'roles/*'.")

        if re.search(r"\bcloud (sql|run)\b", texto_lower):
            faltantes = []
            if not re.search(r"\b(region|us-central1|us-east4|us-east1)\b", texto_lower):
                faltantes.append("Region")
            if not re.search(r"\b(vpc|network|red)\b", texto_lower):
                faltantes.append("VPC")
            if not re.search(r"\b(cpu|ram|tier|engine|postgres|mysql)\b", texto_lower):
                faltantes.append("Sizing")
            if faltantes:
                alertas.append(f"[ALERTA - IaC Incompleto] Faltan parametros para Terraform (Computo/BD): {', '.join(faltantes)}.")

        if re.search(r"\b(bucket|gcs|cloud storage|bigquery)\b", texto_lower) and "permiso" not in texto_lower and "rol" not in texto_lower:
            if not re.search(r"\b(region|us-central1|us-east4|us-east1|multiregion)\b", texto_lower):
                alertas.append("[ALERTA - IaC Incompleto] Especifica Region/Ubicacion para recursos de Storage o BigQuery.")

        return alertas
