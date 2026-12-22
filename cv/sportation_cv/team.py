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


def hex_to_bgr(color: str) -> tuple[int, int, int]:
    """Convert '#RRGGBB' to an OpenCV BGR tuple."""
    h = color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        raise ValueError(f"Invalid hex color: {color}")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (b, g, r)


def bgr_to_hex(bgr: np.ndarray | tuple) -> str:
    b, g, r = [int(np.clip(round(float(v)), 0, 255)) for v in bgr]
    return f"#{r:02X}{g:02X}{b:02X}"


def _bgr_to_lab(bgr: np.ndarray) -> np.ndarray:
    pixel = np.asarray(bgr, dtype=np.uint8).reshape(1, 1, 3)
    return cv2.cvtColor(pixel, cv2.COLOR_BGR2LAB).reshape(3).astype(np.float32)


def dominant_jersey_color(crop: np.ndarray) -> Optional[np.ndarray]:
    """Median BGR color of the torso region of a player crop, ignoring grass pixels."""
    if crop is None or crop.size == 0 or crop.shape[0] < 4 or crop.shape[1] < 4:
        return None
    h, w = crop.shape[:2]
    torso = crop[int(h * 0.12) : max(int(h * 0.55), int(h * 0.12) + 1), int(w * 0.2) : max(int(w * 0.8), int(w * 0.2) + 1)]
    if torso.size == 0:
        return None
    hsv = cv2.cvtColor(torso, cv2.COLOR_BGR2HSV)
    grass = (hsv[..., 0] >= 35) & (hsv[..., 0] <= 85) & (hsv[..., 1] >= 60) & (hsv[..., 2] >= 40)
    pixels = torso[~grass]
    if len(pixels) < 8:
        pixels = torso.reshape(-1, 3)
    return np.median(pixels.reshape(-1, 3), axis=0).astype(np.float32)


def cluster_jersey_colors(crops: List[np.ndarray], labels: np.ndarray) -> List[Optional[np.ndarray]]:
    """Median jersey BGR color for cluster 0 and cluster 1."""
    out: List[Optional[np.ndarray]] = []
    labels = np.asarray(labels).astype(int)
    for cluster in (0, 1):
        colors = [
            c
            for c in (dominant_jersey_color(crop) for crop, lab in zip(crops, labels) if lab == cluster)
            if c is not None
        ]
        out.append(np.median(np.stack(colors), axis=0) if colors else None)
    return out


def match_clusters_to_colors(
    cluster_bgr: List[Optional[np.ndarray]],
    chosen_hex: List[str],
) -> tuple[bool, float]:
    """Decide whether cluster labels must be swapped so cluster 0 matches `chosen_hex[0]`.

    Returns `(swap, confidence)` where confidence is in [0, 1].
    """
    if len(chosen_hex) < 2 or any(c is None for c in cluster_bgr[:2]):
        return False, 0.0
    c0, c1 = (_bgr_to_lab(np.asarray(c)) for c in cluster_bgr[:2])
    t0, t1 = (_bgr_to_lab(np.array(hex_to_bgr(h))) for h in chosen_hex[:2])
    keep = float(np.linalg.norm(c0 - t0) + np.linalg.norm(c1 - t1))
    swap = float(np.linalg.norm(c0 - t1) + np.linalg.norm(c1 - t0))
    total = keep + swap
    confidence = abs(keep - swap) / total if total > 1e-6 else 0.0
    return swap < keep, round(float(confidence), 3)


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

    def is_locked(self, tracker_id: int, min_votes: int = 12, min_ratio: float = 0.85) -> bool:
        """Return True once a tracker_id has strong consensus and no longer needs per-frame CLIP."""
        votes = self.tracker_votes.get(tracker_id)
        if not votes or len(votes) < min_votes:
            return False
        cur = self.tracker_teams.get(tracker_id)
        if cur is None:
            return False
        agree = sum(1 for v in votes if v == cur) / len(votes)
        return agree >= min_ratio

    def clear_tracker(self, tracker_id: int) -> None:
        self.tracker_votes.pop(tracker_id, None)
        self.tracker_teams.pop(tracker_id, None)


