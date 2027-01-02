"""Makes a copied voice ("My voice") even: cleans the recording before the voice model hears it, and evens out what the model says.

Before the model: noise down, a thin or boomy microphone put right a little, and the best 10 seconds picked, because Chatterbox
listens only to the first 6 to 10 seconds of a recording. After the model: every line equally loud, and higher or lower if the
person asks for it. The recording itself is never changed.

The pitch is set by ear, not measured: lively lines are higher than calm speech, and on a weak laptop microphone the measured
pitch of one voice was often an octave wrong, so an automatic correction would do harm.
Only numpy, so that the same code can run on a server later.
"""
import wave

import numpy as np

VERSION = 1  # raise it when the sound of the results changes, so that saved clips are made again
DEFAULT = {"on": False, "clean": 0.6, "tone": 0.5, "pitch": 0.0, "feel": 0.5}  # pitch in semitones; feel: how strong a tone like "angry" is, see gentle() in tone.py
RATE, FFT, HOP = 24000, 1024, 256
LEVEL = -20.0  # dB, how loud the speech in every clip is
BEST, LEAST = 10.0, 6.0  # seconds of the recording that are used
# How loud normal speech is at each pitch, in dB (average of many speakers, after Byrne and others, 1994)
CURVE = ((100, 54), (160, 58), (250, 60), (400, 61), (630, 59), (1000, 53), (1600, 50), (2500, 47), (4000, 45), (6300, 44), (10000, 41))


def settings(s=None):
    s = s if isinstance(s, dict) else {}
    out = {"on": bool(s.get("on", DEFAULT["on"]))}
    for k in ("clean", "tone", "pitch", "feel"):
        try:
            v = float(s.get(k, DEFAULT[k]))
        except (TypeError, ValueError):
            v = DEFAULT[k]
        out[k] = round(min(3.0 if k == "pitch" else 1.0, max(-3.0 if k == "pitch" else 0.0, v)), 2) if v == v else DEFAULT[k]
    return out


def read(path):
    with wave.open(path, "rb") as w:
        if w.getsampwidth() != 2:
            raise RuntimeError("the clip must be 16 bit")
        a = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768
        return a.reshape(-1, w.getnchannels()).mean(1), w.getframerate()


def write(path, a, rate):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(rate))
        w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())


def db(x):
    return 10 * np.log10(np.maximum(x, 1e-12))


