"""Runs inside .venv-parler (never inside the app itself) and makes speech with ai4bharat/indic-parler-tts.

Reads one JSON request per line: {"text": [parts], "caption": "...", "seed": 1, "out": "file.wav"}
Answers one JSON line: {"ok": true, "seconds": 2.1} or {"ok": false, "error": "..."}
It ends by itself when the app closes.
"""
import json
import os
import sys
import wave

os.environ["HF_HUB_OFFLINE"] = "1"  # the model is on this computer already
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
os.environ.setdefault("PYTORCH_MPS_HIGH_WATERMARK_RATIO", "0.9")
os.environ.setdefault("PYTORCH_MPS_LOW_WATERMARK_RATIO", "0.6")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

answers = os.fdopen(os.dup(1), "w", encoding="utf-8")
os.dup2(2, 1)  # anything a library prints goes to the log, not into the answers


def answer(**kw):
    answers.write(json.dumps(kw) + "\n")
    answers.flush()


def load(model_dir, tok_dir, device):
    import torch
    from parler_tts import ParlerTTSForConditionalGeneration
    from transformers import AutoTokenizer
    # half size numbers on a graphics chip: about 2 GB of memory instead of 4
    dtype = torch.float32 if device == "cpu" else torch.bfloat16
    m = ParlerTTSForConditionalGeneration.from_pretrained(model_dir, torch_dtype=dtype, attn_implementation="eager")
    m.audio_encoder.to(torch.float32)  # the part that makes the sound itself needs full precision
    m = m.to(device).eval()
    return m, AutoTokenizer.from_pretrained(model_dir), AutoTokenizer.from_pretrained(tok_dir)


def make(loaded, device, req):
    import numpy as np
    import torch
    m, tok, dtok = loaded
    rate = int(m.config.sampling_rate)
    d = dtok(req["caption"], return_tensors="pt").to(device)
    pieces = []
    for part in req["text"]:
        torch.manual_seed(int(req["seed"]))
        t = tok(part, return_tensors="pt").to(device)
        with torch.inference_mode():
            g = m.generate(input_ids=d.input_ids, attention_mask=d.attention_mask,
                           prompt_input_ids=t.input_ids, prompt_attention_mask=t.attention_mask)
        a = np.atleast_1d(g.to(torch.float32).cpu().numpy().squeeze())
        if a.size < rate // 10 or not np.isfinite(a).all() or float(np.abs(a).max()) < 1e-3:
            raise RuntimeError("the model made no sound for this line")
        if pieces:
            pieces.append(np.zeros(int(rate * 0.18), dtype=np.float32))
        pieces.append(a)
    a = np.concatenate(pieces)
    tmp = req["out"] + ".part"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())
    os.replace(tmp, req["out"])
    return a.size / rate


def main():
    model_dir, tok_dir = sys.argv[1], sys.argv[2]
    try:
        import torch
        device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
        try:
            loaded = load(model_dir, tok_dir, device)
        except Exception as e:
            if device == "cpu":
                raise
            print(f"{device} did not work ({e}), using the processor", file=sys.stderr)
            device = "cpu"
            loaded = load(model_dir, tok_dir, device)
    except Exception as e:
        return answer(ok=False, error=f"could not load the model: {e}"[:300])
    answer(ok=True, device=device)
    for line in sys.stdin:
        try:
            answer(ok=True, seconds=make(loaded, device, json.loads(line)))
        except Exception as e:
            import traceback
            traceback.print_exc()
            answer(ok=False, error=str(e)[:300])


if __name__ == "__main__":
    main()
