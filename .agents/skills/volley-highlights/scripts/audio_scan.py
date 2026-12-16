import sys, numpy as np, wave
w = wave.open(sys.argv[1]); sr = w.getframerate()
x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)/32768
hop = int(sr*0.05); win = 2048
n = (len(x)-win)//hop
freqs = np.fft.rfftfreq(win, 1/sr)
band = (freqs>2000)&(freqs<4500)
rms = np.zeros(n); wh = np.zeros(n)
hann = np.hanning(win)
for i in range(n):
    seg = x[i*hop:i*hop+win]
    rms[i] = np.sqrt((seg**2).mean())
    S = np.abs(np.fft.rfft(seg*hann))
    b = S[band]
    # tonality: peak vs median in band, and band energy share
    wh[i] = (b.max()/ (np.median(b)+1e-9)) * (b.sum()/(S.sum()+1e-9))
t = np.arange(n)*0.05
np.save(sys.argv[2], np.stack([t,rms,wh]))
thr = np.percentile(wh, 99.3)
ev=[]; last=-5
for i in np.where(wh>thr)[0]:
    if t[i]-last>1.5: ev.append(t[i])
    last=t[i] if t[i]-last>1.5 or True else last
print("whistle thr",thr, "events", len(ev))
print(" ".join(f"{e:.1f}" for e in ev))
# loud peaks (cheers): 1s smoothed rms
k=20; sm=np.convolve(rms,np.ones(k)/k,'same')
p=np.percentile(sm,97)
pk=[];last=-10
for i in np.argsort(-sm):
    if sm[i]<p: break
    if all(abs(t[i]-q)>6 for q in pk): pk.append(t[i])
print("loud peaks", " ".join(f"{q:.0f}" for q in sorted(pk)))
