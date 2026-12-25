"""Local face embeddings using OpenCV Zoo's pretrained SFace model.

The model runs on this server; images are not sent to a paid web API.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import numpy as np

from .config import settings
from .face_mesh_engine import landmarks_to_xy, get_engine

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "face_recognition_sface_2021dec.onnx"
_recognizer = None


class FaceGeometryError(ValueError):
    """Raised when a usable, single face cannot be found for embedding extraction."""


def _get_single_face_landmarks(image_bgr: np.ndarray):
    result = get_engine().face_mesh(image_bgr)
    if not result.multi_face_landmarks:
        raise FaceGeometryError("no_face")
    if len(result.multi_face_landmarks) > 1:
        raise FaceGeometryError("multiple_faces")
    return result.multi_face_landmarks[0]


def _get_recognizer():
    global _recognizer
    if _recognizer is None:
        if not MODEL_PATH.is_file():
            raise RuntimeError(f"SFace model file is missing: {MODEL_PATH}")
        if not hasattr(cv2, "FaceRecognizerSF_create"):
            raise RuntimeError("OpenCV FaceRecognizerSF is unavailable; install opencv-contrib-python.")
        _recognizer = cv2.FaceRecognizerSF_create(str(MODEL_PATH), "")
    return _recognizer


def _sface_embedding(image_bgr: np.ndarray, points: List[Tuple[float, float]]) -> np.ndarray:
    """Align with MediaPipe's five landmarks and extract the SFace feature."""
    # FaceRecognizerSF expects image-left eye, image-right eye, nose, then
    # image-left and image-right mouth corners.
    eyes = sorted([points[33], points[263]], key=lambda p: p[0])
    mouth = sorted([points[61], points[291]], key=lambda p: p[0])
    five = [*eyes, points[1], *mouth]
    xs, ys = zip(*points)
    x1, x2 = max(0.0, min(xs)), min(float(image_bgr.shape[1] - 1), max(xs))
    y1, y2 = max(0.0, min(ys)), min(float(image_bgr.shape[0] - 1), max(ys))
    face_row = np.array(
        [[x1, y1, x2 - x1, y2 - y1, *[v for p in five for v in p]]],
        dtype=np.float32,
    )
    recognizer = _get_recognizer()
    aligned = recognizer.alignCrop(image_bgr, face_row)
    feature = recognizer.feature(aligned).astype(np.float64).reshape(-1)
    norm = np.linalg.norm(feature)
    if norm == 0:
        raise FaceGeometryError("invalid_embedding")
    return feature / norm


def _face_quality(points: List[Tuple[float, float]], image_shape, brightness: float) -> float:
    xs = [p[0] for p in points]
    w = image_shape[1]
    face_w = max(xs) - min(xs)
    size_score = float(min(1.0, face_w / (0.15 * w))) if w > 0 else 0.0
    brightness_score = float(max(0.0, 1.0 - abs(brightness - 135.0) / 135.0))
    return round(0.5 * size_score + 0.5 * brightness_score, 3)


def extract_embedding(image_bgr: np.ndarray) -> Tuple[List[float], float]:
    from .image_utils import brightness_of

    landmarks = _get_single_face_landmarks(image_bgr)
    h, w = image_bgr.shape[:2]
    points = landmarks_to_xy(landmarks, w, h)
    vector = _sface_embedding(image_bgr, points)
    quality = _face_quality(points, image_bgr.shape, brightness_of(image_bgr))
    return vector.tolist(), quality


def cosine_similarity(a: List[float], b: List[float]) -> float:
    va, vb = np.array(a, dtype=np.float64), np.array(b, dtype=np.float64)
    if va.shape != vb.shape or va.size == 0:
        return 0.0
    denom = np.linalg.norm(va) * np.linalg.norm(vb)
    if denom == 0:
        return 0.0
    return float(np.clip(np.dot(va, vb) / denom, -1.0, 1.0))


def best_match_similarity(candidate: List[float], references: List[List[float]]) -> float:
    if not references:
        return 0.0
    return max(cosine_similarity(candidate, ref) for ref in references)


def verify_face(
    image_bgr: np.ndarray, reference_embeddings: List[List[float]], threshold: Optional[float] = None
) -> Tuple[bool, float, float]:
    embedding, _quality = extract_embedding(image_bgr)
    similarity = best_match_similarity(embedding, reference_embeddings)
    effective_threshold = threshold if threshold is not None else settings.DEFAULT_FACE_MATCH_THRESHOLD
    return similarity >= effective_threshold, similarity, effective_threshold
