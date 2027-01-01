#!/usr/bin/env python3
"""Makes stories/3d-test.zip: a short 3D story with the two built-in characters and one motion, to try 3D Studio with.

Run:  python tools/make_3d_test.py
The motion "bhangra" is made here with a few sine waves. It has the same form as one recorded with the webcam.
"""
import json
import math
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def unit(*v):
    d = math.sqrt(sum(x * x for x in v)) or 1
    return [x / d for x in v]


def quat(x, y, z):
    """Small turns around x (nod), y (look aside) and z (lean), as x, y, z, w."""
    return unit(x / 2, y / 2, z / 2, 1)


def bhangra(seconds=4.0, fps=30):
    frames = []
    for i in range(int(seconds * fps) + 1):
        t = i / fps
        b = t * math.pi * 2 / 1.0  # one beat in a second, so four seconds end where they began
        hop, sway = abs(math.sin(b)), math.sin(b)
        up = .5 + .5 * math.cos(b / 2)
        # both hands up with turning wrists, then out to the sides. +x is the character's own left, +y up, +z to the front
        side = .45 + .55 * (1 - up)
        arms = []
        for s in (1, -1):
            arms += [unit(s * side, .25 + .6 * up, .18), unit(s * (.18 * math.sin(2 * b + (s > 0)) + .1), .95, .15 + .12 * math.cos(2 * b))]
        legs = []
        for s in (1, -1):
            k = max(0, s * sway)  # the leg that is lifted
            legs += [unit(s * .22, -1 + .45 * k, .75 * k + .06), unit(s * .05, -1, -.35 * k - .05)]
        q = [quat(.03 * hop, .12 * sway, .07 * sway), quat(.02, .16 * sway, -.06 * sway), quat(.05 * hop, .2 * sway, -.1 * sway)]
        frames.append([round(1000 * v) for part in q + arms + legs for v in part] + [round(10 * 14 * hop), round(10 * 40 * math.sin(b / 2))])
    return {"puppet_studio_motion": 1, "name": "bhangra", "fps": fps, "frames": frames}


def line(text, tone=None):
    return {"line": text, "tone": tone} if tone else text


STORY = {
    "puppet_studio_manifest": 1, "mode": "3d", "name": "3D Test: Bhangra Challenge", "aspect": "9:16",
    "scenes": [
        {"name": "Park mein", "background": "park", "transition": "none", "cast": [{"character": "Chiku", "x": 12, "size": 100}, {"character": "Mithi", "x": 88, "size": 96}],
         "script": ["Narrator: Ek din Chiku aur Mithi park mein mile.", "Chiku: walk right 1.2s", "+Mithi: walk left 1.2s", "Chiku: wave right 1.2s",
                    line("+Chiku: say Mithi! Mujhe naya dance aata hai! 2s", "excited"), "Camera: zoom in on Mithi 0.8s", "Mithi: surprised 1s",
                    line("Mithi: say Sach mein? Dikhao! 1.8s", "surprised"), "Camera: reset 0.6s", "Chiku: turn front"],
         "sounds": [{"time": 0.2, "file": "steps.wav", "volume": 0.6}]},
        {"name": "Bhangra", "background": "night", "transition": "zoom", "transition_seconds": 0.6, "cast": [{"character": "Chiku", "x": 34, "size": 100}, {"character": "Mithi", "x": 78, "size": 96}],
         "script": ["Chiku: motion bhangra 4s", "+FX: confetti 4s", "+Mithi: clap 4s", line("Mithi: say Arre wah! Main bhi! 1.6s", "happy"), "Chiku: motion bhangra 4s", "+Mithi: motion bhangra 4s",
                    "+FX: fireworks 4s", "Chiku: jump", "+Mithi: jump"]},
        {"name": "Thak gaye", "background": "park", "transition": "fade", "cast": [{"character": "Chiku", "x": 30, "size": 100}, {"character": "Mithi", "x": 72, "size": 96}],
         "script": ["Chiku: sit", "+Mithi: sit", line("Chiku: say Bas... ab samosa chahiye. 2s", "tired"), "Mithi: laugh 1.2s", line("Mithi: say Chalo, main khilati hoon! 1.8s", "happy"), "Chiku: stand", "+Mithi: stand",
                    "Chiku: bow 1.2s", "+Mithi: wave left 1.2s", "+FX: text Aap bhi naacho! 2s"]},
    ],
}

if __name__ == "__main__":
    out = os.path.join(ROOT, "stories", "3d-test.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(STORY, ensure_ascii=False, indent=2))
        z.writestr("motions/bhangra.json", json.dumps(bhangra(), separators=(",", ":")))
    print("Made", out)
