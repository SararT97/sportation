"""Background job orchestration for Video (CV -> ML), CSV (ML), and Demo match analyses."""

from __future__ import annotations

import json
import shutil
import subprocess
import threading
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from sportation_ml import (
    MLPipelineOptions,
    analyze_match_csv,
    generate_sample_match_csv,
)


def _transcode_video_for_browser(video_path: Path) -> None:
    """Convert OpenCV mp4v output to browser-native H.264 + faststart when ffmpeg is installed."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not video_path.is_file():
        return
    tmp_out = video_path.with_suffix(".h264.mp4")
    try:
        proc = subprocess.run(
            [
                ffmpeg,
                "-y",
                "-i",
                str(video_path),
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "23",
                "-pix_fmt",
                "yuv420p",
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
    except Exception:
        pass
    finally:
        if tmp_out.exists():
            tmp_out.unlink(missing_ok=True)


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
        self._load_existing_jobs()

    def _job_meta_path(self, job_id: str) -> Path:
        return self.jobs_dir / job_id / "job.json"

    def _load_existing_jobs(self) -> None:
        for meta_file in sorted(self.jobs_dir.glob("*/job.json")):
            try:
                data = json.loads(meta_file.read_text(encoding="utf-8"))
                if isinstance(data, dict) and "id" in data:
                    # Any job left in running/queued state after an unexpected shutdown becomes interrupted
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

    def _update_job(self, job_id: str, **updates: Any) -> Dict[str, Any]:
        with self._lock:
            job = self._jobs[job_id]
            job.update(updates)
            job["updated_at"] = _utc_now_iso()
            self._save_meta(job)
            return dict(job)

    def list_jobs(self) -> List[Dict[str, Any]]:
        with self._lock:
            return sorted(
                (dict(j) for j in self._jobs.values()),
                key=lambda x: x.get("created_at", ""),
                reverse=True,
            )

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            job = self._jobs.get(job_id)
            return dict(job) if job else None

    def get_job_dir(self, job_id: str) -> Path:
        return self.jobs_dir / job_id

    def get_summary(self, job_id: str) -> Optional[Dict[str, Any]]:
        job = self.get_job(job_id)
        if not job:
            return None
        summary_file = self.get_job_dir(job_id) / "analytics" / "match_summary.json"
        if not summary_file.is_file():
            return None
        summary = json.loads(summary_file.read_text(encoding="utf-8"))
        # Overlay custom Tracker ID -> Roster Player names if configured for this match
        mappings = job.get("player_mappings", {})
        if mappings and isinstance(summary.get("players"), list):
            for p in summary["players"]:
                m_key = f"{p['team_id']}:{p['player_id']}"
                if m_key in mappings:
                    p["display_name"] = mappings[m_key].get("name")
                    p["roster_number"] = mappings[m_key].get("number")
                    p["roster_position"] = mappings[m_key].get("position")
        return summary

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
            return dict(job)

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
            return True
        return False

    def delete_job(self, job_id: str) -> bool:
        import shutil

        self.cancel_job(job_id)
        with self._lock:
            if job_id not in self._jobs:
                return False
            del self._jobs[job_id]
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
    ) -> Dict[str, Any]:
        job_id = f"match-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
        job_dir = self.get_job_dir(job_id)
        job_dir.mkdir(parents=True, exist_ok=True)
        now = _utc_now_iso()
        job: Dict[str, Any] = {
            "id": job_id,
            "mode": mode,
            "title": title.strip()[:100] or f"{team_0_name} vs {team_1_name}",
            "team_0_name": team_0_name,
            "team_1_name": team_1_name,
            "team_0_color": team_0_color,
            "team_1_color": team_1_color,
            "status": "queued",
            "stage": "queued",
            "progress_pct": 0.0,
            "message": "Queued for analysis...",
            "has_video": False,
            "has_summary": False,
            "error": None,
            "player_mappings": {},
            "markers": [],
            "created_at": now,
            "updated_at": now,
        }
        with self._lock:
            self._jobs[job_id] = job
            self._save_meta(job)
        return dict(job)

    def start_demo_job(
        self,
        title: str = "Sample Match Demo",
        team_0_name: str = "My Club",
        team_1_name: str = "Opponent FC",
        team_0_color: str = "#528dff",
        team_1_color: str = "#ed8996",
        num_frames: int = 450,
        sync: bool = False,
    ) -> Dict[str, Any]:
        job = self._create_job_record("demo", title, team_0_name, team_1_name, team_0_color, team_1_color)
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
                    self._update_job(job_id, stage=stage, progress_pct=round(pct, 1), message=msg)

                analyze_match_csv(
                    csv_path=csv_path,
                    output_dir=job_dir / "analytics",
                    options=MLPipelineOptions(
                        team_0_name=team_0_name,
                        team_1_name=team_1_name,
                        team_0_color=team_0_color,
                        team_1_color=team_1_color,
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
    ) -> Dict[str, Any]:
        job = self._create_job_record("csv", title, team_0_name, team_1_name, team_0_color, team_1_color)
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
                    self._update_job(job_id, stage=stage, progress_pct=round(pct, 1), message=msg)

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
        ball_detection: bool = True,
        homography: bool = True,
        show_radar: bool = True,
        player_model: Optional[str] = None,
        pitch_model: Optional[str] = None,
        ball_model: Optional[str] = None,
    ) -> Dict[str, Any]:
        job = self._create_job_record("video", title, team_0_name, team_1_name, team_0_color, team_1_color)
        job_id = job["id"]
        cancel_ev = threading.Event()
        self._cancel_events[job_id] = cancel_ev

        def _worker() -> None:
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
                if player_model:
                    models.player_model = Path(player_model)
                if pitch_model:
                    models.pitch_model = Path(pitch_model)
                if ball_model:
                    models.ball_model = Path(ball_model)

                self._update_job(
                    job_id, status="running", stage="cv_loading", progress_pct=2.0,
                    message="Starting Computer Vision pipeline..."
                )

                def _cv_cb(stage: str, cur: int, tot: int, msg: str) -> None:
                    frac = (cur / max(1, tot)) if tot > 0 else 0.0
                    if stage == "fitting_teams":
                        pct = 5.0 + frac * 15.0
                    elif stage == "processing_frames":
                        pct = 20.0 + frac * 60.0
                    else:
                        pct = 80.0
                    self._update_job(job_id, stage=f"cv:{stage}", progress_pct=round(pct, 1), message=msg)

                cv_res = analyze_video(
                    source_video_path=video_path,
                    output_dir=job_dir,
                    model_paths=models,
                    device=device,
                    options=PipelineOptions(
                        ball_detection=ball_detection,
                        homography_transform=homography,
                        show_radar=show_radar,
                        stride=max(1, stride),
                        save_analytics_tracks=True,
                        save_video=True,
                        team_colors=[team_0_color, team_1_color, "#000000", "#FF4500", "#FFD700"],
                    ),
                    output_video_name="annotated_match.mp4",
                    output_csv_name="tracking_data.csv",
                    progress_callback=_cv_cb,
                    cancel_event=cancel_ev,
                )

                if cv_res.output_video and cv_res.output_video.is_file():
                    self._update_job(
                        job_id,
                        stage="encoding_video",
                        progress_pct=81.0,
                        message="Optimizing annotated video for browser playback (H.264)...",
                    )
                    _transcode_video_for_browser(cv_res.output_video)

                self._update_job(
                    job_id,
                    has_video=bool(cv_res.output_video and cv_res.output_video.is_file()),
                    stage="ml_starting",
                    progress_pct=82.0,
                    message="CV complete. Running ML tactical analytics & heatmaps...",
                )

                def _ml_cb(stage: str, cur: int, tot: int, msg: str) -> None:
                    pct = 82.0 + (cur / max(1, tot)) * 17.0
                    self._update_job(job_id, stage=stage, progress_pct=round(pct, 1), message=msg)

                if cv_res.output_csv and cv_res.output_csv.is_file():
                    analyze_match_csv(
                        csv_path=cv_res.output_csv,
                        output_dir=job_dir / "analytics",
                        options=MLPipelineOptions(
                            fps=cv_res.fps,
                            team_0_name=team_0_name,
                            team_1_name=team_1_name,
                            team_0_color=team_0_color,
                            team_1_color=team_1_color,
                        ),
                        progress_callback=_ml_cb,
                    )

                self._update_job(
                    job_id,
                    status="completed",
                    stage="completed",
                    progress_pct=100.0,
                    message="Full CV + ML match analysis complete.",
                    has_summary=True,
                )
            except Exception as exc:
                cancelled = exc.__class__.__name__ == "AnalysisCancelledError"
                self._update_job(
                    job_id,
                    status="cancelled" if cancelled else "failed",
                    stage="cancelled" if cancelled else "failed",
                    error=None if cancelled else str(exc),
                    message="Cancelled by user." if cancelled else f"Failed: {exc}",
                )
            finally:
                self._cancel_events.pop(job_id, None)

        threading.Thread(target=_worker, daemon=True).start()
        return job
