from __future__ import annotations

import html
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import cv2
import numpy as np
import streamlit as st
from PIL import Image, ImageDraw


# Optional YOLO model location.
DEFAULT_MODEL_PATH = Path(__file__).resolve().parent / "models" / "ui-elements.pt"


@dataclass
class UIElement:
    kind: str
    x: float
    y: float
    width: float
    height: float
    confidence: float = 1.0
    source: str = "heuristic"

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height

    def clamp(self) -> "UIElement":
        self.x = max(0.0, min(1.0, self.x))
        self.y = max(0.0, min(1.0, self.y))
        self.width = max(0.01, min(1.0 - self.x, self.width))
        self.height = max(0.01, min(1.0 - self.y, self.height))
        self.kind = self.kind.lower().strip() or "card"
        return self

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "x": round(self.x, 4),
            "y": round(self.y, 4),
            "width": round(self.width, 4),
            "height": round(self.height, 4),
            "confidence": round(self.confidence, 4),
            "source": self.source,
        }


def image_to_cv(image: Image.Image) -> np.ndarray:
    return cv2.cvtColor(np.array(image.convert("RGB")), cv2.COLOR_RGB2BGR)


def box_iou(first: UIElement, second: UIElement) -> float:
    left = max(first.x, second.x)
    top = max(first.y, second.y)
    right = min(first.right, second.right)
    bottom = min(first.bottom, second.bottom)

    intersection = max(0.0, right - left) * max(0.0, bottom - top)
    first_area = first.width * first.height
    second_area = second.width * second.height
    union = first_area + second_area - intersection

    return intersection / union if union else 0.0


def remove_duplicate_boxes(elements: Iterable[UIElement]) -> list[UIElement]:
    kept: list[UIElement] = []

    for element in sorted(elements, key=lambda item: item.confidence, reverse=True):
        duplicate = any(box_iou(element, existing) > 0.72 for existing in kept)
        if not duplicate:
            kept.append(element)

    return sorted(kept, key=lambda item: (item.y, item.x))


def heuristic_detect(image: Image.Image) -> list[UIElement]:
    """Detect outlined regions from a sketch using OpenCV."""
    frame = image_to_cv(image)
    image_height, image_width = frame.shape[:2]

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (3, 3), 0)

    threshold = cv2.adaptiveThreshold(
        gray,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        31,
        11,
    )

    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    mask = cv2.morphologyEx(threshold, cv2.MORPH_CLOSE, kernel, iterations=2)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    elements: list[UIElement] = []

    for contour in contours:
        x, y, width, height = cv2.boundingRect(contour)
        area_ratio = (width * height) / float(image_width * image_height)

        if width < max(18, image_width * 0.035):
            continue
        if height < max(12, image_height * 0.025):
            continue
        if area_ratio < 0.002 or area_ratio > 0.92:
            continue

        aspect_ratio = width / max(height, 1)
        fill_ratio = cv2.contourArea(contour) / max(width * height, 1)

        if y < image_height * 0.16 and width > image_width * 0.55:
            kind = "navbar"
        elif aspect_ratio > 3.8 and height < image_height * 0.13:
            kind = "button"
        elif aspect_ratio > 4.2:
            kind = "input"
        elif 0.65 < aspect_ratio < 1.6 and area_ratio > 0.08:
            kind = "image"
        elif fill_ratio < 0.14 and area_ratio > 0.04:
            kind = "card"
        else:
            kind = "text"

        confidence = min(0.97, max(0.42, 0.5 + area_ratio * 2.0))

        elements.append(
            UIElement(
                kind=kind,
                x=x / image_width,
                y=y / image_height,
                width=width / image_width,
                height=height / image_height,
                confidence=confidence,
            ).clamp()
        )

    # Gives the user a visible result even when the sketch has no clear contours.
    if not elements:
        elements = [
            UIElement("navbar", 0.06, 0.05, 0.88, 0.10, 0.55),
            UIElement("text", 0.10, 0.23, 0.42, 0.08, 0.50),
            UIElement("input", 0.10, 0.36, 0.50, 0.09, 0.50),
            UIElement("button", 0.10, 0.51, 0.24, 0.09, 0.50),
            UIElement("image", 0.64, 0.24, 0.25, 0.30, 0.50),
        ]

    return remove_duplicate_boxes(elements)


