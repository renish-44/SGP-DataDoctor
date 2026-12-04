"""Automated Exploratory Data Analysis (EDA) service for DataDoctor AI."""
from __future__ import annotations

import math
from typing import Any, Dict, List
import numpy as np
import pandas as pd
from scipy import stats

from datadoctor.analysis.correlations import correlation as core_correlation
from datadoctor.analysis.duplicates import duplicates as core_duplicates
from datadoctor.analysis.missing import missing as core_missing
from datadoctor.analysis.summary import summary as core_summary
from ..utils.validators import sanitize_for_json


def _safe_float(val: Any, digits: int = 4) -> float | None:
    if val is None:
        return None
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return None
        return round(f, digits)
    except Exception:
        return None


def run_eda(df: pd.DataFrame) -> Dict[str, Any]:
    """Run complete automated EDA on a Pandas DataFrame without exposing raw rows."""
    core_meta = core_summary(df)
    dup_info = core_duplicates(df)
    miss_df = core_missing(df)
    corr_info = core_correlation(df, threshold=0.6)

    total_rows = int(len(df))
    total_cols = int(len(df.columns))
    total_cells = max(total_rows * total_cols, 1)
    total_missing = int(df.isna().sum().sum())
    missing_pct_total = round((total_missing / total_cells) * 100, 2)

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    datetime_cols = df.select_dtypes(include=["datetime", "datetimetz"]).columns.tolist()
    categorical_cols = [c for c in df.columns if c not in numeric_cols and c not in datetime_cols]

    # Column-level statistical analysis
    column_stats: List[Dict[str, Any]] = []
    numeric_summary: List[Dict[str, Any]] = []
    categorical_summary: List[Dict[str, Any]] = []
    constant_columns: List[str] = []

    for col in df.columns:
        series = df[col]
        null_count = int(series.isna().sum())
        null_pct = round((null_count / total_rows) * 100, 2) if total_rows > 0 else 0.0
        non_null = series.dropna()
        unique_count = int(non_null.nunique())
        is_constant = unique_count <= 1 and total_rows > 0

        if is_constant:
            constant_columns.append(str(col))

        mode_series = non_null.mode()
        mode_val = sanitize_for_json(mode_series.iloc[0]) if len(mode_series) > 0 else None

        col_entry: Dict[str, Any] = {
            "column": str(col),
            "dtype": str(series.dtype),
            "kind": "numeric" if col in numeric_cols else ("datetime" if col in datetime_cols else "categorical"),
            "count": int(len(non_null)),
            "missing_count": null_count,
            "missing_percentage": null_pct,
            "unique_count": unique_count,
            "unique_percentage": round((unique_count / total_rows) * 100, 2) if total_rows > 0 else 0.0,
            "is_constant": is_constant,
            "mode": mode_val,
        }

        if col in numeric_cols:
            clean_num = pd.to_numeric(non_null, errors="coerce").dropna()
            clean_num = clean_num[np.isfinite(clean_num)]
            if len(clean_num) > 0:
                q1 = float(clean_num.quantile(0.25))
                q2 = float(clean_num.quantile(0.50))
                q3 = float(clean_num.quantile(0.75))
                iqr = q3 - q1
                lower = q1 - 1.5 * iqr
                upper = q3 + 1.5 * iqr
                outlier_iqr_count = int(((clean_num < lower) | (clean_num > upper)).sum())

                std_val = float(clean_num.std(ddof=1)) if len(clean_num) > 1 else 0.0
                mean_val = float(clean_num.mean())
                if std_val > 0 and len(clean_num) >= 3:
                    z_scores = np.abs((clean_num - mean_val) / std_val)
                    outlier_z_count = int((z_scores > 3.0).sum())
                else:
                    outlier_z_count = 0

                skew_val = float(stats.skew(clean_num, bias=False)) if len(clean_num) >= 3 and std_val > 0 else 0.0
                kurt_val = float(stats.kurtosis(clean_num, bias=False)) if len(clean_num) >= 4 and std_val > 0 else 0.0
                var_val = float(clean_num.var(ddof=1)) if len(clean_num) > 1 else 0.0

                num_details = {
                    "mean": _safe_float(mean_val),
                    "median": _safe_float(q2),
                    "mode": _safe_float(mode_val) if isinstance(mode_val, (int, float)) else mode_val,
                    "std": _safe_float(std_val),
                    "variance": _safe_float(var_val),
                    "min": _safe_float(clean_num.min()),
                    "q1": _safe_float(q1),
                    "q2": _safe_float(q2),
                    "q3": _safe_float(q3),
                    "max": _safe_float(clean_num.max()),
                    "iqr": _safe_float(iqr),
                    "skewness": _safe_float(skew_val),
                    "kurtosis": _safe_float(kurt_val),
                    "zeros_count": int((clean_num == 0).sum()),
                    "outliers_iqr_count": outlier_iqr_count,
                    "outliers_zscore_count": outlier_z_count,
                    "iqr_lower_fence": _safe_float(lower),
                    "iqr_upper_fence": _safe_float(upper),
                }
            else:
                num_details = {
                    "mean": None, "median": None, "mode": None, "std": None,
                    "variance": None, "min": None, "q1": None, "q2": None,
                    "q3": None, "max": None, "iqr": None, "skewness": None,
                    "kurtosis": None, "zeros_count": 0, "outliers_iqr_count": 0,
                    "outliers_zscore_count": 0, "iqr_lower_fence": None, "iqr_upper_fence": None,
                }
            col_entry.update(num_details)
            numeric_summary.append({"column": str(col), **num_details, "missing_count": null_count, "missing_percentage": null_pct})
        else:
            vc = non_null.astype(str).value_counts().head(10)
            top_values = [
                {
                    "value": str(k),
                    "count": int(v),
                    "percentage": round((int(v) / max(len(non_null), 1)) * 100, 2),
                }
                for k, v in vc.items()
            ]
            cat_details = {
                "top_values": top_values,
                "mode_frequency": int(vc.iloc[0]) if len(vc) > 0 else 0,
            }
            col_entry.update(cat_details)
            categorical_summary.append({
                "column": str(col),
                "unique_count": unique_count,
                "mode": mode_val,
                "mode_frequency": cat_details["mode_frequency"],
                "missing_count": null_count,
                "missing_percentage": null_pct,
                "top_values": top_values,
            })

        column_stats.append(col_entry)

    # Missing value breakdown
    missing_list = miss_df.to_dict(orient="records") if isinstance(miss_df, pd.DataFrame) else miss_df.to_dicts()

    # Correlation matrix JSON
    corr_matrix_dict: Dict[str, Any] = {"columns": [], "matrix": []}
    if corr_info.get("matrix") is not None:
        mat_df = corr_info["matrix"]
        corr_cols = [str(c) for c in mat_df.columns]
        corr_rows = []
        for idx, row in mat_df.iterrows():
            corr_rows.append([_safe_float(row[c], 3) for c in mat_df.columns])
        corr_matrix_dict = {"columns": corr_cols, "matrix": corr_rows}

    strong_relations = [
        {"pair": pair, "correlation": val, "direction": "positive"}
        for pair, val in corr_info.get("strong_positive", [])
    ] + [
        {"pair": pair, "correlation": val, "direction": "negative"}
        for pair, val in corr_info.get("strong_negative", [])
    ]

    # Outlier summary per numeric column
    outlier_summary = [
        {
            "column": item["column"],
            "iqr_outliers": item["outliers_iqr_count"],
            "zscore_outliers": item["outliers_zscore_count"],
            "iqr_percentage": round((item["outliers_iqr_count"] / max(total_rows, 1)) * 100, 2),
            "lower_fence": item["iqr_lower_fence"],
            "upper_fence": item["iqr_upper_fence"],
        }
        for item in numeric_summary
        if (item.get("outliers_iqr_count") or 0) > 0 or (item.get("outliers_zscore_count") or 0) > 0
    ]

    overview = {
        "total_rows": total_rows,
        "total_columns": total_cols,
        "numeric_columns_count": len(numeric_cols),
        "categorical_columns_count": len(categorical_cols),
        "datetime_columns_count": len(datetime_cols),
        "numeric_columns": [str(c) for c in numeric_cols],
        "categorical_columns": [str(c) for c in categorical_cols],
        "datetime_columns": [str(c) for c in datetime_cols],
        "memory_usage_mb": round(float(core_meta.get("memory_usage_mb", 0.0)), 4),
        "total_missing_values": total_missing,
        "missing_percentage": missing_pct_total,
        "duplicate_rows": int(dup_info.get("duplicate_count", 0)),
        "duplicate_percentage": float(dup_info.get("duplicate_percentage", 0.0)),
        "constant_columns": constant_columns,
        "datatypes": {str(k): str(v) for k, v in df.dtypes.items()},
    }

    return sanitize_for_json({
        "overview": overview,
        "column_stats": column_stats,
        "numeric_summary": numeric_summary,
        "categorical_summary": categorical_summary,
        "missing_values": missing_list,
        "duplicates": dup_info,
        "correlations": {
            **corr_matrix_dict,
            "strong_pairs": strong_relations,
        },
        "outliers": outlier_summary,
    })
