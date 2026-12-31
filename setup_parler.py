#!/usr/bin/env python3
"""One-time setup of the Indic Parler voices (Hindi: Rohit, Divya, Aman, Rani. Odia: Manas, Debjani) for Puppet Studio, on Mac and Windows.

Run setup_parler_mac.command or setup_parler_windows.bat, or press the button in the Audio tab.
It can be run again at any time: it carries on where it stopped. Your token is never shown or saved by this file;
Hugging Face's own login keeps it.
"""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
ENV = os.path.join(ROOT, ".venv-parler")
WIN = os.name == "nt"
BIN = os.path.join(ENV, "Scripts" if WIN else "bin")
PY = os.path.join(BIN, "python.exe" if WIN else "python")
MODEL = "ai4bharat/indic-parler-tts"
REVISION = "660bc53c64ae83150613264111708a0465211237"
MODEL_FILES = ["*.json", "tokenizer.model", "model.safetensors"]
MODEL_GB = 3.8
SPARE_GB = 2.0  # always left free for the computer itself
PARLER = "https://github.com/huggingface/parler-tts/archive/d108732cd57788ec86bc857d99a6cabd66663d68.zip"
TOOLS = "descript-audiotools @ https://github.com/descriptinc/audiotools/archive/348ebf2034ce24e2a91a553e3171cb00c0c71678.zip"
SENTENCEPIECE = "sentencepiece==0.2.1"  # newer ones need protobuf 7, and the other tools need protobuf 4
TERMS = f"https://huggingface.co/{MODEL}"
os.environ.update(PYTHONUTF8="1", HF_HUB_DISABLE_XET="1", HF_HUB_DISABLE_TELEMETRY="1", PIP_DISABLE_PIP_VERSION_CHECK="1")


def step(text):
    print("== " + text, flush=True)


def stop(*lines):
    print("\n" + "\n".join(lines), flush=True)
    sys.exit(1)


def run(cmd, fail):
    if subprocess.call(cmd) != 0:
        stop(fail, "Nothing is broken: your other voices still work. Run this setup again to carry on.")


def hub_dir():
    home = os.environ.get("HF_HOME") or os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache"), "huggingface")
    return os.environ.get("HF_HUB_CACHE") or os.path.join(home, "hub")


def drive(path):
    """(id of the disk, free GB) of the nearest folder that exists"""
    while not os.path.isdir(path):
        path = os.path.dirname(path)
    return os.stat(path).st_dev, shutil.disk_usage(path).free / 1e9


def model_here():
    return os.path.exists(os.path.join(hub_dir(), "models--" + MODEL.replace("/", "--"), "snapshots", REVISION, "model.safetensors"))


def check_disk(tools_gb):
    need, names = {}, {}
    for path, gb, what in ((ENV, tools_gb, "tools"), (hub_dir(), 0 if model_here() else MODEL_GB, "voice model")):
        if gb:
            d, free = drive(path)
            need.setdefault(d, [0, free])[0] += gb
            names.setdefault(d, []).append(f"{what} {gb:.1f} GB")
    for d, (gb, free) in need.items():
        total = gb + SPARE_GB
        print(f"Disk: {free:.1f} GB free, {total:.1f} GB needed ({', '.join(names[d])}, and {SPARE_GB:.0f} GB left free).", flush=True)
        if free < total:
            stop(f"NOT ENOUGH DISK SPACE. Nothing was downloaded. Free up {total - free:.1f} GB more, then run this setup again.")


