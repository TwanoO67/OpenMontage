import sys, numpy as np, subprocess
f=sys.argv[1]
raw=subprocess.run(["ffmpeg","-v","error","-i",f,"-ac","1","-ar","22050","-f","s16le","-"],capture_output=True).stdout
x=np.frombuffer(raw,np.int16).astype(np.float32)/32768; sr=22050; hop=512; win=1024
fr=np.lib.stride_tricks.sliding_window_view(x,win)[::hop]
S=np.abs(np.fft.rfft(fr*np.hanning(win),axis=1))
flux=np.maximum(0,np.diff(np.log1p(S*10),axis=0)).sum(1); fps=sr/hop
flux=(flux-flux.mean())/flux.std()
n=len(flux); ac=np.correlate(flux,flux,'full')[n-1:]
best=None
for bpm in np.arange(70,200,0.1):
    L=60/bpm*fps
    sc=sum(np.interp(L*k,np.arange(n),ac) for k in range(1,9))
    if best is None or sc>best[0]: best=(sc,bpm)
bpm=best[1]; P=60/bpm
ph=max(np.arange(0,P,0.005),key=lambda p: np.interp((np.arange(p,n/fps,P))*fps,np.arange(n),flux).sum())
print("bpm",round(bpm,2),"phase",round(ph,3),"beat",round(P,4))
# per-bar (4 beats) energy
rms=np.sqrt((fr**2).mean(1))
bars=np.arange(ph,n/fps,4*P)
print(" ".join(f"{b:.2f}:{rms[int(b*fps):int((b+4*P)*fps)].mean()*100:.0f}" for b in bars))
