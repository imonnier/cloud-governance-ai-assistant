from pathlib import Path
from typing import Dict, Any, List, Optional
from nlp_engine import CloudGovernanceNLPEngine
from vision_engine import CloudAttachmentVisionEngine

class CloudPreValidationCoordinatorAgent:
    """Agente Inteligente Coordinador Multimodal Hibrido."""
    PISTAS_ESPERADAS_EN_TEXTO = {
        "diagrama_arquitectura": ("diagrama", "arquitectura", "topologia", "red"),
        "consola_error": ("consola", "error", "pantalla", "screenshot", "log", "terminal"),
        "formulario_aprobacion": ("formulario", "aprobacion", "firmado", "infosec", "formato"),
    }

    def __init__(self, nlp_engine: CloudGovernanceNLPEngine, vision_engine: CloudAttachmentVisionEngine):
        self.nlp = nlp_engine
        self.vision = vision_engine
        self.esperando_adjunto_visual: bool = False
        self.historial_sesion: List[Dict[str, Any]] = []

    def _decidir_ruta(self, texto: Optional[str], ruta_imagen: Optional[str]) -> str:
        tiene_texto = bool(texto and texto.strip())
        tiene_imagen = ruta_imagen is not None

        if tiene_texto and tiene_imagen:
            return "MULTIMODAL_SIMULTANEO"
        if not tiene_texto and tiene_imagen:
            return "SOLO_VISION"
        if tiene_texto and not tiene_imagen:
            return "SOLO_NLP"
        return "INPUT_VACIO"

    def _validar_coherencia_cruzada(self, texto: str, clase_detectada: str, alertas_actuales: List[str]) -> List[str]:
        alertas_cruzadas = list(alertas_actuales)
        texto_lower = texto.lower()

        for clase_esperada, keywords in self.PISTAS_ESPERADAS_EN_TEXTO.items():
            if any(k in texto_lower for k in keywords) and clase_esperada != clase_detectada:
                alertas_cruzadas.append(
                    f"[ALERTA - Inconsistencia Multimodal] Mencionaste evidencia tipo '{clase_esperada}', "
                    f"pero el clasificador detecto '{clase_detectada}'."
                )
                break

        if clase_detectada == "formulario_aprobacion":
            alertas_cruzadas = [
                a.replace(
                    "[ALERTA - Seguridad] Roles .admin no permitidos en Produccion sin aprobacion InfoSec.",
                    "[INFO - Excepcion Respaldada] Se detecto solicitud .admin en Prod respaldada por Formulario de Aprobacion adjunto."
                )
                for a in alertas_cruzadas
            ]

        return alertas_cruzadas

    def procesar_turno(self, texto_usuario: Optional[str] = None, ruta_imagen: Optional[str] = None) -> Dict[str, Any]:
        modo_ruteo = self._decidir_ruta(texto_usuario, ruta_imagen)

        if modo_ruteo == "INPUT_VACIO":
            return {
                "modo_ruteo": modo_ruteo,
                "apto_servicenow": False,
                "respuesta": "Ingresa tu requerimiento técnico en texto o adjunta una imagen de soporte (diagrama, consola, aprobacion).",
            }

        res_nlp = {"intencion": "N/A", "confianza": None, "cobertura_vocab": None}
        res_vis = None
        alertas: List[str] = []
        bloques_respuesta: List[str] = []

        if modo_ruteo in ("SOLO_NLP", "MULTIMODAL_SIMULTANEO"):
            res_nlp = self.nlp.predecir_intencion(texto_usuario)
            intencion = res_nlp["intencion"]
            alertas = self.nlp.validar_reglas_negocio(texto_usuario)
            bloques_respuesta.append(self.nlp.RESPUESTAS_BASE.get(intencion, self.nlp.RESPUESTAS_BASE["fallback"]))

            if intencion == "validar_adjunto_visual" and ruta_imagen is None:
                self.esperando_adjunto_visual = True
                bloques_respuesta.append("Sube o adjunta la captura o diagrama correspondiente para su validacion por favor.")

        if modo_ruteo in ("SOLO_VISION", "MULTIMODAL_SIMULTANEO"):
            res_vis = self.vision.clasificar_imagen(ruta_imagen)
            self.esperando_adjunto_visual = False

            if modo_ruteo == "SOLO_VISION":
                res_nlp["intencion"] = "validar_adjunto_visual_implicito"
                bloques_respuesta.append("Evidencia visual recibida directamente para clasificar.")

            bloques_respuesta.append(
                f"[Analisis Visual] Clase: {res_vis['clase_visual']} "
                f"(Confianza: {res_vis['confianza']:.1%}). {res_vis['guia']}"
            )

            if texto_usuario:
                alertas = self._validar_coherencia_cruzada(texto_usuario, res_vis["clase_visual"], alertas)

        alertas_bloqueantes = [a for a in alertas if a.startswith("[ALERTA")]
        if alertas:
            bloques_respuesta.append("Estatus de Gobernanza:\n- " + "\n- ".join(alertas))

        apto_ticket = (
            len(alertas_bloqueantes) == 0
            and res_nlp["intencion"] != "fallback"
            and not self.esperando_adjunto_visual
            and not (res_vis and res_vis["baja_confianza_ood"])
        )

        salida = {
            "turno": len(self.historial_sesion) + 1,
            "modo_ruteo": modo_ruteo,
            "intencion_nlp": res_nlp["intencion"],
            "confianza_nlp": res_nlp["confianza"],
            "clase_visual": res_vis["clase_visual"] if res_vis else "N/A",
            "confianza_vis": res_vis["confianza"] if res_vis else None,
            "total_alertas_bloqueantes": len(alertas_bloqueantes),
            "apto_servicenow": apto_ticket,
            "respuesta": "\n\n".join(bloques_respuesta),
        }
        self.historial_sesion.append(salida)
        return salida
