from sweep import *
with open('bench.csv','w') as f:
 out=csv.writer(f);out.writerow('dummy_pF step_mV TP6_min_mV TP6_max_mV TP8_peak_mV TP8_min_mV peak_us'.split())
 for c in (0,95,470,1000,2000):
  for v in (267,534,1068):
   deck=Path('decks/cal.cir').read_text().replace('AFE A18','AFE A19').replace('Copen ANODE 0 3p',f'Copen ANODE 0 3p\nCdummy ANODE BIAS {c or 0.001}p\nR21 SUM CSA 511k\nR22 CSA PZ 357').replace('0 .534 ',f'0 {v/1000} ').replace('bench.dat','cal.dat')
   (work/'cal.cir').write_text(deck)
   t,a,_,y,_=waveform(work,'cal').T
   assert t[-1]>159e-6 and min(a)>.1
   a=(a-a[0])*1000;y=(y-y[0])*1000
   out.writerow([c,v,*np.round([a.min(),a.max(),y.max(),y.min(),t[y.argmax()]*1e6-20],3)])
