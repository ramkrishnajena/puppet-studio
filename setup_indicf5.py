#!/usr/bin/env python3
"""One-time setup of IndicF5 for the voice test page (Macs with Apple Silicon, and Windows with an NVIDIA card).

Press the button on the voice test page, or run:  .venv/bin/python setup_indicf5.py  (Windows: .venv\\Scripts\\python setup_indicf5.py)
It can be run again at any time: it carries on where it stopped. It never shows or saves your Hugging Face token.
"""
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import threading

from setup_parler import DOWNLOAD, IPV4_FIRST, LOGIN, SPARE_GB, WIN, drive, hub_dir, run, step, stop
from studio.clone import TORCH

ROOT = os.path.dirname(os.path.abspath(__file__))
ENV = os.path.join(ROOT, ".venv-indicf5")
PY = sys.executable if WIN else os.path.join(ENV, "bin", "python")  # Windows shares the PyTorch of the natural voices
MODEL, MODEL_REV = "ai4bharat/IndicF5", "fb652a96e508091045890dae5bb99fe511facbcf"
VOCODER, VOCODER_REV = "lucasnewman/vocos-mel-24khz", "ee89d00fac94b61e1235e0869f3e8d49711b7484"
TOOLS = ["mlx==0.33.0", "einops==0.8.2", "numpy>=2,<3", "pyyaml>=6", "huggingface_hub>=0.34,<1"]
PORTS = ["f5-tts-mlx==0.2.6", "vocos-mlx==0.0.7"]  # without their own lists: those ask for Chinese text tools that Hindi does not need
MODEL_GB, TOOLS_GB = 1.5, 6.0 if WIN else 0.6
FETCH = IPV4_FIRST + DOWNLOAD[len(IPV4_FIRST):DOWNLOAD.index("model = fetch(")] + r"""
model = fetch(sys.argv[1], revision=sys.argv[2], allow_patterns=["model.safetensors", "checkpoints/vocab.txt", "prompts/PAN_F_HAPPY_00001.wav"])
voc = fetch(sys.argv[3], revision=sys.argv[4], allow_patterns=["config.yaml", "model.safetensors"]) if sys.platform == "darwin" else model  # PyTorch uses the one in the model file
json.dump({"model": model, "vocoder": voc}, open(sys.argv[5] + ".part", "w", encoding="utf-8"))
os.replace(sys.argv[5] + ".part", sys.argv[5])
"""


def model_folder():
    return os.path.join(hub_dir(), "models--" + MODEL.replace("/", "--"))


def model_here():
    return os.path.exists(os.path.join(model_folder(), "snapshots", MODEL_REV, "model.safetensors"))


def check_disk(tools_gb):
    model_gb = 0 if model_here() else MODEL_GB
    free, need = min(drive(ENV)[1], drive(hub_dir())[1]), tools_gb + model_gb + SPARE_GB
    print(f"Disk: {free:.1f} GB free, {need:.1f} GB needed (tools {tools_gb} GB, model {model_gb} GB, and {SPARE_GB:.0f} GB left free).", flush=True)
    if free < need:
        stop(f"NOT ENOUGH DISK SPACE. Nothing was downloaded. Free up {need - free:.1f} GB more, then run this setup again.")


def progress(done):
    while not done.wait(10):
        try:
            blobs = os.path.join(model_folder(), "blobs")
            gb = max((os.path.getsize(os.path.join(blobs, f)) for f in os.listdir(blobs)), default=0) / 1e9
            step(f"Downloading IndicF5: {gb:.2f} of 1.40 GB")
        except OSError:
            pass


