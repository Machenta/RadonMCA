#include "pulse.h"
#include <assert.h>
#include <stdio.h>
static Detector d;
static void silent(int value,int n) {
    for(int i=0;i<n;++i) assert(!sample(&d,value));
}
static int pulse(int base,int amplitude) {
    silent(base+amplitude/2,1);
    silent(base+amplitude,3);
    silent(base+amplitude/2,1);
    silent(base,3);
    return sample(&d,base);
}
int main(void) {
    reset_detector(&d);
    silent(4095,512);
    silent(2112,256);
    for(int i=0;i<1000;i++) silent(2112+(i%13)-6,1);
    assert(pulse(2112,512)==256);
    assert(!pulse(2112,1980));
    silent(2200,300);
    silent(2112,10);
    assert(pulse(2112,1024)==512);
    reset_detector(&d);
    silent(2048,256);
    for(int amplitude=32;amplitude<2032;amplitude++)
        assert(pulse(2048,amplitude)==amplitude/2);
    silent(2200,2); silent(2048,2);
    assert(pulse(2048,400)==200);
    assert(gain_code(8)==4 && gain_code(16)==6 && gain_code(32)==7);
    puts("PASS: baseline, noise, clipping, timeout, 2000 heights, merged peaks and gain codes");
}
