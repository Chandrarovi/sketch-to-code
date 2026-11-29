from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


def choose_device(requested: str) -> str:
    if requested != "auto":
        return requested

    try:
        import torch

        return "0" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Train the UI component detector with Ultralytics YOLO."
    )
    parser.add_argument("--data", default="training/ui-elements.yaml")
    parser.add_argument("--model", default="yolo26n.pt")
    parser.add_argument("--epochs", type=int, default=80)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument(
        "--batch",
        type=int,
        default=-1,
        help="Use -1 for automatic batch sizing, or set 2/4/8 for limited VRAM.",
    )
    parser.add_argument("--device", default="auto", help="auto, cpu, 0, or 0,1")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--project", default="runs/ui-elements")
    parser.add_argument("--name", default="ui-detector")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--export", action="store_true")
    args = parser.parse_args()

    try:
        from ultralytics import YOLO
    except ImportError as error:
        raise SystemExit(
            "Ultralytics is missing. Run: python -m pip install -r requirements-yolo.txt"
        ) from error

    data_path = Path(args.data).resolve()
    if not data_path.exists():
        raise SystemExit(f"Dataset YAML not found: {data_path}")

    device = choose_device(args.device)
    print(f"Training device: {device}")
    print(f"Dataset: {data_path}")
    print(f"Model: {args.model}")

    model = YOLO(args.model)
    train_options = {
        "data": str(data_path),
        "epochs": args.epochs,
        "imgsz": args.imgsz,
        "batch": args.batch,
        "device": device,
        "workers": args.workers,
        "project": args.project,
        "name": args.name,
        "patience": 20,
        "cache": "disk",
        "plots": True,
        "exist_ok": True,
        "verbose": True,
    }

    if args.resume:
        train_options["resume"] = True

    results = model.train(**train_options)
    save_directory = Path(getattr(results, "save_dir", Path(args.project) / args.name))
    best_model = save_directory / "weights" / "best.pt"

    print(f"Best model: {best_model}")

    if best_model.exists():
        target = Path("models/ui-elements.pt")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(best_model.read_bytes())
        print(f"Application model: {target}")

    validation = model.val(
        data=str(data_path),
        imgsz=args.imgsz,
        batch=args.batch,
        device=device,
    )

    metrics = getattr(validation, "results_dict", {})
    metrics_path = save_directory / "validation_metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2, default=float), encoding="utf-8")
    print(f"Validation metrics: {metrics_path}")

    if args.export:
        exported = model.export(format="onnx")
        print(f"Exported model: {exported}")


if __name__ == "__main__":
    os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
    main()
