"""Export Sportation YOLO `.pt` weights to hardware-optimized TensorRT `.engine` or ONNX."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

from .config import ModelPaths

DEFAULT_EXPORT_IMGSZ: Dict[str, int] = {
    "player": 1280,
    "pitch": 640,
    "ball": 640,
}


def export_model_to_onnx(
    pt_path: Path,
    imgsz: int,
    half: bool = True,
    device: int | str = 0,
) -> Path:
    """Export a YOLO `.pt` weight file to a simplified ONNX graph."""
    from ultralytics import YOLO

    pt_path = Path(pt_path)
    if not pt_path.is_file():
        raise FileNotFoundError(f"Model weight not found: {pt_path}")

    model = YOLO(str(pt_path))
    exported = Path(
        model.export(
            format="onnx",
            imgsz=imgsz,
            half=half,
            device=device,
            simplify=True,
        )
    )
    return exported


def export_model_to_tensorrt(
    pt_path: Path,
    imgsz: int,
    half: bool = True,
    device: int | str = 0,
    workspace_gb: int = 4,
    keep_onnx: bool = False,
) -> Path:
    """Compile a YOLO `.pt` model into a native NVIDIA TensorRT `.engine`.

    Automatically supports both TensorRT 8-10 (standard Ultralytics export) and
    TensorRT 11+ (strongly-typed FP16 ONNX -> `onnx2engine` without requiring
    `nvidia-modelopt`).
    """
    import tensorrt as trt
    from ultralytics import YOLO

    pt_path = Path(pt_path)
    if not pt_path.is_file():
        raise FileNotFoundError(f"Model weight not found: {pt_path}")

    trt_major = int(trt.__version__.split(".", 1)[0])
    eng_path = pt_path.with_suffix(".engine")

    model = YOLO(str(pt_path))

    if trt_major >= 11 and half:
        from ultralytics.utils.export.engine import onnx2engine

        onnx_path = Path(
            model.export(
                format="onnx",
                imgsz=imgsz,
                half=True,
                device=device,
                simplify=True,
            )
        )
        metadata = {
            "description": f"Sportation {pt_path.stem} TensorRT {trt_major} FP16",
            "author": "Sportation",
            "task": model.task,
            "batch": 1,
            "imgsz": [imgsz, imgsz],
            "names": model.names,
            "args": {"batch": 1, "half": True, "dynamic": False, "simplify": True},
        }
        try:
            onnx2engine(
                onnx_file=str(onnx_path),
                output_file=str(eng_path),
                workspace=workspace_gb,
                quantize=None,  # Already strongly-typed FP16 inside the ONNX graph
                shape=(1, 3, imgsz, imgsz),
                metadata=metadata,
                verbose=False,
            )
        finally:
            if not keep_onnx and onnx_path.is_file():
                onnx_path.unlink(missing_ok=True)
        return eng_path

    exported = Path(
        model.export(
            format="engine",
            imgsz=imgsz,
            half=half,
            device=device,
            workspace=workspace_gb,
            simplify=True,
        )
    )
    return exported


def export_all_models(
    models_dir: Optional[str | Path] = None,
    fmt: str = "engine",
    half: bool = True,
    device: int | str = 0,
    workspace_gb: int = 4,
    overwrite: bool = False,
    keep_onnx: bool = False,
) -> Dict[str, Path]:
    """Export all available Sportation YOLO `.pt` models in `models_dir`."""
    fmt = fmt.strip().lower()
    if fmt not in ("engine", "onnx"):
        raise ValueError(f"Unsupported export format '{fmt}'. Choose 'engine' or 'onnx'.")

    paths = ModelPaths.from_env(models_dir)
    slots = [
        ("player", paths.player_model, DEFAULT_EXPORT_IMGSZ["player"]),
        ("pitch", paths.pitch_model, DEFAULT_EXPORT_IMGSZ["pitch"]),
        ("ball", paths.ball_model, DEFAULT_EXPORT_IMGSZ["ball"]),
    ]

    outputs: Dict[str, Path] = {}
    target_ext = ".engine" if fmt == "engine" else ".onnx"

    for role, pt_path, imgsz in slots:
        if pt_path is None or not pt_path.is_file():
            continue
        target_path = pt_path.with_suffix(target_ext)
        if target_path.is_file() and not overwrite:
            outputs[role] = target_path
            continue
        if fmt == "engine":
            outputs[role] = export_model_to_tensorrt(
                pt_path=pt_path,
                imgsz=imgsz,
                half=half,
                device=device,
                workspace_gb=workspace_gb,
                keep_onnx=keep_onnx,
            )
        else:
            outputs[role] = export_model_to_onnx(
                pt_path=pt_path,
                imgsz=imgsz,
                half=half,
                device=device,
            )

    return outputs
