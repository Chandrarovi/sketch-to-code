from __future__ import annotations

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Train a custom YOLO UI-element detector.")
    parser.add_argument("--data", default="training/ui-elements.yaml")
    parser.add_argument("--model", default="yolov8n.pt")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--device", default=None, help="Examples: cpu, 0")
    parser.add_argument("--project", default="runs/ui-elements")
    args = parser.parse_args()

    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise SystemExit(
            "Ultralytics is required. Install dependencies with: pip install -r requirements.txt"
        ) from exc

    data_path = Path(args.data)
    if not data_path.exists():
        raise SystemExit(f"Dataset config does not exist: {data_path}")

    model = YOLO(args.model)
    train_args = {
        "data": str(data_path),
        "epochs": args.epochs,
        "imgsz": args.imgsz,
        "batch": args.batch,
        "project": args.project,
        "name": "ui-elements",
        "patience": 15,
        "plots": True,
    }
    if args.device:
        train_args["device"] = args.device

    model.train(**train_args)
    best = Path(args.project) / "ui-elements" / "weights" / "best.pt"
    print(f"Training finished. Copy the best model to models/ui-elements.pt: {best}")


if __name__ == "__main__":
    main()
