"""Automatic Data Cleaning Engine for DataDoctor AI."""
from __future__ import annotations

from typing import Any, Dict, List, Tuple
import numpy as np
import pandas as pd
from sklearn.impute import KNNImputer
from sklearn.preprocessing import LabelEncoder, MinMaxScaler, StandardScaler

from ..models.dataset import CleaningOptionsRequest
from ..utils.validators import sanitize_for_json


def execute_cleaning(
    df: pd.DataFrame,
    options: CleaningOptionsRequest,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Apply user-selected cleaning operations on a copy of the DataFrame.

    Never mutates the input DataFrame in place. Returns (cleaned_df, report_dict).
    """
    work_df = df.copy(deep=True)
    before_rows, before_cols = int(work_df.shape[0]), int(work_df.shape[1])
    before_missing = int(work_df.isna().sum().sum())
    before_duplicates = int(work_df.duplicated().sum())
    changes_log: List[Dict[str, Any]] = []

    # 1. Explicit column drops
    explicit_drops = [c for c in options.drop_columns if c in work_df.columns]
    if explicit_drops:
        work_df = work_df.drop(columns=explicit_drops)
        for col in explicit_drops:
            changes_log.append({
                "operation": "DROP_COLUMN",
                "column": col,
                "details": f"Removed user-selected column '{col}'.",
            })

    # 2. Rename columns
    rename_map = {
        old: new.strip()
        for old, new in options.rename_columns.items()
        if old in work_df.columns and new.strip() and old != new.strip()
    }
    if rename_map:
        work_df = work_df.rename(columns=rename_map)
        for old, new in rename_map.items():
            changes_log.append({
                "operation": "RENAME_COLUMN",
                "column": f"{old} -> {new}",
                "details": f"Renamed column '{old}' to '{new}'.",
            })

    # 3. Change supported data types
    for col, target_type in options.cast_types.items():
        if col not in work_df.columns:
            continue
        try:
            if target_type == "int":
                work_df[col] = pd.to_numeric(work_df[col], errors="coerce").round().astype("Int64")
            elif target_type == "float":
                work_df[col] = pd.to_numeric(work_df[col], errors="coerce").astype(float)
            elif target_type == "str":
                work_df[col] = work_df[col].astype(str).replace({"nan": None, "None": None, "<NA>": None})
            elif target_type == "datetime":
                work_df[col] = pd.to_datetime(work_df[col], errors="coerce")
            elif target_type == "bool":
                work_df[col] = work_df[col].astype(bool)
            changes_log.append({
                "operation": "CAST_TYPE",
                "column": col,
                "details": f"Converted column '{col}' to {target_type}.",
            })
        except Exception as exc:
            changes_log.append({
                "operation": "CAST_TYPE_SKIPPED",
                "column": col,
                "details": f"Could not cast '{col}' to {target_type}: {exc}",
            })

    # 4. Drop constant columns
    if options.drop_constant_columns:
        const_cols = [c for c in work_df.columns if work_df[c].dropna().nunique() <= 1]
        if const_cols:
            work_df = work_df.drop(columns=const_cols)
            for col in const_cols:
                changes_log.append({
                    "operation": "DROP_CONSTANT",
                    "column": str(col),
                    "details": f"Dropped constant column '{col}' (zero variance).",
                })

    # 5. Drop ID-like columns
    if options.drop_id_columns and len(work_df) > 10:
        id_cols = [
            c for c in work_df.columns
            if work_df[c].nunique(dropna=True) == len(work_df)
            and (
                str(c).lower() in ("id", "uuid", "index")
                or str(c).lower().endswith("_id")
                or not pd.api.types.is_float_dtype(work_df[c])
            )
        ]
        if id_cols:
            work_df = work_df.drop(columns=id_cols)
            for col in id_cols:
                changes_log.append({
                    "operation": "DROP_ID",
                    "column": str(col),
                    "details": f"Dropped unique identifier column '{col}'.",
                })

    # 6. Drop high-null columns
    if options.drop_high_null_cols and len(work_df) > 0:
        high_null = [
            c for c in work_df.columns
            if (work_df[c].isna().sum() / len(work_df)) >= options.drop_null_threshold
        ]
        if high_null:
            work_df = work_df.drop(columns=high_null)
            for col in high_null:
                changes_log.append({
                    "operation": "DROP_HIGH_NULL",
                    "column": str(col),
                    "details": f"Dropped '{col}' (missing rate >= {options.drop_null_threshold * 100:.0f}%).",
                })

    # 7. Duplicate handling
    if options.remove_duplicates:
        dup_ct = int(work_df.duplicated().sum())
        if dup_ct > 0:
            work_df = work_df.drop_duplicates().reset_index(drop=True)
            changes_log.append({
                "operation": "REMOVE_DUPLICATES",
                "column": "All Columns",
                "details": f"Removed {dup_ct} exact duplicate row(s).",
            })

    # 8. Trim whitespace and normalize categorical text BEFORE imputation/encoding
    obj_cols = work_df.select_dtypes(include=["object", "string", "category"]).columns.tolist()
    if obj_cols and (options.trim_whitespace or options.normalize_case != "none"):
        for col in obj_cols:
            mask = work_df[col].notna()
            if not mask.any():
                continue
            original_vals = work_df.loc[mask, col].astype(str)
            updated_vals = original_vals
            if options.trim_whitespace:
                updated_vals = updated_vals.str.strip().str.replace(r"\s+", " ", regex=True)
            if options.normalize_case == "lower":
                updated_vals = updated_vals.str.lower()
            elif options.normalize_case == "title":
                updated_vals = updated_vals.str.title()
            elif options.normalize_case == "upper":
                updated_vals = updated_vals.str.upper()

            changed_count = int((original_vals != updated_vals).sum())
            if changed_count > 0:
                work_df.loc[mask, col] = updated_vals
                changes_log.append({
                    "operation": "NORMALIZE_TEXT",
                    "column": str(col),
                    "details": f"Standardized whitespace/casing in {changed_count} record(s) of '{col}'.",
                })

    # 9. Missing value handling
    if options.drop_rows_with_nulls:
        null_rows = int(work_df.isna().any(axis=1).sum())
        if null_rows > 0:
            work_df = work_df.dropna().reset_index(drop=True)
            changes_log.append({
                "operation": "DROP_NULL_ROWS",
                "column": "All Columns",
                "details": f"Removed {null_rows} row(s) containing missing values.",
            })
    else:
        num_cols = work_df.select_dtypes(include=[np.number]).columns.tolist()
        if num_cols and options.numeric_impute != "none":
            finite_num = {
                c: work_df[c].astype("float64").replace([np.inf, -np.inf], np.nan)
                for c in num_cols
            }
            cols_with_nulls = [c for c in num_cols if finite_num[c].isna().any()]
            if cols_with_nulls:
                if options.numeric_impute == "knn":
                    # Only apply KNN on numeric columns that have at least one finite value
                    valid_knn_cols = [c for c in num_cols if finite_num[c].notna().any()]
                    if valid_knn_cols:
                        n_neighbors = min(5, max(1, len(work_df) - 1))
                        knn_input = pd.DataFrame(
                            {c: finite_num[c] for c in valid_knn_cols},
                            index=work_df.index,
                        )
                        imputer = KNNImputer(n_neighbors=n_neighbors)
                        imputed_arr = imputer.fit_transform(knn_input)
                        imputed_df = pd.DataFrame(imputed_arr, columns=valid_knn_cols, index=work_df.index)
                        for col in cols_with_nulls:
                            if col in valid_knn_cols:
                                ct = int(finite_num[col].isna().sum())
                                work_df[col] = imputed_df[col]
                                changes_log.append({
                                    "operation": "IMPUTE_KNN",
                                    "column": str(col),
                                    "details": f"Imputed {ct} missing value(s) in '{col}' using KNN (k={n_neighbors}).",
                                })
                else:
                    for col in cols_with_nulls:
                        series_f = finite_num[col]
                        ct = int(series_f.isna().sum())
                        if options.numeric_impute == "mean":
                            fill_val = series_f.mean()
                        else:
                            fill_val = series_f.median()
                        if pd.notna(fill_val) and np.isfinite(float(fill_val)):
                            work_df[col] = series_f.fillna(float(fill_val))
                            changes_log.append({
                                "operation": f"IMPUTE_{options.numeric_impute.upper()}",
                                "column": str(col),
                                "details": f"Filled {ct} missing value(s) in '{col}' with {options.numeric_impute} ({round(float(fill_val), 4)}).",
                            })

        cat_cols = [c for c in work_df.columns if c not in num_cols and not pd.api.types.is_datetime64_any_dtype(work_df[c])]
        if cat_cols and options.categorical_impute == "mode":
            for col in cat_cols:
                ct = int(work_df[col].isna().sum())
                if ct > 0:
                    modes = work_df[col].dropna().mode()
                    if len(modes) > 0:
                        mode_val = modes.iloc[0]
                        work_df[col] = work_df[col].fillna(mode_val)
                        changes_log.append({
                            "operation": "IMPUTE_MODE",
                            "column": str(col),
                            "details": f"Filled {ct} missing value(s) in '{col}' with mode ('{mode_val}').",
                        })

    # 10. Outlier handling
    if options.outlier_method != "none" and len(work_df) >= 4:
        num_cols = work_df.select_dtypes(include=[np.number]).columns.tolist()
        for col in num_cols:
            series_f = work_df[col].astype("float64").replace([np.inf, -np.inf], np.nan)
            series = series_f.dropna()
            if len(series) < 4:
                continue
            if options.outlier_method == "iqr":
                q1 = float(series.quantile(0.25))
                q3 = float(series.quantile(0.75))
                iqr = q3 - q1
                if not np.isfinite(iqr) or iqr == 0:
                    continue
                lower = q1 - options.iqr_multiplier * iqr
                upper = q3 + options.iqr_multiplier * iqr
            else:  # zscore
                mean = float(series.mean())
                std = float(series.std(ddof=1))
                if not np.isfinite(std) or std == 0:
                    continue
                lower = mean - options.z_threshold * std
                upper = mean + options.z_threshold * std

            if not (np.isfinite(lower) and np.isfinite(upper)):
                continue

            out_mask = work_df[col].notna() & ((work_df[col] < lower) | (work_df[col] > upper))
            out_ct = int(out_mask.sum())
            if out_ct > 0:
                if options.outlier_action == "remove":
                    work_df = work_df.loc[~out_mask].reset_index(drop=True)
                    changes_log.append({
                        "operation": "REMOVE_OUTLIERS",
                        "column": str(col),
                        "details": f"Removed {out_ct} outlier row(s) in '{col}' outside [{round(lower, 3)}, {round(upper, 3)}].",
                    })
                else:
                    target_series = work_df[col]
                    if not pd.api.types.is_float_dtype(target_series):
                        target_series = target_series.astype("float64")
                    work_df[col] = target_series.clip(lower=lower, upper=upper)
                    changes_log.append({
                        "operation": "CAP_OUTLIERS",
                        "column": str(col),
                        "details": f"Capped {out_ct} outlier value(s) in '{col}' to [{round(lower, 3)}, {round(upper, 3)}].",
                    })

    # 11. Encode categoricals
    if options.encode_categoricals != "none":
        cat_cols = work_df.select_dtypes(include=["object", "string", "category"]).columns.tolist()
        if cat_cols:
            if options.encode_categoricals == "label":
                for col in cat_cols:
                    le = LabelEncoder()
                    non_null_mask = work_df[col].notna()
                    if non_null_mask.any():
                        encoded_vals = le.fit_transform(
                            work_df.loc[non_null_mask, col].astype(str)
                        )
                        encoded_series = pd.Series(np.nan, index=work_df.index, dtype="float64")
                        encoded_series.loc[non_null_mask] = encoded_vals.astype(float)
                        work_df[col] = (
                            encoded_series.astype("int64")
                            if bool(non_null_mask.all())
                            else encoded_series
                        )
                    else:
                        work_df[col] = pd.Series(np.nan, index=work_df.index, dtype="float64")
                changes_log.append({
                    "operation": "LABEL_ENCODE",
                    "column": ", ".join(map(str, cat_cols)),
                    "details": f"Label encoded {len(cat_cols)} categorical column(s).",
                })
            elif options.encode_categoricals == "onehot":
                low_card_cols = [c for c in cat_cols if work_df[c].nunique(dropna=True) <= 30]
                if low_card_cols:
                    work_df = pd.get_dummies(work_df, columns=low_card_cols, drop_first=False, dtype=int)
                    changes_log.append({
                        "operation": "ONEHOT_ENCODE",
                        "column": ", ".join(map(str, low_card_cols)),
                        "details": f"One-hot encoded {len(low_card_cols)} categorical column(s).",
                    })

    # 12. Scale numerics
    if options.scale_numerics != "none":
        num_cols = work_df.select_dtypes(include=[np.number]).columns.tolist()
        if num_cols:
            scaler = StandardScaler() if options.scale_numerics == "standard" else MinMaxScaler()
            finite_scale_map = {
                c: work_df[c].astype("float64").replace([np.inf, -np.inf], np.nan)
                for c in num_cols
            }
            valid_scale_cols = [c for c in num_cols if finite_scale_map[c].notna().any()]
            if valid_scale_cols:
                scale_input = pd.DataFrame(
                    {c: finite_scale_map[c].fillna(0.0) for c in valid_scale_cols},
                    index=work_df.index,
                )
                scaled_vals = scaler.fit_transform(scale_input)
                for idx, col in enumerate(valid_scale_cols):
                    work_df[col] = np.round(scaled_vals[:, idx], 6)
                changes_log.append({
                    "operation": f"SCALE_{options.scale_numerics.upper()}",
                    "column": ", ".join(map(str, valid_scale_cols)),
                    "details": f"Applied {options.scale_numerics} scaling to {len(valid_scale_cols)} numeric column(s).",
                })

    after_rows, after_cols = int(work_df.shape[0]), int(work_df.shape[1])
    after_missing = int(work_df.isna().sum().sum())
    after_duplicates = int(work_df.duplicated().sum())

    preview_rows = sanitize_for_json(work_df.head(50).to_dict(orient="records"))

    summary = sanitize_for_json({
        "preview_only": options.preview_only,
        "before": {
            "rows": before_rows,
            "columns": before_cols,
            "missing_values": before_missing,
            "duplicate_rows": before_duplicates,
        },
        "after": {
            "rows": after_rows,
            "columns": after_cols,
            "missing_values": after_missing,
            "duplicate_rows": after_duplicates,
        },
        "columns": [str(c) for c in work_df.columns],
        "dtypes": {str(k): str(v) for k, v in work_df.dtypes.items()},
        "changes_count": len(changes_log),
        "changes_log": changes_log,
        "preview": preview_rows,
    })

    return work_df, summary
