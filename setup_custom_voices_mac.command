#!/bin/bash
# Puppet Studio - optional custom voices (voice copy) setup for Mac. Double-click (first time: right-click > Open).
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then echo "Please run start_mac.command once first, then run this file."; read -p "Press Enter to close"; exit 1; fi
echo "Installing custom voice tools. This is a big download (about 2 GB) and takes a while..."
.venv/bin/python -m pip install chatterbox-tts "setuptools<81" || { read -p "Install failed. Press Enter to close"; exit 1; }
.venv/bin/python -c "import torch;print('Apple GPU (MPS) found:',torch.backends.mps.is_available())"
echo "Done. Start Puppet Studio again with start_mac.command"
read -p "Press Enter to close"