_CLIP_MEAN = (0.48145466, 0.4578275, 0.40821073)
_CLIP_STD = (0.26862954, 0.26130258, 0.27577711)


def _fast_clip_pixel_values(
    crops: List[np.ndarray],
    device: str,
    image_size: int = 224,
) -> Any:
    """Vectorized OpenCV resize -> GPU normalized tensor (3-4x faster than per-crop PIL + AutoProcessor)."""
    import torch

    n = len(crops)
    buf = np.empty((n, image_size, image_size, 3), dtype=np.uint8)
    for i, c in enumerate(crops):
        if c is None or c.size == 0:
            buf[i].fill(0)
        else:
            rgb = cv2.cvtColor(c, cv2.COLOR_BGR2RGB)
            buf[i] = cv2.resize(rgb, (image_size, image_size), interpolation=cv2.INTER_LINEAR)

    tensor = torch.from_numpy(buf).to(device, non_blocking=True)
    tensor = tensor.permute(0, 3, 1, 2).float().mul_(1.0 / 255.0)
    mean = torch.tensor(_CLIP_MEAN, device=device, dtype=torch.float32).view(1, 3, 1, 1)
    std = torch.tensor(_CLIP_STD, device=device, dtype=torch.float32).view(1, 3, 1, 1)
    return (tensor - mean) / std


