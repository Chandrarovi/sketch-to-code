from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.code_generator import elements_json, generate_html, generate_with_ollama
from app.detector import DEFAULT_MODEL_PATH, annotate_image, detect_elements


st.set_page_config(
    page_title="Sketch to Code",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      [data-testid="stAppViewContainer"] { background: #f3eee5; }
      [data-testid="stSidebar"] { background: #172033; }
      [data-testid="stSidebar"] * { color: #f6f1e8 !important; }
      .hero { padding: 18px 0 8px; }
      .eyebrow { color: #eb6a3d; font: 700 .72rem Arial; letter-spacing: .18em; text-transform: uppercase; }
      h1 { color: #172033; font-family: Georgia, serif; font-size: clamp(2.4rem, 5vw, 5rem); line-height: .95; margin: 6px 0 12px; }
      .subhead { color: #6c7484; font: 1.05rem/1.5 Arial; max-width: 650px; }
      .panel-title { color: #172033; font: 700 .75rem Arial; letter-spacing: .12em; text-transform: uppercase; }
      div[data-testid="stMetric"] { background: rgba(255,253,248,.72); border: 1px solid #ded8cb; border-radius: 12px; padding: 12px; }
    </style>
    """,
    unsafe_allow_html=True,
)

if "elements" not in st.session_state:
    st.session_state.elements = []
if "generated_html" not in st.session_state:
    st.session_state.generated_html = ""

st.sidebar.markdown("## Sketch to Code")
st.sidebar.caption("Wireframe in. Working webpage out.")
mode = st.sidebar.selectbox("Detection mode", ["Auto", "Heuristic", "YOLO"])
model_path = st.sidebar.text_input("YOLO model path", str(DEFAULT_MODEL_PATH))
generator = st.sidebar.selectbox("Code generator", ["Built-in HTML/CSS", "Ollama"])
ollama_model = st.sidebar.text_input("Ollama model", "codellama:7b", disabled=generator != "Ollama")
ollama_endpoint = st.sidebar.text_input(
    "Ollama endpoint", "http://localhost:11434/api/generate", disabled=generator != "Ollama"
)

st.markdown(
    """
    <div class="hero">
      <div class="eyebrow">Computer vision × frontend generation</div>
      <h1>Draw the interface.<br>Ship the interface.</h1>
      <p class="subhead">Upload a rough wireframe and turn its visual structure into editable HTML and CSS. The detector is replaceable, so this MVP can grow into your trained YOLO pipeline.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

uploaded = st.file_uploader("Upload a sketch or UI screenshot", type=["png", "jpg", "jpeg", "webp"])
if uploaded:
    image = Image.open(uploaded).convert("RGB")
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown('<div class="panel-title">Source image</div>', unsafe_allow_html=True)
        st.image(image, use_container_width=True)
    with right:
        st.markdown('<div class="panel-title">Detection</div>', unsafe_allow_html=True)
        if st.button("Detect components", type="primary", use_container_width=True):
            try:
                with st.spinner("Finding UI components..."):
                    st.session_state.elements = detect_elements(image, mode, model_path)
                st.session_state.generated_html = ""
            except Exception as exc:
                st.error(str(exc))
        if st.session_state.elements:
            st.image(
                annotate_image(image, st.session_state.elements),
                caption="Detected regions",
                use_container_width=True,
            )

if st.session_state.elements:
    st.divider()
    elements = st.session_state.elements
    metric_cols = st.columns(3)
    metric_cols[0].metric("Components", len(elements))
    metric_cols[1].metric("Detector", elements[0].source.title())
    metric_cols[2].metric("Avg. confidence", f"{sum(e.confidence for e in elements) / len(elements):.0%}")

    st.markdown('<div class="panel-title">Detected component map</div>', unsafe_allow_html=True)
    st.dataframe(
        [element.to_dict() for element in elements],
        use_container_width=True,
        hide_index=True,
    )

    if st.button("Generate code", type="primary", use_container_width=True):
        try:
            with st.spinner("Generating HTML/CSS..."):
                if generator == "Ollama":
                    st.session_state.generated_html = generate_with_ollama(
                        elements, ollama_model, ollama_endpoint
                    )
                else:
                    st.session_state.generated_html = generate_html(elements)
        except Exception as exc:
            st.warning(f"Ollama generation failed, so the built-in generator was used: {exc}")
            st.session_state.generated_html = generate_html(elements)

if st.session_state.generated_html:
    st.divider()
    code_col, preview_col = st.columns(2, gap="large")
    with code_col:
        st.markdown('<div class="panel-title">Generated HTML</div>', unsafe_allow_html=True)
        st.code(st.session_state.generated_html, language="html", line_numbers=True)
        st.download_button(
            "Download HTML file",
            st.session_state.generated_html,
            file_name="generated-ui.html",
            mime="text/html",
            use_container_width=True,
        )
    with preview_col:
        st.markdown('<div class="panel-title">Live preview</div>', unsafe_allow_html=True)
        st.components.v1.html(st.session_state.generated_html, height=760, scrolling=True)

with st.expander("How this MVP works"):
    st.write(
        "The current pipeline detects regions, normalizes their positions to 0..1, "
        "maps them to UI classes, and emits a positioned responsive HTML document. "
        "Use the included training script to replace the heuristic detector with a "
        "custom YOLO model once you have labeled examples."
    )
    if st.session_state.elements:
        st.code(elements_json(st.session_state.elements), language="json")
