"""Satkit Portugal shelf prices, EUR incl VAT at selected tiers."""
kit='https://satkit.pt/pack-de-resistencias-smd1206-680-unidades-em-34-valores-de'
items=[
 ('Base','680 resistors, 34 values, 1206 1%',1,5.54,'Bench inventory. Keep specified board resistors.',kit),
 ('Base','5 × 7 cm single-sided perfboard',2,.58,'2.54 mm grid for ADC1 monitor and dummy fixture. Replaces adapter allowance.','https://satkit.pt/placa-de-baquelite-para-prototipos-5x7cm-verde-para'),
 ('Base','Black heat-shrink, 3 mm, by metre',2,.29,'Harness insulation. Deducted from combined shield allowance.','https://satkit.pt/tubo-termorretratil-preto-3mm-por-metro-para-eletronica-e'),
 ('Optional','ESD-14 fine tweezers',1,2.21,'For 1206 and 1210 parts. Skip if owned.','https://satkit.pt/pincas-antiestaticas-esd-14-para-trabalhos-precisos-em'),
 ('Optional','GOOT CP-2515 solder wick',1,2.64,'2.5 mm × 1.5 m for rework.','https://satkit.pt/soldadura-e-reballing/malla-dessoldadora-goot-wick-cp-2515-de-2-5-mm-x-1-5-metros'),
 ('Optional','Kapton tape, 10 mm',1,4.31,'Temporary masking and cable positioning.','https://satkit.pt/index.php?product_id=5012&route=product%2Fproduct'),
 ('Optional','Modular SMD storage box',4,.74,'One per capacitor value. Keep strips labelled.','https://satkit.pt/caixa-modular-para-componentes-smd-com-tampa-75mm-x-31-5mm'),
 ('Optional','Pro’sKit SN-390 PCB holder',1,14.76,'Limited stock. Skip if you have a vise.','https://satkit.pt/suporte-para-pcb-pro-skit-sn-390-para-soldadura-e-montagem')]
table=[['Basket','Product','Qty','Unit incl VAT','Line incl VAT','Purpose','Satkit Portugal']]+[[g,p,q,v,round(q*v,2),n,u] for g,p,q,v,n,u in items]
def apply(rows):
 for r in rows:
  if r[1]=='Small adapter board':
   r[1:4]=['5 × 7 cm prototype board','2','Satkit • 2.54 mm single-sided perfboard']
   r[7:]=['0.47','0.94','Check Satkit','Monitor and dummy fixture. €1.16 gross for two.',items[1][-1]]
  if r[1].startswith('Tinned braid,'):
   r[1]='Tinned braid and grounded rear shield'
   r[7:9]=['5.53','5.53']
 rows.append(['Bench','Black heat-shrink 3 mm','2','Satkit • metres','','','','0.235','0.47','Check Satkit','Two metres at €0.29 per metre gross.',items[2][-1]])
def sheet(w,h,eur):
 t=w.add_worksheet('Satkit');t.freeze_panes(1,2)
 for j,width in enumerate([16,43,9,16,16,82,35]):t.set_column(j,j,width)
 t.write_row(0,0,table[0],h)
 for i,r in enumerate(table[1:],1):
  t.write_row(i,0,r[:6]);t.write(i,3,r[3],eur)
  t.write_formula(i,4,f'=ROUND(C{i+1}*D{i+1},2)',eur,r[4])
  t.write_url(i,6,r[6],string='View product')
 t.write('B11','Shipping incl VAT • enter checkout price');t.write('E11',0,eur)
 t.write('B12','Base Satkit with shipping');t.write_formula('E12','=SUM(E2:E4)+E11',eur,7.28)
 t.write('B13','Satkit with all extras and shipping');t.write_formula('E13','=SUM(E2:E9)+E11',eur,34.16)
 t.write('B14','Project incl all extras and shipping');t.write_formula('E14','=Budget!C10+SUM(E5:E9)',eur,290.97)
 t.write_url('F11','https://satkit.pt/envios-y-devoluciones',string='Delivery terms • enter freight above zero if applicable')
