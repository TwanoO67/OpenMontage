"""Pre-cut highlight clips from the HEVC source to H.264 1080p30 into remotion-composer/public/<dir>/.
Usage: python extract_clips.py <set_n> <source.mp4> <highlights.json> <public_subdir> [extra_vf]
Each clip spans [start-1, end+1]; file name s<set>_<start>.mp4 (file starts at start-1 s).
Two entries with the same start overwrite each other: give distinct starts.
"""
import json, subprocess, sys
setn, src, js, sub = sys.argv[1:5]
vf = (sys.argv[5] + ",") if len(sys.argv) > 5 else ""
for h in json.load(open(js)):
    s = max(0, h["start"] - 1.0); d = h["end"] - h["start"] + 2.0
    out = f"remotion-composer/public/{sub}/s{setn}_{h['start']:.1f}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s:.2f}", "-i", src, "-t", f"{d:.2f}",
                    "-vf", f"{vf}scale=1920:1080,fps=30", "-c:v", "libx264", "-preset", "fast", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", out], check=True)
    print(out)
