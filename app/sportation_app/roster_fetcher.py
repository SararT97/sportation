"""Live football squad fetcher (ESPN public JSON API + Wikipedia MediaWiki fallback) with local cache."""

from __future__ import annotations

import json
import re
import threading
import unicodedata
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

USER_AGENT = "Sportation/0.4 (https://github.com/SararT97/sportation)"

LEAGUE_TO_ESPN_SLUG: Dict[str, str] = {
    "eng-pl": "eng.1",
    "eng-ch": "eng.2",
    "tur-sl": "tur.1",
    "esp-ll": "esp.1",
    "ger-bl": "ger.1",
    "ita-sa": "ita.1",
    "fra-l1": "fra.1",
    "ned-ere": "ned.1",
    "por-lp": "por.1",
    "int-ucl": "uefa.champions",
    "int-uel": "uefa.europa",
}

_STOP_WORDS = {"fc", "cf", "sc", "sk", "fk", "afc", "ac", "as", "rc", "cd", "ud", "sv", "tsg", "vfl", "vfb", "rb", "sl", "ss", "us", "ogc", "aj", "sco", "hsc", "osc", "club", "de", "sporting", "real"}

_POS_MAP = {
    "g": "GK",
    "gk": "GK",
    "goalkeeper": "GK",
    "d": "DEF",
    "df": "DEF",
    "def": "DEF",
    "defender": "DEF",
    "cb": "DEF",
    "lb": "DEF",
    "rb": "DEF",
    "m": "MID",
    "mf": "MID",
    "mid": "MID",
    "midfielder": "MID",
    "cm": "MID",
    "cdm": "MID",
    "cam": "MID",
    "f": "FWD",
    "fw": "FWD",
    "fwd": "FWD",
    "forward": "FWD",
    "st": "FWD",
    "cf": "FWD",
    "lw": "FWD",
    "rw": "FWD",
    "w": "FWD",
}


def normalize_position(raw: Optional[str]) -> str:
    if not raw:
        return "MID"
    cleaned = re.sub(r"[^a-z]", "", str(raw).strip().lower())
    return _POS_MAP.get(cleaned, "MID")


def _normalize_team_key(name: str) -> str:
    txt = unicodedata.normalize("NFKD", str(name or ""))
    txt = "".join(ch for ch in txt if not unicodedata.combining(ch))
    txt = txt.lower().replace("ı", "i").replace("ğ", "g").replace("ş", "s").replace("ç", "c").replace("ö", "o").replace("ü", "u")
    txt = re.sub(r"[^a-z0-9\s]", " ", txt)
    tokens = [t for t in txt.split() if t and t not in _STOP_WORDS]
    return " ".join(tokens) or txt.strip()


def _team_match_score(query: str, candidate: str) -> float:
    q = _normalize_team_key(query)
    c = _normalize_team_key(candidate)
    if not q or not c:
        return 0.0
    if q == c:
        return 1.0
    if q in c or c in q:
        return 0.88
    q_toks, c_toks = set(q.split()), set(c.split())
    inter = len(q_toks & c_toks)
    if not inter:
        return 0.0
    return inter / max(len(q_toks), len(c_toks))


