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


def test_league_catalog_kit_clash_and_league_archive_standings(tmp_path: Path) -> None:
    settings = AppSettings.from_env(workspace_dir=tmp_path / "workspace")
    app = create_app(settings)
    client = TestClient(app)

    # 1) Built-in catalog returns England -> Premier League with Liverpool & Manchester City
    cat = client.get("/api/catalog")
    assert cat.status_code == 200
    countries = {c["id"]: c for c in cat.json()["countries"]}
    assert "eng" in countries and "tur" in countries

    pl = client.get("/api/catalog/leagues/eng-pl/teams")
    assert pl.status_code == 200
    teams_by_id = {t["id"]: t for t in pl.json()["teams"]}
    assert "eng-pl-liv" in teams_by_id and "eng-pl-mci" in teams_by_id
    assert teams_by_id["eng-pl-liv"]["name"] == "Liverpool"
    assert teams_by_id["eng-pl-mci"]["name"] == "Manchester City"

    # 2) Kit clash detection (Liverpool red vs Arsenal red => clash; Liverpool red vs Man City sky blue => no clash)
    clash_yes = client.get("/api/catalog/kit-clash?color_a=%23C8102E&color_b=%23EF0107")
    assert clash_yes.status_code == 200
    assert clash_yes.json()["clash"] is True

    clash_no = client.get("/api/catalog/kit-clash?color_a=%23C8102E&color_b=%236CABDD")
    assert clash_no.status_code == 200
    assert clash_no.json()["clash"] is False

    # 3) Add custom league & custom team
    cl = client.post("/api/catalog/leagues", json={"country_id": "tur", "name": "U19 Elit Lig"})
    assert cl.status_code == 200
    custom_lid = cl.json()["league"]["id"]
    ct = client.post(
        f"/api/catalog/leagues/{custom_lid}/teams",
        json={"name": "Anadolu U19", "short_name": "ANU", "home_color": "#2563EB", "away_color": "#F8FAFC"},
    )
    assert ct.status_code == 200
    assert ct.json()["team"]["short_name"] == "ANU"

    # 4) Create league-tagged matches + uncategorized match, filter, reassign & check aggregated standings
    j1 = app.state.job_manager.start_demo_job(
        title="Liverpool vs Manchester City — Week 12",
        team_0_name="Liverpool",
        team_1_name="Manchester City",
        team_0_color="#C8102E",
        team_1_color="#6CABDD",
        num_frames=90,
        sync=True,
        league_meta={
            "country_id": "eng",
            "country_name": "England",
            "league_id": "eng-pl",
            "league_name": "Premier League",
            "season": "2025/26",
            "matchweek": "Week 12",
            "team_0_id": "eng-pl-liv",
            "team_1_id": "eng-pl-mci",
        },
    )
    j2 = app.state.job_manager.start_demo_job(
        title="Legacy Match Without League",
        team_0_name="Liverpool",
        team_1_name="Arsenal",
        num_frames=90,
        sync=True,
    )

    assert len(client.get("/api/jobs?league=eng-pl").json()["jobs"]) == 1
    assert len(client.get("/api/jobs?league=uncategorized").json()["jobs"]) == 1

    # Assign legacy match j2 into Premier League via PATCH
    patch_r = client.patch(
        f"/api/jobs/{j2['id']}",
        json={"country_id": "eng", "league_id": "eng-pl", "season": "2025/26", "matchweek": "Week 13"},
    )
    assert patch_r.status_code == 200
    assert patch_r.json()["job"]["league_name"] == "Premier League"
    assert len(client.get("/api/jobs?league=eng-pl").json()["jobs"]) == 2

    # League overview & standings aggregate Liverpool across both fixtures
    ov = client.get("/api/leagues/overview").json()["leagues"]
    assert ov and ov[0]["league_id"] == "eng-pl" and ov[0]["total_matches"] == 2

    st = client.get("/api/leagues/eng-pl/standings").json()
    assert len(st["matches"]) == 2
    liv_row = next(r for r in st["team_stats"] if r["name"] == "Liverpool")
    assert liv_row["matches"] == 2
    assert liv_row["avg_running_distance_m"] > 0


