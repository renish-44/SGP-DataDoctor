"""Data Quality Inspection & 0-100 Scoring Engine for DataDoctor AI."""
from __future__ import annotations

import re
from typing import Any, Dict, List
import numpy as np
import pandas as pd

from ..utils.validators import sanitize_for_json

_DATE_HINT_REGEX = re.compile(
    r"^(\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4})(\s+\d{1,2}:\d{2}(:\d{2})?)?$"
)


def _severity_rank(sev: str) -> int:
    return {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}.get(sev, 4)


def inspect_data_quality(df: pd.DataFrame, eda_result: Dict[str, Any]) -> Dict[str, Any]:
    """Inspect dataset for quality issues and compute a deterministic 0-100 Data Quality Score.

    Scoring Methodology (100 - weighted penalties):
    - Missing values penalty: up to 30 pts based on overall missing cell ratio & high-null columns
    - Duplicate rows penalty: up to 20 pts based on duplicate row percentage
    - Outlier density penalty: up to 15 pts based on average numeric outlier percentage
    - Structural defects penalty: up to 20 pts (constant columns, invalid numeric values, suspicious rows)
    - Consistency/Schema penalty: up to 15 pts (incorrect dtypes, inconsistent categoricals, high cardinality)
    """
    total_rows = int(len(df))
    total_cols = int(len(df.columns))
    issues: List[Dict[str, Any]] = []

    overview = eda_result.get("overview", {})
    col_stats_map = {c["column"]: c for c in eda_result.get("column_stats", [])}

    # 1. Missing values per column
    high_null_cols = 0
    for col in df.columns:
        col_name = str(col)
        null_ct = int(df[col].isna().sum())
        if null_ct > 0 and total_rows > 0:
            pct = round((null_ct / total_rows) * 100, 2)
            if pct >= 50:
                sev = "Critical"
                high_null_cols += 1
                sol = f"Consider dropping '{col_name}' (>{pct}% missing) or applying targeted domain imputation."
            elif pct >= 20:
                sev = "High"
                sol = f"Impute '{col_name}' using median/KNN (numeric) or mode (categorical)."
            elif pct >= 5:
                sev = "Medium"
                sol = f"Fill missing values in '{col_name}' with mean, median, or mode."
            else:
                sev = "Low"
                sol = f"Impute minor missing values ({null_ct} rows) or drop affected rows."

            issues.append({
                "issue_name": "Missing Values",
                "category": "Completeness",
                "affected_column": col_name,
                "affected_records": null_ct,
                "affected_percentage": pct,
                "severity": sev,
                "suggested_solution": sol,
            })

    # 2. Duplicate rows
    dup_count = int(overview.get("duplicate_rows", 0))
    dup_pct = float(overview.get("duplicate_percentage", 0.0))
    if dup_count > 0:
        sev = "Critical" if dup_pct >= 15 else ("High" if dup_pct >= 5 else ("Medium" if dup_pct >= 1 else "Low"))
        issues.append({
            "issue_name": "Duplicate Records",
            "category": "Uniqueness",
            "affected_column": "All Columns",
            "affected_records": dup_count,
            "affected_percentage": dup_pct,
            "severity": sev,
            "suggested_solution": "Remove exact duplicate rows before modeling to prevent data leakage and bias.",
        })

    # 3. Outliers (IQR)
    total_outlier_pct = 0.0
    numeric_cols_checked = 0
    for out_item in eda_result.get("outliers", []):
        iqr_cnt = int(out_item.get("iqr_outliers", 0))
        if iqr_cnt > 0:
            pct = float(out_item.get("iqr_percentage", 0.0))
            numeric_cols_checked += 1
            total_outlier_pct += pct
            sev = "High" if pct >= 10 else ("Medium" if pct >= 3 else "Low")
            issues.append({
                "issue_name": "Statistical Outliers (IQR)",
                "category": "Validity",
                "affected_column": out_item["column"],
                "affected_records": iqr_cnt,
                "affected_percentage": pct,
                "severity": sev,
                "suggested_solution": (
                    f"Cap outliers to IQR fences [{out_item.get('lower_fence')}, {out_item.get('upper_fence')}] "
                    f"or apply robust scaling / log transform."
                ),
            })

    # 4. Constant columns & ID-like columns
    constant_cols = overview.get("constant_columns", [])
    for col_name in constant_cols:
        issues.append({
            "issue_name": "Constant Column (Zero Variance)",
            "category": "Redundancy",
            "affected_column": col_name,
            "affected_records": total_rows,
            "affected_percentage": 100.0 if total_rows > 0 else 0.0,
            "severity": "High",
            "suggested_solution": f"Remove constant column '{col_name}' as it carries zero predictive information.",
        })

    # 5. Per-column type, cardinality, categorical consistency, invalid numerics
    structural_defect_count = len(constant_cols)
    consistency_defect_count = 0

    for col in df.columns:
        col_name = str(col)
        series = df[col]
        non_null = series.dropna()
        if len(non_null) == 0:
            continue

        if pd.api.types.is_numeric_dtype(series):
            arr = pd.to_numeric(non_null, errors="coerce")
            inf_count = int(np.isinf(arr.fillna(0)).sum())
            if inf_count > 0:
                structural_defect_count += 1
                issues.append({
                    "issue_name": "Invalid Numerical Values (Infinity)",
                    "category": "Validity",
                    "affected_column": col_name,
                    "affected_records": inf_count,
                    "affected_percentage": round((inf_count / max(total_rows, 1)) * 100, 2),
                    "severity": "Critical",
                    "suggested_solution": f"Replace infinite values in '{col_name}' with NaN and impute or cap them.",
                })
        elif pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
            str_vals = non_null.astype(str)
            sample_vals = str_vals.head(200)

            # Check whitespace or casing inconsistencies
            stripped = str_vals.str.strip()
            ws_issues = int((str_vals != stripped).sum())
            lower_unique = stripped.str.lower().nunique()
            raw_unique = stripped.nunique()
            case_variants = max(0, raw_unique - lower_unique)

            if ws_issues > 0 or case_variants > 0:
                consistency_defect_count += 1
                affected = ws_issues if ws_issues > 0 else int(len(non_null))
                issues.append({
                    "issue_name": "Inconsistent Categorical Formatting",
                    "category": "Consistency",
                    "affected_column": col_name,
                    "affected_records": affected,
                    "affected_percentage": round((affected / max(total_rows, 1)) * 100, 2),
                    "severity": "Medium",
                    "suggested_solution": (
                        f"Trim extra whitespace ({ws_issues} rows) and normalize text casing "
                        f"({case_variants} case variant(s)) in '{col_name}'."
                    ),
                })

            # Check numeric values stored as string (incorrect dtype)
            numeric_parsed = pd.to_numeric(sample_vals.str.replace(",", "", regex=False), errors="coerce")
            valid_num_ratio = float(numeric_parsed.notna().mean()) if len(sample_vals) > 0 else 0.0
            if valid_num_ratio >= 0.8:
                invalid_count = int((numeric_parsed.isna()).sum())
                consistency_defect_count += 1
                issues.append({
                    "issue_name": "Incorrect Data Type (Numeric Stored as Text)" if invalid_count == 0 else "Invalid Numerical Strings in Column",
                    "category": "Schema",
                    "affected_column": col_name,
                    "affected_records": len(non_null) if invalid_count == 0 else invalid_count,
                    "affected_percentage": 100.0 if invalid_count == 0 else round((invalid_count / max(total_rows, 1)) * 100, 2),
                    "severity": "High" if invalid_count > 0 else "Medium",
                    "suggested_solution": f"Convert '{col_name}' to numeric (float/int) and clean non-numeric entries.",
                })
            else:
                # Check date strings stored as text
                date_matches = sum(1 for v in sample_vals.head(30) if _DATE_HINT_REGEX.match(v.strip()))
                if len(sample_vals) > 0 and (date_matches / min(len(sample_vals), 30)) >= 0.7:
                    consistency_defect_count += 1
                    issues.append({
                        "issue_name": "Incorrect Data Type (Date Stored as Text)",
                        "category": "Schema",
                        "affected_column": col_name,
                        "affected_records": len(non_null),
                        "affected_percentage": round((len(non_null) / max(total_rows, 1)) * 100, 2),
                        "severity": "Medium",
                        "suggested_solution": f"Parse '{col_name}' to datetime to enable time-series analysis and date features.",
                    })

            # High cardinality check (non-ID categorical)
            n_unique = col_stats_map.get(col_name, {}).get("unique_count", raw_unique)
            if total_rows > 20 and n_unique > 50 and n_unique < total_rows:
                consistency_defect_count += 1
                issues.append({
                    "issue_name": "High-Cardinality Categorical Column",
                    "category": "Encoding Risk",
                    "affected_column": col_name,
                    "affected_records": n_unique,
                    "affected_percentage": round((n_unique / max(total_rows, 1)) * 100, 2),
                    "severity": "Medium",
                    "suggested_solution": f"Avoid one-hot encoding '{col_name}' ({n_unique} unique values); use label/frequency/target encoding.",
                })
            elif total_rows > 10 and n_unique == total_rows:
                issues.append({
                    "issue_name": "Potential Identifier (ID) Column",
                    "category": "Redundancy",
                    "affected_column": col_name,
                    "affected_records": total_rows,
                    "affected_percentage": 100.0,
                    "severity": "Low",
                    "suggested_solution": f"Exclude '{col_name}' from ML feature training if it is an arbitrary identifier.",
                })

    # 6. Suspicious rows (rows with >= 70% missing values)
    if total_cols >= 3 and total_rows > 0:
        row_missing_ratio = df.isna().mean(axis=1)
        suspicious_rows = int((row_missing_ratio >= 0.7).sum())
        if suspicious_rows > 0:
            structural_defect_count += 1
            pct = round((suspicious_rows / total_rows) * 100, 2)
            issues.append({
                "issue_name": "Suspicious Sparse Records (>=70% Null Row)",
                "category": "Completeness",
                "affected_column": "Multiple Columns",
                "affected_records": suspicious_rows,
                "affected_percentage": pct,
                "severity": "High" if pct >= 5 else "Medium",
                "suggested_solution": "Inspect and consider removing rows where nearly all fields are missing.",
            })

    issues.sort(key=lambda x: (_severity_rank(x["severity"]), -x["affected_percentage"]))

    # ── Calculate 0-100 Data Quality Score ────────────────────────────────────
    overall_missing_pct = float(overview.get("missing_percentage", 0.0))
    missing_penalty = min(30.0, overall_missing_pct * 0.8 + high_null_cols * 3.0)
    duplicate_penalty = min(20.0, dup_pct * 1.2)
    avg_outlier_pct = (total_outlier_pct / numeric_cols_checked) if numeric_cols_checked > 0 else 0.0
    outlier_penalty = min(15.0, avg_outlier_pct * 1.0)
    structural_penalty = min(20.0, structural_defect_count * 4.5)
    consistency_penalty = min(15.0, consistency_defect_count * 3.0)

    raw_score = 100.0 - (
        missing_penalty + duplicate_penalty + outlier_penalty + structural_penalty + consistency_penalty
    )
    quality_score = round(max(0.0, min(100.0, raw_score)), 1)

    if quality_score >= 90:
        health_status = "Excellent"
    elif quality_score >= 75:
        health_status = "Good"
    elif quality_score >= 55:
        health_status = "Fair"
    else:
        health_status = "Critical"

    severity_counts = {
        "Critical": sum(1 for i in issues if i["severity"] == "Critical"),
        "High": sum(1 for i in issues if i["severity"] == "High"),
        "Medium": sum(1 for i in issues if i["severity"] == "Medium"),
        "Low": sum(1 for i in issues if i["severity"] == "Low"),
    }

    recommendations: List[str] = []
    if overall_missing_pct > 0:
        recommendations.append(
            f"Address {overview.get('total_missing_values', 0)} missing cells ({overall_missing_pct}% overall) via imputation or dropping sparse columns."
        )
    if dup_count > 0:
        recommendations.append(f"Deduplicate {dup_count} duplicate record(s) to improve data integrity.")
    if eda_result.get("outliers"):
        recommendations.append("Apply IQR capping or robust scaling to numeric columns with extreme outliers.")
    if constant_cols:
        recommendations.append(f"Drop zero-variance constant column(s): {', '.join(constant_cols)}.")
    if consistency_defect_count > 0:
        recommendations.append("Trim whitespace, standardize categorical casing, and cast stringified numeric/date columns.")
    if not recommendations:
        recommendations.append("Dataset health is clean and ready for modeling and visualization.")

    return sanitize_for_json({
        "quality_score": quality_score,
        "health_status": health_status,
        "total_issues": len(issues),
        "severity_counts": severity_counts,
        "score_breakdown": {
            "base_score": 100.0,
            "missing_penalty": round(missing_penalty, 2),
            "duplicate_penalty": round(duplicate_penalty, 2),
            "outlier_penalty": round(outlier_penalty, 2),
            "structural_penalty": round(structural_penalty, 2),
            "consistency_penalty": round(consistency_penalty, 2),
        },
        "issues": issues,
        "critical_issues": [i for i in issues if i["severity"] == "Critical"],
        "warnings": [i for i in issues if i["severity"] in ("High", "Medium")],
        "recommendations": recommendations,
    })
