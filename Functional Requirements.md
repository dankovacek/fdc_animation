# Functional Requirements

## Overview

This repository represents the codebase for an aggregated sequence of animated visualizations looking at applied probability theory and hydrology.

## Project metadata

Title: The metric is the message: FDC Estimation in Ungauged Basins

Author: Dan Kovacek

Version & date: v0.1, 2025-10-02.

Repo / path: .

2) Objective and audience

Goal: What viewers should learn or feel in one or two sentences.
Example: “Explain what a flow duration curve is, what it's used for, and ways it can be estimated out of sample from different input data.  Importantly, how do different performance measures interpret the accuracy of these estimates?”

Audience: graduate students in engineering or hydrology, familiar with statistics and calculus.
Example: “Graduate students in hydrotechnical engineering. Visual intuition to gain intuition about systems / equations, theory.”

Top 3 takeaways: 
* What a flow duration curve is and why it's useful.
* How to estimate FDCs in ungauged basins.
* Differences in performance evaluation metrics

2.1 Scenes

1. Introduction to Flow Duration Curves
   - Define FDC and its importance in hydrology.
   - Build a basic FDC from sample data.  
    -
    - stream points to a windowed timeseries plot
    - add horizontal lines to show 
    - add horizontal frequency histogram
    - 

2. Estimating FDCs in Ungauged Basins
   - Discuss challenges in ungauged basins.
   - Present methods for FDC estimation (e.g., regionalization, remote sensing).

3. Performance Evaluation Metrics
   - Introduce key metrics (e.g., Nash-Sutcliffe, RMSE).
   - Compare how different metrics assess FDC estimation accuracy.

4. Conclusion
   - Recap key points.
   - Encourage further exploration of FDCs in hydrology.

3) Success criteria (acceptance)

Learning outcomes: Viewer can define, recognize, apply.
Example: “Given μ, σ of ln(X), compute mean and variance of X.”

Quality bar: No visual overlaps, legible labels at 1080p, narration under 15 min.

Workflow: Break into scenes to manage workflow complexity.

Checks: Renders cleanly on fresh setup, CI passes lint and less than 1 min dry render per scene.

4) Constraints and scope

Time cap: Target runtime (e.g., 15 min).

What is out of scope: Keep the cut-line explicit.

Deadlines: First cut, review, final.

Licensing: CC0/CC-BY 4.0 assets. Note sources.

5) Technical stack

Manim version: Community v0.19.0 

Renderer: -pqh for previews, -pql for quick tests, -p -qk for final.

Python version: e.g., 3.12.

LaTeX: Needed packages: amsmath, amssymb, physics.

Fonts: Primary and fallback; path or system names.

Color palette: Named hex values.
Example: primary #1f77b4, accent #ff7f0e, neutral #555.

Resolution & frame rate: 1920×1080, 30 fps.

Output format: mp4 + thumbnail png + optional gif snippet.

6) Environment and setup

OS assumptions: Linux Ubuntu 24.

Install steps: pip commands.