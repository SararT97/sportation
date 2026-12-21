"""Team classification (CLIP + HSV + UMAP/KMeans), temporal team smoothing, and jersey features."""

from __future__ import annotations

from collections import defaultdict, deque
from contextlib import nullcontext
from typing import Any, Generator, Iterable, List, Optional, TypeVar

import cv2
import numpy as np

from .config import DEFAULT_CLIP_MODEL

V = TypeVar("V")


def create_batches(sequence: Iterable[V], batch_size: int) -> Generator[List[V], None, None]:
    """Yield fixed-size batches from an iterable."""
    batch_size = max(int(batch_size), 1)
    current_batch: List[V] = []
    for element in sequence:
        current_batch.append(element)
        if len(current_batch) == batch_size:
            yield current_batch
            current_batch = []
    if current_batch:
        yield current_batch


def get_crops(frame: np.ndarray, detections: Any, scale: float = 0.8) -> List[np.ndarray]:
    """Extract centered scaled bounding-box crops from a BGR frame."""
    h_img, w_img = frame.shape[:2]
    crops: List[np.ndarray] = []
    for xyxy in detections.xyxy:
        w = xyxy[2] - xyxy[0]
        h = xyxy[3] - xyxy[1]
        cx = (xyxy[0] + xyxy[2]) * 0.5
        cy = (xyxy[1] + xyxy[3]) * 0.5
        nw, nh = w * scale, h * scale
        x1 = max(0, int(cx - nw * 0.5))
        y1 = max(0, int(cy - nh * 0.5))
        x2 = min(w_img, int(cx + nw * 0.5))
        y2 = min(h_img, int(cy + nh * 0.5))
        if x2 <= x1 or y2 <= y1:
            crops.append(np.zeros((4, 4, 3), dtype=np.uint8))
        else:
            crops.append(frame[y1:y2, x1:x2])
    return crops


def compute_hsv_histogram(crop: np.ndarray, h_bins: int = 16, s_bins: int = 8) -> np.ndarray:
    """Compute a normalized 2D Hue-Saturation histogram for a BGR crop."""
    if crop.size == 0:
        return np.zeros((h_bins * s_bins,), dtype=np.float32)
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], [0, 1], None, [h_bins, s_bins], [0, 180, 0, 256]).astype(
        np.float32
    )
    cv2.normalize(hist, hist)
    return hist.flatten()


def resolve_goalkeepers_team_id(
    players: Any,
    players_team_id: np.ndarray,
    goalkeepers: Any,
) -> np.ndarray:
    """Assign each goalkeeper to the team whose outfield centroid is closer (safe on empty teams)."""
    import supervision as sv

    n_gk = len(goalkeepers)
    if n_gk == 0:
        return np.array([], dtype=int)
    if len(players) == 0 or len(players_team_id) == 0:
        return np.zeros(n_gk, dtype=int)

    gk_xy = goalkeepers.get_anchors_coordinates(sv.Position.BOTTOM_CENTER)
    pl_xy = players.get_anchors_coordinates(sv.Position.BOTTOM_CENTER)

    team_0_pts = pl_xy[players_team_id == 0]
    team_1_pts = pl_xy[players_team_id == 1]

    if len(team_0_pts) == 0 and len(team_1_pts) == 0:
        return np.zeros(n_gk, dtype=int)
    if len(team_0_pts) == 0:
        return np.ones(n_gk, dtype=int)
    if len(team_1_pts) == 0:
        return np.zeros(n_gk, dtype=int)

    c0 = team_0_pts.mean(axis=0)
    c1 = team_1_pts.mean(axis=0)

    assigned = [
        0 if float(np.linalg.norm(xy - c0)) < float(np.linalg.norm(xy - c1)) else 1
        for xy in gk_xy
    ]
    return np.array(assigned, dtype=int)


