from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


SUPPORTED_CLASSES = [
    "button",
    "input",
    "image",
    "text",
    "navbar",
    "card",
    "checkbox",
    "icon",
]


@dataclass
class UIElement:
    """A detected UI component in image coordinates."""

    kind: str
    x: float
    y: float
    width: float
    height: float
    confidence: float = 1.0
    text: str = ""
    source: str = "heuristic"
    metadata: dict[str, Any] = field(default_factory=dict)

    def clamp(self) -> "UIElement":
        self.x = max(0.0, min(1.0, self.x))
        self.y = max(0.0, min(1.0, self.y))
        self.width = max(0.01, min(1.0 - self.x, self.width))
        self.height = max(0.01, min(1.0 - self.y, self.height))
        self.kind = self.kind.lower().strip() or "card"
        return self

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "x": round(self.x, 4),
            "y": round(self.y, 4),
            "width": round(self.width, 4),
            "height": round(self.height, 4),
            "confidence": round(self.confidence, 4),
            "text": self.text,
            "source": self.source,
        }
