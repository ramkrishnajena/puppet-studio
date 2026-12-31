"""Runs as its own program (never inside the app itself) and makes speech with ai4bharat/IndicF5: on Apple graphics with MLX,
and on Windows with an NVIDIA card with PyTorch (indicf5_torch.py).

Reads one JSON request per line: {"text": [parts], "ref": "voice.wav", "ref_text": "what is said in it", "seed": 1, "speed": 1, "out": "file.wav"}
Answers one JSON line: {"ok": true, "seconds": 2.1} or {"ok": false, "error": "..."}

The way IndicF5's weights fit into f5-tts-mlx (names, layouts and the older order of the position step) comes from
indic-f5-mlx by Yogen Ghodke (MIT, https://huggingface.co/yogenghodke/indic-f5-mlx), built on f5-tts-mlx by
Lucas Newman (MIT). The sampling follows the original F5-TTS (Euler, 32 steps), which needs less memory than that port,
and text without a full stop at the end is spoken too.
"""
import importlib.util
import json
import os
import sys
import types
import wave

from voice_clip import RATE, read_wav, tidy, voiced  # the file next to this one

os.environ["HF_HUB_OFFLINE"] = "1"  # the model is on this computer already

HOP, STEPS, CFG = 256, 32, 2.0
SHAPE = dict(dim=1024, depth=22, heads=16, ff_mult=2, text_dim=512, conv_layers=4)


def f5_parts():
    """f5-tts-mlx without its Chinese text tools: only the network and the sound analysis are needed."""
    if "f5_tts_mlx" not in sys.modules:
        spec = importlib.util.find_spec("f5_tts_mlx")
        pkg = types.ModuleType("f5_tts_mlx")
        pkg.__path__ = list(spec.submodule_search_locations)
        sys.modules["f5_tts_mlx"] = pkg
    import mlx.core as mx
    from f5_tts_mlx import audio, dit
    from f5_tts_mlx.rope import apply_rotary_pos_emb

    def attention(self, x, mask=None, rope=None):
        # IndicF5 is F5-TTS version 0: the position step comes before the split into heads
        b, n, _ = x.shape
        q, k, v = self.to_q(x), self.to_k(x), self.to_v(x)
        if rope is not None:
            q, k = apply_rotary_pos_emb(q, rope[0], 1.0), apply_rotary_pos_emb(k, rope[0], 1.0)
        q, k, v = (a.reshape(b, n, self.heads, -1).transpose(0, 2, 1, 3) for a in (q, k, v))
        out = mx.fast.scaled_dot_product_attention(q, k, v, scale=q.shape[-1] ** -0.5)
        return self.to_out(out.transpose(0, 2, 1, 3).reshape(b, n, -1))

    dit.Attention.__call__ = attention
    return mx, dit, audio


def convert(weights):
    """PyTorch names and layouts -> MLX ones."""
    out = {}
    for k, v in weights.items():
        k = k.replace("ema_model.", "").replace("_orig_mod.", "")
        if not k.startswith("transformer."):
            continue  # the vocoder in the file and the training counters
        k = k[len("transformer."):]
        for a, b in ((".to_out", ".to_out.layers"), (".text_blocks", ".text_blocks.layers"), (".ff.ff.0.0", ".ff.ff.layers.0.layers.0"),
                     (".ff.ff.2", ".ff.ff.layers.2"), (".time_mlp", ".time_mlp.layers"), (".conv1d", ".conv1d.layers")):
            if a in "." + k:
                k = ("." + k).replace(a, b)[1:]
                break
        if k.endswith((".dwconv.weight", ".conv1d.layers.0.weight", ".conv1d.layers.2.weight")):
            v = v.swapaxes(1, 2)
        out[k] = v
    return out


def build(weights, shape=SHAPE):
    mx, dit, _ = f5_parts()
    w = convert(weights)
    w.pop("rotary_embed.inv_freq", None)
    net = dit.DiT(**shape, text_num_embeds=w["text_embed.text_embed.weight"].shape[0] - 1, text_mask_padding=False)
    net.load_weights([(k, v) for k, v in w.items()] + [("rotary_embed.inv_freq", net.rotary_embed.inv_freq)])
    net.eval()
    mx.eval(net.parameters())
    return net


def sample(net, cond, ids, frames, noise, steps=STEPS, cfg=CFG):
    """Turns noise into sound frames after the reference ones. Each step is finished before the next, to keep memory low."""
    import mlx.core as mx
    known = cond.shape[1]
    step_cond = mx.pad(cond, [(0, 0), (0, frames - known), (0, 0)])
    t = mx.linspace(0, 1, steps + 1)
    t = t - (mx.cos(mx.pi / 2 * t) - 1 + t)
    x = noise
    for i in range(steps):
        a = net(x=x, cond=step_cond, text=ids, time=t[i], drop_audio_cond=False, drop_text=False)
        b = net(x=x, cond=step_cond, text=ids, time=t[i], drop_audio_cond=True, drop_text=True)
        x = x + (t[i + 1] - t[i]) * (a + (a - b) * cfg)
        mx.eval(x)
    return x[:, known:]


