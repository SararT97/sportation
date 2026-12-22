"""Ball tracking (Kalman filter), annotation, sliced inference, and data extraction."""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, Optional, Tuple

import cv2
import numpy as np

from .config import BALL_ENTITY_ID
from .tracking import PlayerSpeedEstimator


class BallKalmanTracker:
    """Constant-velocity 2D Kalman filter for selecting and smoothing ball detections."""

    def __init__(self) -> None:
        self.kalman = cv2.KalmanFilter(4, 2)
        self.kalman.transitionMatrix = np.array(
            [
                [1, 0, 1, 0],
                [0, 1, 0, 1],
                [0, 0, 1, 0],
                [0, 0, 0, 1],
            ],
            dtype=np.float32,
        )
        self.kalman.measurementMatrix = np.array(
            [[1, 0, 0, 0], [0, 1, 0, 0]], dtype=np.float32
        )
        self.kalman.measurementNoiseCov = np.eye(2, dtype=np.float32) * 0.5
        self.kalman.processNoiseCov = np.eye(4, dtype=np.float32) * 0.03
        self.initialized = False
        self.frames_since_seen = 999
        self.last_xy: Optional[Tuple[float, float]] = None

    def predict_next_xy(self, max_missed: int = 5) -> Optional[Tuple[float, float]]:
        """Non-mutating Kalman next-position estimate for ROI ball search when recently locked."""
        if not self.initialized or self.frames_since_seen > max_missed:
            return None
        pred = self.kalman.transitionMatrix @ self.kalman.statePost
        return (float(pred[0, 0]), float(pred[1, 0]))

    def update_points(self, xy: np.ndarray) -> Optional[int]:
        """Return index of the best matching ball detection, or None if no detections."""
        if len(xy) == 0:
            self.frames_since_seen += 1
            if self.initialized:
                self.kalman.predict()
            return None

        if not self.initialized:
            x, y = float(xy[0][0]), float(xy[0][1])
            self.kalman.statePre = np.array([[x], [y], [0.0], [0.0]], dtype=np.float32)
            self.kalman.statePost = np.array([[x], [y], [0.0], [0.0]], dtype=np.float32)
            self.initialized = True
            self.frames_since_seen = 0
            self.last_xy = (x, y)
            return 0

        prediction = self.kalman.predict()
        predicted_point = prediction[:2].flatten()
        distances = np.linalg.norm(xy - predicted_point, axis=1)
        best_idx = int(np.argmin(distances))
        bx, by = float(xy[best_idx][0]), float(xy[best_idx][1])
        measured = np.array([[np.float32(bx)], [np.float32(by)]])
        self.kalman.correct(measured)
        self.frames_since_seen = 0
        self.last_xy = (bx, by)
        return best_idx

    def update(self, detections: Any) -> Any:
        import supervision as sv

        xy = detections.get_anchors_coordinates(sv.Position.CENTER)
        best_idx = self.update_points(xy)
        if best_idx is None:
            return detections
        return detections[[best_idx]]


class BallTracker:
    """Ball tracker combining Kalman filtering with a short trajectory history buffer."""

    def __init__(self, buffer_size: int = 15) -> None:
        self.buffer: deque[np.ndarray] = deque(maxlen=buffer_size)
        self.kalman_tracker = BallKalmanTracker()

    def update(self, detections: Any) -> Any:
        import supervision as sv

        updated = self.kalman_tracker.update(detections)
        xy = updated.get_anchors_coordinates(sv.Position.CENTER)
        if len(xy) > 0:
            self.buffer.append(xy)
        return updated


class BallAnnotator:
    """Draws a color-graded trailing marker for recent ball positions."""

    def __init__(self, radius: int = 6, buffer_size: int = 15, thickness: int = 2) -> None:
        import supervision as sv

        self.color_palette = sv.ColorPalette.from_matplotlib("jet", buffer_size)
        self.buffer: deque[np.ndarray] = deque(maxlen=buffer_size)
        self.radius = radius
        self.thickness = thickness

    def interpolate_radius(self, idx: int, total: int) -> int:
        if total <= 1:
            return self.radius
        return int(1 + idx * (self.radius - 1) / (total - 1))

    def annotate(self, frame: np.ndarray, detections: Any) -> np.ndarray:
        import supervision as sv

        if detections is None or len(detections) == 0:
            return frame
        xy = detections.get_anchors_coordinates(sv.Position.BOTTOM_CENTER).astype(int)
        self.buffer.append(xy)
        for i, points in enumerate(self.buffer):
            color = self.color_palette.by_idx(i)
            rad = self.interpolate_radius(i, len(self.buffer))
            for center in points:
                frame = cv2.circle(
                    img=frame,
                    center=(int(center[0]), int(center[1])),
                    radius=rad,
                    color=color.as_bgr(),
                    thickness=self.thickness,
                )
        return frame


