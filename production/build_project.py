#!/usr/bin/env python3
"""Build project.json for 'The Last 5%' — B1 Minimal Line Art, 9:16 native.
Every visual reveal is anchored to the actual spoken word onset (words.json).
Design plane: 1280 x 2275.56. Caption band top ≈ 1890 → regions must end ≤ 1866.
Keys x/y are ABSOLUTE layer coordinates (they override, not offset).
"""
import json
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "project.json")

words = json.load(open(os.path.join(BASE, "tts_out", "words.json")))
raw_captions = json.load(open(os.path.join(BASE, "tts_out", "captions.json")))
timings = json.load(open(os.path.join(BASE, "tts_out", "timings.json")))
DURATION = timings["duration"]

# ---- Split captions at semantic boundaries (B captions allow ONE line only) ----
def clean_tok(t):
    return re.sub(r"[^a-z0-9\u0600-\u06FF]", "", t.lower())

def find_word_span(tokens, cursor):
    """Find the consecutive word run matching tokens, starting at/after cursor."""
    n = len(tokens)
    ct = [clean_tok(t) for t in tokens]
    for i in range(cursor, len(words) - n + 1):
        if all(words[i + k]["clean"] == ct[k] for k in range(n)):
            return (words[i]["start"], words[i + n - 1]["end"], i + n)
    return None

def split_captions(caps):
    """Greedy sentence grouping: split at sentence ends, cues <= 30 chars, timed by real words."""
    out = []
    cursor = 0
    for cap in caps:
        text = cap["text"]
        tokens = text.split(" ")
        if len(text) <= 30:
            out.append(cap)
            continue
        # sentence boundaries = after tokens ending with . ! ?
        sents = []
        cur = []
        for t in tokens:
            cur.append(t)
            if t[-1] in ".!?":
                sents.append(cur)
                cur = []
        if cur:
            sents.append(cur)
        # greedy merge sentences into cues <= 30 chars
        cues, acc = [], []
        for s in sents:
            cand = acc + s
            if acc and len(" ".join(cand)) > 30:
                cues.append(acc)
                acc = s
            else:
                acc = cand
            # single sentence already > 30: hard-split at word boundary
            if len(" ".join(acc)) > 30:
                half = len(acc) // 2
                cues.append(acc[:half])
                acc = acc[half:]
        if acc:
            cues.append(acc)
        ok = True
        spans = []
        for cue in cues:
            sp = find_word_span(cue, cursor)
            if not sp:
                ok = False
                break
            spans.append(sp)
        if not ok or len(spans) < 2:
            out.append(cap)
            continue
        prev_end = None
        for cue, (st, en, nxt) in zip(cues, spans):
            st2 = st if prev_end is None else max(st, prev_end + 0.02)
            out.append({"start": st2, "end": max(st2 + 0.3, en), "text": " ".join(cue)})
            prev_end = en
        cursor = spans[-1][2]
    return out

captions = split_captions(raw_captions)
captions.sort(key=lambda c: c["start"])

def wtime(text, occurrence=1, shot=None):
    pool = words
    if shot is not None:
        pool = [w for w in words if shot["start"] <= w["start"] < shot["end"]]
    hits = [w for w in pool if w["clean"] == text.lower()]
    if len(hits) < occurrence:
        raise SystemExit(f"word not found: {text} x{occurrence} in shot window (only {len(hits)})")
    return hits[occurrence - 1]["start"]


def center(text, size):
    est = len(text) * size * 0.52
    return max(77, 640 - est / 2)


shots_meta = timings["shots"]
rel = lambda abs_t, s: abs_t - s["start"]
rel = lambda abs_t, s: abs_t - s["start"]


def pose_layer(pose, x, y, w, from_t=0, to=None, keys=None, layer_id=None, motion=None):
    l = {"type": "pose", "pose": pose, "x": x, "y": y, "w": w}
    if layer_id: l["id"] = layer_id
    if motion: l["motion"] = motion
    if from_t: l["from"] = from_t
    if to is not None: l["to"] = to
    if keys: l["keys"] = keys
    return l


def img_layer(path, x, y, w, keys=None, from_t=0, to=None, layer_id=None, motion=None):
    l = {"type": "image", "path": path, "x": x, "y": y, "w": w}
    if layer_id: l["id"] = layer_id
    if motion: l["motion"] = motion
    if from_t: l["from"] = from_t
    if to is not None: l["to"] = to
    if keys: l["keys"] = keys
    return l


