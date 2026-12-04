import numpy as np
import polars as pl
import pandas as pd
from typing import Union, Tuple

def _to_polars_safe_pandas(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce mixed-type Pandas object columns to strings for Arrow/Polars conversion."""
    safe_df = df.copy()
    for col in safe_df.columns:
        if safe_df[col].dtype == object or str(safe_df[col].dtype) == "object":
            def _stringify(val):
                if val is None or val is pd.NA or val is pd.NaT:
                    return None
                try:
                    na_check = pd.isna(val)
                    if isinstance(na_check, (bool, np.bool_)) and na_check:
                        return None
                except Exception:
                    pass
                return str(val)

            safe_df[col] = safe_df[col].map(_stringify)
    return safe_df


def ensure_polars(df: Union[pd.DataFrame, pl.DataFrame]) -> Tuple[pl.DataFrame, str]:
    """Silently normalizes input dataframes to Polars using zero-copy Arrow memory

    sharing. Tracks the original data type to prevent user friction.
    """
    if isinstance(df, pl.DataFrame):
        return df, "polars"
    elif isinstance(df, pd.DataFrame):
        # Zero-copy conversion from Pandas to Polars via PyArrow; fall back on mixed object columns
        try:
            return pl.from_pandas(df), "pandas"
        except Exception:
            return pl.from_pandas(_to_polars_safe_pandas(df)), "pandas"
    else:
        raise TypeError(
            f"Unsupported data type: {type(df)}. "
            "DataDoctor accepts either pandas.DataFrame or polars.DataFrame."
        )
