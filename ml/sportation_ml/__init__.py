"""Sportation Machine Learning & Tactical Analytics package."""

from .config import (
    BALL_TRACKER_ID,
    MLPipelineOptions,
    PITCH_LENGTH_CM,
    PITCH_WIDTH_CM,
    REQUIRED_TRACKING_COLUMNS,
    TEAM_A_ID,
    TEAM_B_ID,
    resolve_results_dir,
)
from .events import (
    analyze_pass_zones,
    classify_third_adjusted,
    compute_ball_speed,
    detect_passes,
    detect_shots_and_crosses,
    find_nearest_player,
    get_possession_with_threshold,
    parse_position_tuple,
)
from .metrics import (
    calculate_possession_percentages,
    calculate_running_distances,
    compute_individual_player_stats,
    validate_tracking_dataframe,
)
from .pipeline import MLAnalysisResult, analyze_match_csv
from .rag import SeasonRAGIndex, answer_match_question_llm, answer_match_question_local
from .sample_data import generate_sample_match_csv, generate_sample_match_dataframe
from .tracking import (
    IDTracker,
    RealTimeCSVProcessor,
    encode_team1_ids,
    remap_encoded_ids,
    run_stabilization_pipeline,
    smooth_player_data,
)

__all__ = [
    "BALL_TRACKER_ID",
    "IDTracker",
    "MLAnalysisResult",
    "MLPipelineOptions",
    "PITCH_LENGTH_CM",
    "PITCH_WIDTH_CM",
    "REQUIRED_TRACKING_COLUMNS",
    "RealTimeCSVProcessor",
    "SeasonRAGIndex",
    "TEAM_A_ID",
    "TEAM_B_ID",
    "analyze_match_csv",
    "analyze_pass_zones",
    "answer_match_question_llm",
    "answer_match_question_local",
    "calculate_possession_percentages",
    "calculate_running_distances",
    "classify_third_adjusted",
    "compute_ball_speed",
    "compute_individual_player_stats",
    "detect_passes",
    "detect_shots_and_crosses",
    "encode_team1_ids",
    "find_nearest_player",
    "generate_sample_match_csv",
    "generate_sample_match_dataframe",
    "get_possession_with_threshold",
    "parse_position_tuple",
    "remap_encoded_ids",
    "resolve_results_dir",
    "run_stabilization_pipeline",
    "smooth_player_data",
    "validate_tracking_dataframe",
]
