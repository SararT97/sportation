"""Command-line interface for Sportation ML & Tactical Analytics."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional

from .config import MLPipelineOptions
from .pipeline import analyze_match_csv
from .rag import answer_match_question_llm
from .sample_data import generate_sample_match_csv


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sportation-ml",
        description="Sportation ML — Football Tracking Analytics & Tactical Visualizations CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # --- analyze ---
    p_an = sub.add_parser("analyze", help="Analyze a CV tracking CSV and generate metrics + charts.")
    p_an.add_argument("--csv", required=True, type=Path, help="Input tracking CSV path.")
    p_an.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs/ml_run"),
        help="Output directory for CSVs, charts, and match_summary.json.",
    )
    p_an.add_argument("--fps", type=float, default=25.0, help="Video frame rate (default: 25).")
    p_an.add_argument("--team0", default="Team A", help="Display name for Team 0.")
    p_an.add_argument("--team1", default="Team B", help="Display name for Team 1.")
    p_an.add_argument("--stabilize-ids", action="store_true", help="Run post-hoc ID stabilization.")
    p_an.add_argument("--no-smooth", action="store_true", help="Disable trajectory smoothing.")
    p_an.add_argument("--no-charts", action="store_true", help="Skip PNG chart generation.")

    # --- demo ---
    p_demo = sub.add_parser("demo", help="Generate a synthetic sample match CSV and run full ML analytics.")
    p_demo.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs/ml_demo"),
        help="Directory to write sample CSV and analytics outputs.",
    )
    p_demo.add_argument("--frames", type=int, default=600, help="Synthetic frame count (default: 600).")

    # --- ask ---
    p_ask = sub.add_parser("ask", help="Ask a tactical question about an analyzed match_summary.json.")
    p_ask.add_argument("--summary", required=True, type=Path, help="Path to match_summary.json.")
    p_ask.add_argument("--question", required=True, help="Tactical question to answer.")
    p_ask.add_argument(
        "--provider",
        default="auto",
        choices=["auto", "local", "gemini", "openai"],
        help="Q&A backend (auto uses GEMINI_API_KEY / OPENAI_API_KEY if set, else offline local).",
    )

    return parser


def _cmd_analyze(args: argparse.Namespace) -> int:
    options = MLPipelineOptions(
        fps=args.fps,
        run_id_stabilization=args.stabilize_ids,
        smooth_trajectories=not args.no_smooth,
        generate_charts=not args.no_charts,
        team_0_name=args.team0,
        team_1_name=args.team1,
    )
    res = analyze_match_csv(
        csv_path=args.csv,
        output_dir=args.output_dir,
        options=options,
        progress_callback=lambda st, cur, tot, msg: print(f"[{st}] ({cur}/{tot}) {msg}"),
    )
    print(f"\nDone in {res.elapsed_seconds:.2f}s!")
    print(f"  Summary JSON : {res.summary_json}")
    print(f"  Charts saved : {len(res.charts)}")
    print(f"  Data CSVs    : {len(res.data_files)}")
    return 0


def _cmd_demo(args: argparse.Namespace) -> int:
    out_dir = Path(args.output_dir)
    sample_csv = out_dir / "sample_match_tracking.csv"
    print(f"Generating synthetic sample match ({args.frames} frames) -> {sample_csv}")
    generate_sample_match_csv(sample_csv, num_frames=args.frames)
    res = analyze_match_csv(
        csv_path=sample_csv,
        output_dir=out_dir,
        progress_callback=lambda st, cur, tot, msg: print(f"[{st}] ({cur}/{tot}) {msg}"),
    )
    print(f"\nDemo analysis complete in {res.elapsed_seconds:.2f}s -> {res.summary_json}")
    return 0


def _cmd_ask(args: argparse.Namespace) -> int:
    summary = json.loads(Path(args.summary).read_text(encoding="utf-8"))
    answer = answer_match_question_llm(args.question, summary, provider=args.provider)
    print(answer)
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "analyze":
        return _cmd_analyze(args)
    if args.command == "demo":
        return _cmd_demo(args)
    if args.command == "ask":
        return _cmd_ask(args)
    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
