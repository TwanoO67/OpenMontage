"""Recalage GoPro <-> téléphone par corrélation de l'enveloppe audio (sifflets, ballons, cris).
Usage: python sync.py A.wav B.wav  -> offset tel que t_B = t_A + offset (secondes), et score."""
import sys, numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve, butter, sosfilt
def env(p, hz=100):
    sr, x = wavfile.read(p); x = x.astype(np.float32)
    if x.ndim > 1: x = x.mean(1)
    x = sosfilt(butter(4, [1500, 5000], "bandpass", fs=sr, output="sos"), x)   # sifflets / impacts
    n = sr // hz; e = np.sqrt((x[: len(x) // n * n].reshape(-1, n) ** 2).mean(1))
    e = np.log1p(e); e = np.diff(e, prepend=e[0]); e[e < 0] = 0
    return (e - e.mean()) / (e.std() + 1e-9)
a, b = env(sys.argv[1]), env(sys.argv[2])
c = fftconvolve(b, a[::-1], mode="full"); lag = np.argmax(c) - (len(a) - 1)
srt = np.sort(c)[::-1]
print(f"offset {lag/100:.2f} s (t_B = t_A + offset)  pic {srt[0]:.0f}  2e pic {srt[50]:.0f}")
