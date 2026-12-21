"""End-to-end Sportation CV video analysis pipeline with progress callbacks & cancellation."""

from __future__ import annotations

import importlib.util
import threading
import time
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

import numpy as np

from .ball import (
    BallAnnotator,
    BallDataExtractor,
    BallTracker,
    build_ball_slicer,
    detect_ball_with_slicer,
)
from .config import (
    BALL_ENTITY_ID,
    GOALKEEPER_CLASS_ID,
    Mode,
    ModelPaths,
    PLAYER_CLASS_ID,
    PipelineOptions,
    REFEREE_CLASS_ID,
    REFEREE_ENTITY_ID,
    TEAM_A_GK_ID,
    TEAM_B_GK_ID,
    resolve_device,
)
from .pitch import (
    DEFAULT_PITCH_CONFIG,
    SoccerPitchConfiguration,
    ViewTransformer,
    compute_view_transformer,
    extract_pitch_keypoints,
)
from .team import (
    JerseyFeatureExtractor,
    TeamClassifier,
    TeamTracker,
    get_crops,
    resolve_goalkeepers_team_id,
)
from .tracking import (
    PlayerDataExtractor,
    PlayerSpeedEstimator,
    StableIDAllocator,
    StableIDConfig,
    create_player_tracker,
)
from .visualization import AnnotatorBundle, draw_player_metrics_overlay, overlay_radar, render_radar

ProgressCallback = Callable[[str, int, int, str], None]

TRACKING_CSV_COLUMNS = [
    "frame",
    "team_id",
    "tracker_id",
    "position_x",
    "position_y",
    "speed",
]


class AnalysisCancelledError(RuntimeError):
    """Raised when an in-progress CV analysis job is cancelled via `cancel_event`."""


@dataclass
class AnalysisResult:
    """Structured summary returned after completing `analyze_video`."""

    source_video: Path
    output_video: Optional[Path]
    output_csv: Optional[Path]
    mode: Mode
    device: str
    total_frames_processed: int
    fps: float
    width: int
    height: int
    elapsed_seconds: float
    csv_row_count: int = 0
    homography_fallback_frames: int = 0


def _emit_progress(
    callback: Optional[ProgressCallback],
    stage: str,
    current: int,
    total: int,
    message: str,
) -> None:
    if callback is not None:
        callback(stage, current, total, message)


def _check_cancelled(cancel_event: Optional[threading.Event]) -> None:
    if cancel_event is not None and cancel_event.is_set():
        raise AnalysisCancelledError("CV analysis cancelled by caller.")


def _resolve_accelerated_model_path(
    model_path: Path,
    device: str,
    prefer_tensorrt: bool = True,
) -> Path:
    """Prefer a sibling TensorRT `.engine` on CUDA when TensorRT is installed."""
    if (
        prefer_tensorrt
        and str(device).startswith("cuda")
        and model_path.suffix.lower() == ".pt"
        and importlib.util.find_spec("tensorrt") is not None
    ):
        engine_path = model_path.with_suffix(".engine")
        if engine_path.is_file() and engine_path.stat().st_size > 0:
            return engine_path
    return model_path


def _load_yolo_model(
    model_path: Path,
    device: str,
    prefer_tensorrt: bool = True,
) -> Any:
    from ultralytics import YOLO

    if not model_path.exists():
        raise FileNotFoundError(
            f"YOLO model file not found: {model_path}. "
            "Place your weights in cv/models/ or set SPORTATION_*_MODEL in .env."
        )

    target = _resolve_accelerated_model_path(model_path, device, prefer_tensorrt=prefer_tensorrt)
    if target.suffix.lower() in (".engine", ".onnx"):
        try:
            return YOLO(str(target), task="detect")
        except Exception as exc:
            if target == model_path:
                raise
            warnings.warn(
                f"Failed to load accelerated model '{target.name}' ({exc}); "
                f"falling back to '{model_path.name}'.",
                RuntimeWarning,
                stacklevel=2,
            )

    return YOLO(str(model_path)).to(device=device)