def find_python():
    if (3, 9) <= sys.version_info[:2] <= (3, 13):
        return [sys.executable]
    for v in ("3.13", "3.12", "3.11", "3.10"):
        cmd = ["py", "-" + v] if WIN else ["python" + v]
        if shutil.which(cmd[0]) and subprocess.call(cmd + ["-c", ""], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
            return cmd
    stop(f"These voices need Python 3.9 to 3.13, and this is {sys.version.split()[0]}.",
         "Install Python 3.12 from https://www.python.org/downloads/ and run this setup again.")


IPV4_FIRST = r"""
import socket
_look = socket.getaddrinfo  # on some networks IPv6 hangs for minutes, so IPv4 is tried first
socket.getaddrinfo = lambda *a, **k: sorted(_look(*a, **k), key=lambda x: x[0] != socket.AF_INET)
"""
LOGIN = IPV4_FIRST + r"""
import sys
from huggingface_hub import HfApi, get_token
from huggingface_hub.errors import GatedRepoError
if not get_token(): sys.exit(10)
try: HfApi().whoami()
except Exception as e: sys.exit(12 if getattr(getattr(e, "response", None), "status_code", 0) == 401 else 13)
try: HfApi().auth_check(sys.argv[1])
except GatedRepoError: sys.exit(11)
except Exception: sys.exit(13)
"""
DOWNLOAD = IPV4_FIRST + r"""
import json, os, sys, time
import requests
from huggingface_hub import snapshot_download
def fetch(*a, **k):
    # a dropped connection is tried again, and carries on from the part already saved
    for n in range(1, 21):
        try: return snapshot_download(*a, **k)
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout, requests.exceptions.ChunkedEncodingError) as e:
            if n == 20: raise
            print(f"The internet connection dropped ({type(e).__name__}). Carrying on in {min(5 * n, 30)} seconds (try {n + 1} of 20).", flush=True)
            time.sleep(min(5 * n, 30))
model = fetch(sys.argv[1], revision=sys.argv[2], allow_patterns=json.loads(sys.argv[3]))
name = json.load(open(os.path.join(model, "config.json"), encoding="utf-8"))["text_encoder"]["_name_or_path"]
tok = fetch(name, allow_patterns=["config.json", "spiece.model", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json"])
from transformers import AutoTokenizer
AutoTokenizer.from_pretrained(model); AutoTokenizer.from_pretrained(tok)
json.dump({"model": model, "tokenizer": tok}, open(sys.argv[4] + ".part", "w", encoding="utf-8"))
os.replace(sys.argv[4] + ".part", sys.argv[4])
"""


def main():
    nvidia = WIN and shutil.which("nvidia-smi")
    tools_done = os.path.join(ENV, "tools.json")
    want = {"parler": PARLER, "tools": TOOLS, "sentencepiece": SENTENCEPIECE, "nvidia": bool(nvidia)}
    try:
        with open(tools_done, encoding="utf-8") as f:
            have = json.load(f) == want
    except (OSError, ValueError):
        have = False
    step("Checking disk space")
    tools_gb = 0 if have else 9.0 if nvidia else 2.0  # with room for the files while they unpack
    check_disk(tools_gb)
    pip = [PY, "-m", "pip", "install", "--no-cache-dir", "--prefer-binary"]
    if not os.path.isfile(PY):
        step("Making a separate folder for these voices")
        run(find_python() + ["-m", "venv", ENV], "Could not make the .venv-parler folder.")
    if subprocess.call([PY, "-c", "import huggingface_hub"], stderr=subprocess.DEVNULL) != 0:
        step("Installing the Hugging Face login tool")
        run(pip + ["huggingface_hub>=0.34,<1"], "Could not install it. Check your internet.")
    if not model_here():
        step("Checking your Hugging Face login")
        code = subprocess.call([PY, "-c", LOGIN, MODEL])
        hf = f'"{os.path.join(BIN, "hf.exe" if WIN else "hf")}" auth login'
        if code in (10, 12):
            stop("LOGIN NEEDED. " + ("You are not logged in to Hugging Face on this computer yet." if code == 10 else "Hugging Face did not accept the saved login."),
                 "1. Make a token with the Read type at https://huggingface.co/settings/tokens",
                 "2. Open " + ("Command Prompt" if WIN else "Terminal") + " and run:  " + hf,
                 "3. Paste the token there and press Enter (it stays invisible). Do not type it into Puppet Studio.",
                 "4. Run this setup again.")
        if code == 11:
            stop("TERMS NEEDED. This Hugging Face account has not accepted the terms of the model.",
                 f"Open {TERMS} with the same account, accept, then run this setup again.",
                 "If your token is fine-grained, also allow it to read public gated repositories.")
        if code:
            stop("Could not reach Hugging Face. Check your internet and run this setup again.")
    if not have:
        if nvidia:
            step("Downloading PyTorch for your NVIDIA card (about 3 GB)")
            run(pip + ["torch==2.7.1", "torchaudio==2.7.1", "--index-url", "https://download.pytorch.org/whl/cu128"], "Could not install PyTorch.")
        else:
            step("Downloading PyTorch")
            run(pip + ["torch==2.7.1", "torchaudio==2.7.1"], "Could not install PyTorch.")
        step("Installing Parler-TTS")
        run(pip + ["setuptools<81", "transformers==4.46.1", SENTENCEPIECE, "protobuf>=4,<5", TOOLS, "descript-audio-codec==1.0.0"],
            "Could not install the voice tools.")
        run(pip + ["--no-deps", PARLER], "Could not install Parler-TTS.")
        run([PY, "-c", "import parler_tts"], "Parler-TTS does not start on this computer.")
        with open(tools_done, "w", encoding="utf-8") as f:
            json.dump(want, f)
    check_disk(0)
    step("Downloading the voice model (3.8 GB, once)")
    run([PY, "-c", DOWNLOAD, MODEL, REVISION, json.dumps(MODEL_FILES), os.path.join(ENV, "ready.json")],
        "The voice model could not be downloaded or opened.")
    step("Done")
    print("Rohit, Divya, Aman, Rani (Hindi) and Manas, Debjani (Odia) are ready. Pick them in a character's Edit window.", flush=True)


if __name__ == "__main__":
    main()