def windows_tools():
    """PyTorch for the NVIDIA card. It is there already when the natural voices are set up."""
    step("Checking the tools")
    if any(importlib.util.find_spec(m) is None for m in ("torch", "torchaudio", "safetensors", "huggingface_hub", "requests")):
        check_disk(TOOLS_GB)
        step("Downloading PyTorch for your NVIDIA card (about 2.6 GB)")
        run([PY, "-m", "pip", "install", *TORCH, "--index-url", "https://download.pytorch.org/whl/cu126"], "Could not install PyTorch.")
        run([PY, "-m", "pip", "install", "numpy", "safetensors", "huggingface_hub>=0.34", "requests"], "Could not install the tools. Check your internet.")
    p = subprocess.run([PY, "-c", "import torch, torchaudio; print('cuda' if torch.cuda.is_available() else 'no card')"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if "WinError 4551" in p.stderr:
        stop("Windows (Smart App Control) does not let PyTorch start on this computer, so IndicF5 cannot run here.",
             "Nothing is broken: the Microsoft Edge voices still work.")
    if p.stdout.strip() != "cuda":
        stop("PyTorch cannot use the NVIDIA card. Update the card's driver, then run this setup again.", *p.stderr.strip().splitlines()[-1:])
    os.makedirs(ENV, exist_ok=True)


def main():
    if not WIN and (sys.platform != "darwin" or platform.machine() != "arm64") or WIN and not shutil.which("nvidia-smi"):
        stop("IndicF5 needs a Mac with Apple Silicon (M1 or newer), or Windows with an NVIDIA card.")
    tools_done = os.path.join(ENV, "tools.json")
    try:
        with open(tools_done, encoding="utf-8") as f:
            have = json.load(f) == TOOLS + PORTS
    except (OSError, ValueError):
        have = False
    if WIN:
        windows_tools()
        have = True
    step("Checking disk space")
    check_disk(0 if have else TOOLS_GB)
    if not have:
        if sys.version_info[:2] < (3, 11):
            stop(f"IndicF5 needs Python 3.11 or newer, and this is {sys.version.split()[0]}.")
        step("Installing the tools (about 0.4 GB)")
        if not os.path.isfile(PY):
            run([sys.executable, "-m", "venv", ENV], "Could not make the .venv-indicf5 folder.")
        pip = [PY, "-c", IPV4_FIRST + "import runpy; runpy.run_module('pip', run_name='__main__')", "install", "--no-cache-dir", "--disable-pip-version-check", "--only-binary", ":all:"]
        run(pip + TOOLS, "Could not install the tools. Check your internet.")
        run(pip + ["--no-deps"] + PORTS, "Could not install the voice tools.")
        with open(tools_done, "w", encoding="utf-8") as f:
            json.dump(TOOLS + PORTS, f)
    if not model_here():
        step("Checking your Hugging Face login")
        code = subprocess.call([PY, "-c", LOGIN, MODEL])
        if code in (10, 12):
            stop("LOGIN NEEDED. " + ("You are not logged in to Hugging Face on this computer." if code == 10 else "Hugging Face did not accept the saved login."),
                 f'Open Terminal and run:  "{os.path.join(os.path.dirname(PY), "hf")}" auth login', "Paste a token with the Read type there, not here. Then press the button again.")
        if code == 11:
            stop("TERMS NEEDED. Your Hugging Face account has not accepted the terms of IndicF5 yet.",
                 f"1. Open https://huggingface.co/{MODEL} with the same account you used for Parler.", "2. Read the terms and accept them there.",
                 "3. Come back and press the button again. No new token is needed.")
        if code:
            stop("Could not reach Hugging Face. Check your internet and press the button again.")
    check_disk(0)
    step("Downloading IndicF5 (1.4 GB, once)")
    done = threading.Event()
    threading.Thread(target=progress, args=(done,), daemon=True).start()
    try:
        run([PY, "-c", FETCH, MODEL, MODEL_REV, VOCODER, VOCODER_REV, os.path.join(ENV, "ready.json")], "The model could not be downloaded.")
    finally:
        done.set()
    step("Done")
    print("IndicF5 is ready.", flush=True)


if __name__ == "__main__":
    main()