def _resolve_class_ids(model: Any) -> Tuple[int, int, int]:
    """Resolve goalkeeper/player/referee class IDs dynamically from model.names when available."""
    names = getattr(model, "names", None)
    if isinstance(names, dict):
        by_name = {str(v).lower(): int(k) for k, v in names.items()}
        gk_id = by_name.get("goalkeeper", GOALKEEPER_CLASS_ID)
        pl_id = by_name.get("player", PLAYER_CLASS_ID)
        ref_id = by_name.get("referee", REFEREE_CLASS_ID)
        return gk_id, pl_id, ref_id
    return GOALKEEPER_CLASS_ID, PLAYER_CLASS_ID, REFEREE_CLASS_ID


def run_full_analysis_stream(
    source_video_path: str | Path,
    device: str,
    player_detection_model: Any,
    pitch_detection_model: Optional[Any] = None,
    ball_detection_model: Optional[Any] = None,
    options: Optional[PipelineOptions] = None,
    clip_model_path: Optional[str] = None,
    pitch_config: SoccerPitchConfiguration = DEFAULT_PITCH_CONFIG,
    progress_callback: Optional[ProgressCallback] = None,
    cancel_event: Optional[threading.Event] = None,
) -> Iterator[Tuple[np.ndarray, Dict[Tuple[int, int], Dict[str, Any]], bool]]:
    """Yield `(annotated_frame, frame_tracking_data, used_homography_fallback)` per frame."""
    import supervision as sv

    opts = options or PipelineOptions()
    src_str = str(source_video_path)
    video_info = sv.VideoInfo.from_video_path(src_str)
    fps = float(video_info.fps or 25.0)
    total_frames = int(video_info.total_frames or 0)

    gk_cls, pl_cls, ref_cls = _resolve_class_ids(player_detection_model)
    annotators = AnnotatorBundle.create(colors=opts.team_colors, pitch_config=pitch_config)

    # 1) Collect player crops across strided frames for unsupervised team clustering
    _emit_progress(progress_callback, "fitting_teams", 0, max(1, total_frames), "Collecting player crops...")
    crops: List[np.ndarray] = []
    crop_gen = sv.get_video_frames_generator(source_path=src_str, stride=max(1, opts.crop_stride))
    for step_idx, frame in enumerate(crop_gen):
        _check_cancelled(cancel_event)
        res = player_detection_model(frame, imgsz=opts.player_imgsz, verbose=False)[0]
        dets = sv.Detections.from_ultralytics(res)
        players_only = dets[dets.class_id == pl_cls]
        crops.extend(get_crops(frame, players_only))
        _emit_progress(
            progress_callback,
            "fitting_teams",
            min(step_idx * opts.crop_stride, total_frames),
            max(1, total_frames),
            f"Collected {len(crops)} player crops",
        )

    team_kwargs: Dict[str, Any] = {"device": device}
    if clip_model_path:
        team_kwargs["clip_model_path"] = clip_model_path
    team_classifier = TeamClassifier(**team_kwargs)
    team_classifier.fit(crops)

    # Share CLIP backbone with JerseyFeatureExtractor to halve VRAM & startup time
    jersey_extractor: Optional[JerseyFeatureExtractor] = None
    stable_allocator: Optional[StableIDAllocator] = None
    if opts.stable_jersey_ids:
        jersey_extractor = JerseyFeatureExtractor(
            device=device,
            shared_clip_model=team_classifier.features_model,
            shared_processor=team_classifier.processor,
        )
        stable_allocator = StableIDAllocator(
            StableIDConfig(max_ids_per_team=opts.max_ids_per_team),
            frame_wh=(video_info.width, video_info.height),
        )

    # 2) Initialize trackers and extractors
    player_tracker = create_player_tracker(
        fps=fps,
        lost_track_buffer=200,
        minimum_matching_threshold=0.9,
        minimum_consecutive_frames=5,
    )
    team_tracker = TeamTracker(window_size=20, confidence_threshold=0.6)

    use_homography = opts.homography_transform and pitch_detection_model is not None
    use_ball = opts.ball_detection and ball_detection_model is not None

    ball_tracker = BallTracker(buffer_size=15) if use_ball else None
    ball_annotator = BallAnnotator(radius=6, buffer_size=15) if use_ball else None
    ball_slicer = (
        build_ball_slicer(ball_detection_model, imgsz=opts.ball_imgsz, conf=opts.ball_conf)
        if use_ball
        else None
    )

    player_speed_estimator = PlayerSpeedEstimator(frame_rate=fps, transformer=None)
    player_data_extractor = PlayerDataExtractor(player_speed_estimator)
    ball_speed_estimator = PlayerSpeedEstimator(frame_rate=fps, transformer=None) if use_ball else None
    ball_data_extractor = BallDataExtractor(ball_speed_estimator) if ball_speed_estimator else None

    last_valid_transformer: Optional[ViewTransformer] = None
    last_display_data: Dict[Tuple[int, int], Dict[str, Any]] = {}

    # 3) Main per-frame processing loop
    frame_gen = sv.get_video_frames_generator(source_path=src_str, stride=max(1, opts.stride))
    for frame_index, frame in enumerate(frame_gen):
        _check_cancelled(cancel_event)
        annotated = frame.copy()
        used_fallback = False

        # Pitch keypoint detection & homography (computed ONCE per frame, reused by radar)
        transformer: Optional[ViewTransformer] = None
        if use_homography:
            keypoints = extract_pitch_keypoints(
                frame,
                pitch_detection_model,
                conf=opts.pitch_conf,
                n_vertices=len(pitch_config.vertices),
                imgsz=opts.pitch_imgsz,
            )
            transformer = compute_view_transformer(keypoints, config=pitch_config)
            if transformer is not None:
                last_valid_transformer = transformer
            elif last_valid_transformer is not None:
                transformer = last_valid_transformer
                used_fallback = True

            player_speed_estimator.transformer = transformer
            if ball_speed_estimator is not None:
                ball_speed_estimator.transformer = transformer

        # Player, goalkeeper & referee detection
        det_res = player_detection_model(frame, imgsz=opts.player_imgsz, verbose=False)[0]
        detections = sv.Detections.from_ultralytics(det_res)
        players = detections[detections.class_id == pl_cls]
        goalkeepers = detections[detections.class_id == gk_cls]
        referees = detections[detections.class_id == ref_cls]

        # Global ByteTrack over outfield players
        players = player_tracker.update_with_detections(players)

        # Team classification + temporal majority-vote smoothing
        player_crops = get_crops(frame, players)
        raw_preds = team_classifier.predict(player_crops) if len(player_crops) > 0 else np.array([], dtype=int)

        smoothed_teams: List[int] = []
        raw_tracker_ids = [int(t) if t is not None else -1 for t in players.tracker_id]
        for idx, tid in enumerate(raw_tracker_ids):
            if idx < len(raw_preds):
                smoothed_teams.append(team_tracker.update_team_prediction(tid, int(raw_preds[idx])))
            else:
                smoothed_teams.append(team_tracker.get_team(tid))
        team_ids = np.array(smoothed_teams, dtype=int)

        # Stable bounded 1..max_ids_per_team jersey IDs
        if stable_allocator is not None and jersey_extractor is not None and len(players) > 0:
            feats = jersey_extractor.extract(frame, players)
            jersey_ids = stable_allocator.step(
                frame_idx=frame_index,
                players=players,
                player_features=feats,
                raw_team_ids=team_ids,
                tracker_ids=raw_tracker_ids,
            )
        else:
            jersey_ids = list(raw_tracker_ids)

        # Goalkeeper team assignment (-2 for Team 0 GK, -3 for Team 1 GK) and Referees (-4)
        gk_teams_binary = resolve_goalkeepers_team_id(players, team_ids, goalkeepers)
        gk_team_ids = np.where(gk_teams_binary == 0, TEAM_A_GK_ID, TEAM_B_GK_ID).astype(int)
        ref_team_ids = np.full(len(referees), REFEREE_ENTITY_ID, dtype=int)

        goalkeepers.tracker_id = gk_team_ids.copy()
        referees.tracker_id = ref_team_ids.copy()

        players.data["team_id"] = team_ids
        goalkeepers.data["team_id"] = gk_team_ids
        referees.data["team_id"] = ref_team_ids

        # Annotate ellipses and labels
        merged = sv.Detections.merge([players, goalkeepers, referees])
        player_colors = team_ids
        gk_colors = np.where(gk_team_ids == TEAM_A_GK_ID, 2, 3).astype(int)
        ref_colors = np.full(len(referees), 4, dtype=int)
        color_lookup = np.concatenate([player_colors, gk_colors, ref_colors]).astype(int)

        if len(merged) > 0:
            annotated = annotators.ellipse.annotate(annotated, merged, custom_color_lookup=color_lookup)
            labels = (
                [str(j) for j in jersey_ids]
                + ["GK"] * len(goalkeepers)
                + ["REF"] * len(referees)
            )
            annotated = annotators.ellipse_label.annotate(
                annotated, merged, labels=labels, custom_color_lookup=color_lookup
            )

        # Ball detection & Kalman tracking
        ball_detections = sv.Detections.empty()
        if use_ball and ball_slicer is not None and ball_tracker is not None and ball_annotator is not None:
            ball_detections = detect_ball_with_slicer(frame, ball_slicer, ball_tracker)
            if ball_data_extractor is not None:
                ball_data_extractor.update(ball_detections, frame_index)
            annotated = ball_annotator.annotate(annotated, ball_detections)

        # 2D tactical radar overlay (reusing `transformer` with zero extra inference!)
        if opts.show_radar and transformer is not None:
            radar_img = render_radar(
                merged,
                transformer=transformer,
                color_lookup=color_lookup,
                ball_detections=ball_detections,
                colors=opts.team_colors,
                pitch_config=pitch_config,
            )
            annotated = overlay_radar(annotated, radar_img)

        # Update physical metrics (speed, direction, cumulative distance)
        if len(players) > 0:
            player_anchors = players.get_anchors_coordinates(sv.Position.BOTTOM_CENTER)
            for idx, tid in enumerate(raw_tracker_ids):
                player_data_extractor.update(
                    tid,
                    (float(player_anchors[idx][0]), float(player_anchors[idx][1])),
                    frame_index,
                    team_id=int(team_ids[idx]),
                )

        if len(goalkeepers) > 0:
            gk_anchors = goalkeepers.get_anchors_coordinates(sv.Position.BOTTOM_CENTER)
            for idx, tid in enumerate(goalkeepers.tracker_id):
                player_data_extractor.update(
                    int(tid),
                    (float(gk_anchors[idx][0]), float(gk_anchors[idx][1])),
                    frame_index,
                    team_id=int(gk_team_ids[idx]),
                )

        tracked_players = sv.Detections.merge([players, goalkeepers])
        merged_team_ids = np.concatenate([team_ids, gk_team_ids]).astype(int)
        merged_tids = [int(t) for t in tracked_players.tracker_id]
        frame_data = player_data_extractor.extract_frame_data(merged_tids, merged_team_ids.tolist())

        # Attach stable jersey IDs for outfield players
        for idx, tid in enumerate(raw_tracker_ids):
            key = (int(team_ids[idx]), int(tid))
            if key in frame_data:
                frame_data[key]["jersey_id"] = int(jersey_ids[idx])

        # Include ball tracking state
        if ball_data_extractor is not None:
            frame_data[(BALL_ENTITY_ID, BALL_ENTITY_ID)] = ball_data_extractor.get_data()

        if frame_index % max(1, opts.display_refresh_frames) == 0:
            last_display_data = dict(frame_data)

        if len(tracked_players) > 0:
            annotated = draw_player_metrics_overlay(
                annotated, tracked_players, merged_team_ids, last_display_data, opts
            )

        _emit_progress(
            progress_callback,
            "processing_frames",
            frame_index + 1,
            max(frame_index + 1, total_frames),
            f"Processed frame {frame_index + 1}" + (f"/{total_frames}" if total_frames else ""),
        )

        yield annotated, frame_data, used_fallback


