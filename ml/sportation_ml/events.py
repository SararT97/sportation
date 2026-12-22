"""Tactical event detection: ball possession, passes, pass zones, shots, and crosses."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from .config import BALL_TRACKER_ID, PITCH_LENGTH_CM, PITCH_WIDTH_CM
from .direction import team_attacks_right_at_frame


def parse_position_tuple(val: Any) -> Optional[Tuple[float, float]]:
    """Safely parse either a `(x, y)` tuple or stringified tuple `"(x, y)"`."""
    if isinstance(val, (tuple, list)) and len(val) == 2:
        return float(val[0]), float(val[1])
    if isinstance(val, str):
        try:
            parsed = ast.literal_eval(val)
            if isinstance(parsed, (tuple, list)) and len(parsed) == 2:
                return float(parsed[0]), float(parsed[1])
        except (SyntaxError, ValueError):
            nums = re.findall(r"[-+]?\d*\.\d+|\d+", val)
            if len(nums) == 2:
                return float(nums[0]), float(nums[1])
    return None


def find_nearest_player(
    df: pd.DataFrame,
    distance_threshold: float = 200.0,
) -> pd.DataFrame:
    """Vectorized per-frame nearest player to the ball within `distance_threshold` (cm).

    Returns DataFrame with columns: `frame, nearest_player_id, team_id, distance_cm`.
    """
    valid = df.dropna(subset=["frame", "tracker_id", "position_x", "position_y"]).copy()
    ball_df = valid[valid["tracker_id"] == BALL_TRACKER_ID][
        ["frame", "position_x", "position_y"]
    ].drop_duplicates(subset=["frame"])
    players_df = valid[(valid["tracker_id"] != BALL_TRACKER_ID) & (valid["team_id"].isin([0, 1]))]

    if ball_df.empty or players_df.empty:
        return pd.DataFrame(columns=["frame", "nearest_player_id", "team_id", "distance_cm"])

    # Group players once by frame for O(N) instead of O(N^2) lookups
    players_by_frame = {
        int(f): (
            grp["tracker_id"].to_numpy(dtype=int),
            grp["team_id"].to_numpy(dtype=int),
            grp["position_x"].to_numpy(dtype=float),
            grp["position_y"].to_numpy(dtype=float),
        )
        for f, grp in players_df.groupby("frame")
    }

    rows: List[Tuple[int, int, int, float]] = []
    for row in ball_df.sort_values("frame").itertuples(index=False):
        frame = int(row.frame)
        entry = players_by_frame.get(frame)
        if entry is None:
            continue
        tids, teams, px, py = entry
        dists = np.hypot(px - float(row.position_x), py - float(row.position_y))
        min_idx = int(np.argmin(dists))
        min_dist = float(dists[min_idx])
        if min_dist < distance_threshold:
            rows.append((frame, int(tids[min_idx]), int(teams[min_idx]), round(min_dist, 2)))

    return pd.DataFrame(rows, columns=["frame", "nearest_player_id", "team_id", "distance_cm"])


def detect_passes(
    df: pd.DataFrame,
    possession_df: pd.DataFrame,
    distance_threshold: float = 100.0,
    output_path: Optional[str | Path] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame, int]:
    """Detect passes from possession transitions + ball travel distance (> `distance_threshold` cm).

    Fixes the original lookup bug by strictly indexing ball coordinates (`tracker_id == -1`).
    """
    ball_df = (
        df[df["tracker_id"] == BALL_TRACKER_ID]
        .dropna(subset=["frame", "position_x", "position_y"])
        .drop_duplicates(subset=["frame"])
    )
    ball_by_frame: Dict[int, Tuple[float, float]] = {
        int(r.frame): (float(r.position_x), float(r.position_y))
        for r in ball_df.itertuples(index=False)
    }

    passes: List[List[Any]] = []
    pass_coords: List[Dict[str, Any]] = []
    successful_passes = 0

    prev_player: Optional[int] = None
    prev_team: Optional[int] = None
    prev_ball_pos: Optional[Tuple[float, float]] = None

    for row in possession_df.sort_values("frame").itertuples(index=False):
        frame = int(row.frame)
        curr_player = int(row.nearest_player_id)
        curr_team = int(row.team_id)
        curr_ball_pos = ball_by_frame.get(frame)
        if curr_ball_pos is None:
            continue

        if (
            prev_player is not None
            and prev_ball_pos is not None
            and (curr_player != prev_player or curr_team != prev_team)
        ):
            ball_dist = float(
                np.hypot(
                    curr_ball_pos[0] - prev_ball_pos[0],
                    curr_ball_pos[1] - prev_ball_pos[1],
                )
            )
            if ball_dist > distance_threshold:
                pass_success = curr_team == prev_team
                passes.append([frame, prev_player, curr_player, prev_team, curr_team, pass_success])
                pass_coords.append(
                    {
                        "frame": frame,
                        "from_player": prev_player,
                        "from_position": prev_ball_pos,
                        "from_team": prev_team,
                        "to_player": curr_player,
                        "to_position": curr_ball_pos,
                        "to_team": curr_team,
                        "distance_m": round(ball_dist / 100.0, 2),
                        "successful": pass_success,
                    }
                )
                if pass_success:
                    successful_passes += 1

        prev_player = curr_player
        prev_team = curr_team
        prev_ball_pos = curr_ball_pos

    pass_df = pd.DataFrame(
        passes,
        columns=["frame", "from_player", "to_player", "from_team", "to_team", "successful"],
    )
    pass_coords_df = pd.DataFrame(
        pass_coords,
        columns=[
            "frame",
            "from_player",
            "from_position",
            "from_team",
            "to_player",
            "to_position",
            "to_team",
            "distance_m",
            "successful",
        ],
    )

    if output_path is not None:
        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        pass_coords_df.to_csv(dest, index=False)

    return pass_df, pass_coords_df, successful_passes


def classify_third_adjusted(
    x_pos: float,
    team_id: int,
    attacks_right: Optional[bool] = None,
    pitch_length_cm: float = PITCH_LENGTH_CM,
) -> str:
    """Classify a pitch X coordinate (cm, 0..pitch_length_cm) into defensive / middle / attacking third."""
    t1 = float(pitch_length_cm) / 3.0
    t2 = 2.0 * float(pitch_length_cm) / 3.0
    go_right = (int(team_id) == 0) if attacks_right is None else bool(attacks_right)
    if go_right:
        if x_pos < t1:
            return "defensive"
        if x_pos < t2:
            return "middle"
        return "attacking"
    if x_pos > t2:
        return "defensive"
    if x_pos > t1:
        return "middle"
    return "attacking"


def analyze_pass_zones(
    pass_coordinates_df: pd.DataFrame,
    directions: Optional[Dict[str, Any]] = None,
    pitch_length_cm: float = PITCH_LENGTH_CM,
) -> pd.DataFrame:
    """Count successful passes per team across defensive, middle, and attacking thirds."""
    zones = ["defensive", "middle", "attacking"]
    empty_result = pd.DataFrame(0, index=[0, 1], columns=zones)
    empty_result.index.name = "from_team"

    if pass_coordinates_df.empty:
        return empty_result

    successful = pass_coordinates_df[pass_coordinates_df["successful"] == True].copy()  # noqa: E712
    if successful.empty:
        return empty_result

    parsed_positions = successful["from_position"].apply(parse_position_tuple)
    valid_mask = parsed_positions.notna()
    successful = successful[valid_mask].copy()
    if successful.empty:
        return empty_result

    successful["from_x"] = parsed_positions[valid_mask].apply(lambda p: p[0])
    frames_col = successful["frame"].tolist() if "frame" in successful.columns else [None] * len(successful)
    successful["zone"] = [
        classify_third_adjusted(
            x,
            t,
            attacks_right=team_attacks_right_at_frame(directions, int(t), f) if directions else None,
            pitch_length_cm=pitch_length_cm,
        )
        for x, t, f in zip(successful["from_x"], successful["from_team"], frames_col)
    ]

    counts = successful.groupby(["from_team", "zone"]).size().unstack(fill_value=0)
    for z in zones:
        if z not in counts.columns:
            counts[z] = 0
    for tid in (0, 1):
        if tid not in counts.index:
            counts.loc[tid] = 0
    return counts.loc[[0, 1], zones]


def get_possession_with_threshold(
    df: pd.DataFrame,
    distance_threshold: float = 200.0,
) -> pd.DataFrame:
    """Return every ball frame paired with its nearest owning player ID (or None if free ball)."""
    valid = df.dropna(subset=["frame", "tracker_id", "position_x", "position_y"])
    ball_frames = (
        valid[valid["tracker_id"] == BALL_TRACKER_ID][["frame"]]
        .drop_duplicates()
        .sort_values("frame")
    )
    if ball_frames.empty:
        return pd.DataFrame(columns=["frame", "owner", "team_id"])

    nearest = find_nearest_player(df, distance_threshold=distance_threshold)
    merged = ball_frames.merge(
        nearest[["frame", "nearest_player_id", "team_id"]], on="frame", how="left"
    )
    merged = merged.rename(columns={"nearest_player_id": "owner"})
    return merged[["frame", "owner", "team_id"]]


def compute_ball_speed(df: pd.DataFrame) -> pd.DataFrame:
    """Compute per-frame ball displacement speed (cm/frame) from ball 2D coordinates."""
    ball_df = (
        df[df["tracker_id"] == BALL_TRACKER_ID]
        .dropna(subset=["frame", "position_x", "position_y"])
        .drop_duplicates(subset=["frame"])
        .sort_values("frame")
        .copy()
    )
    if ball_df.empty:
        return pd.DataFrame(columns=["frame", "position_x", "position_y", "speed"])

    ball_df["dx"] = ball_df["position_x"].diff()
    ball_df["dy"] = ball_df["position_y"].diff()
    ball_df["speed"] = np.hypot(ball_df["dx"], ball_df["dy"])
    return ball_df[["frame", "position_x", "position_y", "speed"]]


def detect_shots_and_crosses(
    possession_df: pd.DataFrame,
    ball_speed_df: pd.DataFrame,
    speed_threshold: float = 120.0,
    output_path: Optional[str | Path] = None,
    directions: Optional[Dict[str, Any]] = None,
    pitch_length_cm: float = PITCH_LENGTH_CM,
    pitch_width_cm: float = PITCH_WIDTH_CM,
) -> pd.DataFrame:
    """Detect high-velocity ball releases as `shot` (central attacking corridor) or `cross`.

    Uses stadium-aware centimeter pitch geometry (`pitch_length_cm x pitch_width_cm`):
    - Central corridor: `0.25 * W <= y <= 0.75 * W`
    - Attacking zone: within 30m of opponent goal line.
    """
    cols = ["frame", "player_id", "team_id", "x", "y", "event", "speed"]
    if possession_df.empty or ball_speed_df.empty:
        empty_df = pd.DataFrame(columns=cols)
        if output_path is not None:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            empty_df.to_csv(output_path, index=False)
        return empty_df

    ball_lookup = {
        int(r.frame): (float(r.position_x), float(r.position_y), float(r.speed))
        for r in ball_speed_df.dropna(subset=["speed"]).itertuples(index=False)
    }

    y_low = 0.25 * float(pitch_width_cm)
    y_high = 0.75 * float(pitch_width_cm)
    right_goal_zone_x = float(pitch_length_cm) - 3000.0
    left_goal_zone_x = 3000.0

    events: List[Dict[str, Any]] = []
    poss_records = possession_df.sort_values("frame").to_dict("records")

    for i in range(1, len(poss_records)):
        prev_owner = poss_records[i - 1]["owner"]
        curr_owner = poss_records[i]["owner"]
        if pd.notna(prev_owner) and pd.isna(curr_owner):
            frame = int(poss_records[i]["frame"])
            ball_info = ball_lookup.get(frame)
            if ball_info is None:
                continue
            bx, by, speed = ball_info
            if speed > speed_threshold:
                prev_team = poss_records[i - 1].get("team_id")
                if pd.notna(prev_team):
                    atk_right = team_attacks_right_at_frame(directions, int(prev_team), frame)
                    in_goal_zone = bx > right_goal_zone_x if atk_right else bx < left_goal_zone_x
                else:
                    in_goal_zone = bx > right_goal_zone_x or bx < left_goal_zone_x
                in_central_corridor = y_low <= by <= y_high
                event_type = "shot" if (in_goal_zone and in_central_corridor) else "cross"
                events.append(
                    {
                        "frame": frame,
                        "player_id": int(prev_owner),
                        "team_id": int(prev_team) if pd.notna(prev_team) else None,
                        "x": round(bx, 1),
                        "y": round(by, 1),
                        "event": event_type,
                        "speed": round(speed, 2),
                    }
                )

    result_df = pd.DataFrame(events, columns=cols)
    if output_path is not None:
        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        result_df.to_csv(dest, index=False)

    return result_df
