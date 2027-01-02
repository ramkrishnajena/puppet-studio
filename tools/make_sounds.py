"""Builds Puppet Studio's built-in sound effects from scratch (pure synthesis, no recordings).
These sounds are made by code, so they are free to use in your videos."""
import math, random, struct, sys, wave, os

R = 44100
random.seed(7)


def save(name, s):
    peak = max(1e-9, max(abs(x) for x in s))
    s = [x / peak * 0.85 for x in s]
    with wave.open(name, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, x)) * 32767)) for x in s))


def n(sec): return int(sec * R)
def noise(): return random.uniform(-1, 1)


def env(i, total, a=0.002, d=None):
    t = i / R
    if t < a: return t / a
    d = d or (total / R)
    return math.exp(-(t - a) / d * 5)


def lp(s, k):  # one-pole low pass
    o, y = [], 0
    for x in s: y += k * (x - y); o.append(y)
    return o


def hp(s, k):
    return [x - y for x, y in zip(s, lp(s, k))]


def silence(sec): return [0.0] * n(sec)


def clap():
    out = []
    for burst in range(3):
        L = n(0.012 if burst < 2 else 0.18)
        out += [noise() * env(i, L, 0.0005, 0.012 if burst < 2 else 0.09) for i in range(L)]
    return hp(lp(out, 0.5), 0.02)


def jump():
    L = n(0.35); ph = 0; o = []
    for i in range(L):
        t = i / R; f = 220 + 900 * (t / 0.35) ** 0.7; ph += 2 * math.pi * f / R
        o.append(math.sin(ph) * (1 - t / 0.35) ** 1.5)
    return o


def boing():
    L = n(0.6); ph = 0; o = []
    for i in range(L):
        t = i / R; f = 180 + 60 * math.sin(t * 40) * math.exp(-t * 4) + 120 * math.exp(-t * 6); ph += 2 * math.pi * f / R
        o.append(math.sin(ph) * math.exp(-t * 4.5))
    return o


def step():
    L = n(0.09)
    thump = [math.sin(2 * math.pi * 90 * i / R) * env(i, L, 0.001, 0.03) for i in range(L)]
    grit = lp([noise() * env(i, L, 0.001, 0.02) for i in range(L)], 0.15)
    return [a + 0.5 * b for a, b in zip(thump, grit)]


def steps():
    o = []
    for k in range(4): o += [x * (0.9 if k % 2 else 1) for x in step()] + silence(0.22)
    return o


def knock():
    o = []
    for k in range(3):
        L = n(0.08)
        o += [(math.sin(2 * math.pi * 160 * i / R) + 0.4 * math.sin(2 * math.pi * 330 * i / R) + 0.3 * noise()) * env(i, L, 0.0005, 0.02) for i in range(L)]
        o += silence(0.12)
    return lp(o, 0.25)


def pop():
    L = n(0.12); ph = 0; o = []
    for i in range(L):
        t = i / R; f = 900 * math.exp(-t * 25) + 300; ph += 2 * math.pi * f / R
        o.append(math.sin(ph) * env(i, L, 0.0005, 0.03))
    return o


def whoosh():
    L = n(0.6); base = [noise() for _ in range(L)]; o = []; y = 0
    for i, x in enumerate(base):
        t = i / R; k = 0.02 + 0.25 * math.sin(math.pi * t / 0.6) ** 2
        y += k * (x - y); o.append(y * math.sin(math.pi * t / 0.6) ** 1.5)
    return o


def punch():
    L = n(0.25); ph = 0; o = []
    for i in range(L):
        t = i / R; f = 120 * math.exp(-t * 12) + 45; ph += 2 * math.pi * f / R
        o.append((math.sin(ph) + 0.6 * noise() * math.exp(-t * 60)) * math.exp(-t * 14))
    return lp(o, 0.3)


def bell(freqs, sec, decay):
    L = n(sec)
    return [sum(math.sin(2 * math.pi * f * i / R) * a for f, a in freqs) * math.exp(-i / R * decay) * min(1, i / 80) for i in range(L)]


def ding(): return bell([(1318, 1), (2637, .4), (3951, .15)], 1.2, 3.5)


def tada():
    o = [0.0] * n(1.4)
    for k, (f, at) in enumerate([(523, 0), (659, .09), (784, .18), (1047, .3)]):
        b = bell([(f, 1), (2 * f, .3)], 1.0, 3.0)
        s = n(at)
        for i, x in enumerate(b):
            if s + i < len(o): o[s + i] += x
    return o


def click():
    L = n(0.03); return [noise() * env(i, L, 0.0002, 0.004) for i in range(L)]


def splash():
    L = n(0.7)
    return lp([noise() * (min(1, i / 400)) * math.exp(-i / R * 5) for i in range(L)], 0.35)


