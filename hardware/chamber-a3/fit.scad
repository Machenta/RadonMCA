// Passive A3 mechanical gauges only. No conductor or insulation rating.
// Recheck the lid, gasket and post dimensions on the actual casting.
part="assembly";
$fn=144;
module tube(outer,inner,h,floor=0){
 difference(){
  cylinder(d=outer,h=h);
  translate([0,0,floor>0?floor:-1])cylinder(d=inner,h=h+2);
 }
}
module cup(){tube(90,70,83.5,10);}
module tray(){tube(68,64,8,2);}
module collar(){tube(90,36,16.5);} // 1 mm shim allowance
if(part=="cup")cup();
if(part=="tray")tray();
if(part=="collar")collar();
if(part=="assembly"){
 color("teal") cup();
 translate([0,0,10])color("ivory")tray();
 translate([0,0,83.5])color("steelblue")collar();
 %translate([0,0,100.1])cylinder(d=90,h=1);
 %translate([-12,-12,95.65])cube([24,24,1.6]);
}

// Right end wall relative to the inside floor. Preview geometry only.
// Leave the blank wall intact until a component drawing is available.
port_diameter=0;
module end_wall_preview(){
 difference(){
  translate([83,-58,0]) cube([2.5,116,99]);
  if(port_diameter>0)
   translate([82,0,49]) rotate([0,90,0]) cylinder(d=port_diameter,h=5);
 }
}
if(part=="assembly"){
 %end_wall_preview();
 // Keep this envelope clear of permanent brackets and cable clamps.
 %color("orange") translate([47,-20,29]) cube([36,40,40]);
}
