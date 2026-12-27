#pragma once
#include <stdint.h>

// Positive pulses, 12-bit samples, nominal midscale. A zero return means no event.
typedef struct {
    int settling, baseline_q8, peak, width, quiet, reject;
} Detector;

static inline void reset_detector(Detector *d) {
    *d = (Detector){.settling = 256};
}

static inline int sample(Detector *d, uint16_t code) {
    // Average 256 quiet samples after settling. Reject disconnected/railed input.
    if (d->settling) {
        d->baseline_q8 += code;
        if (--d->settling == 0 &&
            (d->baseline_q8 < 1800*256 || d->baseline_q8 > 2300*256))
            reset_detector(d);
        return 0;
    }
    int delta = code - (d->baseline_q8 >> 8);
    if (!d->width) {
        if (delta < 32) {
            // Pulses only go up, so staying far below means that a pulse raised the
            // average while settling. Creep back slowly, so undershoot hardly counts.
            if (delta < 12) d->baseline_q8 += delta > -12 ? delta : -1;
            return 0;
        }
    }
    if (delta > d->peak) d->peak = delta;
    if (d->width < 256) d->width++;
    if (d->width == 256 || code >= 4080) d->reject = 1;
    d->quiet = delta < 12 ? d->quiet + 1 : 0;
    if (d->quiet < 4) return 0;
    int channel = d->reject ? 0 : d->peak / 2;
    d->peak = d->width = d->quiet = d->reject = 0;
    return channel <= 1023 ? channel : 0;
}

static inline int gain_code(int gain) {
    switch (gain) {
        case 1:return 0; case 2:return 1; case 4:return 2; case 8:return 4;
        case 16:return 6; case 32:return 7; default:return -1;
    }
}
