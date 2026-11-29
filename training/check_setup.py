from __future__ import annotations

import sys


def main() -> None:
    print(f"Python: {sys.version.split()[0]}")

    try:
        import torch

        print(f"PyTorch: {torch.__version__}")
        print(f"CUDA available: {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            print(f"GPU: {torch.cuda.get_device_name(0)}")
            print(f"CUDA runtime: {torch.version.cuda}")
        else:
            print("GPU: CPU fallback")
    except ImportError:
        print("PyTorch: NOT INSTALLED")
        print("Install the GPU build from https://pytorch.org/get-started/locally/")

    try:
        import ultralytics

        print(f"Ultralytics: {ultralytics.__version__}")
    except ImportError:
        print("Ultralytics: NOT INSTALLED")
        print("Run: python -m pip install -r requirements-yolo.txt")


if __name__ == "__main__":
    main()
