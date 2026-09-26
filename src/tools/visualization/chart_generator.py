# -*- coding: utf-8 -*-
"""
src/tools/visualization/chart_generator.py

Generate Chart Tool — Component 6 of the AnalyticsFlow system.

This is a DETERMINISTIC EXECUTION TOOL. It does not make any analytical decisions.
The Supervisor is solely responsible for:
  - Deciding whether a chart is required
  - Selecting the chart type
  - Extracting the numbers from established_facts
  - Defining x_axis, y_axis, and title

This tool is solely responsible for:
  - Validating the incoming request
  - Generating the chart using Matplotlib
  - Saving it to disk as a .png artifact
  - Returning a structured ChartResult

Supported chart types: bar, line, scatter, pie, histogram, area

Architecture:
    SUPERVISOR
        │
    SupervisorToChartToolPayload
        │
        ▼
    generate_chart()
        │
    Validate Input
        │
        ▼
    Chart Engine (Matplotlib)
        │
        ▼
    Chart saved → scratch/charts/<chart_id>.png
        │
        ▼
    ChartResult returned to Supervisor
"""

import os
import uuid
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# The exact set of supported chart types (Section 6.8)
SUPPORTED_CHART_TYPES = {"bar", "line", "scatter", "pie", "histogram", "area"}

# Output directory for chart artifacts
CHART_OUTPUT_DIR = os.path.join("scratch", "charts")


# ---------------------------------------------------------
# Return Schema
# ---------------------------------------------------------

class ChartResult:
    """Structured result returned by the chart tool to the Supervisor (Section 6.12)."""

    def __init__(
        self,
        status: str,
        chart_id: Optional[str] = None,
        chart_type: Optional[str] = None,
        chart_path: Optional[str] = None,
        error: Optional[str] = None,
    ):
        self.status = status          # "success" | "error"
        self.chart_id = chart_id
        self.chart_type = chart_type
        self.chart_path = chart_path  # Absolute path to the saved .png
        self.error = error

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "chart_id": self.chart_id,
            "chart_type": self.chart_type,
            "chart_path": self.chart_path,
            "error": self.error,
        }


# ---------------------------------------------------------
# Validation (Section 6.10)
# ---------------------------------------------------------

def _validate_request(
    chart_type: str,
    data: List[Dict[str, Any]],
    x_axis: str,
    y_axis: Optional[str],
) -> Optional[str]:
    """
    Validate the chart request before attempting to render.
    Returns an error string if invalid, None if valid.
    """
    if chart_type not in SUPPORTED_CHART_TYPES:
        return (
            f"Unsupported chart type '{chart_type}'. "
            f"Supported types: {sorted(SUPPORTED_CHART_TYPES)}"
        )

    if not data:
        return "Chart data is empty. The Supervisor must provide non-empty data."

    if not x_axis:
        return "x_axis field is missing from the chart request."

    if chart_type != "histogram" and not y_axis:
        return f"y_axis is required for chart type '{chart_type}'."

    # Verify x_axis exists in data records
    sample = data[0]
    if x_axis not in sample:
        available = list(sample.keys())
        return (
            f"x_axis '{x_axis}' not found in data. "
            f"Available keys: {available}"
        )

    if y_axis and y_axis not in sample:
        available = list(sample.keys())
        return (
            f"y_axis '{y_axis}' not found in data. "
            f"Available keys: {available}"
        )

    return None  # All valid


# ---------------------------------------------------------
# Chart Rendering Engine
# ---------------------------------------------------------

