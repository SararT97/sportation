"""FastAPI server for the Sportation Match Analyzer (Web & Desktop UI backend)."""

from __future__ import annotations

import base64
import importlib.util
import mimetypes
import os
import re
import shutil
import signal
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from sportation_ml import answer_match_question_llm

from .catalog import LeagueCatalogStore, color_distance_lab, detect_kit_clash
from .club_intel import ClubIntelService
from .club_store import ClubStore
from .config import AppSettings
from .jobs import JobManager
from .roster_fetcher import RosterFetcher, parse_bulk_roster_text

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
    country_id: Optional[str] = None
    league_id: Optional[str] = None
    season: Optional[str] = None
    matchweek: Optional[str] = None
    team_0_id: Optional[str] = None
    team_1_id: Optional[str] = None
    fixture_id: Optional[str] = None
    stadium_name: Optional[str] = None
    pitch_length_m: Optional[float] = Field(default=None, ge=80.0, le=130.0)
    pitch_width_m: Optional[float] = Field(default=None, ge=45.0, le=95.0)


class SelectClubPayload(BaseModel):
    mode: str = "club"  # "club" or "free"
    league_id: Optional[str] = None
    team_id: Optional[str] = None
    team_name: Optional[str] = None
    apply_theme: bool = True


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


class ModelOptimizePayload(BaseModel):
    fmt: str = "engine"
    fp32: bool = False
    overwrite: bool = False


class RenameJobPayload(BaseModel):
    title: Optional[str] = None
    country_id: Optional[str] = None
    league_id: Optional[str] = None
    season: Optional[str] = None
    matchweek: Optional[str] = None
    clear_league: bool = False


class CustomLeaguePayload(BaseModel):
    country_id: str = "custom"
    country_name: Optional[str] = None
    name: str


class CustomTeamPayload(BaseModel):
    name: str
    short_name: Optional[str] = None
    home_color: str = "#528dff"
    away_color: str = "#F8FAFC"


class StadiumPayload(BaseModel):
    stadium: str = Field(..., min_length=1, max_length=100)
    city: Optional[str] = None
    pitch_length_m: float = Field(default=105.0, ge=80.0, le=130.0)
    pitch_width_m: float = Field(default=68.0, ge=45.0, le=95.0)
    team_id: Optional[str] = None


class ManualRosterPlayerPayload(BaseModel):
    team_name: str
    league_id: Optional[str] = None
    name: str
    number: Optional[int] = Field(default=None, ge=1, le=99)
    position: str = "MID"


class ClubWebImportPayload(BaseModel):
    team_name: Optional[str] = None
    league_id: Optional[str] = None
    replace: bool = False
    refresh: bool = False


class ClubBulkPlayersPayload(BaseModel):
    text: str
    replace: bool = False


class ReanalyzePayload(BaseModel):
    title: Optional[str] = None
    team_0_name: Optional[str] = None
    team_1_name: Optional[str] = None
    team_0_color: Optional[str] = None
    team_1_color: Optional[str] = None
    team_0_attacks_right: Optional[bool] = None
    reset_attack_direction: bool = False
    shot_speed_m_per_s: Optional[float] = None
    pass_distance_cm: Optional[float] = None
    possession_distance_cm: Optional[float] = None


def _probe_video_metadata(video_path: Path, max_preview_width: int = 960) -> Dict[str, Any]:
    """Read video resolution/fps/duration and encode frame 0 as base64 JPEG for color picking."""
    import cv2

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        cap.release()
        raise ValueError(f"Could not open video: {video_path.name}")
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    # Grab a frame ~1.5s into the video (often clearer than frame 0 which can be black fade-in)
    seek_idx = min(max(0, int(fps * 1.5)), max(0, total_frames - 1)) if total_frames > 0 else 0
    if seek_idx > 0:
        cap.set(cv2.CAP_PROP_POS_FRAMES, seek_idx)
    ok, frame = cap.read()
    if not ok or frame is None:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ok, frame = cap.read()
    cap.release()

    frame_b64: Optional[str] = None
    if ok and frame is not None:
        fh, fw = frame.shape[:2]
        if fw > max_preview_width:
            scale = max_preview_width / float(fw)
            frame = cv2.resize(frame, (max_preview_width, max(1, int(fh * scale))), interpolation=cv2.INTER_AREA)
        enc_ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        if enc_ok:
            frame_b64 = "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")

    duration_sec = round(total_frames / max(fps, 1e-6), 1) if total_frames > 0 else 0.0
    return {
        "width": width,
        "height": height,
        "fps": round(fps, 2),
        "total_frames": total_frames,
        "duration_sec": duration_sec,
        "frame_data_url": frame_b64,
    }


