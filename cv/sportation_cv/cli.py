"""Command-line interface for Sportation CV."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from .config import Mode, ModelPaths, PipelineOptions, resolve_device
from .export import export_all_models
from .models import DEFAULT_RELEASE_BASE_URL, check_models, download_default_models
from .pipeline import analyze_video


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sportation-cv",
        description="Sportation Computer Vision — Football Video Analysis CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # --- analyze ---
    p_analyze = sub.add_parser("analyze", help="Run CV tracking & analysis on a match video.")
    p_analyze.add_argument("--video", required=True, type=Path, help="Input match video path (.mp4).")
    p_analyze.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs/cv_run"),
        help="Directory where annotated video and tracking CSV will be saved.",
    )
    p_analyze.add_argument("--models-dir", type=Path, default=None, help="Directory with YOLO .pt models.")
    p_analyze.add_argument("--player-model", type=Path, default=None, help="Custom player YOLO .pt path.")
    p_analyze.add_argument("--pitch-model", type=Path, default=None, help="Custom pitch keypoint YOLO .pt path.")
    p_analyze.add_argument("--ball-model", type=Path, default=None, help="Custom ball YOLO .pt path.")
    p_analyze.add_argument("--device", default="auto", help="Compute device: auto, cuda, mps, or cpu.")
    p_analyze.add_argument("--stride", type=int, default=1, help="Process every N-th frame (default: 1).")
    p_analyze.add_argument("--start-sec", type=float, default=0.0, help="Start time in seconds (default: 0).")
    p_analyze.add_argument("--end-sec", type=float, default=None, help="Optional end time in seconds.")
    p_analyze.add_argument("--crop-stride", type=int, default=60, help="Frame stride for team clustering crops.")
    p_analyze.add_argument("--no-ball", action="store_true", help="Disable ball detection & tracking.")
    p_analyze.add_argument("--no-homography", action="store_true", help="Disable pitch homography projection.")
    p_analyze.add_argument("--no-radar", action="store_true", help="Disable 2D tactical radar overlay.")
    p_analyze.add_argument("--no-video", action="store_true", help="Skip saving annotated video (CSV only).")
    p_analyze.add_argument("--no-csv", action="store_true", help="Skip saving tracking CSV.")
    p_analyze.add_argument("--no-stable-ids", action="store_true", help="Use raw ByteTrack IDs instead of 1..12 jersey IDs.")

    # --- check-models ---
    p_check = sub.add_parser("check-models", help="Verify local YOLO model weights and device.")
    p_check.add_argument("--models-dir", type=Path, default=None, help="Directory to inspect.")

    # --- download-models ---
    p_dl = sub.add_parser("download-models", help="Download Sportation YOLO weights from GitHub Releases.")
    p_dl.add_argument(
        "--models-dir",
        type=Path,
        default=Path("cv/models"),
        help="Destination folder for downloaded .pt files.",
    )
    p_dl.add_argument(
        "--base-url",
        default=DEFAULT_RELEASE_BASE_URL,
        help="Base HTTPS URL hosting the release assets.",
    )
    p_dl.add_argument("--overwrite", action="store_true", help="Overwrite existing local model files.")

    # --- export-models ---
    p_exp = sub.add_parser(
        "export-models",
        help="Compile local YOLO .pt models to hardware-accelerated TensorRT (.engine) or ONNX.",
    )
    p_exp.add_argument(
        "--models-dir",
        type=Path,
        default=Path("cv/models"),
        help="Folder containing player/pitch/ball .pt weights.",
    )
    p_exp.add_argument(
        "--format",
        choices=("engine", "onnx"),
        default="engine",
        help="Target format: 'engine' (NVIDIA TensorRT FP16) or 'onnx'.",
    )
    p_exp.add_argument("--fp32", action="store_true", help="Export in FP32 instead of FP16.")
    p_exp.add_argument("--overwrite", action="store_true", help="Rebuild existing exported files.")
    p_exp.add_argument("--keep-onnx", action="store_true", help="Keep intermediate .onnx files after TensorRT build.")

    return parser


def _cmd_check_models(args: argparse.Namespace) -> int:
    paths = ModelPaths.from_env(args.models_dir)
    statuses = check_models(paths)
    print(f"Resolved compute device: {resolve_device('auto')}")
    print("Model weights status:")
    all_required_ok = True
    for st in statuses:
        state = f"OK ({st.size_mb:.1f} MB)" if st.exists else "MISSING"
        trt_tag = " [TensorRT .engine READY]" if st.engine_exists else ""
        req_tag = "required" if st.required else "optional"
        print(f"  - [{st.role:6s}] ({req_tag:8s}): {state}{trt_tag} -> {st.path}")
        if st.required and not st.exists:
            all_required_ok = False
    return 0 if all_required_ok else 1


def _cmd_export_models(args: argparse.Namespace) -> int:
    try:
        outputs = export_all_models(
            models_dir=args.models_dir,
            fmt=args.format,
            half=not args.fp32,
            overwrite=args.overwrite,
            keep_onnx=args.keep_onnx,
        )
        if not outputs:
            print("No .pt model weights found to export.", file=sys.stderr)
            return 1
        for role, out_path in outputs.items():
            size_mb = out_path.stat().st_size / (1024 * 1024)
            print(f"Exported [{role}]: {out_path} ({size_mb:.1f} MB)")
        return 0
    except Exception as exc:
        print(f"Model export failed: {exc}", file=sys.stderr)
        return 1


def _cmd_download_models(args: argparse.Namespace) -> int:
    def _cb(role: str, downloaded: int, total: int) -> None:
        if total > 0:
            pct = (downloaded / total) * 100.0
            print(f"\rDownloading {role}: {pct:5.1f}% ({downloaded / 1e6:.1f}/{total / 1e6:.1f} MB)", end="", flush=True)

    try:
        results = download_default_models(
            target_dir=args.models_dir,
            base_url=args.base_url,
            overwrite=args.overwrite,
            progress_callback=_cb,
        )
        print()
        for role, path in results.items():
            print(f"Ready [{role}]: {path}")
        return 0
    except Exception as exc:
        print(f"\nModel download failed: {exc}", file=sys.stderr)
        return 1


def _cmd_analyze(args: argparse.Namespace) -> int:
    paths = ModelPaths.from_env(args.models_dir)
    if args.player_model is not None:
        paths.player_model = args.player_model
    if args.pitch_model is not None:
        paths.pitch_model = args.pitch_model
    if args.ball_model is not None:
        paths.ball_model = args.ball_model

    options = PipelineOptions(
        ball_detection=not args.no_ball,
        homography_transform=not args.no_homography,
        stable_jersey_ids=not args.no_stable_ids,
        show_radar=not args.no_radar,
        save_video=not args.no_video,
        save_analytics_tracks=not args.no_csv,
        stride=max(1, args.stride),
        start_sec=max(0.0, args.start_sec),
        end_sec=args.end_sec,
        crop_stride=max(1, args.crop_stride),
    )

    last_stage = {"name": ""}

    def _progress(stage: str, current: int, total: int, message: str) -> None:
        if stage != last_stage["name"] or current == total or current % 25 == 0:
            pct = (current / total * 100.0) if total > 0 else 0.0
            print(f"[{stage}] {pct:5.1f}% - {message}")
            last_stage["name"] = stage

    result = analyze_video(
        source_video_path=args.video,
        output_dir=args.output_dir,
        model_paths=paths,
        device=args.device,
        mode=Mode.FULL_ANALYSIS,
        options=options,
        progress_callback=_progress,
    )

    print("\nAnalysis complete:")
    print(f"  Frames processed : {result.total_frames_processed} @ {result.fps:.1f} FPS")
    print(f"  Device           : {result.device}")
    print(f"  Elapsed          : {result.elapsed_seconds:.1f} s")
    print(f"  CSV rows         : {result.csv_row_count}")
    if result.output_csv:
        print(f"  Tracking CSV     : {result.output_csv}")
    if result.output_video:
        print(f"  Annotated Video  : {result.output_video}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "check-models":
        return _cmd_check_models(args)
    if args.command == "download-models":
        return _cmd_download_models(args)
    if args.command == "export-models":
        return _cmd_export_models(args)
    if args.command == "analyze":
        return _cmd_analyze(args)
    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