def laugh():
    # a cartoon "ha ha ha": short vowel-like bursts
    o = []
    for k in range(4):
        L = n(0.13); ph = 0
        for i in range(L):
            t = i / R; f = 260 - k * 12 + 30 * math.sin(math.pi * t / 0.13); ph += 2 * math.pi * f / R
            v = math.sin(ph) + 0.5 * math.sin(2 * ph) + 0.3 * math.sin(3 * ph) + 0.15 * noise()
            o.append(v * math.sin(math.pi * t / 0.13))
        o += silence(0.07)
    return lp(o, 0.4)


SOUNDS = dict(clap=clap, jump=jump, boing=boing, steps=steps, knock=knock, pop=pop, whoosh=whoosh,
              punch=punch, ding=ding, tada=tada, click=click, splash=splash, laugh=laugh)


# ---------- New Year pack ----------
def bang(sec=0.9):
    L = n(sec); o = []; y = 0
    for i in range(L):
        t = i / R; x = noise()
        y += 0.12 * (x - y)
        o.append((y * 1.5 + 0.3 * x * math.exp(-t * 40) + math.sin(2 * math.pi * 55 * t) * math.exp(-t * 9)) * math.exp(-t * 5))
    return o


def crackle(sec=1.2, rate=40):
    o = [0.0] * n(sec)
    for _ in range(int(sec * rate)):
        at = random.randint(0, len(o) - n(0.02)); amp = random.uniform(.3, 1)
        for i in range(n(0.008)):
            o[at + i] += noise() * amp * math.exp(-i / R * 600)
    return [x * (1 - k / len(o)) ** 0.5 for k, x in enumerate(o)]


def firecracker():
    o = [0.0] * n(2.2)
    t = 0.0
    while t < 1.9:
        b = bang(0.18); s = n(t)
        for i, x in enumerate(b):
            if s + i < len(o): o[s + i] += x * random.uniform(.6, 1)
        t += random.uniform(0.05, 0.18)
    return o


def rocket():
    L = n(1.1); ph = 0; o = []
    for i in range(L):
        t = i / R; f = 900 + 2200 * (t / 1.1); ph += 2 * math.pi * f / R
        o.append((math.sin(ph) * 0.6 + noise() * 0.25) * min(1, t * 8) * (0.6 + 0.4 * t / 1.1))
    return o + [x * 1.4 for x in bang(1.0)]


def fireworks():
    o = rocket(); c = crackle(1.6)
    s = n(1.15)
    o += [0.0] * max(0, s + len(c) - len(o))
    for i, x in enumerate(c): o[s + i] += x * 0.7
    return o


def crowd(sec=2.5):
    L = n(sec); voices = []
    for v in range(10):
        f0 = random.uniform(180, 420); ph = 0; start = random.uniform(0, .4); row = []
        for i in range(L):
            t = i / R; f = f0 * (1 + 0.08 * math.sin(t * random.uniform(3, 7) + v)); ph += 2 * math.pi * f / R
            a = min(1, max(0, (t - start) * 4)) * min(1, (sec - t) * 1.5)
            row.append((math.sin(ph) + 0.4 * math.sin(2 * ph)) * a)
        voices.append(row)
    base = lp([noise() for _ in range(L)], 0.2)
    return [sum(v[i] for v in voices) * 0.15 + base[i] * 0.8 * min(1, i / R * 4) * min(1, (sec - i / R) * 1.5) for i in range(L)]


def applause(sec=3.0):
    o = [0.0] * n(sec)
    for _ in range(int(sec * 70)):
        at = random.randint(0, len(o) - n(0.05)); c = clap(); amp = random.uniform(.2, .6)
        for i, x in enumerate(c[:n(0.05)]):
            o[at + i] += x * amp
    return [x * min(1, k / R * 3) * min(1, (sec - k / R) * 1.2) for k, x in enumerate(o)]


def cheer():
    a = crowd(2.8); b = applause(2.8)
    return [x + 0.6 * y for x, y in zip(a, b)]


def party_horn():
    L = n(0.9); ph = 0; o = []
    for i in range(L):
        t = i / R; f = 330 + 140 * min(1, t * 6) - 30 * max(0, t - .6); ph += f / R
        saw = 2 * (ph % 1) - 1
        o.append(saw * min(1, t * 30) * min(1, (0.9 - t) * 8) * (1 + 0.15 * math.sin(t * 60)))
    return lp(o, 0.35)


def countdown():
    o = []
    for k in range(3): o += bell([(880, 1)], 0.15, 12) + silence(0.85)
    return o + bell([(1760, 1), (880, .5)], 0.9, 3)


SOUNDS.update(firecracker=firecracker, rocket=rocket, fireworks=fireworks, cheer=cheer,
              applause=applause, party_horn=party_horn, countdown=countdown)


