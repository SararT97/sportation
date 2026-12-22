"""Tactical football visualizations rendered cleanly onto a FIFA 105m x 68m vector pitch."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Dict, Optional, Tuple

import matplotlib

matplotlib.use("Agg")  # Headless-safe backend for CLI, FastAPI, and Docker

import matplotlib.patches as patches
import matplotlib.patheffects as path_effects
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator

from .config import BALL_TRACKER_ID, PITCH_LENGTH_CM, PITCH_WIDTH_CM
from .events import parse_position_tuple

BG_DARK = "#0F172A"
PITCH_GREEN = "#14532D"
PITCH_STRIPE = "#166534"
LINE_COLOR = "#E2E8F0"
TEXT_COLOR = "#F8FAFC"


def draw_pitch_axes(
    ax: plt.Axes,
    length: float = PITCH_LENGTH_CM,
    width: float = PITCH_WIDTH_CM,
    pitch_color: str = PITCH_GREEN,
    stripe_color: str = PITCH_STRIPE,
    line_color: str = LINE_COLOR,
) -> plt.Axes:
    """Draw a high-resolution FIFA 10500 x 6800 cm football pitch on a Matplotlib Axes."""
    ax.set_facecolor(pitch_color)

    # Alternating subtle turf stripes
    n_stripes = 10
    stripe_w = length / n_stripes
    for i in range(n_stripes):
        if i % 2 == 0:
            ax.add_patch(
                patches.Rectangle(
                    (i * stripe_w, 0),
                    stripe_w,
                    width,
                    facecolor=stripe_color,
                    edgecolor="none",
                    zorder=0,
                )
            )

    lw = 1.6
    # Outer boundary & halfway line
    ax.add_patch(
        patches.Rectangle((0, 0), length, width, fill=False, edgecolor=line_color, lw=lw, zorder=1)
    )
    ax.plot([length / 2, length / 2], [0, width], color=line_color, lw=lw, zorder=1)

    # Center circle & kickoff spot
    ax.add_patch(
        patches.Circle((length / 2, width / 2), 915, fill=False, edgecolor=line_color, lw=lw, zorder=1)
    )
    ax.scatter([length / 2], [width / 2], color=line_color, s=18, zorder=2)

    # Penalty areas (16.5m x 40.32m) and 6-yard boxes (5.5m x 18.32m)
    pen_l, pen_w = 1650.0, 4032.0
    box_l, box_w = 550.0, 1832.0
    pen_y = (width - pen_w) / 2.0
    box_y = (width - box_w) / 2.0

    for x0, x_box, spot_x in (
        (0.0, 0.0, 1100.0),
        (length - pen_l, length - box_l, length - 1100.0),
    ):
        ax.add_patch(
            patches.Rectangle((x0, pen_y), pen_l, pen_w, fill=False, edgecolor=line_color, lw=lw, zorder=1)
        )
        ax.add_patch(
            patches.Rectangle((x_box, box_y), box_l, box_w, fill=False, edgecolor=line_color, lw=lw, zorder=1)
        )
        ax.scatter([spot_x], [width / 2], color=line_color, s=16, zorder=2)

    # Penalty arcs
    ax.add_patch(
        patches.Arc((1100.0, width / 2), 1830, 1830, theta1=308, theta2=52, edgecolor=line_color, lw=lw, zorder=1)
    )
    ax.add_patch(
        patches.Arc(
            (length - 1100.0, width / 2), 1830, 1830, theta1=128, theta2=232, edgecolor=line_color, lw=lw, zorder=1
        )
    )

    ax.set_xlim(-250, length + 250)
    ax.set_ylim(-250, width + 250)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    return ax


def _style_dark_figure(fig: plt.Figure, ax: plt.Axes) -> None:
    fig.patch.set_facecolor(BG_DARK)
    ax.set_facecolor("#1E293B")
    ax.tick_params(colors=TEXT_COLOR)
    ax.xaxis.label.set_color(TEXT_COLOR)
    ax.yaxis.label.set_color(TEXT_COLOR)
    ax.title.set_color(TEXT_COLOR)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("bottom", "left"):
        ax.spines[spine].set_color("#475569")


def _plot_kde_or_hist(
    ax: plt.Axes,
    x: np.ndarray,
    y: np.ndarray,
    cmap: str = "coolwarm",
    alpha: float = 0.65,
    cbar: bool = True,
    pitch_length_cm: float = PITCH_LENGTH_CM,
    pitch_width_cm: float = PITCH_WIDTH_CM,
) -> None:
    """Plot smooth KDE heatmap via seaborn, falling back to 2D histogram on sparse data."""
    if len(x) < 5 or np.std(x) < 1e-3 or np.std(y) < 1e-3:
        ax.scatter(x, y, c="#FACC15", s=45, alpha=0.85, zorder=4)
        return
    try:
        import seaborn as sns

        sns.kdeplot(
            x=x,
            y=y,
            cmap=cmap,
            fill=True,
            thresh=0.05,
            bw_adjust=0.6,
            alpha=alpha,
            levels=40,
            ax=ax,
            cbar=cbar,
            cbar_kws={"shrink": 0.7, "ticks": [], "label": ""} if cbar else None,
            zorder=3,
        )
    except Exception:
        hist, xedges, yedges = np.histogram2d(
            x, y, bins=(24, 16), range=[[0, pitch_length_cm], [0, pitch_width_cm]]
        )
        ax.imshow(
            hist.T,
            origin="lower",
            extent=[0, pitch_length_cm, 0, pitch_width_cm],
            cmap=cmap,
            alpha=alpha,
            aspect="equal",
            zorder=3,
        )


def plot_team_heatmap(
    df: pd.DataFrame,
    team_id: int,
    save_dir: str | Path,
    team_name: Optional[str] = None,
    stride: int = 10,
    pitch_length_cm: float = PITCH_LENGTH_CM,
    pitch_width_cm: float = PITCH_WIDTH_CM,
) -> Optional[Path]:
    """Generate a high-resolution aligned team heatmap on the 2D pitch."""
    save_path_dir = Path(save_dir)
    save_path_dir.mkdir(parents=True, exist_ok=True)

    clean = df.dropna(subset=["position_x", "position_y", "team_id"])
    team_df = clean[(clean["team_id"] == team_id) & (clean["tracker_id"] > 0)]
    if team_df.empty:
        return None

    sampled = team_df.iloc[:: max(1, int(stride))] if len(team_df) > 200 else team_df
    x = np.clip(sampled["position_x"].to_numpy(dtype=float), 0, pitch_length_cm)
    y = np.clip(sampled["position_y"].to_numpy(dtype=float), 0, pitch_width_cm)

    fig, ax = plt.subplots(figsize=(10.5, 6.8), dpi=180)
    fig.patch.set_facecolor(BG_DARK)
    draw_pitch_axes(ax, length=pitch_length_cm, width=pitch_width_cm)
    _plot_kde_or_hist(
        ax, x, y,
        cmap="coolwarm" if team_id == 0 else "magma",
        alpha=0.65,
        cbar=True,
        pitch_length_cm=pitch_length_cm,
        pitch_width_cm=pitch_width_cm,
    )

    title_team = team_name or (f"Team {int(team_id)}")
    ax.set_title(f"{title_team} — Spatial Heatmap", color=TEXT_COLOR, fontsize=14, fontweight="bold", pad=10)
    plt.tight_layout()

    out_file = save_path_dir / f"heatmap_team_{int(team_id)}.png"
    plt.savefig(out_file, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return out_file


def plot_four_featured_players(
    df: pd.DataFrame,
    save_dir: str | Path,
    team_0_name: str = "Team A",
    team_1_name: str = "Team B",
    stride: int = 5,
    pitch_length_cm: float = PITCH_LENGTH_CM,
    pitch_width_cm: float = PITCH_WIDTH_CM,
) -> Optional[Path]:
    """Render a 2x2 heatmap grid for the top 2 most-tracked players from each team."""
    valid_df = df.dropna(subset=["position_x", "position_y", "team_id"])
    valid_df = valid_df[valid_df["tracker_id"] > 0]

    top_t0 = [(0, int(pid)) for pid in valid_df[valid_df["team_id"] == 0]["tracker_id"].value_counts().head(2).index]
    top_t1 = [(1, int(pid)) for pid in valid_df[valid_df["team_id"] == 1]["tracker_id"].value_counts().head(2).index]
    targets = top_t0 + top_t1
    if len(targets) < 2:
        return None

    fig, axes = plt.subplots(2, 2, figsize=(13, 8.6), dpi=160)
    fig.patch.set_facecolor(BG_DARK)
    axes_flat = axes.flatten()

    for idx, ax in enumerate(axes_flat):
        draw_pitch_axes(ax, length=pitch_length_cm, width=pitch_width_cm)
        if idx >= len(targets):
            ax.set_visible(False)
            continue
        team_id, pid = targets[idx]
        p_df = valid_df[(valid_df["team_id"] == team_id) & (valid_df["tracker_id"] == pid)]
        sampled = p_df.iloc[:: max(1, int(stride))] if len(p_df) > 150 else p_df
        x = np.clip(sampled["position_x"].to_numpy(dtype=float), 0, pitch_length_cm)
        y = np.clip(sampled["position_y"].to_numpy(dtype=float), 0, pitch_width_cm)
        _plot_kde_or_hist(
            ax, x, y,
            cmap="coolwarm" if team_id == 0 else "viridis",
            alpha=0.7,
            cbar=False,
            pitch_length_cm=pitch_length_cm,
            pitch_width_cm=pitch_width_cm,
        )
        t_label = team_0_name if team_id == 0 else team_1_name
        ax.set_title(f"{t_label} — Player #{pid}", color=TEXT_COLOR, fontsize=11, fontweight="bold")

    fig.suptitle("Featured Players — Individual Heatmaps", color=TEXT_COLOR, fontsize=15, fontweight="bold")
    plt.tight_layout()
    out_dir = Path(save_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "comparison_top_4_players.png"
    plt.savefig(out_file, dpi=160, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return out_file


def plot_team_passes(
    pass_coords_df: pd.DataFrame,
    team_id: int,
    save_dir: str | Path,
    team_name: Optional[str] = None,
    color: str = "#38BDF8",
    pitch_length_cm: float = PITCH_LENGTH_CM,
    pitch_width_cm: float = PITCH_WIDTH_CM,
) -> Optional[Path]:
    """Plot all detected passes for a team on the 2D pitch (green=successful, amber=turnover)."""
    if pass_coords_df.empty:
        return None
    team_passes = pass_coords_df[pass_coords_df["from_team"] == team_id]
    if team_passes.empty:
        return None

    fig, ax = plt.subplots(figsize=(10.5, 6.8), dpi=180)
    fig.patch.set_facecolor(BG_DARK)
    draw_pitch_axes(ax, length=pitch_length_cm, width=pitch_width_cm)

    ok_count = 0
    for row in team_passes.itertuples(index=False):
        p_from = parse_position_tuple(row.from_position)
        p_to = parse_position_tuple(row.to_position)
        if p_from is None or p_to is None:
            continue
        ok = bool(row.successful)
        if ok:
            ok_count += 1
        arrow_color = color if ok else "#F59E0B"
        ax.annotate(
            "",
            xy=p_to,
            xytext=p_from,
            arrowprops=dict(arrowstyle="->", color=arrow_color, lw=1.8 if ok else 1.2, alpha=0.85),
            zorder=4,
        )
        ax.scatter([p_from[0]], [p_from[1]], color="white", edgecolors=arrow_color, s=110, zorder=5)
        ax.text(
            p_from[0], p_from[1], str(int(row.from_player)),
            color="#0F172A", ha="center", va="center", fontsize=7, fontweight="bold", zorder=6
        )

    title_team = team_name or f"Team {int(team_id)}"
    acc = (ok_count / len(team_passes) * 100.0) if len(team_passes) else 0.0
    ax.set_title(
        f"{title_team} — Pass Map ({ok_count}/{len(team_passes)} successful, {acc:.1f}%)",
        color=TEXT_COLOR,
        fontsize=13,
        fontweight="bold",
        pad=10,
    )
    plt.tight_layout()
    out_dir = Path(save_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"passes_team_{int(team_id)}.png"
    plt.savefig(out_file, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return out_file


def plot_passing_network(
    df: pd.DataFrame,
    pass_coords_df: pd.DataFrame,
    team_id: int,
    save_dir: str | Path,
    team_name: Optional[str] = None,
    team_color: str = "#38BDF8",
    pitch_length_cm: float = PITCH_LENGTH_CM,
    pitch_width_cm: float = PITCH_WIDTH_CM,
) -> Optional[Path]:
    """Plot a team's passing network at each player's average 2D position."""
    clean = df.dropna(subset=["position_x", "position_y", "team_id"])
    team_df = clean[(clean["team_id"] == team_id) & (clean["tracker_id"] > 0)]
    if team_df.empty:
        return None

    top_ids = team_df["tracker_id"].value_counts().nlargest(11).index.tolist()
    team_df = team_df[team_df["tracker_id"].isin(top_ids)]
    avg_pos = team_df.groupby("tracker_id")[["position_x", "position_y"]].mean()

    pass_counts: Counter[Tuple[int, int]] = Counter()
    in_degree: Counter[int] = Counter()
    if not pass_coords_df.empty:
        succ = pass_coords_df[
            (pass_coords_df["from_team"] == team_id)
            & (pass_coords_df["to_team"] == team_id)
            & (pass_coords_df["successful"] == True)  # noqa: E712
        ]
        for row in succ.itertuples(index=False):
            fp, tp = int(row.from_player), int(row.to_player)
            if fp in avg_pos.index and tp in avg_pos.index and fp != tp:
                pass_counts[(fp, tp)] += 1
                in_degree[tp] += 1

    fig, ax = plt.subplots(figsize=(10.5, 6.8), dpi=180)
    fig.patch.set_facecolor(BG_DARK)
    draw_pitch_axes(ax, length=pitch_length_cm, width=pitch_width_cm)

    max_in = max(in_degree.values()) if in_degree else 1
    max_pair = max(pass_counts.values()) if pass_counts else 1

    for (fp, tp), count in pass_counts.items():
        start = avg_pos.loc[fp].to_numpy(dtype=float)
        end = avg_pos.loc[tp].to_numpy(dtype=float)
        vec = end - start
        dist = float(np.linalg.norm(vec))
        if dist < 50.0:
            continue
        unit = vec / dist
        s_off = start + unit * 260.0
        e_off = end - unit * 260.0
        lw = 1.2 + 4.0 * (count / max_pair)
        ax.annotate(
            "",
            xy=(e_off[0], e_off[1]),
            xytext=(s_off[0], s_off[1]),
            arrowprops=dict(arrowstyle="-|>", color="#F8FAFC", lw=lw, alpha=0.75),
            zorder=4,
        )
        mid = (s_off + e_off) * 0.5
        txt = ax.text(
            mid[0], mid[1], str(count),
            color="#F8FAFC", fontsize=9, fontweight="bold", ha="center", va="center", zorder=7
        )
        txt.set_path_effects(
            [path_effects.Stroke(linewidth=2.2, foreground="#0F172A"), path_effects.Normal()]
        )

    for pid, row in avg_pos.iterrows():
        x, y = float(row["position_x"]), float(row["position_y"])
        radius = 220.0 + 180.0 * (in_degree.get(int(pid), 0) / max(1, max_in))
        ax.add_patch(
            patches.Circle((x, y), radius=radius, edgecolor=team_color, facecolor="#0F172A", lw=2.5, zorder=5)
        )
        ax.text(
            x, y, str(int(pid)),
            color="#F8FAFC", fontsize=10, fontweight="bold", ha="center", va="center", zorder=6
        )

    title_team = team_name or f"Team {int(team_id)}"
    ax.set_title(
        f"{title_team} — Passing Network ({len(avg_pos)} Players)",
        color=TEXT_COLOR,
        fontsize=13,
        fontweight="bold",
        pad=10,
    )
    plt.tight_layout()
    out_dir = Path(save_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"passing_network_team_{int(team_id)}.png"
    plt.savefig(out_file, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return out_file


def plot_average_positions(
    df: pd.DataFrame,
    save_dir: str | Path,
    team_0_name: str = "Team A",
    team_1_name: str = "Team B",
    team_0_color: str = "#38BDF8",
    team_1_color: str = "#EF4444",
    expansion_factor: float = 1.0,
    pitch_length_cm: float = PITCH_LENGTH_CM,
    pitch_width_cm: float = PITCH_WIDTH_CM,
) -> Optional[Path]:
    """Plot combined average 2D formation positions for both teams on the pitch."""
    clean = df.dropna(subset=["position_x", "position_y", "team_id"])
    clean = clean[(clean["team_id"].isin([0, 1])) & (clean["tracker_id"] > 0)]
    if clean.empty:
        return None

    fig, ax = plt.subplots(figsize=(10.5, 6.8), dpi=180)
    fig.patch.set_facecolor(BG_DARK)
    draw_pitch_axes(ax, length=pitch_length_cm, width=pitch_width_cm)

    cx, cy = pitch_length_cm * 0.5, pitch_width_cm * 0.5

    for team_id, label, color in (
        (0, team_0_name, team_0_color),
        (1, team_1_name, team_1_color),
    ):
        t_df = clean[clean["team_id"] == team_id]
        if t_df.empty:
            continue
        avg = t_df.groupby("tracker_id")[["position_x", "position_y"]].mean()
        xs = np.clip(cx + (avg["position_x"] - cx) * expansion_factor, 200, pitch_length_cm - 200)
        ys = np.clip(cy + (avg["position_y"] - cy) * expansion_factor, 200, pitch_width_cm - 200)

        ax.scatter(xs, ys, c=color, s=360, edgecolors="white", linewidth=2.0, label=label, zorder=5)
        for pid, x, y in zip(avg.index, xs, ys):
            ax.text(
                x, y, str(int(pid)),
                color="white", fontsize=9, fontweight="bold", ha="center", va="center", zorder=6
            )

    ax.legend(facecolor="#1E293B", edgecolor="#475569", labelcolor=TEXT_COLOR, loc="upper right")
    ax.set_title("Average Player Positions (Both Teams)", color=TEXT_COLOR, fontsize=13, fontweight="bold", pad=10)
    plt.tight_layout()
    out_dir = Path(save_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "average_positions.png"
    plt.savefig(out_file, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return out_file


def plot_running_distances(
    running_df: pd.DataFrame,
    save_dir: str | Path,
    team_0_name: str = "Team A",
    team_1_name: str = "Team B",
    team_0_color: str = "#38BDF8",
    team_1_color: str = "#EF4444",
) -> Tuple[Optional[Path], Optional[Path]]:
    """Generate per-player running distance bar chart and per-team total comparison chart."""
    players = running_df[(running_df["id"] != BALL_TRACKER_ID) & (running_df["team_id"].isin([0, 1]))].copy()
    if players.empty:
        return None, None

    out_dir = Path(save_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1) Per-player bar chart (top 22 players)
    top_players = players.sort_values("running_distance", ascending=False).head(22)
    labels = [
        f"{'A' if r.team_id == 0 else 'B'}-#{int(r.id)}" for r in top_players.itertuples(index=False)
    ]
    colors = [team_0_color if r.team_id == 0 else team_1_color for r in top_players.itertuples(index=False)]

    fig, ax = plt.subplots(figsize=(11, 5.2), dpi=160)
    _style_dark_figure(fig, ax)
    ax.bar(labels, top_players["running_distance"], color=colors, edgecolor="#0F172A", linewidth=0.8)
    ax.set_ylabel("Running Distance (m)", fontweight="bold")
    ax.set_xlabel("Player", fontweight="bold")
    ax.set_title("Running Distance per Player", fontsize=13, fontweight="bold", pad=10)
    ax.grid(axis="y", linestyle="--", alpha=0.3, color="#94A3B8")
    ax.tick_params(axis="x", rotation=45)
    ax.legend(
        handles=[
            Patch(facecolor=team_0_color, label=team_0_name),
            Patch(facecolor=team_1_color, label=team_1_name),
        ],
        facecolor="#1E293B",
        edgecolor="#475569",
        labelcolor=TEXT_COLOR,
    )
    plt.tight_layout()
    bar_path = out_dir / "running_distances.png"
    plt.savefig(bar_path, dpi=160, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    # 2) Per-team total distance comparison
    t0_sum = float(players[players["team_id"] == 0]["running_distance"].sum())
    t1_sum = float(players[players["team_id"] == 1]["running_distance"].sum())
    pie_path: Optional[Path] = None
    if t0_sum + t1_sum > 0:
        fig2, ax2 = plt.subplots(figsize=(6.5, 5.2), dpi=160)
        fig2.patch.set_facecolor(BG_DARK)
        ax2.set_facecolor(BG_DARK)
        wedges, texts, autotexts = ax2.pie(
            [t0_sum, t1_sum],
            labels=[f"{team_0_name}\n({t0_sum:.0f} m)", f"{team_1_name}\n({t1_sum:.0f} m)"],
            autopct="%1.1f%%",
            colors=[team_0_color, team_1_color],
            startangle=90,
            wedgeprops=dict(edgecolor=BG_DARK, linewidth=2),
            textprops=dict(color=TEXT_COLOR, fontsize=10, fontweight="bold"),
        )
        ax2.set_title("Total Team Running Distance Share", color=TEXT_COLOR, fontsize=13, fontweight="bold")
        plt.tight_layout()
        pie_path = out_dir / "running_distance_by_team.png"
        plt.savefig(pie_path, dpi=160, bbox_inches="tight", facecolor=fig2.get_facecolor())
        plt.close(fig2)

    return bar_path, pie_path


def plot_pass_zone_distribution(
    zone_counts: pd.DataFrame,
    save_dir: str | Path,
    team_0_name: str = "Team A",
    team_1_name: str = "Team B",
    team_0_color: str = "#38BDF8",
    team_1_color: str = "#EF4444",
) -> Optional[Path]:
    """Plot successful pass counts by defensive, middle, and attacking pitch thirds."""
    if zone_counts.empty:
        return None
    zones = ["defensive", "middle", "attacking"]
    t0 = [int(zone_counts.loc[0, z]) if (0 in zone_counts.index and z in zone_counts.columns) else 0 for z in zones]
    t1 = [int(zone_counts.loc[1, z]) if (1 in zone_counts.index and z in zone_counts.columns) else 0 for z in zones]

    x = np.arange(len(zones))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=160)
    _style_dark_figure(fig, ax)
    ax.bar(x - width / 2, t0, width, label=team_0_name, color=team_0_color)
    ax.bar(x + width / 2, t1, width, label=team_1_name, color=team_1_color)
    ax.set_ylabel("Successful Passes", fontweight="bold")
    ax.set_title("Successful Pass Distribution by Pitch Third", fontsize=13, fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels(["Defensive Third", "Middle Third", "Attacking Third"])
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", linestyle="--", alpha=0.3, color="#94A3B8")
    ax.legend(facecolor="#1E293B", edgecolor="#475569", labelcolor=TEXT_COLOR)
    plt.tight_layout()

    out_dir = Path(save_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "pass_zone_distribution.png"
    plt.savefig(out_file, dpi=160, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return out_file


def plot_player_metric_bars(
    player_stats_df: pd.DataFrame,
    save_dir: str | Path,
    team_0_name: str = "Team A",
    team_1_name: str = "Team B",
    team_0_color: str = "#38BDF8",
    team_1_color: str = "#EF4444",
) -> Dict[str, Path]:
    """Generate per-team player pass accuracy and ball gain/loss comparison bar charts."""
    generated: Dict[str, Path] = {}
    if player_stats_df.empty:
        return generated

    out_dir = Path(save_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for team_id, t_name, color in ((0, team_0_name, team_0_color), (1, team_1_name, team_1_color)):
        t_df = player_stats_df[player_stats_df["team_id"] == team_id].copy()
        if t_df.empty:
            continue

        # Pass accuracy chart
        acc_df = t_df.sort_values("pass_accuracy_pct", ascending=False)
        fig, ax = plt.subplots(figsize=(8.5, 4.5), dpi=160)
        _style_dark_figure(fig, ax)
        ax.bar(acc_df["player_id"].astype(str), acc_df["pass_accuracy_pct"], color=color)
        ax.set_ylim(0, 105)
        ax.set_xlabel("Player ID")
        ax.set_ylabel("Pass Accuracy (%)")
        ax.set_title(f"{t_name} — Player Pass Accuracy (%)", fontsize=12, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.3, color="#94A3B8")
        plt.tight_layout()
        p_acc = out_dir / f"team_{team_id}_pass_accuracy.png"
        plt.savefig(p_acc, dpi=160, bbox_inches="tight", facecolor=fig.get_facecolor())
        plt.close(fig)
        generated[f"team_{team_id}_pass_accuracy"] = p_acc

        # Gain - Loss differential chart
        diff_df = t_df.sort_values("gain_loss_diff", ascending=False)
        fig2, ax2 = plt.subplots(figsize=(8.5, 4.5), dpi=160)
        _style_dark_figure(fig2, ax2)
        bar_colors = ["#22C55E" if v >= 0 else "#F43F5E" for v in diff_df["gain_loss_diff"]]
        ax2.bar(diff_df["player_id"].astype(str), diff_df["gain_loss_diff"], color=bar_colors)
        ax2.axhline(0, color="#CBD5E1", linestyle="--", linewidth=1)
        ax2.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax2.set_xlabel("Player ID")
        ax2.set_ylabel("Ball Gains - Ball Losses")
        ax2.set_title(f"{t_name} — Ball Recovery Differential (Gain - Loss)", fontsize=12, fontweight="bold")
        ax2.grid(axis="y", linestyle="--", alpha=0.3, color="#94A3B8")
        plt.tight_layout()
        p_diff = out_dir / f"team_{team_id}_gain_loss_diff.png"
        plt.savefig(p_diff, dpi=160, bbox_inches="tight", facecolor=fig2.get_facecolor())
        plt.close(fig2)
        generated[f"team_{team_id}_gain_loss_diff"] = p_diff

    return generated


def plot_defensive_transition_shape(
    df: pd.DataFrame,
    possession_df: pd.DataFrame,
    team_id: int,
    wait_frames: int,
    save_dir: str | Path,
    team_name: Optional[str] = None,
    team_color: str = "#38BDF8",
    opponent_color: str = "#EF4444",
    pitch_length_cm: float = PITCH_LENGTH_CM,
    pitch_width_cm: float = PITCH_WIDTH_CM,
) -> Optional[Path]:
    """Snapshot a team's defensive shape `wait_frames` after their first possession turnover."""
    if possession_df.empty:
        return None

    prev_team: Optional[int] = None
    snapshot_frame: Optional[int] = None
    for row in possession_df.sort_values("frame").itertuples(index=False):
        curr_team = int(row.team_id)
        if prev_team is not None and curr_team != prev_team and prev_team == team_id:
            snapshot_frame = int(row.frame) + int(wait_frames)
            break
        prev_team = curr_team

    if snapshot_frame is None:
        return None

    available_frames = sorted(df["frame"].dropna().unique())
    if not available_frames:
        return None
    # Snap to nearest available frame if exact wait_frames exceeds recording length
    nearest_frame = min(available_frames, key=lambda f: abs(int(f) - snapshot_frame))
    frame_df = df[df["frame"] == nearest_frame].dropna(subset=["position_x", "position_y"])

    team_rows = frame_df[(frame_df["team_id"] == team_id) & (frame_df["tracker_id"] > 0)]
    opp_rows = frame_df[(frame_df["team_id"] == (1 - team_id)) & (frame_df["tracker_id"] > 0)]
    ball_rows = frame_df[frame_df["tracker_id"] == BALL_TRACKER_ID]
    if team_rows.empty:
        return None

    fig, ax = plt.subplots(figsize=(10.5, 6.8), dpi=180)
    fig.patch.set_facecolor(BG_DARK)
    draw_pitch_axes(ax, length=pitch_length_cm, width=pitch_width_cm)

    if not opp_rows.empty:
        ax.scatter(
            opp_rows["position_x"], opp_rows["position_y"],
            c=opponent_color, s=160, edgecolors="white", alpha=0.55, zorder=4, label="Opponent"
        )

    ax.scatter(
        team_rows["position_x"], team_rows["position_y"],
        c=team_color, s=320, edgecolors="white", linewidth=2, zorder=5, label=team_name or f"Team {team_id}"
    )
    for row in team_rows.itertuples(index=False):
        ax.text(
            row.position_x, row.position_y, str(int(row.tracker_id)),
            color="white", fontsize=8.5, fontweight="bold", ha="center", va="center", zorder=6
        )

    if not ball_rows.empty:
        bx, by = float(ball_rows.iloc[0]["position_x"]), float(ball_rows.iloc[0]["position_y"])
        ax.scatter([bx], [by], c="#FACC15", s=160, edgecolors="#0F172A", linewidth=1.8, zorder=7, label="Ball")

    title_team = team_name or f"Team {int(team_id)}"
    ax.set_title(
        f"{title_team} — Defensive Transition Shape (Frame {int(nearest_frame)})",
        color=TEXT_COLOR,
        fontsize=13,
        fontweight="bold",
        pad=10,
    )
    ax.legend(facecolor="#1E293B", edgecolor="#475569", labelcolor=TEXT_COLOR, loc="upper right")
    plt.tight_layout()

    out_dir = Path(save_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"defensive_transition_team_{int(team_id)}.png"
    plt.savefig(out_file, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return out_file