@st.cache_resource(show_spinner=False)
def load_yolo_model(model_path: str):
    from ultralytics import YOLO

    return YOLO(model_path)


def yolo_detect(image: Image.Image, model_path: str) -> list[UIElement]:
    """Use a custom Ultralytics model if one is available."""
    try:
        model = load_yolo_model(model_path)
    except ImportError as error:
        raise RuntimeError(
            "YOLO is not installed. Run: pip install -r requirements-yolo.txt"
        ) from error

    result = model.predict(source=np.array(image.convert("RGB")), verbose=False)[0]
    names = result.names
    image_width, image_height = image.size

    allowed_classes = {
        "button",
        "input",
        "image",
        "text",
        "navbar",
        "card",
        "checkbox",
        "icon",
    }

    elements: list[UIElement] = []

    for box in result.boxes:
        x1, y1, x2, y2 = box.xyxy[0].tolist()
        class_id = int(box.cls[0].item())
        detected_name = str(names[class_id]).lower()
        kind = detected_name if detected_name in allowed_classes else "card"

        elements.append(
            UIElement(
                kind=kind,
                x=x1 / image_width,
                y=y1 / image_height,
                width=(x2 - x1) / image_width,
                height=(y2 - y1) / image_height,
                confidence=float(box.conf[0].item()),
                source="yolo",
            ).clamp()
        )

    return remove_duplicate_boxes(elements)


def detect_elements(image: Image.Image, mode: str, model_path: str) -> list[UIElement]:
    use_yolo = mode in {"YOLO", "Auto"} and Path(model_path).exists()

    if mode == "YOLO" and not Path(model_path).exists():
        raise FileNotFoundError(f"YOLO model was not found: {model_path}")

    if use_yolo:
        return yolo_detect(image, model_path)

    return heuristic_detect(image)


def annotate_image(image: Image.Image, elements: Iterable[UIElement]) -> Image.Image:
    annotated = image.convert("RGB").copy()
    draw = ImageDraw.Draw(annotated)
    image_width, image_height = annotated.size

    colors = {
        "button": "#f97316",
        "input": "#0ea5e9",
        "image": "#22c55e",
        "text": "#a855f7",
        "navbar": "#eab308",
        "card": "#ef4444",
        "checkbox": "#14b8a6",
        "icon": "#64748b",
    }

    for index, element in enumerate(elements, start=1):
        x1 = int(element.x * image_width)
        y1 = int(element.y * image_height)
        x2 = int(element.right * image_width)
        y2 = int(element.bottom * image_height)
        color = colors.get(element.kind, "#111827")
        label = f"{index}. {element.kind} {element.confidence:.0%}"

        draw.rounded_rectangle((x1, y1, x2, y2), radius=6, outline=color, width=4)
        label_box = draw.textbbox((x1, y1), label)
        draw.rectangle(
            (x1, y1, label_box[2] + 8, label_box[3] + 5),
            fill=color,
        )
        draw.text((x1 + 4, y1 + 2), label, fill="white")

    return annotated


def element_label(element: UIElement) -> str:
    labels = {
        "button": "Continue",
        "input": "Enter your details",
        "text": "Section heading",
        "navbar": "Brand  ·  Home  ·  About  ·  Contact",
        "image": "Image",
        "card": "Card content",
        "checkbox": "Remember me",
        "icon": "Icon",
    }
    return html.escape(labels.get(element.kind, "Element"))


def element_html(element: UIElement, index: int) -> str:
    label = element_label(element)
    class_name = f'class="ui-element element-{index} {element.kind}"'

    if element.kind == "button":
        return f"<button {class_name}>{label}</button>"

    if element.kind == "input":
        return (
            f'<input {class_name} type="text" '
            f'placeholder="{label}" aria-label="{label}">'
        )

    if element.kind == "image":
        return f'<div {class_name} role="img" aria-label="{label}"><span>{label}</span></div>'

    if element.kind == "checkbox":
        return f'<label {class_name}><input type="checkbox"> <span>{label}</span></label>'

    if element.kind == "icon":
        return f'<div {class_name} aria-label="{label}">✦</div>'

    if element.kind == "navbar":
        return (
            f'<nav {class_name}><strong>Sketch<span>UI</span></strong>'
            f'<div class="nav-links">{label}</div></nav>'
        )

    if element.kind == "card":
        return (
            f'<section {class_name}><h3>{label}</h3>'
            "<p>Add supporting content here.</p></section>"
        )

    return f'<h2 {class_name}>{label}</h2>'