def _default_http_get_json(url: str, timeout: float = 10.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def parse_espn_roster_payload(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract normalized `[{number, name, position}]` from an ESPN roster JSON response."""
    athletes = payload.get("athletes") or []
    players: List[Dict[str, Any]] = []
    seen: set[str] = set()
    for a in athletes:
        name = str(a.get("fullName") or a.get("displayName") or "").strip()
        if not name:
            continue
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        jersey_raw = str(a.get("jersey") or "").strip()
        num = int(jersey_raw) if jersey_raw.isdigit() and 1 <= int(jersey_raw) <= 99 else None
        pos_obj = a.get("position") or {}
        pos = normalize_position(pos_obj.get("abbreviation") or pos_obj.get("name"))
        players.append(
            {
                "name": name[:80],
                "number": num,
                "position": pos,
            }
        )
    players.sort(key=lambda p: (p["number"] if p["number"] is not None else 999, p["name"]))
    return players


def parse_wikipedia_squad_wikitext(wikitext: str) -> List[Dict[str, Any]]:
    """Parse standard English Wikipedia `{{fs player|no=...|pos=...|name=...}}` squad rows."""
    matches = re.findall(r"\{\{(?:fs|football squad)\s*player\b([^}]+)\}\}", wikitext or "", re.IGNORECASE)
    players: List[Dict[str, Any]] = []
    seen: set[str] = set()
    for block in matches:
        name_m = re.search(r"name\s*=\s*\[\[([^|\]]+)(?:\|([^\]]+))?\]\]", block)
        if name_m:
            raw_name = (name_m.group(2) or name_m.group(1)).strip()
        else:
            plain_m = re.search(r"name\s*=\s*([^|\n]+)", block)
            if not plain_m:
                continue
            raw_name = re.sub(r"\{\{[^}]+\}\}", "", plain_m.group(1)).strip()
        raw_name = re.sub(r"\s*\([^)]*\)\s*$", "", raw_name).strip()
        if not raw_name or len(raw_name) < 2:
            continue
        key = raw_name.lower()
        if key in seen:
            continue
        seen.add(key)
        no_m = re.search(r"no\s*=\s*(\d+)", block)
        num = int(no_m.group(1)) if no_m and 1 <= int(no_m.group(1)) <= 99 else None
        pos_m = re.search(r"pos\s*=\s*([A-Za-z]+)", block)
        pos = normalize_position(pos_m.group(1) if pos_m else None)
        players.append({"name": raw_name[:80], "number": num, "position": pos})
    players.sort(key=lambda p: (p["number"] if p["number"] is not None else 999, p["name"]))
    return players


def parse_bulk_roster_text(raw_text: str) -> List[Dict[str, Any]]:
    """Parse pasted player lines such as `10 Cole Palmer MID`, `10, Cole Palmer, FWD`, or `Cole Palmer`."""
    players: List[Dict[str, Any]] = []
    seen: set[str] = set()
    for raw_line in (raw_text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        # Handle CSV / semicolon / tab separated lines
        if any(sep in line for sep in (",", ";", "\t")):
            parts = [p.strip() for p in re.split(r"[,;\t]+", line) if p.strip()]
            num: Optional[int] = None
            pos = "MID"
            name_parts: List[str] = []
            for part in parts:
                if num is None and re.fullmatch(r"#?\d{1,2}", part):
                    val = int(part.lstrip("#"))
                    if 1 <= val <= 99:
                        num = val
                        continue
                if part.lower() in _POS_MAP and len(part) <= 10:
                    pos = normalize_position(part)
                    continue
                name_parts.append(part)
            name = " ".join(name_parts).strip()
        else:
            # Whitespace separated: optional leading #number, optional trailing position
            tokens = line.split()
            num = None
            pos = "MID"
            if tokens and re.fullmatch(r"#?\d{1,2}", tokens[0]):
                val = int(tokens[0].lstrip("#"))
                if 1 <= val <= 99:
                    num = val
                    tokens = tokens[1:]
            if len(tokens) >= 2 and tokens[-1].lower() in _POS_MAP and len(tokens[-1]) <= 4:
                pos = normalize_position(tokens[-1])
                tokens = tokens[:-1]
            name = " ".join(tokens).strip()

        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())
        players.append({"name": name[:80], "number": num, "position": pos})
    return players


class RosterFetcher:
    """Fetches & locally caches team squads from ESPN + Wikipedia, plus user manual additions."""

    def __init__(
        self,
        club_dir: Path,
        http_get_json: Optional[Callable[[str], Any]] = None,
        cache_ttl_days: int = 7,
    ) -> None:
        self.club_dir = Path(club_dir)
        self.club_dir.mkdir(parents=True, exist_ok=True)
        self.cache_path = self.club_dir / "roster_cache.json"
        self.http_get_json = http_get_json or _default_http_get_json
        self.cache_ttl_sec = max(60, int(cache_ttl_days) * 86400)
        self._lock = threading.Lock()

    def _read_cache(self) -> Dict[str, Any]:
        if not self.cache_path.is_file():
            return {"rosters": {}, "manual_additions": {}}
        try:
            data = json.loads(self.cache_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("rosters", {})
                data.setdefault("manual_additions", {})
                return data
        except (OSError, json.JSONDecodeError):
            pass
        return {"rosters": {}, "manual_additions": {}}

    def _write_cache(self, data: Dict[str, Any]) -> None:
        tmp = self.cache_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.cache_path)

    @staticmethod
    def _cache_key(team_name: str, league_id: Optional[str]) -> str:
        return f"{(league_id or 'any').strip().lower()}::{_normalize_team_key(team_name)}"

    def _merge_manual(self, players: List[Dict[str, Any]], manual: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not manual:
            return list(players)
        by_name = {p["name"].lower(): dict(p) for p in players}
        for m in manual:
            by_name[m["name"].lower()] = {
                "name": m["name"],
                "number": m.get("number"),
                "position": normalize_position(m.get("position")),
                "manual": True,
            }
        merged = list(by_name.values())
        merged.sort(key=lambda p: (p["number"] if p["number"] is not None else 999, p["name"]))
        return merged

    def _fetch_from_espn(self, team_name: str, league_id: Optional[str]) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        slugs: List[str] = []
        if league_id and league_id in LEAGUE_TO_ESPN_SLUG:
            slugs.append(LEAGUE_TO_ESPN_SLUG[league_id])
        else:
            slugs = ["eng.1", "tur.1", "esp.1", "ger.1", "ita.1", "fra.1", "uefa.champions", "eng.2", "ned.1", "por.1"]

        for slug in slugs:
            try:
                teams_payload = self.http_get_json(
                    f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/teams"
                )
                teams_raw = (
                    teams_payload.get("sports", [{}])[0]
                    .get("leagues", [{}])[0]
                    .get("teams", [])
                )
                best_team = None
                best_score = 0.0
                for item in teams_raw:
                    t = item.get("team", {})
                    for cand_name in (t.get("displayName", ""), t.get("shortDisplayName", ""), t.get("name", "")):
                        sc = _team_match_score(team_name, cand_name)
                        if sc > best_score:
                            best_score = sc
                            best_team = t
                if best_team is not None and best_score >= 0.65:
                    roster_payload = self.http_get_json(
                        f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/teams/{best_team['id']}/roster"
                    )
                    parsed = parse_espn_roster_payload(roster_payload)
                    if parsed:
                        return parsed, str(best_team.get("displayName") or team_name)
            except Exception:
                continue
        return [], None

    def _fetch_from_wikipedia(self, team_name: str) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        candidates = [team_name.strip(), f"{team_name.strip()} F.C.", f"{team_name.strip()} S.K."]
        # Try opensearch first for exact Wikipedia article title
        try:
            q = urllib.parse.quote(f"{team_name.strip()} football")
            sr = self.http_get_json(
                f"https://en.wikipedia.org/w/api.php?action=opensearch&search={q}&limit=3&format=json"
            )
            if isinstance(sr, list) and len(sr) >= 2 and isinstance(sr[1], list):
                for title in sr[1]:
                    if title not in candidates:
                        candidates.insert(0, title)
        except Exception:
            pass

        for title in candidates[:4]:
            try:
                enc = urllib.parse.quote(title)
                data = self.http_get_json(
                    f"https://en.wikipedia.org/w/api.php?action=parse&page={enc}&prop=wikitext&format=json&redirects=1"
                )
                wt = data.get("parse", {}).get("wikitext", {}).get("*", "")
                parsed = parse_wikipedia_squad_wikitext(wt)
                if len(parsed) >= 5:
                    return parsed, str(data.get("parse", {}).get("title") or title)
            except Exception:
                continue
        return [], None

    def fetch_team_roster(
        self,
        team_name: str,
        league_id: Optional[str] = None,
        force_refresh: bool = False,
    ) -> Dict[str, Any]:
        """Fetch squad players once (cached locally) or refresh on demand when `force_refresh=True`."""
        clean_name = (team_name or "").strip()
        if not clean_name:
            raise ValueError("Team name is required.")

        key = self._cache_key(clean_name, league_id)
        now_ts = datetime.now(timezone.utc).timestamp()

        with self._lock:
            cache = self._read_cache()
            manual_list = list(cache["manual_additions"].get(key, []))
            cached_entry = cache["rosters"].get(key)

        if (
            not force_refresh
            and cached_entry is not None
            and (now_ts - float(cached_entry.get("fetched_ts", 0))) < self.cache_ttl_sec
        ):
            merged = self._merge_manual(cached_entry.get("players", []), manual_list)
            return {
                "team_name": cached_entry.get("matched_name") or clean_name,
                "league_id": league_id,
                "source": cached_entry.get("source", "cache"),
                "cached": True,
                "fetched_at": cached_entry.get("fetched_at"),
                "players": merged,
            }

        # Fetch live: 1) ESPN -> 2) Wikipedia fallback
        players, matched_name = self._fetch_from_espn(clean_name, league_id)
        source = "espn" if players else "none"
        if not players:
            players, matched_name = self._fetch_from_wikipedia(clean_name)
            if players:
                source = "wikipedia"

        fetched_at = datetime.now(timezone.utc).isoformat()
        if players:
            with self._lock:
                cache = self._read_cache()
                cache["rosters"][key] = {
                    "team_name": clean_name,
                    "matched_name": matched_name or clean_name,
                    "league_id": league_id,
                    "source": source,
                    "fetched_at": fetched_at,
                    "fetched_ts": now_ts,
                    "players": players,
                }
                self._write_cache(cache)
                manual_list = list(cache["manual_additions"].get(key, []))
        elif cached_entry is not None:
            # Offline fallback: preserve stale cached roster if network refresh failed
            players = cached_entry.get("players", [])
            source = f"{cached_entry.get('source', 'cache')} (cached)"
            fetched_at = cached_entry.get("fetched_at")

        merged = self._merge_manual(players, manual_list)
        return {
            "team_name": matched_name or clean_name,
            "league_id": league_id,
            "source": source,
            "cached": False,
            "fetched_at": fetched_at,
            "players": merged,
        }

    def add_manual_player(
        self,
        team_name: str,
        name: str,
        number: Optional[int] = None,
        position: str = "MID",
        league_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Persist a manually entered player for a team (e.g. new transfer not yet live on ESPN)."""
        clean_team = (team_name or "").strip()
        clean_player = (name or "").strip()[:80]
        if not clean_team or not clean_player:
            raise ValueError("Team name and player name are required.")
        num_val: Optional[int] = None
        if number is not None:
            num_val = int(number)
            if not (1 <= num_val <= 99):
                raise ValueError("Shirt number must be between 1 and 99.")
        pos = normalize_position(position)
        key = self._cache_key(clean_team, league_id)

        with self._lock:
            cache = self._read_cache()
            manual_list: List[Dict[str, Any]] = cache["manual_additions"].setdefault(key, [])
            manual_list = [p for p in manual_list if p["name"].lower() != clean_player.lower()]
            player_obj = {"name": clean_player, "number": num_val, "position": pos, "manual": True}
            manual_list.append(player_obj)
            cache["manual_additions"][key] = manual_list
            self._write_cache(cache)

            cached_players = cache["rosters"].get(key, {}).get("players", [])
            merged = self._merge_manual(cached_players, manual_list)

        return {"player": player_obj, "players": merged}