def analyze_video(
    source_video_path: str | Path,
    output_dir: str | Path,
    model_paths: Optional[ModelPaths] = None,
    device: Optional[str] = None,
    mode: Mode = Mode.FULL_ANALYSIS,
    options: Optional[PipelineOptions] = None,
    output_video_name: str = "annotated_match.mp4",
    output_csv_name: str = "tracking_data.csv",
    progress_callback: Optional[ProgressCallback] = None,
    cancel_event: Optional[threading.Event] = None,
) -> AnalysisResult:
    """High-level entry point for running Sportation CV on a match video.

    Writes annotated video and/or standardized tracking CSV into `output_dir` and returns
    an `AnalysisResult` summary suitable for both CLI and FastAPI backend callers.
    """
    import pandas as pd
    import supervision as sv

    start_time = time.perf_counter()
    src_path = Path(source_video_path)
    if not src_path.exists():
        raise FileNotFoundError(f"Source video not found: {src_path}")

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    opts = options or PipelineOptions()
    models = model_paths or ModelPaths.from_env()
    resolved_device = resolve_device(device)

    _emit_progress(progress_callback, "loading_models", 0, 1, f"Loading models on {resolved_device}...")
    player_model = _load_yolo_model(
        models.player_model, resolved_device, prefer_tensorrt=opts.prefer_tensorrt
    )

    pitch_model = None
    if opts.homography_transform and models.pitch_model is not None and models.pitch_model.exists():
        pitch_model = _load_yolo_model(
            models.pitch_model, resolved_device, prefer_tensorrt=opts.prefer_tensorrt
        )

    ball_model = None
    if opts.ball_detection and models.ball_model is not None and models.ball_model.exists():
        ball_model = _load_yolo_model(
            models.ball_model, resolved_device, prefer_tensorrt=opts.prefer_tensorrt
        )

    video_info = sv.VideoInfo.from_video_path(str(src_path))
    target_video = (out_dir / output_video_name) if opts.save_video else None
    target_csv = (out_dir / output_csv_name) if opts.save_analytics_tracks else None

    rows: List[Dict[str, Any]] = []
    frames_processed = 0
    fallback_count = 0

    stream = run_full_analysis_stream(
        source_video_path=src_path,
        device=resolved_device,
        player_detection_model=player_model,
        pitch_detection_model=pitch_model,
        ball_detection_model=ball_model,
        options=opts,
        clip_model_path=models.clip_model,
        progress_callback=progress_callback,
        cancel_event=cancel_event,
    )

    if target_video is not None:
        with sv.VideoSink(str(target_video), video_info) as sink:
            for frame_idx, (annotated, frame_data, used_fallback) in enumerate(stream):
                sink.write_frame(annotated)
                frames_processed += 1
                if used_fallback:
                    fallback_count += 1
                if opts.save_analytics_tracks and (frame_idx % max(1, opts.sample_rate_tracks) == 0):
                    _append_csv_rows(rows, frame_idx, frame_data, opts)
    else:
        for frame_idx, (_, frame_data, used_fallback) in enumerate(stream):
            frames_processed += 1
            if used_fallback:
                fallback_count += 1
            if opts.save_analytics_tracks and (frame_idx % max(1, opts.sample_rate_tracks) == 0):
                _append_csv_rows(rows, frame_idx, frame_data, opts)

    if target_csv is not None:
        _emit_progress(progress_callback, "saving_csv", 0, 1, f"Saving {len(rows)} rows to CSV...")
        df = pd.DataFrame(rows, columns=TRACKING_CSV_COLUMNS)
        df.to_csv(target_csv, index=False)

    elapsed = time.perf_counter() - start_time
    _emit_progress(progress_callback, "completed", 1, 1, f"Completed in {elapsed:.1f}s")

    return AnalysisResult(
        source_video=src_path,
        output_video=target_video,
        output_csv=target_csv,
        mode=mode,
        device=resolved_device,
        total_frames_processed=frames_processed,
        fps=float(video_info.fps or 25.0),
        width=int(video_info.width),
        height=int(video_info.height),
        elapsed_seconds=elapsed,
        csv_row_count=len(rows),
        homography_fallback_frames=fallback_count,
    )


def _append_csv_rows(
    rows: List[Dict[str, Any]],
    frame_index: int,
    frame_data: Dict[Tuple[int, int], Dict[str, Any]],
    options: PipelineOptions,
) -> None:
    """Append minimal 2D pitch coordinates needed by the ML analytics pipeline."""
    for (team, tid), data in frame_data.items():
        if team == REFEREE_ENTITY_ID:
            continue
        stable_id = data.get("jersey_id")
        export_tid = int(stable_id) if stable_id is not None else int(tid)
        pos = data.get("position")
        pos_x, pos_y = (float(pos[0]), float(pos[1])) if pos is not None else (None, None)

        rows.append(
            {
                "frame": frame_index,
                "team_id": int(team),
                "tracker_id": export_tid,
                "position_x": pos_x if options.homography_transform else None,
                "position_y": pos_y if options.homography_transform else None,
                "speed": data.get("speed"),
            }
        )
