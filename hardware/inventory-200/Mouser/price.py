"""Reprice the 29 December 2026 70-line Mouser planning basket."""
from pathlib import Path
import csv,json,os,zipfile,collections
import openpyxl,xlsxwriter
os.chdir(Path(__file__).parent)
def read(p):return list(csv.reader(open(p,encoding='utf-8-sig')))[1:]
rates=dict(EUR=1,USD=1.0677,GBP=.83538,HUF=365.85,INR=99.8255,MYR=4.4496,AUD=1.6424)
audit={r[1]:r for r in list(openpyxl.load_workbook('Mouser-check.xlsx',data_only=True)['Audit'].values)[1:]}
data=json.load(open('prices.json'))
imp=read('Mouser-import.csv')
assert [r[:2] for r in data]==imp and len(audit)==len(data)==70
out=[];buy=[]
for i,(orig,q,c,p,t,url,age) in enumerate(data,1):
 status,m,num,desc,a,f,prev,stock,note,_=audit[orig]
 q=int(q)
 assert num==q and q>=t and q>=len((a or '').split())+len((f or '').split())
 if i==34:
  m='RC1206FR-078K66L';status='Substitute';stock=23338
  note='Proposed Yageo cut tape, 1206 8.66 kΩ 1% 250 mW. Original RMCF1206FT8K66 listing showed reel quantities only.'
 if i==31:note+=' Australian $ interpreted as AUD. Verify pricing.'
 if i==10:note+=' German catalogue price, check minimum.'
 if i==37:note+=' Confirm availability before payment.'
 if i==68:note+=' Leave R21 and R22 open for initial tests.'
 buy.append([m,q])
 out.append([m,q,desc,a,f,c,p,t,rates[c],p/rates[c],round(q*p/rates[c],2),status,stock,note,url,age,orig])
assert len(set(x[0] for x in buy))==70
for i,b in enumerate(['A18.1','F6.4']):
 assert collections.Counter(x for r in out for x in (r[i+3] or '').split())==collections.Counter(r[0] for r in read('../'+b+'/fit.csv'))
head=['Proposed MPN','Buy','Item','AFE refs','MCA refs','Currency','Unit local','Tier','Units per EUR','Unit EUR','Line EUR net','Review','Indexed stock','Note','Mouser listing','Index age at lookup','Initial Mouser MPN']
for name,rows in [('Priced-import.csv',[['Manufacturer Part Number','Quantity']]+buy),('Prices.csv',[head]+out)]:
 with open(name,'w',encoding='utf-8-sig') as file:csv.writer(file).writerows(rows)
w=xlsxwriter.Workbook('Priced-BOM.xlsx')
s,t=w.add_worksheet('Budget'),w.add_worksheet('Prices')
h=w.add_format(dict(bg_color='#153F52',font_color='white',bold=True,valign='vcenter'))
cash=w.add_format({'num_format':'"€"0.00','bold':True,'bg_color':'#E3F3EB'})
edit=w.add_format({'num_format':'0.0000','bg_color':'#DBEAF8'})
num=w.add_format({'num_format':'0.0000'})
flag=w.add_format({'bg_color':'#FFE3B5'})
txt=w.add_format({'text_wrap':True,'valign':'vcenter'})
for sh in (s,t):sh.hide_gridlines(2);sh.set_landscape();sh.fit_to_pages(1,0)
s.set_column('A:A',32);s.set_column('B:B',15);s.set_column('C:C',92)
s.write_row(0,0,['29 Dec 2026 • Portugal','Estimate','A18.1 Direct + F6.4 Full Active + one SLCD-61N5'],h)
net=round(sum(r[10] for r in out),2);gross=round((net+36)*1.23,2)
for i,(label,v,n,f) in enumerate([
('Parts before VAT',net,'70 priced lines. Prices tab lists source, quantity tier and stock snapshot.','SUM(Prices!K2:K71)'),
('VAT fraction',.23,'Mainland Portugal assumption.',None),
('Boards and delivery net',36,'Five bare boards per design. Separate fabricator estimate.',None),
('Extra delivery gross',0,'Most eligible Mouser orders above €75 ship free. Replace with actual gross charge.',None),
('Parts including VAT',round(net*1.23,2),'Excludes fabrication and freight.','ROUND(B2*(1+B3),2)'),
('Total including VAT',gross,'Excludes the unpriced materials below.','ROUND((B2+B4)*(1+B3)+B5,2)'),
('Budget',200,'Blue fields are editable.',''),
('Remaining',round(200-gross,2),'Allow for local price changes and physical integration.','B8-B7'),
('Euro listings net',round(sum(r[10] for r in out if r[5]=='EUR'),2),'Regional euro prices, not a Portuguese checkout quote.','SUMIF(Prices!F2:F71,"EUR",Prices!K2:K71)'),
('Converted listings net',round(sum(r[10] for r in out if r[5]!='EUR'),2),'Currency conversion does not account for regional pricing differences.','B2-B10')],2):
 s.write(i-1,0,label);s.write(i-1,2,n)
 if f:s.write_formula(i-1,1,'='+f,cash,v)
 else:s.write(i-1,1,v,edit)