def text_layer(text, x, y, size, bold=True, color="#191916", keys=None, from_t=0, layer_id=None, motion=None):
    l = {"type": "text", "text": text, "x": x, "y": y, "size": size, "bold": bold, "color": color}
    if layer_id: l["id"] = layer_id
    if motion: l["motion"] = motion
    if from_t: l["from"] = from_t
    if keys: l["keys"] = keys
    return l


def pop_keys(t, y_base, dy=40):
    """Alpha 0→1 pop at t; y drops from y_base+dy to y_base (absolute)."""
    return [
        {"t": max(0.001, t - 0.05), "alpha": 0, "y": y_base + dy},
        {"t": t, "alpha": 1, "y": y_base},
    ]


def shake_keys(t, amp=0.03, n=3):
    ks = [{"t": max(0.001, t), "angle": 0}]
    for i in range(n):
        ks.append({"t": t + 0.09 + i * 0.13, "angle": amp * (1 if i % 2 == 0 else -1)})
    ks.append({"t": t + 0.09 + n * 0.13, "angle": 0})
    return ks


def region(rid, role, layer_ids, x, y, w, h, intent):
    return {"id": rid, "role": role, "layer_ids": layer_ids,
            "region": {"x": x, "y": y, "w": w, "h": h}, "intent": intent}


ACTOR_REGION = lambda ids, y=480, h=760: region("actor-region", "actor", ids, 290, y, 640, h,
                                                "Frame the planted character and its whole-body tilt/pose path.")
PROPS_REGION = lambda ids, y=600, h=1079, x=300, w=800: region(
    "props-region", "prop", ids, x, y, w, h,
    "Frame every prop path and its full reveal motion above the caption band.")

shots = []

# ===== S1: 20% =====
s = shots_meta[0]
t_twenty = rel(wtime("twenty", 1, s), s)
t_later = rel(wtime("later", 1, s), s)
shots.append({
    "start": s["start"], "end": s["end"],
    "portrait": {
        "intent": "Heading up top as background, worried character center, phone pops beside hand, battery-20 springs in below on 'twenty', percentage lands under the meter.",
        "background_ids": ["s1-title"],
        "regions": [
            ACTOR_REGION(["s1-actor"]),
            PROPS_REGION(["s1-phone", "s1-battery", "s1-pct"]),
        ],
    },
    "layers": [
        text_layer("MY PHONE:", center("MY PHONE:", 84), 250, 84, layer_id="s1-title"),
        pose_layer(0, 330, 520, 560, layer_id="s1-actor",
                   motion={"role": "actor", "reason": "Leaning worry pose tilts slightly as he dismisses the warning"},
                   keys=shake_keys(t_later, 0.02, 2)),
        img_layer("props/phone.png", 330, 880, 170,
                  layer_id="s1-phone",
                  motion={"role": "prop", "reason": "The phone pops up on the opening beat and tilts on the spoken word 'later'"},
                  keys=pop_keys(0.17, 880, 40)
                  + [{"t": t_later, "angle": 0}, {"t": t_later + 0.15, "angle": 0.09}, {"t": t_later + 0.35, "angle": 0}]),
        img_layer("props/battery-20.png", 380, 1240, 520, layer_id="s1-battery",
                  motion={"role": "prop", "reason": "Battery meter at 20% springs in on the spoken word 'twenty'"},
                  keys=pop_keys(t_twenty, 1240, 50)),
        text_layer("20%", center("20%", 60), 1560, 60, bold=True, color="#6a994e",
                   from_t=max(0.01, t_twenty + 0.05), layer_id="s1-pct",
),
    ],
})

