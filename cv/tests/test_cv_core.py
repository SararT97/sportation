"""Unit tests for core algorithmic components of sportation_cv (no GPU/weights required)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from sportation_cv.ball import BallKalmanTracker
from sportation_cv.config import (
    BALL_ENTITY_ID,
    ModelPaths,
    PipelineOptions,
)
from sportation_cv.models import check_models
from sportation_cv.pitch import (
    DEFAULT_PITCH_CONFIG,
    PitchKeypoints,
    SoccerPitchConfiguration,
    ViewTransformer,
    compute_view_transformer,
)
from sportation_cv.pipeline import (
    TRACKING_CSV_COLUMNS,
    _append_csv_rows,
    _compute_frame_window,
    _resolve_accelerated_model_path,
)
from sportation_cv.team import (
    TeamTracker,
    cluster_jersey_colors,
    match_clusters_to_colors,
)
from sportation_cv.tracking import (
    FallbackIOUTracker,
    PlayerDataExtractor,
    PlayerSpeedEstimator,
    StableIDAllocator,
    StableIDConfig,
)


def test_pitch_configuration_has_32_vertices() -> None:
    cfg = SoccerPitchConfiguration()
    assert len(cfg.vertices) == 32
    assert len(cfg.labels) == 32
    assert len(cfg.colors) == 32
    assert cfg.length == 10500
    assert cfg.width == 6800


def test_view_transformer_scales_points_accurately() -> None:
    src = np.array([[0, 0], [100, 0], [100, 50], [0, 50]], dtype=np.float32)
    dst = np.array([[0, 0], [1000, 0], [1000, 500], [0, 500]], dtype=np.float32)
    vt = ViewTransformer(src, dst)

    pts = np.array([[50, 25], [25, 10]], dtype=np.float32)
    out = vt.transform_points(pts)
    assert np.allclose(out, [[500, 250], [250, 100]], atol=1e-2)


def test_compute_view_transformer_returns_none_when_insufficient_points() -> None:
    kp = PitchKeypoints(xy=np.zeros((1, 32, 2), dtype=np.float32))
    kp.xy[0, 0] = [10.0, 20.0]
    kp.xy[0, 1] = [30.0, 40.0]
    assert compute_view_transformer(kp, DEFAULT_PITCH_CONFIG) is None


def test_player_speed_and_distance_estimator() -> None:
    # 1 pixel == 10 cm homography
    src = np.array([[0, 0], [100, 0], [100, 100], [0, 100]], dtype=np.float32)
    dst = src * 10.0
    vt = ViewTransformer(src, dst)

    est = PlayerSpeedEstimator(frame_rate=25.0, transformer=vt)
    extractor = PlayerDataExtractor(est)

    # Move +10 px in X (= +100 cm = 1.0 m) over 25 frames (= 1.0 second) => 100 cm/s, angle 0 deg
    extractor.update(tracker_id=7, raw_position=(10.0, 10.0), frame_index=0, team_id=0)
    extractor.update(tracker_id=7, raw_position=(20.0, 10.0), frame_index=25, team_id=0)

    data = extractor.extract_frame_data(tracker_ids=[7], team_ids=[0])
    row = data[(0, 7)]
    assert row["speed"] == pytest.approx(100.0, rel=1e-3)
    assert row["total_distance_m"] == pytest.approx(1.0, rel=1e-3)


def test_team_tracker_smooths_transient_misclassifications() -> None:
    tt = TeamTracker(window_size=10, confidence_threshold=0.7)
    for _ in range(8):
        assert tt.update_team_prediction(1, 0) == 0
    # Two noisy frames predicting team 1 should NOT flip team 0
    assert tt.update_team_prediction(1, 1) == 0
    assert tt.update_team_prediction(1, 1) == 0


def test_stable_id_allocator_keeps_ids_bounded_1_to_12() -> None:
    allocator = StableIDAllocator(StableIDConfig(max_ids_per_team=12), frame_wh=(1920, 1080))
    rng = np.random.default_rng(42)

    # Simulate 15 players in Team 0 simultaneously — IDs must remain in 1..12
    anchors = np.column_stack([np.linspace(100, 1800, 15), np.full(15, 500.0)]).astype(np.float32)
    feats = rng.normal(size=(15, 32)).astype(np.float32)
    feats /= np.linalg.norm(feats, axis=1, keepdims=True) + 1e-9
    raw_teams = np.zeros(15, dtype=int)
    tids = list(range(100, 115))

    assigned = allocator.step_anchors(0, anchors, feats, raw_teams, tids)
    assert len(assigned) == 15
    assert all(1 <= jid <= 12 for jid in assigned)

    # Next frame with tiny jitter must keep identical IDs for tracked players
    assigned_next = allocator.step_anchors(1, anchors + 1.0, feats, raw_teams, tids)
    assert assigned_next[:12] == assigned[:12]


def test_ball_kalman_tracker_selects_closest_candidate() -> None:
    kt = BallKalmanTracker()
    idx0 = kt.update_points(np.array([[100.0, 200.0]], dtype=np.float32))
    assert idx0 == 0
    # Provide two candidates: one near (102, 201) and a false positive far away at (900, 900)
    idx1 = kt.update_points(np.array([[900.0, 900.0], [102.0, 201.0]], dtype=np.float32))
    assert idx1 == 1


def test_check_models_reports_missing_and_existing(tmp_path: Path) -> None:
    player_pt = tmp_path / "player.pt"
    player_pt.write_bytes(b"fake-weights")
    paths = ModelPaths(
        player_model=player_pt,
        pitch_model=tmp_path / "missing_pitch.pt",
        ball_model=tmp_path / "missing_ball.pt",
    )
    statuses = {s.role: s for s in check_models(paths)}
    assert statuses["player"].exists is True
    assert statuses["pitch"].exists is False
    assert statuses["ball"].exists is False


def test_csv_export_matches_ml_schema_contract() -> None:
    rows = []
    frame_data = {
        (0, 55): {
            "jersey_id": 9,
            "position": (5250.0, 3400.0),
            "speed": 450.0,
            "total_distance_m": 120.4,
        },
        (BALL_ENTITY_ID, BALL_ENTITY_ID): {
            "position": (5300.0, 3410.0),
            "speed": 900.0,
            "total_distance_m": 40.0,
        },
    }
    _append_csv_rows(rows, frame_index=3, frame_data=frame_data, options=PipelineOptions())
    assert len(rows) == 2
    assert list(rows[0].keys()) == TRACKING_CSV_COLUMNS
    # Player should export stable jersey_id (9), not raw ByteTrack ID (55)
    assert rows[0]["team_id"] == 0
    assert rows[0]["tracker_id"] == 9
    assert rows[1]["team_id"] == BALL_ENTITY_ID
    assert rows[1]["tracker_id"] == BALL_ENTITY_ID


def test_fallback_iou_tracker_preserves_ids_across_frames() -> None:
    class _FakeDets:
        def __init__(self, xyxy: np.ndarray) -> None:
            self.xyxy = xyxy
            self.tracker_id = None

        def __len__(self) -> int:
            return len(self.xyxy)

    tracker = FallbackIOUTracker(lost_track_buffer=30, iou_threshold=0.2)
    f1 = tracker.update_with_detections(
        _FakeDets(np.array([[10, 10, 50, 100], [200, 20, 240, 110]], dtype=np.float32))
    )
    assert list(f1.tracker_id) == [1, 2]

    # Slightly shifted boxes in reversed order must keep matching IDs [2, 1]
    f2 = tracker.update_with_detections(
        _FakeDets(np.array([[202, 21, 242, 111], [12, 11, 52, 101]], dtype=np.float32))
    )
    assert list(f2.tracker_id) == [2, 1]


def test_resolve_accelerated_model_path_and_check_models_engine(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pt_file = tmp_path / "player_detection.pt"
    eng_file = tmp_path / "player_detection.engine"
    pt_file.write_bytes(b"pt-bytes")
    eng_file.write_bytes(b"trt-engine-bytes")

    # CPU never switches to TensorRT .engine
    assert _resolve_accelerated_model_path(pt_file, "cpu", prefer_tensorrt=True) == pt_file

    # Opt-out flag preserves .pt even on CUDA
    assert _resolve_accelerated_model_path(pt_file, "cuda", prefer_tensorrt=False) == pt_file

    # When tensorrt is available on CUDA, sibling .engine is preferred
    monkeypatch.setattr("importlib.util.find_spec", lambda name: object() if name == "tensorrt" else None)
    assert _resolve_accelerated_model_path(pt_file, "cuda", prefer_tensorrt=True) == eng_file

    # When tensorrt is missing, safely stays on .pt
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    assert _resolve_accelerated_model_path(pt_file, "cuda", prefer_tensorrt=True) == pt_file

    # check_models surfaces engine_exists
    paths = ModelPaths(player_model=pt_file, pitch_model=None, ball_model=None)
    statuses = {s.role: s for s in check_models(paths)}
    assert statuses["player"].exists is True
    assert statuses["player"].engine_exists is True


def test_stride_effective_fps_preserves_speed_accuracy() -> None:
    # 1 px == 10 cm homography; player moves 10 px (=100 cm = 1.0 m) per 1.0 second
    src = np.array([[0, 0], [100, 0], [100, 100], [0, 100]], dtype=np.float32)
    vt = ViewTransformer(src, src * 10.0)

    # stride=1 at 30 fps: 30 processed frames = 1.0 s
    est1 = PlayerSpeedEstimator(frame_rate=30.0 / 1, transformer=vt)
    est1.update((0, 1), (0.0, 0.0), 0)
    est1.update((0, 1), (10.0, 0.0), 30)

    # stride=3 at 30 fps -> effective 10 fps: 10 processed frames = 1.0 s
    est3 = PlayerSpeedEstimator(frame_rate=30.0 / 3, transformer=vt)
    est3.update((0, 1), (0.0, 0.0), 0)
    est3.update((0, 1), (10.0, 0.0), 10)

    spd1, dist1 = est1.get_speed_distance((0, 1))
    spd3, dist3 = est3.get_speed_distance((0, 1))
    assert spd1 == pytest.approx(100.0, rel=1e-3)
    assert spd3 == pytest.approx(spd1, rel=1e-3)
    assert dist3 == pytest.approx(dist1, rel=1e-3)


def test_team_cluster_jersey_color_matching_swaps_when_inverted() -> None:
    # Synthetic BGR crops: cluster 0 = bright red jerseys, cluster 1 = sky blue jerseys
    red_crop = np.full((60, 40, 3), (20, 20, 220), dtype=np.uint8)
    blue_crop = np.full((60, 40, 3), (225, 175, 105), dtype=np.uint8)
    crops = [red_crop, red_crop, blue_crop, blue_crop]
    labels = np.array([0, 0, 1, 1], dtype=int)

    cluster_bgr = cluster_jersey_colors(crops, labels)
    # User chose Team 0 = sky blue (#6CABDD), Team 1 = red (#DC1414) -> must swap!
    swap, conf = match_clusters_to_colors(cluster_bgr, ["#6CABDD", "#DC1414"])
    assert swap is True
    assert conf > 0.3

    # When Team 0 = red, Team 1 = sky blue -> no swap
    swap_ok, conf_ok = match_clusters_to_colors(cluster_bgr, ["#DC1414", "#6CABDD"])
    assert swap_ok is False
    assert conf_ok > 0.3


def test_compute_frame_window_handles_start_end_and_stride() -> None:
    start_f, end_f, expected = _compute_frame_window(
        total_frames=3000, source_fps=30.0, stride=3, start_sec=10.0, end_sec=20.0
    )
    assert start_f == 300
    assert end_f == 600
    assert expected == 100


def test_dynamic_stadium_pitch_dimensions_scale_vertices() -> None:
    # Anfield: 101m x 68m -> 10100 cm x 6800 cm
    anfield = SoccerPitchConfiguration(width=6800, length=10100)
    assert len(anfield.vertices) == 32
    xs = [pt[0] for pt in anfield.vertices]
    ys = [pt[1] for pt in anfield.vertices]
    assert max(xs) == 10100
    assert max(ys) == 6800
    # Halfway line touchline keypoints must sit at exact half-length (5050 cm)
    assert (5050.0, 0) in anfield.vertices
    assert (5050.0, 6800) in anfield.vertices

    opts = PipelineOptions(pitch_length_m=101.0, pitch_width_m=68.0)
    assert opts.pitch_length_m == 101.0
    assert opts.pitch_width_m == 68.0


def test_team_tracker_lock_and_kalman_ball_roi_fallback() -> None:
    # 1) TeamTracker.is_locked triggers after >=12 consistent votes
    tt = TeamTracker(window_size=20, confidence_threshold=0.6)
    for _ in range(11):
        tt.update_team_prediction(42, 1)
    assert tt.is_locked(42) is False
    tt.update_team_prediction(42, 1)
    assert tt.is_locked(42) is True

    # 2) BallKalmanTracker.predict_next_xy returns prediction while locked, None after >5 misses
    kt = BallKalmanTracker()
    assert kt.predict_next_xy() is None
    kt.update_points(np.array([[500.0, 400.0]], dtype=np.float32))
    kt.update_points(np.array([[510.0, 405.0]], dtype=np.float32))
    pred = kt.predict_next_xy()
    assert pred is not None
    assert pred[0] > 500.0 and pred[1] > 400.0
    for _ in range(6):
        kt.update_points(np.empty((0, 2), dtype=np.float32))
    assert kt.predict_next_xy() is None

    # 3) detect_ball_smart uses ROI on hit and falls back to slicer on ROI miss
    sv = pytest.importorskip("supervision")
    from sportation_cv.ball import BallTracker, detect_ball_smart

    bt = BallTracker()
    bt.kalman_tracker.update_points(np.array([[600.0, 500.0]], dtype=np.float32))

    calls = {"roi": 0, "slicer": 0}

    class _FakeBox:
        def __init__(self, xyxy):
            self._xyxy = xyxy

    def _make_dets(xyxy):
        if len(xyxy) == 0:
            return sv.Detections.empty()
        return sv.Detections(
            xyxy=np.array(xyxy, dtype=np.float32),
            confidence=np.ones(len(xyxy), dtype=np.float32),
            class_id=np.zeros(len(xyxy), dtype=int),
        )

    def fake_slicer(frame):
        calls["slicer"] += 1
        return _make_dets([[100.0, 100.0, 120.0, 120.0]])

    # Case A: ROI returns a detection -> slicer is NOT called
    roi_hits = {"return_hit": True}

    def fake_ball_model(crop, imgsz=640, conf=0.6, verbose=False):
        calls["roi"] += 1
        return ["HIT" if roi_hits["return_hit"] else "MISS"]

    orig_from_ultra = sv.Detections.from_ultralytics
    try:
        sv.Detections.from_ultralytics = staticmethod(
            lambda r: _make_dets([[310.0, 310.0, 330.0, 330.0]]) if r == "HIT" else _make_dets([])
        )
        frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
        d_hit = detect_ball_smart(frame, fake_ball_model, fake_slicer, bt)
        assert len(d_hit) == 1
        assert calls["roi"] == 1 and calls["slicer"] == 0

        # Case B: ROI misses -> automatically falls back to full slicer on same frame!
        roi_hits["return_hit"] = False
        d_miss = detect_ball_smart(frame, fake_ball_model, fake_slicer, bt)
        assert len(d_miss) == 1
        assert calls["roi"] == 2 and calls["slicer"] == 1
    finally:
        sv.Detections.from_ultralytics = orig_from_ultra
