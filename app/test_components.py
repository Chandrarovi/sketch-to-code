from PIL import Image, ImageDraw

from app.code_generator import generate_html
from app.detector import detect_elements


def test_pipeline_smoke() -> None:
    image = Image.new("RGB", (800, 600), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((40, 30, 760, 90), outline="black", width=4)
    draw.rectangle((70, 150, 400, 205), outline="black", width=4)
    draw.rectangle((70, 240, 250, 300), outline="black", width=4)
    elements = detect_elements(image, mode="Heuristic")
    assert elements
    document = generate_html(elements)
    assert "<!doctype html>" in document
    assert "class=\"page\"" in document
