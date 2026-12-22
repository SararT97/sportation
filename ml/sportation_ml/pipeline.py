"""Unified end-to-end ML & tactical analytics pipeline (CSV -> metrics, charts, match_summary.json)."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Optional

import pandas as pd

from .config import MLPipelineOptions
from .direction import detect_attack_directions
from .events import (
    analyze_pass_zones,
    compute_ball_speed,
    detect_passes,
    detect_shots_and_crosses,
    find_nearest_player,
    get_possession_with_threshold,
)
from .metrics import (
    calculate_possession_percentages,
    calculate_running_distances,
    compute_individual_player_stats,
    compute_per_minute_distances,
    validate_tracking_dataframe,
)
from .tactics import (
    build_events_payload,
    build_pass_network_payload,
    build_replay_payload,
    compute_timeline_payload,
)
from .tracking import run_stabilization_pipeline, smooth_player_data
from .visualizations import (
    plot_average_positions,
    plot_defensive_transition_shape,
    plot_four_featured_players,
    plot_pass_zone_distribution,
    plot_passing_network,
    plot_player_metric_bars,
    plot_running_distances,
    plot_team_heatmap,
    plot_team_passes,
)

ProgressCallback = Callable[[str, int, int, str], None]


@dataclass
class MLAnalysisResult:
    """Structured output returned by `analyze_match_csv`."""

    source_csv: Path
    output_dir: Path
    summary_json: Path
    summary: Dict[str, Any]
    charts: Dict[str, Path]
    data_files: Dict[str, Path]
    elapsed_seconds: float


def _emit(
    callback: Optional[ProgressCallback],
    stage: str,
    current: int,
    total: int,
    message: str,
) -> None:
    if callback is not None:
        callback(stage, current, total, message)


def analyze_match_csv(
    csv_path: str | Path,
    output_dir: str | Path,
    options: Optional[MLPipelineOptions] = None,
    progress_callback: Optional[ProgressCallback] = None,
) -> MLAnalysisResult:
    """Run the full Sportation ML & tactical analytics suite on a CV tracking CSV.

    Produces:
    - Cleaned/smoothed CSVs (`running_distances.csv`, `passes_with_coordinates.csv`,
      `player_stats.csv`, `shots_and_crosses.csv`, `ball_possession.csv`)
    - High-resolution PNG tactical charts under `<output_dir>/charts/`
    - Dashboard-ready `<output_dir>/match_summary.json`
    """
    t0 = time.perf_counter()
    opts = options or MLPipelineOptions()

    src_csv = Path(csv_path)
    if not src_csv.exists():
        raise FileNotFoundError(f"Tracking CSV not found: {src_csv}")

    out_dir = Path(output_dir)
    data_dir = out_dir / "data"
    charts_dir = out_dir / "charts"
    data_dir.mkdir(parents=True, exist_ok=True)
    charts_dir.mkdir(parents=True, exist_ok=True)

    total_steps = 7
    _emit(progress_callback, "ml_load", 1, total_steps, "Loading & validating tracking CSV...")
    df = pd.read_csv(src_csv)
    validate_tracking_dataframe(df)

    data_files: Dict[str, Path] = {}

    if opts.run_id_stabilization:
        _emit(progress_callback, "ml_stabilize", 2, total_steps, "Stabilizing player tracker IDs...")
        stab_path = data_dir / "processed_data.csv"
        df = run_stabilization_pipeline(df, output_path=stab_path)
        data_files["processed_data"] = stab_path

    if opts.smooth_trajectories:
        _emit(progress_callback, "ml_smooth", 2, total_steps, "Smoothing 2D player trajectories...")
        smooth_path = data_dir / "smoothed_data.csv"
        df = smooth_player_data(df, window_size=opts.smoothing_window, output_path=smooth_path)
        data_files["smoothed_data"] = smooth_path

    # 3) Attack direction detection & running distances / speed zones / sprints
    _emit(progress_callback, "ml_distances", 3, total_steps, "Detecting attack directions & running metrics...")
    directions = detect_attack_directions(
        df,
        override_team0_attacks_right=opts.team_0_attacks_right,
        pitch_length_cm=opts.pitch_length_cm,
    )
    running_csv = data_dir / "running_distances.csv"
    running_df = calculate_running_distances(df, output_path=running_csv, fps=opts.fps)
    data_files["running_distances"] = running_csv
    per_min_curves = compute_per_minute_distances(df, fps=opts.fps)

    # 4) Ball possession & pass detection
    _emit(progress_callback, "ml_passes", 4, total_steps, "Detecting ball possession & passes...")
    possession_df = find_nearest_player(df, distance_threshold=opts.possession_distance_threshold_cm)
    poss_csv = data_dir / "ball_possession.csv"
    possession_df.to_csv(poss_csv, index=False)
    data_files["ball_possession"] = poss_csv

    t0_poss_pct, t1_poss_pct = calculate_possession_percentages(possession_df)

    passes_csv = data_dir / "passes_with_coordinates.csv"
    pass_df, pass_coords_df, total_successful_passes = detect_passes(
        df,
        possession_df,
        distance_threshold=opts.pass_distance_threshold_cm,
        output_path=passes_csv,
    )
    data_files["passes_with_coordinates"] = passes_csv

    zone_counts = analyze_pass_zones(
        pass_coords_df,
        directions=directions,
        pitch_length_cm=opts.pitch_length_cm,
    )
    zones_csv = data_dir / "pass_zones.csv"
    zone_counts.to_csv(zones_csv)
    data_files["pass_zones"] = zones_csv

    # 5) Individual player stats & shots/crosses (FPS-aware thresholds)
    _emit(progress_callback, "ml_events", 5, total_steps, "Computing player stats, shots & crosses...")
    player_stats_csv = data_dir / "player_stats.csv"
    player_stats_df = compute_individual_player_stats(
        possession_df=possession_df,
        passes_df=pass_coords_df,
        running_distances_df=running_df,
        output_path=player_stats_csv,
    )
    data_files["player_stats"] = player_stats_csv

    full_poss_df = get_possession_with_threshold(
        df, distance_threshold=opts.possession_distance_threshold_cm
    )
    ball_speed_df = compute_ball_speed(df)
    shots_csv = data_dir / "shots_and_crosses.csv"
    shot_thresh_cm_per_frame = opts.resolved_shot_speed_cm_per_frame()
    shots_crosses_df = detect_shots_and_crosses(
        full_poss_df,
        ball_speed_df,
        speed_threshold=shot_thresh_cm_per_frame,
        output_path=shots_csv,
        directions=directions,
        pitch_length_cm=opts.pitch_length_cm,
        pitch_width_cm=opts.pitch_width_cm,
    )
    data_files["shots_and_crosses"] = shots_csv

    # 5b) Interactive JSON payloads (replay, timeline, events, pass network)
    timeline_payload: Dict[str, Any] = {"interval_sec": 1, "points": [], "team_averages": {"0": {}, "1": {}}}
    pass_network_payload: Dict[str, Any] = {"0": {"nodes": [], "edges": []}, "1": {"nodes": [], "edges": []}}
    if opts.generate_interactive_data:
        replay_payload = build_replay_payload(
            df,
            fps=opts.fps,
            target_hz=5.0,
            pitch_length_cm=opts.pitch_length_cm,
            pitch_width_cm=opts.pitch_width_cm,
        )
        replay_path = out_dir / "replay.json"
        replay_path.write_text(json.dumps(replay_payload, separators=(",", ":")), encoding="utf-8")
        data_files["replay"] = replay_path

        timeline_payload = compute_timeline_payload(
            df,
            possession_df,
            fps=opts.fps,
            directions=directions,
            pitch_length_cm=opts.pitch_length_cm,
            pitch_width_cm=opts.pitch_width_cm,
        )
        timeline_path = out_dir / "timeline.json"
        timeline_path.write_text(json.dumps(timeline_payload, separators=(",", ":")), encoding="utf-8")
        data_files["timeline"] = timeline_path

        events_payload = build_events_payload(pass_coords_df, shots_crosses_df, fps=opts.fps)
        events_path = out_dir / "events.json"
        events_path.write_text(json.dumps({"events": events_payload}, separators=(",", ":")), encoding="utf-8")
        data_files["events"] = events_path

        pass_network_payload = build_pass_network_payload(
            df,
            pass_coords_df,
            pitch_length_cm=opts.pitch_length_cm,
            pitch_width_cm=opts.pitch_width_cm,
        )

    # 6) Tactical Visualizations
    charts: Dict[str, Path] = {}
    if opts.generate_charts:
        _emit(progress_callback, "ml_charts", 6, total_steps, "Rendering heatmaps, pass networks & charts...")

        for tid, t_name, t_col in (
            (0, opts.team_0_name, opts.team_0_color),
            (1, opts.team_1_name, opts.team_1_color),
        ):
            hm = plot_team_heatmap(
                df, tid, charts_dir,
                team_name=t_name,
                stride=opts.heatmap_stride,
                pitch_length_cm=opts.pitch_length_cm,
                pitch_width_cm=opts.pitch_width_cm,
            )
            if hm:
                charts[f"heatmap_team_{tid}"] = hm

            pm = plot_team_passes(
                pass_coords_df, tid, charts_dir,
                team_name=t_name,
                color=t_col,
                pitch_length_cm=opts.pitch_length_cm,
                pitch_width_cm=opts.pitch_width_cm,
            )
            if pm:
                charts[f"passes_team_{tid}"] = pm

            pn = plot_passing_network(
                df, pass_coords_df, tid, charts_dir,
                team_name=t_name,
                team_color=t_col,
                pitch_length_cm=opts.pitch_length_cm,
                pitch_width_cm=opts.pitch_width_cm,
            )
            if pn:
                charts[f"passing_network_team_{tid}"] = pn

            dt = plot_defensive_transition_shape(
                df,
                possession_df,
                tid,
                wait_frames=opts.resolved_transition_wait_frames(),
                save_dir=charts_dir,
                team_name=t_name,
                team_color=t_col,
                opponent_color=opts.team_1_color if tid == 0 else opts.team_0_color,
                pitch_length_cm=opts.pitch_length_cm,
                pitch_width_cm=opts.pitch_width_cm,
            )
            if dt:
                charts[f"defensive_transition_team_{tid}"] = dt

        top4 = plot_four_featured_players(
            df, charts_dir,
            team_0_name=opts.team_0_name,
            team_1_name=opts.team_1_name,
            pitch_length_cm=opts.pitch_length_cm,
            pitch_width_cm=opts.pitch_width_cm,
        )
        if top4:
            charts["comparison_top_4_players"] = top4

        avg_p = plot_average_positions(
            df,
            charts_dir,
            team_0_name=opts.team_0_name,
            team_1_name=opts.team_1_name,
            team_0_color=opts.team_0_color,
            team_1_color=opts.team_1_color,
            expansion_factor=opts.expansion_factor,
            pitch_length_cm=opts.pitch_length_cm,
            pitch_width_cm=opts.pitch_width_cm,
        )
        if avg_p:
            charts["average_positions"] = avg_p

        run_bar, run_pie = plot_running_distances(
            running_df,
            charts_dir,
            team_0_name=opts.team_0_name,
            team_1_name=opts.team_1_name,
            team_0_color=opts.team_0_color,
            team_1_color=opts.team_1_color,
        )
        if run_bar:
            charts["running_distances"] = run_bar
        if run_pie:
            charts["running_distance_by_team"] = run_pie

        pz = plot_pass_zone_distribution(
            zone_counts,
            charts_dir,
            team_0_name=opts.team_0_name,
            team_1_name=opts.team_1_name,
            team_0_color=opts.team_0_color,
            team_1_color=opts.team_1_color,
        )
        if pz:
            charts["pass_zone_distribution"] = pz

        charts.update(
            plot_player_metric_bars(
                player_stats_df,
                charts_dir,
                team_0_name=opts.team_0_name,
                team_1_name=opts.team_1_name,
                team_0_color=opts.team_0_color,
                team_1_color=opts.team_1_color,
            )
        )

    # 7) Build & save match_summary.json
    _emit(progress_callback, "ml_summary", 7, total_steps, "Writing match_summary.json...")
    total_frames = int(df["frame"].nunique()) if "frame" in df.columns else 0
    duration_sec = round(total_frames / max(opts.fps, 1e-6), 1)

    def _team_summary(tid: int, name: str, color: str, poss_pct: float) -> Dict[str, Any]:
        t_passes = pass_coords_df[pass_coords_df["from_team"] == tid] if not pass_coords_df.empty else pd.DataFrame()
        n_pass = int(len(t_passes))
        n_ok = int(t_passes["successful"].sum()) if n_pass > 0 else 0
        acc = round((n_ok / n_pass) * 100.0, 1) if n_pass > 0 else 0.0
        t_run = running_df[(running_df["team_id"] == tid) & (running_df["id"] > 0)] if not running_df.empty else pd.DataFrame()
        total_dist = round(float(t_run["running_distance"].sum()), 1) if not t_run.empty else 0.0
        zones_dict = (
            {col: int(zone_counts.loc[tid, col]) for col in zone_counts.columns}
            if tid in zone_counts.index
            else {"defensive": 0, "middle": 0, "attacking": 0}
        )
        return {
            "team_id": tid,
            "name": name,
            "color": color,
            "possession_pct": poss_pct,
            "total_running_distance_m": total_dist,
            "total_passes": n_pass,
            "successful_passes": n_ok,
            "pass_accuracy_pct": acc,
            "pass_zones": zones_dict,
            "tracked_players": int(len(t_run)),
            "shape_averages": timeline_payload.get("team_averages", {}).get(str(tid), {}),
        }

    shots_count = int((shots_crosses_df["event"] == "shot").sum()) if not shots_crosses_df.empty else 0
    crosses_count = int((shots_crosses_df["event"] == "cross").sum()) if not shots_crosses_df.empty else 0

    players_list = []
    if not player_stats_df.empty:
        for rec in player_stats_df.to_dict("records"):
            cleaned = {k: (None if pd.isna(v) else v) for k, v in rec.items()}
            p_key = f"{int(cleaned['team_id'])}:{int(cleaned['player_id'])}"
            cleaned["per_minute_distance"] = per_min_curves.get(p_key, [])
            players_list.append(cleaned)

    summary: Dict[str, Any] = {
        "source_csv": src_csv.name,
        "total_frames": total_frames,
        "fps": opts.fps,
        "duration_seconds": duration_sec,
        "pitch": {
            "stadium_name": opts.stadium_name,
            "length_m": round(float(opts.pitch_length_cm) / 100.0, 2),
            "width_m": round(float(opts.pitch_width_cm) / 100.0, 2),
        },
        "attack_directions": directions,
        "teams": {
            "0": _team_summary(0, opts.team_0_name, opts.team_0_color, t0_poss_pct),
            "1": _team_summary(1, opts.team_1_name, opts.team_1_color, t1_poss_pct),
        },
        "events": {
            "total_passes": int(len(pass_df)),
            "successful_passes": int(total_successful_passes),
            "shots": shots_count,
            "crosses": crosses_count,
            "total_shots_and_crosses": int(len(shots_crosses_df)),
        },
        "players": players_list,
        "pass_network": pass_network_payload,
        "charts": {k: str(p.relative_to(out_dir)).replace("\\", "/") for k, p in charts.items()},
        "data_files": {k: str(p.relative_to(out_dir)).replace("\\", "/") for k, p in data_files.items()},
    }

    summary_path = out_dir / "match_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    elapsed = time.perf_counter() - t0
    return MLAnalysisResult(
        source_csv=src_csv,
        output_dir=out_dir,
        summary_json=summary_path,
        summary=summary,
        charts=charts,
        data_files=data_files,
        elapsed_seconds=elapsed,
    )
