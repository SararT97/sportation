"""FastAPI server for the Sportation Match Analyzer (Web & Desktop UI backend)."""

from __future__ import annotations

import mimetypes
import re
import shutil
import threading
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from sportation_ml import answer_match_question_llm

from .club_store import ClubStore
from .config import AppSettings
from .jobs import JobManager

STATIC_DIR = Path(__file__).resolve().parent / "static"


class BrandingUpdate(BaseModel):
    club_name: Optional[str] = None
    short_name: Optional[str] = None
    primary_color: Optional[str] = None
    secondary_color: Optional[str] = None


class TeamPayload(BaseModel):
    id: Optional[str] = None
    name: str
    short_name: Optional[str] = None
    color: str = "#528dff"
    is_primary: bool = False


class PlayerPayload(BaseModel):
    name: str
    number: int = Field(ge=1, le=99)
    position: str = "MID"


class DemoJobRequest(BaseModel):
    title: str = "Sample Match Demo"
    team_0_name: str = "My Club"
    team_1_name: str = "Opponent FC"
    team_0_color: str = "#528dff"
    team_1_color: str = "#ed8996"
    num_frames: int = Field(default=450, ge=60, le=3000)


class PlayerMappingPayload(BaseModel):
    team_id: int
    tracker_id: int
    name: str
    number: Optional[int] = None
    position: Optional[str] = None


class MarkerPayload(BaseModel):
    time_sec: float = Field(ge=0.0)
    label: str
    note: str = ""


class AskPayload(BaseModel):
    question: str
    provider: str = "auto"


class ModelDownloadPayload(BaseModel):
    base_url: Optional[str] = None
    overwrite: bool = False


def _safe_child(base_dir: Path, rel_path: str) -> Path:
    """Resolve a relative path strictly inside `base_dir`, preventing path traversal."""
    resolved_base = base_dir.resolve()
    target = (resolved_base / rel_path).resolve()
    if resolved_base not in target.parents and target != resolved_base:
        raise HTTPException(status_code=403, detail="Forbidden path")
    if not target.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return target


def _stream_video_range(request: Request, video_path: Path) -> Response:
    """Serve an MP4/WebM file with HTTP 206 Partial Content byte-range seeking support."""
    file_size = video_path.stat().st_size
    content_type = mimetypes.guess_type(str(video_path))[0] or "video/mp4"
    range_header = request.headers.get("range")

    base_headers = {
        "Accept-Ranges": "bytes",
        "Cache-Control": "no-store",
    }

    if not range_header:
        return FileResponse(path=video_path, media_type=content_type, headers=base_headers)

    match = re.match(r"^bytes=(\d*)-(\d*)$", range_header.strip())
    if not match or (not match.group(1) and not match.group(2)):
        return Response(status_code=416, headers={"Content-Range": f"bytes */{file_size}"})

    start = int(match.group(1)) if match.group(1) else max(0, file_size - int(match.group(2)))
    end = min(int(match.group(2)), file_size - 1) if match.group(2) else file_size - 1
    if start >= file_size or start > end:
        return Response(status_code=416, headers={"Content-Range": f"bytes */{file_size}"})

    chunk_total = end - start + 1

    def _iter_bytes(path: Path, offset: int, length: int, block_size: int = 1024 * 512):
        with open(path, "rb") as f:
            f.seek(offset)
            remaining = length
            while remaining > 0:
                data = f.read(min(block_size, remaining))
                if not data:
                    break
                remaining -= len(data)
                yield data

    headers = {
        **base_headers,
        "Content-Range": f"bytes {start}-{end}/{file_size}",
        "Content-Length": str(chunk_total),
    }
    return StreamingResponse(
        _iter_bytes(video_path, start, chunk_total),
        status_code=206,
        media_type=content_type,
        headers=headers,
    )


