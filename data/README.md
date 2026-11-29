# Dataset Folder

Place training images in:

```text
images/train/
images/val/
```

Place matching YOLO label files in:

```text
labels/train/
labels/val/
```

Example:

```text
images/train/screen-001.jpg
labels/train/screen-001.txt
```

Each label line uses:

```text
class_id center_x center_y width height
```

All coordinates must be normalized from `0` to `1`.

Class IDs are defined in `../training/ui-elements.yaml`.
