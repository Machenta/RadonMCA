#include "../chamber-a3/pico/pulse.h"
void replay(const uint16_t *x, uint16_t *out, int n, int batch) {
    for(int j=0;j<batch;j++){
        Detector d;
        reset_detector(&d);
        for(int i=0;i<n;i++) *out++=sample(&d,*x++);
    }
}
