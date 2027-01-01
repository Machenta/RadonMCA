// Core 1 samples and builds the histogram. Core 0 talks to USB, so a slow or
// absent host never holds up acquisition.
#include "../acquisition.h"
#include "hardware/adc.h"
#include "hardware/dma.h"
#include "hardware/spi.h"
#include "pico/multicore.h"
#include "pico/rand.h"
#include "pico/stdlib.h"
#ifdef SELF_TEST
#include "selftest.h"
#endif

enum { COUNT = 8192, CS1 = 4, CS2 = 5 };
static const uint32_t TRANSFERS = 0x0fffffff;
static volatile uint16_t ring[COUNT] __attribute__((aligned(16384)));
static int dma, rearm;
static uint32_t consumed, remaining, backlog;
static Acquisition acquisition;

// Ownership passes to core 1 when a flag is set and back when it is cleared.
static volatile bool command_ready, copy_wanted;
static Command command;
static Acquisition copy;
static uint64_t copied_at;

static void capture(void) {
    // Stop the rearm channel first so aborting the data channel cannot chain.
    adc_run(false);
    hw_clear_bits(&dma_hw->ch[rearm].al1_ctrl, DMA_CH0_CTRL_TRIG_EN_BITS);
    dma_channel_abort(rearm);
    dma_channel_abort(dma);
    adc_fifo_drain();
    adc_hw->fcs |= ADC_FCS_OVER_BITS;
    reset_detector(&acquisition.detector);
    consumed = backlog = 0;
    remaining = TRANSFERS;

    dma_channel_config r = dma_channel_get_default_config(rearm);
    channel_config_set_read_increment(&r, false);
    dma_channel_configure(rearm, &r, &dma_hw->ch[dma].al1_transfer_count_trig,
                          &TRANSFERS, 1, false);
    dma_channel_config c = dma_channel_get_default_config(dma);
    channel_config_set_transfer_data_size(&c, DMA_SIZE_16);
    channel_config_set_read_increment(&c, false);
    channel_config_set_write_increment(&c, true);
    channel_config_set_ring(&c, true, 14);
    channel_config_set_dreq(&c, DREQ_ADC);
    channel_config_set_chain_to(&c, rearm);
    dma_channel_configure(dma, &c, ring, &adc_hw->fifo, TRANSFERS, true);
    adc_run(true);
}

static void stage(uint pin, int code) {
    uint8_t bytes[] = {0x40, (uint8_t)code};
    gpio_put(pin, 0);
    busy_wait_us_32(5); // lets the F5 series resistors and cable settle at the amplifier
    spi_write_blocking(spi0, bytes, 2);
    busy_wait_us_32(5);
    gpio_put(pin, 1);
    busy_wait_ms(1);
}

// Gain is reapplied for every run, in case the analyzer lost power in between.
static void start(int gain, Preset preset) {
    adc_run(false);
    stage(CS2, 0);
    stage(CS1, gain_code(gain > 32 ? gain / 4 : gain));
    if (gain > 32) stage(CS2, gain_code(4));
    busy_wait_ms(100);
    capture();
    acquisition_start(&acquisition, time_us_64(), gain, preset);
}

static void __not_in_flash_func(sampler)(void) {
    busy_wait_ms(300); // an already powered analyzer releases its reset first
    start(1, (Preset){ENDLESS, 0});
    while (true) {
        if (command_ready) {
            __dmb();
            if (command.type == START) start(command.gain, command.preset);
            else acquisition_stop(&acquisition, time_us_64());
            __dmb();
            command_ready = false;
        }
        if (copy_wanted) {
            copied_at = time_us_64();
            copy = acquisition;
            __dmb();
            copy_wanted = false;
        }
        uint32_t left = dma_channel_hw_addr(dma)->transfer_count;
        backlog += left <= remaining ? remaining - left : remaining + TRANSFERS - left;
        remaining = left;
        if (backlog >= COUNT - 256 || (adc_hw->fcs & ADC_FCS_OVER_BITS)) {
            capture();
            if (acquisition.running) acquisition.restarts++;
            continue;
        }
        for (int i = 0; backlog && i < 128; i++, backlog--)
            acquisition_feed(&acquisition, ring[consumed++ & (COUNT - 1)]);
        acquisition_check(&acquisition, time_us_64());
    }
}

int main(void) {
    stdio_init_all();
    for (uint pin = CS1; pin <= CS2; pin++) {
        gpio_init(pin);
        gpio_put(pin, 1);
        gpio_set_dir(pin, GPIO_OUT);
    }
    spi_init(spi0, 100000);
    gpio_set_function(2, GPIO_FUNC_SPI);
    gpio_set_function(3, GPIO_FUNC_SPI);
    adc_init();
    adc_gpio_init(26);
    adc_select_input(0);
    adc_fifo_setup(true, true, 1, false, false);
    adc_set_clkdiv(0);
    dma = dma_claim_unused_channel(true);
    rearm = dma_claim_unused_channel(true);
    uint32_t boot = get_rand_32(), seq = 0;
#ifdef SELF_TEST
    selftest_start();
#endif
    multicore_launch_core1(sampler);

    static char line[LINE_SIZE];
    CommandReader reader = {0};
    absolute_time_t next = make_timeout_time_ms(1000);
    while (true) {
        int ch = command_ready ? PICO_ERROR_TIMEOUT : getchar_timeout_us(1000);
        if (ch >= 0) {
            Command c = command_read(&reader, ch);
            if (c.type) {
                command = c;
                __dmb();
                command_ready = true;
            }
        }
        if (!time_reached(next)) continue;
        next = make_timeout_time_ms(1000);
        copy_wanted = true;
        while (copy_wanted) tight_loop_contents();
        __dmb();
        size_t n = snapshot(&copy, copied_at, boot, seq++, line);
        fwrite(line, 1, n, stdout);
        fflush(stdout);
    }
}