# ===== S2: 10% =====
s = shots_meta[1]
t_ten = rel(wtime("ten", 1, s), s)
t_fine2 = rel(wtime("fine", 1, s), s)
t_video = rel(wtime("video", 1, s), s)
shots.append({
    "start": s["start"], "end": s["end"],
    "portrait": {
        "intent": "Same native staging; meter drops to 10 on 'Ten', phone tilts like playing a video on 'watching'.",
        "background_ids": ["s2-title"],
        "regions": [
            ACTOR_REGION(["s2-actor"]),
            PROPS_REGION(["s2-phone", "s2-battery", "s2-pct"]),
        ],
    },
    "layers": [
        text_layer("STILL FINE.", center("STILL FINE.", 84), 250, 84, layer_id="s2-title"),
        pose_layer(0, 330, 520, 560, layer_id="s2-actor",
                   motion={"role": "actor", "reason": "Dismissive shoulder shrug on 'Still fine', then head tilt while 'watching one more video'"},
                   keys=shake_keys(t_fine2, 0.02, 2) + shake_keys(t_video, 0.018, 2)[1:]),
        img_layer("props/phone.png", 330, 880, 170, layer_id="s2-phone",
                  motion={"role": "prop", "reason": "Phone tilts like playing a video on the spoken word 'watching'"},
                  keys=[{"t": t_video, "angle": 0}, {"t": t_video + 0.2, "angle": -0.12}, {"t": t_video + 0.5, "angle": -0.12}]),
        img_layer("props/battery-10.png", 380, 1240, 520, layer_id="s2-battery",
                  motion={"role": "prop", "reason": "Meter drops to 10% exactly on the spoken word 'Ten'"},
                  keys=pop_keys(t_ten, 1240, 50)),
        text_layer("10%", center("10%", 60), 1560, 60, bold=True, color="#6a994e",
                   from_t=max(0.01, t_ten + 0.05), layer_id="s2-pct",
                   keys=pop_keys(t_ten + 0.05, 1560, 30)),
    ],
})

# ===== S3: 5% =====
s = shots_meta[2]
t_five = rel(wtime("five", 1, s), s)
t_fine3 = rel(wtime("fine", 1, s), s)
t_totally = rel(wtime("totally", 1, s), s)
shots.append({
    "start": s["start"], "end": s["end"],
    "portrait": {
        "intent": "Meter turns yellow at 5 on 'Five', sweat pops by the head on 'fine', phone trembles on 'Totally'.",
        "background_ids": ["s3-title"],
        "regions": [
            region("actor-region", "actor", ["s3-actor", "s3-sweat"], 290, 380, 640, 900,
                   "Frame the leaning figure and the sweat reveal above it."),
            PROPS_REGION(["s3-phone", "s3-battery", "s3-pct"]),
        ],
    },
    "layers": [
        text_layer("HMMMM.", center("HMMMM.", 84), 250, 84, layer_id="s3-title"),
        pose_layer(0, 330, 520, 560, layer_id="s3-actor",
                   motion={"role": "actor", "reason": "Worry deepens: leaning figure tilts as the excuse lands"},
                   keys=shake_keys(t_totally, 0.025, 3)),
        img_layer("props/phone.png", 330, 880, 170, layer_id="s3-phone",
                  motion={"role": "prop", "reason": "Phone trembles on the denial 'Totally fine'"},
                  keys=[{"t": t_totally, "angle": 0}, {"t": t_totally + 0.1, "angle": 0.05},
                        {"t": t_totally + 0.22, "angle": -0.05}, {"t": t_totally + 0.34, "angle": 0.03},
                        {"t": t_totally + 0.46, "angle": 0}]),
        img_layer("props/battery-5.png", 380, 1240, 520, layer_id="s3-battery",
                  motion={"role": "prop", "reason": "Yellow 5% warning pops exactly on the spoken word 'Five'"},
                  keys=pop_keys(t_five, 1240, 50)),
        img_layer("props/sweat.png", 700, 420, 150, layer_id="s3-sweat",
                  motion={"role": "prop", "reason": "Sweat drops reveal the fake calm right on the spoken word 'fine'"},
                  keys=pop_keys(max(0.05, t_fine3 - 0.12), 420, -30)),
        text_layer("5%", center("5%", 60), 1560, 60, bold=True, color="#e8b23b",
                   from_t=max(0.01, t_five + 0.05), layer_id="s3-pct",
                   keys=pop_keys(t_five + 0.05, 1560, 30)),
    ],
})

