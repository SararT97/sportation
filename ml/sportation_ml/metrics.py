"""Physical & individual player metrics: running distances, speeds, possession, pass accuracy."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd

from .config import BALL_TRACKER_ID, REQUIRED_TRACKING_COLUMNS


def calculate_running_distances(
    df: pd.DataFrame,
    output_path: Optional[str | Path] = None,
    max_step_meters: float = 12.0,
    fps: float = 25.0,
) -> pd.DataFrame:
    """Calculate total running distance (m), speed zones, and sprint counts per player.

    Filters unrealistic single-frame homography jumps above `max_step_meters` so noisy frames
    do not inflate player running totals.
    """
    required = {"tracker_id", "position_x", "position_y", "team_id"}
    if not required.issubset(df.columns):
        raise ValueError(f"DataFrame must contain columns: {required}")

    fps = max(float(fps or 25.0), 1e-6)
    df_clean = df.dropna(subset=["tracker_id", "position_x", "position_y", "team_id"]).copy()
    if "frame" in df_clean.columns:
        df_clean = df_clean.sort_values("frame")

    # Convert centimeters to meters
    df_clean["position_x"] = df_clean["position_x"].astype(float) / 100.0
    df_clean["position_y"] = df_clean["position_y"].astype(float) / 100.0

    rows = []
    for (team_id, player_id), group in df_clean.groupby(["team_id", "tracker_id"]):
        dx = group["position_x"].diff()
        dy = group["position_y"].diff()
        step_dist = np.sqrt(dx**2 + dy**2).fillna(0.0)
        if max_step_meters > 0:
            step_dist = step_dist.where(step_dist <= max_step_meters, 0.0)
        total_distance = float(step_dist.sum())

        # Derive instantaneous speed (km/h): prefer CV `speed` column, else step_dist / dt
        if "frame" in group.columns:
            dt_sec = group["frame"].diff().astype(float) / fps
        else:
            dt_sec = pd.Series(1.0 / fps, index=group.index)

        if "speed" in group.columns and group["speed"].notna().any():
            inst_kmh = group["speed"].astype(float) * 0.036
        else:
            inst_kmh = (step_dist / dt_sec.where(dt_sec > 0, np.nan)) * 3.6
        inst_kmh = inst_kmh.replace([np.inf, -np.inf], np.nan)

        valid_speeds_kmh = inst_kmh.dropna()
        valid_speeds_kmh = valid_speeds_kmh[(valid_speeds_kmh >= 0.0) & (valid_speeds_kmh <= 40.0)]
        avg_speed_kmh: Optional[float] = (
            round(float(valid_speeds_kmh.mean()), 2) if not valid_speeds_kmh.empty else None
        )
        max_speed_kmh: Optional[float] = (
            round(float(valid_speeds_kmh.max()), 2) if not valid_speeds_kmh.empty else None
        )

        # Speed zone distances (meters)
        spd_clean = inst_kmh.fillna(0.0).clip(lower=0.0, upper=40.0)
        walk_m = float(step_dist[spd_clean < 7.0].sum())
        jog_m = float(step_dist[(spd_clean >= 7.0) & (spd_clean < 15.0)].sum())
        run_m = float(step_dist[(spd_clean >= 15.0) & (spd_clean < 20.0)].sum())
        hi_m = float(step_dist[(spd_clean >= 20.0) & (spd_clean < 25.0)].sum())
        sprint_m = float(step_dist[spd_clean >= 25.0].sum())

        # Sprint count: contiguous bouts >= 25 km/h lasting at least 1.0 second
        sprint_count = 0
        is_sprint = (spd_clean >= 25.0).to_numpy(dtype=bool)
        if is_sprint.any():
            frames_arr = (
                group["frame"].to_numpy(dtype=float)
                if "frame" in group.columns
                else np.arange(len(group), dtype=float)
            )
            in_bout = False
            bout_start_f = 0.0
            for idx_s, flag in enumerate(is_sprint):
                if flag and not in_bout:
                    in_bout = True
                    bout_start_f = frames_arr[idx_s]
                elif not flag and in_bout:
                    dur_s = (frames_arr[idx_s - 1] - bout_start_f) / fps + (1.0 / fps)
                    if dur_s >= 1.0:
                        sprint_count += 1
                    in_bout = False
            if in_bout:
                dur_s = (frames_arr[-1] - bout_start_f) / fps + (1.0 / fps)
                if dur_s >= 1.0:
                    sprint_count += 1

        rows.append(
            {
                "team_id": int(team_id),
                "id": int(player_id),
                "running_distance": round(total_distance, 2),
                "avg_speed_kmh": avg_speed_kmh,
                "max_speed_kmh": max_speed_kmh,
                "walk_m": round(walk_m, 2),
                "jog_m": round(jog_m, 2),
                "run_m": round(run_m, 2),
                "high_intensity_m": round(hi_m, 2),
                "sprint_m": round(sprint_m, 2),
                "sprint_count": int(sprint_count),
                "frames_tracked": int(len(group)),
            }
        )

    cols = [
        "team_id",
        "id",
        "running_distance",
        "avg_speed_kmh",
        "max_speed_kmh",
        "walk_m",
        "jog_m",
        "run_m",
        "high_intensity_m",
        "sprint_m",
        "sprint_count",
        "frames_tracked",
    ]
    result_df = pd.DataFrame(rows, columns=cols)
    if not result_df.empty:
        result_df = result_df.sort_values(by="running_distance", ascending=False).reset_index(
            drop=True
        )

    if output_path is not None:
        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        result_df.to_csv(dest, index=False)

    return result_df


def calculate_possession_percentages(
    possession_df: pd.DataFrame,
) -> Tuple[float, float]:
    """Compute deterministic `(team_0_pct, team_1_pct)` from a per-frame possession DataFrame."""
    if possession_df.empty or "team_id" not in possession_df.columns:
        return 0.0, 0.0

    valid = possession_df[possession_df["team_id"].isin([0, 1])]
    total = len(valid)
    if total == 0:
        return 0.0, 0.0

    t0 = int((valid["team_id"] == 0).sum())
    t0_pct = round((t0 / total) * 100.0, 2)
    t1_pct = round(100.0 - t0_pct, 2)
    return t0_pct, t1_pct


def compute_individual_player_stats(
    possession_df: pd.DataFrame,
    passes_df: pd.DataFrame,
    running_distances_df: Optional[pd.DataFrame] = None,
    output_path: Optional[str | Path] = None,
) -> pd.DataFrame:
    """Aggregate per-player possession, passing, ball gain/loss, and running distance metrics."""
    stats: Dict[Tuple[int, int], Dict[str, Any]] = defaultdict(
        lambda: {
            "ball_possession_count": 0,
            "pass_count": 0,
            "received_pass_count": 0,
            "successful_pass_count": 0,
            "ball_gain": 0,
            "ball_loss": 0,
            "running_distance_m": 0.0,
            "avg_speed_kmh": None,
            "max_speed_kmh": None,
            "walk_m": 0.0,
            "jog_m": 0.0,
            "run_m": 0.0,
            "high_intensity_m": 0.0,
            "sprint_m": 0.0,
            "sprint_count": 0,
        }
    )

    if not possession_df.empty:
        for row in possession_df.itertuples(index=False):
            pid = int(getattr(row, "nearest_player_id"))
            team = int(getattr(row, "team_id"))
            if team in (0, 1):
                stats[(team, pid)]["ball_possession_count"] += 1

    if not passes_df.empty:
        for row in passes_df.itertuples(index=False):
            fp = int(getattr(row, "from_player"))
            tp = int(getattr(row, "to_player"))
            ft = int(getattr(row, "from_team"))
            tt = int(getattr(row, "to_team"))
            ok = bool(getattr(row, "successful"))

            if ft in (0, 1):
                stats[(ft, fp)]["pass_count"] += 1
            if tt in (0, 1):
                stats[(tt, tp)]["received_pass_count"] += 1

            if ok:
                if ft in (0, 1):
                    stats[(ft, fp)]["successful_pass_count"] += 1
            else:
                if ft in (0, 1):
                    stats[(ft, fp)]["ball_loss"] += 1
                if tt in (0, 1):
                    stats[(tt, tp)]["ball_gain"] += 1

    if running_distances_df is not None and not running_distances_df.empty:
        for row in running_distances_df.itertuples(index=False):
            team = int(getattr(row, "team_id"))
            pid = int(getattr(row, "id"))
            if team in (0, 1) and pid != BALL_TRACKER_ID:
                entry = stats[(team, pid)]
                entry["running_distance_m"] = float(getattr(row, "running_distance"))
                if hasattr(row, "avg_speed_kmh"):
                    entry["avg_speed_kmh"] = getattr(row, "avg_speed_kmh")
                if hasattr(row, "max_speed_kmh"):
                    entry["max_speed_kmh"] = getattr(row, "max_speed_kmh")
                for zk in ("walk_m", "jog_m", "run_m", "high_intensity_m", "sprint_m"):
                    if hasattr(row, zk):
                        entry[zk] = float(getattr(row, zk) or 0.0)
                if hasattr(row, "sprint_count"):
                    entry["sprint_count"] = int(getattr(row, "sprint_count") or 0)

    rows = []
    for (team_id, player_id), s in stats.items():
        passes_made = s["pass_count"]
        acc = round((s["successful_pass_count"] / passes_made) * 100.0, 1) if passes_made > 0 else 0.0
        rows.append(
            {
                "player_id": int(player_id),
                "team_id": int(team_id),
                "running_distance_m": round(float(s["running_distance_m"]), 2),
                "avg_speed_kmh": s["avg_speed_kmh"],
                "max_speed_kmh": s["max_speed_kmh"],
                "walk_m": round(float(s["walk_m"]), 2),
                "jog_m": round(float(s["jog_m"]), 2),
                "run_m": round(float(s["run_m"]), 2),
                "high_intensity_m": round(float(s["high_intensity_m"]), 2),
                "sprint_m": round(float(s["sprint_m"]), 2),
                "sprint_count": int(s["sprint_count"]),
                "ball_possession_count": int(s["ball_possession_count"]),
                "pass_count": int(passes_made),
                "received_pass_count": int(s["received_pass_count"]),
                "successful_pass_count": int(s["successful_pass_count"]),
                "pass_accuracy_pct": acc,
                "ball_gain": int(s["ball_gain"]),
                "ball_loss": int(s["ball_loss"]),
                "gain_loss_diff": int(s["ball_gain"] - s["ball_loss"]),
            }
        )

    columns = [
        "player_id",
        "team_id",
        "running_distance_m",
        "avg_speed_kmh",
        "max_speed_kmh",
        "walk_m",
        "jog_m",
        "run_m",
        "high_intensity_m",
        "sprint_m",
        "sprint_count",
        "ball_possession_count",
        "pass_count",
        "received_pass_count",
        "successful_pass_count",
        "pass_accuracy_pct",
        "ball_gain",
        "ball_loss",
        "gain_loss_diff",
    ]
    df_out = pd.DataFrame(rows, columns=columns)
    if not df_out.empty:
        df_out = df_out.sort_values(
            by=["team_id", "running_distance_m", "player_id"],
            ascending=[True, False, True],
        ).reset_index(drop=True)

    if output_path is not None:
        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        df_out.to_csv(dest, index=False)

    return df_out


def compute_per_minute_distances(
    df: pd.DataFrame,
    fps: float = 25.0,
    max_step_meters: float = 12.0,
) -> Dict[str, list[Dict[str, float]]]:
    """Compute per-minute running distance curves keyed by `'{team_id}:{player_id}'`."""
    fps = max(float(fps or 25.0), 1e-6)
    valid = df.dropna(subset=["frame", "team_id", "tracker_id", "position_x", "position_y"]).copy()
    valid = valid[(valid["team_id"].isin([0, 1])) & (valid["tracker_id"] > 0)]
    if valid.empty:
        return {}
    valid = valid.sort_values("frame")
    valid["xm"] = valid["position_x"].astype(float) / 100.0
    valid["ym"] = valid["position_y"].astype(float) / 100.0
    valid["minute"] = (valid["frame"].astype(float) / (fps * 60.0)).astype(int) + 1

    curves: Dict[str, list[Dict[str, float]]] = {}
    for (tid, pid), grp in valid.groupby(["team_id", "tracker_id"]):
        step = np.hypot(grp["xm"].diff(), grp["ym"].diff()).fillna(0.0)
        if max_step_meters > 0:
            step = step.where(step <= max_step_meters, 0.0)
        by_min = step.groupby(grp["minute"]).sum()
        curves[f"{int(tid)}:{int(pid)}"] = [
            {"minute": int(m), "distance_m": round(float(d), 1)} for m, d in by_min.items()
        ]
    return curves


def validate_tracking_dataframe(df: pd.DataFrame) -> None:
    """Validate that an input tracking DataFrame satisfies the CV -> ML schema contract."""
    missing = REQUIRED_TRACKING_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(
            f"Tracking CSV is missing required columns: {sorted(missing)}. "
            f"Required: {sorted(REQUIRED_TRACKING_COLUMNS)}"
        )
