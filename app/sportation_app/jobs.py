"""Background job orchestration: single GPU video queue, ETA, live preview, re-analysis & interactive queries."""

from __future__ import annotations

import json
import queue
import shutil
import subprocess
import threading
import time
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from sportation_ml import (
    MLPipelineOptions,
    analyze_match_csv,
    compute_heatmap_grid,
    generate_sample_match_csv,
)


def _transcode_video_for_browser(video_path: Path) -> None:
    """Convert OpenCV mp4v output to browser-native H.264 + faststart (NVENC GPU first, libx264 fallback)."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not video_path.is_file():
        return
    tmp_out = video_path.with_suffix(".h264.mp4")
    encoder_attempts = [
        # Hardware NVIDIA NVENC (~10-15x faster on RTX GPUs, visually identical H.264)
        ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "23", "-pix_fmt", "yuv420p"],
        # Universal CPU fallback
        ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p"],
    ]
    try:
        for enc_flags in encoder_attempts:
            if tmp_out.exists():
                tmp_out.unlink(missing_ok=True)
            proc = subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-i",
                    str(video_path),
                    *enc_flags,
                    "-movflags",
                    "+faststart",
                    "-an",
                    str(tmp_out),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=600,
            )
            if proc.returncode == 0 and tmp_out.is_file() and tmp_out.stat().st_size > 0:
                tmp_out.replace(video_path)
                return
    except Exception:
        pass
    finally:
        if tmp_out.exists():
            tmp_out.unlink(missing_ok=True)


def _extract_poster_jpg(video_path: Path, dest_jpg: Path, max_width: int = 360) -> bool:
    """Save a small JPEG thumbnail from the first readable frame of `video_path`."""
    try:
        import cv2

        cap = cv2.VideoCapture(str(video_path))
        ok, frame = cap.read()
        cap.release()
        if not ok or frame is None:
            return False
        h, w = frame.shape[:2]
        if w > max_width:
            scale = max_width / float(w)
            frame = cv2.resize(frame, (max_width, max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
        dest_jpg.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(dest_jpg), frame, [int(cv2.IMWRITE_JPEG_QUALITY), 82])
        return dest_jpg.is_file()
    except Exception:
        return False


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class JobManager:
    """Manages persistent match analysis jobs under `<workspace>/jobs/<job_id>/`."""

    def __init__(self, jobs_dir: Path, models_dir: Path) -> None:
        self.jobs_dir = Path(jobs_dir)
        self.models_dir = Path(models_dir)
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._cancel_events: Dict[str, threading.Event] = {}
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._last_disk_flush: Dict[str, float] = {}
        self._csv_cache: Dict[str, Tuple[float, pd.DataFrame]] = {}

        # Single GPU video worker queue (prevents concurrent VRAM exhaustion & caches models)
        self._video_queue: "queue.Queue[str]" = queue.Queue()
        self._pending_video_order: List[str] = []
        self._video_configs: Dict[str, Dict[str, Any]] = {}
        self._loaded_models: Dict[str, Any] = {}
        self._worker_started = False

        self._load_existing_jobs()

    def _ensure_video_worker(self) -> None:
        with self._lock:
            if self._worker_started:
                return
            self._worker_started = True
        threading.Thread(target=self._video_worker_loop, daemon=True, name="sportation-gpu-worker").start()

    def _video_worker_loop(self) -> None:
        while True:
            job_id = self._video_queue.get()
            try:
                with self._lock:
                    cfg = self._video_configs.pop(job_id, None)
                    if job_id in self._pending_video_order:
                        self._pending_video_order.remove(job_id)
                if cfg is None:
                    continue
                ev = self._cancel_events.get(job_id)
                if ev is not None and ev.is_set():
                    self._update_job(
                        job_id,
                        status="cancelled",
                        stage="cancelled",
                        message="Cancelled while queued.",
                    )
                    continue
                self._run_video_job(job_id, cfg)
            except Exception:
                pass
            finally:
                self._video_queue.task_done()

    def _job_meta_path(self, job_id: str) -> Path:
        return self.jobs_dir / job_id / "job.json"

    def _load_existing_jobs(self) -> None:
        for meta_file in sorted(self.jobs_dir.glob("*/job.json")):
            try:
                data = json.loads(meta_file.read_text(encoding="utf-8"))
                if isinstance(data, dict) and "id" in data:
                    if data.get("status") in ("queued", "running"):
                        data["status"] = "failed"
                        data["error"] = "Server restarted before job completed."
                        self._save_meta(data)
                    self._jobs[data["id"]] = data
            except (OSError, json.JSONDecodeError):
                continue

    def _save_meta(self, job: Dict[str, Any]) -> None:
        meta_path = self._job_meta_path(job["id"])
        meta_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = meta_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(job, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(meta_path)
        self._last_disk_flush[job["id"]] = time.monotonic()

    def _update_job(self, job_id: str, throttle: bool = False, **updates: Any) -> Dict[str, Any]:
        with self._lock:
            job = self._jobs[job_id]
            prev_status = job.get("status")
            prev_stage = job.get("stage")
            job.update(updates)
            job["updated_at"] = _utc_now_iso()
            now = time.monotonic()
            must_flush = (
                not throttle
                or job.get("status") != prev_status
                or job.get("stage") != prev_stage
                or (now - self._last_disk_flush.get(job_id, 0.0)) >= 1.0
            )
            if must_flush:
                self._save_meta(job)
            return dict(job)

    def _attach_live_fields(self, job: Dict[str, Any]) -> Dict[str, Any]:
        out = dict(job)
        jid = out["id"]
        if out.get("status") == "queued" and jid in self._pending_video_order:
            out["queue_position"] = self._pending_video_order.index(jid) + 1
        else:
            out["queue_position"] = None
        job_dir = self.get_job_dir(jid)
        out["has_poster"] = (job_dir / "poster.jpg").is_file()
        out["has_preview"] = (job_dir / "preview.jpg").is_file()
        return out

    def list_jobs(
        self,
        country_id: Optional[str] = None,
        league_id: Optional[str] = None,
        season: Optional[str] = None,
        team_query: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        with self._lock:
            items = [self._attach_live_fields(j) for j in self._jobs.values()]
        if country_id:
            items = [j for j in items if (j.get("country_id") or "") == country_id]
        if league_id:
            if league_id == "uncategorized":
                items = [j for j in items if not j.get("league_id")]
            else:
                items = [j for j in items if (j.get("league_id") or "") == league_id]
        if season:
            items = [j for j in items if (j.get("season") or "").lower() == season.strip().lower()]
        if team_query:
            q = team_query.strip().lower()
            items = [
                j
                for j in items
                if q in f"{j.get('title', '')} {j.get('team_0_name', '')} {j.get('team_1_name', '')}".lower()
            ]
        return sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            job = self._jobs.get(job_id)
            return self._attach_live_fields(job) if job else None

    def get_job_dir(self, job_id: str) -> Path:
        return self.jobs_dir / job_id

    def allocate_job_id(self) -> str:
        return f"match-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"

    def check_free_disk_mb(self, min_mb: int = 300) -> None:
        try:
            usage = shutil.disk_usage(self.jobs_dir)
            free_mb = usage.free / (1024 * 1024)
            if free_mb < min_mb:
                raise RuntimeError(
                    f"Low disk space ({free_mb:.0f} MB free). At least {min_mb} MB is required."
                )
        except OSError:
            return

    def rename_job(self, job_id: str, title: str) -> Dict[str, Any]:
        return self.update_job_metadata(job_id, title=title)

    def update_job_metadata(
        self,
        job_id: str,
        title: Optional[str] = None,
        country_id: Optional[str] = None,
        country_name: Optional[str] = None,
        league_id: Optional[str] = None,
        league_name: Optional[str] = None,
        season: Optional[str] = None,
        matchweek: Optional[str] = None,
        clear_league: bool = False,
    ) -> Dict[str, Any]:
        with self._lock:
            if job_id not in self._jobs:
                raise KeyError(job_id)
        updates: Dict[str, Any] = {}
        if title is not None:
            clean = title.strip()[:100]
            if not clean:
                raise ValueError("Match title cannot be empty.")
            updates["title"] = clean
        if clear_league:
            updates["country_id"] = None
            updates["country_name"] = None
            updates["league_id"] = None
            updates["league_name"] = None
        else:
            if country_id is not None:
                updates["country_id"] = country_id.strip() or None
            if country_name is not None:
                updates["country_name"] = country_name.strip() or None
            if league_id is not None:
                updates["league_id"] = league_id.strip() or None
            if league_name is not None:
                updates["league_name"] = league_name.strip() or None
        if season is not None:
            updates["season"] = season.strip()[:24] or None
        if matchweek is not None:
            updates["matchweek"] = matchweek.strip()[:32] or None
        return self._update_job(job_id, **updates) if updates else (self.get_job(job_id) or {})

    def get_leagues_overview(self) -> List[Dict[str, Any]]:
        """Group all stored matches by league for the League Archive hub."""
        jobs = self.list_jobs()
        buckets: Dict[str, Dict[str, Any]] = {}
        for j in jobs:
            lid = j.get("league_id") or "uncategorized"
            entry = buckets.get(lid)
            if entry is None:
                entry = {
                    "league_id": lid,
                    "league_name": j.get("league_name") or ("Uncategorized" if lid == "uncategorized" else lid),
                    "country_id": j.get("country_id"),
                    "country_name": j.get("country_name") or ("Other" if lid == "uncategorized" else ""),
                    "total_matches": 0,
                    "completed_matches": 0,
                    "latest_at": j.get("created_at", ""),
                    "seasons": set(),
                }
                buckets[lid] = entry
            entry["total_matches"] += 1
            if j.get("status") == "completed":
                entry["completed_matches"] += 1
            if j.get("created_at", "") > entry["latest_at"]:
                entry["latest_at"] = j.get("created_at", "")
            if j.get("season"):
                entry["seasons"].add(j["season"])

        result = []
        for entry in buckets.values():
            entry["seasons"] = sorted(entry["seasons"], reverse=True)
            result.append(entry)
        result.sort(key=lambda x: (x["league_id"] == "uncategorized", -x["total_matches"], x["league_name"]))
        return result

    def get_league_standings(self, league_id: str) -> Dict[str, Any]:
        """Aggregate team performance averages across all completed matches in `league_id`."""
        matches = self.list_jobs(league_id=league_id)
        team_acc: Dict[str, Dict[str, Any]] = {}

        for j in matches:
            if j.get("status") != "completed":
                continue
            summary = self.get_summary(j["id"])
            if not summary:
                continue
            teams_dict = summary.get("teams", {})
            for idx_str in ("0", "1"):
                tm = teams_dict.get(idx_str)
                if not tm:
                    continue
                t_name = str(tm.get("name") or f"Team {idx_str}").strip()
                t_key = t_name.lower()
                slot = team_acc.get(t_key)
                if slot is None:
                    slot = {
                        "team_key": t_key,
                        "name": t_name,
                        "color": tm.get("color") or "#528dff",
                        "matches": 0,
                        "poss_sum": 0.0,
                        "dist_sum": 0.0,
                        "pass_acc_sum": 0.0,
                        "passes_total": 0,
                        "passes_succ": 0,
                    }
                    team_acc[t_key] = slot
                slot["matches"] += 1
                slot["poss_sum"] += float(tm.get("possession_pct") or 0.0)
                slot["dist_sum"] += float(tm.get("total_running_distance_m") or 0.0)
                slot["pass_acc_sum"] += float(tm.get("pass_accuracy_pct") or 0.0)
                slot["passes_total"] += int(tm.get("total_passes") or 0)
                slot["passes_succ"] += int(tm.get("successful_passes") or 0)

        standings = []
        for s in team_acc.values():
            n = max(1, s["matches"])
            standings.append(
                {
                    "team_key": s["team_key"],
                    "name": s["name"],
                    "color": s["color"],
                    "matches": s["matches"],
                    "avg_possession_pct": round(s["poss_sum"] / n, 1),
                    "avg_running_distance_m": round(s["dist_sum"] / n, 1),
                    "avg_pass_accuracy_pct": round(s["pass_acc_sum"] / n, 1),
                    "total_passes": s["passes_total"],
                    "successful_passes": s["passes_succ"],
                }
            )
        standings.sort(key=lambda r: (-r["matches"], -r["avg_possession_pct"], r["name"]))

        first = matches[0] if matches else {}
        return {
            "league_id": league_id,
            "league_name": first.get("league_name") or ("Uncategorized" if league_id == "uncategorized" else league_id),
            "country_name": first.get("country_name") or "",
            "matches": matches,
            "team_stats": standings,
        }

    def get_summary(self, job_id: str) -> Optional[Dict[str, Any]]:
        job = self.get_job(job_id)
        if not job:
            return None
        summary_file = self.get_job_dir(job_id) / "analytics" / "match_summary.json"
        if not summary_file.is_file():
            return None
        summary = json.loads(summary_file.read_text(encoding="utf-8"))
        mappings = job.get("player_mappings", {})
        thumbs_dir = self.get_job_dir(job_id) / "players"
        if isinstance(summary.get("players"), list):
            for p in summary["players"]:
                m_key = f"{p['team_id']}:{p['player_id']}"
                if m_key in mappings:
                    p["display_name"] = mappings[m_key].get("name")
                    p["roster_number"] = mappings[m_key].get("number")
                    p["roster_position"] = mappings[m_key].get("position")
                p["has_thumb"] = (thumbs_dir / f"{p['team_id']}_{p['player_id']}.jpg").is_file()
        return summary

    def get_replay(self, job_id: str) -> Optional[Dict[str, Any]]:
        p = self.get_job_dir(job_id) / "analytics" / "replay.json"
        if not p.is_file():
            return None
        return json.loads(p.read_text(encoding="utf-8"))

    def get_timeline(self, job_id: str) -> Optional[Dict[str, Any]]:
        p = self.get_job_dir(job_id) / "analytics" / "timeline.json"
        if not p.is_file():
            return None
        return json.loads(p.read_text(encoding="utf-8"))

    def get_events(
        self,
        job_id: str,
        types: Optional[List[str]] = None,
        team_id: Optional[int] = None,
        player_id: Optional[int] = None,
    ) -> Optional[List[Dict[str, Any]]]:
        p = self.get_job_dir(job_id) / "analytics" / "events.json"
        if not p.is_file():
            return None
        data = json.loads(p.read_text(encoding="utf-8"))
        events: List[Dict[str, Any]] = data.get("events", [])
        if types:
            allowed = {t.strip().lower() for t in types if t.strip()}
            events = [e for e in events if str(e.get("type", "")).lower() in allowed]
        if team_id is not None:
            events = [e for e in events if e.get("team_id") == int(team_id)]
        if player_id is not None:
            events = [
                e
                for e in events
                if e.get("player_id") == int(player_id) or e.get("to_player_id") == int(player_id)
            ]
        return events

    def _load_tracking_df(self, job_id: str) -> Optional[pd.DataFrame]:
        csv_path = self.get_job_dir(job_id) / "tracking_data.csv"
        if not csv_path.is_file():
            return None
        mtime = csv_path.stat().st_mtime
        cached = self._csv_cache.get(job_id)
        if cached is not None and cached[0] == mtime:
            return cached[1]
        df = pd.read_csv(csv_path)
        if len(self._csv_cache) >= 3:
            self._csv_cache.pop(next(iter(self._csv_cache)))
        self._csv_cache[job_id] = (mtime, df)
        return df

    def get_heatmap(
        self,
        job_id: str,
        team_id: Optional[int] = None,
        player_id: Optional[int] = None,
        start_sec: Optional[float] = None,
        end_sec: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        df = self._load_tracking_df(job_id)
        if df is None:
            return None
        summary = self.get_summary(job_id)
        fps = float((summary or {}).get("fps") or 25.0)
        pitch = (summary or {}).get("pitch") or {}
        return compute_heatmap_grid(
            df,
            fps=fps,
            team_id=team_id,
            player_id=player_id,
            start_sec=start_sec,
            end_sec=end_sec,
            pitch_length_cm=float(pitch.get("length_m") or 105.0) * 100.0,
            pitch_width_cm=float(pitch.get("width_m") or 68.0) * 100.0,
        )

    def get_player_profile(self, job_id: str, team_id: int, player_id: int) -> Optional[Dict[str, Any]]:
        summary = self.get_summary(job_id)
        if not summary:
            return None
        target = next(
            (
                p
                for p in summary.get("players", [])
                if int(p["team_id"]) == int(team_id) and int(p["player_id"]) == int(player_id)
            ),
            None,
        )
        if target is None:
            return None
        events = self.get_events(job_id, team_id=team_id, player_id=player_id) or []
        heatmap = self.get_heatmap(job_id, team_id=team_id, player_id=player_id)
        return {
            "player": target,
            "team": summary.get("teams", {}).get(str(team_id), {}),
            "events": events,
            "heatmap": heatmap,
        }

    def update_player_mapping(
        self,
        job_id: str,
        team_id: int,
        tracker_id: int,
        name: str,
        number: Optional[int] = None,
        position: Optional[str] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            if job_id not in self._jobs:
                raise KeyError(job_id)
            job = self._jobs[job_id]
            mappings = job.setdefault("player_mappings", {})
            key = f"{int(team_id)}:{int(tracker_id)}"
            if name.strip():
                mappings[key] = {
                    "name": name.strip()[:80],
                    "number": int(number) if number is not None else None,
                    "position": position.strip().upper()[:8] if position else None,
                }
            else:
                mappings.pop(key, None)
            job["updated_at"] = _utc_now_iso()
            self._save_meta(job)
            return self._attach_live_fields(job)

    def add_marker(self, job_id: str, time_sec: float, label: str, note: str = "") -> Dict[str, Any]:
        with self._lock:
            if job_id not in self._jobs:
                raise KeyError(job_id)
            job = self._jobs[job_id]
            markers = job.setdefault("markers", [])
            marker = {
                "id": f"mk-{uuid.uuid4().hex[:8]}",
                "time_sec": max(0.0, round(float(time_sec), 2)),
                "label": label.strip()[:80] or "Tactical Moment",
                "note": note.strip()[:400],
            }
            markers.append(marker)
            markers.sort(key=lambda m: m["time_sec"])
            job["updated_at"] = _utc_now_iso()
            self._save_meta(job)
            return marker

    def delete_marker(self, job_id: str, marker_id: str) -> bool:
        with self._lock:
            if job_id not in self._jobs:
                return False
            job = self._jobs[job_id]
            markers = job.get("markers", [])
            updated = [m for m in markers if m["id"] != marker_id]
            if len(updated) == len(markers):
                return False
            job["markers"] = updated
            job["updated_at"] = _utc_now_iso()
            self._save_meta(job)
            return True

    def cancel_job(self, job_id: str) -> bool:
        ev = self._cancel_events.get(job_id)
        if ev is not None:
            ev.set()
            with self._lock:
                if job_id in self._pending_video_order:
                    self._pending_video_order.remove(job_id)
                    self._video_configs.pop(job_id, None)
                    job = self._jobs.get(job_id)
                    if job and job.get("status") == "queued":
                        job["status"] = "cancelled"
                        job["stage"] = "cancelled"
                        job["message"] = "Cancelled while queued."
                        self._save_meta(job)
            return True
        return False

    def delete_job(self, job_id: str) -> bool:
        self.cancel_job(job_id)
        with self._lock:
            if job_id not in self._jobs:
                return False
            del self._jobs[job_id]
            self._csv_cache.pop(job_id, None)
        job_dir = self.get_job_dir(job_id)
        if job_dir.exists():
            shutil.rmtree(job_dir, ignore_errors=True)
        return True

    def _create_job_record(
        self,
        mode: str,
        title: str,
        team_0_name: str,
        team_1_name: str,
        team_0_color: str,
        team_1_color: str,
        job_id: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        jid = job_id or self.allocate_job_id()
        job_dir = self.get_job_dir(jid)
        job_dir.mkdir(parents=True, exist_ok=True)
        now = _utc_now_iso()
        job: Dict[str, Any] = {
            "id": jid,
            "mode": mode,
            "title": title.strip()[:100] or f"{team_0_name} vs {team_1_name}",
            "team_0_name": team_0_name,
            "team_1_name": team_1_name,
            "team_0_color": team_0_color,
            "team_1_color": team_1_color,
            "team_0_id": None,
            "team_1_id": None,
            "country_id": None,
            "country_name": None,
            "league_id": None,
            "league_name": None,
            "season": None,
            "matchweek": None,
            "fixture_id": None,
            "stadium_name": None,
            "pitch_length_m": 105.0,
            "pitch_width_m": 68.0,
            "status": "queued",
            "stage": "queued",
            "progress_pct": 0.0,
            "message": "Queued for analysis...",
            "processing_fps": None,
            "eta_seconds": None,
            "frames_done": 0,
            "frames_total": 0,
            "fps": 25.0,
            "source_fps": 25.0,
            "stride": 1,
            "team_assignment": None,
            "team_0_attacks_right": None,
            "has_video": False,
            "has_summary": False,
            "error": None,
            "player_mappings": {},
            "markers": [],
            "created_at": now,
            "updated_at": now,
        }
        if extra:
            job.update(extra)
        with self._lock:
            self._jobs[jid] = job
            self._save_meta(job)
        return self._attach_live_fields(job)

    def start_demo_job(
        self,
        title: str = "Sample Match Demo",
        team_0_name: str = "My Club",
        team_1_name: str = "Opponent FC",
        team_0_color: str = "#528dff",
        team_1_color: str = "#ed8996",
        num_frames: int = 450,
        sync: bool = False,
        league_meta: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        job = self._create_job_record(
            "demo", title, team_0_name, team_1_name, team_0_color, team_1_color, extra=league_meta
        )
        job_id = job["id"]

        def _worker() -> None:
            try:
                job_dir = self.get_job_dir(job_id)
                self._update_job(
                    job_id, status="running", stage="generating_demo", progress_pct=15.0,
                    message="Generating synthetic match tracking data..."
                )
                csv_path = job_dir / "tracking_data.csv"
                generate_sample_match_csv(csv_path, num_frames=max(60, min(num_frames, 3000)))

                def _ml_cb(stage: str, cur: int, tot: int, msg: str) -> None:
                    pct = 20.0 + (cur / max(1, tot)) * 78.0
                    self._update_job(job_id, throttle=True, stage=stage, progress_pct=round(pct, 1), message=msg)

                analyze_match_csv(
                    csv_path=csv_path,
                    output_dir=job_dir / "analytics",
                    options=MLPipelineOptions(
                        team_0_name=team_0_name,
                        team_1_name=team_1_name,
                        team_0_color=team_0_color,
                        team_1_color=team_1_color,
                        stadium_name=job.get("stadium_name"),
                        pitch_length_cm=float(job.get("pitch_length_m") or 105.0) * 100.0,
                        pitch_width_cm=float(job.get("pitch_width_m") or 68.0) * 100.0,
                    ),
                    progress_callback=_ml_cb,
                )
                self._update_job(
                    job_id,
                    status="completed",
                    stage="completed",
                    progress_pct=100.0,
                    message="Analysis complete.",
                    has_summary=True,
                )
            except Exception as exc:
                self._update_job(
                    job_id,
                    status="failed",
                    stage="failed",
                    error=f"{exc}\n{traceback.format_exc(limit=3)}",
                    message=f"Failed: {exc}",
                )

        if sync:
            _worker()
            return self.get_job(job_id) or job

        threading.Thread(target=_worker, daemon=True).start()
        return job

    def start_csv_job(
        self,
        csv_bytes: bytes,
        filename: str,
        title: str,
        team_0_name: str,
        team_1_name: str,
        team_0_color: str,
        team_1_color: str,
        fps: float = 25.0,
        stabilize_ids: bool = False,
        sync: bool = False,
        league_meta: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        extra = {"fps": fps, **(league_meta or {})}
        job = self._create_job_record(
            "csv", title, team_0_name, team_1_name, team_0_color, team_1_color, extra=extra
        )
        job_id = job["id"]
        job_dir = self.get_job_dir(job_id)
        csv_path = job_dir / "tracking_data.csv"
        csv_path.write_bytes(csv_bytes)

        def _worker() -> None:
            try:
                self._update_job(
                    job_id, status="running", stage="ml_load", progress_pct=10.0,
                    message=f"Analyzing {filename}..."
                )

                def _ml_cb(stage: str, cur: int, tot: int, msg: str) -> None:
                    pct = 10.0 + (cur / max(1, tot)) * 88.0
                    self._update_job(job_id, throttle=True, stage=stage, progress_pct=round(pct, 1), message=msg)

                analyze_match_csv(
                    csv_path=csv_path,
                    output_dir=job_dir / "analytics",
                    options=MLPipelineOptions(
                        fps=fps,
                        run_id_stabilization=stabilize_ids,
                        team_0_name=team_0_name,
                        team_1_name=team_1_name,
                        team_0_color=team_0_color,
                        team_1_color=team_1_color,
                        stadium_name=job.get("stadium_name"),
                        pitch_length_cm=float(job.get("pitch_length_m") or 105.0) * 100.0,
                        pitch_width_cm=float(job.get("pitch_width_m") or 68.0) * 100.0,
                    ),
                    progress_callback=_ml_cb,
                )
                self._update_job(
                    job_id,
                    status="completed",
                    stage="completed",
                    progress_pct=100.0,
                    message="CSV analytics complete.",
                    has_summary=True,
                )
            except Exception as exc:
                self._update_job(
                    job_id,
                    status="failed",
                    stage="failed",
                    error=str(exc),
                    message=f"Failed: {exc}",
                )

        if sync:
            _worker()
            return self.get_job(job_id) or job

        threading.Thread(target=_worker, daemon=True).start()
        return job

    def start_video_job(
        self,
        video_path: Path,
        title: str,
        team_0_name: str,
        team_1_name: str,
        team_0_color: str,
        team_1_color: str,
        device: str = "auto",
        stride: int = 1,
        start_sec: float = 0.0,
        end_sec: Optional[float] = None,
        match_team_colors: bool = True,
        ball_detection: bool = True,
        homography: bool = True,
        show_radar: bool = True,
        player_model: Optional[str] = None,
        pitch_model: Optional[str] = None,
        ball_model: Optional[str] = None,
        job_id: Optional[str] = None,
        league_meta: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        self.check_free_disk_mb(min_mb=300)
        extra = {
            "stride": max(1, int(stride)),
            "start_sec": float(start_sec),
            "end_sec": end_sec,
            **(league_meta or {}),
        }
        job = self._create_job_record(
            "video",
            title,
            team_0_name,
            team_1_name,
            team_0_color,
            team_1_color,
            job_id=job_id,
            extra=extra,
        )
        jid = job["id"]
        _extract_poster_jpg(video_path, self.get_job_dir(jid) / "poster.jpg")

        cancel_ev = threading.Event()
        self._cancel_events[jid] = cancel_ev
        cfg = {
            "video_path": Path(video_path),
            "team_0_name": team_0_name,
            "team_1_name": team_1_name,
            "team_0_color": team_0_color,
            "team_1_color": team_1_color,
            "device": device,
            "stride": max(1, int(stride)),
            "start_sec": max(0.0, float(start_sec or 0.0)),
            "end_sec": float(end_sec) if end_sec is not None and float(end_sec) > 0 else None,
            "match_team_colors": bool(match_team_colors),
            "ball_detection": bool(ball_detection),
            "homography": bool(homography),
            "show_radar": bool(show_radar),
            "player_model": player_model,
            "pitch_model": pitch_model,
            "ball_model": ball_model,
            "stadium_name": (league_meta or {}).get("stadium_name"),
            "pitch_length_m": float((league_meta or {}).get("pitch_length_m") or 105.0),
            "pitch_width_m": float((league_meta or {}).get("pitch_width_m") or 68.0),
        }
        with self._lock:
            self._video_configs[jid] = cfg
            self._pending_video_order.append(jid)
            q_pos = len(self._pending_video_order)
        if q_pos > 1:
            self._update_job(jid, message=f"Queued on GPU (position #{q_pos})...")

        self._ensure_video_worker()
        self._video_queue.put(jid)
        return self.get_job(jid) or job

    def _run_video_job(self, job_id: str, cfg: Dict[str, Any]) -> None:
        cancel_ev = self._cancel_events.get(job_id)
        try:
            try:
                from sportation_cv import (
                    ModelPaths,
                    PipelineOptions,
                    analyze_video,
                )
            except ModuleNotFoundError as imp_err:
                raise RuntimeError(
                    "Computer Vision engine (sportation-cv) is not installed in this environment. "
                    "Close Sportation, run install.ps1 (Windows) or ./install.sh (macOS/Linux) "
                    "without LightMode to install CV + GPU PyTorch, then restart start_sportation.bat."
                ) from imp_err

            job_dir = self.get_job_dir(job_id)
            models = ModelPaths.from_env(self.models_dir)
            if cfg.get("player_model"):
                models.player_model = Path(cfg["player_model"])
            if cfg.get("pitch_model"):
                models.pitch_model = Path(cfg["pitch_model"])
            if cfg.get("ball_model"):
                models.ball_model = Path(cfg["ball_model"])

            self._update_job(
                job_id,
                status="running",
                stage="cv_loading",
                progress_pct=2.0,
                message="Starting Computer Vision pipeline...",
            )

            proc_start_t: Dict[str, Optional[float]] = {"t0": None}

            def _cv_cb(stage: str, cur: int, tot: int, msg: str) -> None:
                frac = (cur / max(1, tot)) if tot > 0 else 0.0
                extra: Dict[str, Any] = {}
                if stage == "fitting_teams":
                    pct = 5.0 + frac * 15.0
                elif stage == "processing_frames":
                    pct = 20.0 + frac * 60.0
                    if proc_start_t["t0"] is None:
                        proc_start_t["t0"] = time.perf_counter()
                    elapsed_p = max(time.perf_counter() - proc_start_t["t0"], 1e-3)
                    p_fps = cur / elapsed_p
                    rem = max(0, tot - cur)
                    eta = rem / max(p_fps, 0.05) if tot > 0 else None
                    extra = {
                        "processing_fps": round(p_fps, 2),
                        "eta_seconds": round(eta, 1) if eta is not None else None,
                        "frames_done": int(cur),
                        "frames_total": int(tot),
                    }
                else:
                    pct = 80.0
                self._update_job(
                    job_id,
                    throttle=True,
                    stage=f"cv:{stage}",
                    progress_pct=round(pct, 1),
                    message=msg,
                    **extra,
                )

            cv_res = analyze_video(
                source_video_path=cfg["video_path"],
                output_dir=job_dir,
                model_paths=models,
                device=cfg["device"],
                options=PipelineOptions(
                    ball_detection=cfg["ball_detection"],
                    homography_transform=cfg["homography"],
                    show_radar=cfg["show_radar"],
                    stride=cfg["stride"],
                    start_sec=cfg["start_sec"],
                    end_sec=cfg["end_sec"],
                    match_team_colors=cfg["match_team_colors"],
                    thumbnails_dir=str(job_dir / "players"),
                    preview_path=str(job_dir / "preview.jpg"),
                    preview_interval_sec=1.0,
                    pitch_length_m=float(cfg.get("pitch_length_m") or 105.0),
                    pitch_width_m=float(cfg.get("pitch_width_m") or 68.0),
                    save_analytics_tracks=True,
                    save_video=True,
                    team_colors=[
                        cfg["team_0_color"],
                        cfg["team_1_color"],
                        "#000000",
                        "#FF4500",
                        "#FFD700",
                    ],
                ),
                output_video_name="annotated_match.mp4",
                output_csv_name="tracking_data.csv",
                progress_callback=_cv_cb,
                cancel_event=cancel_ev,
                loaded_models=self._loaded_models,
            )

            if cv_res.output_video and cv_res.output_video.is_file():
                self._update_job(
                    job_id,
                    stage="encoding_video",
                    progress_pct=81.0,
                    eta_seconds=None,
                    message="Optimizing annotated video for browser playback (H.264)...",
                )
                _transcode_video_for_browser(cv_res.output_video)

            self._update_job(
                job_id,
                has_video=bool(cv_res.output_video and cv_res.output_video.is_file()),
                fps=round(float(cv_res.fps), 3),
                source_fps=round(float(cv_res.source_fps), 3),
                stride=int(cv_res.stride),
                team_assignment=cv_res.team_assignment,
                stage="ml_starting",
                progress_pct=83.0,
                message="CV complete. Running ML tactical analytics & interactive replay...",
            )

            def _ml_cb(stage: str, cur: int, tot: int, msg: str) -> None:
                pct = 83.0 + (cur / max(1, tot)) * 16.0
                self._update_job(job_id, throttle=True, stage=stage, progress_pct=round(pct, 1), message=msg)

            if cv_res.output_csv and cv_res.output_csv.is_file():
                analyze_match_csv(
                    csv_path=cv_res.output_csv,
                    output_dir=job_dir / "analytics",
                    options=MLPipelineOptions(
                        fps=cv_res.fps,
                        team_0_name=cfg["team_0_name"],
                        team_1_name=cfg["team_1_name"],
                        team_0_color=cfg["team_0_color"],
                        team_1_color=cfg["team_1_color"],
                        stadium_name=cfg.get("stadium_name"),
                        pitch_length_cm=float(cfg.get("pitch_length_m") or 105.0) * 100.0,
                        pitch_width_cm=float(cfg.get("pitch_width_m") or 68.0) * 100.0,
                    ),
                    progress_callback=_ml_cb,
                )

            self._update_job(
                job_id,
                status="completed",
                stage="completed",
                progress_pct=100.0,
                eta_seconds=0.0,
                message="Full CV + ML match analysis complete.",
                has_summary=True,
            )
        except Exception as exc:
            cancelled = exc.__class__.__name__ == "AnalysisCancelledError"
            self._update_job(
                job_id,
                status="cancelled" if cancelled else "failed",
                stage="cancelled" if cancelled else "failed",
                eta_seconds=None,
                error=None if cancelled else str(exc),
                message="Cancelled by user." if cancelled else f"Failed: {exc}",
            )
        finally:
            self._cancel_events.pop(job_id, None)

    def swap_teams(self, job_id: str) -> Dict[str, Any]:
        """Swap Team 0 <-> Team 1 in tracking CSV, thumbnails & player mappings, then re-run ML."""
        job = self.get_job(job_id)
        if not job:
            raise KeyError(job_id)
        if job.get("status") in ("queued", "running"):
            raise RuntimeError("Cannot swap teams while analysis is still running.")

        job_dir = self.get_job_dir(job_id)
        csv_path = job_dir / "tracking_data.csv"
        if not csv_path.is_file():
            raise FileNotFoundError("tracking_data.csv not found for this job.")

        df = pd.read_csv(csv_path)
        swap_map = {0: 1, 1: 0, -2: -3, -3: -2}
        df["team_id"] = df["team_id"].apply(lambda v: swap_map.get(int(v), v) if pd.notna(v) else v)
        df.to_csv(csv_path, index=False)
        self._csv_cache.pop(job_id, None)

        # Swap player thumbnails 0_*.jpg <-> 1_*.jpg
        thumbs_dir = job_dir / "players"
        if thumbs_dir.is_dir():
            tmp_dir = job_dir / "players_swap_tmp"
            if tmp_dir.exists():
                shutil.rmtree(tmp_dir, ignore_errors=True)
            tmp_dir.mkdir(parents=True, exist_ok=True)
            for img in thumbs_dir.glob("*.jpg"):
                stem = img.stem
                if stem.startswith("0_"):
                    shutil.move(str(img), str(tmp_dir / ("1_" + stem[2:] + ".jpg")))
                elif stem.startswith("1_"):
                    shutil.move(str(img), str(tmp_dir / ("0_" + stem[2:] + ".jpg")))
                else:
                    shutil.move(str(img), str(tmp_dir / img.name))
            for img in tmp_dir.glob("*.jpg"):
                shutil.move(str(img), str(thumbs_dir / img.name))
            shutil.rmtree(tmp_dir, ignore_errors=True)

        # Swap player_mappings keys 0:* <-> 1:*
        with self._lock:
            raw_job = self._jobs[job_id]
            old_map = raw_job.get("player_mappings", {})
            new_map: Dict[str, Any] = {}
            for k, v in old_map.items():
                if k.startswith("0:"):
                    new_map["1:" + k[2:]] = v
                elif k.startswith("1:"):
                    new_map["0:" + k[2:]] = v
                else:
                    new_map[k] = v
            raw_job["player_mappings"] = new_map
            if isinstance(raw_job.get("team_assignment"), dict):
                raw_job["team_assignment"]["swapped"] = not bool(raw_job["team_assignment"].get("swapped"))
            self._save_meta(raw_job)

        return self.reanalyze_job(job_id, sync=True)

    def reanalyze_job(
        self,
        job_id: str,
        title: Optional[str] = None,
        team_0_name: Optional[str] = None,
        team_1_name: Optional[str] = None,
        team_0_color: Optional[str] = None,
        team_1_color: Optional[str] = None,
        team_0_attacks_right: Optional[bool] = None,
        reset_attack_direction: bool = False,
        shot_speed_m_per_s: Optional[float] = None,
        pass_distance_cm: Optional[float] = None,
        possession_distance_cm: Optional[float] = None,
        sync: bool = True,
    ) -> Dict[str, Any]:
        """Re-run ML analytics on an existing `tracking_data.csv` without repeating CV."""
        job = self.get_job(job_id)
        if not job:
            raise KeyError(job_id)
        if job.get("status") in ("queued", "running"):
            raise RuntimeError("Job is currently running.")

        job_dir = self.get_job_dir(job_id)
        csv_path = job_dir / "tracking_data.csv"
        if not csv_path.is_file():
            raise FileNotFoundError("tracking_data.csv not found for this job.")

        updates: Dict[str, Any] = {}
        if title and title.strip():
            updates["title"] = title.strip()[:100]
        if team_0_name and team_0_name.strip():
            updates["team_0_name"] = team_0_name.strip()[:60]
        if team_1_name and team_1_name.strip():
            updates["team_1_name"] = team_1_name.strip()[:60]
        if team_0_color:
            updates["team_0_color"] = team_0_color
        if team_1_color:
            updates["team_1_color"] = team_1_color
        if reset_attack_direction:
            updates["team_0_attacks_right"] = None
        elif team_0_attacks_right is not None:
            updates["team_0_attacks_right"] = bool(team_0_attacks_right)

        if updates:
            job = self._update_job(job_id, **updates)

        summary_existing = self.get_summary(job_id)
        fps = float(job.get("fps") or (summary_existing or {}).get("fps") or 25.0)
        atk_override = job.get("team_0_attacks_right")

        def _do_ml() -> None:
            opts = MLPipelineOptions(
                fps=fps,
                team_0_name=job["team_0_name"],
                team_1_name=job["team_1_name"],
                team_0_color=job["team_0_color"],
                team_1_color=job["team_1_color"],
                team_0_attacks_right=atk_override,
                stadium_name=job.get("stadium_name"),
                pitch_length_cm=float(job.get("pitch_length_m") or 105.0) * 100.0,
                pitch_width_cm=float(job.get("pitch_width_m") or 68.0) * 100.0,
            )
            if shot_speed_m_per_s is not None:
                opts.shot_cross_speed_threshold_m_per_s = float(shot_speed_m_per_s)
            if pass_distance_cm is not None:
                opts.pass_distance_threshold_cm = float(pass_distance_cm)
            if possession_distance_cm is not None:
                opts.possession_distance_threshold_cm = float(possession_distance_cm)

            analyze_match_csv(
                csv_path=csv_path,
                output_dir=job_dir / "analytics",
                options=opts,
            )
            self._csv_cache.pop(job_id, None)
            self._update_job(
                job_id,
                status="completed",
                stage="completed",
                progress_pct=100.0,
                has_summary=True,
                message="Analytics updated.",
            )

        if sync:
            _do_ml()
            return self.get_job(job_id) or job

        threading.Thread(target=_do_ml, daemon=True).start()
        return self.get_job(job_id) or job
