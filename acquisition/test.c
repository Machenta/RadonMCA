#undef NDEBUG
#include "acquisition.h"
#include <assert.h>

static Acquisition a;
static char line[LINE_SIZE];

static void feed(int code, int n) { while (n--) acquisition_feed(&a, (uint16_t)code); }
static void pulse(int height) {
    feed(2112 + height / 2, 1);
    feed(2112 + height, 3);
    feed(2112, 4);
}
static Command command(const char *text) {
    static CommandReader r;
    Command c = {0};
    while (*text) c = command_read(&r, *text++);
    return c;
}

int main(void) {
    acquisition_start(&a, 1000, 2, (Preset){ENDLESS, 0});
    feed(2112, 256);
    assert(a.live == 0);                       // settling is dead time
    feed(2112, 100);
    assert(a.live == 100);
    pulse(512);
    assert(a.bins[256] == 1 && a.accepted == 1);
    assert(a.live == 101);                     // only the triggering sample is live
    pulse(1980);                               // near rail
    assert(a.accepted == 1 && a.rejected == 1);

    acquisition_stop(&a, 5000);
    acquisition_stop(&a, 6000);
    pulse(512);
    assert(a.accepted == 1);
    size_t n = snapshot(&a, 9000, 7, 3, line);
    assert(n == strlen(line) && line[n - 1] == '\n');
    assert(strstr(line, "\"boot\":7,\"seq\":3,\"run\":1,\"running\":false,\"complete\":false,"
                        "\"preset\":\"none\",\"target\":0,\"gain\":2,"
                        "\"elapsed_us\":4000,\"live_us\":204,\"accepted\":1,\"rejected\":1"));
    unsigned long crc;
    assert(sscanf(line, "RMCA1 %8lx ", &crc) == 1);
    assert(crc == crc32(line + 15, n - 16));
    assert(crc32("123456789", 9) == 0xCBF43926);

    acquisition_start(&a, 9000, 4, (Preset){COUNTS, 2});
    assert(a.run == 2 && a.gain == 4 && !a.accepted && !a.bins[256]);
    feed(2112, 256);
    pulse(512);
    acquisition_check(&a, 10000);
    assert(a.running);
    pulse(512);
    acquisition_check(&a, 11000);
    acquisition_check(&a, 12000);
    assert(!a.running && a.complete && a.stopped == 11000);

    acquisition_start(&a, 0, 1, (Preset){ENDLESS, 0});
    feed(2112, 100);
    feed(4000, 8);                             // a pulse while settling raises the baseline by 59
    feed(2112, 148 + 20000);
    pulse(1000);
    assert(a.accepted == 1 && a.bins[500] == 1);

    acquisition_start(&a, 500, 1, (Preset){REAL, 1});
    acquisition_check(&a, 1000499);
    assert(a.running && !a.complete);
    acquisition_check(&a, 1000500);
    assert(a.complete);

    acquisition_start(&a, 0, 1, (Preset){LIVE, 1});
    feed(2112, 256 + 499999);
    acquisition_check(&a, 9000000);
    assert(a.running);
    feed(2112, 1);
    acquisition_check(&a, 9000000);
    assert(a.complete);

    // Bench fixtures at 500 kS/s. Three scope levels and the Mega divider.
    const int steps[] = {372, 745, 1117, 1008};
    for (int j = 0; j < 4; ++j) {
        const int base = j == 3 ? 2017 : 2048;
        acquisition_start(&a, 0, 1, (Preset){ENDLESS, 0});
        feed(base, 500);
        for (int i = 0; i < 10000; ++i) {
            feed(base + steps[j], 5);
            feed(base, 495);
        }
        assert(a.accepted == 10000 && !a.rejected);
        assert(a.bins[steps[j] / 2] == 10000);
    }

    memset(&a, 0xff, sizeof a);                // largest counts still fit
    a.running = a.complete = false;
    a.preset = (Preset){COUNTS, UINT32_MAX};
    n = snapshot(&a, 0, UINT32_MAX, UINT32_MAX, line);
    assert(n < LINE_SIZE && !strcmp(line + n - 3, "]}\n"));

    assert(command("stop\r\n").type == NONE);  // command returned on \\r, \\n is empty
    assert(command("stop\n").type == STOP);
    Command c = command("start 128\n");
    assert(c.type == START && c.gain == 128 && c.preset.type == ENDLESS);
    c = command("start 2 live 3600\n");
    assert(c.type == START && c.gain == 2 && c.preset.type == LIVE && c.preset.value == 3600);
    assert(command("start 1 real 60\n").preset.type == REAL);
    assert(command("start 1 counts 4294967295\n").preset.value == UINT32_MAX);
    const char *bad[] = {"start\n", "start \n", "start 3\n", "start 256\n", "start 1 \n", "start 1 live\n",
        "start 1 live 0\n", "start 1 live 5x\n", "start 1 live 5 \n", "start 1 counts 4294967296\n",
        "start 1 none 5\n", "gain 2\n", "start 1 live 1 and a very long tail that overflows\n"};
    for (unsigned i = 0; i < sizeof bad / sizeof *bad; i++) assert(command(bad[i]).type == NONE);
    assert(command("start 1\n").type == START);
    puts("PASS");
}
