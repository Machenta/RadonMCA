from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
c=Canvas('rear-gauge.pdf',pagesize=A4)
c.setFont('Helvetica-Bold',16);c.drawString(50,780,'C3.1    Rear lead forming template')
c.setFont('Helvetica',11)
for i,t in enumerate(['Side view through the cathode joint. Print at actual size. Verify the 50 mm line.', 'Preform on a dummy, with no tension on the joint. Both bends must clear the rim.', 'Blue marks the wire centre. Grey marks the PCB. Dimensions in millimetres.']):
 c.drawString(50,750-i*16,t)
c.line(50,682,50+50*mm,682)
for y,scale in [(550,1),(320,14)]:
 c.drawString(50,y+58,f'{scale}x    /    die centre to X2')
 c.saveState();c.translate(110,y);c.scale(mm*scale,mm*scale)
 c.setFillGray(.83);c.rect(3.5,-1.6,6,1.6,fill=1,stroke=0)
 c.setFillGray(.4);c.rect(-1,.115,6.12,.4,fill=1,stroke=0)
 c.setStrokeColorRGB(.02,.35,.72);c.setLineWidth(.08)
 p=c.beginPath();p.moveTo(-.6,.05);p.lineTo(.7,.05);p.curveTo(1.5,.05,1.75,-1.88,2.6,-1.99);p.curveTo(3.6,-2.25,4.2,-1.73,5.6,-1.73);p.lineTo(8.6,-1.73);c.drawPath(p);c.restoreState()
for i,t in enumerate(['Nominal wire centre relative to board top and die centre', 'Exit at x 3.50, z -2.05. First stake at x 4.25, z -1.89.','Second stake at x 5.60, z -1.73. Rear land centre x 8.50.', 'Curve is illustrative. Verify on three coupons.']):
 c.drawString(50,194-18*i,t)
c.save()