class Mlx:
    """The Mac side: hear() turns the sample into frames, say() speaks. indicf5_torch.Engine is the same for Windows."""

    def __init__(self, model_dir, vocoder_dir):
        mx, _, audio = f5_parts()
        from vocos_mlx import Vocos
        mx.set_cache_limit(256 * 1024 * 1024)  # give memory back between lines, for Macs with 8 GB
        self.net = build(mx.load(os.path.join(model_dir, "model.safetensors")))
        self.vocos, self.mel = Vocos.from_pretrained(vocoder_dir), audio.MelSpec()

    def hear(self, a):
        return sound_frames(self.mel, a)

    def say(self, cond, ids, frames, seed, steps, cfg):
        import mlx.core as mx
        import numpy as np
        mx.random.seed(seed)
        got = sample(self.net, cond, mx.array([ids]), frames, mx.random.normal((1, frames, cond.shape[2])), steps, cfg)
        return np.array(self.vocos.decode(got)).reshape(-1)


def load(model_dir, vocoder_dir):
    with open(os.path.join(model_dir, "checkpoints", "vocab.txt"), encoding="utf-8") as f:
        vocab = {line.rstrip("\n"): i for i, line in enumerate(f)}
    if sys.platform == "darwin":
        return Mlx(model_dir, vocoder_dir), vocab
    from indicf5_torch import Engine  # the file next to this one
    return Engine(model_dir), vocab


def sound_frames(mel, a):
    """The same numbers as the original PyTorch code, whose clip ends are mirrored instead of silent."""
    import mlx.core as mx
    import numpy as np
    return mel(mx.array(np.pad(a, 512, mode="reflect")))[:, 2:3 + a.size // HOP]


def ending(ref_text):
    """The sample's text ends the way the model was trained: a full stop and a space."""
    r = ref_text.strip()
    return r + (" " if r.endswith(".") else ". ")


def frames_for(known, ref_text, text, speed=1.0):
    return known + int(known / len(ref_text.encode("utf-8")) * len(text.encode("utf-8")) / speed)


def make(loaded, req):
    import numpy as np
    engine, vocab = loaded
    ref = read_wav(req["ref"])
    loud = float(np.sqrt(np.mean(ref ** 2))) if ref.size else 0
    if loud < 1e-4:
        raise RuntimeError("the sample clip is silent")
    if loud < 0.1:
        ref = ref * (0.1 / loud)
    ref = tidy(ref)
    cond = engine.hear(np.concatenate([ref, np.zeros(RATE // 20, dtype=np.float32)]))
    ref_text, pieces = ending(req["ref_text"]), []
    for part in req["text"]:
        text = ref_text + part
        ids = [vocab.get(c, 0) for c in text]
        frames = max(frames_for(cond.shape[1], ref_text, part, float(req.get("speed") or 1)), cond.shape[1] + 60, len(text) + 1)
        if frames > 3300:  # 35 seconds
            raise RuntimeError("the sample clip and the sentence are too long together")
        for again in (0, 1):
            a = engine.say(cond, ids, frames, int(req["seed"]) + again, STEPS, CFG).astype(np.float32)
            good = a.size >= RATE // 10 and bool(np.isfinite(a).all()) and float(np.abs(a).max()) >= 1e-3
            share = float(voiced(a).mean()) if good else 0
            print(f"sample {ref.size / RATE:.1f}s, line {a.size / RATE:.1f}s, speech in {share:.0%} of it, try {again + 1}", file=sys.stderr, flush=True)
            if share >= 0.4:
                break
        else:
            raise RuntimeError("Most of the line came out silent, twice. Check that the words are exactly what is said in the sample clip, or pick another clip")
        if pieces:
            pieces.append(np.zeros(int(RATE * 0.12), dtype=np.float32))
        pieces.append(a)
    a = np.concatenate(pieces)
    a = a * min(0.1 / max(float(np.sqrt(np.mean(a ** 2))), 1e-6), 0.97 / float(np.abs(a).max()))
    tmp = req["out"] + ".part"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())
    os.replace(tmp, req["out"])
    return a.size / RATE


def main():
    answers = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)  # anything a library prints goes to the log, not into the answers

    def answer(**kw):
        answers.write(json.dumps(kw) + "\n")
        answers.flush()

    try:
        loaded = load(sys.argv[1], sys.argv[2])
    except Exception as e:
        import traceback
        traceback.print_exc()
        return answer(ok=False, error=f"could not load the model: {e}"[:300])
    answer(ok=True)
    for line in sys.stdin:
        try:
            answer(ok=True, seconds=make(loaded, json.loads(line)))
        except Exception as e:
            import traceback
            traceback.print_exc()
            answer(ok=False, error=str(e)[:300])


if __name__ == "__main__":
    main()
