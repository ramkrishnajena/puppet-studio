#!/bin/bash
# Puppet Studio - Indic Parler voices (Rohit, Divya, Aman, Rani) setup for Mac. Double-click (first time: right-click > Open).
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then echo "Please run start_mac.command once first, then run this file."; read -p "Press Enter to close"; exit 1; fi
.venv/bin/python setup_parler.py
read -p "Press Enter to close"
