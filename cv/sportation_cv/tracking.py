"""Player speed/distance estimation, structured data extraction, and stable 1..12 jersey IDs."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from .pitch import ViewTransformer

EntityKey = Tuple[int, int]


def measure_distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    return float(np.linalg.norm(np.asarray(p1, dtype=np.float64) - np.asarray(p2, dtype=np.float64)))


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b)) + 1e-9
    return float(np.dot(a, b) / denom)


class PlayerSpeedEstimator:
    """Computes real-world pitch position (cm), instantaneous speed (cm/s), and distance (cm)."""

    def __init__(
        self,
        frame_rate: float = 25.0,
        transformer: Optional[ViewTransformer] = None,
    ) -> None:
        self.frame_rate = max(float(frame_rate), 1e-6)
        self.transformer = transformer
        self.last_raw_positions: Dict[EntityKey, Tuple[float, float]] = {}
        self.last_transformed_positions: Dict[EntityKey, Tuple[float, float]] = {}
        self.total_distance: Dict[EntityKey, float] = {}
        self.last_frame_index: Dict[EntityKey, int] = {}
        self.speed: Dict[EntityKey, float] = {}

    def _transform(self, raw_position: Tuple[float, float]) -> Tuple[float, float]:
        if self.transformer is None:
            return (float(raw_position[0]), float(raw_position[1]))
        arr = np.array([raw_position], dtype=np.float32)
        pt = self.transformer.transform_points(arr)[0]
        return (float(pt[0]), float(pt[1]))

    def update(
        self,
        entity_key: EntityKey,
        raw_position: Tuple[float, float],
        frame_index: int,
    ) -> None:
        current_transformed = self._transform(raw_position)

        if entity_key not in self.last_raw_positions:
            self.last_raw_positions[entity_key] = raw_position
            self.last_transformed_positions[entity_key] = current_transformed
            self.total_distance[entity_key] = 0.0
            self.last_frame_index[entity_key] = frame_index
            self.speed[entity_key] = 0.0
            return

        prev_raw = self.last_raw_positions[entity_key]
        prev_transformed = self._transform(prev_raw)
        time_delta = (frame_index - self.last_frame_index[entity_key]) / self.frame_rate

        if time_delta > 0:
            dist = measure_distance(prev_transformed, current_transformed)
            self.total_distance[entity_key] += dist
            self.speed[entity_key] = dist / time_delta  # cm/s

        self.last_raw_positions[entity_key] = raw_position
        self.last_transformed_positions[entity_key] = current_transformed
        self.last_frame_index[entity_key] = frame_index

    def get_speed_distance(
        self, entity_key: EntityKey
    ) -> Tuple[Optional[float], Optional[float]]:
        if entity_key not in self.total_distance:
            return None, None
        return self.speed.get(entity_key, 0.0), self.total_distance[entity_key]


class PlayerDataExtractor:
    """Tracks per-entity 2D pitch coordinates, speed, and cumulative running distance."""

    def __init__(self, speed_estimator: PlayerSpeedEstimator) -> None:
        self.speed_estimator = speed_estimator
        self.team_ids: Dict[EntityKey, int] = {}

    def update(
        self,
        tracker_id: int,
        raw_position: Tuple[float, float],
        frame_index: int,
        team_id: int,
    ) -> None:
        key: EntityKey = (int(team_id), int(tracker_id))
        self.speed_estimator.update(key, raw_position, frame_index)
        self.team_ids[key] = int(team_id)

    def extract_frame_data(
        self,
        tracker_ids: List[int],
        team_ids: List[int],
    ) -> Dict[EntityKey, Dict[str, Any]]:
        frame_data: Dict[EntityKey, Dict[str, Any]] = {}
        for tid, team in zip(tracker_ids, team_ids):
            key: EntityKey = (int(team), int(tid))
            speed, total_dist_cm = self.speed_estimator.get_speed_distance(key)
            total_dist_m = (total_dist_cm / 100.0) if total_dist_cm is not None else None
            position = self.speed_estimator.last_transformed_positions.get(key)
            frame_data[key] = {
                "position": position,
                "speed": speed,
                "team_id": int(team),
                "total_distance_m": total_dist_m,
            }
        return frame_data


@dataclass
class StableIDConfig:
    """Configuration for per-team bounded jersey ID assignment (default 1..12)."""

    max_ids_per_team: int = 12
    w_app: float = 0.75
    w_pos: float = 0.25
    max_cost_reid: float = 0.65
    forget_after: int = 150
    team_hysteresis: int = 7


@dataclass
class _TrackMem:
    team_votes: deque
    last_team: Optional[int] = None


class StableIDAllocator:
    """Maintains per-team stable jersey IDs [1..max_ids_per_team] via appearance + position re-ID."""

    def __init__(self, cfg: StableIDConfig, frame_wh: Tuple[int, int]) -> None:
        self.cfg = cfg
        self.width, self.height = frame_wh
        self.ids: Dict[int, Dict[int, Dict[str, Any]]] = {0: {}, 1: {}}
        self.free_ids: Dict[int, List[int]] = {
            0: list(range(1, cfg.max_ids_per_team + 1)),
            1: list(range(1, cfg.max_ids_per_team + 1)),
        }
        self.tracker_map: Dict[int, Tuple[int, int]] = {}
        self.track_mem: Dict[int, _TrackMem] = defaultdict(
            lambda: _TrackMem(team_votes=deque(maxlen=self.cfg.team_hysteresis))
        )
        self.last_seen: Dict[int, Dict[int, int]] = {0: {}, 1: {}}

    def _norm_pos(self, xy: np.ndarray) -> np.ndarray:
        return np.array(
            [xy[0] / (self.width + 1e-9), xy[1] / (self.height + 1e-9)],
            dtype=np.float32,
        )

    def _ensure_id(self, team: int, jersey_id: int) -> None:
        if jersey_id not in self.ids[team]:
            self.ids[team][jersey_id] = {"feat": None, "pos": None, "n": 0}

    def _update_proto(
        self, team: int, jersey_id: int, feat: np.ndarray, pos_xy: np.ndarray
    ) -> None:
        self._ensure_id(team, jersey_id)
        slot = self.ids[team][jersey_id]
        if slot["feat"] is None:
            slot["feat"] = feat.copy()
            slot["pos"] = pos_xy.copy()
            slot["n"] = 1
        else:
            k = min(0.9, 0.1 + 0.8 / (slot["n"] + 1))
            slot["feat"] = (1.0 - k) * slot["feat"] + k * feat
            slot["pos"] = pos_xy.copy()
            slot["n"] += 1

    def _match_to_existing(
        self,
        team: int,
        feats: List[np.ndarray],
        poss: List[np.ndarray],
    ) -> List[Optional[int]]:
        existing_ids = sorted(self.ids[team].keys())
        if not existing_ids:
            return [None] * len(feats)

        n_det = len(feats)
        n_ext = len(existing_ids)
        cost_matrix = np.ones((n_det, n_ext), dtype=np.float32)

        for d in range(n_det):
            for e, jid in enumerate(existing_ids):
                proto = self.ids[team][jid]
                if proto["feat"] is None or proto["pos"] is None:
                    app_cost = 1.0
                    pos_cost = 1.0
                else:
                    sim = _cosine_similarity(feats[d], proto["feat"])
                    app_cost = 1.0 - sim
                    pos_dist = float(
                        np.linalg.norm(self._norm_pos(poss[d]) - self._norm_pos(proto["pos"]))
                    )
                    pos_cost = min(1.0, pos_dist)
                cost_matrix[d, e] = self.cfg.w_app * app_cost + self.cfg.w_pos * pos_cost

        try:
            from scipy.optimize import linear_sum_assignment

            rows, cols = linear_sum_assignment(cost_matrix)
            assign: List[Optional[int]] = [None] * n_det
            for r, c in zip(rows, cols):
                if cost_matrix[r, c] <= self.cfg.max_cost_reid:
                    assign[r] = existing_ids[c]
            return assign
        except ImportError:
            assign = [None] * n_det
            used: set[int] = set()
            for d in np.argsort(cost_matrix.min(axis=1)):
                e = int(np.argmin(cost_matrix[d]))
                if e not in used and cost_matrix[d, e] <= self.cfg.max_cost_reid:
                    assign[d] = existing_ids[e]
                    used.add(e)
            return assign

    def _assign_new_ids(self, team: int, num_needed: int) -> List[int]:
        pool = self.free_ids[team]
        take = min(num_needed, len(pool))
        new_ids = pool[:take]
        self.free_ids[team] = pool[take:]
        return new_ids

    def _release_if_stale(self, team: int, jersey_id: int, frame_idx: int) -> None:
        last = self.last_seen[team].get(jersey_id, -(10**9))
        if frame_idx - last > self.cfg.forget_after:
            self.ids[team].pop(jersey_id, None)
            if jersey_id not in self.free_ids[team]:
                self.free_ids[team].append(jersey_id)
                self.free_ids[team].sort()
            self.last_seen[team].pop(jersey_id, None)

    def smooth_team_for_tracker(self, tracker_id: int, team_pred: int) -> int:
        mem = self.track_mem[tracker_id]
        mem.team_votes.append(int(team_pred))
        if mem.last_team is None:
            mem.last_team = int(team_pred)
            return int(team_pred)
        votes = list(mem.team_votes)
        maj = 1 if sum(votes) >= (len(votes) + 1) // 2 else 0
        if maj != mem.last_team and len(votes) >= self.cfg.team_hysteresis:
            mem.last_team = maj
        return mem.last_team

    def step_anchors(
        self,
        frame_idx: int,
        anchors: np.ndarray,
        player_features: np.ndarray,
        raw_team_ids: np.ndarray,
        tracker_ids: List[int],
    ) -> List[int]:
        """Assign bounded 1..max_ids_per_team jersey IDs given bottom-center anchor coords."""
        n_players = len(anchors)
        if n_players == 0:
            return []

        teams_smoothed = [
            self.smooth_team_for_tracker(tid, int(t_pred))
            for t_pred, tid in zip(raw_team_ids.tolist(), tracker_ids)
        ]

        per_team_idx: Dict[int, List[int]] = {0: [], 1: []}
        per_team_feats: Dict[int, List[np.ndarray]] = {0: [], 1: []}
        per_team_pos: Dict[int, List[np.ndarray]] = {0: [], 1: []}
        per_team_tid: Dict[int, List[int]] = {0: [], 1: []}

        for i, (team, feat, pos, tid) in enumerate(
            zip(teams_smoothed, player_features, anchors, tracker_ids)
        ):
            t = 1 if team == 1 else 0
            per_team_idx[t].append(i)
            per_team_feats[t].append(feat)
            per_team_pos[t].append(pos)
            per_team_tid[t].append(tid)

        out_ids: List[Optional[int]] = [None] * n_players

        for team in (0, 1):
            idxs = per_team_idx[team]
            if not idxs:
                for jid in list(self.ids[team].keys()):
                    self._release_if_stale(team, jid, frame_idx)
                continue

            feats = per_team_feats[team]
            poss = per_team_pos[team]
            tids = per_team_tid[team]

            prefilled: Dict[int, int] = {}
            for local_i, tid in enumerate(tids):
                if tid in self.tracker_map:
                    _, jid_old = self.tracker_map[tid]
                    if jid_old in self.ids[team]:
                        prefilled[local_i] = jid_old

            match = self._match_to_existing(team, feats, poss)

            taken: set[int] = set()
            for local_i, jid in prefilled.items():
                if jid not in taken:
                    out_ids[idxs[local_i]] = jid
                    taken.add(jid)

            for local_i, jid in enumerate(match):
                gi = idxs[local_i]
                if out_ids[gi] is not None:
                    continue
                if jid is not None and jid not in taken:
                    out_ids[gi] = jid
                    taken.add(jid)

            # Assign fresh IDs from pool up to max_ids_per_team
            remain_local = [li for li, gi in enumerate(idxs) if out_ids[gi] is None]
            if remain_local:
                new_ids = self._assign_new_ids(team, len(remain_local))
                for li, jid in zip(remain_local, new_ids):
                    out_ids[idxs[li]] = jid

            # Fallback if > max_ids_per_team players are simultaneously detected
            remain_local = [li for li, gi in enumerate(idxs) if out_ids[gi] is None]
            if remain_local:
                existing_ids = sorted(self.ids[team].keys())
                if not existing_ids:
                    for k, li in enumerate(remain_local):
                        out_ids[idxs[li]] = 1 + (k % self.cfg.max_ids_per_team)
                else:
                    for li in remain_local:
                        gi = idxs[li]
                        feat, pos = feats[li], poss[li]
                        best_jid = existing_ids[0]
                        best_cost = float("inf")
                        for jid in existing_ids:
                            proto = self.ids[team][jid]
                            if proto["feat"] is None or proto["pos"] is None:
                                cost = 1.0
                            else:
                                app_cost = 1.0 - _cosine_similarity(feat, proto["feat"])
                                pos_cost = min(
                                    1.0,
                                    float(
                                        np.linalg.norm(
                                            self._norm_pos(pos) - self._norm_pos(proto["pos"])
                                        )
                                    ),
                                )
                                cost = self.cfg.w_app * app_cost + self.cfg.w_pos * pos_cost
                            if cost < best_cost:
                                best_cost = cost
                                best_jid = jid
                        out_ids[gi] = int(best_jid)

            for local_i, gi in enumerate(idxs):
                jid = out_ids[gi]
                assert jid is not None
                self._update_proto(team, jid, feats[local_i], poss[local_i])
                self.tracker_map[tids[local_i]] = (team, jid)
                self.last_seen[team][jid] = frame_idx

            for jid in list(self.ids[team].keys()):
                self._release_if_stale(team, jid, frame_idx)

        return [int(x) for x in out_ids]

    def step(
        self,
        frame_idx: int,
        players: Any,
        player_features: np.ndarray,
        raw_team_ids: np.ndarray,
        tracker_ids: List[int],
    ) -> List[int]:
        """Convenience wrapper accepting a `supervision.Detections` object."""
        import supervision as sv

        if len(players) == 0:
            return []
        anchors = players.get_anchors_coordinates(sv.Position.BOTTOM_CENTER)
        return self.step_anchors(
            frame_idx=frame_idx,
            anchors=anchors,
            player_features=player_features,
            raw_team_ids=raw_team_ids,
            tracker_ids=tracker_ids,
        )


def _iou_matrix(boxes_a: np.ndarray, boxes_b: np.ndarray) -> np.ndarray:
    """Compute pairwise IoU between two (N, 4) and (M, 4) xyxy arrays."""
    if len(boxes_a) == 0 or len(boxes_b) == 0:
        return np.zeros((len(boxes_a), len(boxes_b)), dtype=np.float32)
    xa1 = np.maximum(boxes_a[:, None, 0], boxes_b[None, :, 0])
    ya1 = np.maximum(boxes_a[:, None, 1], boxes_b[None, :, 1])
    xa2 = np.minimum(boxes_a[:, None, 2], boxes_b[None, :, 2])
    ya2 = np.minimum(boxes_a[:, None, 3], boxes_b[None, :, 3])
    inter = np.maximum(0.0, xa2 - xa1) * np.maximum(0.0, ya2 - ya1)
    area_a = np.maximum(0.0, boxes_a[:, 2] - boxes_a[:, 0]) * np.maximum(
        0.0, boxes_a[:, 3] - boxes_a[:, 1]
    )
    area_b = np.maximum(0.0, boxes_b[:, 2] - boxes_b[:, 0]) * np.maximum(
        0.0, boxes_b[:, 3] - boxes_b[:, 1]
    )
    union = area_a[:, None] + area_b[None, :] - inter + 1e-6
    return (inter / union).astype(np.float32)


class FallbackIOUTracker:
    """Version-independent IoU + Hungarian tracker used when `sv.ByteTrack` is unavailable."""

    def __init__(self, lost_track_buffer: int = 120, iou_threshold: float = 0.2) -> None:
        self.lost_track_buffer = max(1, int(lost_track_buffer))
        self.iou_threshold = float(iou_threshold)
        self._next_id = 1
        self._frame = 0
        self._tracks: Dict[int, Dict[str, Any]] = {}

    def update_with_detections(self, detections: Any) -> Any:
        self._frame += 1
        n = len(detections)
        if n == 0:
            self._prune()
            detections.tracker_id = np.array([], dtype=int)
            return detections

        det_boxes = np.asarray(detections.xyxy, dtype=np.float32)
        active_ids = list(self._tracks.keys())
        assigned_ids = np.full((n,), -1, dtype=int)

        if active_ids:
            track_boxes = np.stack([self._tracks[tid]["box"] for tid in active_ids], axis=0)
            ious = _iou_matrix(det_boxes, track_boxes)
            cost = 1.0 - ious
            try:
                from scipy.optimize import linear_sum_assignment

                rows, cols = linear_sum_assignment(cost)
                for r, c in zip(rows, cols):
                    if ious[r, c] >= self.iou_threshold:
                        tid = active_ids[c]
                        assigned_ids[r] = tid
                        self._tracks[tid]["box"] = det_boxes[r]
                        self._tracks[tid]["last_seen"] = self._frame
            except ImportError:
                used_cols: set[int] = set()
                for r in range(n):
                    c = int(np.argmax(ious[r]))
                    if c not in used_cols and ious[r, c] >= self.iou_threshold:
                        tid = active_ids[c]
                        assigned_ids[r] = tid
                        self._tracks[tid]["box"] = det_boxes[r]
                        self._tracks[tid]["last_seen"] = self._frame
                        used_cols.add(c)

        for i in range(n):
            if assigned_ids[i] == -1:
                tid = self._next_id
                self._next_id += 1
                assigned_ids[i] = tid
                self._tracks[tid] = {"box": det_boxes[i], "last_seen": self._frame}

        self._prune()
        detections.tracker_id = assigned_ids
        return detections

    def _prune(self) -> None:
        stale = [
            tid
            for tid, state in self._tracks.items()
            if (self._frame - state["last_seen"]) > self.lost_track_buffer
        ]
        for tid in stale:
            del self._tracks[tid]


def create_player_tracker(
    fps: float = 25.0,
    lost_track_buffer: int = 200,
    minimum_matching_threshold: float = 0.9,
    minimum_consecutive_frames: int = 5,
) -> Any:
    """Create `sv.ByteTrack` when available (supervision < 0.27), else `FallbackIOUTracker`."""
    import supervision as sv

    if hasattr(sv, "ByteTrack"):
        return sv.ByteTrack(
            lost_track_buffer=lost_track_buffer,
            minimum_matching_threshold=minimum_matching_threshold,
            frame_rate=int(round(fps)),
            minimum_consecutive_frames=minimum_consecutive_frames,
        )
    return FallbackIOUTracker(lost_track_buffer=lost_track_buffer)
