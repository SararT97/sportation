"""Automatic attack-direction detection from goalkeeper & backline pitch positions."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from .config import PITCH_LENGTH_CM

TEAM_0_GK_ID = -2
TEAM_1_GK_ID = -3


def _infer_segment_team0_attacks_right(
    seg: pd.DataFrame,
    pitch_length_cm: float = PITCH_LENGTH_CM,
) -> tuple[bool, str, float]:
    """Infer whether Team 0 attacks left->right (defends x=0) inside a frame segment.

    Returns `(team_0_attacks_right, method, confidence)`.
    """
    valid = seg.dropna(subset=["team_id", "position_x"])
    if valid.empty:
        return True, "default", 0.0

    plen = max(float(pitch_length_cm or PITCH_LENGTH_CM), 1.0)

    # 1) Prefer goalkeepers (-2 for Team 0 GK, -3 for Team 1 GK)
    gk0 = valid[valid["team_id"] == TEAM_0_GK_ID]["position_x"].astype(float)
    gk1 = valid[valid["team_id"] == TEAM_1_GK_ID]["position_x"].astype(float)

    if len(gk0) >= 3 and len(gk1) >= 3:
        x0, x1 = float(gk0.median()), float(gk1.median())
        diff = abs(x1 - x0)
        conf = min(1.0, diff / (0.6 * plen))
        return (x0 < x1), "goalkeepers", round(conf, 3)

    if len(gk0) >= 3:
        x0 = float(gk0.median())
        conf = min(1.0, abs(x0 - plen * 0.5) / (0.4 * plen))
        return (x0 < plen * 0.5), "team_0_goalkeeper", round(conf, 3)

    if len(gk1) >= 3:
        x1 = float(gk1.median())
        conf = min(1.0, abs(x1 - plen * 0.5) / (0.4 * plen))
        return (x1 > plen * 0.5), "team_1_goalkeeper", round(conf, 3)

    # 2) Fallback: compare team outfield median X positions
    t0 = valid[valid["team_id"] == 0]["position_x"].astype(float)
    t1 = valid[valid["team_id"] == 1]["position_x"].astype(float)
    if len(t0) >= 5 and len(t1) >= 5:
        x0, x1 = float(t0.median()), float(t1.median())
        diff = abs(x1 - x0)
        conf = min(1.0, diff / (0.3 * plen))
        return (x0 <= x1), "outfield_centroids", round(conf, 3)

    return True, "default", 0.0


def detect_attack_directions(
    df: pd.DataFrame,
    override_team0_attacks_right: Optional[bool] = None,
    pitch_length_cm: float = PITCH_LENGTH_CM,
) -> Dict[str, Any]:
    """Determine attack direction for Team 0 and Team 1, including halftime side flips."""
    if df.empty or "frame" not in df.columns:
        t0_right = True if override_team0_attacks_right is None else bool(override_team0_attacks_right)
        return {
            "team_0_attacks_right": t0_right,
            "team_1_attacks_right": not t0_right,
            "method": "manual" if override_team0_attacks_right is not None else "default",
            "confidence": 1.0 if override_team0_attacks_right is not None else 0.0,
            "halftime_flip_frame": None,
            "segments": [],
        }

    frames = df["frame"].dropna().astype(int)
    min_f, max_f = int(frames.min()), int(frames.max())

    if override_team0_attacks_right is not None:
        t0_right = bool(override_team0_attacks_right)
        return {
            "team_0_attacks_right": t0_right,
            "team_1_attacks_right": not t0_right,
            "method": "manual",
            "confidence": 1.0,
            "halftime_flip_frame": None,
            "segments": [
                {"start_frame": min_f, "end_frame": max_f, "team_0_attacks_right": t0_right}
            ],
        }

    # Check overall first
    overall_right, method, conf = _infer_segment_team0_attacks_right(df, pitch_length_cm=pitch_length_cm)
    segments: List[Dict[str, Any]] = [
        {"start_frame": min_f, "end_frame": max_f, "team_0_attacks_right": overall_right}
    ]
    flip_frame: Optional[int] = None

    # For long clips (>= 600 unique frames), inspect 2 halves for a clear halftime side switch
    if frames.nunique() >= 600:
        mid_f = (min_f + max_f) // 2
        h1 = df[df["frame"] <= mid_f]
        h2 = df[df["frame"] > mid_f]
        r1, m1, c1 = _infer_segment_team0_attacks_right(h1, pitch_length_cm=pitch_length_cm)
        r2, m2, c2 = _infer_segment_team0_attacks_right(h2, pitch_length_cm=pitch_length_cm)
        if r1 != r2 and c1 >= 0.35 and c2 >= 0.35:
            flip_frame = mid_f
            overall_right = r1
            method = f"{m1}_split"
            conf = round(0.5 * (c1 + c2), 3)
            segments = [
                {"start_frame": min_f, "end_frame": mid_f, "team_0_attacks_right": r1},
                {"start_frame": mid_f + 1, "end_frame": max_f, "team_0_attacks_right": r2},
            ]

    return {
        "team_0_attacks_right": overall_right,
        "team_1_attacks_right": not overall_right,
        "method": method,
        "confidence": conf,
        "halftime_flip_frame": flip_frame,
        "segments": segments,
    }


def team_attacks_right_at_frame(
    directions: Optional[Dict[str, Any]],
    team_id: int,
    frame: Optional[int] = None,
) -> bool:
    """Return True if `team_id` attacks left->right at `frame`."""
    if not directions:
        return int(team_id) == 0
    t0_right = bool(directions.get("team_0_attacks_right", True))
    if frame is not None:
        for seg in directions.get("segments") or []:
            if int(seg["start_frame"]) <= int(frame) <= int(seg["end_frame"]):
                t0_right = bool(seg["team_0_attacks_right"])
                break
    return t0_right if int(team_id) == 0 else (not t0_right)
