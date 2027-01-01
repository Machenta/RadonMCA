#pragma once
// Portable acquisition core: no board, OS or allocation dependencies.
#include "../hardware/chamber-a3/pico/pulse.h"
#include <inttypes.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>

enum { CHANNELS = 1024, SAMPLE_US = 2, LINE_SIZE = 12288 };

// A run can end by itself: after live or real seconds, or a number of counts.
typedef enum { ENDLESS, LIVE, REAL, COUNTS } PresetType;
typedef struct { PresetType type; uint32_t value; } Preset;
static const char *const preset_names[] = {"none", "live", "real", "counts"};

typedef struct {
    Detector detector;
    uint32_t bins[CHANNELS];
    uint64_t live;          // samples on which a new pulse could have triggered
    uint64_t started, stopped; // device clock, us
    uint32_t run, accepted, rejected, restarts;
    Preset preset;
    int gain;
    bool running, complete; // complete: the preset ended the run
} Acquisition;

static inline void acquisition_start(Acquisition *a, uint64_t now, int gain, Preset preset) {
    uint32_t run = a->run + 1;
    memset(a, 0, sizeof *a);
    a->run = run;
    a->gain = gain;
    a->preset = preset;
    a->started = now;
    a->running = true;
    reset_detector(&a->detector);
}

static inline void acquisition_stop(Acquisition *a, uint64_t now) {
    if (a->running) a->stopped = now;
    a->running = false;
}

static inline void acquisition_feed(Acquisition *a, uint16_t code) {
    if (!a->running) return;
    Detector *d = &a->detector;
    bool ready = !d->settling && !d->width;
    bool pulse = d->width != 0;
    int channel = sample(d, code);
    a->live += ready;
    if (channel) {
        a->bins[channel]++;
        a->accepted++;
    } else if (pulse && !d->width) {
        a->rejected++;
    }
}

// Call between small blocks of samples. Ends the run once its preset is reached.
static inline void acquisition_check(Acquisition *a, uint64_t now) {
    if (!a->running || a->preset.type == ENDLESS) return;
    uint64_t target = a->preset.value;
    uint64_t reached = a->accepted;
    if (a->preset.type != COUNTS) {
        target *= 1000000;
        reached = a->preset.type == LIVE ? a->live * SAMPLE_US : now - a->started;
    }
    if (reached < target) return;
    acquisition_stop(a, now);
    a->complete = true;
}

static inline uint32_t crc32(const char *s, size_t n) {
    uint32_t crc = ~0u;
    while (n--) {
        crc ^= (uint8_t)*s++;
        for (int i = 0; i < 8; i++) crc = crc >> 1 ^ (crc & 1 ? 0xEDB88320u : 0);
    }
    return ~crc;
}

// Writes "RMCA1 <crc32> <json>\n". LINE_SIZE fits the largest possible counts.
static inline size_t snapshot(const Acquisition *a, uint64_t now, uint32_t boot,
                              uint32_t seq, char line[LINE_SIZE]) {
    enum { HEAD = 15 };
    size_t n = HEAD;
    n += (size_t)snprintf(line + n, LINE_SIZE - n,
        "{\"type\":\"snapshot\",\"boot\":%" PRIu32 ",\"seq\":%" PRIu32 ",\"run\":%" PRIu32
        ",\"running\":%s,\"complete\":%s,\"preset\":\"%s\",\"target\":%" PRIu32 ",\"gain\":%d,\"elapsed_us\":%llu,\"live_us\":%llu"
        ",\"accepted\":%" PRIu32 ",\"rejected\":%" PRIu32 ",\"restarts\":%" PRIu32 ",\"bins\":[",
        boot, seq, a->run, a->running ? "true" : "false", a->complete ? "true" : "false",
        preset_names[a->preset.type], a->preset.value, a->gain,
        (unsigned long long)((a->running ? now : a->stopped) - a->started),
        (unsigned long long)(a->live * SAMPLE_US),
        a->accepted, a->rejected, a->restarts);
    for (int i = 0; i < CHANNELS; i++)
        n += (size_t)snprintf(line + n, LINE_SIZE - n, i ? ",%" PRIu32 : "%" PRIu32, a->bins[i]);
    n += (size_t)snprintf(line + n, LINE_SIZE - n, "]}");
    char head[HEAD + 1];
    snprintf(head, sizeof head, "RMCA1 %08" PRIx32 " ", crc32(line + HEAD, n - HEAD));
    memcpy(line, head, HEAD);
    line[n++] = '\n';
    line[n] = 0;
    return n;
}

// Commands: "start GAIN", "start GAIN live|real|counts N" and "stop".
// Unknown lines are ignored.
typedef enum { NONE, START, STOP } CommandType;
typedef struct { CommandType type; int gain; Preset preset; } Command;
typedef struct { char text[40]; unsigned length; } CommandReader;

// Reads digits up to a space or the end. Returns 0 for anything but 1 to 4294967295.
static inline uint32_t command_number(const char **s) {
    uint64_t n = 0;
    for (; **s >= '0' && **s <= '9'; ++*s)
        if ((n = n * 10 + (uint64_t)(**s - '0')) > UINT32_MAX) return 0;
    return **s && **s != ' ' ? 0 : (uint32_t)n;
}

static inline Command command_parse(const char *s) {
    Command none = {0}, c = {.type = START};
    if (!strcmp(s, "stop")) return (Command){.type = STOP};
    if (strncmp(s, "start ", 6)) return none;
    s += 6;
    uint32_t gain = command_number(&s);
    if (!gain || gain > 128 || (gain & (gain - 1))) return none;
    c.gain = (int)gain;
    if (!*s) return c;
    s++;
    for (int type = LIVE; type <= COUNTS; type++) {
        size_t n = strlen(preset_names[type]);
        if (strncmp(s, preset_names[type], n) || s[n] != ' ') continue;
        s += n + 1;
        c.preset = (Preset){(PresetType)type, command_number(&s)};
        return c.preset.value && !*s ? c : none;
    }
    return none;
}

static inline Command command_read(CommandReader *r, int ch) {
    Command c = {0};
    if (ch != '\r' && ch != '\n') {
        if (r->length < sizeof r->text) r->text[r->length++] = (char)ch;
        return c;
    }
    if (r->length < sizeof r->text) {
        r->text[r->length] = 0;
        c = command_parse(r->text);
    }
    r->length = 0;
    return c;
}
