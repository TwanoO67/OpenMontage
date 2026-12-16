"""Build SM3Hype props from the highlight selections (bar-synced to music)."""
import json, sys
import os
SP = os.environ.get("HL_DIR", ".")  # dir holding highlights_set{1,2,3}.json
BAR = 4 * 60 / float(os.environ.get("HL_BPM", "106"))  # from beats.py
B0 = float(os.environ.get("HL_PHASE", "0.29"))  # first downbeat (s), from beats.py
def bar(k): return B0 + k * BAR

H = {}
for n in (1, 2, 3):
    try:
        for h in json.load(open(f"{SP}/highlights_set{n}.json")):
            H[(n, round(h["start"], 1))] = h
    except FileNotFoundError:
        pass

LABEL = {"attaque": "ATTAQUE", "block": "BLOCK", "defense": "DÉFENSE", "reception": "RÉCEPTION"}
MUSIC = os.environ.get("HL_MUSIC", "sm3/music.mp3")  # path relative to remotion-composer/public

def clip(n, start, t0, bars, zoom=None, slow=True, label=True, set_tag=None, fx=True, base_rate=1.0, pre=None, peak=None, zc=None):
    h = dict(H[(n, start)])
    if peak is not None: h["peak"] = peak
    if zc is not None: h["zoom_center"] = zc
    dur = bars * BAR
    file_start = max(0, h["start"] - 1.0)
    c = {"src": f"sm3/s{n}_{h['start']:.1f}.mp4", "start": round(t0, 3), "dur": round(dur, 3)}
    if slow and bars >= 2:
        a = pre if pre is not None else 1.6
        c.update(slowAt=a, slowDur=1.3, slowRate=0.3)
    else:
        a = pre if pre is not None else dur * 0.5
    c["srcFrom"] = round(max(0, h["peak"] - a * base_rate - file_start), 3)
    zc = h.get("zoom_center", [0.5, 0.5])
    c.update(zoomCx=zc[0], zoomCy=zc[1], zoomScale=zoom or (1.35 if n == 1 else 1.6))
    if isinstance(label, str):
        c["label"] = label
    elif label and h["type"] in LABEL:
        c["label"] = LABEL[h["type"]]
    if set_tag: c["setTag"] = set_tag
    if not fx: c["fx"] = False
    if base_rate != 1.0: c["baseRate"] = base_rate
    return c

plan = json.load(open(sys.argv[1]))
clips, titles = [], []
k = 0
for item in plan["clips"]:
    if "raw" in item:
        r = dict(item["raw"]); r["start"] = round(bar(item["bar"]), 3); r["dur"] = round(item["bars"] * BAR, 3)
        clips.append(r); continue
    t0 = bar(item.pop("bar")) if "bar" in item else None
    clips.append(clip(item.pop("set"), item.pop("start"), t0, **item))
for tt in plan["titles"]:
    s = bar(tt["bar"]); e = bar(tt["bar"] + tt["bars"])
    titles.append({"start": round(s, 3), "dur": round(e - s, 3), "kind": tt["kind"], "lines": tt["lines"]})
# music: [0, 63.69] then [86.33 -> end]
MUSIC_END = float(os.environ.get("HL_MUSIC_END", "106.7"))
A_END = bar(int(os.environ.get("HL_CUT_BAR", "28")))  # music part A ends here (video = music time)
B_FROM = bar(int(os.environ.get("HL_RESUME_BAR", "38")))  # music resumes at this bar
total = A_END + (MUSIC_END - B_FROM)
music = [{"src": MUSIC, "at": 0, "from": 0, "to": round(A_END, 3)},
         {"src": MUSIC, "at": round(A_END, 3), "from": round(B_FROM, 3), "to": MUSIC_END}]
json.dump({"clips": clips, "titles": titles, "music": music, "totalSeconds": round(total, 2)},
          open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
print("total", round(total, 2), "clips", len(clips))
