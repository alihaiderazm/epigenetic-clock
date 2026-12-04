#!/bin/bash
# Rebuilds results, figures and the browser data from data/processed.
# Run scripts/01_get_data.py first only if data/processed is missing (1.2 GB download).
set -e
cd "$(dirname "$0")"
echo "=== 02 run clocks ==="
python3 scripts/02_run_clocks.py
echo "=== 03 phase I figures ==="
python3 scripts/03_phase1_figures.py
echo "=== 04 phase II analysis ==="
python3 scripts/04_phase2_analysis.py
echo "=== 05 contributions (Abrar) ==="
python3 scripts/05_cpg_contributions_abrar.py
echo "done"
