"""Frame annotators, 2D tactical radar overlay, and on-frame metric rendering."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

from .config import DEFAULT_COLORS, PipelineOptions
from .pitch import (
    DEFAULT_PITCH_CONFIG,
    SoccerPitchConfiguration,
    ViewTransformer,
    draw_pitch,
    draw_points_on_pitch,
)


@dataclass
class AnnotatorBundle:
    """Lazy-created supervision annotators matching the configured team color palette."""

    vertex_label: Any
    box: Any
    box_label: Any
    ellipse: Any
    ellipse_label: Any

    @classmethod
    def create(
        cls,
        colors: Optional[List[str]] = None,
        pitch_config: SoccerPitchConfiguration = DEFAULT_PITCH_CONFIG,
    ) -> "AnnotatorBundle":
        import supervision as sv

        palette = sv.ColorPalette.from_hex(colors or DEFAULT_COLORS)
        kp_palette = sv.ColorPalette.from_hex(pitch_config.colors)
        try:
            vertex_label = sv.VertexLabelAnnotator(
                color=kp_palette,
                text_color=sv.Color.from_hex("#FFFFFF"),
                border_radius=1,
                text_thickness=2,
                text_scale=0.5,
                text_padding=1,
            )
        except Exception:
            vertex_label = sv.VertexLabelAnnotator(
                color=[sv.Color.from_hex(c) for c in pitch_config.colors],
                text_color=sv.Color.from_hex("#FFFFFF"),
                border_radius=1,
                text_thickness=2,
                text_scale=0.5,
                text_padding=1,
            )
        return cls(
            vertex_label=vertex_label,
            box=sv.BoxAnnotator(color=palette, thickness=2),
            box_label=sv.LabelAnnotator(
                color=palette,
                text_color=sv.Color.from_hex("#FFFFFF"),
                text_padding=5,
                text_thickness=1,
            ),
            ellipse=sv.EllipseAnnotator(color=palette, thickness=2),
            ellipse_label=sv.LabelAnnotator(
                color=palette,
                text_color=sv.Color.from_hex("#FFFFFF"),
                text_padding=5,
                text_thickness=1,
                text_position=sv.Position.BOTTOM_CENTER,
            ),
        )


_PITCH_BASE_CACHE: Dict[Tuple[int, int], np.ndarray] = {}


def _get_cached_pitch_base(pitch_config: SoccerPitchConfiguration) -> np.ndarray:
    """Pre-render static 2D pitch background once per `(width, length)` and copy per frame."""
    key = (int(pitch_config.width), int(pitch_config.length))
    base = _PITCH_BASE_CACHE.get(key)
    if base is None:
        base = draw_pitch(config=pitch_config)
        _PITCH_BASE_CACHE[key] = base
    return base.copy()


def render_radar(
    detections: Any,
    transformer: ViewTransformer,
    color_lookup: np.ndarray,
    ball_detections: Any,
    colors: Optional[List[str]] = None,
    pitch_config: SoccerPitchConfiguration = DEFAULT_PITCH_CONFIG,
) -> np.ndarray:
    """Render a 2D top-down tactical radar reusing an already-computed ViewTransformer."""
    import supervision as sv

    palette = colors or DEFAULT_COLORS
    radar = _get_cached_pitch_base(pitch_config)

    if len(detections) > 0:
        xy = detections.get_anchors_coordinates(anchor=sv.Position.BOTTOM_CENTER)
        transformed_xy = transformer.transform_points(points=xy)
        for idx, color_hex in enumerate(palette):
            pts = transformed_xy[color_lookup == idx]
            if len(pts) > 0:
                radar = draw_points_on_pitch(
                    pitch_config,
                    pts,
                    face_color=color_hex,
                    radius=15,
                    pitch=radar,
                )

    if ball_detections is not None and len(ball_detections.xyxy) > 0:
        ball_xy = ball_detections.get_anchors_coordinates(anchor=sv.Position.BOTTOM_CENTER)
        ball_transformed = transformer.transform_points(points=ball_xy)
        if len(ball_transformed) > 0:
            bx, by = float(ball_transformed[0][0]), float(ball_transformed[0][1])
            if -300 <= bx <= pitch_config.length + 300 and -300 <= by <= pitch_config.width + 300:
                radar = draw_points_on_pitch(
                    pitch_config,
                    ball_transformed,
                    face_color="#FFFFFF",
                    radius=8,
                    pitch=radar,
                )

    return radar


def overlay_radar(frame: np.ndarray, radar: np.ndarray, scale_div: int = 3, opacity: float = 0.5) -> np.ndarray:
    """Composite a semi-transparent radar onto the bottom-center of a video frame."""
    import supervision as sv

    h, w = frame.shape[:2]
    resized = sv.resize_image(radar, (max(1, w // scale_div), max(1, h // scale_div)))
    rh, rw = resized.shape[:2]
    rect = sv.Rect(x=w // 2 - rw // 2, y=h - rh, width=rw, height=rh)
    return sv.draw_image(frame, resized, opacity=opacity, rect=rect)


def draw_player_metrics_overlay(
    frame: np.ndarray,
    tracked_players: Any,
    merged_team_ids: np.ndarray,
    display_data: Dict[Tuple[int, int], Dict[str, Any]],
    options: PipelineOptions,
) -> np.ndarray:
    """Draw speed / cumulative distance text underneath tracked players."""
    if not (options.show_speed or options.show_distance):
        return frame

    for idx, tracker_id in enumerate(tracked_players.tracker_id):
        team = int(merged_team_ids[idx])
        data = display_data.get((team, int(tracker_id)), {})
        bbox = tracked_players.xyxy[idx]
        foot_x = int((bbox[0] + bbox[2]) * 0.5)
        foot_y = int(bbox[3])
        y_offset = 26

        if options.show_speed:
            speed_cms = data.get("speed")
            txt = f"{speed_cms * 0.036:.1f} km/h" if speed_cms is not None else "Speed: N/A"
            cv2.putText(
                frame, txt, (foot_x, foot_y + y_offset),
                cv2.FONT_HERSHEY_DUPLEX, 0.45, (255, 255, 255), 2, cv2.LINE_AA
            )
            cv2.putText(
                frame, txt, (foot_x, foot_y + y_offset),
                cv2.FONT_HERSHEY_DUPLEX, 0.45, (15, 23, 42), 1, cv2.LINE_AA
            )
            y_offset += 15

        if options.show_distance:
            dist_m = data.get("total_distance_m")
            txt = f"{dist_m:.1f} m" if dist_m is not None else "Dist: N/A"
            cv2.putText(
                frame, txt, (foot_x, foot_y + y_offset),
                cv2.FONT_HERSHEY_DUPLEX, 0.45, (255, 255, 255), 2, cv2.LINE_AA
            )
            cv2.putText(
                frame, txt, (foot_x, foot_y + y_offset),
                cv2.FONT_HERSHEY_DUPLEX, 0.45, (15, 23, 42), 1, cv2.LINE_AA
            )

    return frame
