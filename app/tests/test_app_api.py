"""Integration tests for Sportation Match Analyzer FastAPI backend."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from sportation_app.config import AppSettings
from sportation_app.server import create_app


def _make_client(tmp_path: Path) -> TestClient:
    settings = AppSettings.from_env(workspace_dir=tmp_path / "workspace")
    app = create_app(settings)
    return TestClient(app)


def test_health_and_club_branding_logo_lifecycle(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    assert client.get("/api/health").status_code == 200
    assert client.get("/").status_code == 200

    # Update club branding
    resp = client.patch(
        "/api/club",
        json={
            "club_name": "Anadolu United FC",
            "short_name": "AUFC",
            "primary_color": "#1d4ed8",
            "secondary_color": "#10b981",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["club_name"] == "Anadolu United FC"
    assert data["short_name"] == "AUFC"
    assert data["has_logo"] is False

    # Upload a minimal valid SVG club logo
    svg_bytes = b'<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"></svg>'
    up = client.post(
        "/api/club/logo",
        files={"file": ("crest.svg", svg_bytes, "image/svg+xml")},
    )
    assert up.status_code == 200
    assert up.json()["has_logo"] is True

    # Serve uploaded logo
    logo_resp = client.get("/api/club/logo")
    assert logo_resp.status_code == 200
    assert b"<svg" in logo_resp.content

    # Delete logo
    del_resp = client.delete("/api/club/logo")
    assert del_resp.status_code == 200
    assert del_resp.json()["has_logo"] is False


def test_club_teams_and_squad_players_crud(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    team_resp = client.post(
        "/api/club/teams",
        json={"name": "U19 Academy", "color": "#22c55e", "short_name": "U19"},
    )
    assert team_resp.status_code == 200
    team_id = team_resp.json()["team"]["id"]

    pl_resp = client.post(
        f"/api/club/teams/{team_id}/players",
        json={"name": "Emre Demir", "number": 10, "position": "MID"},
    )
    assert pl_resp.status_code == 200
    player_id = pl_resp.json()["player"]["id"]

    # Delete player then team
    assert client.delete(f"/api/club/teams/{team_id}/players/{player_id}").status_code == 200
    assert client.delete(f"/api/club/teams/{team_id}").status_code == 200


def test_demo_match_end_to_end_mapping_markers_and_qa(tmp_path: Path) -> None:
    settings = AppSettings.from_env(workspace_dir=tmp_path / "workspace")
    app = create_app(settings)
    client = TestClient(app)

    # Run synchronous demo job directly through JobManager for deterministic fast test
    job = app.state.job_manager.start_demo_job(
        title="Test Friendly",
        team_0_name="Home FC",
        team_1_name="Away FC",
        num_frames=120,
        sync=True,
    )
    assert job["status"] == "completed"
    job_id = job["id"]

    detail = client.get(f"/api/jobs/{job_id}")
    assert detail.status_code == 200
    payload = detail.json()
    assert payload["summary"]["total_frames"] == 120
    assert "heatmap_team_0" in payload["summary"]["charts"]

    # Serve a generated chart PNG
    chart_rel = payload["summary"]["charts"]["heatmap_team_0"]
    chart_resp = client.get(f"/api/jobs/{job_id}/asset/{chart_rel}")
    assert chart_resp.status_code == 200
    assert chart_resp.headers["content-type"].startswith("image/png")

    # Map CV Tracker #1 of Team 0 to a real squad player name
    map_resp = client.put(
        f"/api/jobs/{job_id}/player-mapping",
        json={"team_id": 0, "tracker_id": 1, "name": "Kerem Kaya", "number": 8, "position": "MID"},
    )
    assert map_resp.status_code == 200
    mapped_players = map_resp.json()["summary"]["players"]
    p1 = [p for p in mapped_players if p["team_id"] == 0 and p["player_id"] == 1]
    assert p1 and p1[0]["display_name"] == "Kerem Kaya"

    # Add and delete a video marker
    mk_resp = client.post(
        f"/api/jobs/{job_id}/markers",
        json={"time_sec": 12.5, "label": "High Press", "note": "Good counter-press"},
    )
    assert mk_resp.status_code == 200
    mk_id = mk_resp.json()["marker"]["id"]
    assert client.delete(f"/api/jobs/{job_id}/markers/{mk_id}").status_code == 200

    # Tactical Q&A offline answer
    qa_resp = client.post(
        f"/api/jobs/{job_id}/ask",
        json={"question": "What was the ball possession?", "provider": "local"},
    )
    assert qa_resp.status_code == 200
    assert "Home FC" in qa_resp.json()["answer"]

    # Download summary JSON
    dl_resp = client.get(f"/api/jobs/{job_id}/download/match_summary.json")
    assert dl_resp.status_code == 200

    # Path traversal protection
    bad_resp = client.get(f"/api/jobs/{job_id}/asset/../../job.json")
    assert bad_resp.status_code in (403, 404)

    # Interactive endpoints: replay, timeline, events, heatmap, player profile
    replay_resp = client.get(f"/api/jobs/{job_id}/replay")
    assert replay_resp.status_code == 200
    assert len(replay_resp.json()["frames"]) > 0

    tl_resp = client.get(f"/api/jobs/{job_id}/timeline")
    assert tl_resp.status_code == 200
    assert len(tl_resp.json()["points"]) > 0

    ev_resp = client.get(f"/api/jobs/{job_id}/events?type=pass")
    assert ev_resp.status_code == 200
    assert all(e["type"] == "pass" for e in ev_resp.json()["events"])

    hm_resp = client.get(f"/api/jobs/{job_id}/heatmap?team=0&start=0&end=5")
    assert hm_resp.status_code == 200
    assert hm_resp.json()["samples"] > 0

    prof_resp = client.get(f"/api/jobs/{job_id}/players/0/1")
    assert prof_resp.status_code == 200
    assert prof_resp.json()["player"]["player_id"] == 1

    # Rename job
    ren_resp = client.patch(f"/api/jobs/{job_id}", json={"title": "Renamed Friendly"})
    assert ren_resp.status_code == 200
    assert ren_resp.json()["job"]["title"] == "Renamed Friendly"

    # Re-analyze ML without re-running CV (flip attack direction + rename team)
    re_resp = client.post(
        f"/api/jobs/{job_id}/reanalyze",
        json={"team_0_name": "Updated Home", "team_0_attacks_right": False},
    )
    assert re_resp.status_code == 200
    assert re_resp.json()["summary"]["teams"]["0"]["name"] == "Updated Home"
    assert re_resp.json()["summary"]["attack_directions"]["team_0_attacks_right"] is False

    # Swap teams preserves data & updates possession
    orig_t0_poss = re_resp.json()["summary"]["teams"]["0"]["possession_pct"]
    sw_resp = client.post(f"/api/jobs/{job_id}/swap-teams")
    assert sw_resp.status_code == 200
    new_t1_poss = sw_resp.json()["summary"]["teams"]["1"]["possession_pct"]
    assert abs(orig_t0_poss - new_t1_poss) < 0.2