# ===== S4: 1% PANIC =====
s = shots_meta[3]
t_one = rel(wtime("one", 1, s), s)
t_where = rel(wtime("where", 1, s), s)
shots.append({
    "start": s["start"], "end": s["end"],
    "portrait": {
        "intent": "Panic pose swaps in on 'One', red 1% meter pops, phone slips away on 'Where'.",
        "background_ids": ["s4-title"],
        "regions": [
            region("actor-region", "actor", ["s4-actor", "s4-actor-calm"], 290, 480, 640, 760,
                   "Frame the calm-to-panic pose swap with its quiver path."),
            PROPS_REGION(["s4-phone", "s4-battery", "s4-pct"]),
        ],
    },
    "layers": [
        text_layer("1%?!", center("1%?!", 96), 250, 96, color="#c94a3d", layer_id="s4-title"),
        pose_layer(0, 330, 520, 560, to=max(0.02, t_one), layer_id="s4-actor-calm"),
        pose_layer(1, 330, 520, 560, from_t=max(0.01, t_one), layer_id="s4-actor",
                   motion={"role": "actor", "reason": "Character swaps to the screaming panic pose exactly on 'One percent' and quivers on 'Where'"},
                   keys=shake_keys(t_where, 0.045, 4)),
        img_layer("props/battery-1.png", 380, 1240, 520, layer_id="s4-battery",
                  motion={"role": "prop", "reason": "Red 1% meter springs in on the spoken word 'One'"},
                  keys=pop_keys(t_one, 1240, 50)),
        img_layer("props/phone.png", 860, 640, 230, to=max(0.05, t_where + 0.3), layer_id="s4-phone",
                  motion={"role": "prop", "reason": "Phone slips from the hand on the panicked 'Where'"},
                  keys=[{"t": t_where, "alpha": 1, "y": 640}, {"t": t_where + 0.16, "alpha": 0, "y": 760}]),
        text_layer("1%", center("1%", 60), 1560, 60, bold=True, color="#c94a3d",
                   from_t=max(0.01, t_one + 0.05), layer_id="s4-pct",
                   keys=pop_keys(t_one + 0.05, 1560, 30)),
    ],
})

# ===== S5: THE SEARCH =====
s = shots_meta[4]
t_couch = rel(wtime("couch", 1, s), s)
t_drawer = rel(wtime("drawer", 1, s), s)
t_kitchen = rel(wtime("kitchen", 1, s), s)
shots.append({
    "start": s["start"], "end": s["end"],
    "portrait": {
        "intent": "Vertical search ladder: three location labels pop top to bottom on their spoken words, arrow swings down the ladder, searching character at the bottom.",
        "background_ids": ["s5-title"],
        "regions": [
            region("info-region", "information", ["s5-l1", "s5-couch", "s5-l2", "s5-drawer", "s5-l3", "s5-kitchen", "s5-arrow"], 440, 300, 680, 820,
                   "Frame the three labels and the swinging arrow with complete paths."),
            region("actor-region", "actor", ["s5-actor"], 400, 1080, 480, 599,
                   "Frame the searching figure's tilt path above the caption band."),
        ],
    },
    "layers": [
        text_layer("THE SEARCH", center("THE SEARCH", 84), 250, 84, layer_id="s5-title"),
        pose_layer(0, 420, 1120, 420, layer_id="s5-actor",
                   motion={"role": "actor", "reason": "Searching figure tilts toward each failed location"},
                   keys=[{"t": t_couch, "angle": -0.06}, {"t": t_drawer, "angle": 0.04}, {"t": t_kitchen, "angle": -0.08}]),
        text_layer("Couch? No.", center("Couch? No.", 62), 380, 62,
                   from_t=max(0.01, t_couch), layer_id="s5-l1",
                   keys=pop_keys(t_couch, 380, 36)),
        img_layer("props/couch.png", 850, 320, 190, layer_id="s5-couch",
                  motion={"role": "prop", "reason": "The searched couch pops beside its label on the spoken word 'Couch'"},
                  keys=pop_keys(t_couch, 320, 36)),
        text_layer("Drawer? No.", center("Drawer? No.", 62), 640, 62,
                   from_t=max(0.01, t_drawer), layer_id="s5-l2",
                   keys=pop_keys(t_drawer, 640, 36)),
        img_layer("props/drawer.png", 860, 580, 170, layer_id="s5-drawer",
                  motion={"role": "prop", "reason": "The searched drawer pops beside its label on the spoken word 'Drawer'"},
                  keys=pop_keys(t_drawer, 580, 36)),
        text_layer("KITCHEN?!", center("KITCHEN?!", 78), 900, 78, color="#c94a3d",
                   from_t=max(0.01, t_kitchen), layer_id="s5-l3",
                   keys=pop_keys(t_kitchen, 900, 40)),
        img_layer("props/kitchen.png", 850, 830, 200, layer_id="s5-kitchen",
                  motion={"role": "prop", "reason": "The absurd kitchen reveal pops beside the red label on the spoken word 'kitchen'"},
                  keys=pop_keys(t_kitchen, 830, 40)),
        {"type": "arrow", "x": 1000, "y": 400, "w": 110, "id": "s5-arrow",
         "motion": {"role": "information", "reason": "The pointer arrow swings down the ladder following the failed search"},
         "keys": [{"t": t_couch, "angle": 0.9, "y": 400}, {"t": t_drawer, "angle": 0.6, "y": 660},
                  {"t": t_kitchen, "angle": 1.2, "y": 920}]},
    ],
})

