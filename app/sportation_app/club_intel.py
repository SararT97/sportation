"""Live Club Intelligence Service: ESPN standings, played & upcoming fixtures, stadium dimensions & local match linking."""

from __future__ import annotations

import json
import threading
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from .roster_fetcher import LEAGUE_TO_ESPN_SLUG, USER_AGENT, _normalize_team_key, _team_match_score


def _default_get_json(url: str, timeout: float = 10.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def parse_espn_standings(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Parse ESPN `/standings` payload into a clean sorted league table."""
    children = payload.get("children") or []
    entries = children[0].get("standings", {}).get("entries", []) if children else []
    rows: List[Dict[str, Any]] = []
    for idx, entry in enumerate(entries, start=1):
        team = entry.get("team", {})
        stats_map = {s.get("name"): s for s in entry.get("stats", [])}

        def _val(key: str, default: Any = 0) -> Any:
            obj = stats_map.get(key)
            if not obj:
                return default
            return obj.get("displayValue") if obj.get("displayValue") is not None else obj.get("value", default)

        rows.append(
            {
                "rank": int(float(stats_map.get("rank", {}).get("value", idx))),
                "espn_id": str(team.get("id") or ""),
                "team_name": str(team.get("displayName") or team.get("name") or ""),
                "short_name": str(team.get("abbreviation") or "")[:5],
                "played": int(float(stats_map.get("gamesPlayed", {}).get("value", 0))),
                "wins": int(float(stats_map.get("wins", {}).get("value", 0))),
                "draws": int(float(stats_map.get("ties", {}).get("value", 0))),
                "losses": int(float(stats_map.get("losses", {}).get("value", 0))),
                "gf": int(float(stats_map.get("pointsFor", {}).get("value", 0))),
                "ga": int(float(stats_map.get("pointsAgainst", {}).get("value", 0))),
                "gd": str(_val("pointDifferential", "0")),
                "points": int(float(stats_map.get("points", {}).get("value", 0))),
            }
        )
    rows.sort(key=lambda r: (r["rank"], -r["points"], r["team_name"]))
    return rows


def parse_espn_schedule_events(
    events: List[Dict[str, Any]],
    focus_team_name: str,
    catalog_store: Optional[Any] = None,
) -> List[Dict[str, Any]]:
    """Parse ESPN team schedule events (both played and upcoming) into normalized fixture dicts."""
    out: List[Dict[str, Any]] = []
    seen_ids: set[str] = set()
    for ev in events or []:
        ev_id = str(ev.get("id") or "")
        if not ev_id or ev_id in seen_ids:
            continue
        seen_ids.add(ev_id)
        comps = ev.get("competitions") or []
        if not comps:
            continue
        comp = comps[0]
        competitors = comp.get("competitors") or []
        home = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0] if competitors else {})
        away = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1] if len(competitors) > 1 else {})

        home_name = str(home.get("team", {}).get("displayName") or home.get("team", {}).get("name") or "Home")
        away_name = str(away.get("team", {}).get("displayName") or away.get("team", {}).get("name") or "Away")
        home_short = str(home.get("team", {}).get("abbreviation") or home_name[:3].upper())[:5]
        away_short = str(away.get("team", {}).get("abbreviation") or away_name[:3].upper())[:5]

        st_type = comp.get("status", {}).get("type", {})
        completed = bool(st_type.get("completed"))
        status_desc = str(st_type.get("description") or ("Final" if completed else "Scheduled"))

        def _score(c: Dict[str, Any]) -> Optional[int]:
            sc = c.get("score")
            if isinstance(sc, dict):
                sc = sc.get("displayValue") or sc.get("value")
            if sc is None or sc == "":
                return None
            try:
                return int(float(sc))
            except (ValueError, TypeError):
                return None

        venue_name = comp.get("venue", {}).get("fullName")
        if catalog_store is not None:
            st_info = catalog_store.resolve_stadium_dimensions(
                venue_name=venue_name,
                home_team_name=home_name,
            )
        else:
            st_info = {"stadium": venue_name, "pitch_length_m": 105.0, "pitch_width_m": 68.0, "verified": False}

        is_home = _team_match_score(focus_team_name, home_name) >= _team_match_score(focus_team_name, away_name)
        out.append(
            {
                "fixture_id": f"espn-{ev_id}",
                "date": str(ev.get("date") or "")[:10],
                "datetime": str(ev.get("date") or ""),
                "home_team": home_name,
                "away_team": away_name,
                "home_short": home_short,
                "away_short": away_short,
                "home_score": _score(home) if completed else None,
                "away_score": _score(away) if completed else None,
                "completed": completed,
                "status": "played" if completed else "upcoming",
                "status_label": status_desc,
                "is_home": is_home,
                "stadium": st_info.get("stadium") or venue_name,
                "pitch_length_m": float(st_info.get("pitch_length_m") or 105.0),
                "pitch_width_m": float(st_info.get("pitch_width_m") or 68.0),
            }
        )

    out.sort(key=lambda x: x["datetime"])
    for idx, fx in enumerate(out, start=1):
        fx["matchweek_num"] = idx
        fx["matchweek"] = f"Week {idx}"
    return out


class ClubIntelService:
    """Fetches & caches live league standings + full club matchweek fixtures from ESPN."""

    def __init__(
        self,
        club_dir: Path,
        catalog_store: Optional[Any] = None,
        roster_fetcher: Optional[Any] = None,
        http_get_json: Optional[Callable[[str], Any]] = None,
        cache_ttl_hours: int = 6,
    ) -> None:
        self.club_dir = Path(club_dir)
        self.club_dir.mkdir(parents=True, exist_ok=True)
        self.cache_path = self.club_dir / "live_intel_cache.json"
        self.catalog_store = catalog_store
        self.roster_fetcher = roster_fetcher
        self.http_get_json = http_get_json or _default_get_json
        self.cache_ttl_sec = max(60, int(cache_ttl_hours) * 3600)
        self._lock = threading.Lock()

    def _read_cache(self) -> Dict[str, Any]:
        if not self.cache_path.is_file():
            return {"standings": {}, "schedules": {}}
        try:
            data = json.loads(self.cache_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("standings", {})
                data.setdefault("schedules", {})
                return data
        except (OSError, json.JSONDecodeError):
            pass
        return {"standings": {}, "schedules": {}}

    def _write_cache(self, data: Dict[str, Any]) -> None:
        tmp = self.cache_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.cache_path)

    def _find_espn_team_id(self, team_name: str, slug: str) -> Optional[str]:
        try:
            data = self.http_get_json(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/teams")
            teams_raw = data.get("sports", [{}])[0].get("leagues", [{}])[0].get("teams", [])
            best_id = None
            best_score = 0.0
            for item in teams_raw:
                t = item.get("team", {})
                for cand in (t.get("displayName", ""), t.get("shortDisplayName", ""), t.get("name", "")):
                    sc = _team_match_score(team_name, cand)
                    if sc > best_score:
                        best_score = sc
                        best_id = str(t.get("id"))
            return best_id if best_score >= 0.65 else None
        except Exception:
            return None

    def get_live_standings(self, league_id: str, force_refresh: bool = False) -> Dict[str, Any]:
        slug = LEAGUE_TO_ESPN_SLUG.get(league_id or "")
        if not slug:
            return {"league_id": league_id, "available": False, "rows": [], "cached": False}

        now_ts = datetime.now(timezone.utc).timestamp()
        with self._lock:
            cache = self._read_cache()
            entry = cache["standings"].get(league_id)

        if not force_refresh and entry and (now_ts - float(entry.get("fetched_ts", 0))) < self.cache_ttl_sec:
            return {
                "league_id": league_id,
                "available": True,
                "rows": entry.get("rows", []),
                "fetched_at": entry.get("fetched_at"),
                "cached": True,
            }

        try:
            payload = self.http_get_json(f"https://site.api.espn.com/apis/v2/sports/soccer/{slug}/standings")
            rows = parse_espn_standings(payload)
            fetched_at = datetime.now(timezone.utc).isoformat()
            if rows:
                with self._lock:
                    cache = self._read_cache()
                    cache["standings"][league_id] = {
                        "rows": rows,
                        "fetched_at": fetched_at,
                        "fetched_ts": now_ts,
                    }
                    self._write_cache(cache)
            return {
                "league_id": league_id,
                "available": bool(rows),
                "rows": rows,
                "fetched_at": fetched_at,
                "cached": False,
            }
        except Exception:
            if entry:
                return {
                    "league_id": league_id,
                    "available": True,
                    "rows": entry.get("rows", []),
                    "fetched_at": entry.get("fetched_at"),
                    "cached": True,
                }
            return {"league_id": league_id, "available": False, "rows": [], "cached": False}

    def get_team_schedule(
        self,
        team_name: str,
        league_id: Optional[str],
        force_refresh: bool = False,
    ) -> Dict[str, Any]:
        slug = LEAGUE_TO_ESPN_SLUG.get(league_id or "")
        if not slug or not team_name:
            return {"available": False, "fixtures": [], "cached": False}

        key = f"{league_id}::{_normalize_team_key(team_name)}"
        now_ts = datetime.now(timezone.utc).timestamp()
        with self._lock:
            cache = self._read_cache()
            entry = cache["schedules"].get(key)

        if not force_refresh and entry and (now_ts - float(entry.get("fetched_ts", 0))) < self.cache_ttl_sec:
            return {
                "available": True,
                "fixtures": entry.get("fixtures", []),
                "fetched_at": entry.get("fetched_at"),
                "cached": True,
            }

        espn_id = self._find_espn_team_id(team_name, slug)
        if not espn_id:
            if entry:
                return {"available": True, "fixtures": entry.get("fixtures", []), "fetched_at": entry.get("fetched_at"), "cached": True}
            return {"available": False, "fixtures": [], "cached": False}

        raw_events: List[Dict[str, Any]] = []
        for suffix in ("", "?fixture=true"):
            try:
                d = self.http_get_json(
                    f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/teams/{espn_id}/schedule{suffix}"
                )
                raw_events.extend(d.get("events", []))
            except Exception:
                continue

        fixtures = parse_espn_schedule_events(raw_events, team_name, catalog_store=self.catalog_store)
        fetched_at = datetime.now(timezone.utc).isoformat()
        if fixtures:
            with self._lock:
                cache = self._read_cache()
                cache["schedules"][key] = {
                    "fixtures": fixtures,
                    "fetched_at": fetched_at,
                    "fetched_ts": now_ts,
                }
                self._write_cache(cache)
        elif entry:
            return {"available": True, "fixtures": entry.get("fixtures", []), "fetched_at": entry.get("fetched_at"), "cached": True}

        return {
            "available": bool(fixtures),
            "fixtures": fixtures,
            "fetched_at": fetched_at,
            "cached": False,
        }

    @staticmethod
    def link_fixtures_with_jobs(
        fixtures: List[Dict[str, Any]],
        jobs: List[Dict[str, Any]],
        focus_team_name: str,
        get_summary: Callable[[str], Optional[Dict[str, Any]]],
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Attach locally analyzed job metadata & stats to each fixture and build weekly trend series."""
        linked: List[Dict[str, Any]] = []
        weekly_trend: List[Dict[str, Any]] = []

        for fx in fixtures:
            item = dict(fx)
            matched_job = None
            for j in jobs:
                if j.get("fixture_id") and j["fixture_id"] == fx["fixture_id"]:
                    matched_job = j
                    break
            if matched_job is None:
                # Fallback match by home/away team names + matchweek
                for j in jobs:
                    h_ok = _team_match_score(fx["home_team"], j.get("team_0_name", "")) >= 0.7
                    a_ok = _team_match_score(fx["away_team"], j.get("team_1_name", "")) >= 0.7
                    if h_ok and a_ok:
                        matched_job = j
                        break

            if matched_job is not None:
                item["analyzed_job_id"] = matched_job["id"]
                item["analyzed_status"] = matched_job.get("status")
                if matched_job.get("status") == "completed":
                    summary = get_summary(matched_job["id"])
                    if summary:
                        teams_d = summary.get("teams", {})
                        # Pick whichever team side corresponds to our club
                        s0 = _team_match_score(focus_team_name, teams_d.get("0", {}).get("name", ""))
                        s1 = _team_match_score(focus_team_name, teams_d.get("1", {}).get("name", ""))
                        club_side = teams_d.get("0") if s0 >= s1 else teams_d.get("1")
                        if club_side:
                            item["measured_stats"] = {
                                "possession_pct": club_side.get("possession_pct"),
                                "distance_m": club_side.get("total_running_distance_m"),
                                "pass_accuracy_pct": club_side.get("pass_accuracy_pct"),
                            }
                            weekly_trend.append(
                                {
                                    "matchweek": fx["matchweek"],
                                    "label": f"W{fx['matchweek_num']} ({fx['away_short'] if fx['is_home'] else fx['home_short']})",
                                    "job_id": matched_job["id"],
                                    "possession_pct": club_side.get("possession_pct") or 0,
                                    "distance_km": round(float(club_side.get("total_running_distance_m") or 0) / 1000.0, 2),
                                    "pass_accuracy_pct": club_side.get("pass_accuracy_pct") or 0,
                                }
                            )
            linked.append(item)

        return linked, weekly_trend
