"""Looks at sample clips for IndicF5: where there is speech, and whether the words fit. Used by the app and by indicf5_worker.py."""
import wave

import numpy as np

RATE = 24000


def read_wav(path):
    with wave.open(path, "rb") as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (RATE, 1, 2):
            raise RuntimeError("the sample clip must be 24 kHz, mono, 16 bit")
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768


def voiced(a):
    """True for each 0.05 seconds that has speech in it, judged against the loud parts of the same clip."""
    n = RATE // 20
    r = np.sqrt((a[:a.size // n * n].reshape(-1, n) ** 2).mean(1))
    if not r.size:
        return r > 0
    peak = float(np.sort(r)[-4:].mean())  # so that one word in a long silence does not make the silence count as speech
    return r > max(0.12 * float(np.percentile(r, 90)), 0.06 * peak, 1e-4)


def tidy(a, pause=0.4):
    """The sample without silence at its ends and without long pauses: those make the model answer with silence."""
    n, on = RATE // 20, np.flatnonzero(voiced(a))
    if not on.size:
        raise RuntimeError("the sample clip is silent")
    keep, last = [], on[0]
    for i in on:
        gap = i - last - 1
        if gap > 0:
            hold = min(gap, int(pause * 20))
            keep += [a[(last + 1) * n:(last + 1 + hold // 2) * n], a[(i - (hold - hold // 2)) * n:i * n]]
        keep.append(a[i * n:(i + 1) * n])
        last = i
    return np.concatenate(keep)


class WrongWords(RuntimeError):
    """The words cannot be what is said in the clip."""


def check_words(path, ref_text):
    """Stops early when the words cannot be what is said in the clip. Hindi speech is about 0.03 seconds for each byte of text."""
    seconds = tidy(read_wav(path)).size / RATE
    pace = seconds / max(len(ref_text.encode("utf-8")), 1)
    if pace > 0.05:
        raise WrongWords(f"The words do not match the sample clip: it has {seconds:.0f} seconds of speech, but the words take only about "
                         f"{seconds * 0.031 / pace:.0f}. Play the clip and write everything that is said in it, or pick another clip")
    if pace < 0.013:
        raise WrongWords("The words do not match the sample clip: there are more words than fit in it. Write only what is said in the clip")
