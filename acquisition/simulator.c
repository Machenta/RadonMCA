// Synthesizes ADC samples and runs them through the same core as the firmware.
// The spectrum imitates radon progeny collected on the sensor. Rates, widths and
// tails are plausible rather than measured, and far more active than most samples.
#define _DEFAULT_SOURCE
#include "acquisition.h"
#include <fcntl.h>
#include <math.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>

enum { RATE = 1000000 / SAMPLE_US };
static double cumulative[CHANNELS];

// Alphas lose a varying amount of energy on the way to the sensor, so each peak is
// a Gaussian smeared towards lower channels: mostly slightly, sometimes a lot.
static double alpha(double x, double center) {
    const double sigma = 8, tails[] = {5, 45}, shares[] = {.85, .15};
    double sum = 0;
    for (int i = 0; i < 2; i++)
        for (int loss = 0; loss < 8 * tails[i]; loss++) {
            double z = (x + loss - center) / sigma;
            sum += shares[i] / tails[i] * exp(-loss / tails[i] - 0.5 * z * z);
        }
    return sum / (sigma * sqrt(2 * M_PI));
}

static int draw_channel(void) {
    double x = drand48() * cumulative[CHANNELS - 1];
    int i = 1;
    while (i < CHANNELS - 1 && cumulative[i] <= x) i++;
    return i;
}

static uint64_t next_event(double rate) {
    return 1 + (uint64_t)(-log(1 - drand48()) / rate * RATE);
}

int main(int argc, char **argv) {
    double speed = 1, strength = 1;
    long seconds = 0, seed = time(NULL);
    for (int i = 1; i < argc; i += 2) {
        if (i + 1 < argc && !strcmp(argv[i], "--speed")) speed = atof(argv[i + 1]);
        else if (i + 1 < argc && !strcmp(argv[i], "--strength")) strength = atof(argv[i + 1]);
        else if (i + 1 < argc && !strcmp(argv[i], "--seconds")) seconds = atol(argv[i + 1]);
        else if (i + 1 < argc && !strcmp(argv[i], "--seed")) seed = atol(argv[i + 1]);
        else speed = 0;
    }
    if (!(speed > 0) || !(strength >= 0) || seconds < 0) {
        fprintf(stderr, "Usage: simulator [--speed N] [--strength N] [--seconds N] [--seed N]\n"
                        "--strength multiplies the radon signal, so 0.05 is like a blank sample.\n"
                        "--seconds runs that much simulated time without waiting, then exits.\n");
        return 2;
    }
    srand48(seed);
    // About 12 keV per channel: Po-210 at 5.30, Po-218 at 6.00 and Po-214 at 7.69 MeV.
    for (int i = 1; i < CHANNELS; i++)
        cumulative[i] = cumulative[i - 1] + 0.11 + 5 * exp(-i / 56.)
            + strength * (60 * alpha(i, 432) + 590 * alpha(i, 490) + 790 * alpha(i, 631));
    const double rate = cumulative[CHANNELS - 1] / 22; // about 82 per second at full strength

    static const double shape[] = {.25, .7, 1, .75, .35, .1};
    static Acquisition a;
    static char line[LINE_SIZE];
    double wave[8] = {0};
    acquisition_start(&a, 0, 1, (Preset){ENDLESS, 0});
    CommandReader reader = {0};
    uint32_t boot = (uint32_t)mrand48(), seq = 0;
    uint64_t clock = 0, event = next_event(rate);
    if (!seconds) fcntl(STDIN_FILENO, F_SETFL, fcntl(STDIN_FILENO, F_GETFL) | O_NONBLOCK);
    while (!seconds || seq < (uint32_t)seconds) {
        for (int i = 0; i < RATE; i++, clock++) {
            if (!--event) {
                double height = 2 * draw_channel() * a.gain;
                for (int j = 0; j < 6; j++) wave[(clock + j) & 7] += shape[j] * height;
                event = next_event(rate);
            }
            int code = 2112 + (int)lround(wave[clock & 7]) + (int)(drand48() * 7) - 3;
            wave[clock & 7] = 0;
            acquisition_feed(&a, (uint16_t)(code > 4095 ? 4095 : code));
            if (clock % 128 == 0) acquisition_check(&a, clock * SAMPLE_US);
        }
        uint64_t now = clock * SAMPLE_US;
        fwrite(line, 1, snapshot(&a, now, boot, seq++, line), stdout);
        fflush(stdout);
        if (seconds) continue;
        usleep((useconds_t)(1e6 / speed));
        char ch;
        while (read(STDIN_FILENO, &ch, 1) == 1) {
            Command c = command_read(&reader, ch);
            if (c.type == STOP) acquisition_stop(&a, now);
            if (c.type == START) acquisition_start(&a, now, c.gain, c.preset);
        }
    }
}
