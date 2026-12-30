#!/bin/bash
# Puppet Studio - Mac start. Double-click this file (first time: right-click > Open).
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  echo "First start: setting up (one time, needs internet)..."
  python3 -m venv .venv || { echo "Python 3 is needed. Install it from https://www.python.org/downloads/ and try again."; read -p "Press Enter to close"; exit 1; }
fi
if [ ! -f .venv/.installed ]; then
  .venv/bin/python -m pip install --upgrade pip && .venv/bin/python -m pip install -r requirements.txt && touch .venv/.installed || { read -p "Install failed. Press Enter to close"; exit 1; }
fi
.venv/bin/python run.py