# ===== S6: FOUND IT → PLUG IT IN =====
s = shots_meta[5]
t_found = rel(wtime("found", 1, s), s)
t_plug1 = rel(wtime("plug", 1, s), s)
t_in2 = rel(wtime("in", 2, s), s)
shots.append({
    "start": s["start"], "end": s["end"],
    "portrait": {
        "intent": "Charger pops on 'Found', travels to the phone and connects on 'Plug it in'; charging meter lands on the final 'in!'.",
        "background_ids": ["s6-title"],
        "regions": [
            ACTOR_REGION(["s6-actor"]),
            region("props-region", "prop", ["s6-phone", "s6-charger", "s6-battery"], 100, 560, 970, 1119,
                   "Frame the charger travel path, the plug contact and the charging meter."),
        ],
    },
    "layers": [
        text_layer("FOUND IT!", center("FOUND IT!", 84), 250, 84, color="#6a994e", layer_id="s6-title"),
        pose_layer(0, 330, 520, 560, layer_id="s6-actor",
                   motion={"role": "actor", "reason": "Relieved lean forward as the charger connects"},
                   keys=[{"t": t_plug1, "angle": 0}, {"t": t_plug1 + 0.25, "angle": -0.05}, {"t": t_plug1 + 0.6, "angle": 0}]),
        img_layer("props/phone.png", 800, 620, 260, layer_id="s6-phone"),
        img_layer("props/charger.png", 300, 940, 420, layer_id="s6-charger",
                  motion={"role": "prop", "reason": "Charger pops on 'Found' then physically travels to the phone and plugs in on 'Plug it in'"},
                  keys=pop_keys(t_found, 940, 46)
                  + [{"t": t_plug1, "x": 300, "y": 940, "angle": 0.5},
                     {"t": t_plug1 + 0.45, "x": 600, "y": 740, "angle": 0.12},
                     {"t": t_plug1 + 0.7, "x": 640, "y": 720, "angle": 0}]),
        img_layer("props/battery-charging.png", 380, 1240, 520, layer_id="s6-battery",
                  motion={"role": "prop", "reason": "Charging meter with bolt lands on the final 'in!'"},
                  keys=pop_keys(max(0.05, t_in2), 1240, 50)),
    ],
})

# ===== S7: 0% DEATH =====
s = shots_meta[6]
t_zero = rel(wtime("zero", 1, s), s)
t_dies = rel(wtime("dies", 1, s), s)
shots.append({
    "start": s["start"], "end": s["end"],
    "portrait": {
        "intent": "Deflated pose settles on 'Zero', dead phone swap on 'dies', empty gray meter holds the grief.",
        "background_ids": ["s7-title"],
        "regions": [
            ACTOR_REGION(["s7-actor"]),
            PROPS_REGION(["s7-phone-alive", "s7-phone", "s7-battery"], y=580, h=1099),
        ],
    },
    "layers": [
        text_layer("0%...", center("0%...", 84), 250, 84, layer_id="s7-title"),
        pose_layer(2, 330, 520, 560, layer_id="s7-actor",
                   motion={"role": "actor", "reason": "Deflated hand-on-cheek pose settles on the spoken 'Zero'"},
                   keys=pop_keys(max(0.01, t_zero), 520, 30)),
        img_layer("props/phone.png", 800, 620, 260, to=max(0.05, t_dies), layer_id="s7-phone-alive"),
        img_layer("props/phone-dead.png", 800, 620, 260, from_t=max(0.01, t_dies), layer_id="s7-phone",
                  motion={"role": "prop", "reason": "Screen dies to black exactly on the spoken word 'dies'"},
                  keys=[{"t": t_dies, "alpha": 0.2, "y": 640}, {"t": t_dies + 0.25, "alpha": 1, "y": 620}]),
        img_layer("props/battery-0.png", 380, 1240, 520, layer_id="s7-battery",
                  motion={"role": "prop", "reason": "Empty gray meter pops on the spoken 'Zero'"},
                  keys=pop_keys(t_zero, 1240, 50)),
    ],
})

