"""Tactical shape metrics, interactive 2D replay payloads, timelines, events, and heatmap grids."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from .config import BALL_TRACKER_ID, PITCH_LENGTH_CM, PITCH_WIDTH_CM
from .direction import team_attacks_right_at_frame
from .events import parse_position_tuple


def _convex_hull_area_m2(pts_m: np.ndarray) -> float:
    """Compute 2D convex hull area in square meters for an (N, 2) array of points."""
    if len(pts_m) < 3:
        return 0.0
    try:
        from scipy.spatial import ConvexHull

        hull = ConvexHull(pts_m)
        # In 2D, ConvexHull.volume is the area and .area is the perimeter
        return round(float(hull.volume), 1)
    except Exception:
        # Degenerate (collinear) points or missing scipy fallback
        span_x = float(pts_m[:, 0].max() - pts_m[:, 0].min())
        span_y = float(pts_m[:, 1].max() - pts_m[:, 1].min())
        return round(0.5 * span_x * span_y, 1)


def compute_team_shape_for_frame(
    pts_cm: np.ndarray,
    attacks_right: bool = True,
    pitch_length_cm: float = PITCH_LENGTH_CM,
    pitch_width_cm: float = PITCH_WIDTH_CM,
) -> Dict[str, Optional[float]]:
    """Compute team width, depth, compactness (hull m^2), and defensive line height (m)."""
    if len(pts_cm) < 2:
        return {
            "width_m": None,
            "depth_m": None,
            "compactness_m2": None,
            "defensive_line_m": None,
            "centroid_x_m": None,
            "centroid_y_m": None,
        }

    pitch_l_m = float(pitch_length_cm) / 100.0
    pitch_w_m = float(pitch_width_cm) / 100.0
    pts_m = pts_cm.astype(np.float64) / 100.0
    xs = np.clip(pts_m[:, 0], 0.0, pitch_l_m)
    ys = np.clip(pts_m[:, 1], 0.0, pitch_w_m)
    clipped = np.column_stack([xs, ys])

    width_m = round(float(ys.max() - ys.min()), 2)
    depth_m = round(float(xs.max() - xs.min()), 2)
    compactness_m2 = _convex_hull_area_m2(clipped)

    # Defensive line: average distance from own goal line of the 4 deepest outfield players
    k = min(4, len(xs))
    if attacks_right:
        deepest = np.sort(xs)[:k]
        def_line_m = float(deepest.mean())
    else:
        deepest = np.sort(xs)[-k:]
        def_line_m = float(pitch_l_m - deepest.mean())

    return {
        "width_m": width_m,
        "depth_m": depth_m,
        "compactness_m2": compactness_m2,
        "defensive_line_m": round(def_line_m, 2),
        "centroid_x_m": round(float(xs.mean()), 2),
        "centroid_y_m": round(float(ys.mean()), 2),
    }


def compute_timeline_payload(
    df: pd.DataFrame,
    possession_df: pd.DataFrame,
    fps: float,
    directions: Optional[Dict[str, Any]] = None,
    pitch_length_cm: float = PITCH_LENGTH_CM,
    pitch_width_cm: float = PITCH_WIDTH_CM,
) -> Dict[str, Any]:
    """Build 1 Hz match timeline: rolling possession, team width/depth/compactness/defensive line."""
    fps = max(float(fps or 25.0), 1e-6)
    valid = df.dropna(subset=["frame", "team_id", "tracker_id", "position_x", "position_y"]).copy()
    if valid.empty:
        return {"interval_sec": 1, "points": [], "team_averages": {"0": {}, "1": {}}}

    valid["frame"] = valid["frame"].astype(int)
    valid["sec"] = (valid["frame"] / fps).astype(int)

    # Possession per second
    poss_by_sec: Dict[int, Tuple[int, int]] = {}
    if not possession_df.empty and "frame" in possession_df.columns:
        p = possession_df[possession_df["team_id"].isin([0, 1])].copy()
        if not p.empty:
            p["sec"] = (p["frame"].astype(int) / fps).astype(int)
            for sec, grp in p.groupby("sec"):
                c0 = int((grp["team_id"] == 0).sum())
                c1 = int((grp["team_id"] == 1).sum())
                poss_by_sec[int(sec)] = (c0, c1)

    max_sec = int(valid["sec"].max())
    min_sec = int(valid["sec"].min())

    # Pick one representative frame per second (median frame in that second) for fast tactical shape
    outfield = valid[(valid["team_id"].isin([0, 1])) & (valid["tracker_id"] > 0)]
    rep_frames: Dict[int, int] = {}
    for sec, grp in outfield.groupby("sec"):
        frames_u = np.sort(grp["frame"].unique())
        rep_frames[int(sec)] = int(frames_u[len(frames_u) // 2])

    rep_set = set(rep_frames.values())
    sub = outfield[outfield["frame"].isin(rep_set)]
    by_frame = {int(f): grp for f, grp in sub.groupby("frame")}

    points: List[Dict[str, Any]] = []
    cum0, cum1 = 0, 0
    acc_shape: Dict[int, Dict[str, List[float]]] = {
        0: {"width_m": [], "depth_m": [], "compactness_m2": [], "defensive_line_m": []},
        1: {"width_m": [], "depth_m": [], "compactness_m2": [], "defensive_line_m": []},
    }

    for sec in range(min_sec, max_sec + 1):
        c0, c1 = poss_by_sec.get(sec, (0, 0))
        cum0 += c0
        cum1 += c1

        # Rolling 10-second window for smooth momentum chart
        w0, w1 = 0, 0
        for s_back in range(max(min_sec, sec - 9), sec + 1):
            b0, b1 = poss_by_sec.get(s_back, (0, 0))
            w0 += b0
            w1 += b1
        if w0 + w1 > 0:
            roll_t0 = round((w0 / (w0 + w1)) * 100.0, 1)
            roll_t1 = round(100.0 - roll_t0, 1)
        elif cum0 + cum1 > 0:
            roll_t0 = round((cum0 / (cum0 + cum1)) * 100.0, 1)
            roll_t1 = round(100.0 - roll_t0, 1)
        else:
            roll_t0, roll_t1 = 50.0, 50.0

        f_rep = rep_frames.get(sec)
        grp = by_frame.get(f_rep) if f_rep is not None else None
        shapes: Dict[int, Dict[str, Optional[float]]] = {}
        speeds: Dict[int, Optional[float]] = {0: None, 1: None}

        for tid in (0, 1):
            if grp is not None:
                t_grp = grp[grp["team_id"] == tid]
                pts = t_grp[["position_x", "position_y"]].to_numpy(dtype=np.float64)
                atk_r = team_attacks_right_at_frame(directions, tid, f_rep)
                sh = compute_team_shape_for_frame(
                    pts,
                    attacks_right=atk_r,
                    pitch_length_cm=pitch_length_cm,
                    pitch_width_cm=pitch_width_cm,
                )
                if "speed" in t_grp.columns and t_grp["speed"].notna().any():
                    sp = t_grp["speed"].dropna().astype(float) * 0.036
                    sp = sp[sp <= 40.0]
                    if not sp.empty:
                        speeds[tid] = round(float(sp.mean()), 2)
            else:
                sh = {
                    "width_m": None,
                    "depth_m": None,
                    "compactness_m2": None,
                    "defensive_line_m": None,
                    "centroid_x_m": None,
                    "centroid_y_m": None,
                }
            shapes[tid] = sh
            for k in ("width_m", "depth_m", "compactness_m2", "defensive_line_m"):
                if sh[k] is not None:
                    acc_shape[tid][k].append(float(sh[k]))

        block_dist = None
        if shapes[0]["centroid_x_m"] is not None and shapes[1]["centroid_x_m"] is not None:
            block_dist = round(
                float(
                    np.hypot(
                        shapes[0]["centroid_x_m"] - shapes[1]["centroid_x_m"],
                        shapes[0]["centroid_y_m"] - shapes[1]["centroid_y_m"],
                    )
                ),
                2,
            )

        points.append(
            {
                "sec": sec,
                "frame": f_rep if f_rep is not None else int(round(sec * fps)),
                "poss_0": roll_t0,
                "poss_1": roll_t1,
                "t0_width": shapes[0]["width_m"],
                "t0_depth": shapes[0]["depth_m"],
                "t0_compact": shapes[0]["compactness_m2"],
                "t0_def_line": shapes[0]["defensive_line_m"],
                "t0_speed": speeds[0],
                "t1_width": shapes[1]["width_m"],
                "t1_depth": shapes[1]["depth_m"],
                "t1_compact": shapes[1]["compactness_m2"],
                "t1_def_line": shapes[1]["defensive_line_m"],
                "t1_speed": speeds[1],
                "block_dist": block_dist,
            }
        )

    team_avgs: Dict[str, Dict[str, Optional[float]]] = {}
    for tid in (0, 1):
        team_avgs[str(tid)] = {
            k: (round(float(np.mean(vals)), 2) if vals else None)
            for k, vals in acc_shape[tid].items()
        }

    return {"interval_sec": 1, "points": points, "team_averages": team_avgs}


def build_replay_payload(
    df: pd.DataFrame,
    fps: float,
    target_hz: float = 5.0,
    pitch_length_cm: float = PITCH_LENGTH_CM,
    pitch_width_cm: float = PITCH_WIDTH_CM,
) -> Dict[str, Any]:
    """Build compact 5 Hz 2D tactical replay data synced to video timestamps."""
    fps = max(float(fps or 25.0), 1e-6)
    step = max(1, int(round(fps / max(target_hz, 0.5))))

    valid = df.dropna(subset=["frame", "team_id", "tracker_id", "position_x", "position_y"]).copy()
    if valid.empty:
        return {
            "fps": round(fps, 3),
            "sample_step": step,
            "pitch_length_m": round(float(pitch_length_cm) / 100.0, 2),
            "pitch_width_m": round(float(pitch_width_cm) / 100.0, 2),
            "frames": [],
        }

    valid["frame"] = valid["frame"].astype(int)
    unique_frames = np.sort(valid["frame"].unique())
    sampled = set(int(f) for f in unique_frames[::step])
    sub = valid[valid["frame"].isin(sampled)]

    has_speed = "speed" in sub.columns
    frames_out: List[Dict[str, Any]] = []

    for frame_id, grp in sub.groupby("frame", sort=True):
        ball_xy: Optional[List[float]] = None
        players_arr: List[List[Any]] = []
        for r in grp.itertuples(index=False):
            tid = int(r.team_id)
            pid = int(r.tracker_id)
            xm = round(float(r.position_x) / 100.0, 2)
            ym = round(float(r.position_y) / 100.0, 2)
            if pid == BALL_TRACKER_ID or tid == BALL_TRACKER_ID:
                ball_xy = [xm, ym]
            else:
                spd = 0.0
                if has_speed and pd.notna(r.speed):
                    spd = round(min(40.0, float(r.speed) * 0.036), 1)
                players_arr.append([tid, pid, xm, ym, spd])

        frames_out.append(
            {
                "f": int(frame_id),
                "t": round(float(frame_id) / fps, 2),
                "p": players_arr,
                "b": ball_xy,
            }
        )

    return {
        "fps": round(fps, 3),
        "sample_step": step,
        "pitch_length_m": round(float(pitch_length_cm) / 100.0, 2),
        "pitch_width_m": round(float(pitch_width_cm) / 100.0, 2),
        "frames": frames_out,
    }


def build_events_payload(
    pass_coords_df: pd.DataFrame,
    shots_crosses_df: pd.DataFrame,
    fps: float,
) -> List[Dict[str, Any]]:
    """Combine passes, turnovers, shots, and crosses into one timestamped clickable list."""
    fps = max(float(fps or 25.0), 1e-6)
    events: List[Dict[str, Any]] = []
    idx = 1

    if not pass_coords_df.empty:
        for r in pass_coords_df.itertuples(index=False):
            frame = int(r.frame)
            ok = bool(r.successful)
            fp = parse_position_tuple(r.from_position)
            tp = parse_position_tuple(r.to_position)
            events.append(
                {
                    "id": f"ev-{idx}",
                    "type": "pass" if ok else "turnover",
                    "frame": frame,
                    "time_sec": round(frame / fps, 2),
                    "team_id": int(r.from_team),
                    "player_id": int(r.from_player),
                    "to_team_id": int(r.to_team),
                    "to_player_id": int(r.to_player),
                    "successful": ok,
                    "distance_m": round(float(r.distance_m), 2) if pd.notna(r.distance_m) else None,
                    "x_m": round(fp[0] / 100.0, 2) if fp else None,
                    "y_m": round(fp[1] / 100.0, 2) if fp else None,
                    "to_x_m": round(tp[0] / 100.0, 2) if tp else None,
                    "to_y_m": round(tp[1] / 100.0, 2) if tp else None,
                }
            )
            idx += 1

    if not shots_crosses_df.empty:
        for r in shots_crosses_df.itertuples(index=False):
            frame = int(r.frame)
            events.append(
                {
                    "id": f"ev-{idx}",
                    "type": str(r.event),
                    "frame": frame,
                    "time_sec": round(frame / fps, 2),
                    "team_id": int(r.team_id) if pd.notna(r.team_id) else None,
                    "player_id": int(r.player_id) if pd.notna(r.player_id) else None,
                    "x_m": round(float(r.x) / 100.0, 2) if pd.notna(r.x) else None,
                    "y_m": round(float(r.y) / 100.0, 2) if pd.notna(r.y) else None,
                    "speed_ms": round(float(r.speed) * fps / 100.0, 2) if pd.notna(r.speed) else None,
                }
            )
            idx += 1

    events.sort(key=lambda e: (e["frame"], e["id"]))
    return events


def build_pass_network_payload(
    df: pd.DataFrame,
    pass_coords_df: pd.DataFrame,
    pitch_length_cm: float = PITCH_LENGTH_CM,
    pitch_width_cm: float = PITCH_WIDTH_CM,
) -> Dict[str, Any]:
    """Return average player coordinates and directed pass counts for interactive pass networks."""
    out: Dict[str, Any] = {}
    pitch_l_m = float(pitch_length_cm) / 100.0
    pitch_w_m = float(pitch_width_cm) / 100.0
    valid = df.dropna(subset=["team_id", "tracker_id", "position_x", "position_y"])
    for tid in (0, 1):
        t_df = valid[(valid["team_id"] == tid) & (valid["tracker_id"] > 0)]
        nodes: List[Dict[str, Any]] = []
        pos_map: Dict[int, Tuple[float, float]] = {}
        if not t_df.empty:
            for pid, grp in t_df.groupby("tracker_id"):
                xm = round(float(np.clip(grp["position_x"].mean() / 100.0, 0.0, pitch_l_m)), 2)
                ym = round(float(np.clip(grp["position_y"].mean() / 100.0, 0.0, pitch_w_m)), 2)
                pos_map[int(pid)] = (xm, ym)

        edges: List[Dict[str, Any]] = []
        pass_counts: Dict[int, int] = {}
        if not pass_coords_df.empty:
            ok = pass_coords_df[
                (pass_coords_df["from_team"] == tid) & (pass_coords_df["successful"] == True)  # noqa: E712
            ]
            if not ok.empty:
                for (fp, tp), grp in ok.groupby(["from_player", "to_player"]):
                    fp_i, tp_i = int(fp), int(tp)
                    cnt = int(len(grp))
                    pass_counts[fp_i] = pass_counts.get(fp_i, 0) + cnt
                    pass_counts[tp_i] = pass_counts.get(tp_i, 0) + cnt
                    if fp_i in pos_map and tp_i in pos_map and fp_i != tp_i:
                        edges.append({"from": fp_i, "to": tp_i, "count": cnt})

        for pid, (xm, ym) in sorted(pos_map.items()):
            nodes.append({"player_id": pid, "x_m": xm, "y_m": ym, "touches": pass_counts.get(pid, 0)})

        out[str(tid)] = {"nodes": nodes, "edges": edges}
    return out


def compute_heatmap_grid(
    df: pd.DataFrame,
    fps: float,
    team_id: Optional[int] = None,
    player_id: Optional[int] = None,
    start_sec: Optional[float] = None,
    end_sec: Optional[float] = None,
    nx: int = 52,
    ny: int = 34,
    pitch_length_cm: float = PITCH_LENGTH_CM,
    pitch_width_cm: float = PITCH_WIDTH_CM,
) -> Dict[str, Any]:
    """Compute a smoothed 2D pitch heatmap grid for interactive ECharts rendering."""
    fps = max(float(fps or 25.0), 1e-6)
    sub = df.dropna(subset=["frame", "team_id", "tracker_id", "position_x", "position_y"])
    sub = sub[sub["tracker_id"] != BALL_TRACKER_ID]

    if team_id is not None:
        sub = sub[sub["team_id"] == int(team_id)]
    else:
        sub = sub[sub["team_id"].isin([0, 1])]
    if player_id is not None:
        sub = sub[sub["tracker_id"] == int(player_id)]
    if start_sec is not None:
        sub = sub[sub["frame"] >= int(round(float(start_sec) * fps))]
    if end_sec is not None:
        sub = sub[sub["frame"] <= int(round(float(end_sec) * fps))]

    pitch_l_m = round(float(pitch_length_cm) / 100.0, 2)
    pitch_w_m = round(float(pitch_width_cm) / 100.0, 2)

    if sub.empty:
        return {
            "nx": nx,
            "ny": ny,
            "pitch_length_m": pitch_l_m,
            "pitch_width_m": pitch_w_m,
            "max_val": 0.0,
            "samples": 0,
            "cells": [],
        }

    xs = np.clip(sub["position_x"].to_numpy(dtype=np.float64), 0.0, float(pitch_length_cm))
    ys = np.clip(sub["position_y"].to_numpy(dtype=np.float64), 0.0, float(pitch_width_cm))

    hist, _, _ = np.histogram2d(
        xs,
        ys,
        bins=[nx, ny],
        range=[[0.0, float(pitch_length_cm)], [0.0, float(pitch_width_cm)]],
    )
    try:
        from scipy.ndimage import gaussian_filter

        hist = gaussian_filter(hist, sigma=1.35)
    except Exception:
        pass

    max_val = float(hist.max())
    cells: List[List[Any]] = []
    if max_val > 0:
        norm = hist / max_val
        for ix in range(nx):
            for iy in range(ny):
                v = float(norm[ix, iy])
                if v >= 0.03:
                    cells.append([ix, iy, round(v, 3)])

    return {
        "nx": nx,
        "ny": ny,
        "pitch_length_m": pitch_l_m,
        "pitch_width_m": pitch_w_m,
        "max_val": round(max_val, 3),
        "samples": int(len(sub)),
        "cells": cells,
    }
