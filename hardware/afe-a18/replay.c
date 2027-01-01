#include <stdint.h>
#include "../chamber-a3/pico/pulse.h"
int replay(const uint16_t *samples, int size) {
    Detector d;
    reset_detector(&d);
    int event=0;
    for (int i=0;i<size;i++) {
        int value=sample(&d,samples[i]);
        if(value) {
            if (event) return -1;
            event=value;
        }
    }
    return event;
}