class TeamTracker:
    """Sliding-window majority vote smoother preventing per-frame team flicker."""

    def __init__(self, window_size: int = 20, confidence_threshold: float = 0.6) -> None:
        self.window_size = window_size
        self.confidence_threshold = confidence_threshold
        self.tracker_votes: dict[int, deque[int]] = defaultdict(
            lambda: deque(maxlen=window_size)
        )
        self.tracker_teams: dict[int, int] = {}
        self.min_votes_for_change = max(3, window_size // 4)

    def update_team_prediction(self, tracker_id: int, team_prediction: int) -> int:
        team_prediction = int(team_prediction)
        self.tracker_votes[tracker_id].append(team_prediction)

        if len(self.tracker_votes[tracker_id]) < self.min_votes_for_change:
            if tracker_id not in self.tracker_teams:
                self.tracker_teams[tracker_id] = team_prediction
            return self.tracker_teams[tracker_id]

        votes = list(self.tracker_votes[tracker_id])
        team_0_count = votes.count(0)
        team_1_count = votes.count(1)
        total = len(votes)

        if team_0_count > team_1_count:
            majority_team = 0
            confidence = team_0_count / total
        else:
            majority_team = 1
            confidence = team_1_count / total

        current_team = self.tracker_teams.get(tracker_id, majority_team)
        if confidence >= self.confidence_threshold and majority_team != current_team:
            self.tracker_teams[tracker_id] = majority_team
            return majority_team
        return current_team

    def get_team(self, tracker_id: int) -> int:
        return self.tracker_teams.get(tracker_id, 0)

    def clear_tracker(self, tracker_id: int) -> None:
        self.tracker_votes.pop(tracker_id, None)
        self.tracker_teams.pop(tracker_id, None)


class TeamClassifier:
    """Unsupervised two-team classifier using CLIP Vision embeddings + HSV + UMAP + KMeans."""

    def __init__(
        self,
        device: str = "cpu",
        batch_size: int = 32,
        clip_model_path: str = DEFAULT_CLIP_MODEL,
    ) -> None:
        import umap
        from sklearn.cluster import KMeans
        from transformers import AutoProcessor, CLIPVisionModel

        self.device = device
        self.batch_size = batch_size
        self.clip_model_path = clip_model_path
        self.features_model = CLIPVisionModel.from_pretrained(clip_model_path).to(device)
        self.features_model.eval()
        self.processor = AutoProcessor.from_pretrained(clip_model_path)
        self.reducer = umap.UMAP(n_components=3, random_state=42)
        self.cluster_model = KMeans(n_clusters=2, n_init="auto", random_state=42)
        self._is_fitted = False

    def extract_features(self, crops: List[np.ndarray]) -> np.ndarray:
        import supervision as sv
        import torch

        pillow_imgs = [sv.cv2_to_pillow(c) for c in crops]
        emb_list: List[np.ndarray] = []
        amp_ctx = (
            torch.amp.autocast("cuda", dtype=torch.float16)
            if str(self.device).startswith("cuda")
            else nullcontext()
        )
        with torch.inference_mode(), amp_ctx:
            for batch in create_batches(pillow_imgs, self.batch_size):
                inputs = self.processor(images=batch, return_tensors="pt").to(self.device)
                outputs = self.features_model(**inputs)
                emb_list.append(outputs.pooler_output.float().cpu().numpy())

        embeddings = np.concatenate(emb_list, axis=0)
        hsv_feats = np.stack([compute_hsv_histogram(c) for c in crops], axis=0)
        return np.concatenate([embeddings, hsv_feats], axis=1)

    def fit(self, crops: List[np.ndarray]) -> None:
        if len(crops) < 4:
            self._is_fitted = False
            return
        data = self.extract_features(crops).astype(np.float32)
        projections = self.reducer.fit_transform(data)
        self.cluster_model.fit(projections)
        self._is_fitted = True

    def predict(self, crops: List[np.ndarray]) -> np.ndarray:
        if not crops:
            return np.array([], dtype=int)
        if not self._is_fitted:
            return np.zeros(len(crops), dtype=int)
        data = self.extract_features(crops).astype(np.float32)
        projections = self.reducer.transform(data)
        return self.cluster_model.predict(projections).astype(int)


class JerseyFeatureExtractor:
    """Batched jersey appearance feature extractor (CLIP + HSV) for stable player re-ID.

    Optionally shares an already-loaded CLIP backbone and processor from `TeamClassifier`
    to avoid loading duplicate CLIP weights into GPU/CPU memory.
    """

    def __init__(
        self,
        device: str = "cpu",
        clip_model: str = DEFAULT_CLIP_MODEL,
        hsv_h_bins: int = 16,
        hsv_s_bins: int = 8,
        batch_size: int = 32,
        shared_clip_model: Optional[Any] = None,
        shared_processor: Optional[Any] = None,
    ) -> None:
        self.device = device
        self.hsv_h_bins = hsv_h_bins
        self.hsv_s_bins = hsv_s_bins
        self.batch_size = batch_size

        if shared_clip_model is not None and shared_processor is not None:
            self.clip = shared_clip_model
            self.processor = shared_processor
        else:
            from transformers import AutoProcessor, CLIPVisionModel

            self.processor = AutoProcessor.from_pretrained(clip_model)
            self.clip = CLIPVisionModel.from_pretrained(clip_model).to(device)
            self.clip.eval()

    @staticmethod
    def crop_jersey_region(img: np.ndarray, xyxy: np.ndarray) -> np.ndarray:
        """Crop the torso/jersey region (12%–62% height) of a player bounding box."""
        h, w = img.shape[:2]
        x1, y1, x2, y2 = [int(max(0, v)) for v in xyxy]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w - 1, x2), min(h - 1, y2)
        bw, bh = x2 - x1 + 1, y2 - y1 + 1
        if bw <= 2 or bh <= 2:
            return img[max(0, y1) : max(0, y1) + 1, max(0, x1) : max(0, x1) + 1]
        top = int(np.clip(y1 + int(0.12 * bh), y1, y2))
        bottom = int(np.clip(y1 + int(0.62 * bh), y1, y2))
        if bottom <= top:
            bottom = min(h, top + 1)
        return img[top:bottom, x1:x2]

    def _clip_embed_batch(self, crops: List[np.ndarray]) -> np.ndarray:
        import supervision as sv
        import torch

        pillow_imgs = [
            sv.cv2_to_pillow(c if c.size > 0 else np.zeros((4, 4, 3), dtype=np.uint8))
            for c in crops
        ]
        emb_batches: List[np.ndarray] = []
        amp_ctx = (
            torch.amp.autocast("cuda", dtype=torch.float16)
            if str(self.device).startswith("cuda")
            else nullcontext()
        )
        with torch.inference_mode(), amp_ctx:
            for batch in create_batches(pillow_imgs, self.batch_size):
                inputs = self.processor(images=batch, return_tensors="pt").to(self.device)
                outputs = self.clip(**inputs)
                if hasattr(outputs, "pooler_output") and outputs.pooler_output is not None:
                    emb = outputs.pooler_output.float().cpu().numpy()
                else:
                    emb = outputs.last_hidden_state.mean(dim=1).float().cpu().numpy()
                norms = np.linalg.norm(emb, axis=1, keepdims=True) + 1e-9
                emb_batches.append((emb / norms).astype(np.float32))
        return np.concatenate(emb_batches, axis=0)

    def extract(self, frame: np.ndarray, detections: Any) -> np.ndarray:
        if len(detections) == 0:
            return np.empty((0, 512 + self.hsv_h_bins * self.hsv_s_bins), dtype=np.float32)

        crops = [self.crop_jersey_region(frame, xyxy) for xyxy in detections.xyxy]
        clip_embs = self._clip_embed_batch(crops)
        hsv_feats = np.stack(
            [compute_hsv_histogram(c, self.hsv_h_bins, self.hsv_s_bins) for c in crops],
            axis=0,
        )
        combined = np.concatenate([clip_embs, hsv_feats], axis=1).astype(np.float32)
        norms = np.linalg.norm(combined, axis=1, keepdims=True) + 1e-9
        return (combined / norms).astype(np.float32)
