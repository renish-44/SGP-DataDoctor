from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class DatasetSummaryItem(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_format: str
    file_size_bytes: int
    total_rows: int
    total_columns: int
    columns: List[str] = []
    dtypes: Dict[str, str] = {}
    uploaded_at: datetime
    analysis_status: str = "pending"
    cleaning_status: str = "not_cleaned"
    quality_score: Optional[float] = None
    issues_count: int = 0
    has_cleaned_version: bool = False


class CleaningOptionsRequest(BaseModel):
    preview_only: bool = False

    # Missing value handling
    drop_rows_with_nulls: bool = False
    drop_high_null_cols: bool = False
    drop_null_threshold: float = Field(0.6, ge=0.05, le=1.0)
    numeric_impute: Literal["none", "mean", "median", "knn"] = "median"
    categorical_impute: Literal["none", "mode"] = "mode"

    # Duplicate handling
    remove_duplicates: bool = True

    # Outlier handling
    outlier_method: Literal["none", "iqr", "zscore"] = "none"
    outlier_action: Literal["remove", "cap"] = "cap"
    iqr_multiplier: float = Field(1.5, gt=0.0, le=10.0)
    z_threshold: float = Field(3.0, gt=0.0, le=10.0)

    # Categorical handling
    trim_whitespace: bool = True
    normalize_case: Literal["none", "lower", "title", "upper"] = "none"
    encode_categoricals: Literal["none", "label", "onehot"] = "none"

    # Numerical scaling
    scale_numerics: Literal["none", "standard", "minmax"] = "none"

    # Column management
    drop_constant_columns: bool = True
    drop_id_columns: bool = False
    drop_columns: List[str] = Field(default_factory=list)
    rename_columns: Dict[str, str] = Field(default_factory=dict)
    cast_types: Dict[str, Literal["int", "float", "str", "datetime", "bool"]] = Field(default_factory=dict)


class VisualizationRequest(BaseModel):
    chart_type: Literal[
        "bar",
        "line",
        "pie",
        "histogram",
        "scatter",
        "box",
        "violin",
        "heatmap",
        "missing",
        "distribution",
    ]
    x_col: Optional[str] = None
    y_col: Optional[str] = None
    group_by: Optional[str] = None
    agg: Literal["mean", "sum", "count"] = "mean"
    source: Literal["original", "cleaned"] = "original"


class AIAskRequest(BaseModel):
    dataset_id: str
    question: str = Field(..., min_length=2, max_length=2000)
    provider: Optional[str] = None
    model: Optional[str] = None
    api_key: Optional[str] = None


class DriftCompareRequest(BaseModel):
    train_dataset_id: str
    test_dataset_id: str
    threshold: float = Field(0.1, ge=0.01, le=1.0)


class TimeSeriesProfileRequest(BaseModel):
    dataset_id: str
    date_col: str
    value_col: Optional[str] = None


class ClassificationDiagnosticsRequest(BaseModel):
    y_true: Optional[List[Any]] = None
    y_pred: Optional[List[Any]] = None
    dataset_id: Optional[str] = None
    actual_col: Optional[str] = None
    pred_col: Optional[str] = None
    average: Literal["auto", "binary", "weighted", "macro", "micro"] = "auto"
    train_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    test_score: Optional[float] = Field(None, ge=0.0, le=1.0)


class RegressionDiagnosticsRequest(BaseModel):
    y_true: Optional[List[float]] = None
    y_pred: Optional[List[float]] = None
    dataset_id: Optional[str] = None
    actual_col: Optional[str] = None
    pred_col: Optional[str] = None
    train_score: Optional[float] = None
    test_score: Optional[float] = None


class FitDiagnosticsRequest(BaseModel):
    train_score: float
    test_score: float
    metric_name: str = "Accuracy"
