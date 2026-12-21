"""Pitch geometry configuration, homography projection, keypoint extraction, and 2D drawing."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple

import cv2
import numpy as np
import numpy.typing as npt


@dataclass
class SoccerPitchConfiguration:
    """Standard 105m x 68m FIFA football pitch keypoints in centimeters."""

    width: int = 6800  # [cm]
    length: int = 10500  # [cm]
    penalty_box_width: int = 4032  # [cm]
    penalty_box_length: int = 1650  # [cm]
    goal_box_width: int = 1832  # [cm]
    goal_box_length: int = 550  # [cm]
    centre_circle_radius: int = 915  # [cm]
    penalty_spot_distance: int = 1100  # [cm]

    @property
    def vertices(self) -> List[Tuple[float, float]]:
        return [
            (0, 0),  # 1
            (0, (self.width - self.penalty_box_width) / 2),  # 2
            (0, (self.width - self.goal_box_width) / 2),  # 3
            (0, (self.width + self.goal_box_width) / 2),  # 4
            (0, (self.width + self.penalty_box_width) / 2),  # 5
            (0, self.width),  # 6
            (self.goal_box_length, (self.width - self.goal_box_width) / 2),  # 7
            (self.goal_box_length, (self.width + self.goal_box_width) / 2),  # 8
            (self.penalty_spot_distance, self.width / 2),  # 9
            (self.penalty_box_length, (self.width - self.penalty_box_width) / 2),  # 10
            (self.penalty_box_length, (self.width - self.goal_box_width) / 2),  # 11
            (self.penalty_box_length, (self.width + self.goal_box_width) / 2),  # 12
            (self.penalty_box_length, (self.width + self.penalty_box_width) / 2),  # 13
            (self.length / 2, 0),  # 14
            (self.length / 2, self.width / 2 - self.centre_circle_radius),  # 15
            (self.length / 2, self.width / 2 + self.centre_circle_radius),  # 16
            (self.length / 2, self.width),  # 17
            (self.length - self.penalty_box_length, (self.width - self.penalty_box_width) / 2),  # 18
            (self.length - self.penalty_box_length, (self.width - self.goal_box_width) / 2),  # 19
            (self.length - self.penalty_box_length, (self.width + self.goal_box_width) / 2),  # 20
            (self.length - self.penalty_box_length, (self.width + self.penalty_box_width) / 2),  # 21
            (self.length - self.penalty_spot_distance, self.width / 2),  # 22
            (self.length - self.goal_box_length, (self.width - self.goal_box_width) / 2),  # 23
            (self.length - self.goal_box_length, (self.width + self.goal_box_width) / 2),  # 24
            (self.length, 0),  # 25
            (self.length, (self.width - self.penalty_box_width) / 2),  # 26
            (self.length, (self.width - self.goal_box_width) / 2),  # 27
            (self.length, (self.width + self.goal_box_width) / 2),  # 28
            (self.length, (self.width + self.penalty_box_width) / 2),  # 29
            (self.length, self.width),  # 30
            (self.length / 2 - self.centre_circle_radius, self.width / 2),  # 31
            (self.length / 2 + self.centre_circle_radius, self.width / 2),  # 32
        ]

    edges: List[Tuple[int, int]] = field(
        default_factory=lambda: [
            (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (7, 8),
            (10, 11), (11, 12), (12, 13), (14, 15), (15, 16),
            (16, 17), (18, 19), (19, 20), (20, 21), (23, 24),
            (25, 26), (26, 27), (27, 28), (28, 29), (29, 30),
            (1, 14), (2, 10), (3, 7), (4, 8), (5, 13), (6, 17),
            (14, 25), (18, 26), (23, 27), (24, 28), (21, 29), (17, 30),
        ]
    )

    labels: List[str] = field(
        default_factory=lambda: [
            "01", "02", "03", "04", "05", "06", "07", "08", "09", "10",
            "11", "12", "13", "15", "16", "17", "18", "20", "21", "22",
            "23", "24", "25", "26", "27", "28", "29", "30", "31", "32",
            "14", "19",
        ]
    )

    colors: List[str] = field(
        default_factory=lambda: [
            "#FF1493", "#FF1493", "#FF1493", "#FF1493", "#FF1493", "#FF1493",
            "#FF1493", "#FF1493", "#FF1493", "#FF1493", "#FF1493", "#FF1493",
            "#FF1493", "#00BFFF", "#00BFFF", "#00BFFF", "#00BFFF", "#FF6347",
            "#FF6347", "#FF6347", "#FF6347", "#FF6347", "#FF6347", "#FF6347",
            "#FF6347", "#FF6347", "#FF6347", "#FF6347", "#FF6347", "#FF6347",
            "#00BFFF", "#00BFFF",
        ]
    )


DEFAULT_PITCH_CONFIG = SoccerPitchConfiguration()


class ViewTransformer:
    """Homography-based 2D perspective transformer between camera pixels and pitch cm."""

    def __init__(
        self,
        source: npt.NDArray[np.float32],
        target: npt.NDArray[np.float32],
    ) -> None:
        source = np.asarray(source, dtype=np.float32)
        target = np.asarray(target, dtype=np.float32)
        if source.shape != target.shape:
            raise ValueError("Source and target must have the same shape.")
        if source.ndim != 2 or source.shape[1] != 2:
            raise ValueError("Source and target points must be (N, 2) 2D coordinates.")
        if source.shape[0] < 4:
            raise ValueError("At least 4 point correspondences are required for homography.")

        self.m, _ = cv2.findHomography(source, target)
        if self.m is None:
            raise ValueError("Homography matrix could not be calculated.")

    def transform_points(self, points: npt.NDArray[np.float32]) -> npt.NDArray[np.float32]:
        points = np.asarray(points, dtype=np.float32)
        if points.size == 0:
            return points.reshape(0, 2)
        if points.ndim != 2 or points.shape[1] != 2:
            raise ValueError("Points must be (N, 2) 2D coordinates.")
        reshaped = points.reshape(-1, 1, 2)
        transformed = cv2.perspectiveTransform(reshaped, self.m)
        return transformed.reshape(-1, 2).astype(np.float32)

    def transform_image(
        self, image: npt.NDArray[np.uint8], resolution_wh: Tuple[int, int]
    ) -> npt.NDArray[np.uint8]:
        if image.ndim not in (2, 3):
            raise ValueError("Image must be grayscale (2D) or color (3D).")
        return cv2.warpPerspective(image, self.m, resolution_wh)


@dataclass
class PitchKeypoints:
    """Lightweight container matching `keypoints.xy` shape `(1, N, 2)`."""

    xy: np.ndarray


def extract_pitch_keypoints(
    frame: np.ndarray,
    pitch_detection_model: Any,
    conf: float = 0.5,
    n_vertices: int = 32,
    class_to_vertex: Optional[np.ndarray] = None,
    imgsz: int = 640,
) -> PitchKeypoints:
    """Extract pitch keypoints from either a YOLO pose/keypoint model OR a 32-class bbox model.

    Automatically supports both:
    - Keypoint models (`result.keypoints is not None`)
    - Bbox-per-keypoint models (`pitch_tuana_yolov8.pt`, classes 0..31)
    """
    result = pitch_detection_model(frame, imgsz=imgsz, conf=conf, verbose=False)[0]

    # Case 1: Native YOLO keypoint model
    if getattr(result, "keypoints", None) is not None and result.keypoints.xy is not None:
        kp_xy = result.keypoints.xy.detach().cpu().numpy().astype(np.float32)
        if kp_xy.ndim == 3 and kp_xy.shape[0] > 0:
            return PitchKeypoints(xy=kp_xy[:1])

    # Case 2: 32-class bounding-box keypoint detector
    if class_to_vertex is None:
        class_to_vertex = np.arange(n_vertices, dtype=int)

    kp_xy = np.zeros((n_vertices, 2), dtype=np.float32)
    kp_best = np.full((n_vertices,), -1.0, dtype=np.float32)

    boxes = getattr(result, "boxes", None)
    if boxes is not None and len(boxes) > 0:
        xyxy = boxes.xyxy.detach().cpu().numpy()
        cids = boxes.cls.detach().cpu().numpy().astype(int)
        confs = boxes.conf.detach().cpu().numpy()

        for i, cid in enumerate(cids):
            if 0 <= cid < len(class_to_vertex):
                v_idx = int(class_to_vertex[cid])
                if 0 <= v_idx < n_vertices:
                    x1, y1, x2, y2 = xyxy[i]
                    cx = float((x1 + x2) * 0.5)
                    cy = float((y1 + y2) * 0.5)
                    c = float(confs[i]) if i < len(confs) else 0.0
                    if c > kp_best[v_idx]:
                        kp_best[v_idx] = c
                        kp_xy[v_idx] = (cx, cy)

    return PitchKeypoints(xy=kp_xy[None, ...])


def compute_view_transformer(
    keypoints: PitchKeypoints,
    config: SoccerPitchConfiguration = DEFAULT_PITCH_CONFIG,
    min_points: int = 4,
) -> Optional[ViewTransformer]:
    """Compute a ViewTransformer from detected pitch keypoints, or return None if insufficient."""
    if keypoints.xy.shape[0] == 0:
        return None
    pts = keypoints.xy[0]
    vertices = np.asarray(config.vertices, dtype=np.float32)
    n = min(len(pts), len(vertices))
    pts = pts[:n]
    vertices = vertices[:n]

    mask = (pts[:, 0] > 1.0) & (pts[:, 1] > 1.0)
    src = pts[mask].astype(np.float32)
    dst = vertices[mask].astype(np.float32)
    if src.shape[0] < min_points:
        return None
    try:
        return ViewTransformer(src, dst)
    except ValueError:
        return None


def _hex_to_bgr(color: str | Tuple[int, int, int]) -> Tuple[int, int, int]:
    if isinstance(color, tuple):
        return color
    hex_str = color.lstrip("#")
    r, g, b = int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16)
    return (b, g, r)


def draw_pitch(
    config: SoccerPitchConfiguration = DEFAULT_PITCH_CONFIG,
    background_color: Tuple[int, int, int] = (34, 139, 34),
    line_color: Tuple[int, int, int] = (255, 255, 255),
    padding: int = 50,
    line_thickness: int = 4,
    point_radius: int = 8,
    scale: float = 0.1,
) -> np.ndarray:
    """Render a clean 2D top-down football pitch image in BGR format."""
    scaled_width = int(config.width * scale)
    scaled_length = int(config.length * scale)
    scaled_circle_radius = int(config.centre_circle_radius * scale)
    scaled_penalty_spot_distance = int(config.penalty_spot_distance * scale)

    bg_bgr = _hex_to_bgr(background_color) if isinstance(background_color, str) else background_color
    ln_bgr = _hex_to_bgr(line_color) if isinstance(line_color, str) else line_color

    pitch_image = np.ones(
        (scaled_width + 2 * padding, scaled_length + 2 * padding, 3), dtype=np.uint8
    ) * np.array(bg_bgr, dtype=np.uint8)

    for start, end in config.edges:
        p1 = (
            int(config.vertices[start - 1][0] * scale) + padding,
            int(config.vertices[start - 1][1] * scale) + padding,
        )
        p2 = (
            int(config.vertices[end - 1][0] * scale) + padding,
            int(config.vertices[end - 1][1] * scale) + padding,
        )
        cv2.line(pitch_image, p1, p2, ln_bgr, line_thickness)

    center = (scaled_length // 2 + padding, scaled_width // 2 + padding)
    cv2.circle(pitch_image, center, scaled_circle_radius, ln_bgr, line_thickness)

    for spot in (
        (scaled_penalty_spot_distance + padding, scaled_width // 2 + padding),
        (scaled_length - scaled_penalty_spot_distance + padding, scaled_width // 2 + padding),
    ):
        cv2.circle(pitch_image, spot, point_radius, ln_bgr, -1)

    return pitch_image


def draw_points_on_pitch(
    config: SoccerPitchConfiguration,
    xy: np.ndarray,
    face_color: str | Tuple[int, int, int] = "#FF0000",
    edge_color: str | Tuple[int, int, int] = "#000000",
    radius: int = 10,
    thickness: int = 2,
    padding: int = 50,
    scale: float = 0.1,
    pitch: Optional[np.ndarray] = None,
) -> np.ndarray:
    """Plot 2D pitch coordinates (in cm) onto a 2D pitch canvas."""
    if pitch is None:
        pitch = draw_pitch(config=config, padding=padding, scale=scale)
    face_bgr = _hex_to_bgr(face_color)
    edge_bgr = _hex_to_bgr(edge_color)
    for point in xy:
        scaled = (int(point[0] * scale) + padding, int(point[1] * scale) + padding)
        cv2.circle(pitch, scaled, radius, face_bgr, -1)
        cv2.circle(pitch, scaled, radius, edge_bgr, thickness)
    return pitch


def draw_paths_on_pitch(
    config: SoccerPitchConfiguration,
    paths: List[np.ndarray],
    color: str | Tuple[int, int, int] = "#FFFFFF",
    thickness: int = 2,
    padding: int = 50,
    scale: float = 0.1,
    pitch: Optional[np.ndarray] = None,
) -> np.ndarray:
    """Draw trajectory polylines on a 2D pitch canvas."""
    if pitch is None:
        pitch = draw_pitch(config=config, padding=padding, scale=scale)
    line_bgr = _hex_to_bgr(color)
    for path in paths:
        scaled_path = [
            (int(p[0] * scale) + padding, int(p[1] * scale) + padding)
            for p in path
            if p.size > 0
        ]
        for i in range(len(scaled_path) - 1):
            cv2.line(pitch, scaled_path[i], scaled_path[i + 1], line_bgr, thickness)
    return pitch
