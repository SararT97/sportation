"""Unit and end-to-end tests for sportation_ml (runs offline, no GPU/API keys required)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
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
    compute_heatmap_grid,
    compute_team_shape_for_frame,
    detect_attack_directions,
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
    # Interactive JSON payloads generated
    assert (out_dir / "replay.json").is_file()
    assert (out_dir / "timeline.json").is_file()
    assert (out_dir / "events.json").is_file()
    assert "attack_directions" in summary
    assert "pass_network" in summary


def test_attack_direction_detection_and_fps_thresholds() -> None:
    # Team 0 GK (-2) at x=9800 (right goal), Team 1 GK (-3) at x=600 (left goal) -> Team 0 attacks LEFT
    rows = [
        {"frame": f, "team_id": -2, "tracker_id": -2, "position_x": 9800.0, "position_y": 3400.0}
        for f in range(10)
    ] + [
        {"frame": f, "team_id": -3, "tracker_id": -3, "position_x": 600.0, "position_y": 3400.0}
        for f in range(10)
    ]
    dirs = detect_attack_directions(pd.DataFrame(rows))
    assert dirs["team_0_attacks_right"] is False
    assert dirs["team_1_attacks_right"] is True
    assert dirs["method"] == "goalkeepers"

    # Second-based thresholds scale cleanly with FPS
    o25 = MLPipelineOptions(fps=25.0, shot_cross_speed_threshold_m_per_s=30.0, defensive_transition_wait_seconds=8.0)
    o50 = MLPipelineOptions(fps=50.0, shot_cross_speed_threshold_m_per_s=30.0, defensive_transition_wait_seconds=8.0)
    assert o25.resolved_shot_speed_cm_per_frame() == pytest.approx(120.0)
    assert o50.resolved_shot_speed_cm_per_frame() == pytest.approx(60.0)
    assert o25.resolved_transition_wait_frames() == 200
    assert o50.resolved_transition_wait_frames() == 400


def test_speed_zones_sprints_team_shape_and_heatmap_grid() -> None:
    # Player sprinting at 28.8 km/h (= 800 cm/s = 32 cm/frame at 25 fps) for 30 frames (1.2 s)
    rows = [
        {
            "frame": f,
            "team_id": 0,
            "tracker_id": 7,
            "position_x": float(1000 + f * 32),
            "position_y": 3400.0,
            "speed": 800.0,
        }
        for f in range(30)
    ]
    df = pd.DataFrame(rows)
    rd = calculate_running_distances(df, fps=25.0)
    assert int(rd.iloc[0]["sprint_count"]) == 1
    assert rd.iloc[0]["sprint_m"] > 8.0

    # 10m x 20m rectangle => width 20m, depth 10m, hull area 200 m^2
    pts = np.array([[2000, 1000], [3000, 1000], [3000, 3000], [2000, 3000]], dtype=float)
    shape = compute_team_shape_for_frame(pts, attacks_right=True)
    assert shape["width_m"] == pytest.approx(20.0)
    assert shape["depth_m"] == pytest.approx(10.0)
    assert shape["compactness_m2"] == pytest.approx(200.0, rel=1e-2)
    assert shape["defensive_line_m"] == pytest.approx(25.0)

    grid = compute_heatmap_grid(df, fps=25.0, team_id=0, player_id=7)
    assert grid["samples"] == 30
    assert len(grid["cells"]) > 0


def test_custom_stadium_pitch_dimensions_in_ml_pipeline(tmp_path: Path) -> None:
    sample_csv = tmp_path / "craven.csv"
    out_dir = tmp_path / "out_craven"
    generate_sample_match_csv(sample_csv, num_frames=120, seed=11)

    opts = MLPipelineOptions(
        team_0_name="Fulham",
        team_1_name="Chelsea",
        stadium_name="Craven Cottage",
        pitch_length_cm=10000.0,
        pitch_width_cm=6500.0,
    )
    res = analyze_match_csv(csv_path=sample_csv, output_dir=out_dir, options=opts)
    summary = json.loads(res.summary_json.read_text(encoding="utf-8"))
    assert summary["pitch"]["stadium_name"] == "Craven Cottage"
    assert summary["pitch"]["length_m"] == 100.0
    assert summary["pitch"]["width_m"] == 65.0

    replay = json.loads((out_dir / "replay.json").read_text(encoding="utf-8"))
    assert replay["pitch_length_m"] == 100.0
    assert replay["pitch_width_m"] == 65.0

    df = pd.read_csv(sample_csv)
    hm = compute_heatmap_grid(df, fps=25.0, team_id=0, pitch_length_cm=10000.0, pitch_width_cm=6500.0)
    assert hm["pitch_length_m"] == 100.0
    assert hm["pitch_width_m"] == 65.0

    # Verify direction detection uses custom pitch_length_cm
    gk_rows = [
        {"frame": f, "team_id": -2, "tracker_id": -2, "position_x": 4900.0, "position_y": 3250.0}
        for f in range(5)
    ]
    dirs_short = detect_attack_directions(pd.DataFrame(gk_rows), pitch_length_cm=9600.0)
    dirs_long = detect_attack_directions(pd.DataFrame(gk_rows), pitch_length_cm=10500.0)
    # 4900 cm is RIGHT of center on a 96m pitch (4800 cm), but LEFT of center on a 105m pitch (5250 cm)
    assert dirs_short["team_0_attacks_right"] is False
    assert dirs_long["team_0_attacks_right"] is True
