$fn=80;
difference(){
 translate([-12,-12,-1.6])cube([24,24,1.6]);
 for(x=[-9,9],y=[-9,9])translate([x,y,-2])cylinder(d=2.3,h=3);
 for(x=[-1,1])translate([x,-8.5,-2])cylinder(d=.75,h=3);
 translate([0,0,-2])linear_extrude(3)offset(r=1)square(5,center=true);
}
