import os
import socket
import threading
import time
import uuid
import requests
import streamlit as st
from PIL import Image
from werkzeug.serving import make_server

st.set_page_config(
    page_title="Cloud Governance AI Assistant",
    page_icon="☁️",
    layout="wide",
)


@st.cache_resource
def asegurar_api_flask_local() -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", 5000)) == 0:
            return True
    from api import app as flask_app
    srv = make_server("127.0.0.1", 5000, flask_app, threaded=True)
    hilo = threading.Thread(target=srv.serve_forever, daemon=True)
    hilo.start()
    time.sleep(0.5)
    return True


def obtener_secreto(clave: str, por_defecto: str = "") -> str:
    if os.environ.get(clave):
        return os.environ[clave].strip()
    try:
        if clave in st.secrets:
            return str(st.secrets[clave]).strip()
    except Exception:
        pass
    return por_defecto


if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())[:8]
if "messages" not in st.session_state:
    st.session_state.messages = []
if "api_url" not in st.session_state:
    st.session_state.api_url = obtener_secreto("API_URL", "http://127.0.0.1:5000").rstrip("/")


def headers_api() -> dict:
    api_key = obtener_secreto("API_KEY", "")
    return {"X-API-Key": api_key} if api_key else {}


def consultar_endpoint(url: str) -> dict:
    try:
        r = requests.get(url, headers=headers_api(), timeout=90)
        return {"reachable": True, "http_code": r.status_code, "body": r.json()}
    except requests.exceptions.Timeout:
        return {"reachable": False, "error": "Tiempo de espera agotado inicializando modelos."}
    except requests.exceptions.ConnectionError:
        return {"reachable": False, "error": "Sin conexion con el servidor Flask."}
    except Exception as exc:
        return {"reachable": False, "error": f"Error de red: {exc}"}


with st.sidebar:
    st.header("⚙️ Control & Monitoreo")
    api_input = st.text_input(
        "URL API REST (Flask / Cloudflare Tunnel)",
        value=st.session_state.api_url,
    )
    st.session_state.api_url = api_input.rstrip("/")

    if any(h in st.session_state.api_url for h in ("127.0.0.1:5000", "localhost:5000")):
        asegurar_api_flask_local()

    with st.spinner("Conectando con API Flask y cargando modelos IA..."):
        estado = consultar_endpoint(f"{st.session_state.api_url}/health")

    if estado["reachable"] and estado["body"].get("ok"):
        st.success("🟢 API Flask Operativa (/health)")
        m = estado["body"].get("metrics", {})
        c1, c2 = st.columns(2)
        c1.metric("Solicitudes", m.get("total_requests", 0))
        c2.metric("Latencia Media", f"{m.get('avg_latency_ms', 0)} ms")
    elif estado["reachable"]:
        st.warning(f"🟡 Degradado: {estado['body'].get('detail')}")
    else:
        st.error(f"🔴 Desconectado: {estado['error']}")

    with st.expander("📊 Metricas de Modelos (/metrics)"):
        info_m = consultar_endpoint(f"{st.session_state.api_url}/metrics")
        if info_m["reachable"] and info_m["body"].get("ok"):
            off = info_m["body"].get("offline_evaluation", {})
            vis_in = off.get("vision_internal_test", {})
            vis_ex = off.get("vision_external_ood", {})
            if vis_in:
                st.write(f"**ResNet50 Test Interno:** F1 `{vis_in.get('f1_macro', 'N/A')}`")
            if vis_ex:
                st.write(f"**ResNet50 Fuentes Externas:** Acc `{vis_ex.get('accuracy', 'N/A')}` | F1 `{vis_ex.get('f1_macro', 'N/A')}`")
            nlp_cmp = off.get("nlp_v3_comparativa", [])
            if nlp_cmp:
                top = max(nlp_cmp, key=lambda x: x.get("CV_F1_Mean", 0))
                st.write(f"**NLP ({top.get('Configuracion')}):** CV F1 `{top.get('CV_F1_Mean')}`")
        else:
            st.caption("Metricas offline disponibles al conectar el backend.")

    st.divider()
    st.subheader("📎 Evidencia Visual (Máx. 5 MB)")
    archivo_img = st.file_uploader(
        "Sube Diagrama, Consola o Formulario",
        type=["png", "jpg", "jpeg", "webp", "bmp"],
    )
    if archivo_img is not None:
        try:
            vista_previa = Image.open(archivo_img)
            st.image(vista_previa, caption=archivo_img.name, use_container_width=True)
            archivo_img.seek(0)
        except Exception:
            st.error("Archivo invalido: no es una imagen legible.")

    solo_imagen_btn = st.button(
        "🔍 Analizar solo imagen adjunta",
        disabled=(archivo_img is None),
        use_container_width=True,
    )

    st.divider()
    if st.button("🔄 Reiniciar sesión", use_container_width=True):
        try:
            requests.post(
                f"{st.session_state.api_url}/reset",
                json={"session_id": st.session_state.session_id},
                headers=headers_api(),
                timeout=5,
            )
        except Exception:
            pass
        st.session_state.session_id = str(uuid.uuid4())[:8]
        st.session_state.messages = []
        st.rerun()

