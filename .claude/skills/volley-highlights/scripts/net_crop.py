"""Validation view: 10 fps tiles cropped on the net zone around an instant.
Usage: python net_crop.py <video> <t_seconds> <out.jpg> [--before 0.6] [--dur 1.6] [--x0 0.25] [--vf transpose=1]
Tile i (row-major, 4x4) => t - before + i/10. Read: contact on ball? ball over the net? does it come straight back?
"""
import argparse, subprocess
p = argparse.ArgumentParser()
p.add_argument("video"); p.add_argument("t", type=float); p.add_argument("out")
p.add_argument("--before", type=float, default=0.6); p.add_argument("--dur", type=float, default=1.6)
p.add_argument("--x0", type=float, default=0.25, help="crop left edge (0-1); 0.1 when the net is left-center")
p.add_argument("--vf", default="")
a = p.parse_args()
pre = (a.vf + ",") if a.vf else ""
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, a.t - a.before):.2f}", "-i", a.video, "-t", str(a.dur),
                "-vf", f"{pre}fps=10,crop=iw*0.62:ih*0.62:iw*{a.x0}:0,scale=400:-2,tile=4x4",
                "-frames:v", "1", a.out], check=True)