s.write_row(12,0,['ECB • 28 Dec 2026','Per EUR','Planning rates for regional listings'],h)
for i,(c,r) in enumerate(rates.items(),13):s.write(i,0,c);s.write(i,1,r,num if c=='EUR' else edit)
for i,l in enumerate(['Review before ordering','Use Priced-import.csv alone. Select cut tape. AFE R13 is now proposed as Yageo RC1206FR-078K66L.','Keep the two optional leakage resistors off the initial AFE. Review all substitutions and minimum quantities.','Verify TI TL431BCLP, onsemi 1N4148, Keystone 5000 and Amphenol RF 112404 for ambiguous part numbers.','Unpriced items include sensor fixture, dark enclosure, mounting kit, signal leads, cable ends, tools and power supplies.','Regional listings are historical snapshots. Updating a quantity requires checking its price break again.'],22):
 s.merge_range(i,0,i,2,l,h if i==22 else txt);s.set_row(i,28)
for i,(l,url) in enumerate([('ECB reference rates','https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html'),('Mouser Portugal','https://pt.mouser.com/en/cs/localsites/'),('Mouser BOM import','https://eu.mouser.com/en/help/tools/how-to-create-a-new-bom')],29):s.write_url(i,0,url,string=l)
t.write_row(0,0,head,h)
for i,v in enumerate([26,8,30,26,30,11,14,9,16,13,16,16,16,53,18,20,27]):t.set_column(i,i,v)
for i,r in enumerate(out,2):
 j=i-1;t.set_row(j,57);t.write_row(j,0,r[:8],txt);t.write(j,1,r[1],edit);t.write(j,6,r[6],edit)
 t.write_formula(j,8,f'=VLOOKUP(F{i},Budget!$A$14:$B$20,2,FALSE)',num,r[8])
 t.write_formula(j,9,f'=G{i}/I{i}',num,r[9]);t.write_formula(j,10,f'=ROUND(B{i}*J{i},2)',cash,r[10])
 t.write(j,11,r[11],flag if r[11]!='Indexed' else txt);t.write(j,12,r[12]);t.write(j,13,r[13],txt)
 t.write_url(j,14,r[14],string='Price source');t.write_row(j,15,r[15:])
t.freeze_panes(1,2);t.autofilter(0,0,70,16)
w.close()
print(net,gross,collections.Counter(r[5] for r in out),sum(r[1] for r in out))
print([(r[0],r[10]) for r in sorted(out,key=lambda r:-r[10])[:10]])
with zipfile.ZipFile('Priced-Mouser.zip','w',zipfile.ZIP_DEFLATED) as z:
 for name in ['Priced-import.csv','Prices.csv','Priced-BOM.xlsx']:z.write(name)