def test_live_roster_fetch_cache_refresh_manual_and_bulk_import(tmp_path: Path) -> None:
    from sportation_app.roster_fetcher import (
        parse_bulk_roster_text,
        parse_wikipedia_squad_wikitext,
    )

    settings = AppSettings.from_env(workspace_dir=tmp_path / "workspace")
    app = create_app(settings)
    client = TestClient(app)

    calls = {"count": 0}

    def fake_http(url: str):
        calls["count"] += 1
        if "/eng.1/teams" in url and not url.endswith("/roster"):
            return {
                "sports": [
                    {
                        "leagues": [
                            {
                                "teams": [
                                    {"team": {"id": "363", "displayName": "Chelsea", "shortDisplayName": "Chelsea"}}
                                ]
                            }
                        ]
                    }
                ]
            }
        if "/eng.1/teams/363/roster" in url:
            return {
                "athletes": [
                    {"fullName": "Cole Palmer", "jersey": "20", "position": {"abbreviation": "M"}},
                    {"fullName": "Enzo Fernández", "jersey": "8", "position": {"abbreviation": "M"}},
                    {"fullName": "Robert Sánchez", "jersey": "1", "position": {"abbreviation": "G"}},
                ]
            }
        return {}

    app.state.roster_fetcher.http_get_json = fake_http

    # 1) First fetch hits ESPN (cached=False)
    r1 = client.get("/api/rosters/fetch?team=Chelsea&league=eng-pl")
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["cached"] is False
    assert d1["source"] == "espn"
    assert len(d1["players"]) == 3
    assert d1["players"][0]["name"] == "Robert Sánchez" and d1["players"][0]["position"] == "GK"
    calls_after_first = calls["count"]

    # 2) Second fetch returns from local cache with ZERO extra HTTP calls
    r2 = client.get("/api/rosters/fetch?team=Chelsea&league=eng-pl")
    assert r2.status_code == 200
    assert r2.json()["cached"] is True
    assert calls["count"] == calls_after_first

    # 3) Add manual player (e.g. brand-new signing not yet on ESPN) -> survives explicit refresh!
    mp = client.post(
        "/api/rosters/manual-player",
        json={"team_name": "Chelsea", "league_id": "eng-pl", "name": "New Wonderkid", "number": 99, "position": "FWD"},
    )
    assert mp.status_code == 200
    assert any(p["name"] == "New Wonderkid" for p in mp.json()["players"])

    r3 = client.get("/api/rosters/fetch?team=Chelsea&league=eng-pl&refresh=true")
    assert r3.status_code == 200
    assert r3.json()["cached"] is False
    assert calls["count"] > calls_after_first
    assert any(p["name"] == "New Wonderkid" for p in r3.json()["players"])

    # 4) Club Studio web import & bulk paste
    t_resp = client.post("/api/club/teams", json={"name": "Chelsea", "color": "#034694"})
    tid = t_resp.json()["team"]["id"]

    imp = client.post(f"/api/club/teams/{tid}/import-web", json={"league_id": "eng-pl", "replace": True})
    assert imp.status_code == 200
    assert imp.json()["imported_count"] == 4

    bulk = client.post(
        f"/api/club/teams/{tid}/bulk-players",
        json={"text": "11 Noni Madueke FWD\n25, Moises Caicedo, MID"},
    )
    assert bulk.status_code == 200
    assert bulk.json()["added_count"] == 2

    # 5) Wikipedia & bulk parser sanity checks
    wiki_wt = "{{fs player|no=10|pos=MF|name=[[Arda Güler]]}}{{fs player|no=1|pos=GK|name=[[Altay Bayındır|Altay]]}}"
    w_parsed = parse_wikipedia_squad_wikitext(wiki_wt)
    assert len(w_parsed) == 2 and w_parsed[0]["position"] == "GK" and w_parsed[1]["number"] == 10
    assert len(parse_bulk_roster_text("7 Bukayo Saka FWD\n41 Declan Rice MID")) == 2


