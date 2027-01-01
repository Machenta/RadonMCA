#include "pico/stdlib.h"
#include "hardware/adc.h"
#include "hardware/dma.h"
#include "hardware/spi.h"
#include "pulse.h"
#include <stdio.h>

enum { COUNT=8192, CS1=4, CS2=5 };
static volatile uint16_t ring[COUNT] __attribute__((aligned(16384)));
static int dma;
static uint32_t consumed;
static Detector detector;

static void stage(uint pin, int code) {
    uint8_t bytes[] = {0x40, (uint8_t)code};
    gpio_put(pin, 0);
    // Allow F5 series resistors and cable capacitance to settle at the PGA.
    busy_wait_us_32(5);
    spi_write_blocking(spi0, bytes, 2);
    busy_wait_us_32(5);
    gpio_put(pin, 1);
    sleep_ms(1);
}

static void start(void) {
    adc_run(false);
    dma_channel_abort(dma);
    adc_fifo_drain();
    adc_hw->fcs |= ADC_FCS_OVER_BITS;
    reset_detector(&detector);
    consumed = 0;
    dma_channel_config c = dma_channel_get_default_config(dma);
    channel_config_set_transfer_data_size(&c, DMA_SIZE_16);
    channel_config_set_read_increment(&c, false);
    channel_config_set_write_increment(&c, true);
    channel_config_set_ring(&c, true, 14);
    channel_config_set_dreq(&c, DREQ_ADC);
    dma_channel_configure(dma, &c, ring, &adc_hw->fifo, UINT32_MAX, true);
    adc_run(true);
}

static void gain(int g) {
    int code = gain_code(g > 32 ? g / 4 : g);
    if (code < 0 || (g > 32 && g != 64 && g != 128)) return;
    adc_run(false);
    stage(CS2, 0);
    stage(CS1, code);
    if (g > 32) stage(CS2, gain_code(4));
    sleep_ms(100);
    start();
    printf("# gain x%d\n", g);
}

int main(void) {
    stdio_init_all();
    for (uint pin=CS1; pin<=CS2; pin++) {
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
    sleep_ms(300); // Allow an already powered adapter to release reset before SPI.
    gain(1);
    int command=0, invalid=0;
    while (true) {
        int ch=getchar_timeout_us(0);
        if (ch=='\r' || ch=='\n') {
            if (!invalid && command) gain(command);
            command=invalid=0;
        } else if (ch>=0) {
            if (ch>='0' && ch<='9' && command<100) command=command*10+ch-'0';
            else invalid=1;
        }
        uint32_t remaining=dma_channel_hw_addr(dma)->transfer_count;
        uint32_t available=UINT32_MAX-remaining-consumed;
        if (!remaining || available>=COUNT-256 || (adc_hw->fcs & ADC_FCS_OVER_BITS)) {
            start();
            puts("# capture restarted, samples lost");
            continue;
        }
        for (unsigned i=0; i<available && i<128; ++i) {
            int bin=sample(&detector, ring[consumed++ & (COUNT-1)]);
            if (bin) {
                printf("%d\n",bin);
                break;
            }
        }
    }
}