# ===== S8: HOPE =====
s = shots_meta[7]
t_spark = rel(wtime("spark", 1, s), s)
t_charging = rel(wtime("charging", 1, s), s)
shots.append({
    "start": s["start"], "end": s["end"],
    "portrait": {
        "intent": "Relief pose returns on 'Then', phone brightens on 'spark', charging bolt meter springs in on 'charging'.",
        "background_ids": ["s8-title"],
        "regions": [
            ACTOR_REGION(["s8-actor"]),
            PROPS_REGION(["s8-phone", "s8-battery"], y=580, h=1099),
        ],
    },
    "layers": [
        text_layer("WAIT.", center("WAIT.", 84), 250, 84, color="#6a994e", layer_id="s8-title"),
        pose_layer(0, 330, 520, 560, from_t=0.08, layer_id="s8-actor",
                   motion={"role": "actor", "reason": "Hopeful lean back toward the phone on 'Then'"},
                   keys=[{"t": t_spark, "angle": 0}, {"t": t_spark + 0.2, "angle": 0.06}, {"t": t_spark + 0.45, "angle": 0}]),
        img_layer("props/phone.png", 800, 620, 260, layer_id="s8-phone",
                  motion={"role": "prop", "reason": "Phone revives: brightens on the 'spark of hope'"},
                  keys=[{"t": t_spark, "alpha": 0.3}, {"t": t_spark + 0.3, "alpha": 1}]),
        img_layer("props/battery-charging.png", 380, 1240, 520, layer_id="s8-battery",
                  motion={"role": "prop", "reason": "Charging bolt meter springs in on the spoken word 'charging'"},
                  keys=pop_keys(max(0.05, t_charging), 1240, 50)),
    ],
})

# ===== S9: THE LESSON =====
s = shots_meta[8]
t_lesson = rel(wtime("lesson", 1, s), s)
t_twenty2 = rel(wtime("twenty", 1, s), s)
shots.append({
    "start": s["start"], "end": DURATION,
    "portrait": {
        "intent": "Lesson heading pops on 'lesson', underline draws under it, deadpan character holds, green 20% meter returns on 'twenty'.",
        "background_ids": [],
        "regions": [
            region("heading-region", "information", ["s9-title", "s9-underline"], 380, 240, 520, 180,
                   "Frame the lesson heading pop and its self-drawing underline."),
            region("actor-region", "actor", ["s9-actor"], 380, 580, 560, 780,
                   "Frame the deadpan hold with its small closing tilt."),
            region("props-region", "prop", ["s9-battery"], 360, 1200, 560, 479,
                   "Frame the returning green meter above the caption band."),
        ],
    },
    "layers": [
        text_layer("THE LESSON:", center("THE LESSON:", 84), 250, 84, from_t=max(0.01, t_lesson), layer_id="s9-title",
                   keys=pop_keys(t_lesson, 250, 34)),
        {"type": "underline", "x": center("THE LESSON:", 84), "y": 360, "w": 480, "id": "s9-underline",
         "motion": {"role": "information", "reason": "Hand-drawn underline draws itself under the lesson heading"},
         "from": max(0.02, t_lesson + 0.15),
         "keys": [{"t": max(0.03, t_lesson + 0.15), "progress": 0}, {"t": max(0.2, t_lesson + 0.55), "progress": 1}]},
        pose_layer(2, 400, 620, 500, layer_id="s9-actor",
                   motion={"role": "actor", "reason": "Deadpan side-eye hold; small tilt on the final word 'right'"},
                   keys=[{"t": max(0.1, DURATION - s["start"] - 1.2), "angle": 0},
                         {"t": max(0.2, DURATION - s["start"] - 0.7), "angle": 0.03}]),
        img_layer("props/battery-20.png", 380, 1240, 520, layer_id="s9-battery",
                  motion={"role": "prop", "reason": "Green 20% meter returns on the spoken word 'twenty'"},
                  keys=pop_keys(max(0.05, t_twenty2), 1240, 50)),
    ],
})

