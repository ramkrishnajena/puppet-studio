"""IndicF5 in PyTorch, for Windows with an NVIDIA card. Used only by indicf5_worker.py; Macs use MLX instead.

Just the parts needed to speak, with the same names as in the model file, so its weights fit as they are.
The network follows F5-TTS (MIT, https://github.com/SWivid/F5-TTS) in the version AI4Bharat trained IndicF5 with
(MIT, https://github.com/AI4Bharat/IndicF5). The vocoder is Vocos (MIT, https://github.com/gemelo-ai/vocos),
and its weights are in the same model file.
"""
import math
import os

import torch
import torch.nn.functional as F
from torch import nn

MELS, RATE, FFT, HOP = 100, 24000, 1024, 256
DIM, DEPTH, HEADS, HEAD_DIM, TEXT_DIM = 1024, 22, 16, 64, 512


class GRN(nn.Module):
    def __init__(self, dim):
        super().__init__()
        self.gamma = nn.Parameter(torch.zeros(1, 1, dim))
        self.beta = nn.Parameter(torch.zeros(1, 1, dim))

    def forward(self, x):
        g = torch.norm(x, p=2, dim=1, keepdim=True)
        return self.gamma * (x * (g / (g.mean(dim=-1, keepdim=True) + 1e-6))) + self.beta + x


class TextBlock(nn.Module):
    def __init__(self, dim):
        super().__init__()
        self.dwconv = nn.Conv1d(dim, dim, 7, padding=3, groups=dim)
        self.norm = nn.LayerNorm(dim, eps=1e-6)
        self.pwconv1 = nn.Linear(dim, dim * 2)
        self.grn = GRN(dim * 2)
        self.pwconv2 = nn.Linear(dim * 2, dim)

    def forward(self, x):
        y = self.norm(self.dwconv(x.transpose(1, 2)).transpose(1, 2))
        return x + self.pwconv2(self.grn(F.gelu(self.pwconv1(y))))


class TextEmbedding(nn.Module):
    def __init__(self, letters):
        super().__init__()
        self.text_embed = nn.Embedding(letters, TEXT_DIM)
        self.text_blocks = nn.Sequential(*[TextBlock(TEXT_DIM) for _ in range(4)])

    def forward(self, ids, n, drop):
        ids = F.pad(ids[:, :n] + 1, (0, max(n - ids.shape[1], 0)))  # 0 is the filler
        x = self.text_embed(torch.zeros_like(ids) if drop else ids)
        freqs = 1.0 / (10000.0 ** (torch.arange(0, TEXT_DIM, 2, device=x.device).float() / TEXT_DIM))
        at = torch.outer(torch.arange(n, device=x.device).float().clamp(max=4095), freqs)
        return self.text_blocks(x + torch.cat([at.cos(), at.sin()], dim=-1))


class TimeEmbedding(nn.Module):
    def __init__(self):
        super().__init__()
        self.time_mlp = nn.Sequential(nn.Linear(256, DIM), nn.SiLU(), nn.Linear(DIM, DIM))

    def forward(self, t):
        e = torch.exp(torch.arange(128, device=t.device).float() * -(math.log(10000) / 127))
        e = 1000 * t.reshape(1, 1) * e[None]
        return self.time_mlp(torch.cat([e.sin(), e.cos()], dim=-1))


class ConvPosition(nn.Module):
    def __init__(self):
        super().__init__()
        conv = [nn.Conv1d(DIM, DIM, 31, groups=16, padding=15) for _ in range(2)]
        self.conv1d = nn.Sequential(conv[0], nn.Mish(), conv[1], nn.Mish())

    def forward(self, x):
        return self.conv1d(x.transpose(1, 2)).transpose(1, 2)


class InputEmbedding(nn.Module):
    def __init__(self):
        super().__init__()
        self.proj = nn.Linear(MELS * 2 + TEXT_DIM, DIM)
        self.conv_pos_embed = ConvPosition()

    def forward(self, x, cond, text):
        x = self.proj(torch.cat([x, cond, text], dim=-1))
        return self.conv_pos_embed(x) + x