def _detect_gpu_info() -> Dict[str, Any]:
    info: Dict[str, Any] = {
        "cuda_available": False,
        "gpu_name": None,
        "vram_gb": None,
        "tensorrt_installed": importlib.util.find_spec("tensorrt") is not None,
        "tensorrt_version": None,
    }
    try:
        import torch

        if torch.cuda.is_available():
            props = torch.cuda.get_device_properties(0)
            info["cuda_available"] = True
            info["gpu_name"] = props.name
            info["vram_gb"] = round(props.total_memory / (1024**3), 1)
    except Exception:
        pass
    if info["tensorrt_installed"]:
        try:
            import tensorrt as trt

            info["tensorrt_version"] = trt.__version__
        except Exception:
            pass
    return info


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
    catalog_store = LeagueCatalogStore(cfg.club_dir, club_store=club_store)
    roster_fetcher = RosterFetcher(cfg.club_dir)
    club_intel = ClubIntelService(cfg.club_dir, catalog_store=catalog_store, roster_fetcher=roster_fetcher)
    job_manager = JobManager(cfg.jobs_dir, cfg.models_dir)
    model_download_state: Dict[str, Any] = {
        "running": False,
        "role": None,
        "progress_pct": 0.0,
        "message": "Idle",
        "error": None,
    }
    model_optimize_state: Dict[str, Any] = {
        "running": False,
        "message": "Idle",
        "error": None,
        "outputs": {},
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
    app.state.catalog_store = catalog_store
    app.state.roster_fetcher = roster_fetcher
    app.state.club_intel = club_intel
    app.state.job_manager = job_manager

    def _resolve_league_meta(
        country_id: Optional[str],
        league_id: Optional[str],
        season: Optional[str],
        matchweek: Optional[str],
        team_0_id: Optional[str] = None,
        team_1_id: Optional[str] = None,
        team_0_name: Optional[str] = None,
        fixture_id: Optional[str] = None,
        stadium_name: Optional[str] = None,
        pitch_length_m: Optional[float] = None,
        pitch_width_m: Optional[float] = None,
    ) -> Dict[str, Any]:
        st_resolved = catalog_store.resolve_stadium_dimensions(
            venue_name=stadium_name,
            home_team_id=team_0_id,
            home_team_name=team_0_name,
        )
        meta: Dict[str, Any] = {
            "country_id": (country_id or "").strip() or None,
            "country_name": None,
            "league_id": (league_id or "").strip() or None,
            "league_name": None,
            "season": (season or "").strip()[:24] or None,
            "matchweek": (matchweek or "").strip()[:32] or None,
            "team_0_id": (team_0_id or "").strip() or None,
            "team_1_id": (team_1_id or "").strip() or None,
            "fixture_id": (fixture_id or "").strip() or None,
            "stadium_name": (stadium_name or "").strip() or st_resolved.get("stadium"),
            "pitch_length_m": round(float(pitch_length_m or st_resolved.get("pitch_length_m") or 105.0), 1),
            "pitch_width_m": round(float(pitch_width_m or st_resolved.get("pitch_width_m") or 68.0), 1),
        }
        if meta["league_id"]:
            lg = catalog_store.find_league(meta["league_id"])
            if lg:
                meta["country_id"] = lg["country_id"]
                meta["country_name"] = lg["country_name"]
                meta["league_name"] = lg["name"]
        return meta

    # ------------------------------------------------------------------
    # Country -> League -> Team Catalog & League Archive
    # ------------------------------------------------------------------
    @app.get("/api/catalog")
    def get_catalog() -> Dict[str, Any]:
        return catalog_store.get_catalog_overview()

    @app.get("/api/catalog/leagues/{league_id}/teams")
    def get_catalog_league_teams(league_id: str) -> Dict[str, Any]:
        lg = catalog_store.find_league(league_id)
        if not lg:
            raise HTTPException(status_code=404, detail="League not found")
        return lg

    @app.post("/api/catalog/leagues")
    def create_custom_league(payload: CustomLeaguePayload) -> Dict[str, Any]:
        try:
            lg = catalog_store.add_custom_league(
                country_id=payload.country_id,
                name=payload.name,
                country_name=payload.country_name,
            )
            return {"league": lg, "catalog": catalog_store.get_catalog_overview()}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/catalog/leagues/{league_id}/teams")
    def create_custom_team(league_id: str, payload: CustomTeamPayload) -> Dict[str, Any]:
        try:
            team = catalog_store.add_custom_team(
                league_id=league_id,
                name=payload.name,
                short_name=payload.short_name,
                home_color=payload.home_color,
                away_color=payload.away_color,
            )
            return {"team": team, "league": catalog_store.find_league(league_id)}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/catalog/kit-clash")
    def check_kit_clash(color_a: str, color_b: str) -> Dict[str, Any]:
        return {
            "clash": detect_kit_clash(color_a, color_b),
            "lab_distance": color_distance_lab(color_a, color_b),
        }

    # ------------------------------------------------------------------
    # Stadiums & Pitch Dimensions Manager (CRUD)
    # ------------------------------------------------------------------
    @app.get("/api/stadiums")
    def list_stadiums() -> Dict[str, Any]:
        return {"stadiums": catalog_store.list_stadiums()}

    @app.post("/api/stadiums")
    def create_stadium(payload: StadiumPayload) -> Dict[str, Any]:
        try:
            st = catalog_store.upsert_stadium(
                stadium=payload.stadium,
                city=payload.city,
                pitch_length_m=payload.pitch_length_m,
                pitch_width_m=payload.pitch_width_m,
                team_id=payload.team_id,
            )
            return {"stadium": st, "stadiums": catalog_store.list_stadiums()}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.patch("/api/stadiums/{stadium_id}")
    def update_stadium(stadium_id: str, payload: StadiumPayload) -> Dict[str, Any]:
        try:
            st = catalog_store.upsert_stadium(
                stadium=payload.stadium,
                city=payload.city,
                pitch_length_m=payload.pitch_length_m,
                pitch_width_m=payload.pitch_width_m,
                team_id=payload.team_id,
                stadium_id=stadium_id,
            )
            return {"stadium": st, "stadiums": catalog_store.list_stadiums()}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/stadiums/{stadium_id}")
    def delete_stadium(stadium_id: str) -> Dict[str, Any]:
        try:
            res = catalog_store.delete_stadium(stadium_id)
            return {**res, "stadiums": catalog_store.list_stadiums()}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/leagues/overview")
    def get_leagues_overview() -> Dict[str, Any]:
        return {"leagues": job_manager.get_leagues_overview()}

    @app.get("/api/leagues/{league_id}/standings")
    def get_league_standings(league_id: str) -> Dict[str, Any]:
        return job_manager.get_league_standings(league_id)

    @app.get("/api/leagues/{league_id}/live-standings")
    def get_live_league_standings(league_id: str, refresh: bool = False) -> Dict[str, Any]:
        return club_intel.get_live_standings(league_id, force_refresh=refresh)

    @app.post("/api/club/select-team")
    def select_active_club(payload: SelectClubPayload) -> Dict[str, Any]:
        if payload.mode == "free":
            return {"profile": club_store.set_free_mode()}
        tm = catalog_store.find_team(
            team_id=payload.team_id,
            team_name=payload.team_name,
            league_id=payload.league_id,
        )
        if not tm:
            raise HTTPException(status_code=404, detail="Selected team not found in catalog.")
        profile = club_store.set_selected_club(tm, apply_theme=payload.apply_theme)
        return {"profile": profile}

    @app.get("/api/hub")
    def get_club_hub(refresh: bool = False) -> Dict[str, Any]:
        profile = club_store.get_profile()
        sc = profile.get("selected_club")
        if profile.get("workspace_mode") != "club" or not sc:
            return {"mode": "free", "selected_club": None}

        lid = sc.get("league_id")
        tname = sc.get("team_name") or ""
        standings = club_intel.get_live_standings(lid, force_refresh=refresh) if lid else {"rows": [], "available": False}
        sched = club_intel.get_team_schedule(tname, lid, force_refresh=refresh) if lid else {"fixtures": [], "available": False}
        roster = roster_fetcher.fetch_team_roster(tname, league_id=lid, force_refresh=refresh) if tname else {"players": []}

        league_jobs = job_manager.list_jobs(league_id=lid) if lid else job_manager.list_jobs()
        fixtures_linked, weekly_trend = ClubIntelService.link_fixtures_with_jobs(
            fixtures=sched.get("fixtures", []),
            jobs=league_jobs,
            focus_team_name=tname,
            get_summary=job_manager.get_summary,
        )

        # Locate club's own row in live standings
        from .roster_fetcher import _team_match_score

        club_row = None
        best_sc = 0.0
        for row in standings.get("rows", []):
            score = _team_match_score(tname, row.get("team_name", ""))
            if score > best_sc and score >= 0.65:
                best_sc = score
                club_row = row

        next_fixture = next((f for f in fixtures_linked if not f.get("completed")), None)
        last_played = next((f for f in reversed(fixtures_linked) if f.get("completed")), None)
        current_week = (
            next_fixture["matchweek_num"]
            if next_fixture
            else (last_played["matchweek_num"] if last_played else None)
        )

        return {
            "mode": "club",
            "selected_club": sc,
            "club_standing": club_row,
            "current_week": current_week,
            "next_fixture": next_fixture,
            "last_played": last_played,
            "standings": standings,
            "fixtures": fixtures_linked,
            "weekly_trend": weekly_trend,
            "roster": roster,
            "analyzed_count": sum(1 for f in fixtures_linked if f.get("analyzed_job_id")),
        }

    # ------------------------------------------------------------------
    # Live Web Squad Rosters (Fetch Once + Cached + Refresh + Manual Add)
    # ------------------------------------------------------------------
    @app.get("/api/rosters/fetch")
    def fetch_live_roster(
        team: str,
        league: Optional[str] = None,
        refresh: bool = False,
    ) -> Dict[str, Any]:
        try:
            return roster_fetcher.fetch_team_roster(
                team_name=team,
                league_id=league or None,
                force_refresh=refresh,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/rosters/manual-player")
    def add_manual_roster_player(payload: ManualRosterPlayerPayload) -> Dict[str, Any]:
        try:
            return roster_fetcher.add_manual_player(
                team_name=payload.team_name,
                name=payload.name,
                number=payload.number,
                position=payload.position,
                league_id=payload.league_id,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # System & Model Status
    # ------------------------------------------------------------------
    @app.get("/api/health")
    def health() -> Dict[str, Any]:
        return {
            "status": "ok",
            "app": "sportation",
            "version": "0.6.0",
            "pid": os.getpid(),
        }

    @app.post("/api/system/shutdown")
    def shutdown_server(request: Request) -> Dict[str, Any]:
        client_host = request.client.host if request.client else ""
        if client_host not in ("127.0.0.1", "::1", "localhost", "testclient", ""):
            raise HTTPException(status_code=403, detail="Shutdown is only allowed from localhost.")

        srv = getattr(app.state, "uvicorn_server", None)

        def _stop_later() -> None:
            time.sleep(0.25)
            if srv is not None:
                srv.should_exit = True
            else:
                os.kill(os.getpid(), signal.SIGINT)

        if client_host != "testclient":
            threading.Thread(target=_stop_later, daemon=True).start()
        return {"status": "shutting_down", "pid": os.getpid()}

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
            "gpu": _detect_gpu_info(),
            "models_dir": str(cfg.models_dir),
            "models": statuses,
            "all_required_ready": any(s["role"] == "player" and s["exists"] for s in statuses),
            "all_engines_ready": bool(statuses) and all(s.get("engine_exists") for s in statuses if s["exists"]),
            "download": dict(model_download_state),
            "optimize": dict(model_optimize_state),
        }

    @app.post("/api/models/optimize")
    def trigger_model_optimize(payload: ModelOptimizePayload) -> Dict[str, Any]:
        if model_optimize_state["running"]:
            return {"status": "already_running", "optimize": dict(model_optimize_state)}

        def _opt_worker() -> None:
            model_optimize_state.update(
                running=True, message="Compiling TensorRT FP16 engines (2-4 min, one-time)...", error=None, outputs={}
            )
            try:
                from sportation_cv import export_all_models

                outs = export_all_models(
                    models_dir=cfg.models_dir,
                    fmt=payload.fmt,
                    half=not payload.fp32,
                    overwrite=payload.overwrite,
                )
                model_optimize_state.update(
                    running=False,
                    message=f"Optimized {len(outs)} model(s) for TensorRT FP16.",
                    error=None,
                    outputs={k: str(v) for k, v in outs.items()},
                )
            except Exception as exc:
                model_optimize_state.update(
                    running=False,
                    message=f"Optimization failed: {exc}",
                    error=str(exc),
                )

        threading.Thread(target=_opt_worker, daemon=True).start()
        return {"status": "started", "optimize": dict(model_optimize_state)}

    @app.post("/api/video/probe")
    def probe_local_video(local_video_path: str = Form(...)) -> Dict[str, Any]:
        resolved = Path(local_video_path.strip())
        if not resolved.is_file():
            raise HTTPException(status_code=400, detail=f"Video file not found: {resolved}")
        try:
            return _probe_video_metadata(resolved)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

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

    @app.post("/api/club/teams/{team_id}/import-web")
    def import_club_team_from_web(team_id: str, payload: ClubWebImportPayload) -> Dict[str, Any]:
        profile = club_store.get_profile()
        team = next((t for t in profile.get("teams", []) if t["id"] == team_id), None)
        if not team:
            raise HTTPException(status_code=404, detail="Team not found")
        query_name = (payload.team_name or team["name"]).strip()
        fetched = roster_fetcher.fetch_team_roster(
            team_name=query_name,
            league_id=payload.league_id,
            force_refresh=payload.refresh,
        )
        players = fetched.get("players", [])
        if not players:
            raise HTTPException(
                status_code=404,
                detail=f"Could not find an online squad for '{query_name}'. You can add players manually or paste a list.",
            )
        added = club_store.bulk_add_players(team_id, players, replace=payload.replace)
        return {
            "imported_count": len(added),
            "source": fetched.get("source"),
            "matched_team": fetched.get("team_name"),
            "profile": club_store.get_profile(),
        }

    @app.post("/api/club/teams/{team_id}/bulk-players")
    def bulk_add_club_players(team_id: str, payload: ClubBulkPlayersPayload) -> Dict[str, Any]:
        parsed = parse_bulk_roster_text(payload.text)
        if not parsed:
            raise HTTPException(status_code=400, detail="No valid player lines found (e.g. '10 Cole Palmer MID').")
        try:
            added = club_store.bulk_add_players(team_id, parsed, replace=payload.replace)
            return {"added_count": len(added), "profile": club_store.get_profile()}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # Match Analysis Jobs (Demo, CSV, Video)
    # ------------------------------------------------------------------
    @app.get("/api/jobs")
    def list_jobs(
        country: Optional[str] = None,
        league: Optional[str] = None,
        season: Optional[str] = None,
        q: Optional[str] = None,
    ) -> Dict[str, Any]:
        return {
            "jobs": job_manager.list_jobs(
                country_id=country,
                league_id=league,
                season=season,
                team_query=q,
            )
        }

    @app.get("/api/jobs/{job_id}")
    def get_job(job_id: str) -> Dict[str, Any]:
        job = job_manager.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        return {"job": job, "summary": job_manager.get_summary(job_id)}

    @app.post("/api/jobs/demo")
    def create_demo_job(payload: DemoJobRequest) -> Dict[str, Any]:
        meta = _resolve_league_meta(
            payload.country_id,
            payload.league_id,
            payload.season,
            payload.matchweek,
            payload.team_0_id,
            payload.team_1_id,
            team_0_name=payload.team_0_name,
            fixture_id=payload.fixture_id,
            stadium_name=payload.stadium_name,
            pitch_length_m=payload.pitch_length_m,
            pitch_width_m=payload.pitch_width_m,
        )
        job = job_manager.start_demo_job(
            title=payload.title,
            team_0_name=payload.team_0_name,
            team_1_name=payload.team_1_name,
            team_0_color=payload.team_0_color,
            team_1_color=payload.team_1_color,
            num_frames=payload.num_frames,
            league_meta=meta,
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
        country_id: Optional[str] = Form(None),
        league_id: Optional[str] = Form(None),
        season: Optional[str] = Form(None),
        matchweek: Optional[str] = Form(None),
        team_0_id: Optional[str] = Form(None),
        team_1_id: Optional[str] = Form(None),
        fixture_id: Optional[str] = Form(None),
        stadium_name: Optional[str] = Form(None),
        pitch_length_m: Optional[float] = Form(None),
        pitch_width_m: Optional[float] = Form(None),
    ) -> Dict[str, Any]:
        if not (file.filename or "").lower().endswith(".csv"):
            raise HTTPException(status_code=400, detail="Please upload a .csv tracking file.")
        data = await file.read()
        if not data:
            raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")
        meta = _resolve_league_meta(
            country_id,
            league_id,
            season,
            matchweek,
            team_0_id,
            team_1_id,
            team_0_name=team_0_name,
            fixture_id=fixture_id,
            stadium_name=stadium_name,
            pitch_length_m=pitch_length_m,
            pitch_width_m=pitch_width_m,
        )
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
            league_meta=meta,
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
        start_sec: float = Form(0.0),
        end_sec: Optional[float] = Form(None),
        match_team_colors: bool = Form(True),
        ball_detection: bool = Form(True),
        homography: bool = Form(True),
        show_radar: bool = Form(True),
        player_model: Optional[str] = Form(None),
        pitch_model: Optional[str] = Form(None),
        ball_model: Optional[str] = Form(None),
        country_id: Optional[str] = Form(None),
        league_id: Optional[str] = Form(None),
        season: Optional[str] = Form(None),
        matchweek: Optional[str] = Form(None),
        team_0_id: Optional[str] = Form(None),
        team_1_id: Optional[str] = Form(None),
        fixture_id: Optional[str] = Form(None),
        stadium_name: Optional[str] = Form(None),
        pitch_length_m: Optional[float] = Form(None),
        pitch_width_m: Optional[float] = Form(None),
    ) -> Dict[str, Any]:
        if file is None and not (local_video_path and local_video_path.strip()):
            raise HTTPException(
                status_code=400, detail="Provide either an uploaded video file or a local video path."
            )

        job_id = job_manager.allocate_job_id()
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
            try:
                job_manager.check_free_disk_mb(min_mb=300)
            except RuntimeError as exc:
                raise HTTPException(status_code=507, detail=str(exc)) from exc
            job_dir = job_manager.get_job_dir(job_id)
            job_dir.mkdir(parents=True, exist_ok=True)
            src_video = job_dir / f"source{ext}"
            with open(src_video, "wb") as out:
                shutil.copyfileobj(file.file, out)

        meta = _resolve_league_meta(
            country_id,
            league_id,
            season,
            matchweek,
            team_0_id,
            team_1_id,
            team_0_name=team_0_name,
            fixture_id=fixture_id,
            stadium_name=stadium_name,
            pitch_length_m=pitch_length_m,
            pitch_width_m=pitch_width_m,
        )
        try:
            job = job_manager.start_video_job(
                video_path=src_video,
                title=title,
                team_0_name=team_0_name,
                team_1_name=team_1_name,
                team_0_color=team_0_color,
                team_1_color=team_1_color,
                device=device,
                stride=stride,
                start_sec=start_sec,
                end_sec=end_sec,
                match_team_colors=match_team_colors,
                ball_detection=ball_detection,
                homography=homography,
                show_radar=show_radar,
                player_model=player_model or None,
                pitch_model=pitch_model or None,
                ball_model=ball_model or None,
                job_id=job_id,
                league_meta=meta,
            )
        except RuntimeError as exc:
            raise HTTPException(status_code=507, detail=str(exc)) from exc
        return {"job": job}

    @app.patch("/api/jobs/{job_id}")
    def rename_job(job_id: str, payload: RenameJobPayload) -> Dict[str, Any]:
        try:
            meta = (
                _resolve_league_meta(payload.country_id, payload.league_id, payload.season, payload.matchweek)
                if payload.league_id
                else {}
            )
            job = job_manager.update_job_metadata(
                job_id=job_id,
                title=payload.title,
                country_id=meta.get("country_id", payload.country_id),
                country_name=meta.get("country_name"),
                league_id=meta.get("league_id", payload.league_id),
                league_name=meta.get("league_name"),
                season=payload.season,
                matchweek=payload.matchweek,
                clear_league=payload.clear_league,
            )
            return {"job": job}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Job not found") from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/jobs/{job_id}/swap-teams")
    def swap_job_teams(job_id: str) -> Dict[str, Any]:
        try:
            job = job_manager.swap_teams(job_id)
            return {"job": job, "summary": job_manager.get_summary(job_id)}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Job not found") from exc
        except (RuntimeError, FileNotFoundError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/jobs/{job_id}/reanalyze")
    def reanalyze_job(job_id: str, payload: ReanalyzePayload) -> Dict[str, Any]:
        try:
            job = job_manager.reanalyze_job(
                job_id=job_id,
                title=payload.title,
                team_0_name=payload.team_0_name,
                team_1_name=payload.team_1_name,
                team_0_color=payload.team_0_color,
                team_1_color=payload.team_1_color,
                team_0_attacks_right=payload.team_0_attacks_right,
                reset_attack_direction=payload.reset_attack_direction,
                shot_speed_m_per_s=payload.shot_speed_m_per_s,
                pass_distance_cm=payload.pass_distance_cm,
                possession_distance_cm=payload.possession_distance_cm,
                sync=True,
            )
            return {"job": job, "summary": job_manager.get_summary(job_id)}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Job not found") from exc
        except (RuntimeError, FileNotFoundError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/jobs/{job_id}/replay")
    def get_job_replay(job_id: str) -> Dict[str, Any]:
        data = job_manager.get_replay(job_id)
        if data is None:
            raise HTTPException(status_code=404, detail="Replay data not available for this job.")
        return data

    @app.get("/api/jobs/{job_id}/timeline")
    def get_job_timeline(job_id: str) -> Dict[str, Any]:
        data = job_manager.get_timeline(job_id)
        if data is None:
            raise HTTPException(status_code=404, detail="Timeline data not available for this job.")
        return data

    @app.get("/api/jobs/{job_id}/events")
    def get_job_events(
        job_id: str,
        type: Optional[str] = None,
        team: Optional[int] = None,
        player: Optional[int] = None,
    ) -> Dict[str, Any]:
        types = [t for t in type.split(",")] if type else None
        events = job_manager.get_events(job_id, types=types, team_id=team, player_id=player)
        if events is None:
            raise HTTPException(status_code=404, detail="Events not available for this job.")
        return {"events": events}

    @app.get("/api/jobs/{job_id}/heatmap")
    def get_job_heatmap(
        job_id: str,
        team: Optional[int] = None,
        player: Optional[int] = None,
        start: Optional[float] = None,
        end: Optional[float] = None,
    ) -> Dict[str, Any]:
        data = job_manager.get_heatmap(job_id, team_id=team, player_id=player, start_sec=start, end_sec=end)
        if data is None:
            raise HTTPException(status_code=404, detail="Tracking data not available for this job.")
        return data

    @app.get("/api/jobs/{job_id}/players/{team_id}/{player_id}")
    def get_job_player_profile(job_id: str, team_id: int, player_id: int) -> Dict[str, Any]:
        data = job_manager.get_player_profile(job_id, team_id=team_id, player_id=player_id)
        if data is None:
            raise HTTPException(status_code=404, detail="Player not found in this match.")
        return data

    @app.get("/api/jobs/{job_id}/players/{team_id}/{player_id}/thumb.jpg")
    def serve_player_thumb(job_id: str, team_id: int, player_id: int) -> FileResponse:
        target = _safe_child(job_manager.get_job_dir(job_id) / "players", f"{int(team_id)}_{int(player_id)}.jpg")
        return FileResponse(path=target, media_type="image/jpeg", headers={"Cache-Control": "no-store"})

    @app.get("/api/jobs/{job_id}/preview.jpg")
    def serve_job_preview(job_id: str) -> FileResponse:
        job_dir = job_manager.get_job_dir(job_id)
        for name in ("preview.jpg", "poster.jpg"):
            cand = job_dir / name
            if cand.is_file():
                return FileResponse(path=cand, media_type="image/jpeg", headers={"Cache-Control": "no-store"})
        raise HTTPException(status_code=404, detail="No preview image yet.")

    @app.get("/api/jobs/{job_id}/poster.jpg")
    def serve_job_poster(job_id: str) -> FileResponse:
        target = _safe_child(job_manager.get_job_dir(job_id), "poster.jpg")
        return FileResponse(path=target, media_type="image/jpeg", headers={"Cache-Control": "no-store"})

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

    @app.get("/report/{job_id}", include_in_schema=False)
    def printable_report(job_id: str) -> Response:
        report_html = STATIC_DIR / "report.html"
        if report_html.is_file():
            return FileResponse(path=report_html, headers={"Cache-Control": "no-store"})
        raise HTTPException(status_code=404, detail="Report template not found.")

    @app.get("/", include_in_schema=False)
    def index() -> Response:
        index_html = STATIC_DIR / "index.html"
        if index_html.is_file():
            return FileResponse(path=index_html, headers={"Cache-Control": "no-store"})
        return JSONResponse({"message": "Sportation API running. Static UI not found."})

    return app


app = create_app()