def create_app(settings: Optional[AppSettings] = None) -> FastAPI:
    """Create and configure the Sportation Match Analyzer FastAPI application."""
    cfg = settings or AppSettings.from_env()
    club_store = ClubStore(cfg.club_dir)
    job_manager = JobManager(cfg.jobs_dir, cfg.models_dir)
    model_download_state: Dict[str, Any] = {
        "running": False,
        "role": None,
        "progress_pct": 0.0,
        "message": "Idle",
        "error": None,
    }

    app = FastAPI(
        title="Sportation Match Analyzer",
        version="0.1.0",
        description="Local CV & ML football analytics server and desktop/web dashboard.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.state.settings = cfg
    app.state.club_store = club_store
    app.state.job_manager = job_manager

    # ------------------------------------------------------------------
    # System & Model Status
    # ------------------------------------------------------------------
    @app.get("/api/health")
    def health() -> Dict[str, Any]:
        return {"status": "ok", "version": "0.1.0"}

    @app.get("/api/models/status")
    def models_status() -> Dict[str, Any]:
        try:
            from sportation_cv import ModelPaths, check_models, resolve_device

            paths = ModelPaths.from_env(cfg.models_dir)
            statuses = [
                {
                    "role": s.role,
                    "path": str(s.path),
                    "exists": s.exists,
                    "size_mb": s.size_mb,
                    "required": s.required,
                    "engine_exists": getattr(s, "engine_exists", False),
                }
                for s in check_models(paths)
            ]
            device = resolve_device("auto")
            cv_available = True
        except Exception as exc:
            statuses = []
            device = "cpu"
            cv_available = False
            model_download_state["cv_import_note"] = str(exc)

        return {
            "cv_available": cv_available,
            "device": device,
            "models_dir": str(cfg.models_dir),
            "models": statuses,
            "all_required_ready": any(s["role"] == "player" and s["exists"] for s in statuses),
            "download": dict(model_download_state),
        }

    @app.post("/api/models/download")
    def trigger_model_download(payload: ModelDownloadPayload) -> Dict[str, Any]:
        if model_download_state["running"]:
            return {"status": "already_running", "download": dict(model_download_state)}

        def _dl_worker() -> None:
            from sportation_cv.models import DEFAULT_RELEASE_BASE_URL, download_default_models

            model_download_state.update(
                running=True, role="starting", progress_pct=0.0, message="Starting download...", error=None
            )
            try:
                def _cb(role: str, cur: int, tot: int) -> None:
                    pct = round((cur / tot) * 100.0, 1) if tot > 0 else 0.0
                    model_download_state.update(
                        role=role,
                        progress_pct=pct,
                        message=f"Downloading {role} model ({pct:.1f}%)...",
                    )

                download_default_models(
                    target_dir=cfg.models_dir,
                    base_url=payload.base_url or DEFAULT_RELEASE_BASE_URL,
                    overwrite=payload.overwrite,
                    progress_callback=_cb,
                )
                model_download_state.update(
                    running=False, role=None, progress_pct=100.0, message="Models ready.", error=None
                )
            except Exception as exc:
                model_download_state.update(
                    running=False, role=None, progress_pct=0.0, message=f"Download failed: {exc}", error=str(exc)
                )

        threading.Thread(target=_dl_worker, daemon=True).start()
        return {"status": "started", "download": dict(model_download_state)}

    # ------------------------------------------------------------------
    # Club Personalization: Branding, Logo, Teams & Squad Rosters
    # ------------------------------------------------------------------
    @app.get("/api/club")
    def get_club_profile() -> Dict[str, Any]:
        return club_store.get_profile()

    @app.patch("/api/club")
    def update_club_branding(payload: BrandingUpdate) -> Dict[str, Any]:
        return club_store.update_branding(
            club_name=payload.club_name,
            short_name=payload.short_name,
            primary_color=payload.primary_color,
            secondary_color=payload.secondary_color,
        )

    @app.post("/api/club/logo")
    async def upload_club_logo(file: UploadFile = File(...)) -> Dict[str, Any]:
        data = await file.read()
        try:
            return club_store.save_logo(file.filename or "logo.png", data)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/club/logo")
    def serve_club_logo() -> FileResponse:
        logo_path = club_store.get_logo_path()
        if not logo_path:
            raise HTTPException(status_code=404, detail="No club logo uploaded")
        return FileResponse(path=logo_path, headers={"Cache-Control": "no-store"})

    @app.delete("/api/club/logo")
    def delete_club_logo() -> Dict[str, Any]:
        return club_store.delete_logo()

    @app.post("/api/club/teams")
    def upsert_club_team(payload: TeamPayload) -> Dict[str, Any]:
        try:
            team = club_store.upsert_team(
                name=payload.name,
                color=payload.color,
                short_name=payload.short_name,
                team_id=payload.id,
                is_primary=payload.is_primary,
            )
            return {"team": team, "profile": club_store.get_profile()}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/club/teams/{team_id}")
    def delete_club_team(team_id: str) -> Dict[str, Any]:
        if not club_store.delete_team(team_id):
            raise HTTPException(status_code=404, detail="Team not found")
        return {"deleted": True, "profile": club_store.get_profile()}

    @app.post("/api/club/teams/{team_id}/players")
    def add_roster_player(team_id: str, payload: PlayerPayload) -> Dict[str, Any]:
        try:
            player = club_store.add_player(
                team_id=team_id,
                name=payload.name,
                number=payload.number,
                position=payload.position,
            )
            return {"player": player, "profile": club_store.get_profile()}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/club/teams/{team_id}/players/{player_id}")
    def delete_roster_player(team_id: str, player_id: str) -> Dict[str, Any]:
        if not club_store.delete_player(team_id, player_id):
            raise HTTPException(status_code=404, detail="Player not found")
        return {"deleted": True, "profile": club_store.get_profile()}

    # ------------------------------------------------------------------
    # Match Analysis Jobs (Demo, CSV, Video)
    # ------------------------------------------------------------------
    @app.get("/api/jobs")
    def list_jobs() -> Dict[str, Any]:
        return {"jobs": job_manager.list_jobs()}

    @app.get("/api/jobs/{job_id}")
    def get_job(job_id: str) -> Dict[str, Any]:
        job = job_manager.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        return {"job": job, "summary": job_manager.get_summary(job_id)}

    @app.post("/api/jobs/demo")
    def create_demo_job(payload: DemoJobRequest) -> Dict[str, Any]:
        job = job_manager.start_demo_job(
            title=payload.title,
            team_0_name=payload.team_0_name,
            team_1_name=payload.team_1_name,
            team_0_color=payload.team_0_color,
            team_1_color=payload.team_1_color,
            num_frames=payload.num_frames,
        )
        return {"job": job}

    @app.post("/api/jobs/csv")
    async def create_csv_job(
        file: UploadFile = File(...),
        title: str = Form("CSV Match Analysis"),
        team_0_name: str = Form("My Club"),
        team_1_name: str = Form("Opponent FC"),
        team_0_color: str = Form("#528dff"),
        team_1_color: str = Form("#ed8996"),
        fps: float = Form(25.0),
        stabilize_ids: bool = Form(False),
    ) -> Dict[str, Any]:
        if not (file.filename or "").lower().endswith(".csv"):
            raise HTTPException(status_code=400, detail="Please upload a .csv tracking file.")
        data = await file.read()
        if not data:
            raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")
        job = job_manager.start_csv_job(
            csv_bytes=data,
            filename=file.filename or "tracking.csv",
            title=title,
            team_0_name=team_0_name,
            team_1_name=team_1_name,
            team_0_color=team_0_color,
            team_1_color=team_1_color,
            fps=fps,
            stabilize_ids=stabilize_ids,
        )
        return {"job": job}

    @app.post("/api/jobs/video")
    async def create_video_job(
        file: Optional[UploadFile] = File(None),
        local_video_path: Optional[str] = Form(None),
        title: str = Form("Match Video Analysis"),
        team_0_name: str = Form("My Club"),
        team_1_name: str = Form("Opponent FC"),
        team_0_color: str = Form("#528dff"),
        team_1_color: str = Form("#ed8996"),
        device: str = Form("auto"),
        stride: int = Form(1),
        ball_detection: bool = Form(True),
        homography: bool = Form(True),
        show_radar: bool = Form(True),
        player_model: Optional[str] = Form(None),
        pitch_model: Optional[str] = Form(None),
        ball_model: Optional[str] = Form(None),
    ) -> Dict[str, Any]:
        if file is None and not (local_video_path and local_video_path.strip()):
            raise HTTPException(
                status_code=400, detail="Provide either an uploaded video file or a local video path."
            )

        if local_video_path and local_video_path.strip():
            resolved = Path(local_video_path.strip())
            if not resolved.is_file():
                raise HTTPException(status_code=400, detail=f"Local video file not found: {resolved}")
            src_video = resolved
        else:
            assert file is not None
            ext = Path(file.filename or "match.mp4").suffix.lower() or ".mp4"
            if ext not in {".mp4", ".avi", ".mov", ".mkv", ".webm"}:
                raise HTTPException(status_code=400, detail=f"Unsupported video format: {ext}")
            uploads_dir = cfg.workspace_dir / "uploads"
            uploads_dir.mkdir(parents=True, exist_ok=True)
            src_video = uploads_dir / f"upload_{Path(file.filename or 'match.mp4').stem[:40]}{ext}"
            with open(src_video, "wb") as out:
                shutil.copyfileobj(file.file, out)

        job = job_manager.start_video_job(
            video_path=src_video,
            title=title,
            team_0_name=team_0_name,
            team_1_name=team_1_name,
            team_0_color=team_0_color,
            team_1_color=team_1_color,
            device=device,
            stride=stride,
            ball_detection=ball_detection,
            homography=homography,
            show_radar=show_radar,
            player_model=player_model or None,
            pitch_model=pitch_model or None,
            ball_model=ball_model or None,
        )
        return {"job": job}

    @app.post("/api/jobs/{job_id}/cancel")
    def cancel_job(job_id: str) -> Dict[str, Any]:
        cancelled = job_manager.cancel_job(job_id)
        return {"cancelled": cancelled}

    @app.delete("/api/jobs/{job_id}")
    def delete_job(job_id: str) -> Dict[str, Any]:
        if not job_manager.delete_job(job_id):
            raise HTTPException(status_code=404, detail="Job not found")
        return {"deleted": True}

    @app.put("/api/jobs/{job_id}/player-mapping")
    def map_tracker_to_player(job_id: str, payload: PlayerMappingPayload) -> Dict[str, Any]:
        try:
            job = job_manager.update_player_mapping(
                job_id=job_id,
                team_id=payload.team_id,
                tracker_id=payload.tracker_id,
                name=payload.name,
                number=payload.number,
                position=payload.position,
            )
            return {"job": job, "summary": job_manager.get_summary(job_id)}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Job not found") from exc

    @app.post("/api/jobs/{job_id}/markers")
    def add_video_marker(job_id: str, payload: MarkerPayload) -> Dict[str, Any]:
        try:
            marker = job_manager.add_marker(job_id, payload.time_sec, payload.label, payload.note)
            return {"marker": marker, "job": job_manager.get_job(job_id)}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Job not found") from exc

    @app.delete("/api/jobs/{job_id}/markers/{marker_id}")
    def delete_video_marker(job_id: str, marker_id: str) -> Dict[str, Any]:
        if not job_manager.delete_marker(job_id, marker_id):
            raise HTTPException(status_code=404, detail="Marker not found")
        return {"deleted": True, "job": job_manager.get_job(job_id)}

    @app.post("/api/jobs/{job_id}/ask")
    def ask_tactical_question(job_id: str, payload: AskPayload) -> Dict[str, Any]:
        summary = job_manager.get_summary(job_id)
        if not summary:
            raise HTTPException(status_code=404, detail="Completed match summary not found for this job.")
        answer = answer_match_question_llm(payload.question, summary, provider=payload.provider)
        return {"question": payload.question, "answer": answer}

    # ------------------------------------------------------------------
    # Media, Charts & File Downloads
    # ------------------------------------------------------------------
    @app.get("/api/jobs/{job_id}/video")
    def stream_job_video(job_id: str, request: Request) -> Response:
        video_path = _safe_child(job_manager.get_job_dir(job_id), "annotated_match.mp4")
        return _stream_video_range(request, video_path)

    @app.get("/api/jobs/{job_id}/asset/{rel_path:path}")
    def serve_job_asset(job_id: str, rel_path: str) -> FileResponse:
        target = _safe_child(job_manager.get_job_dir(job_id) / "analytics", rel_path)
        return FileResponse(path=target, headers={"Cache-Control": "no-store"})

    @app.get("/api/jobs/{job_id}/download/{filename}")
    def download_job_file(job_id: str, filename: str) -> FileResponse:
        job_dir = job_manager.get_job_dir(job_id)
        if filename == "match_summary.json":
            target = _safe_child(job_dir / "analytics", "match_summary.json")
        else:
            target = _safe_child(job_dir / "analytics" / "data", filename)
        return FileResponse(path=target, filename=target.name)

    # ------------------------------------------------------------------
    # Static Match Analyzer Web UI
    # ------------------------------------------------------------------
    if STATIC_DIR.is_dir():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    def index() -> Response:
        index_html = STATIC_DIR / "index.html"
        if index_html.is_file():
            return FileResponse(path=index_html, headers={"Cache-Control": "no-store"})
        return JSONResponse({"message": "Sportation API running. Static UI not found."})

    return app


app = create_app()
