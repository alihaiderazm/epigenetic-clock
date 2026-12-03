#!/bin/bash
set -e
cd "$(dirname "$0")"
echo "=== run clocks ==="
python3 scripts/run_clocks.py
echo "=== plots ==="
python3 scripts/plots.py
echo "done"