def _l2_normalize_rows(arr: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(arr, axis=1, keepdims=True) + 1e-9
    return (arr / norms).astype(np.float32)


class TeamClassifier:
    """Unsupervised two-team classifier using CLIP Vision + HSV + UMAP/KMeans + fast linear head."""

    def __init__(
        self,
        device: str = "cpu",
        batch_size: int = 32,
        clip_model_path: str = DEFAULT_CLIP_MODEL,
        shared_clip_model: Optional[Any] = None,
        shared_processor: Optional[Any] = None,
    ) -> None:
        import umap
        from sklearn.cluster import KMeans

        self.device = device
        self.batch_size = batch_size
        self.clip_model_path = clip_model_path
        if shared_clip_model is not None and shared_processor is not None:
            self.features_model = shared_clip_model
            self.processor = shared_processor
        else:
            from transformers import AutoProcessor, CLIPVisionModel

            self.features_model = CLIPVisionModel.from_pretrained(clip_model_path).to(device)
            self.features_model.eval()
            self.processor = AutoProcessor.from_pretrained(clip_model_path)
        self._image_size = int(getattr(getattr(self.features_model, "config", None), "image_size", 224) or 224)
        self.reducer = umap.UMAP(n_components=3, random_state=42)
        self.cluster_model = KMeans(n_clusters=2, n_init="auto", random_state=42)
        self._linear_head: Optional[Any] = None
        self._is_fitted = False
        self.swap_labels = False
        self.fit_labels: Optional[np.ndarray] = None

    def extract_clip_embeddings(self, crops: List[np.ndarray]) -> np.ndarray:
        """Extract raw CLIP pooler embeddings `(N, D)` with fast GPU preprocessing & FP16 autocast."""
        import torch

        if not crops:
            return np.empty((0, 512), dtype=np.float32)

        emb_list: List[np.ndarray] = []
        amp_ctx = (
            torch.amp.autocast("cuda", dtype=torch.float16)
            if str(self.device).startswith("cuda")
            else nullcontext()
        )
        with torch.inference_mode(), amp_ctx:
            for batch in create_batches(crops, self.batch_size):
                pixel_values = _fast_clip_pixel_values(batch, self.device, image_size=self._image_size)
                outputs = self.features_model(pixel_values=pixel_values)
                if hasattr(outputs, "pooler_output") and outputs.pooler_output is not None:
                    emb = outputs.pooler_output.float().cpu().numpy()
                else:
                    emb = outputs.last_hidden_state.mean(dim=1).float().cpu().numpy()
                emb_list.append(emb)
        return np.concatenate(emb_list, axis=0).astype(np.float32)

    def extract_unified_features(self, crops: List[np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
        """Single CLIP pass returning `(team_features, reid_l2_features)` to avoid duplicate inference."""
        if not crops:
            return np.empty((0, 640), dtype=np.float32), np.empty((0, 640), dtype=np.float32)
        clip_raw = self.extract_clip_embeddings(crops)
        hsv_feats = np.stack([compute_hsv_histogram(c) for c in crops], axis=0).astype(np.float32)
        team_feats = np.concatenate([clip_raw, hsv_feats], axis=1).astype(np.float32)
        clip_norm = _l2_normalize_rows(clip_raw)
        reid_feats = _l2_normalize_rows(np.concatenate([clip_norm, hsv_feats], axis=1))
        return team_feats, reid_feats

    def extract_features(self, crops: List[np.ndarray]) -> np.ndarray:
        team_feats, _ = self.extract_unified_features(crops)
        return team_feats

    def fit(self, crops: List[np.ndarray]) -> None:
        if len(crops) < 4:
            self._is_fitted = False
            self.fit_labels = None
            self._linear_head = None
            return
        data = self.extract_features(crops).astype(np.float32)
        projections = self.reducer.fit_transform(data)
        self.cluster_model.fit(projections)
        self.fit_labels = np.asarray(self.cluster_model.labels_).astype(int)

        # Fit fast deterministic linear classifier (<0.05ms/frame) on UMAP+KMeans cluster labels
        self._linear_head = None
        if len(np.unique(self.fit_labels)) == 2:
            try:
                from sklearn.linear_model import LogisticRegression

                clf = LogisticRegression(max_iter=300, C=1.0, random_state=42)
                clf.fit(_l2_normalize_rows(data), self.fit_labels)
                self._linear_head = clf
            except Exception:
                self._linear_head = None
        self._is_fitted = True

    def predict_from_features(self, data: np.ndarray) -> np.ndarray:
        """Predict team labels from precomputed `[clip_raw, hsv]` features (skips CPU UMAP.transform)."""
        if len(data) == 0:
            return np.array([], dtype=int)
        if not self._is_fitted:
            return np.zeros(len(data), dtype=int)
        if self._linear_head is not None:
            preds = self._linear_head.predict(_l2_normalize_rows(data)).astype(int)
        else:
            projections = self.reducer.transform(data.astype(np.float32))
            preds = self.cluster_model.predict(projections).astype(int)
        return (1 - preds) if self.swap_labels else preds

    def predict(self, crops: List[np.ndarray]) -> np.ndarray:
        if not crops:
            return np.array([], dtype=int)
        if not self._is_fitted:
            return np.zeros(len(crops), dtype=int)
        data = self.extract_features(crops)
        return self.predict_from_features(data)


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
        import torch

        if not crops:
            return np.empty((0, 512), dtype=np.float32)
        img_size = int(getattr(getattr(self.clip, "config", None), "image_size", 224) or 224)
        emb_batches: List[np.ndarray] = []
        amp_ctx = (
            torch.amp.autocast("cuda", dtype=torch.float16)
            if str(self.device).startswith("cuda")
            else nullcontext()
        )
        with torch.inference_mode(), amp_ctx:
            for batch in create_batches(crops, self.batch_size):
                pixel_values = _fast_clip_pixel_values(batch, self.device, image_size=img_size)
                outputs = self.clip(pixel_values=pixel_values)
                if hasattr(outputs, "pooler_output") and outputs.pooler_output is not None:
                    emb = outputs.pooler_output.float().cpu().numpy()
                else:
                    emb = outputs.last_hidden_state.mean(dim=1).float().cpu().numpy()
                emb_batches.append(_l2_normalize_rows(emb))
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
