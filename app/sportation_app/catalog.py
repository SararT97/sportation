"""Offline Country -> League -> Team catalog with custom user extensions and kit-clash detection."""

from __future__ import annotations

import json
import math
import re
import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BUILTIN_CATALOG_PATH = Path(__file__).resolve().parent / "data" / "leagues_catalog.json"
BUILTIN_STADIUMS_PATH = Path(__file__).resolve().parent / "data" / "stadiums.json"


def _safe_hex(value: str, fallback: str = "#528dff") -> str:
    if isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value.strip()):
        return value.strip().upper()
    return fallback.upper()


def _hex_to_lab(hex_color: str) -> Tuple[float, float, float]:
    """Pure-Python sRGB -> CIE L*a*b* conversion (no OpenCV required)."""
    h = _safe_hex(hex_color).lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def _lin(c: float) -> float:
        return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92

    rl, gl, bl = _lin(r), _lin(g), _lin(b)
    x = (rl * 0.4124564 + gl * 0.3575761 + bl * 0.1804375) / 0.95047
    y = (rl * 0.2126729 + gl * 0.7151522 + bl * 0.0721750) / 1.00000
    z = (rl * 0.0193339 + gl * 0.1191920 + bl * 0.9503041) / 1.08883

    def _f(t: float) -> float:
        return t ** (1.0 / 3.0) if t > 0.008856 else (7.787 * t + 16.0 / 116.0)

    fx, fy, fz = _f(x), _f(y), _f(z)
    L = 116.0 * fy - 16.0
    a = 500.0 * (fx - fy)
    b_val = 200.0 * (fy - fz)
    return L, a, b_val


def color_distance_lab(hex_a: str, hex_b: str) -> float:
    """Euclidean CIE76 perceptual distance between two hex colors."""
    la, aa, ba = _hex_to_lab(hex_a)
    lb, ab, bb = _hex_to_lab(hex_b)
    return round(math.sqrt((la - lb) ** 2 + (aa - ab) ** 2 + (ba - bb) ** 2), 2)


def detect_kit_clash(hex_a: str, hex_b: str, threshold: float = 34.0) -> bool:
    """Return True if two kit hex colors are perceptually too close for reliable CV separation."""
    return color_distance_lab(hex_a, hex_b) < threshold