st.title("☁️ Asistente Inteligente de Pre-Validación Cloud (GCP)")
st.markdown(
    "Valida solicitudes de **5 tipos de alta en GCP** (Permisos IAM, Service Accounts, Cómputo/BD, "
    "Storage/BigQuery/PubSub y Proyectos nuevos) combinando **NLP (TF-IDF + SVM)**, **Reglas Simbólicas** "
    "y **Visión por Computadora (ResNet50)** coordinados por un **Agente Híbrido**."
)
st.info(
    "🔒 **Aviso de Privacidad y Uso Ético:** No adjuntes datos personales sensibles, fotografías de rostros, "
    "contraseñas, tokens ni llaves privadas JSON reales. Las imágenes se procesan en memoria temporal y se eliminan tras la inferencia."
)

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("telemetry"):
            t = msg["telemetry"]
            badge = "✅ APTO ServiceNow" if t["apto_servicenow"] else "⚠️ REQUIERE AJUSTES"
            st.caption(
                f"**Dictamen:** {badge} | **Modo:** `{t['modo_ruteo']}` | "
                f"**Intención:** `{t['intencion_nlp']}` ({t['confianza_nlp'] if t['confianza_nlp'] is not None else 'N/A'}) | "
                f"**Visión:** `{t['clase_visual']}` ({t['confianza_vis'] if t['confianza_vis'] is not None else 'N/A'}) | "
                f"**Latencia:** `{t['latency_ms']} ms`"
            )

texto_chat = st.chat_input("Escribe tu solicitud de alta o consulta de gobernanza GCP...")

disparar_envio = False
texto_enviar = ""
if texto_chat is not None:
    disparar_envio = True
    texto_enviar = texto_chat
elif solo_imagen_btn and archivo_img is not None:
    disparar_envio = True
    texto_enviar = ""

if disparar_envio:
    etiqueta_usr = texto_enviar if texto_enviar else f"📎 *[Imagen enviada: {archivo_img.name}]*"
    if texto_enviar and archivo_img is not None:
        etiqueta_usr = f"{texto_enviar}\n\n📎 *[Adjunto: {archivo_img.name}]*"

    st.session_state.messages.append({"role": "user", "content": etiqueta_usr})
    with st.chat_message("user"):
        st.markdown(etiqueta_usr)

    with st.chat_message("assistant"):
        with st.spinner("Validando intención, reglas de gobernanza y evidencia visual..."):
            try:
                data_form = {"texto": texto_enviar, "session_id": st.session_state.session_id}
                files_form = None
                if archivo_img is not None:
                    archivo_img.seek(0)
                    files_form = {
                        "imagen": (archivo_img.name, archivo_img.getvalue(), archivo_img.type or "image/png")
                    }

                if files_form:
                    resp = requests.post(
                        f"{st.session_state.api_url}/predict",
                        data=data_form,
                        files=files_form,
                        headers=headers_api(),
                        timeout=60,
                    )
                else:
                    resp = requests.post(
                        f"{st.session_state.api_url}/predict",
                        json=data_form,
                        headers=headers_api(),
                        timeout=60,
                    )
                cuerpo = resp.json()

                if resp.status_code != 200 or not cuerpo.get("ok"):
                    st.error(f"⚠️ Solicitud rechazada ({resp.status_code}): {cuerpo.get('error', 'Error desconocido')}")
                else:
                    datos = cuerpo["data"]
                    telemetria = {
                        "apto_servicenow": datos["apto_servicenow"],
                        "modo_ruteo": datos["modo_ruteo"],
                        "intencion_nlp": datos["intencion_nlp"],
                        "confianza_nlp": datos["confianza_nlp"],
                        "clase_visual": datos["clase_visual"],
                        "confianza_vis": datos["confianza_vis"],
                        "latency_ms": cuerpo.get("latency_ms", 0),
                    }
                    st.markdown(datos["respuesta"])
                    badge = "✅ APTO ServiceNow" if datos["apto_servicenow"] else "⚠️ REQUIERE AJUSTES"
                    st.caption(
                        f"**Dictamen:** {badge} | **Modo:** `{datos['modo_ruteo']}` | "
                        f"**Intención:** `{datos['intencion_nlp']}` ({datos['confianza_nlp'] if datos['confianza_nlp'] is not None else 'N/A'}) | "
                        f"**Visión:** `{datos['clase_visual']}` ({datos['confianza_vis'] if datos['confianza_vis'] is not None else 'N/A'}) | "
                        f"**Latencia:** `{telemetria['latency_ms']} ms`"
                    )
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": datos["respuesta"],
                        "telemetry": telemetria,
                    })

            except requests.exceptions.Timeout:
                st.error("⏱️ Tiempo de espera agotado (>60s). Reintenta en unos segundos.")
            except requests.exceptions.ConnectionError:
                st.error("🔌 No se pudo conectar con la API Flask. Verifica la URL configurada.")
            except Exception as exc:
                st.error(f"❌ Error procesando la respuesta: {exc}")
