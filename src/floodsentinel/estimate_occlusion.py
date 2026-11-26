import base64
import sys
from pathlib import Path
from typing import Any

try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None

try:
    import cv2
except ImportError:
    cv2 = None

import numpy as np


def _classify_blockage_severity(occlusion_pct: float) -> str:
    if occlusion_pct >= 75.0:
        return "Critical"
    if occlusion_pct >= 50.0:
        return "High"
    if occlusion_pct >= 20.0:
        return "Medium"
    return "Low"


def _compute_occlusion_from_result(result: Any, names: dict[int, str]):
    """Compute occlusion percentage and extract structured detections from a YOLO result."""
    img_h, img_w = result.orig_shape
    boxes = result.boxes

    if len(boxes) == 0:
        return 0.0, [], None

    min_x = img_w
    min_y = img_h
    max_x = 0
    max_y = 0
    detections: list[dict[str, Any]] = []

    for box in boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        x1_c = max(0, min(img_w, x1))
        y1_c = max(0, min(img_h, y1))
        x2_c = max(0, min(img_w, x2))
        y2_c = max(0, min(img_h, y2))

        min_x = min(min_x, x1_c)
        min_y = min(min_y, y1_c)
        max_x = max(max_x, x2_c)
        max_y = max(max_y, y2_c)

        class_id = int(box.cls[0])
        class_name = names.get(class_id, str(class_id))
        conf_val = float(box.conf[0]) if getattr(box, "conf", None) is not None else 1.0
        detections.append(
            {
                "class_id": class_id,
                "class_name": class_name,
                "confidence": round(conf_val, 4),
                "bbox": [x1_c, y1_c, x2_c, y2_c],
            }
        )

    grate_w = max_x - min_x
    grate_h = max_y - min_y
    grate_area = (
        (img_w * img_h) if (grate_w <= 0 or grate_h <= 0) else (grate_w * grate_h)
    )
    grate_box = [min_x, min_y, max_x, max_y]

    mask = np.zeros((img_h, img_w), dtype=np.uint8)
    has_blockage = False

    for det in detections:
        if det["class_name"] == "Sewage blockage":
            x1_c, y1_c, x2_c, y2_c = det["bbox"]
            if x2_c > x1_c and y2_c > y1_c:
                mask[y1_c:y2_c, x1_c:x2_c] = 1
                has_blockage = True

    if not has_blockage:
        return 0.0, detections, grate_box

    occluded_area = float(np.sum(mask))
    occlusion_percentage = min((occluded_area / grate_area) * 100.0, 100.0)
    return float(occlusion_percentage), detections, grate_box


def calculate_occlusion(image_path, model=None, model_path=None, conf=0.25):
    """
    Estimates the occlusion percentage of a storm drain catch basin.
    To approximate the drain grate area without a dedicated mask, we take the
    bounding box of all detections (Defects + Sewage blockage). The occlusion is
    the union area of 'Sewage blockage' boxes divided by this estimated grate area.
    """
    if model is None:
        if model_path is None:
            raise ValueError("Either model or model_path must be provided")
        if YOLO is None:
            raise ImportError(
                "ultralytics package is required to load a YOLO model from file"
            )
        model = YOLO(model_path)

    results = model(image_path, conf=conf, verbose=False)

    for result in results:
        pct, _, _ = _compute_occlusion_from_result(result, getattr(model, "names", {}))
        return pct, result

    return 0.0, None


def detect_blockage(
    image_source: Any,
    model: Any = None,
    model_path: str | None = None,
    conf: float = 0.25,
    include_annotated_image: bool = True,
) -> dict[str, Any]:
    """
    Runs YOLOv8 inference on an image path or numpy/PIL image and returns
    structured occlusion metrics, detections, and optional annotated base64 JPEG.
    """
    if model is None:
        if model_path is None:
            raise ValueError("Either model or model_path must be provided")
        if YOLO is None:
            raise ImportError(
                "ultralytics package is required to load a YOLO model from file"
            )
        model = YOLO(model_path)

    results = model(image_source, conf=conf, verbose=False)
    for result in results:
        img_h, img_w = result.orig_shape
        names = getattr(model, "names", {0: "Defects", 1: "Sewage blockage"})
        pct, detections, grate_box = _compute_occlusion_from_result(result, names)
        pct_rounded = round(pct, 2)
        blockage_score = round(min(max(pct / 100.0, 0.0), 1.0), 4)

        annotated_b64: str | None = None
        if include_annotated_image and cv2 is not None:
            try:
                plotted = result.plot()
                ok, buf = cv2.imencode(".jpg", plotted)
                if ok:
                    annotated_b64 = base64.b64encode(buf.tobytes()).decode("ascii")
            except (RuntimeError, ValueError, TypeError, OSError):
                annotated_b64 = None

        return {
            "image_width": int(img_w),
            "image_height": int(img_h),
            "occlusion_percentage": pct_rounded,
            "blockage_score": blockage_score,
            "severity": _classify_blockage_severity(pct_rounded),
            "grate_box": grate_box,
            "detections": detections,
            "annotated_image_base64": annotated_b64,
        }

    return {
        "image_width": 0,
        "image_height": 0,
        "occlusion_percentage": 0.0,
        "blockage_score": 0.0,
        "severity": "Low",
        "grate_box": None,
        "detections": [],
        "annotated_image_base64": None,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python estimate_occlusion.py <image_path>")
        sys.exit(1)

    img_path = sys.argv[1]
    workspace_dir = Path(__file__).resolve().parent.parent.parent
    candidate_paths = [
        workspace_dir
        / "runs"
        / "detect"
        / "flood_sentinels_optimized_m-4"
        / "weights"
        / "best.pt",
        workspace_dir
        / "runs"
        / "detect"
        / "flood_sentinels_v3"
        / "weights"
        / "best.pt",
    ]
    model_path = next((p for p in candidate_paths if p.exists()), candidate_paths[-1])

    print(f"Running occlusion estimation on: {img_path}")
    pct, res = calculate_occlusion(img_path, model_path=str(model_path))
    print(f"\nEstimated Occlusion: {pct:.2f}%\n")
