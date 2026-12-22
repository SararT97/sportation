"""End-to-end Sportation CV video analysis pipeline with progress callbacks & cancellation."""

from __future__ import annotations

import importlib.util
import queue
import threading
import time
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

import cv2
import numpy as np

from .ball import (
    BallAnnotator,
    BallDataExtractor,
    BallTracker,
    build_ball_slicer,
    detect_ball_smart,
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
    bgr_to_hex,
    cluster_jersey_colors,
    get_crops,
    match_clusters_to_colors,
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
    source_fps: float = 25.0
    stride: int = 1
    team_assignment: Optional[Dict[str, Any]] = None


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
    task: str = "detect",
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
            return YOLO(str(target), task=task)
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


def _compute_frame_window(
    total_frames: int,
    source_fps: float,
    stride: int,
    start_sec: float = 0.0,
    end_sec: Optional[float] = None,
) -> Tuple[int, Optional[int], int]:
    """Compute `(start_frame, end_frame, expected_processed_frames)` for a time window."""
    s_fps = max(float(source_fps or 25.0), 1e-6)
    step = max(1, int(stride))
    start_f = max(0, int(round(max(0.0, float(start_sec or 0.0)) * s_fps)))
    if total_frames > 0:
        start_f = min(start_f, max(0, total_frames - 1))

    end_f: Optional[int] = None
    if end_sec is not None and float(end_sec) > 0:
        end_f = int(round(float(end_sec) * s_fps))
        if total_frames > 0:
            end_f = min(end_f, total_frames)
        if end_f <= start_f:
            end_f = start_f + 1

    if total_frames > 0:
        effective_end = end_f if end_f is not None else total_frames
        span = max(1, effective_end - start_f)
        expected = max(1, (span + step - 1) // step)
    elif end_f is not None:
        span = max(1, end_f - start_f)
        expected = max(1, (span + step - 1) // step)
    else:
        expected = 0

    return start_f, end_f, expected


def _write_preview_frame(frame: np.ndarray, preview_path: Path, max_width: int = 640) -> None:
    """Atomically save a downscaled JPEG preview frame for live browser UI polling."""
    try:
        preview_path.parent.mkdir(parents=True, exist_ok=True)
        h, w = frame.shape[:2]
        if max_width > 0 and w > max_width:
            scale = max_width / float(w)
            resized = cv2.resize(frame, (max_width, max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
        else:
            resized = frame
        ok, buf = cv2.imencode(".jpg", resized, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        if ok:
            tmp = preview_path.with_suffix(".tmp.jpg")
            tmp.write_bytes(buf.tobytes())
            tmp.replace(preview_path)
    except Exception:
        pass


def _save_player_thumbnails(
    thumbs_dir: Path,
    best_thumbs: Dict[Tuple[int, int], Tuple[float, np.ndarray]],
) -> None:
    """Persist the sharpest captured crop for each `(team_id, stable_jersey_id)`."""
    if not best_thumbs:
        return
    thumbs_dir.mkdir(parents=True, exist_ok=True)
    for (team_id, jid), (_, crop) in best_thumbs.items():
        try:
            if crop is None or crop.size == 0:
                continue
            h, w = crop.shape[:2]
            if h > 180:
                scale = 180.0 / float(h)
                crop = cv2.resize(crop, (max(1, int(w * scale)), 180), interpolation=cv2.INTER_AREA)
            out_path = thumbs_dir / f"{int(team_id)}_{int(jid)}.jpg"
            cv2.imwrite(str(out_path), crop, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
        except Exception:
            continue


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
    shared_clip_model: Optional[Any] = None,
    shared_processor: Optional[Any] = None,
    team_assignment_out: Optional[Dict[str, Any]] = None,
) -> Iterator[Tuple[np.ndarray, Dict[Tuple[int, int], Dict[str, Any]], bool]]:
    """Yield `(annotated_frame, frame_tracking_data, used_homography_fallback)` per frame."""
    import supervision as sv

    opts = options or PipelineOptions()
    src_str = str(source_video_path)
    video_info = sv.VideoInfo.from_video_path(src_str)
    source_fps = float(video_info.fps or 25.0)
    stride = max(1, int(opts.stride))
    fps = source_fps / stride
    total_video_frames = int(video_info.total_frames or 0)
    start_frame, end_frame, expected_frames = _compute_frame_window(
        total_frames=total_video_frames,
        source_fps=source_fps,
        stride=stride,
        start_sec=opts.start_sec,
        end_sec=opts.end_sec,
    )

    gk_cls, pl_cls, ref_cls = _resolve_class_ids(player_detection_model)
    annotators = AnnotatorBundle.create(colors=opts.team_colors, pitch_config=pitch_config)

    # 1) Collect representative player crops across ~20 evenly spaced frames (capped at 350 crops)
    window_span = max(1, (end_frame if end_frame is not None else total_video_frames) - start_frame)
    max_fit_crops = 350
    target_sample_frames = 22
    effective_crop_stride = max(1, max(int(opts.crop_stride), window_span // target_sample_frames))
    if window_span < effective_crop_stride * 8:
        effective_crop_stride = max(1, window_span // 8)
    _emit_progress(progress_callback, "fitting_teams", 0, max(1, window_span), "Collecting player crops...")
    crops: List[np.ndarray] = []
    crop_gen = sv.get_video_frames_generator(
        source_path=src_str,
        stride=effective_crop_stride,
        start=start_frame,
        end=end_frame,
    )
    for step_idx, frame in enumerate(crop_gen):
        _check_cancelled(cancel_event)
        res = player_detection_model(frame, imgsz=opts.player_imgsz, verbose=False)[0]
        dets = sv.Detections.from_ultralytics(res)
        players_only = dets[dets.class_id == pl_cls]
        crops.extend(get_crops(frame, players_only))
        _emit_progress(
            progress_callback,
            "fitting_teams",
            min(step_idx * effective_crop_stride, window_span),
            max(1, window_span),
            f"Collected {len(crops)} player crops",
        )
        if len(crops) >= max_fit_crops:
            crops = crops[:max_fit_crops]
            break

    team_kwargs: Dict[str, Any] = {"device": device}
    if clip_model_path:
        team_kwargs["clip_model_path"] = clip_model_path
    if shared_clip_model is not None and shared_processor is not None:
        team_kwargs["shared_clip_model"] = shared_clip_model
        team_kwargs["shared_processor"] = shared_processor
    team_classifier = TeamClassifier(**team_kwargs)
    team_classifier.fit(crops)

    # Match unsupervised clusters (0/1) to the two chosen team jersey colors when enabled
    cluster_hex: List[Optional[str]] = [None, None]
    swapped = False
    match_conf = 0.0
    if team_classifier.fit_labels is not None and len(crops) == len(team_classifier.fit_labels):
        cluster_bgr = cluster_jersey_colors(crops, team_classifier.fit_labels)
        cluster_hex = [bgr_to_hex(c) if c is not None else None for c in cluster_bgr]
        if opts.match_team_colors and len(opts.team_colors) >= 2:
            swapped, match_conf = match_clusters_to_colors(cluster_bgr, opts.team_colors[:2])
            team_classifier.swap_labels = swapped
            if swapped:
                cluster_hex = [cluster_hex[1], cluster_hex[0]]
    if team_assignment_out is not None:
        team_assignment_out.update(
            {
                "auto": bool(opts.match_team_colors),
                "swapped": bool(swapped),
                "confidence": float(match_conf),
                "detected_colors": cluster_hex,
            }
        )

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

    preview_path = Path(opts.preview_path) if opts.preview_path else None
    last_preview_ts = 0.0
    thumbs_dir = Path(opts.thumbnails_dir) if opts.thumbnails_dir else None
    best_thumbs: Dict[Tuple[int, int], Tuple[float, np.ndarray]] = {}

    # Per-track CLIP embedding cache: avoids redundant CLIP passes for already-locked tracks
    track_feat_cache: Dict[int, Tuple[int, np.ndarray]] = {}
    reid_refresh_interval = 10

    # 3) Main per-frame processing loop (inside [start_frame, end_frame) with stride)
    frame_gen = sv.get_video_frames_generator(
        source_path=src_str,
        stride=stride,
        start=start_frame,
        end=end_frame,
    )
    try:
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

            # Single-pass CLIP + track-ID caching (eliminates duplicate CLIP pass & per-frame UMAP!)
            n_pl = len(players)
            raw_tracker_ids = [int(t) if t is not None else -1 for t in players.tracker_id] if n_pl > 0 else []
            needed_indices: List[int] = []
            for idx, tid in enumerate(raw_tracker_ids):
                cached = track_feat_cache.get(tid)
                team_locked = tid >= 0 and team_tracker.is_locked(tid)
                need_reid = (
                    stable_allocator is not None
                    and (cached is None or (frame_index - cached[0]) >= reid_refresh_interval)
                )
                if tid < 0 or (not team_locked) or need_reid:
                    needed_indices.append(idx)

            fresh_team_preds: Dict[int, int] = {}
            fresh_reid_feats: Dict[int, np.ndarray] = {}
            if needed_indices:
                sub_dets = players[needed_indices]
                needed_crops = get_crops(frame, sub_dets)
                team_feats, reid_feats = team_classifier.extract_unified_features(needed_crops)
                preds_needed = team_classifier.predict_from_features(team_feats)
                for local_i, global_idx in enumerate(needed_indices):
                    fresh_team_preds[global_idx] = int(preds_needed[local_i])
                    fresh_reid_feats[global_idx] = reid_feats[local_i]
                    tid_cur = raw_tracker_ids[global_idx]
                    if tid_cur >= 0:
                        track_feat_cache[tid_cur] = (frame_index, reid_feats[local_i])

            smoothed_teams: List[int] = []
            for idx, tid in enumerate(raw_tracker_ids):
                if idx in fresh_team_preds:
                    smoothed_teams.append(team_tracker.update_team_prediction(tid, fresh_team_preds[idx]))
                else:
                    smoothed_teams.append(team_tracker.get_team(tid))
            team_ids = np.array(smoothed_teams, dtype=int)

            # Stable bounded 1..max_ids_per_team jersey IDs (reusing unified CLIP+HSV features!)
            if stable_allocator is not None and n_pl > 0:
                feat_dim = 640
                for f_arr in fresh_reid_feats.values():
                    feat_dim = len(f_arr)
                    break
                else:
                    for _, f_arr in track_feat_cache.values():
                        feat_dim = len(f_arr)
                        break
                feats_list: List[np.ndarray] = []
                for idx, tid in enumerate(raw_tracker_ids):
                    if idx in fresh_reid_feats:
                        feats_list.append(fresh_reid_feats[idx])
                    elif tid in track_feat_cache:
                        feats_list.append(track_feat_cache[tid][1])
                    else:
                        feats_list.append(np.zeros((feat_dim,), dtype=np.float32))
                feats = np.stack(feats_list, axis=0)
                jersey_ids = stable_allocator.step(
                    frame_idx=frame_index,
                    players=players,
                    player_features=feats,
                    raw_team_ids=team_ids,
                    tracker_ids=raw_tracker_ids,
                )
            else:
                jersey_ids = list(raw_tracker_ids)

            # Capture sharpest full-body thumbnail per (team_id, stable_jersey_id)
            if thumbs_dir is not None and len(players) > 0:
                fh, fw = frame.shape[:2]
                confs = getattr(players, "confidence", None)
                for idx in range(len(players)):
                    t_id = int(team_ids[idx])
                    j_id = int(jersey_ids[idx])
                    if t_id not in (0, 1) or j_id <= 0:
                        continue
                    x1, y1, x2, y2 = [float(v) for v in players.xyxy[idx]]
                    bw, bh = x2 - x1, y2 - y1
                    if bw < 14 or bh < 24:
                        continue
                    conf_val = float(confs[idx]) if confs is not None and idx < len(confs) else 1.0
                    # Penalize boxes touching frame border so full-body crops win
                    edge_pen = 0.4 if (x1 < 4 or y1 < 4 or x2 > fw - 4 or y2 > fh - 4) else 1.0
                    score = bw * bh * conf_val * edge_pen
                    prev = best_thumbs.get((t_id, j_id))
                    if prev is None or score > prev[0]:
                        pad_x, pad_y = bw * 0.15, bh * 0.12
                        cx1 = max(0, int(x1 - pad_x))
                        cy1 = max(0, int(y1 - pad_y))
                        cx2 = min(fw, int(x2 + pad_x))
                        cy2 = min(fh, int(y2 + pad_y))
                        if cx2 > cx1 and cy2 > cy1:
                            best_thumbs[(t_id, j_id)] = (score, frame[cy1:cy2, cx1:cx2].copy())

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

            # Ball detection & Kalman tracking (Kalman-guided single ROI + zero-loss full-grid fallback)
            ball_detections = sv.Detections.empty()
            if use_ball and ball_slicer is not None and ball_tracker is not None and ball_annotator is not None:
                ball_detections = detect_ball_smart(
                    frame,
                    ball_detection_model,
                    ball_slicer,
                    ball_tracker,
                    imgsz=opts.ball_imgsz,
                    conf=opts.ball_conf,
                )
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

            if preview_path is not None:
                now = time.perf_counter()
                if (now - last_preview_ts) >= max(0.25, float(opts.preview_interval_sec)):
                    _write_preview_frame(annotated, preview_path, max_width=opts.preview_width)
                    last_preview_ts = now

            _emit_progress(
                progress_callback,
                "processing_frames",
                frame_index + 1,
                max(frame_index + 1, expected_frames),
                f"Processed frame {frame_index + 1}" + (f"/{expected_frames}" if expected_frames else ""),
            )

            yield annotated, frame_data, used_fallback
    finally:
        if thumbs_dir is not None and best_thumbs:
            _save_player_thumbnails(thumbs_dir, best_thumbs)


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
    loaded_models: Optional[Dict[str, Any]] = None,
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
    cache = loaded_models if loaded_models is not None else {}

    def _get_or_load(role: str, path: Optional[Path], task: str = "detect") -> Any:
        if path is None or not path.exists():
            return None
        key = (role, str(path.resolve()), resolved_device, bool(opts.prefer_tensorrt), task)
        if key not in cache:
            cache[key] = _load_yolo_model(
                path, resolved_device, prefer_tensorrt=opts.prefer_tensorrt, task=task
            )
        return cache[key]

    _emit_progress(progress_callback, "loading_models", 0, 1, f"Loading models on {resolved_device}...")
    player_model = _get_or_load("player", models.player_model, task="detect")
    if player_model is None:
        raise FileNotFoundError(f"Player model not found: {models.player_model}")

    pitch_model = _get_or_load("pitch", models.pitch_model, task="detect") if opts.homography_transform else None
    ball_model = _get_or_load("ball", models.ball_model, task="detect") if opts.ball_detection else None

    clip_key = ("clip", str(models.clip_model), resolved_device)
    if clip_key not in cache and loaded_models is not None:
        from transformers import AutoProcessor, CLIPVisionModel

        clip_m = CLIPVisionModel.from_pretrained(models.clip_model).to(resolved_device)
        clip_m.eval()
        clip_p = AutoProcessor.from_pretrained(models.clip_model)
        cache[clip_key] = (clip_m, clip_p)
    shared_clip, shared_proc = cache.get(clip_key, (None, None))

    video_info = sv.VideoInfo.from_video_path(str(src_path))
    source_fps = float(video_info.fps or 25.0)
    stride = max(1, int(opts.stride))
    effective_fps = source_fps / stride
    _, _, expected_frames = _compute_frame_window(
        total_frames=int(video_info.total_frames or 0),
        source_fps=source_fps,
        stride=stride,
        start_sec=opts.start_sec,
        end_sec=opts.end_sec,
    )
    out_video_info = sv.VideoInfo(
        width=int(video_info.width),
        height=int(video_info.height),
        fps=effective_fps,
        total_frames=expected_frames or None,
    )

    target_video = (out_dir / output_video_name) if opts.save_video else None
    target_csv = (out_dir / output_csv_name) if opts.save_analytics_tracks else None

    rows: List[Dict[str, Any]] = []
    frames_processed = 0
    fallback_count = 0
    team_assignment: Dict[str, Any] = {}

    pitch_len_cm = int(round(max(80.0, min(130.0, float(opts.pitch_length_m or 105.0))) * 100.0))
    pitch_wid_cm = int(round(max(45.0, min(95.0, float(opts.pitch_width_m or 68.0))) * 100.0))
    pitch_cfg = SoccerPitchConfiguration(width=pitch_wid_cm, length=pitch_len_cm)

    stream = run_full_analysis_stream(
        source_video_path=src_path,
        device=resolved_device,
        player_detection_model=player_model,
        pitch_detection_model=pitch_model,
        ball_detection_model=ball_model,
        options=opts,
        clip_model_path=models.clip_model,
        pitch_config=pitch_cfg,
        progress_callback=progress_callback,
        cancel_event=cancel_event,
        shared_clip_model=shared_clip,
        shared_processor=shared_proc,
        team_assignment_out=team_assignment,
    )

    if target_video is not None:
        with sv.VideoSink(str(target_video), out_video_info) as sink:
            write_q: "queue.Queue[Optional[np.ndarray]]" = queue.Queue(maxsize=24)
            write_err: List[BaseException] = []

            def _writer_worker() -> None:
                try:
                    while True:
                        item = write_q.get()
                        if item is None:
                            break
                        sink.write_frame(item)
                except BaseException as exc:  # pragma: no cover
                    write_err.append(exc)

            writer_t = threading.Thread(target=_writer_worker, daemon=True, name="sportation-video-writer")
            writer_t.start()
            try:
                for frame_idx, (annotated, frame_data, used_fallback) in enumerate(stream):
                    if write_err:
                        raise write_err[0]
                    write_q.put(annotated)
                    frames_processed += 1
                    if used_fallback:
                        fallback_count += 1
                    if opts.save_analytics_tracks and (frame_idx % max(1, opts.sample_rate_tracks) == 0):
                        _append_csv_rows(rows, frame_idx, frame_data, opts)
            finally:
                write_q.put(None)
                writer_t.join()
            if write_err:
                raise write_err[0]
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
        fps=effective_fps,
        width=int(video_info.width),
        height=int(video_info.height),
        elapsed_seconds=elapsed,
        csv_row_count=len(rows),
        homography_fallback_frames=fallback_count,
        source_fps=source_fps,
        stride=stride,
        team_assignment=team_assignment or None,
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