class Modulation(nn.Module):
    def __init__(self, parts):
        super().__init__()
        self.linear = nn.Linear(DIM, DIM * parts)
        self.parts = parts

    def forward(self, t):
        return self.linear(F.silu(t))[:, None].chunk(self.parts, dim=-1)


def norm(x):
    return F.layer_norm(x, (x.shape[-1],), eps=1e-6)


def turn(x, cos, sin):
    """The position step. IndicF5 is F5-TTS version 0: only the first 64 numbers turn, before the split into heads."""
    a, rest = x[..., :HEAD_DIM], x[..., HEAD_DIM:]
    half = torch.stack([-a[..., 1::2], a[..., ::2]], dim=-1).flatten(-2)
    return torch.cat([a * cos + half * sin, rest], dim=-1)


class Attention(nn.Module):
    def __init__(self):
        super().__init__()
        self.to_q, self.to_k, self.to_v = (nn.Linear(DIM, HEADS * HEAD_DIM) for _ in range(3))
        self.to_out = nn.ModuleList([nn.Linear(HEADS * HEAD_DIM, DIM)])

    def forward(self, x, rope):
        b, n, _ = x.shape
        q, k, v = (a.view(b, n, HEADS, HEAD_DIM).transpose(1, 2) for a in (turn(self.to_q(x), *rope), turn(self.to_k(x), *rope), self.to_v(x)))
        return self.to_out[0](F.scaled_dot_product_attention(q, k, v).transpose(1, 2).reshape(b, n, -1))


class FeedForward(nn.Module):
    def __init__(self):
        super().__init__()
        self.ff = nn.Sequential(nn.Sequential(nn.Linear(DIM, DIM * 2), nn.GELU(approximate="tanh")), nn.Identity(), nn.Linear(DIM * 2, DIM))

    def forward(self, x):
        return self.ff(x)


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.attn_norm = Modulation(6)
        self.attn = Attention()
        self.ff = FeedForward()

    def forward(self, x, t, rope):
        shift_a, scale_a, gate_a, shift_f, scale_f, gate_f = self.attn_norm(t)
        x = x + gate_a * self.attn(norm(x) * (1 + scale_a) + shift_a, rope)
        return x + gate_f * self.ff(norm(x) * (1 + scale_f) + shift_f)


class Network(nn.Module):
    def __init__(self, letters):
        super().__init__()
        self.time_embed = TimeEmbedding()
        self.text_embed = TextEmbedding(letters)
        self.input_embed = InputEmbedding()
        self.transformer_blocks = nn.ModuleList([Block() for _ in range(DEPTH)])
        self.norm_out = Modulation(2)
        self.proj_out = nn.Linear(DIM, MELS)

    def forward(self, x, cond, text, t, rope):
        t = self.time_embed(t)
        x = self.input_embed(x, cond, text)
        for block in self.transformer_blocks:
            x = block(x, t, rope)
        scale, shift = self.norm_out(t)
        return self.proj_out(norm(x) * (1 + scale) + shift)


class VocosBlock(nn.Module):
    def __init__(self, dim):
        super().__init__()
        self.dwconv = nn.Conv1d(dim, dim, 7, padding=3, groups=dim)
        self.norm = nn.LayerNorm(dim, eps=1e-6)
        self.pwconv1 = nn.Linear(dim, dim * 3)
        self.pwconv2 = nn.Linear(dim * 3, dim)
        self.gamma = nn.Parameter(torch.ones(dim))

    def forward(self, x):
        y = self.norm(self.dwconv(x).transpose(1, 2))
        return x + (self.gamma * self.pwconv2(F.gelu(self.pwconv1(y)))).transpose(1, 2)