# ---------- village sounds, for stories like Rath Ka Pahiya ----------
def goat_bell():
    """A small brass bell on a goat that walks: uneven little rings."""
    o = [0.0] * n(1.9)
    for at, amp, f in ((0, .8, 1510), (.17, .45, 1540), (.52, 1, 1510), (.71, .5, 1540), (1.08, .7, 1510), (1.24, .35, 1540)):
        ph = [0.0] * 4
        for i in range(n(.62)):
            t = i / R; k = n(at) + i
            if k >= len(o): break
            o[k] += amp * sum(a * math.sin(2 * math.pi * f * r * t) * math.exp(-t * d) for r, a, d in ((1, .6, 7), (1.48, .35, 10), (2.31, .30, 14), (3.9, .18, 24)))
    return o


def temple_bell():
    L = n(3.4); o = []
    for i in range(L):
        t = i / R
        o.append(sum(a * math.sin(2 * math.pi * 392 * r * t) * math.exp(-t * d) for r, a, d in ((1, .55, 1.3), (1.19, .32, 1.6), (1.5, .25, 2.0), (2, .35, 2.2), (2.74, .22, 3.2), (4.07, .12, 5))) * min(1, t * 400) * (1 + .10 * math.sin(t * 22)))
    return o


def bleat(sec=.95, f0=330):
    """Mehhh: a buzzing voice that trembles, through the two rooms of a mouth."""
    L = n(sec); ph = 0; src = []
    for i in range(L):
        t = i / R; u = t / sec
        f = f0 * (1 + .10 * math.sin(math.pi * u) - .12 * u) * (1 + .045 * math.sin(2 * math.pi * 9.5 * t)); ph += f / R
        src.append((2 * (ph % 1) - 1 + .12 * noise()) * (.62 + .38 * math.sin(2 * math.pi * 9.5 * t + 1)) * min(1, t * 22) * min(1, (sec - t) * 7))
    o = [0.0] * L
    for fc, bw, a in ((760, 130, 1.0), (1750, 190, .75), (2650, 260, .35)):
        r = math.exp(-math.pi * bw / R); c1, c2 = 2 * r * math.cos(2 * math.pi * fc / R), -r * r; y1 = y2 = 0
        for i, x in enumerate(src):
            y = (1 - r) * x + c1 * y1 + c2 * y2; y2, y1 = y1, y; o[i] += a * y
    return o


def hammer():
    o = [0.0] * n(1.5)
    for at, amp in ((0, 1), (.42, .8), (.84, 1)):
        for i in range(n(.20)):
            t = i / R
            o[n(at) + i] += amp * ((noise() * math.exp(-t * 130)) + .9 * math.sin(2 * math.pi * 240 * t) * math.exp(-t * 38) + .35 * math.sin(2 * math.pi * 1830 * t) * math.exp(-t * 55))
    return o


def munch():
    o = [0.0] * n(1.7)
    for k in range(5):
        at = .05 + k * .33
        for g in range(26):
            s = n(at + random.uniform(0, .15)); a = random.uniform(.2, 1)
            for i in range(n(.012)):
                o[s + i] += a * noise() * math.exp(-i / R * 420)
    return lp(o, .45)


def dhol(sec=4.0):
    """A festival drum with small cymbals."""
    o = [0.0] * n(sec); beat = .25
    for k in range(int(sec / beat)):
        low = k % 8 in (0, 3, 4, 6); s = n(k * beat)
        for i in range(n(.24)):
            t = i / R
            if s + i >= len(o): break
            o[s + i] += (1.0 * math.sin(2 * math.pi * (74 * t + 5.5 * (1 - math.exp(-t * 26)))) * math.exp(-t * 13) if low else .42 * math.sin(2 * math.pi * 310 * t) * math.exp(-t * 32) + .22 * noise() * math.exp(-t * 60))
            if k % 2 == 0: o[s + i] += .11 * sum(math.sin(2 * math.pi * f * t) for f in (3150, 4210, 5630)) * math.exp(-t * 16)
    return o


def conch(sec=3.0):
    L = n(sec); ph = 0; o = []
    for i in range(L):
        t = i / R; f = 300 + 62 * min(1, t * 2.2) - 30 * max(0, t - sec + .5); ph += f * (1 + .006 * math.sin(2 * math.pi * 5 * t)) / R; a = 2 * math.pi * ph
        o.append((math.sin(a) + .55 * math.sin(2 * a) + .32 * math.sin(3 * a) + .16 * math.sin(4 * a) + .05 * noise()) * min(1, t * 5) * min(1, (sec - t) * 3))
    return o


SOUNDS.update(goat_bell=goat_bell, temple_bell=temple_bell, bleat=bleat, hammer=hammer, munch=munch, dhol=dhol, conch=conch)

if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    only = sys.argv[2:]  # names, to make just those
    for k, f in SOUNDS.items():
        if only and k not in only:
            continue
        save(os.path.join(out, k + ".wav"), f())
        print("made", k)