class LeagueCatalogStore:
    """Combines the built-in football catalog with local user-defined leagues/teams."""

    def __init__(self, club_dir: Path, club_store: Optional[Any] = None) -> None:
        self.club_dir = Path(club_dir)
        self.club_dir.mkdir(parents=True, exist_ok=True)
        self.custom_path = self.club_dir / "custom_catalog.json"
        self.club_store = club_store
        self._lock = threading.Lock()
        self._builtin = self._load_builtin()
        self._stadiums = self._load_stadiums()

    @staticmethod
    def _load_builtin() -> Dict[str, Any]:
        if BUILTIN_CATALOG_PATH.is_file():
            return json.loads(BUILTIN_CATALOG_PATH.read_text(encoding="utf-8"))
        return {"countries": []}

    @staticmethod
    def _load_stadiums() -> Dict[str, Any]:
        if BUILTIN_STADIUMS_PATH.is_file():
            return json.loads(BUILTIN_STADIUMS_PATH.read_text(encoding="utf-8"))
        return {"by_team_id": {}, "extra_venues": []}

    def _read_custom(self) -> Dict[str, Any]:
        if not self.custom_path.is_file():
            return {"custom_leagues": [], "custom_teams": {}}
        try:
            data = json.loads(self.custom_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("custom_leagues", [])
                data.setdefault("custom_teams", {})
                return data
        except (OSError, json.JSONDecodeError):
            pass
        return {"custom_leagues": [], "custom_teams": {}}

    def _write_custom(self, data: Dict[str, Any]) -> None:
        tmp = self.custom_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.custom_path)

    def _merged_countries(self) -> List[Dict[str, Any]]:
        custom = self._read_custom()
        countries = json.loads(json.dumps(self._builtin.get("countries", [])))
        by_cid = {c["id"]: c for c in countries}

        # Attach user-defined custom leagues
        for lg in custom.get("custom_leagues", []):
            cid = lg.get("country_id", "custom")
            if cid not in by_cid:
                c_obj = {"id": cid, "name": lg.get("country_name", cid.upper()), "code": cid[:3].upper(), "leagues": []}
                countries.append(c_obj)
                by_cid[cid] = c_obj
            by_cid[cid]["leagues"].append(
                {"id": lg["id"], "name": lg["name"], "is_custom": True, "teams": []}
            )

        # Attach ClubStore teams into "custom-club" league + user-added teams into any league
        club_teams: List[Dict[str, Any]] = []
        if self.club_store is not None:
            try:
                prof = self.club_store.get_profile()
                for t in prof.get("teams", []):
                    club_teams.append(
                        {
                            "id": t["id"],
                            "name": t["name"],
                            "short_name": t.get("short_name") or t["name"][:3].upper(),
                            "home_color": _safe_hex(t.get("color", "#528dff")),
                            "away_color": "#F8FAFC",
                            "from_club_studio": True,
                        }
                    )
            except Exception:
                pass

        extra_teams_map = custom.get("custom_teams", {})
        stadium_by_tid = self._stadiums.get("by_team_id", {})
        for c in countries:
            for lg in c.get("leagues", []):
                lid = lg["id"]
                if lid == "custom-club" and club_teams:
                    lg["teams"] = list(club_teams) + list(lg.get("teams", []))
                extras = extra_teams_map.get(lid, [])
                if extras:
                    existing_ids = {t["id"] for t in lg["teams"]}
                    for et in extras:
                        if et["id"] not in existing_ids:
                            lg["teams"].append(et)
                # Attach real stadium name & pitch dimensions to every team
                for tm in lg["teams"]:
                    st = stadium_by_tid.get(tm["id"])
                    if st:
                        tm.setdefault("stadium", st["stadium"])
                        tm.setdefault("pitch_length_m", float(st["pitch_length_m"]))
                        tm.setdefault("pitch_width_m", float(st["pitch_width_m"]))
                        if st.get("city"):
                            tm.setdefault("stadium_city", st["city"])
                        if st.get("source"):
                            tm.setdefault("stadium_source", st["source"])
                    else:
                        tm.setdefault("stadium", None)
                        tm.setdefault("pitch_length_m", 105.0)
                        tm.setdefault("pitch_width_m", 68.0)

        return countries

    def find_team(
        self,
        team_id: Optional[str] = None,
        team_name: Optional[str] = None,
        league_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Look up a team (with stadium & pitch dimensions) by ID or name."""
        with self._lock:
            countries = self._merged_countries()
        name_q = (team_name or "").strip().lower()
        for c in countries:
            for lg in c.get("leagues", []):
                if league_id and lg["id"] != league_id:
                    continue
                for tm in lg.get("teams", []):
                    if team_id and tm["id"] == team_id:
                        return {
                            **tm,
                            "league_id": lg["id"],
                            "league_name": lg["name"],
                            "country_id": c["id"],
                            "country_name": c["name"],
                        }
                    if name_q and tm["name"].lower() == name_q:
                        return {
                            **tm,
                            "league_id": lg["id"],
                            "league_name": lg["name"],
                            "country_id": c["id"],
                            "country_name": c["name"],
                        }
        return None

    def resolve_stadium_dimensions(
        self,
        venue_name: Optional[str] = None,
        home_team_id: Optional[str] = None,
        home_team_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Resolve exact pitch meters from venue name or home team, defaulting to FIFA 105x68m."""
        v_clean = (venue_name or "").strip().lower()
        if v_clean:
            all_st = list(self._stadiums.get("by_team_id", {}).values()) + list(
                self._stadiums.get("extra_venues", [])
            )
            for st in all_st:
                st_name = str(st.get("stadium") or "").lower()
                if st_name and (v_clean in st_name or st_name in v_clean):
                    return {
                        "stadium": venue_name or st["stadium"],
                        "pitch_length_m": float(st["pitch_length_m"]),
                        "pitch_width_m": float(st["pitch_width_m"]),
                        "verified": True,
                    }

        tm = self.find_team(team_id=home_team_id, team_name=home_team_name)
        if tm and tm.get("stadium"):
            return {
                "stadium": venue_name or tm["stadium"],
                "pitch_length_m": float(tm.get("pitch_length_m") or 105.0),
                "pitch_width_m": float(tm.get("pitch_width_m") or 68.0),
                "verified": True,
            }

        return {
            "stadium": venue_name or None,
            "pitch_length_m": 105.0,
            "pitch_width_m": 68.0,
            "verified": False,
        }

    def get_catalog_overview(self) -> Dict[str, Any]:
        """Return countries and their leagues (without full team payloads for fast initial load)."""
        with self._lock:
            countries = self._merged_countries()
        out = []
        for c in countries:
            out.append(
                {
                    "id": c["id"],
                    "name": c["name"],
                    "code": c.get("code", c["id"][:3].upper()),
                    "leagues": [
                        {
                            "id": lg["id"],
                            "name": lg["name"],
                            "country_id": c["id"],
                            "country_name": c["name"],
                            "team_count": len(lg.get("teams", [])),
                            "is_custom": bool(lg.get("is_custom", False)),
                        }
                        for lg in c.get("leagues", [])
                    ],
                }
            )
        return {"countries": out}

    def find_league(self, league_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            countries = self._merged_countries()
        for c in countries:
            for lg in c.get("leagues", []):
                if lg["id"] == league_id:
                    return {
                        "id": lg["id"],
                        "name": lg["name"],
                        "country_id": c["id"],
                        "country_name": c["name"],
                        "country_code": c.get("code", c["id"][:3].upper()),
                        "is_custom": bool(lg.get("is_custom", False)),
                        "teams": lg.get("teams", []),
                    }
        return None

    def add_custom_league(self, country_id: str, name: str, country_name: Optional[str] = None) -> Dict[str, Any]:
        clean_name = name.strip()[:80]
        if not clean_name:
            raise ValueError("League name cannot be empty.")
        clean_cid = re.sub(r"[^a-z0-9_-]", "", country_id.strip().lower()) or "custom"
        lid = f"{clean_cid}-custom-{uuid.uuid4().hex[:6]}"
        with self._lock:
            custom = self._read_custom()
            entry = {
                "id": lid,
                "name": clean_name,
                "country_id": clean_cid,
                "country_name": (country_name or clean_cid.upper()).strip()[:60],
            }
            custom["custom_leagues"].append(entry)
            self._write_custom(custom)
        return self.find_league(lid) or entry

    def add_custom_team(
        self,
        league_id: str,
        name: str,
        short_name: Optional[str] = None,
        home_color: str = "#528dff",
        away_color: str = "#F8FAFC",
        stadium: Optional[str] = None,
        pitch_length_m: float = 105.0,
        pitch_width_m: float = 68.0,
    ) -> Dict[str, Any]:
        league = self.find_league(league_id)
        if not league:
            raise KeyError(f"League not found: {league_id}")
        clean_name = name.strip()[:80]
        if not clean_name:
            raise ValueError("Team name cannot be empty.")
        clean_short = (short_name or clean_name[:3]).strip().upper()[:5]
        team = {
            "id": f"{league_id}-{uuid.uuid4().hex[:6]}",
            "name": clean_name,
            "short_name": clean_short,
            "home_color": _safe_hex(home_color, "#528DFF"),
            "away_color": _safe_hex(away_color, "#F8FAFC"),
            "stadium": (stadium or "").strip()[:80] or None,
            "pitch_length_m": round(max(80.0, min(130.0, float(pitch_length_m or 105.0))), 1),
            "pitch_width_m": round(max(45.0, min(95.0, float(pitch_width_m or 68.0))), 1),
            "is_custom": True,
        }
        with self._lock:
            custom = self._read_custom()
            custom.setdefault("custom_teams", {}).setdefault(league_id, []).append(team)
            self._write_custom(custom)
        return team
