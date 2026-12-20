"""ID stabilization (`IDTracker`, `RealTimeCSVProcessor`) and trajectory smoothing utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from .config import BALL_TRACKER_ID

ID_STABILIZATION_FRAMES = 5
MAX_MISSING_FRAMES = 40


def encode_team1_ids(df: pd.DataFrame) -> pd.DataFrame:
    """Offset Team 1 outfield tracker IDs by +10000 to avoid collisions during stabilization."""
    out = df.copy()
    mask = (out["team_id"] == 1) & (out["tracker_id"] > 0)
    out.loc[mask, "tracker_id"] = out.loc[mask, "tracker_id"] + 10000
    return out


def remap_encoded_ids(df: pd.DataFrame) -> pd.DataFrame:
    """Revert +10000 offset on Team 1 tracker IDs after stabilization."""
    out = df.copy()
    mask_valid_team = out["team_id"].notna()
    out.loc[mask_valid_team, "team_id"] = pd.to_numeric(
        out.loc[mask_valid_team, "team_id"], errors="coerce"
    ).astype("Int64")
    out["tracker_id"] = pd.to_numeric(out["tracker_id"], errors="coerce").astype("Int64")

    team1_mask = (out["team_id"] == 1) & (out["tracker_id"] >= 10001)
    out.loc[team1_mask, "tracker_id"] = out.loc[team1_mask, "tracker_id"] - 10000
    return out


def smooth_player_data(
    df: pd.DataFrame,
    window_size: int = 5,
    output_path: Optional[str | Path] = None,
) -> pd.DataFrame:
    """Apply centered rolling-mean smoothing to `position_x` and `position_y` per entity."""
    out = df.copy()
    window = max(1, int(window_size))
    for col in ("position_x", "position_y"):
        if col in out.columns:
            out[col] = out.groupby(["team_id", "tracker_id"], dropna=False)[col].transform(
                lambda grp: grp.rolling(window=window, min_periods=1, center=True).mean()
            )
    if output_path is not None:
        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        out.to_csv(dest, index=False)
    return out


class Player:
    """Tracked player state for post-hoc CSV ID stabilization."""

    def __init__(
        self,
        player_id: int,
        team: Optional[int],
        position: Tuple[float, float],
        last_seen: int,
    ) -> None:
        self.player_id = player_id
        self.team = team
        self.position = position
        self.last_seen = last_seen


class IDTracker:
    """Distance-based tracker that stabilizes raw CSV player IDs into bounded 1..10 slots."""

    def __init__(self) -> None:
        self.players: Dict[int, Player] = {}
        self.frame_no = 0
        self.remapped_id_map: Dict[int, Dict[int, int]] = {}
        self.pending_ids: Dict[int, Dict[str, object]] = {}
        self.min_x = float("inf")
        self.max_x = float("-inf")
        self.global_tracker_map: Dict[int, int] = {}

    def update_position_bounds(self, x_pos: float) -> None:
        self.min_x = min(self.min_x, x_pos)
        self.max_x = max(self.max_x, x_pos)

    def get_field_midpoint(self) -> float:
        if self.min_x == float("inf") or self.max_x == float("-inf"):
            return 5250.0
        return (self.min_x + self.max_x) / 2.0

    def process_frame(
        self, new_candidates: Dict[int, Tuple[Optional[int], Tuple[float, float]]]
    ) -> None:
        self.frame_no += 1
        self.remapped_id_map[self.frame_no] = {}

        used_candidates: set[int] = set()

        for _, (team, pos) in new_candidates.items():
            if team is not None:
                self.update_position_bounds(pos[0])

        midpoint = self.get_field_midpoint()

        # Match existing players by nearest Euclidean distance within same team
        for player_id, player in self.players.items():
            best_match: Optional[int] = None
            best_distance = float("inf")
            for cand_id, (cand_team, cand_pos) in new_candidates.items():
                if cand_id in used_candidates:
                    continue
                if str(cand_team) != str(player.team):
                    continue
                dist = float(np.linalg.norm(np.array(player.position) - np.array(cand_pos)))
                if dist < best_distance:
                    best_distance = dist
                    best_match = cand_id

            if best_match is not None:
                _, cand_pos = new_candidates[best_match]
                player.position = cand_pos
                player.last_seen = self.frame_no
                used_candidates.add(best_match)
                self.remapped_id_map[self.frame_no][best_match] = player_id
                self.global_tracker_map[best_match] = player_id

        # Handle ball and goalkeeper placeholders
        for cand_id, (cand_team, cand_pos) in new_candidates.items():
            if cand_id in used_candidates:
                continue
            if cand_id == BALL_TRACKER_ID:
                if cand_id not in self.players:
                    self.players[cand_id] = Player(cand_id, cand_team, cand_pos, self.frame_no)
                else:
                    self.players[cand_id].position = cand_pos
                    self.players[cand_id].last_seen = self.frame_no
                used_candidates.add(cand_id)
            elif cand_id in (-2, -3):
                side_tracker_id = -3 if cand_pos[0] > midpoint else -2
                side_team_id = 1 if cand_pos[0] > midpoint else 0
                if side_tracker_id not in self.players:
                    self.players[side_tracker_id] = Player(
                        side_tracker_id, side_team_id, cand_pos, self.frame_no
                    )
                else:
                    self.players[side_tracker_id].position = cand_pos
                    self.players[side_tracker_id].last_seen = self.frame_no
                used_candidates.add(cand_id)

        # Stabilize newly appearing outfield players
        for cand_id, (team, pos) in new_candidates.items():
            if cand_id in used_candidates or team is None or team not in (0, 1):
                continue

            team_int = int(team)
            if cand_id not in self.pending_ids:
                self.pending_ids[cand_id] = {"team": team_int, "pos_list": [pos], "count": 1}
            else:
                self.pending_ids[cand_id]["pos_list"].append(pos)  # type: ignore[union-attr]
                self.pending_ids[cand_id]["count"] = int(self.pending_ids[cand_id]["count"]) + 1  # type: ignore[arg-type]

            if int(self.pending_ids[cand_id]["count"]) >= ID_STABILIZATION_FRAMES:  # type: ignore[arg-type]
                avg_pos = np.mean(self.pending_ids[cand_id]["pos_list"], axis=0)  # type: ignore[arg-type]
                used_ids = {pid for pid, p in self.players.items() if p.team == team_int}
                available_ids = (
                    [i for i in range(1, 11) if i not in used_ids]
                    if team_int == 0
                    else [i for i in range(10001, 10011) if i not in used_ids]
                )

                best_id: Optional[int] = None
                best_dist = float("inf")
                for aid in available_ids:
                    if aid in self.players:
                        dist = float(
                            np.linalg.norm(avg_pos - np.array(self.players[aid].position))
                        )
                    else:
                        dist = 0.0
                    if dist < best_dist:
                        best_dist = dist
                        best_id = aid

                if best_id is not None:
                    self.players[best_id] = Player(
                        best_id, team_int, (float(avg_pos[0]), float(avg_pos[1])), self.frame_no
                    )
                    self.remapped_id_map[self.frame_no][cand_id] = best_id
                    self.global_tracker_map[cand_id] = best_id

                del self.pending_ids[cand_id]

    def get_player_states(self) -> Dict[int, Tuple[Optional[int], Tuple[float, float], int]]:
        return {pid: (p.team, p.position, p.last_seen) for pid, p in self.players.items()}

    def get_lost_players(self) -> List[Dict[str, object]]:
        return [
            {"player_id": pid, "team": p.team, "last_seen_frame": p.last_seen}
            for pid, p in self.players.items()
            if (self.frame_no - p.last_seen) > MAX_MISSING_FRAMES
        ]


class RealTimeCSVProcessor:
    """Processes a raw CV tracking DataFrame frame-by-frame to produce stabilized player IDs."""

    def __init__(self, dataframe: pd.DataFrame) -> None:
        self.df = dataframe
        self.tracker = IDTracker()
        self.grouped = {int(f): g for f, g in dataframe.groupby("frame")}
        self.frames = sorted(self.grouped.keys())
        self.frame_idx = 0

    def process_next_frame(self) -> bool:
        if self.frame_idx >= len(self.frames):
            return False
        current_frame_no = self.frames[self.frame_idx]
        frame_data = self.grouped[current_frame_no]
        new_candidates: Dict[int, Tuple[Optional[int], Tuple[float, float]]] = {}

        for row in frame_data.itertuples(index=False):
            px, py = getattr(row, "position_x", np.nan), getattr(row, "position_y", np.nan)
            if pd.isna(px) or pd.isna(py):
                continue
            tid = int(getattr(row, "tracker_id"))
            raw_team = getattr(row, "team_id", np.nan)
            team_id = int(raw_team) if not pd.isna(raw_team) else None
            new_candidates[tid] = (team_id, (float(px), float(py)))

        self.tracker.process_frame(new_candidates)
        self.frame_idx += 1
        return True

    def run(self) -> pd.DataFrame:
        player_states: List[Dict[str, object]] = []
        while self.process_next_frame():
            players = self.tracker.get_player_states()
            current_frame = self.frames[self.frame_idx - 1]
            frame_data = self.grouped[current_frame]
            frame_lookup = {
                int(r["tracker_id"]): r for _, r in frame_data.iterrows() if pd.notna(r["tracker_id"])
            }

            for pid, (team, pos, last_seen) in players.items():
                original_id = None
                for orig_id, stable in self.tracker.remapped_id_map.get(
                    self.tracker.frame_no, {}
                ).items():
                    if stable == pid:
                        original_id = orig_id
                        break
                if original_id is None:
                    original_id = next(
                        (k for k, v in self.tracker.global_tracker_map.items() if v == pid),
                        pid,
                    )

                matched = frame_lookup.get(original_id)
                player_states.append(
                    {
                        "frame": current_frame,
                        "team_id": team,
                        "tracker_id": pid,
                        "position_x": pos[0],
                        "position_y": pos[1],
                        "last_seen": last_seen,
                        "speed": matched.get("speed", np.nan) if matched is not None else np.nan,
                    }
                )
        return pd.DataFrame(player_states)


def run_stabilization_pipeline(
    df: pd.DataFrame, output_path: Optional[str | Path] = None
) -> pd.DataFrame:
    """Run encode -> RealTimeCSVProcessor -> remap pipeline on a tracking DataFrame."""
    df_encoded = encode_team1_ids(df)
    processor = RealTimeCSVProcessor(df_encoded)
    stabilized = processor.run()
    df_final = remap_encoded_ids(stabilized)
    if output_path is not None:
        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        df_final.to_csv(dest, index=False)
    return df_final
