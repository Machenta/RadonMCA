"""Generate bench reference PDF and a fresh measurement template. Save observations separately."""
import csv,os
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
os.chdir(Path(__file__).parent)
def read(file):
 with open(file) as f:return list(csv.reader(f))
book=Workbook()
book.remove(book.active)
for name,file,fields in [
 ('Scope','results/scope.csv',['Measured J7 mV','TP6 mV actual','TP7 mV actual','TP8 mV actual','Delay µs actual','Tail mV actual','Temperature °C','RH %','Board ID','Notes']),
 ('Detector','results/options.csv',['Sensor ID','Measured bias V','Idle TP6 V','Peak J4 mV','RMS mV measured','Bandwidth Hz','Pico bin','Notes']),
 ('BOM','bom.csv',[])]:
 sheet=book.create_sheet(name)
 rows=read(file)
 sheet.append(rows[0]+fields)
 for row in rows[1:]:
  def parse(x):
   try:return float(x)
   except ValueError:return x
  sheet.append([parse(v) if name!='BOM' else v for v in row]+['']*len(fields))
 for i,row in enumerate(sheet.rows):
  for j,cell in enumerate(row):
   measure=j>=len(rows[0])
   cell.fill=PatternFill('solid',fgColor=('05786F' if measure else '18394C') if not i else ('DEF6EF' if measure else ('EFF4F7' if i%2 else 'FFFFFF')))
   if not i:cell.font=Font(color='FFFFFF',bold=True)
 for j,col in enumerate(sheet.columns,1):
  sheet.column_dimensions[get_column_letter(j)].width=max(13,max(len(str(c.value)) for c in col)+4)
 sheet.auto_filter.ref=sheet.dimensions
 sheet.freeze_panes='B2'
book.save('Lab-template.xlsx')
fig=plt.figure(figsize=(8.27,11.69))
navy='#163449'
def txt(x,y,s,size=10,b=False):fig.text(x,y,s,color=navy,fontsize=size,weight='bold' if b else 'normal')
txt(.08,.94,'A18 Direct    /    Signal injection',22,True)
txt(.08,.91,'Sensor disconnected     •     R24 fitted, J5 and JP4 open     •     No MCA or external bias',10,True)
txt(.08,.875,'Measure 534 mV at J7 into the fitted 200 Ω load. Use a 100 ns rising edge, 1 ms high,')
txt(.08,.855,'2 ms period. Start at 133.5 mV. TP6 and TP8 each have a 10 MΩ, 12 pF probe model.')
ax=fig.add_axes([.14,.585,.78,.225])
for mode,color in zip(['base','A','B','C','BC'],['#173d61','#c35b28','#3677bd','#148277','#8750a7']):
 t,c,s,y,j=np.loadtxt('build/scope_'+mode+'_534.dat').T
 ax.plot(t*1e6-20,1e3*(y-y[0]),label=mode,color=color,lw=1.8)
ax.set(xlim=(-4,90),ylabel='TP8 excursion (mV)',xlabel='Time from leading edge (µs)')
ax.grid(alpha=.2)
ax.legend(frameon=False,ncol=2)
ax.spines[['top','right']].set_visible(False)
txt(.08,.505,'Expected excursions from idle',14,True)
rows=[[r[0]]+[f'{float(v):.2f}' for v in r[3:]] for r in read('results/scope.csv')[1:] if r[1]=='534']
ax=fig.add_axes([.08,.245,.84,.235]);ax.axis('off')
table=ax.table(cellText=rows,colLabels=['Group','TP6 mV','TP7 mV','TP8 mV','Peak µs','140 µs mV'],bbox=[0,0,1,1],cellLoc='center')
for (i,j),cell in table.get_celld().items():
 cell.set_facecolor(navy if not i else ('#e8f4f3' if i%2 else '#f7f9fb'));cell.set_edgecolor('white')
 cell.get_text().set_color('white' if not i else navy)
txt(.08,.208,'Populate complete groups with power removed and detector unplugged.',10,True)
for i,s in enumerate(['A   Leakage      R21 2.2 MΩ  +  R22 1.54 kΩ','B   Range         C17 3.3 pF  +  C18 4.7 nF','C   Shaping     C19 560 pF  +  C20 15 nF  +  C21 680 pF','TP7 values omit probe loading. Peak time and tail refer to TP8.','Simulation only. Confirm rail voltages and idle levels before injection.']):
 txt(.08,.18-i*.024,s)
fig.savefig('Bench.pdf')