def generate_html(elements: Iterable[UIElement]) -> str:
    elements = list(elements)
    markup = "\n      ".join(
        element_html(element, index)
        for index, element in enumerate(elements, start=1)
    )

    positions = "\n".join(
        f"""
    .element-{index} {{
      left: {element.x * 100:.2f}%;
      top: {element.y * 100:.2f}%;
      width: {element.width * 100:.2f}%;
      min-height: {max(34, element.height * 720):.0f}px;
    }}"""
        for index, element in enumerate(elements, start=1)
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Generated UI</title>
  <style>
    :root {{
      --ink: #172033;
      --muted: #6c7484;
      --paper: #f6f1e8;
      --panel: #fffdf8;
      --line: #ded8cb;
      --accent: #eb6a3d;
      --blue: #315caa;
    }}

    * {{ box-sizing: border-box; }}

    body {{
      margin: 0;
      min-height: 100vh;
      background:
        radial-gradient(circle at 90% 0%, #f4c9a4 0, transparent 28rem),
        var(--paper);
      color: var(--ink);
      font-family: Georgia, "Times New Roman", serif;
    }}

    .page {{
      position: relative;
      width: min(100% - 32px, 1000px);
      min-height: 720px;
      margin: 24px auto;
      overflow: hidden;
      border: 1px solid var(--line);
      border-radius: 22px;
      background: rgba(255, 253, 248, .9);
      box-shadow: 0 24px 70px rgba(55, 42, 22, .14);
    }}

    .ui-element {{
      position: absolute;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 12px 16px;
      overflow: hidden;
      border: 1.5px solid var(--line);
      border-radius: 12px;
      font-family: Arial, sans-serif;
    }}

    nav.navbar {{
      justify-content: space-between;
      padding: 12px 22px;
      background: var(--ink);
      color: white;
      border: none;
      border-radius: 0;
    }}

    nav.navbar strong {{ font-family: Georgia, serif; font-size: 1.2rem; }}
    nav.navbar strong span {{ color: #f2a36f; }}
    .nav-links {{
      font-size: .78rem;
      opacity: .78;
      letter-spacing: .08em;
      text-transform: uppercase;
    }}

    button.button {{
      cursor: pointer;
      border: 0;
      background: var(--accent);
      color: white;
      font-weight: 700;
      transition: transform .18s ease, filter .18s ease;
    }}

    button.button:hover {{
      transform: translateY(-2px);
      filter: brightness(1.08);
    }}

    input.input {{
      justify-content: flex-start;
      background: white;
      color: var(--muted);
      outline: none;
    }}

    input.input:focus {{
      border-color: var(--blue);
      box-shadow: 0 0 0 4px rgba(49, 92, 170, .12);
    }}

    .image {{
      background: linear-gradient(135deg, #b8d5df, #e8c499 48%, #315caa);
      color: white;
      font-weight: 700;
      letter-spacing: .08em;
      text-transform: uppercase;
    }}

    .card {{
      display: block;
      padding: 20px;
      background: #fff;
    }}

    .card h3 {{ margin: 0 0 8px; font-size: 1.3rem; }}
    .card p {{
      margin: 0;
      color: var(--muted);
      font: .9rem/1.5 Arial, sans-serif;
    }}

    .text {{
      justify-content: flex-start;
      border-color: transparent;
      font-size: clamp(1.4rem, 3vw, 2.7rem);
      font-weight: 700;
    }}

    .checkbox {{
      justify-content: flex-start;
      border-color: transparent;
      color: var(--muted);
      font: .86rem Arial, sans-serif;
    }}

    .icon {{
      background: var(--ink);
      color: white;
      font-size: 1.4rem;
    }}
{positions}

    @media (max-width: 640px) {{
      .page {{
        min-height: 620px;
        width: calc(100% - 20px);
        margin: 10px auto;
      }}

      .nav-links {{ display: none; }}
      .ui-element {{ padding: 8px 10px; font-size: .78rem; }}
    }}
  </style>
</head>
<body>
  <main class="page">
      {markup}
  </main>
</body>
</html>"""


def setup_page() -> None:
    st.set_page_config(
        page_title="Sketch to Code",
        page_icon="✦",
        layout="wide",
    )

    st.markdown(
        """
        <style>
          [data-testid="stAppViewContainer"] { background: #f3eee5; }
          [data-testid="stSidebar"] { background: #172033; }
          [data-testid="stSidebar"] * { color: #f6f1e8 !important; }
          .hero { padding: 18px 0 8px; }
          .eyebrow {
            color: #eb6a3d;
            font: 700 .72rem Arial;
            letter-spacing: .18em;
            text-transform: uppercase;
          }
          h1 {
            color: #172033;
            font-family: Georgia, serif;
            font-size: clamp(2.4rem, 5vw, 5rem);
            line-height: .95;
            margin: 6px 0 12px;
          }
          .subhead {
            color: #6c7484;
            font: 1.05rem/1.5 Arial;
            max-width: 650px;
          }
          .panel-title {
            color: #172033;
            font: 700 .75rem Arial;
            letter-spacing: .12em;
            text-transform: uppercase;
          }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    setup_page()

    if "elements" not in st.session_state:
        st.session_state.elements = []
    if "generated_html" not in st.session_state:
        st.session_state.generated_html = ""

    st.sidebar.markdown("## Sketch to Code")
    st.sidebar.caption("Wireframe in. Working webpage out.")

    mode = st.sidebar.selectbox("Detection mode", ["Auto", "Heuristic", "YOLO"])
    model_path = st.sidebar.text_input(
        "YOLO model path",
        str(DEFAULT_MODEL_PATH),
    )

    st.markdown(
        """
        <div class="hero">
          <div class="eyebrow">Computer vision x frontend generation</div>
          <h1>Draw the interface.<br>Ship the interface.</h1>
          <p class="subhead">
            Upload a wireframe and turn its visual structure into editable HTML and CSS.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    uploaded_file = st.file_uploader(
        "Upload a sketch or UI screenshot",
        type=["png", "jpg", "jpeg", "webp"],
    )

    if uploaded_file:
        image = Image.open(uploaded_file).convert("RGB")
        image_column, detection_column = st.columns(2, gap="large")

        with image_column:
            st.markdown(
                '<div class="panel-title">Source image</div>',
                unsafe_allow_html=True,
            )
            st.image(image, use_container_width=True)

        with detection_column:
            st.markdown(
                '<div class="panel-title">Detection</div>',
                unsafe_allow_html=True,
            )

            if st.button("Detect components", type="primary", use_container_width=True):
                try:
                    with st.spinner("Finding UI components..."):
                        st.session_state.elements = detect_elements(
                            image,
                            mode,
                            model_path,
                        )
                        st.session_state.generated_html = ""
                except Exception as error:
                    st.error(str(error))

            if st.session_state.elements:
                st.image(
                    annotate_image(image, st.session_state.elements),
                    caption="Detected regions",
                    use_container_width=True,
                )

    if st.session_state.elements:
        elements = st.session_state.elements
        st.divider()

        first, second, third = st.columns(3)
        first.metric("Components", len(elements))
        second.metric("Detector", elements[0].source.title())
        average_confidence = sum(item.confidence for item in elements) / len(elements)
        third.metric("Average confidence", f"{average_confidence:.0%}")

        st.markdown(
            '<div class="panel-title">Detected component map</div>',
            unsafe_allow_html=True,
        )
        st.dataframe(
            [element.to_dict() for element in elements],
            use_container_width=True,
            hide_index=True,
        )

        if st.button("Generate code", type="primary", use_container_width=True):
            with st.spinner("Generating HTML/CSS..."):
                st.session_state.generated_html = generate_html(elements)

    if st.session_state.generated_html:
        st.divider()
        code_column, preview_column = st.columns(2, gap="large")

        with code_column:
            st.markdown(
                '<div class="panel-title">Generated HTML</div>',
                unsafe_allow_html=True,
            )
            st.code(
                st.session_state.generated_html,
                language="html",
                line_numbers=True,
            )
            st.download_button(
                "Download HTML file",
                st.session_state.generated_html,
                file_name="generated-ui.html",
                mime="text/html",
                use_container_width=True,
            )

        with preview_column:
            st.markdown(
                '<div class="panel-title">Live preview</div>',
                unsafe_allow_html=True,
            )
            st.components.v1.html(
                st.session_state.generated_html,
                height=760,
                scrolling=True,
            )


if __name__ == "__main__":
    main()
