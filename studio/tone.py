"""Makes the tone of a line easy to hear, in every voice.

The voice models act a feeling only a little in Hindi (Indic Parler-TTS supports emotions in 10 languages, and Hindi is not one of them).
So the finished clip is also changed the way a person's voice changes: higher, faster and louder when angry or excited,
lower, slower and softer when sad or tired, and so on. The words in studio/parler.py decide which feeling a tone means.

Parler and Chatterbox also drift: asked for the same line in another tone, they often come back several semitones higher or
lower by chance, which can cancel the feeling or turn it around. So their clips are measured first, and moved to where this
voice should be for the feeling (HOME), not just up or down from wherever the model happened to land.
"""
import array
import math
import os
import wave

from . import audio

VERSION = 3  # raise it when the numbers below change, so that saved clips are shaped again
# feeling: (pitch in semitones, speed, loudness in dB, brightness in dB, shake 0 to 1)
FEEL = {
    "angry": (2.0, 1.12, 4, 6, 0), "very happy and excited": (3.0, 1.12, 3, 4, 0), "happy, cheerful": (2.0, 1.05, 1, 3, 0),
    "playful, funny": (2.5, 1.04, 1, 3, 0), "surprised": (3.5, 1.0, 2, 4, 0), "sad": (-2.0, 0.84, -4, -5, 0),
    "sad, tearful": (-1.0, 0.82, -3, -4, 0.35), "scared, trembling": (3.0, 1.08, -1, 2, 0.4), "worried": (1.5, 1.05, -1, 0, 0.12),
    "gentle, loving": (-1.0, 0.92, -3, -4, 0), "calm": (-1.5, 0.9, -2, -3, 0), "serious, commanding": (-2.5, 0.93, 2, 0, 0),
    "sarcastic, mocking": (1.5, 0.9, 0, 3, 0), "shy, hesitant": (1.5, 0.9, -5, -3, 0), "proud, confident": (-1.5, 0.94, 3, 2, 0),
    "tired, weak": (-2.5, 0.82, -5, -6, 0), "pleading, desperate": (2.0, 0.93, 0, 0, 0.3), "mysterious, suspenseful": (-3.0, 0.85, -3, -3, 0),
    "urgent, tense": (2.0, 1.12, 2, 4, 0), "confused": (1.5, 0.92, -1, 0, 0), "curious": (2.0, 1.0, 0, 2, 0), "relieved": (-1.0, 0.9, -2, -2, 0),
}
VOLUME = {"loud": (1.0, 1.0, 5, 4, 0), "soft": (0.0, 0.97, -6, -3, 0), "whispering": (0.0, 0.94, -3, 0, 0)}
# how the voices that drift normally speak: (pitch in Hz, seconds per letter, loudness in dB), the middle of many clips without a tone
HOME = {"parler:Rohit": (148, 0.140, -20.5), "parler:Aman": (124, 0.135, -18.7), "parler:Divya": (160, 0.103, -34.2), "parler:Rani": (238, 0.128, -16.7),
        "natural:hi": (164, 0.102, -17.2), "natural:hi-lively": (164, 0.102, -17.2)}
FAR = 5  # the most semitones a clip is moved: more sounds like a cartoon
PACE = {"very slowly": 0.75, "slowly": 0.85, "fast": 1.18, "very fast": 1.32}


def effect(got, paced=False):
    """got is what parler.delivery() understood. paced: the voice has already been asked for the speed itself. Returns None for no change."""
    a, b = FEEL.get(got.get("tone"), (0, 1, 0, 0, 0)), VOLUME.get(got.get("volume"), (0, 1, 0, 0, 0))
    speed = a[1] * b[1]
    if got.get("pace") and not paced:
        speed = PACE[got["pace"]] * (speed if (speed < 1) == (PACE[got["pace"]] < 1) else 1)  # "sad, fast" is fast
    e = (max(-2.5, min(2.5, a[0] + b[0])), round(max(0.68, min(1.4, speed)), 3), max(-8, min(7, a[2] + b[2])), max(-8, min(8, a[3] + b[3])), a[4],
         got.get("volume") == "whispering")
    return None if e == (0, 1, 0, 0, 0, False) else e


GENTLE = 1  # raise it when gentle() changes, so that saved clips are shaped again


def gentle(got, feel):
    """effect() for a copied voice, which has to stay the same person: feel (0 to 1) of every change, and never much of it.
    A pace that the script asks for is kept in full."""
    pitch, speed, gain, bright, shake, whisper = effect({k: got[k] for k in ("tone", "volume") if k in got}) or (0, 1, 0, 0, 0, False)
    to = lambda x, most: round(max(-most, min(most, x * feel)), 2)
    speed = 1 + to(speed - 1, 0.15)
    if got.get("pace"):
        pace = PACE[got["pace"]]
        speed = max(0.68, min(1.4, pace * (speed if (speed < 1) == (pace < 1) else 1)))
    e = (to(pitch, 2), round(speed, 3), to(gain, 4), to(bright, 3), to(shake, 1), whisper)
    return None if e == (0, 1, 0, 0, 0, False) else e