# ---------------------------------------------------------------- SFX
sfx = [
    {"kind": "file", "path": "sfx/click_001.ogg", "time": 0.37, "gain": 0.2},
    {"kind": "file", "path": "sfx/lowDown.ogg", "time": wtime("ten"), "gain": 0.24},
    {"kind": "file", "path": "sfx/lowDown.ogg", "time": wtime("five"), "gain": 0.26},
    {"kind": "file", "path": "sfx/boing.flac", "time": wtime("totally"), "gain": 0.22},
    {"kind": "file", "path": "sfx/error_001.ogg", "time": wtime("one"), "gain": 0.24},
    {"kind": "file", "path": "sfx/bung_01.mp3", "time": wtime("couch") + 0.55, "gain": 0.23},
    {"kind": "file", "path": "sfx/bing_01_0.mp3", "time": wtime("drawer") + 0.55, "gain": 0.21},
    {"kind": "file", "path": "sfx/error_001.ogg", "time": wtime("kitchen"), "gain": 0.24},
    {"kind": "file", "path": "sfx/swish-1.wav", "time": wtime("found"), "gain": 0.22},
    {"kind": "file", "path": "sfx/powerUp1.ogg", "time": wtime("plug") + 0.5, "gain": 0.24},
    {"kind": "file", "path": "sfx/lowDown.ogg", "time": wtime("dies"), "gain": 0.26},
    {"kind": "file", "path": "sfx/bing_01_0.mp3", "time": wtime("spark") + 0.4, "gain": 0.21},
    {"kind": "pop", "time": wtime("twenty"), "gain": 0.18},
]

project = {
    "version": 1,
    "style": "B1",
    "width": 720,
    "height": 1280,
    "fps": 30,
    "voice": {"path": "tts_out/narration.wav", "lead": 0, "tail": 0},
    "music": {"path": "music/bgm-carefree.mp3", "gain": 0.06},
    "ambience": [{"path": "sfx/loop_rain.ogg", "start": 0, "end": DURATION, "gain": 0.045, "loop": True}],
    "captions": captions,
    "shots": shots,
    "sfx": sfx,
    "portrait": {"safe_area": {"left": 0.06, "right": 0.12, "top": 0.08, "bottom": 0.18}},
    "reference_review": {
        "author_id": "milessfly-agent",
        "capability": {
            "mode": "limited",
            "environment": "GitHub Actions ubuntu-latest (headless render); encoded-frame review in sandbox",
            "limitations": [
                            {"capability": "macOS Chalkboard hand-lettering font (B1 default caption face)",
                             "observed": "Decoded frames at 2.5s and 12.2s: bundled OFL Comic Neue Regular/Bold covers every Latin glyph; no missing-glyph boxes; lettering rounded, upright, gray, one line",
                             "impact": "Letterforms differ from the approved Chalkboard baseline; hierarchy, readability and caption treatment preserved"},
                            {"capability": "Image-generation API for story plates and props",
                             "observed": "All props authored procedurally in Python (phone, five battery states, charger, couch, drawer, kitchen, sweat); alpha contact verified in encoded frames",
                             "impact": "Props are code-drawn rather than model-painted; ink weight and accent palette kept within the B1 visual language"},
                            {"capability": "Bundled pose-atlas figure proportions",
                             "observed": "Atlas poses are the skill's approved implementation; encoded figures measure about 2.5 heads tall with tucked legs",
                             "impact": "Silhouette differs from the 4-4.5-head generated-asset guide; identity features (tufts, oval eyes, lean) preserved"},
                            {"capability": "Live phone-size playback review",
                             "observed": "Review used the encoded 720x1280 MP4: contact sheet at thumbnail scale, full-size frame reads, ffprobe duration and volumedetect decode",
                             "impact": "Phone-chrome overlap assessed against default safe-area fractions only, not a real device UI"},
        ],
        },
    },
}

json.dump(project, open(OUT, "w"), indent=1, ensure_ascii=False)
print("PROJECT WRITTEN:", OUT)
print("duration:", DURATION, "| shots:", len(shots), "| captions:", len(captions), "| sfx:", len(sfx))
