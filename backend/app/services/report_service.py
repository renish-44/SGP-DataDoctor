"""Downloadable Reports & Export Service (HTML, PDF, CSV, Excel) for DataDoctor AI."""
from __future__ import annotations

import html
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..config import get_settings
from ..utils.validators import ensure_safe_path


def _generate_html_report(
    output_path: Path,
    dataset_name: str,
    eda: Dict[str, Any],
    quality: Dict[str, Any],
    cleaning_jobs: List[Dict[str, Any]],
    ai_summary: Optional[str] = None,
) -> None:
    ov = eda.get("overview", {})
    score = quality.get("quality_score", "N/A")
    health = quality.get("health_status", "Unknown")

    issues_rows = "".join(
        f"<tr><td><span class='sev sev-{i['severity'].lower()}'>{html.escape(i['severity'])}</span></td>"
        f"<td><strong>{html.escape(str(i['issue_name']))}</strong></td>"
        f"<td>{html.escape(str(i['affected_column']))}</td>"
        f"<td>{i['affected_records']} ({i['affected_percentage']}%)</td>"
        f"<td>{html.escape(str(i['suggested_solution']))}</td></tr>"
        for i in quality.get("issues", [])
    ) or "<tr><td colspan='5'>No data quality issues detected.</td></tr>"

    num_rows = "".join(
        f"<tr><td><strong>{html.escape(str(c['column']))}</strong></td>"
        f"<td>{c.get('mean', '-')}</td><td>{c.get('median', '-')}</td>"
        f"<td>{c.get('std', '-')}</td><td>{c.get('min', '-')}</td>"
        f"<td>{c.get('max', '-')}</td><td>{c.get('skewness', '-')}</td>"
        f"<td>{c.get('outliers_iqr_count', 0)}</td></tr>"
        for c in eda.get("numeric_summary", [])
    ) or "<tr><td colspan='8'>No numeric columns found.</td></tr>"

    miss_rows = "".join(
        f"<tr><td><strong>{html.escape(str(m['column']))}</strong></td>"
        f"<td>{m['missing_count']}</td><td>{m['missing_percentage']}%</td></tr>"
        for m in eda.get("missing_values", [])
    ) or "<tr><td colspan='3'>No missing values detected.</td></tr>"

    corr_rows = "".join(
        f"<tr><td>{html.escape(str(c['pair']))}</td><td>{c['correlation']}</td><td>{html.escape(str(c['direction']).title())}</td></tr>"
        for c in eda.get("correlations", {}).get("strong_pairs", [])
    ) or "<tr><td colspan='3'>No strong correlations (|r| >= 0.6) detected.</td></tr>"

    cleaning_rows = ""
    for job in cleaning_jobs[:5]:
        for log_item in job.get("changes_log", []):
            cleaning_rows += (
                f"<tr><td>{html.escape(str(log_item.get('operation', '')))}</td>"
                f"<td>{html.escape(str(log_item.get('column', '')))}</td>"
                f"<td>{html.escape(str(log_item.get('details', '')))}</td></tr>"
            )
    if not cleaning_rows:
        cleaning_rows = "<tr><td colspan='3'>No cleaning operations executed yet.</td></tr>"

    rec_items = "".join(f"<li>{html.escape(str(r))}</li>" for r in quality.get("recommendations", []))
    ai_block = (
        f"<div class='card'><h2>AI Recommendations</h2><pre class='ai-box'>{html.escape(ai_summary)}</pre></div>"
        if ai_summary
        else ""
    )

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>DataDoctor AI Report — {html.escape(dataset_name)}</title>
  <style>
    body {{ font-family: Inter, Segoe UI, Arial, sans-serif; background: #F5F7FB; color: #101B35; margin: 0; padding: 32px; }}
    .wrap {{ max-width: 1120px; margin: 0 auto; }}
    .hero {{ background: linear-gradient(135deg, #101B35, #1E3A8A); color: #fff; padding: 28px 32px; border-radius: 16px; margin-bottom: 24px; }}
    .hero h1 {{ margin: 0 0 6px; font-size: 26px; }}
    .hero p {{ margin: 0; color: #CBD5E1; }}
    .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 14px; margin-bottom: 24px; }}
    .kpi {{ background: #fff; border-radius: 12px; padding: 18px; box-shadow: 0 2px 10px rgba(16,27,53,0.06); }}
    .kpi .label {{ font-size: 12px; text-transform: uppercase; color: #64748B; letter-spacing: 0.6px; }}
    .kpi .val {{ font-size: 26px; font-weight: 700; color: #101B35; margin-top: 6px; }}
    .card {{ background: #fff; border-radius: 14px; padding: 24px; margin-bottom: 20px; box-shadow: 0 2px 12px rgba(16,27,53,0.05); }}
    .card h2 {{ margin: 0 0 14px; font-size: 18px; border-bottom: 1px solid #E2E8F0; padding-bottom: 10px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ padding: 10px 12px; border-bottom: 1px solid #E2E8F0; text-align: left; vertical-align: top; }}
    th {{ background: #F8FAFC; color: #475569; font-weight: 600; }}
    .sev {{ padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; display: inline-block; }}
    .sev-critical {{ background: #FEE2E2; color: #DC2626; }}
    .sev-high {{ background: #FFEDD5; color: #C2410C; }}
    .sev-medium {{ background: #FEF3C7; color: #B45309; }}
    .sev-low {{ background: #DCFCE7; color: #15803D; }}
    .ai-box {{ white-space: pre-wrap; font-family: inherit; background: #F8FAFC; padding: 14px; border-radius: 10px; border: 1px solid #E2E8F0; }}
    .footer {{ text-align: center; color: #64748B; font-size: 12px; margin-top: 28px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <h1>DataDoctor AI — Dataset Health Report</h1>
      <p>Dataset: <strong>{html.escape(dataset_name)}</strong> &bull; Your Intelligent Data Health Assistant</p>
    </div>
    <div class="kpis">
      <div class="kpi"><div class="label">Quality Score</div><div class="val">{score}/100 ({health})</div></div>
      <div class="kpi"><div class="label">Total Rows</div><div class="val">{ov.get('total_rows', 0):,}</div></div>
      <div class="kpi"><div class="label">Total Columns</div><div class="val">{ov.get('total_columns', 0)}</div></div>
      <div class="kpi"><div class="label">Missing Values</div><div class="val">{ov.get('total_missing_values', 0):,} ({ov.get('missing_percentage', 0)}%)</div></div>
      <div class="kpi"><div class="label">Duplicate Rows</div><div class="val">{ov.get('duplicate_rows', 0):,}</div></div>
    </div>
    <div class="card"><h2>Data Quality Issues</h2><table><thead><tr><th>Severity</th><th>Issue</th><th>Column</th><th>Affected</th><th>Suggested Solution</th></tr></thead><tbody>{issues_rows}</tbody></table></div>
    <div class="card"><h2>Numeric Statistical Summary</h2><table><thead><tr><th>Column</th><th>Mean</th><th>Median</th><th>Std</th><th>Min</th><th>Max</th><th>Skewness</th><th>Outliers (IQR)</th></tr></thead><tbody>{num_rows}</tbody></table></div>
    <div class="card"><h2>Missing Value Analysis</h2><table><thead><tr><th>Column</th><th>Missing Count</th><th>Missing %</th></tr></thead><tbody>{miss_rows}</tbody></table></div>
    <div class="card"><h2>Strong Correlations (|r| >= 0.6)</h2><table><thead><tr><th>Feature Pair</th><th>Pearson r</th><th>Direction</th></tr></thead><tbody>{corr_rows}</tbody></table></div>
    <div class="card"><h2>Cleaning Operations Log</h2><table><thead><tr><th>Operation</th><th>Column</th><th>Details</th></tr></thead><tbody>{cleaning_rows}</tbody></table></div>
    <div class="card"><h2>Recommendations</h2><ul>{rec_items}</ul></div>
    {ai_block}
    <div class="footer">Generated by DataDoctor AI &bull; {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}</div>
  </div>
</body>
</html>"""
    output_path.write_text(doc, encoding="utf-8")


def _generate_pdf_report(
    output_path: Path,
    dataset_name: str,
    eda: Dict[str, Any],
    quality: Dict[str, Any],
    cleaning_jobs: List[Dict[str, Any]],
    ai_summary: Optional[str] = None,
) -> None:
    ov = eda.get("overview", {})
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("DDTitle", parent=styles["Heading1"], textColor=colors.HexColor("#101B35"), fontSize=18, spaceAfter=6)
    h2_style = ParagraphStyle("DDH2", parent=styles["Heading2"], textColor=colors.HexColor("#2563EB"), fontSize=13, spaceBefore=12, spaceAfter=6)
    body_style = styles["BodyText"]

    story: List[Any] = [
        Paragraph("DataDoctor AI — Dataset Health Report", title_style),
        Paragraph(f"Dataset: <b>{html.escape(dataset_name)}</b> | Your Intelligent Data Health Assistant", body_style),
        Spacer(1, 10),
    ]

    summary_data = [
        ["Metric", "Value"],
        ["Quality Score", f"{quality.get('quality_score', 'N/A')}/100 ({quality.get('health_status', 'Unknown')})"],
        ["Rows x Columns", f"{ov.get('total_rows', 0):,} x {ov.get('total_columns', 0)}"],
        ["Missing Cells", f"{ov.get('total_missing_values', 0):,} ({ov.get('missing_percentage', 0)}%)"],
        ["Duplicate Rows", f"{ov.get('duplicate_rows', 0):,} ({ov.get('duplicate_percentage', 0)}%)"],
        ["Memory Footprint", f"{ov.get('memory_usage_mb', 0)} MB"],
        ["Detected Issues", str(quality.get("total_issues", 0))],
    ]
    tbl = Table(summary_data, colWidths=[180, 320])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#101B35")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F8FAFC")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(tbl)

    story.append(Paragraph("Detected Data Quality Issues", h2_style))
    issues = quality.get("issues", [])[:20]
    if issues:
        issue_rows = [["Severity", "Issue", "Column", "Affected"]]
        for item in issues:
            issue_rows.append([
                str(item["severity"]),
                str(item["issue_name"])[:40],
                str(item["affected_column"])[:24],
                f"{item['affected_records']} ({item['affected_percentage']}%)",
            ])
        itbl = Table(issue_rows, colWidths=[70, 190, 130, 110])
        itbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563EB")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(itbl)
    else:
        story.append(Paragraph("No data quality issues detected.", body_style))

    story.append(Paragraph("Recommendations", h2_style))
    for rec in quality.get("recommendations", []):
        story.append(Paragraph(f"• {html.escape(str(rec))}", body_style))

    if cleaning_jobs:
        story.append(Paragraph("Recent Cleaning Operations", h2_style))
        for log_item in cleaning_jobs[0].get("changes_log", [])[:15]:
            story.append(Paragraph(
                f"• [{html.escape(str(log_item.get('operation', '')))}] {html.escape(str(log_item.get('details', '')))}",
                body_style,
            ))

    if ai_summary:
        story.append(Paragraph("AI Assistant Insights", h2_style))
        for line in ai_summary.splitlines():
            if line.strip():
                story.append(Paragraph(html.escape(line.strip()), body_style))

    doc = SimpleDocTemplate(str(output_path), pagesize=letter)
    doc.build(story)


def generate_report_file(
    user_id: str,
    dataset_name: str,
    fmt: str,
    df: pd.DataFrame,
    eda: Dict[str, Any],
    quality: Dict[str, Any],
    cleaning_jobs: List[Dict[str, Any]],
    ai_summary: Optional[str] = None,
) -> tuple[Path, str, int]:
    settings = get_settings()
    user_dir = ensure_safe_path(settings.REPORTS_DIR, settings.REPORTS_DIR / user_id)
    user_dir.mkdir(parents=True, exist_ok=True)

    stem = Path(dataset_name).stem or "dataset"
    uid = uuid.uuid4().hex[:10]

    if fmt == "html":
        filename = f"{stem}_report_{uid}.html"
        out_path = ensure_safe_path(user_dir, user_dir / filename)
        _generate_html_report(out_path, dataset_name, eda, quality, cleaning_jobs, ai_summary)
    elif fmt == "pdf":
        filename = f"{stem}_report_{uid}.pdf"
        out_path = ensure_safe_path(user_dir, user_dir / filename)
        _generate_pdf_report(out_path, dataset_name, eda, quality, cleaning_jobs, ai_summary)
    elif fmt == "cleaned_csv":
        filename = f"{stem}_cleaned_{uid}.csv"
        out_path = ensure_safe_path(user_dir, user_dir / filename)
        df.to_csv(out_path, index=False)
    elif fmt == "cleaned_xlsx":
        filename = f"{stem}_cleaned_{uid}.xlsx"
        out_path = ensure_safe_path(user_dir, user_dir / filename)
        df.to_excel(out_path, index=False, engine="openpyxl")
    else:
        raise ValueError(f"Unsupported report format: {fmt}")

    return out_path, filename, out_path.stat().st_size