def key(e, home=None):
    return f"tone{VERSION}:" + ",".join(str(x) for x in (*e, *(home or ())))


def measure(path):
    """(pitch in Hz or None, seconds of speech, loudness in dB) of a clip."""
    with wave.open(path, "rb") as w:
        rate, x = w.getframerate(), array.array("h", w.readframes(w.getnframes()))
    if not x:
        return None, 0, -99
    loud = 20 * math.log10(max(1, math.sqrt(sum(v * v for v in x) / len(x))) / 32768)
    step = max(1, rate // 8000)  # a rough copy is enough to find the pitch, and quick
    x = [sum(x[i:i + step]) / step for i in range(0, len(x) - step + 1, step)]
    rate /= step
    n, quiet, said, found = int(rate * 0.04), 10 ** ((loud - 18) / 20) * 32768, 0, []
    for i in range(0, len(x) - n, n):
        f = x[i:i + n]
        mid = sum(f) / n
        f = [v - mid for v in f]
        power = sum(v * v for v in f)
        if math.sqrt(power / n) < quiet:
            continue
        said += 1
        best, lag = max((sum(a * b for a, b in zip(f, f[k:])), k) for k in range(int(rate / 420), int(rate / 70)))
        if best > 0.5 * power:
            found.append(rate / lag)
    return (sorted(found)[len(found) // 2] if len(found) >= 5 else None), said * 0.04, loud


def aim(clip, e, home, letters):
    """The effect that brings a clip to where the voice should be for the feeling, wherever the model happened to land.
    clip is what measure() gave. Also returns False if the clip is too far off to be moved there and still sound like a person."""
    hz, secs, loud = clip
    pitch, speed, gain, *rest = e
    if home[0] and hz:
        off = 12 * math.log2(hz / home[0])
        pitch -= off if abs(off) <= 8 else 0  # further off than a voice ever drifts: the pitch was read wrong, so it is left out
    near, pitch = abs(pitch) <= FAR, max(-FAR, min(FAR, pitch))
    if home[1] and secs and letters >= 8:  # short lines have no steady pace
        speed = max(0.65, min(1.5, speed * max(0.8, min(1.25, secs / letters / home[1]))))
    if home[2]:
        gain = max(-10, min(10, gain + home[2] - loud))
    return (round(pitch, 2), round(speed, 3), round(gain, 1), *rest), near


def shiver(path, depth):
    """A trembling voice: the pitch and the loudness wobble. (ffmpeg's own vibrato filter sometimes writes broken sound.)"""
    with wave.open(path, "rb") as w:
        rate, x = w.getframerate(), array.array("h", w.readframes(w.getnframes()))
    n, step, wide = len(x), 2 * math.pi * 6.5 / rate, depth * 0.0022 * rate
    out = array.array("h", bytes(2 * n))
    for i in range(n):
        s = math.sin(i * step)
        p = i - wide * (1 + s)
        j = int(p)
        if 0 <= j < n - 1:
            out[i] = int((x[j] + (x[j + 1] - x[j]) * (p - j)) * (1 - depth * 0.5 * (1 + s) / 2))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(out.tobytes())


def shape(src, dst, e, press=True):
    """Write src with the effect e to dst. press: a louder line is also made denser. Returns seconds."""
    pitch, speed, gain, bright, shake, whisper = e
    with wave.open(src, "rb") as w:
        rate = w.getframerate()
    k = 2 ** (pitch / 12)
    f = []
    if pitch:
        f.append(f"asetrate={round(rate * k)},aresample={rate}")
    if abs(speed / k - 1) > 0.001:
        f.append(f"atempo={speed / k:.4f}")
    if whisper:  # the same sound with its melody taken out, which is what a whisper is
        f.append("afftfilt=real='hypot(re,im)*cos((random(0)*2-1)*2*3.14)':imag='hypot(re,im)*sin((random(1)*2-1)*2*3.14)':win_size=512:overlap=0.75,highpass=f=250")
    if bright:
        f.append(f"treble=g={bright}:f=2500")
    press = press and gain > 0
    if press:
        f.append("acompressor=threshold=0.2:ratio=2.5:attack=5:release=80")
    f.append(f"volume={gain + (4 if press else 0)}dB,alimiter=limit=0.95:level=false")
    tmp = dst + ".part.wav"
    audio.run_ffmpeg(["-i", src, "-af", ",".join(f), "-ar", str(rate), "-ac", "1", "-c:a", "pcm_s16le", tmp])
    if shake:
        shiver(tmp, shake)
    os.replace(tmp, dst)
    return audio.wav_seconds(dst)
