"""Unit and end-to-end tests for sportation_ml (runs offline, no GPU/API keys required)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from sportation_ml import (
    BALL_TRACKER_ID,
    MLPipelineOptions,
    analyze_match_csv,
    analyze_pass_zones,
    answer_match_question_local,
    calculate_possession_percentages,
    calculate_running_distances,
    compute_ball_speed,
    detect_passes,
    detect_shots_and_crosses,
    find_nearest_player,
    generate_sample_match_csv,
    generate_sample_match_dataframe,
    get_possession_with_threshold,
    smooth_player_data,
)


def test_running_distances_calculates_exact_meters() -> None:
    df = pd.DataFrame(
        [
            {"frame": 0, "team_id": 0, "tracker_id": 1, "position_x": 0.0, "position_y": 0.0, "speed": 200.0},
            {"frame": 1, "team_id": 0, "tracker_id": 1, "position_x": 300.0, "position_y": 400.0, "speed": 200.0},
        ]
    )
    res = calculate_running_distances(df)
    assert len(res) == 1
    # 300 cm x 400 cm = 500 cm = 5.0 m
    assert res.iloc[0]["running_distance"] == pytest.approx(5.0, rel=1e-3)


def test_pass_detection_and_zones_on_clean_sequence() -> None:
    rows = [
        # Frame 0: Ball near Team 0 Player 1 at x=2000 (defensive third)
        {"frame": 0, "team_id": 0, "tracker_id": 1, "position_x": 2000.0, "position_y": 3000.0},
        {"frame": 0, "team_id": 0, "tracker_id": 2, "position_x": 5000.0, "position_y": 3000.0},
        {"frame": 0, "team_id": BALL_TRACKER_ID, "tracker_id": BALL_TRACKER_ID, "position_x": 2020.0, "position_y": 3010.0},
        # Frame 10: Ball near Team 0 Player 2 at x=5000 (successful pass, 30m)
        {"frame": 10, "team_id": 0, "tracker_id": 1, "position_x": 2100.0, "position_y": 3000.0},
        {"frame": 10, "team_id": 0, "tracker_id": 2, "position_x": 5000.0, "position_y": 3000.0},
        {"frame": 10, "team_id": BALL_TRACKER_ID, "tracker_id": BALL_TRACKER_ID, "position_x": 5010.0, "position_y": 3005.0},
        # Frame 20: Ball intercepted by Team 1 Player 5 at x=6500 (unsuccessful pass / turnover)
        {"frame": 20, "team_id": 0, "tracker_id": 2, "position_x": 5100.0, "position_y": 3000.0},
        {"frame": 20, "team_id": 1, "tracker_id": 5, "position_x": 6500.0, "position_y": 3000.0},
        {"frame": 20, "team_id": BALL_TRACKER_ID, "tracker_id": BALL_TRACKER_ID, "position_x": 6510.0, "position_y": 3000.0},
    ]
    df = pd.DataFrame(rows)
    poss = find_nearest_player(df, distance_threshold=200.0)
    assert len(poss) == 3

    t0_pct, t1_pct = calculate_possession_percentages(poss)
    assert t0_pct == pytest.approx(66.67, abs=0.1)
    assert t1_pct == pytest.approx(33.33, abs=0.1)

    pass_df, pass_coords_df, succ = detect_passes(df, poss, distance_threshold=100.0)
    assert len(pass_df) == 2
    assert succ == 1
    assert bool(pass_coords_df.iloc[0]["successful"]) is True
    assert bool(pass_coords_df.iloc[1]["successful"]) is False

    zones = analyze_pass_zones(pass_coords_df)
    assert int(zones.loc[0, "defensive"]) == 1


def test_shot_and_cross_detection_centimeter_scale() -> None:
    rows = [
        {"frame": 0, "team_id": 0, "tracker_id": 9, "position_x": 8500.0, "position_y": 3400.0},
        {"frame": 0, "team_id": BALL_TRACKER_ID, "tracker_id": BALL_TRACKER_ID, "position_x": 8520.0, "position_y": 3400.0},
        {"frame": 1, "team_id": 0, "tracker_id": 9, "position_x": 8520.0, "position_y": 3400.0},
        {"frame": 1, "team_id": BALL_TRACKER_ID, "tracker_id": BALL_TRACKER_ID, "position_x": 9100.0, "position_y": 3400.0},
    ]
    df = pd.DataFrame(rows)
    poss = get_possession_with_threshold(df, distance_threshold=150.0)
    ball_speed = compute_ball_speed(df)
    events = detect_shots_and_crosses(poss, ball_speed, speed_threshold=120.0)
    assert len(events) == 1
    assert events.iloc[0]["event"] == "shot"


def test_smooth_player_data_preserves_shape() -> None:
    df = generate_sample_match_dataframe(num_frames=40, seed=1)
    smoothed = smooth_player_data(df, window_size=5)
    assert smoothed.shape == df.shape


def test_end_to_end_analyze_match_csv_and_local_qa(tmp_path: Path) -> None:
    sample_csv = tmp_path / "sample.csv"
    out_dir = tmp_path / "out"
    generate_sample_match_csv(sample_csv, num_frames=180, seed=7)

    result = analyze_match_csv(
        csv_path=sample_csv,
        output_dir=out_dir,
        options=MLPipelineOptions(team_0_name="Sportation Blue", team_1_name="Sportation Red"),
    )

    assert result.summary_json.exists()
    summary = json.loads(result.summary_json.read_text(encoding="utf-8"))
    assert summary["total_frames"] == 180
    assert summary["teams"]["0"]["total_running_distance_m"] > 0
    assert summary["teams"]["1"]["total_running_distance_m"] > 0
    assert summary["events"]["total_passes"] > 0
    assert "heatmap_team_0" in summary["charts"]
    assert "running_distances" in summary["charts"]
    assert (out_dir / summary["charts"]["heatmap_team_0"]).exists()

    ans_poss = answer_match_question_local("What was the ball possession?", summary)
    assert "Sportation Blue" in ans_poss
    ans_run = answer_match_question_local("Who covered the highest running distance?", summary)
    assert "Top runners" in ans_run