def power(a, rate):
    """Loudness of each 0.05 seconds."""
    n = rate // 20
    return (a[:a.size // n * n].reshape(-1, n) ** 2).mean(1)


def speech(p):
    """True where somebody speaks: well above the quiet parts, and not far below the loud ones."""
    if not p.size:
        return p > 0
    d = db(p)
    low, high = np.percentile(d, 10), np.percentile(d, 95)
    return d > max(high - 26, min(low + 8, high - 10), -65)


def level(a, rate, target=LEVEL):
    """The clip with its speech at the target loudness. Single peaks are rounded off instead of holding the whole clip down."""
    p = power(a, rate)
    on = speech(p)
    if not on.any():
        return a
    a = a * 10 ** ((target - db(p[on].mean())) / 20)
    top, knee = 0.97, 0.7
    big = np.abs(a) > knee
    a = a.copy()
    a[big] = np.sign(a[big]) * (knee + (top - knee) * np.tanh((np.abs(a[big]) - knee) / (top - knee)))
    return a


# ---- before the model ----
def _frames(a):
    a = np.pad(a, (FFT, FFT + HOP))
    at = np.arange(0, a.size - FFT, HOP)
    return np.fft.rfft(a[at[:, None] + np.arange(FFT)] * np.hanning(FFT + 1)[:-1], axis=1)


def _sound(s, size):
    win = np.hanning(FFT + 1)[:-1]
    out, weight = np.zeros((len(s) + 4) * HOP + FFT), np.zeros((len(s) + 4) * HOP + FFT)
    for i, f in enumerate(np.fft.irfft(s, FFT, axis=1)):
        out[i * HOP:i * HOP + FFT] += f * win
        weight[i * HOP:i * HOP + FFT] += win ** 2
    return (out / np.maximum(weight, 1e-3))[FFT:FFT + size]


def denoise(s, amount):
    """Turns down what is there all the time, like a fan or hiss. s: the frames of the recording."""
    p = np.abs(s) ** 2
    loud = p[:, 3:].sum(1)
    real = np.flatnonzero(loud > loud.max() * 1e-9)  # not digital silence
    quiet = real[np.argsort(loud[real])[:max(8, real.size // 10)]]
    noise = p[quiet].mean(0) * 1.3 + 1e-12
    floor = 10 ** (-(6 + 18 * amount) / 20)
    gain, before = np.ones_like(p), np.ones(p.shape[1])
    for i in range(len(p)):
        post = p[i] / noise
        prior = 0.96 * before + 0.04 * np.maximum(post - 1, 0)  # slow, so that no chirping is left behind
        prior = np.maximum(prior, 0.2 * np.maximum(post - 1, 0))
        g = prior / (1 + prior)
        before = g * g * post
        gain[i] = np.maximum(g, floor)
    return s * gain ** min(1.0, 0.4 + amount)


def even_tone(s, amount):
    """Moves a thin, dull or boomy recording part of the way to how speech normally sounds. At most 5 dB, so the voice stays itself."""
    hz = np.fft.rfftfreq(FFT, 1 / RATE)
    p = np.abs(s) ** 2
    loud = p.sum(1)
    mean = p[loud > np.percentile(loud, 95) * 10 ** -2.5].mean(0)
    at = np.array([c[0] for c in CURVE], float)
    have = np.array([db(mean[(hz >= f / 1.3) & (hz <= f * 1.3)].sum()) for f in at])
    want = np.array([c[1] for c in CURVE], float)
    mid = (at >= 250) & (at <= 4000)
    diff = (want - want[mid].mean()) - (have - have[mid].mean())
    diff = np.convolve(np.pad(diff, 1, mode="edge"), [0.25, 0.5, 0.25], "valid")
    diff[at >= 6000] = np.minimum(diff[at >= 6000], 2)  # do not bring hiss back
    return s * 10 ** (np.interp(np.log(np.maximum(hz, 50)), np.log(at), np.clip(diff * amount, -5, 5)) / 20)


def tidy(a, rate, pause=0.35):
    """Without silence at the ends and with long pauses made short."""
    n, on = rate // 20, np.flatnonzero(speech(power(a, rate)))
    if not on.size:
        raise RuntimeError("No speech was found in this recording")
    keep, hold = np.zeros(a.size // n, bool), int(pause * 20)
    for i in on:
        keep[max(0, i - 1):i + 2] = True
    for i, j in zip(on[:-1], on[1:]):
        keep[i:j if j - i <= hold else i + hold // 2] = True
        keep[max(i, j - hold // 2):j] = True
    parts, edge = [], int(rate * 0.005)
    marks = np.flatnonzero(np.diff(np.r_[False, keep, False].astype(int)))
    for b, e in zip(marks[::2], marks[1::2]):
        x = a[b * n:e * n].copy()
        x[:edge] *= np.linspace(0, 1, edge)
        x[-edge:] *= np.linspace(1, 0, edge)
        parts.append(x)
    return np.concatenate(parts)


def best_part(a, rate):
    """(start, end) in samples of the 10 seconds that are clearest and steadiest. Starts and ends in a pause if there is one."""
    n = rate // 20
    p = power(a, rate)
    size = int(BEST * 20)
    if p.size <= size:
        return 0, a.size
    on, d = speech(p), db(p)
    starts = [0] + [i for i in range(1, p.size) if on[i] and not on[i - 1]]
    best = None
    for b in starts:
        e = min(p.size, b + size)
        if e - b < LEAST * 20:
            continue
        stops = [i for i in range(b + int(0.75 * size), e) if not on[i] and on[i - 1]]
        e = e if e == p.size else stops[-1] + 1 if stops else e
        w, first = slice(b, e), slice(b, b + int(LEAST * 20))  # the first 6 seconds also set how the voice speaks, so they count twice
        peak = np.abs(a[b * n:e * n]).max()
        score = sum(20 * on[x].mean() - 1.5 * (d[x][on[x]].std() if on[x].any() else 20) for x in (w, first))
        score -= 10 * float((np.abs(a[b * n:e * n]) > 0.985 * max(peak, 0.9)).mean() > 2e-4) 
        score += 2 * float(on[w].sum()) / 20  # more speech tells more about the voice
        if best is None or score > best[0]:
            best = score, b, e
    return (0, size * n) if best is None else (best[1] * n, best[2] * n)


def report(a, rate):
    """What is good and bad about a recording, in numbers and in words."""
    p = power(a, rate)
    on = speech(p)
    secs = float(on.sum() / 20)
    d = db(p[p > 1e-10]) if (p > 1e-10).any() else np.array([-99.0])
    gap = float(db(p[on].mean()) - np.percentile(d, 5)) if on.any() else 0.0
    clipped = float((np.abs(a) > 0.985).mean())
    notes = []
    if secs < 6:
        notes.append("There are less than 6 seconds of speech. Record 10 to 15 seconds for a closer copy.")
    if gap < 22:
        notes.append("There is a lot of noise behind the voice. Record closer to the microphone, with the fan off.")
    if clipped > 2e-4:
        notes.append("The voice is too loud in places and breaks up. Move a little away from the microphone.")
    return {"speech": round(secs, 1), "clear": round(gap, 1), "clipped": clipped > 2e-4, "good": not notes, "notes": notes}


def prepare(src, dst, s):
    """Write the cleaned best part of the recording src (24 kHz) to dst. Returns (report, start, end) with the part in seconds."""
    a, rate = read(src)
    if rate != RATE:
        raise RuntimeError("the recording must be 24 kHz")
    said = report(a, rate)
    f = _frames(a)
    f[:, np.fft.rfftfreq(FFT, 1 / RATE) < 60] = 0  # rumble
    if s["clean"]:
        f = denoise(f, s["clean"])
    if s["tone"]:
        f = even_tone(f, s["tone"])
    a = _sound(f, a.size)
    said["clear_after"] = report(a, rate)["clear"]
    a = tidy(a, rate)
    b, e = best_part(a, rate)
    a = level(a[b:e], rate)
    fade = int(rate * 0.01)
    a[:fade] *= np.linspace(0, 1, fade)
    a[-fade:] *= np.linspace(1, 0, fade)
    write(dst, a, rate)
    return said, b / rate, e / rate


# ---- after the model ----
def track(a, rate):
    """Pitch in Hz for each 0.01 seconds, 0 where there is none."""
    step, size = rate // 100, int(rate * 0.04)
    low, high = int(rate / 500), int(rate / 65)
    a = np.pad(a, (size // 2, size // 2 + high))
    at = np.arange(0, a.size - size - high, step)
    if not at.size:
        return np.zeros(0)
    x = a[at[:, None] + np.arange(size + high)]
    n = 2 ** int(np.ceil(np.log2(2 * size + high)))
    cross = np.fft.irfft(np.fft.rfft(x, n) * np.conj(np.fft.rfft(x[:, :size], n)), n)[:, :high + 1]
    sq = np.pad(np.cumsum(x ** 2, axis=1), ((0, 0), (1, 0)))
    own = sq[:, size:size + high + 1] - sq[:, :high + 1]
    r = 2 * cross / np.maximum(own[:, :1] + own, 1e-9)  # 1 where the sound repeats itself exactly
    loud = own[:, 0] / size
    live = np.flatnonzero(loud > np.percentile(loud, 95) * 10 ** -2.5)
    found = {}
    for i in live:
        y = r[i]
        tops = low + 1 + np.flatnonzero((y[low + 1:high] >= y[low:high - 1]) & (y[low + 1:high] > y[low + 2:high + 1]))
        if tops.size and y[tops].max() >= 0.6:
            tops = tops[np.argsort(y[tops])[::-1][:6]]
            found[i] = tops, y[tops]
    hz, mid = np.zeros(len(x)), 0
    for _ in (0, 1):  # the second time it knows roughly how high this voice is
        hz = _follow(found, len(x), rate, mid)
        if not (hz > 0).any():
            return hz
        mid = np.median(hz[hz > 0])
    for i in np.flatnonzero(hz):
        y, k = r[i], int(round(rate / hz[i]))
        bend = y[k - 1] - 2 * y[k] + y[k + 1]
        hz[i] = rate / (k + (np.clip(0.5 * (y[k - 1] - y[k + 1]) / bend, -1, 1) if bend else 0))
    return hz


def _follow(found, size, rate, mid):
    """The steadiest way through the possible pitches. A sound that repeats each 5 ms also repeats each 10 ms, and often nearly
    each 2.5 ms, so looking at one moment alone is often an octave wrong; a voice does not jump like that."""
    hz, way, last = np.zeros(size), [], None

    def close():
        if way:
            j = int(np.argmin(way[-1][2]))
            for i, lag, _, back in reversed(way):
                hz[i] = rate / lag[j]
                j = back[j] if back is not None else j

    for i in sorted(found):
        lag, good = found[i]
        cost = (1 - good) * 3 + 0.12 * np.log2(lag)  # of two equal ones, the shorter repeat
        if mid:
            cost = cost + 0.5 * np.maximum(np.abs(np.log2(rate / lag / mid)) - 0.5, 0)
        if last is not None and i - last <= 4:
            move = way[-1][2][None] + 2.5 * np.minimum(np.abs(np.log2(lag[:, None] / way[-1][1][None])), 1)
            back = move.argmin(1)
            way.append((i, lag, cost + move.min(1), back))
        else:
            close()
            way = [(i, lag, cost, None)]
        last = i
    close()
    return hz


def shift(a, rate, k):
    """The pitch times k, with the length and the character of the voice kept: single beats of the voice are copied closer together
    or further apart (PSOLA)."""
    hz = track(a, rate)
    if not (hz > 0).any():
        return a
    step = rate // 100
    period = lambda t: rate / hz[min(len(hz) - 1, int(round(t / step)))] if hz[min(len(hz) - 1, int(round(t / step)))] else 0
    marks, voiced, t = [], [], 0.0
    while t < a.size:
        p = period(t)
        if p:
            fresh = not (voiced and voiced[-1])
            reach = p * (0.5 if fresh else 0.2)
            b, e = int(max(0, t - reach)), int(min(a.size, t + reach + 1))
            if e > b:
                top = b + int(np.argmax(a[b:e]))
                if not marks or top > marks[-1]:
                    t = float(top)
        marks.append(int(t))
        voiced.append(bool(p))
        t += p or rate * 0.005
    marks = np.array(marks)
    out, weight = np.zeros(a.size + rate), np.zeros(a.size + rate)
    t = float(marks[0])
    while t < a.size:
        i = int(np.abs(marks - t).argmin()) if len(marks) < 50 else int(np.clip(np.searchsorted(marks, t), 1, len(marks) - 1))
        if i and abs(marks[i - 1] - t) <= abs(marks[i] - t):
            i -= 1
        m = marks[i]
        gap = (marks[i + 1] - m) if i + 1 < len(marks) else (m - marks[i - 1] if i else step)
        half = int(max(8, gap))
        b, e, at = max(0, m - half), min(a.size, m + half), int(round(t))
        win = 0.5 + 0.5 * np.cos(np.pi * (np.arange(b, e) - m) / half)
        o = at - (m - b)
        cut = max(0, -o)
        out[o + cut:o + e - b] += (a[b:e] * win)[cut:]
        weight[o + cut:o + e - b] += win[cut:]
        t += max(8, gap / k if voiced[i] else gap)
    return (out / np.maximum(weight, 0.5))[:a.size]


def finish(src, dst, pitch=0.0):
    """Write the line src with an even loudness, and pitch semitones higher, to dst. Returns seconds."""
    a, rate = read(src)
    if abs(pitch) >= 0.05:
        a = shift(a, rate, 2 ** (pitch / 12))
    write(dst, level(a, rate), rate)
    return a.size / rate
