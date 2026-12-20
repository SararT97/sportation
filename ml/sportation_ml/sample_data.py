"""Synthetic football tracking CSV generator for quickstart demos and automated testing."""

from __future__ import annotations

from pathlib import Path
from typing import List

import numpy as np
import pandas as pd

from .config import BALL_TRACKER_ID, PITCH_LENGTH_CM, PITCH_WIDTH_CM


def generate_sample_match_dataframe(
    num_frames: int = 600,
    fps: float = 25.0,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate a realistic, 100% synthetic 20-outfield-player + ball tracking DataFrame.

    Follows the exact CV -> ML tracking CSV schema so teams and developers can test
    the full ML pipeline and Match Analyzer UI without copyrighted videos or a GPU.
    """
    rng = np.random.default_rng(seed)

    # 4-3-3 base formation anchors (cm) for Team 0 (left->right) and Team 1 (right->left)
    team0_base = np.array(
        [
            [2200, 1100], [2100, 2600], [2100, 4200], [2200, 5700],
            [4500, 1800], [4300, 3400], [4500, 5000],
            [7000, 1300], [7400, 3400], [7000, 5500],
        ],
        dtype=float,
    )
    team1_base = np.column_stack([PITCH_LENGTH_CM - team0_base[:, 0], PITCH_WIDTH_CM - team0_base[:, 1]])

    # Sequence of ball carriers: (team_id, player_idx_0_based, start_frame, end_frame)
    pass_plan = [
        (0, 1, 0, 45),
        (0, 5, 50, 105),
        (0, 4, 110, 165),
        (0, 7, 170, 225),
        (0, 8, 230, 275),  # shot/attacking sequence near box
        (1, 2, 295, 345),  # turnover to Team 1
        (1, 5, 350, 405),
        (1, 6, 410, 465),
        (1, 9, 470, 525),
        (1, 8, 530, 599),
    ]

    rows: List[dict] = []
    prev_pos = {}
    cum_dist = {}

    for frame in range(num_frames):
        t = frame / fps
        phase_shift_x = 900.0 * np.sin(2 * np.pi * t / 20.0)
        phase_shift_y = 350.0 * np.cos(2 * np.pi * t / 15.0)

        frame_player_coords = {}
        for team_id, bases in ((0, team0_base), (1, team1_base)):
            for idx in range(10):
                pid = idx + 1
                wobble_x = 280.0 * np.sin(0.55 * t + idx * 0.9 + team_id * 1.7)
                wobble_y = 260.0 * np.cos(0.48 * t + idx * 1.1 + team_id * 0.8)
                px = float(np.clip(bases[idx, 0] + phase_shift_x + wobble_x + rng.normal(0, 8), 150, PITCH_LENGTH_CM - 150))
                py = float(np.clip(bases[idx, 1] + phase_shift_y + wobble_y + rng.normal(0, 8), 150, PITCH_WIDTH_CM - 150))
                frame_player_coords[(team_id, pid)] = (px, py)

                key = (team_id, pid)
                if key in prev_pos:
                    dx = px - prev_pos[key][0]
                    dy = py - prev_pos[key][1]
                    step_cm = float(np.hypot(dx, dy))
                    speed_cms = step_cm * fps
                    direction = float(np.degrees(np.arctan2(dy, dx)))
                    cum_dist[key] = cum_dist.get(key, 0.0) + (step_cm / 100.0)
                else:
                    speed_cms = 0.0
                    direction = 0.0
                    cum_dist[key] = 0.0
                prev_pos[key] = (px, py)

                rows.append(
                    {
                        "frame": frame,
                        "team_id": team_id,
                        "tracker_id": pid,
                        "position_x": round(px, 2),
                        "position_y": round(py, 2),
                        "speed": round(speed_cms, 2),
                    }
                )

        # Compute ball position according to pass_plan (with smooth fast flight between carriers)
        bx, by = PITCH_LENGTH_CM * 0.5, PITCH_WIDTH_CM * 0.5
        for i, (t_id, p_idx, f_start, f_end) in enumerate(pass_plan):
            carrier_pos = frame_player_coords[(t_id, p_idx + 1)]
            if f_start <= frame <= f_end:
                bx = carrier_pos[0] + 35.0
                by = carrier_pos[1] + 20.0
                break
            if i + 1 < len(pass_plan):
                next_t, next_p, next_start, _ = pass_plan[i + 1]
                if f_end < frame < next_start:
                    alpha = (frame - f_end) / max(1, next_start - f_end)
                    target_pos = frame_player_coords[(next_t, next_p + 1)]
                    bx = carrier_pos[0] * (1.0 - alpha) + target_pos[0] * alpha
                    by = carrier_pos[1] * (1.0 - alpha) + target_pos[1] * alpha
                    break

        b_key = (BALL_TRACKER_ID, BALL_TRACKER_ID)
        if b_key in prev_pos:
            bdx = bx - prev_pos[b_key][0]
            bdy = by - prev_pos[b_key][1]
            b_step = float(np.hypot(bdx, bdy))
            b_speed = b_step * fps
            b_dir = float(np.degrees(np.arctan2(bdy, bdx)))
            cum_dist[b_key] = cum_dist.get(b_key, 0.0) + (b_step / 100.0)
        else:
            b_speed = 0.0
            b_dir = 0.0
            cum_dist[b_key] = 0.0
        prev_pos[b_key] = (bx, by)

        rows.append(
            {
                "frame": frame,
                "team_id": BALL_TRACKER_ID,
                "tracker_id": BALL_TRACKER_ID,
                "position_x": round(bx, 2),
                "position_y": round(by, 2),
                "speed": round(b_speed, 2),
            }
        )

    return pd.DataFrame(rows)


def generate_sample_match_csv(
    output_path: str | Path,
    num_frames: int = 600,
    fps: float = 25.0,
    seed: int = 42,
) -> Path:
    """Write a synthetic match tracking CSV to `output_path`."""
    dest = Path(output_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    df = generate_sample_match_dataframe(num_frames=num_frames, fps=fps, seed=seed)
    df.to_csv(dest, index=False)
    return dest
