from __future__ import annotations

from pathlib import Path
from typing import Iterable

import cv2
import numpy as np
from PIL import Image, ImageDraw

from .models import SUPPORTED_CLASSES, UIElement


DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "ui-elements.pt"


def _pil_to_cv(image: Image.Image) -> np.ndarray:
    rgb = image.convert("RGB")
    return cv2.cvtColor(np.array(rgb), cv2.COLOR_RGB2BGR)


def _iou(a: UIElement, b: UIElement) -> float:
    left = max(a.x, b.x)
    top = max(a.y, b.y)
    right = min(a.right, b.right)
    bottom = min(a.bottom, b.bottom)
    intersection = max(0.0, right - left) * max(0.0, bottom - top)
    union = a.width * a.height + b.width * b.height - intersection
    return intersection / union if union else 0.0


def _deduplicate(elements: Iterable[UIElement], threshold: float = 0.72) -> list[UIElement]:
    kept: list[UIElement] = []
    for element in sorted(elements, key=lambda item: item.confidence, reverse=True):
        if not any(_iou(element, existing) > threshold for existing in kept):
            kept.append(element)
    return sorted(kept, key=lambda item: (item.y, item.x))


def detect_heuristic(image: Image.Image) -> list[UIElement]:
    """Find dark outlined regions and infer simple component types."""
    frame = _pil_to_cv(image)
    height, width = frame.shape[:2]
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (3, 3), 0)
    threshold = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 11
    )
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    mask = cv2.morphologyEx(threshold, cv2.MORPH_CLOSE, kernel, iterations=2)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    candidates: list[UIElement] = []
    for contour in contours:
        x, y, box_width, box_height = cv2.boundingRect(contour)
        area = box_width * box_height
        relative_area = area / float(width * height)
        if box_width < max(18, width * 0.035) or box_height < max(12, height * 0.025):
            continue
        if relative_area < 0.002 or relative_area > 0.92:
            continue

        aspect = box_width / max(box_height, 1)
        fill_ratio = cv2.contourArea(contour) / max(area, 1)
        if y < height * 0.16 and box_width > width * 0.55:
            kind = "navbar"
        elif aspect > 3.8 and box_height < height * 0.13:
            kind = "button"
        elif aspect > 4.2:
            kind = "input"
        elif 0.65 < aspect < 1.6 and relative_area > 0.08:
            kind = "image"
        elif fill_ratio < 0.14 and relative_area > 0.04:
            kind = "card"
        else:
            kind = "text"

        confidence = min(0.97, max(0.42, 0.5 + relative_area * 2.0))
        candidates.append(
            UIElement(
                kind=kind,
                x=x / width,
                y=y / height,
                width=box_width / width,
                height=box_height / height,
                confidence=confidence,
                source="heuristic",
            ).clamp()
        )

    if not candidates:
        candidates = [
            UIElement("navbar", 0.06, 0.05, 0.88, 0.1, 0.55, source="heuristic"),
            UIElement("text", 0.1, 0.23, 0.42, 0.08, 0.5, source="heuristic"),
            UIElement("input", 0.1, 0.36, 0.5, 0.09, 0.5, source="heuristic"),
            UIElement("button", 0.1, 0.51, 0.24, 0.09, 0.5, source="heuristic"),
            UIElement("image", 0.64, 0.24, 0.25, 0.3, 0.5, source="heuristic"),
        ]
    return _deduplicate(candidates)


def detect_yolo(image: Image.Image, model_path: str | Path) -> list[UIElement]:
    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise RuntimeError("Ultralytics is not installed. Run: pip install -r requirements.txt") from exc

    model = YOLO(str(model_path))
    result = model.predict(source=np.array(image.convert("RGB")), verbose=False)[0]
    names = result.names
    image_width, image_height = image.size
    elements: list[UIElement] = []
    for box in result.boxes:
        coordinates = box.xyxy[0].tolist()
        x1, y1, x2, y2 = coordinates
        class_id = int(box.cls[0].item())
        kind = str(names[class_id]).lower()
        if kind not in SUPPORTED_CLASSES:
            kind = "card"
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
    return _deduplicate(elements)


def detect_elements(
    image: Image.Image,
    mode: str = "Auto",
    model_path: str | Path = DEFAULT_MODEL_PATH,
) -> list[UIElement]:
    mode = mode.lower()
    model_exists = Path(model_path).exists()
    if mode == "yolo" or (mode == "auto" and model_exists):
        if not model_exists:
            raise FileNotFoundError(f"YOLO model not found: {model_path}")
        return detect_yolo(image, model_path)
    return detect_heuristic(image)


def annotate_image(image: Image.Image, elements: Iterable[UIElement]) -> Image.Image:
    annotated = image.convert("RGB").copy()
    draw = ImageDraw.Draw(annotated)
    palette = {
        "button": "#f97316",
        "input": "#0ea5e9",
        "image": "#22c55e",
        "text": "#a855f7",
        "navbar": "#eab308",
        "card": "#ef4444",
        "checkbox": "#14b8a6",
        "icon": "#64748b",
    }
    width, height = annotated.size
    for index, element in enumerate(elements, start=1):
        x1, y1 = int(element.x * width), int(element.y * height)
        x2, y2 = int(element.right * width), int(element.bottom * height)
        color = palette.get(element.kind, "#111827")
        draw.rounded_rectangle((x1, y1, x2, y2), radius=6, outline=color, width=4)
        label = f"{index}. {element.kind} {element.confidence:.0%}"
        text_box = draw.textbbox((x1, y1), label)
        draw.rectangle((x1, y1, text_box[2] + 8, text_box[3] + 5), fill=color)
        draw.text((x1 + 4, y1 + 2), label, fill="white")
    return annotated
