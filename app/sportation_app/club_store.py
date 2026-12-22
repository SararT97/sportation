"""Local persistent store for Club Branding (name, logo, colors), Teams, and Squad Rosters."""

from __future__ import annotations

import json
import re
import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

ALLOWED_LOGO_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
MAX_LOGO_BYTES = 5 * 1024 * 1024  # 5 MB

DEFAULT_PROFILE: Dict[str, Any] = {
    "club_name": "Sportation Club",
    "short_name": "SPT",
    "primary_color": "#528dff",
    "secondary_color": "#51d9c1",
    "logo_filename": None,
    "onboarding_completed": False,
    "workspace_mode": "free",  # "club" or "free"
    "selected_club": None,
    "teams": [
        {
            "id": "home-club",
            "name": "My Club",
            "short_name": "HOME",
            "color": "#528dff",
            "is_primary": True,
            "players": [],
        },
        {
            "id": "opponent-default",
            "name": "Opponent FC",
            "short_name": "OPP",
            "color": "#ed8996",
            "is_primary": False,
            "players": [],
        },
    ],
}


def _safe_hex_color(value: str, fallback: str = "#528dff") -> str:
    if isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value.strip()):
        return value.strip()
    return fallback


class ClubStore:
    """Thread-safe JSON + asset store under `<workspace>/club/` (gitignored, 100% local)."""

    def __init__(self, club_dir: Path) -> None:
        self.club_dir = Path(club_dir)
        self.club_dir.mkdir(parents=True, exist_ok=True)
        self.profile_path = self.club_dir / "club_profile.json"
        self._lock = threading.Lock()
        if not self.profile_path.exists():
            self._write_profile(DEFAULT_PROFILE)

    def _read_profile(self) -> Dict[str, Any]:
        if not self.profile_path.exists():
            return json.loads(json.dumps(DEFAULT_PROFILE))
        try:
            data = json.loads(self.profile_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return json.loads(json.dumps(DEFAULT_PROFILE))
            return data
        except (OSError, json.JSONDecodeError):
            return json.loads(json.dumps(DEFAULT_PROFILE))

    def _write_profile(self, data: Dict[str, Any]) -> None:
        tmp = self.profile_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.profile_path)

    def get_profile(self) -> Dict[str, Any]:
        with self._lock:
            profile = self._read_profile()
            logo_file = profile.get("logo_filename")
            profile["has_logo"] = bool(logo_file and (self.club_dir / logo_file).is_file())
            profile["logo_url"] = f"/api/club/logo?v={logo_file}" if profile["has_logo"] else None
            profile.setdefault("onboarding_completed", False)
            profile.setdefault("workspace_mode", "club" if profile.get("selected_club") else "free")
            profile.setdefault("selected_club", None)
            return profile

    def set_selected_club(
        self,
        club_info: Dict[str, Any],
        apply_theme: bool = True,
    ) -> Dict[str, Any]:
        """Bind workspace to a real club (Club Mode), optionally applying its kit theme."""
        with self._lock:
            profile = self._read_profile()
            profile["onboarding_completed"] = True
            profile["workspace_mode"] = "club"
            profile["selected_club"] = {
                "country_id": club_info.get("country_id"),
                "country_name": club_info.get("country_name"),
                "league_id": club_info.get("league_id"),
                "league_name": club_info.get("league_name"),
                "team_id": club_info.get("team_id") or club_info.get("id"),
                "team_name": club_info.get("team_name") or club_info.get("name"),
                "short_name": club_info.get("short_name") or "CLB",
                "home_color": _safe_hex_color(club_info.get("home_color", "#528dff")),
                "away_color": _safe_hex_color(club_info.get("away_color", "#51d9c1"), "#51d9c1"),
                "stadium": club_info.get("stadium"),
                "pitch_length_m": float(club_info.get("pitch_length_m") or 105.0),
                "pitch_width_m": float(club_info.get("pitch_width_m") or 68.0),
            }
            if apply_theme:
                sc = profile["selected_club"]
                profile["club_name"] = sc["team_name"]
                profile["short_name"] = sc["short_name"]
                profile["primary_color"] = sc["home_color"]
                profile["secondary_color"] = sc["away_color"] if sc["away_color"].lower() != "#f8fafc" else "#51d9c1"
            self._write_profile(profile)
        return self.get_profile()

    def set_free_mode(self) -> Dict[str, Any]:
        """Continue without binding to a specific club (Free Multi-Team Analyst Mode)."""
        with self._lock:
            profile = self._read_profile()
            profile["onboarding_completed"] = True
            profile["workspace_mode"] = "free"
            profile["selected_club"] = None
            self._write_profile(profile)
        return self.get_profile()

    def update_branding(
        self,
        club_name: Optional[str] = None,
        short_name: Optional[str] = None,
        primary_color: Optional[str] = None,
        secondary_color: Optional[str] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            profile = self._read_profile()
            if club_name is not None and club_name.strip():
                profile["club_name"] = club_name.strip()[:80]
            if short_name is not None and short_name.strip():
                profile["short_name"] = short_name.strip().upper()[:8]
            if primary_color is not None:
                profile["primary_color"] = _safe_hex_color(primary_color, profile.get("primary_color", "#528dff"))
            if secondary_color is not None:
                profile["secondary_color"] = _safe_hex_color(secondary_color, profile.get("secondary_color", "#51d9c1"))
            self._write_profile(profile)
        return self.get_profile()

    def save_logo(self, filename: str, content: bytes) -> Dict[str, Any]:
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_LOGO_EXTS:
            raise ValueError(f"Unsupported logo format '{ext}'. Allowed: {sorted(ALLOWED_LOGO_EXTS)}")
        if len(content) == 0 or len(content) > MAX_LOGO_BYTES:
            raise ValueError("Logo file must be non-empty and under 5 MB.")

        with self._lock:
            profile = self._read_profile()
            old_logo = profile.get("logo_filename")
            if old_logo:
                (self.club_dir / old_logo).unlink(missing_ok=True)
            new_name = f"club_logo_{uuid.uuid4().hex[:8]}{ext}"
            (self.club_dir / new_name).write_bytes(content)
            profile["logo_filename"] = new_name
            self._write_profile(profile)
        return self.get_profile()

    def delete_logo(self) -> Dict[str, Any]:
        with self._lock:
            profile = self._read_profile()
            old_logo = profile.get("logo_filename")
            if old_logo:
                (self.club_dir / old_logo).unlink(missing_ok=True)
            profile["logo_filename"] = None
            self._write_profile(profile)
        return self.get_profile()

    def get_logo_path(self) -> Optional[Path]:
        with self._lock:
            profile = self._read_profile()
            logo_file = profile.get("logo_filename")
            if not logo_file:
                return None
            p = self.club_dir / logo_file
            return p if p.is_file() else None

    # --- Teams & Squad Roster Management ---

    def upsert_team(
        self,
        name: str,
        color: str = "#528dff",
        short_name: Optional[str] = None,
        team_id: Optional[str] = None,
        is_primary: bool = False,
    ) -> Dict[str, Any]:
        clean_name = name.strip()[:80]
        if not clean_name:
            raise ValueError("Team name cannot be empty.")
        clean_short = (short_name or clean_name[:3]).strip().upper()[:8]
        clean_color = _safe_hex_color(color)

        with self._lock:
            profile = self._read_profile()
            teams: List[Dict[str, Any]] = profile.setdefault("teams", [])

            if team_id:
                for t in teams:
                    if t["id"] == team_id:
                        t["name"] = clean_name
                        t["short_name"] = clean_short
                        t["color"] = clean_color
                        t["is_primary"] = bool(is_primary)
                        self._write_profile(profile)
                        return t

            new_team = {
                "id": team_id or f"team-{uuid.uuid4().hex[:8]}",
                "name": clean_name,
                "short_name": clean_short,
                "color": clean_color,
                "is_primary": bool(is_primary),
                "players": [],
            }
            teams.append(new_team)
            self._write_profile(profile)
            return new_team

    def delete_team(self, team_id: str) -> bool:
        with self._lock:
            profile = self._read_profile()
            teams = profile.get("teams", [])
            new_teams = [t for t in teams if t["id"] != team_id]
            if len(new_teams) == len(teams):
                return False
            profile["teams"] = new_teams
            self._write_profile(profile)
            return True

    def add_player(
        self,
        team_id: str,
        name: str,
        number: int,
        position: str = "MID",
    ) -> Dict[str, Any]:
        clean_name = name.strip()[:80]
        if not clean_name:
            raise ValueError("Player name cannot be empty.")
        jersey_num = int(number)
        if not (1 <= jersey_num <= 99):
            raise ValueError("Jersey number must be between 1 and 99.")
        pos = position.strip().upper()[:8] or "MID"

        with self._lock:
            profile = self._read_profile()
            for t in profile.get("teams", []):
                if t["id"] == team_id:
                    player = {
                        "id": f"pl-{uuid.uuid4().hex[:8]}",
                        "name": clean_name,
                        "number": jersey_num,
                        "position": pos,
                    }
                    t.setdefault("players", []).append(player)
                    t["players"].sort(key=lambda p: (p["number"], p["name"]))
                    self._write_profile(profile)
                    return player
        raise KeyError(f"Team not found: {team_id}")

    def bulk_add_players(
        self,
        team_id: str,
        players: List[Dict[str, Any]],
        replace: bool = False,
    ) -> List[Dict[str, Any]]:
        """Atomically import or replace a full squad roster for `team_id`."""
        with self._lock:
            profile = self._read_profile()
            for t in profile.get("teams", []):
                if t["id"] == team_id:
                    existing: List[Dict[str, Any]] = [] if replace else list(t.get("players", []))
                    seen_names = {p["name"].lower() for p in existing}
                    used_nums = {int(p["number"]) for p in existing if p.get("number")}
                    next_free = 1
                    added: List[Dict[str, Any]] = []
                    for raw in players:
                        clean_name = str(raw.get("name") or "").strip()[:80]
                        if not clean_name or clean_name.lower() in seen_names:
                            continue
                        num = raw.get("number")
                        if num is None or not (1 <= int(num) <= 99):
                            while next_free in used_nums and next_free < 99:
                                next_free += 1
                            num_int = next_free
                        else:
                            num_int = int(num)
                        used_nums.add(num_int)
                        seen_names.add(clean_name.lower())
                        pos = str(raw.get("position") or "MID").strip().upper()[:8] or "MID"
                        pl = {
                            "id": f"pl-{uuid.uuid4().hex[:8]}",
                            "name": clean_name,
                            "number": num_int,
                            "position": pos,
                        }
                        existing.append(pl)
                        added.append(pl)
                    existing.sort(key=lambda p: (p["number"], p["name"]))
                    t["players"] = existing
                    self._write_profile(profile)
                    return added
        raise KeyError(f"Team not found: {team_id}")

    def delete_player(self, team_id: str, player_id: str) -> bool:
        with self._lock:
            profile = self._read_profile()
            for t in profile.get("teams", []):
                if t["id"] == team_id:
                    players = t.get("players", [])
                    new_players = [p for p in players if p["id"] != player_id]
                    if len(new_players) == len(players):
                        return False
                    t["players"] = new_players
                    self._write_profile(profile)
                    return True
        return False
