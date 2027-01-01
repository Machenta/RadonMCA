import csv
rows=[]
def add(ref,val,nets,x,y,foot='',note=''):
 rows.append((ref,val,foot or {'C':'Capacitor_SMD:C_1206_3216Metric_Pad1.33x1.80mm_HandSolder','R':'Resistor_SMD:R_1206_3216Metric_Pad1.30x1.75mm_HandSolder','U':'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm','J':'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical','T':'TestPoint:TestPoint_Loop_D2.50mm_Drill1.0mm'}[ref[0]],' '.join(f'{i}={n}' for i,n in enumerate(nets.split(),1)),note,x,y))
to='Package_TO_SOT_THT:TO-92_Inline_Wide'
add('J1','15 V','VIN 0',90,61,'Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical')
add('U1','LM78L05ACZ','VDD 0 VIN',75,65,to,'TI LM78L05ACZ/NOPB. Flat face left to right OUT GND IN')
add('U2','TL431BCLP','ON 0 SET',24,64,'Local:TL431_LP_Wide',"KiCad pads follow flat face left to right REF A K. TI LP top view, flat towards lower edge")
add('U3','OPA2316ID','CSA SUM DIV 0 DIV MID MID VDD',40,32)
add('U4','OPA2316ID','SHAPE INV MID 0 FILT NEG OUT VDD',69,32)
add('J6','B2B-PH-K','ANODE BIAS',20,30,'Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical','Rear JST PH connector. Pin 1 A, pin 2 K. No ground or HV')
add('J2','EXT BIAS','EXT 0',6,63)

add('J4','TO MCA','PULSE 0',94,28)
for r,x,y,n in [('1',37,65,'VIN ON'),('2',24,57,'ON SET'),('3',17,63,'SET 0'),('4',20,49,'RAW BF'),('5',20,43,'BF BIAS'),('6',50,41,'VDD DIV'),('7',44,45,'DIV 0'),('8',32,26,'SUM CSA'),('9',10,21,'TEST CAL'),('10',16,23.5,'CAL 0'),('11',50,23,'CSA PZ'),('12',60,31,'HP INV'),('13',63,23,'INV SHAPE'),('14',70,21,'SHAPE FILT'),('15',80,38,'NEG MID'),('16',81.5,32,'NEG OUT'),('17',86,28,'OUT OP'),('18',90,35,'PULSE 0')]:
 val=['680','10k','2.49k','47k','47k','10k','10k','18meg','100','100','12.7k','1k','8.66k','330','1k','2.2k','330','100k'][int(r)-1]
 add('R'+r,val,n,x,y,note='0.1%' if r in ['2','3','6','7'] else '1%')
for r,x,y,n in [('1',84,61,'VIN 0'),('2',70,64,'VDD 0'),('3',69,59,'VDD 0'),('4',28,49,'BF 0'),('5',27,42,'BIAS 0'),('6',49,37,'DIV 0'),('7',46.4,30,'VDD 0'),('8',75.4,30,'VDD 0'),('9',32,31,'SUM CSA'),('10',26,27,'CAL SUM'),('11',19,26,'CAL 0'),('12',53,28,'CSA HP'),('13',58,23,'PZ HP'),('14',64,27,'INV SHAPE'),('15',72,38,'FILT 0'),('16',76,33.5,'NEG OUT')]:
 val=['470n','100n','4.7u','1u','100n','10u','100n','100n','3.3p','1p','1n','4.7n','1u','560p','15n','680p'][int(r)-1]
 add('C'+r,val,n,x,y,note='C0G 50 V, 0.1 pF tolerance, measure installed value' if r in ['9','10'] else 'C0G 50 V' if 9<=int(r)<=12 or int(r)>=14 else 'X7R 25 V minimum, low ESR')
add('R19','1k','EXT LIMIT',10,59,note='External bias current limit, 1%')
add('R20','1k','CSA SCAN',39,23,note='TP6 probe isolation, 1%')
add('J5','SELECT','ON RAW LIMIT',12,50,'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical','One removable 2.54 mm shunt. Open for first test. 1-2 INT or 2-3 EXT')
add('R24','1.5k','ANODE SUM',26,30,note='1% fitted. Disconnect sensor at J6')
add('JP4','0','OP PULSE',90,23,'Resistor_SMD:R_1206_3216Metric_Pad1.30x1.75mm_HandSolder','DNP by default. 0 ohm link')
add('J7','CAL BNC','TEST 0',8.5,34,'Connector_Coaxial:BNC_TEConnectivity_1478204_Vertical','Vertical through-hole BNC. Centre TEST, shell ground. Sole calibration input')
for i,(x,y,n) in enumerate([(85,57,'VIN'),(65,64,'VDD'),(34,58,'ON'),(14,44,'BIAS'),(44,37,'GUARD'),(39,16,'SCAN'),(68,14,'SHAPE'),(85,22,'OUT'),(5,22,'0'),(93,41,'0')],1):
 add('TP'+str(i),n,n,x,y)
add('R23','1k','MID GUARD',39.5,37,note='Guard isolation only, 1%')
options={
 'R21':('2.2meg','SUM CSA',32,36,'Leakage pair A with R22'),
 'R22':('1.54k','CSA PZ',50,18,'Leakage pair A with R21'),
 'C17':('3.3p','SUM CSA',32,21,'Range pair B with C18'),
 'C18':('4.7n','CSA HP',53,33,'Range pair B with C17'),
 'C19':('560p','INV SHAPE',61,16,'Slow group C with C20 and C21'),
 'C20':('15n','FILT 0',78,15,'Slow group C with C19 and C21'),
 'C21':('680p','NEG OUT',79,46,'Slow group C with C19 and C20')}
for r,(value,nets,x,y,note) in options.items():
 add(r,value,nets,x,y,note='DNP. '+note+('. 1%' if r.startswith('R') else '. C0G 50 V'))
ac_parts={'J8','C22','R25','R26','R27','D1','D2'}
add('J8','LV CHARGE','0 PORT 0',26,11,'Connector_JST:JST_PH_B3B-PH-K_1x03_P2.00mm_Vertical','DNP. AC input only, pins 1 and 3 ground. No HV')
add('C22','10n','AUXQ BLOCK',20,20,note='DNP. AC input only. C0G 50 V. Not safety isolation')
add('R25','1.5k','BLOCK SUM',26,21,note='DNP. AC input only. Omit R24. 1%')
add('R26','10meg','AUXQ 0',19.5,17,note='DNP. AC input only. 1%')
add('R27','1k','PORT AUXQ',27,16,note='DNP. AC input series resistor')
for ref,nets,y in [('D1','AUXQ 0',10),('D2','0 AUXQ',13.5)]:
 add(ref,'1N4148',nets,12,y,'Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal','DNP. AC pair. Band at pad 1. Screen leakage and capacitance.')
pos={r[0]:r[-2:] for r in rows}
with open('bom.csv','w') as f:csv.writer(f).writerows([['Ref','Value','KiCad footprint','Physical pins','Notes']]+[r[:5] for r in rows])
