from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path


def find_dataset_root(extracted: Path) -> Path:
    candidates = [extracted, *[item for item in extracted.iterdir() if item.is_dir()]]
    for candidate in candidates:
        yaml_files = list(candidate.glob("*.yaml")) + list(candidate.glob("*.yml"))
        if yaml_files:
            return candidate
    return extracted


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Import a downloaded YOLO dataset ZIP into the project data folder."
    )
    parser.add_argument(
        "--zip",
        required=True,
        dest="archive",
        help="Path to a downloaded YOLO dataset ZIP file.",
    )
    parser.add_argument(
        "--output",
        default="data",
        help="Project dataset directory.",
    )
    args = parser.parse_args()

    archive = Path(args.archive).expanduser().resolve()
    output = Path(args.output).resolve()

    if not archive.exists():
        raise SystemExit(f"Dataset ZIP not found: {archive}")
    if not zipfile.is_zipfile(archive):
        raise SystemExit(f"Not a valid ZIP file: {archive}")

    staging = output.parent / ".dataset_import"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)

    with zipfile.ZipFile(archive) as zipped:
        for member in zipped.infolist():
            member_path = Path(member.filename)
            if member_path.is_absolute() or ".." in member_path.parts:
                raise SystemExit("Unsafe path found in dataset archive.")
        zipped.extractall(staging)

    source = find_dataset_root(staging)
    output.mkdir(parents=True, exist_ok=True)

    for item in source.iterdir():
        destination = output / item.name
        if destination.exists():
            if destination.is_dir():
                shutil.copytree(item, destination, dirs_exist_ok=True)
            else:
                shutil.copy2(item, destination)
        else:
            shutil.move(str(item), str(destination))

    shutil.rmtree(staging)
    print(f"Dataset imported into: {output}")
    print("Inspect the folder and confirm it contains train/val images and labels.")
    print("Then run: python training/train.py")


if __name__ == "__main__":
    main()