def test_stadium_dimensions_club_onboarding_and_hub_linking(tmp_path: Path) -> None:
    settings = AppSettings.from_env(workspace_dir=tmp_path / "workspace")
    app = create_app(settings)
    client = TestClient(app)

    # 1) Catalog teams expose curated stadium names & verified pitch dimensions
    pl_teams = client.get("/api/catalog/leagues/eng-pl/teams").json()["teams"]
    anfield = next(t for t in pl_teams if t["name"] == "Liverpool")
    stamford = next(t for t in pl_teams if t["name"] == "Chelsea")
    craven = next(t for t in pl_teams if t["name"] == "Fulham")
    assert anfield["stadium"] == "Anfield" and anfield["pitch_length_m"] == 101.0 and anfield["pitch_width_m"] == 68.0
    assert stamford["stadium"] == "Stamford Bridge" and stamford["pitch_length_m"] == 103.0 and stamford["pitch_width_m"] == 67.0
    assert craven["stadium"] == "Craven Cottage" and craven["pitch_length_m"] == 100.0 and craven["pitch_width_m"] == 65.0

    # 2) Initial profile has onboarding_completed=False
    prof0 = client.get("/api/club").json()
    assert prof0["onboarding_completed"] is False

    # 3) Select Chelsea in Club Mode with theme applied
    sel_r = client.post(
        "/api/club/select-team",
        json={"mode": "club", "league_id": "eng-pl", "team_id": stamford["id"], "apply_theme": True},
    )
    assert sel_r.status_code == 200
    prof1 = sel_r.json()["profile"]
    assert prof1["onboarding_completed"] is True
    assert prof1["workspace_mode"] == "club"
    assert prof1["club_name"] == "Chelsea"
    assert prof1["selected_club"]["stadium"] == "Stamford Bridge"
    assert prof1["selected_club"]["pitch_length_m"] == 103.0

    # 4) Mock ESPN endpoints for Club Hub (standings + played/upcoming schedule + roster)
    def fake_espn(url: str):
        if "/eng.1/standings" in url:
            return {
                "children": [
                    {
                        "standings": {
                            "entries": [
                                {
                                    "team": {"id": "363", "displayName": "Chelsea", "abbreviation": "CHE"},
                                    "stats": [
                                        {"name": "rank", "value": 2},
                                        {"name": "gamesPlayed", "value": 15},
                                        {"name": "wins", "value": 10},
                                        {"name": "ties", "value": 3},
                                        {"name": "losses", "value": 2},
                                        {"name": "pointsFor", "value": 32},
                                        {"name": "pointsAgainst", "value": 14},
                                        {"name": "pointDifferential", "displayValue": "+18"},
                                        {"name": "points", "value": 33},
                                    ],
                                }
                            ]
                        }
                    }
                ]
            }
        if "/eng.1/teams" in url and "/schedule" not in url and "/roster" not in url:
            return {"sports": [{"leagues": [{"teams": [{"team": {"id": "363", "displayName": "Chelsea"}}]}]}]}
        if "/eng.1/teams/363/schedule?fixture=true" in url:
            return {
                "events": [
                    {
                        "id": "9002",
                        "date": "2026-01-18T15:00Z",
                        "competitions": [
                            {
                                "venue": {"fullName": "Anfield"},
                                "status": {"type": {"completed": False, "description": "Scheduled"}},
                                "competitors": [
                                    {"homeAway": "home", "team": {"displayName": "Liverpool", "abbreviation": "LIV"}},
                                    {"homeAway": "away", "team": {"displayName": "Chelsea", "abbreviation": "CHE"}},
                                ],
                            }
                        ],
                    }
                ]
            }
        if "/eng.1/teams/363/schedule" in url:
            return {
                "events": [
                    {
                        "id": "9001",
                        "date": "2026-01-10T15:00Z",
                        "competitions": [
                            {
                                "venue": {"fullName": "Stamford Bridge"},
                                "status": {"type": {"completed": True, "description": "Full Time"}},
                                "competitors": [
                                    {"homeAway": "home", "score": "2", "team": {"displayName": "Chelsea", "abbreviation": "CHE"}},
                                    {"homeAway": "away", "score": "1", "team": {"displayName": "Arsenal", "abbreviation": "ARS"}},
                                ],
                            }
                        ],
                    }
                ]
            }
        if "/eng.1/teams/363/roster" in url:
            return {"athletes": [{"fullName": "Cole Palmer", "jersey": "20", "position": {"abbreviation": "M"}}]}
        return {}

    app.state.club_intel.http_get_json = fake_espn
    app.state.roster_fetcher.http_get_json = fake_espn

    hub1 = client.get("/api/hub").json()
    assert hub1["mode"] == "club"
    assert hub1["club_standing"]["rank"] == 2 and hub1["club_standing"]["points"] == 33
    assert len(hub1["fixtures"]) == 2
    assert hub1["fixtures"][0]["matchweek"] == "Week 1"
    assert hub1["fixtures"][0]["pitch_length_m"] == 103.0 and hub1["fixtures"][0]["pitch_width_m"] == 67.0
    assert hub1["fixtures"][1]["matchweek"] == "Week 2"
    assert hub1["fixtures"][1]["pitch_length_m"] == 101.0 and hub1["fixtures"][1]["pitch_width_m"] == 68.0
    assert hub1["analyzed_count"] == 0

    # 5) Analyze a demo match linked to Week 1 fixture_id & Stamford Bridge dimensions
    fx1 = hub1["fixtures"][0]
    j_fx = app.state.job_manager.start_demo_job(
        title="Chelsea vs Arsenal — Week 1",
        team_0_name="Chelsea",
        team_1_name="Arsenal",
        num_frames=90,
        league_meta={
            "country_id": "eng",
            "country_name": "England",
            "league_id": "eng-pl",
            "league_name": "Premier League",
            "matchweek": "Week 1",
            "fixture_id": fx1["fixture_id"],
            "stadium_name": "Stamford Bridge",
            "pitch_length_m": 103.0,
            "pitch_width_m": 67.0,
        },
        sync=True,
    )
    j_detail = client.get(f"/api/jobs/{j_fx['id']}").json()
    assert j_detail["summary"]["pitch"]["stadium_name"] == "Stamford Bridge"
    assert j_detail["summary"]["pitch"]["length_m"] == 103.0
    assert j_detail["summary"]["pitch"]["width_m"] == 67.0

    # 6) Hub now automatically links Week 1 to the local analyzed job & populates weekly_trend!
    hub2 = client.get("/api/hub").json()
    assert hub2["analyzed_count"] == 1
    assert hub2["fixtures"][0]["analyzed_job_id"] == j_fx["id"]
    assert hub2["fixtures"][0]["measured_stats"]["possession_pct"] is not None
    assert len(hub2["weekly_trend"]) == 1
    assert hub2["weekly_trend"][0]["job_id"] == j_fx["id"]

    # 7) Switch to Free Analyst Mode
    free_r = client.post("/api/club/select-team", json={"mode": "free"})
    assert free_r.status_code == 200
    assert free_r.json()["profile"]["workspace_mode"] == "free"
    assert free_r.json()["profile"]["selected_club"] is None
    assert client.get("/api/hub").json()["mode"] == "free"

    # 8) Health includes single-instance app tag & shutdown endpoint responds cleanly
    h = client.get("/api/health").json()
    assert h["status"] == "ok" and h["app"] == "sportation" and isinstance(h["pid"], int)
    sh = client.post("/api/system/shutdown")
    assert sh.status_code == 200 and sh.json()["status"] == "shutting_down"

    # 9) Stadium Manager CRUD (add custom pitch, edit built-in club stadium, revert & delete)
    st_list = client.get("/api/stadiums").json()["stadiums"]
    assert any(s["stadium"] == "Recep Tayyip Erdoğan Stadyumu" and s["pitch_length_m"] == 104.0 for s in st_list)

    created = client.post(
        "/api/stadiums",
        json={"stadium": "Florya Training Pitch 1", "city": "İstanbul", "pitch_length_m": 100.0, "pitch_width_m": 64.0},
    )
    assert created.status_code == 200
    cid = created.json()["stadium"]["id"]
    assert created.json()["stadium"]["is_custom"] is True

    # Edit built-in Galatasaray stadium -> immediately propagates to catalog teams
    edited = client.patch(
        "/api/stadiums/builtin-tur-sl-gs",
        json={"stadium": "RAMS Park (Custom)", "city": "İstanbul", "pitch_length_m": 104.5, "pitch_width_m": 67.5, "team_id": "tur-sl-gs"},
    )
    assert edited.status_code == 200
    assert edited.json()["stadium"]["is_override"] is True
    sl_teams = client.get("/api/catalog/leagues/tur-sl/teams").json()["teams"]
    gs_team = next(t for t in sl_teams if t["id"] == "tur-sl-gs")
    assert gs_team["stadium"] == "RAMS Park (Custom)" and gs_team["pitch_length_m"] == 104.5

    # Revert built-in override back to official TFF value (105.0 x 68.0)
    rev = client.delete("/api/stadiums/builtin-tur-sl-gs")
    assert rev.status_code == 200 and rev.json()["action"] == "reverted"
    sl_teams2 = client.get("/api/catalog/leagues/tur-sl/teams").json()["teams"]
    gs_team2 = next(t for t in sl_teams2 if t["id"] == "tur-sl-gs")
    assert gs_team2["stadium"] == "RAMS Park" and gs_team2["pitch_length_m"] == 105.0

    # Permanently delete custom stadium
    del_c = client.delete(f"/api/stadiums/{cid}")
    assert del_c.status_code == 200 and del_c.json()["action"] == "deleted"
    assert not any(s["id"] == cid for s in del_c.json()["stadiums"])