class BallDataExtractor:
    """Extracts 2D pitch coordinates and speed for the ball."""

    def __init__(self, ball_speed_estimator: PlayerSpeedEstimator) -> None:
        self.ball_speed_estimator = ball_speed_estimator
        self._key = (BALL_ENTITY_ID, BALL_ENTITY_ID)
        if self._key not in self.ball_speed_estimator.total_distance:
            self.ball_speed_estimator.total_distance[self._key] = 0.0

    def update(self, ball_detections: Any, frame_index: int) -> None:
        import supervision as sv

        transformer = self.ball_speed_estimator.transformer
        if transformer is None or ball_detections is None or len(ball_detections.xyxy) == 0:
            self._clear_current_state()
            return

        raw_pos = tuple(
            float(v)
            for v in ball_detections.get_anchors_coordinates(sv.Position.BOTTOM_CENTER)[0]
        )
        transformed_arr = transformer.transform_points(np.array([raw_pos], dtype=np.float32))
        if transformed_arr is None or len(transformed_arr) == 0:
            self._clear_current_state()
            return

        self.ball_speed_estimator.update(self._key, raw_pos, frame_index)

    def _clear_current_state(self) -> None:
        self.ball_speed_estimator.last_transformed_positions.pop(self._key, None)
        self.ball_speed_estimator.last_raw_positions.pop(self._key, None)
        self.ball_speed_estimator.speed.pop(self._key, None)

    def get_data(self) -> Dict[str, Any]:
        speed, total_dist_cm = self.ball_speed_estimator.get_speed_distance(self._key)
        position = self.ball_speed_estimator.last_transformed_positions.get(self._key)
        if position is None:
            speed = None
        return {
            "position": position,
            "speed": speed,
            "team_id": BALL_ENTITY_ID,
            "total_distance_m": (total_dist_cm / 100.0) if total_dist_cm is not None else 0.0,
        }


def build_ball_slicer(
    ball_detection_model: Any,
    imgsz: int = 640,
    conf: float = 0.6,
    slice_wh: Tuple[int, int] = (640, 640),
) -> Any:
    """Create a reusable InferenceSlicer compatible with both supervision <0.27 and >=0.27."""
    import inspect
    import supervision as sv

    def callback(image_slice: np.ndarray) -> Any:
        result = ball_detection_model(image_slice, imgsz=imgsz, conf=conf, verbose=False)[0]
        return sv.Detections.from_ultralytics(result)

    sig = inspect.signature(sv.InferenceSlicer.__init__)
    kwargs: Dict[str, Any] = {
        "callback": callback,
        "slice_wh": slice_wh,
        "overlap_wh": (0, 0),
    }
    if "overlap_ratio_wh" in sig.parameters:
        kwargs["overlap_ratio_wh"] = None
    return sv.InferenceSlicer(**kwargs)


def detect_ball_with_slicer(
    frame: np.ndarray,
    slicer: Any,
    ball_tracker: BallTracker,
    nms_threshold: float = 0.3,
) -> Any:
    """Run sliced ball inference, apply NMS, and update Kalman ball tracker."""
    detections = slicer(frame).with_nms(threshold=nms_threshold)
    return ball_tracker.update(detections)


def detect_ball_smart(
    frame: np.ndarray,
    ball_detection_model: Any,
    slicer: Any,
    ball_tracker: BallTracker,
    imgsz: int = 640,
    conf: float = 0.6,
    roi_size: int = 640,
    nms_threshold: float = 0.3,
) -> Any:
    """Kalman-guided single-ROI ball detection (~4-6x faster) with zero-loss full-grid fallback.

    When the ball was tracked recently, runs 1 YOLO inference on a `roi_size x roi_size` crop
    around the predicted ball coordinate. If no ball is found in that crop, immediately falls
    back to the full tiled `slicer` on the exact same frame so recall is never lost.
    """
    import supervision as sv

    pred = ball_tracker.kalman_tracker.predict_next_xy(max_missed=5)
    if pred is not None and ball_detection_model is not None:
        fh, fw = frame.shape[:2]
        if fw > roi_size or fh > roi_size:
            half = roi_size // 2
            cx, cy = int(round(pred[0])), int(round(pred[1]))
            x1 = max(0, min(fw - roi_size, cx - half))
            y1 = max(0, min(fh - roi_size, cy - half))
            x2 = min(fw, x1 + roi_size)
            y2 = min(fh, y1 + roi_size)
            crop = frame[y1:y2, x1:x2]
            if crop.size > 0:
                res = ball_detection_model(crop, imgsz=imgsz, conf=conf, verbose=False)[0]
                dets = sv.Detections.from_ultralytics(res)
                if len(dets) > 0:
                    dets.xyxy = dets.xyxy + np.array([x1, y1, x1, y1], dtype=np.float32)
                    dets = dets.with_nms(threshold=nms_threshold)
                    return ball_tracker.update(dets)

    return detect_ball_with_slicer(frame, slicer, ball_tracker, nms_threshold=nms_threshold)
