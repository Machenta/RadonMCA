"""Stationary coloured noise with explicit out-of-band folding. No RF extrapolation."""
from chain import *
import subprocess,ctypes
from functools import lru_cache
subprocess.run('cc -shared -fPIC -O3 replay.c -o build/replay.so'.split(),check=True)
run=ctypes.CDLL(str(w/'replay.so')).replay
run.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int];run.restype=None
rng=np.random.default_rng(430013)
fs=500000
lsb=3.3/4096
def detect(volts):
 x=np.ascontiguousarray(np.clip(np.floor(volts/lsb),0,4095),dtype=np.uint16)
 y=np.zeros_like(x);run(x.ctypes.data,y.ctypes.data,x.shape[1],x.shape[0])
 return y
@lru_cache(None)
def spectrum(case):
 x,y=np.loadtxt(w/f'{case}_psd_6.dat').T
 # Integrate linear PSD on its own frequency mesh. Fold at Nyquist
 # using 10 Hz bins, refined below 1 MHz relative to the SPICE sweep.
 freq=np.arange(0,fs/2+10,10)
 p=np.zeros_like(freq,dtype=float)
 for j in range(400):
    f=(j+1)*fs/2-freq if j%2 else j*fs/2+freq
    p+=np.interp(f,x,y*y,left=0,right=0)
 rms=np.sqrt(np.trapezoid(y*y,x))
 assert abs(np.sqrt(np.trapezoid(p,freq))/rms-1)<.01
 return freq,p,rms
def noise(case,n,batch,sigma):
 f,p,r=spectrum(case)
 scale=np.sqrt(np.interp(np.fft.rfftfreq(n,1/fs),f,p)*fs/2)
 scale*=r/np.sqrt(np.mean(scale**2))
 colored=np.fft.irfft(np.fft.rfft(rng.standard_normal((batch,n)))*scale,n)
 return colored+sigma*lsb*rng.standard_normal((batch,n))
def wave(s,k,e):
 return np.loadtxt(w/f'{s}_{k}_{e}.dat',usecols=(0,2)).T
def study(s,k,e,sigma):
 t,y=wave(s,k,e)
 n=1024;b=512
 times=(np.arange(n)[None,:]-512+rng.random((b,1)))/fs
 a=np.interp(times,t,y,right=y[0])
 if sigma>=0:a+=noise(s,n,b,sigma)
 event=detect(a)
 # Detector returns the bin after 4 quiet samples. Gate around simulated hit.
 gate=event[:,522:620]
 codes=gate.max(axis=1)
 values=codes[codes>0]
 p=np.percentile(values,[5,50,95]) if values.size else ['']*3
 return [s,k,e,sigma,b,len(values),np.sum(np.count_nonzero(gate,axis=1)>1),*p,np.std(values) if values.size else '']
if __name__=='__main__':
 with open(results/'dark.csv','w') as f:
    out=csv.writer(f);out.writerow(['case','adc_sigma_LSB','analog_mVrms','combined_mVrms','seconds','triggers','above_channel_100'])
    for s in cases:
        if s=='overload':continue
        for sigma in ([1.5,4] if s in ['470p_3300n_g2'] else [1.5]):
            total=high=0;ss=0
            for i in range(10):
                a=noise(s,500000,1,sigma);ss+=np.mean(a*a)
                y=detect(a+wave(s,'hit',6)[1][0])
                total+=np.count_nonzero(y);high+=np.count_nonzero(y>=100)
            assert abs(np.sqrt(ss/10)/np.hypot(spectrum(s)[2],sigma*lsb)-1)<.03
            out.writerow([s,sigma,spectrum(s)[2]*1000,np.sqrt(ss/10)*1000,10*(1-256/fs),total,high]);f.flush()
 with open(results/'channels.csv','w') as f:
    out=csv.writer(f);out.writerow('case test MeV_or_gap_us adc_sigma_LSB trials nonempty multiple p05 median p95 sd'.split())
    for r in csv.DictReader(open(results/'analog.csv')):
        s,k,e=r['case'],r['test'],float(r['argument'])
        if s=='overload' or k=='sample':continue
        for sigma in ([-1,1.5,4] if e==6 else [1.5]):
            out.writerow(study(s,k,int(e) if e.is_integer() else e,sigma));f.flush()