class Vocoder(nn.Module):
    def __init__(self, dim=512):
        super().__init__()
        self.backbone = nn.Module()
        self.backbone.embed = nn.Conv1d(MELS, dim, 7, padding=3)
        self.backbone.norm = nn.LayerNorm(dim, eps=1e-6)
        self.backbone.convnext = nn.ModuleList([VocosBlock(dim) for _ in range(8)])
        self.backbone.final_layer_norm = nn.LayerNorm(dim, eps=1e-6)
        self.head = nn.Module()
        self.head.out = nn.Linear(dim, FFT + 2)

    def forward(self, mel):
        b = self.backbone
        x = b.norm(b.embed(mel.transpose(1, 2)).transpose(1, 2)).transpose(1, 2)
        for block in b.convnext:
            x = block(x)
        size, angle = self.head.out(b.final_layer_norm(x.transpose(1, 2))).transpose(1, 2).chunk(2, dim=1)
        spec = torch.polar(size.exp().clamp(max=100), angle)
        return torch.istft(spec, FFT, HOP, FFT, torch.hann_window(FFT, device=mel.device), center=True)


def split(weights):
    """The model file -> (network, vocoder), without the parts that are worked out here or belong to training."""
    net, voc = {}, {}
    for k, v in weights.items():
        k = k.replace("_orig_mod.", "").removeprefix("ema_model.")
        if k.startswith("transformer.") and not k.endswith("inv_freq"):
            net[k.removeprefix("transformer.")] = v
        elif k.startswith("vocoder.") and k.split(".")[1] in ("backbone", "head") and not k.endswith("istft.window"):
            voc[k.removeprefix("vocoder.")] = v
    return net, voc


class Engine:
    """What indicf5_worker.py needs: hear() turns the sample into frames, say() speaks."""

    def __init__(self, model_dir, _vocoder_dir=None, device="cuda"):
        from safetensors.torch import load_file
        from torchaudio.functional import melscale_fbanks
        if device == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("PyTorch cannot use the NVIDIA card. Update its driver")
        net, voc = split(load_file(os.path.join(model_dir, "model.safetensors")))
        self.device = device
        with torch.device("meta"):
            self.net, self.voc = Network(net["text_embed.text_embed.weight"].shape[0]), Vocoder()
        for part, w in ((self.net, net), (self.voc, voc)):
            part.load_state_dict(w, assign=True)  # stops here if a single name or size does not fit
            part.to(device, torch.float32).eval()  # full precision: half gives broken sound on GTX 16 cards
        self.bank = melscale_fbanks(FFT // 2 + 1, 0.0, RATE / 2, MELS, RATE, norm=None, mel_scale="htk").to(device)

    @torch.inference_mode()
    def hear(self, a):
        a = torch.from_numpy(a).to(self.device)[None]
        spec = torch.stft(a, FFT, HOP, FFT, torch.hann_window(FFT, device=self.device), center=True, pad_mode="reflect", return_complex=True).abs()
        return (spec.transpose(1, 2) @ self.bank).clamp(min=1e-5).log()

    @torch.inference_mode()
    def say(self, cond, ids, frames, seed, steps, cfg):
        known, dev = cond.shape[1], self.device
        ids = torch.tensor([ids], device=dev)
        text, blank = self.net.text_embed(ids, frames, False), self.net.text_embed(ids, frames, True)
        cond = F.pad(cond, (0, 0, 0, frames - known))
        at = torch.outer(torch.arange(frames, device=dev).float(), 1.0 / (10000.0 ** (torch.arange(0, HEAD_DIM, 2, device=dev).float() / HEAD_DIM)))
        at = at.repeat_interleave(2, dim=-1)
        rope = at.cos(), at.sin()
        t = torch.linspace(0, 1, steps + 1, device=dev)
        t = t - (torch.cos(torch.pi / 2 * t) - 1 + t)
        x = torch.randn((1, frames, MELS), generator=torch.Generator("cpu").manual_seed(seed)).to(dev)
        for i in range(steps):
            a = self.net(x, cond, text, t[i], rope)
            b = self.net(x, torch.zeros_like(cond), blank, t[i], rope)
            x = x + (t[i + 1] - t[i]) * (a + (a - b) * cfg)
        return self.voc(x[:, known:]).reshape(-1).cpu().numpy()