def _render_chart(
    chart_type: str,
    data: List[Dict[str, Any]],
    x_axis: str,
    y_axis: Optional[str],
    title: str,
    chart_path: str,
) -> None:
    """
    Renders the chart using Matplotlib and saves it to disk.
    This function does NOT make any analytical decisions.
    """
    import matplotlib
    matplotlib.use("Agg")  # Non-interactive backend safe for subprocess/server use
    import matplotlib.pyplot as plt

    x_values = [str(row[x_axis]) for row in data]
    y_values = [float(row[y_axis]) for row in data] if y_axis else None

    fig, ax = plt.subplots(figsize=(10, 6))
    fig.patch.set_facecolor("#1e1e2e")
    ax.set_facecolor("#1e1e2e")

    # Color palette — high contrast per user preference (Global Memory)
    bar_color = "#7c3aed"
    line_color = "#06b6d4"
    accent     = "#f59e0b"

    if chart_type == "bar":
        bars = ax.bar(x_values, y_values, color=bar_color, edgecolor="#2d2d3f", linewidth=0.8)
        # Add value labels on bars
        for bar in bars:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() * 1.01,
                f"{bar.get_height():,.0f}",
                ha="center", va="bottom", color="white", fontsize=8
            )
        ax.set_xlabel(x_axis, color="white")
        ax.set_ylabel(y_axis, color="white")

    elif chart_type == "line":
        ax.plot(x_values, y_values, color=line_color, linewidth=2.5, marker="o", markersize=5)
        ax.fill_between(range(len(x_values)), y_values, alpha=0.15, color=line_color)
        ax.set_xticks(range(len(x_values)))
        ax.set_xticklabels(x_values, rotation=45, ha="right")
        ax.set_xlabel(x_axis, color="white")
        ax.set_ylabel(y_axis, color="white")

    elif chart_type == "scatter":
        ax.scatter(x_values, y_values, color=accent, s=60, edgecolors=bar_color, linewidths=0.8)
        ax.set_xlabel(x_axis, color="white")
        ax.set_ylabel(y_axis, color="white")

    elif chart_type == "pie":
        wedge_colors = [
            "#7c3aed", "#06b6d4", "#f59e0b", "#10b981",
            "#ef4444", "#8b5cf6", "#3b82f6", "#f97316",
        ]
        ax.pie(
            y_values,
            labels=x_values,
            colors=wedge_colors[:len(x_values)],
            autopct="%1.1f%%",
            textprops={"color": "white"},
        )

    elif chart_type == "histogram":
        # For histogram, x_values are treated as raw numeric data
        raw_vals = [float(row[x_axis]) for row in data]
        ax.hist(raw_vals, bins=15, color=bar_color, edgecolor="#2d2d3f")
        ax.set_xlabel(x_axis, color="white")
        ax.set_ylabel("Frequency", color="white")

    elif chart_type == "area":
        ax.fill_between(range(len(x_values)), y_values, alpha=0.4, color=bar_color)
        ax.plot(range(len(x_values)), y_values, color=line_color, linewidth=2)
        ax.set_xticks(range(len(x_values)))
        ax.set_xticklabels(x_values, rotation=45, ha="right")
        ax.set_xlabel(x_axis, color="white")
        ax.set_ylabel(y_axis, color="white")

    # Shared styling
    ax.set_title(title, color="white", fontsize=13, fontweight="bold", pad=14)
    ax.tick_params(colors="white")
    for spine in ax.spines.values():
        spine.set_edgecolor("#2d2d3f")

    plt.tight_layout()
    plt.savefig(chart_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


# ---------------------------------------------------------
# Public Interface — called by the Chart Node
# ---------------------------------------------------------

def generate_chart(
    chart_type: str,
    data: List[Dict[str, Any]],
    x_axis: str,
    title: str,
    y_axis: Optional[str] = None,
) -> ChartResult:
    """
    Main entry point for the Generate Chart Tool.

    Args:
        chart_type:  One of: bar, line, scatter, pie, histogram, area
        data:        List of dicts containing the structured result rows.
                     Example: [{"sales_rep": "Alice", "revenue": 49968.99}, ...]
                     The Supervisor MUST extract these numbers from established_facts before calling.
        x_axis:      The key in each dict row to use as the X axis (categories).
        y_axis:      The key in each dict row to use as the Y axis (values). Not required for histogram.
        title:       Chart title decided by the Supervisor.

    Returns:
        ChartResult with status, chart_id, and chart_path on success.
    """
    # ── Step 1: Validate (Section 6.10) ─────────────────────────────────────
    error = _validate_request(chart_type, data, x_axis, y_axis)
    if error:
        logger.error(f"[ChartTool] Validation failed: {error}")
        print(f"[ChartTool] Validation error: {error}")
        return ChartResult(status="error", error=error)

    # ── Step 2: Set up output directory ─────────────────────────────────────
    os.makedirs(CHART_OUTPUT_DIR, exist_ok=True)
    chart_id   = f"chart_{uuid.uuid4().hex[:10]}"
    chart_path = os.path.abspath(os.path.join(CHART_OUTPUT_DIR, f"{chart_id}.png"))

    # ── Step 3: Render (Section 6.17 — deterministic execution) ─────────────
    try:
        print(f"[ChartTool] Generating '{chart_type}' chart: '{title}'")
        _render_chart(chart_type, data, x_axis, y_axis, title, chart_path)
        print(f"[ChartTool] Chart saved -> {chart_path}")
        return ChartResult(
            status="success",
            chart_id=chart_id,
            chart_type=chart_type,
            chart_path=chart_path,
        )
    except Exception as e:
        error_msg = f"Chart rendering failed: {e}"
        logger.error(f"[ChartTool] {error_msg}")
        print(f"[ChartTool] Error: {error_msg}")
        return ChartResult(status="error", error=error_msg)
