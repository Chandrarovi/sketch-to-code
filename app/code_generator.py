from __future__ import annotations

import html
import json
from typing import Iterable

import requests

from .models import UIElement


def _label(element: UIElement, index: int) -> str:
    if element.text:
        return html.escape(element.text)
    defaults = {
        "button": "Continue",
        "input": "Enter your details",
        "text": "Section heading",
        "navbar": "Brand  ·  Home  ·  About  ·  Contact",
        "image": "Image",
        "card": "Card content",
        "checkbox": "Remember me",
        "icon": "Icon",
    }
    return html.escape(defaults.get(element.kind, f"Element {index}"))


def _element_markup(element: UIElement, index: int) -> str:
    label = _label(element, index)
    common = f'class="ui-element element-{index} {element.kind}"'
    if element.kind == "button":
        return f'<button {common}>{label}</button>'
    if element.kind == "input":
        return f'<input {common} type="text" placeholder="{label}" aria-label="{label}">'
    if element.kind == "image":
        return f'<div {common} role="img" aria-label="{label}"><span>{label}</span></div>'
    if element.kind == "checkbox":
        return f'<label {common}><input type="checkbox"> <span>{label}</span></label>'
    if element.kind == "icon":
        return f'<div {common} aria-label="{label}">✦</div>'
    if element.kind == "navbar":
        return f'<nav {common}><strong>Sketch<span>UI</span></strong><div class="nav-links">{label}</div></nav>'
    if element.kind == "card":
        return f'<section {common}><h3>{label}</h3><p>Add supporting content here.</p></section>'
    return f'<h2 {common}>{label}</h2>'


def generate_html(elements: Iterable[UIElement], title: str = "Generated interface") -> str:
    elements = list(elements)
    markup = "\n      ".join(
        _element_markup(element, index) for index, element in enumerate(elements, start=1)
    )
    positions = "\n".join(
        f"""    .element-{index} {{
      left: {element.x * 100:.2f}%;
      top: {element.y * 100:.2f}%;
      width: {element.width * 100:.2f}%;
      min-height: {max(34, element.height * 720):.0f}px;
    }}"""
        for index, element in enumerate(elements, start=1)
    )
    safe_title = html.escape(title)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{safe_title}</title>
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
      background: radial-gradient(circle at 90% 0%, #f4c9a4 0, transparent 28rem), var(--paper);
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
    .nav-links {{ font-size: .78rem; opacity: .78; letter-spacing: .08em; text-transform: uppercase; }}
    button.button {{
      cursor: pointer;
      border: 0;
      background: var(--accent);
      color: white;
      font-weight: 700;
      transition: transform .18s ease, filter .18s ease;
    }}
    button.button:hover {{ transform: translateY(-2px); filter: brightness(1.08); }}
    input.input {{
      justify-content: flex-start;
      background: white;
      color: var(--muted);
      outline: none;
    }}
    input.input:focus {{ border-color: var(--blue); box-shadow: 0 0 0 4px rgba(49, 92, 170, .12); }}
    .image {{
      background: linear-gradient(135deg, #b8d5df, #e8c499 48%, #315caa);
      color: white;
      font-weight: 700;
      letter-spacing: .08em;
      text-transform: uppercase;
    }}
    .card {{ display: block; padding: 20px; background: #fff; }}
    .card h3 {{ margin: 0 0 8px; font-size: 1.3rem; }}
    .card p {{ margin: 0; color: var(--muted); font: .9rem/1.5 Arial, sans-serif; }}
    .text {{ justify-content: flex-start; border-color: transparent; font-size: clamp(1.4rem, 3vw, 2.7rem); font-weight: 700; }}
    .checkbox {{ justify-content: flex-start; border-color: transparent; font: .86rem Arial, sans-serif; color: var(--muted); }}
    .icon {{ background: var(--ink); color: white; font-size: 1.4rem; }}
{positions}
    @media (max-width: 640px) {{
      .page {{ min-height: 620px; width: calc(100% - 20px); margin: 10px auto; }}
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


def elements_json(elements: Iterable[UIElement]) -> str:
    return json.dumps([element.to_dict() for element in elements], indent=2)


def generate_with_ollama(
    elements: Iterable[UIElement],
    model: str = "codellama:7b",
    endpoint: str = "http://localhost:11434/api/generate",
    timeout: int = 90,
) -> str:
    prompt = f"""You are a senior frontend engineer. Generate one complete self-contained HTML file.
Recreate this UI from normalized image coordinates. Use semantic HTML, responsive CSS, and no external assets.
Return only HTML, with no Markdown fences.

Detected elements:
{elements_json(elements)}
"""
    response = requests.post(
        endpoint,
        json={"model": model, "prompt": prompt, "stream": False},
        timeout=timeout,
    )
    response.raise_for_status()
    result = response.json().get("response", "").strip()
    if result.startswith("```"):
        result = result.replace("```html", "").replace("```", "").strip()
    if "<html" not in result.lower():
        raise RuntimeError("Ollama returned an incomplete HTML document.")
    return result
