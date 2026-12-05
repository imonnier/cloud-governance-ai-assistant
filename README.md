# Cloud Governance AI Assistant (GCP Pre-Validation)

Aplicacion web integral de Inteligencia Artificial para la pre-validacion First-Time-Right de solicitudes de cambio y aprovisionamiento en Google Cloud Platform (GCP) previo a su registro en ServiceNow.

## Arquitectura del Sistema
- **Frontend Web (`app.py`):** Interfaz conversacional multimodal en **Streamlit** con gestion de sesion, aviso de privacidad, panel de salud (`/health`) y metricas (`/metrics`).
- **API REST (`api.py`):** Servicio desacoplado en **Flask** con validacion binaria de imagenes, limite de carga de 5 MB (`HTTP 413`), autenticacion opcional por llave (`X-API-Key`) y bitacora operativa.
- **Agente Inteligente Coordinador (`src/coordinator_agent.py`):** Arquitectura hibrida (reactiva con memoria de sesion y validacion cruzada neuro-simbolica texto-imagen).
- **Modulo NLP (`src/nlp_engine.py`):** Vectorizacion `TF-IDF (1,2)` + `SVM Lineal` sobre 9 intenciones (desambiguando 5 tipos de alta en GCP) + compuertas deterministas Pre-Submit Gates.
- **Modulo de Vision (`src/vision_engine.py`):** Transfer Learning con **ResNet50** para clasificar evidencias adjuntas (`diagrama_arquitectura`, `consola_error`, `formulario_aprobacion`).

## Resumen de Desempeno
| Componente | Evaluacion | Exactitud (Accuracy) | F1-Macro |
|---|---|---|---|
| **NLP v3 (TF-IDF + SVM)** | Validacion Cruzada (5-Fold) / Holdout | 92.98% | 0.9313 (CV: 0.9216) |
| **Vision (ResNet50)** | Test Interno (Repositorios base) | 100.00% | 1.0000 |
| **Vision (ResNet50)** | Validacion Externa Multi-Fuente (OOD) | 94.67% | 0.9456 |

## Ejecucion Local
```bash
pip install -r requirements-backend.txt
pip install streamlit
python api.py
# En otra terminal:
streamlit run app.py
```
