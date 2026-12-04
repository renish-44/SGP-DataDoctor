"""Interactive Visualization Service (Plotly JSON) for DataDoctor AI."""
from __future__ import annotations

import json
from typing import Any, Dict, Optional
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from fastapi import HTTPException, status

DATADOCTOR_PALETTE = ["#2563EB", "#06B6D4", "#16A34A", "#F59E0B", "#DC2626", "#7C3AED", "#0EA5E9"]


def _apply_theme(fig: go.Figure, title: str) -> Dict[str, Any]:
    fig.update_layout(
        title=dict(text=title, x=0.02, font=dict(size=16, color="#0F172A")),
        colorway=DATADOCTOR_PALETTE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(248,250,252,0.7)",
        font=dict(family="Inter, system-ui, sans-serif", color="#334155"),
        margin=dict(t=56, l=48, r=24, b=48),
        hovermode="closest",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(148,163,184,0.2)", zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(148,163,184,0.2)", zeroline=False)
    return json.loads(fig.to_json())


def build_chart(
    df: pd.DataFrame,
    chart_type: str,
    x_col: Optional[str] = None,
    y_col: Optional[str] = None,
    group_by: Optional[str] = None,
    agg: str = "mean",
) -> Dict[str, Any]:
    for col in [x_col, y_col, group_by]:
        if col and col not in df.columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Column '{col}' not found in dataset.",
            )

    work_df = df.copy()
    if len(work_df) > 5000 and chart_type in ("scatter", "box", "violin"):
        work_df = work_df.sample(n=5000, random_state=42)

    if chart_type == "missing":
        miss_counts = df.isna().sum()
        miss_pct = (miss_counts / max(len(df), 1) * 100).round(2)
        miss_df = pd.DataFrame({
            "Column": miss_counts.index.astype(str),
            "Missing Count": miss_counts.values,
            "Missing %": miss_pct.values,
        }).sort_values("Missing %", ascending=False)

        fig = px.bar(
            miss_df,
            x="Column",
            y="Missing %",
            text="Missing Count",
            color="Missing %",
            color_continuous_scale=["#06B6D4", "#F59E0B", "#DC2626"],
        )
        return _apply_theme(fig, "Missing Values by Column (%)")

    if chart_type == "heatmap":
        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if len(num_cols) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least 2 numeric columns are required for a correlation heatmap.",
            )
        corr = df[num_cols].corr().round(3)
        fig = px.imshow(
            corr,
            text_auto=".2f",
            color_continuous_scale="RdBu_r",
            zmin=-1,
            zmax=1,
            aspect="auto",
        )
        return _apply_theme(fig, "Correlation Heatmap (Pearson r)")

    if chart_type == "pie":
        col = x_col or y_col
        if not col:
            raise HTTPException(status_code=400, detail="Select a categorical column (X-axis) for Pie Chart.")
        vc = work_df[col].fillna("Missing").astype(str).value_counts().head(12).reset_index()
        vc.columns = [col, "Count"]
        fig = px.pie(vc, names=col, values="Count", hole=0.38, color_discrete_sequence=DATADOCTOR_PALETTE)
        return _apply_theme(fig, f"Category Share: {col}")

    if chart_type == "histogram":
        col = x_col or y_col
        if not col:
            raise HTTPException(status_code=400, detail="Select an X-axis column for Histogram.")
        fig = px.histogram(
            work_df,
            x=col,
            color=group_by,
            barmode="overlay" if group_by else "relative",
            opacity=0.78,
        )
        return _apply_theme(fig, f"Histogram of {col}" + (f" by {group_by}" if group_by else ""))

    if chart_type == "distribution":
        col = x_col or y_col
        if not col:
            raise HTTPException(status_code=400, detail="Select a numeric column (X-axis) for Distribution Chart.")
        fig = px.histogram(
            work_df,
            x=col,
            color=group_by,
            marginal="box",
            histnorm="probability density",
            opacity=0.75,
        )
        return _apply_theme(fig, f"Probability Distribution of {col}")

    if chart_type == "bar":
        if not x_col:
            raise HTTPException(status_code=400, detail="Select an X-axis column for Bar Chart.")
        if y_col and pd.api.types.is_numeric_dtype(work_df[y_col]):
            group_cols = [x_col] + ([group_by] if group_by and group_by != x_col else [])
            if agg == "sum":
                agg_df = work_df.groupby(group_cols, dropna=False)[y_col].sum().reset_index()
            elif agg == "count":
                agg_df = work_df.groupby(group_cols, dropna=False)[y_col].count().reset_index()
            else:
                agg_df = work_df.groupby(group_cols, dropna=False)[y_col].mean().reset_index()
            agg_df = agg_df.head(30)
            fig = px.bar(agg_df, x=x_col, y=y_col, color=group_by if group_by != x_col else None, barmode="group")
            return _apply_theme(fig, f"{agg.title()} of {y_col} by {x_col}")
        else:
            vc = work_df[x_col].fillna("Missing").astype(str).value_counts().head(25).reset_index()
            vc.columns = [x_col, "Count"]
            fig = px.bar(vc, x=x_col, y="Count")
            return _apply_theme(fig, f"Record Counts by {x_col}")

    if chart_type == "line":
        if not x_col or not y_col:
            raise HTTPException(status_code=400, detail="Select both X-axis and Y-axis columns for Line Chart.")
        sorted_df = work_df.sort_values(by=x_col).head(1500)
        fig = px.line(sorted_df, x=x_col, y=y_col, color=group_by, markers=len(sorted_df) <= 100)
        return _apply_theme(fig, f"{y_col} over {x_col}")

    if chart_type == "scatter":
        if not x_col or not y_col:
            raise HTTPException(status_code=400, detail="Select both X-axis and Y-axis columns for Scatter Plot.")
        fig = px.scatter(work_df, x=x_col, y=y_col, color=group_by, opacity=0.75)
        return _apply_theme(fig, f"{y_col} vs {x_col}")

    if chart_type == "box":
        col = y_col or x_col
        if not col:
            raise HTTPException(status_code=400, detail="Select a numeric column for Box Plot.")
        fig = px.box(work_df, x=x_col if y_col else group_by, y=col, color=group_by)
        return _apply_theme(fig, f"Box Plot of {col}")

    if chart_type == "violin":
        col = y_col or x_col
        if not col:
            raise HTTPException(status_code=400, detail="Select a numeric column for Violin Plot.")
        fig = px.violin(work_df, x=x_col if y_col else group_by, y=col, color=group_by, box=True)
        return _apply_theme(fig, f"Violin Plot of {col}")

    raise HTTPException(status_code=400, detail=f"Unsupported chart type: {chart_type}")
