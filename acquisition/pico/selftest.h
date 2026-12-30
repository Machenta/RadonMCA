#pragma once
// 1,000 pulses per second, 10 us long, made by a PIO state machine so that neither
// core can delay or skip one. GP27 joins in every pulse and GP28 in every other one.
// Each pin is high during a pulse and disconnected in between, so that two equal
// resistors hold GP26 at half the supply and a third from each pin sets the height.
#include "hardware/clocks.h"
#include "hardware/pio.h"

enum { PULSE_PIN = 27, HALF = 4 };

static void selftest_start(void) {
    uint16_t code[2 * HALF];
    for (uint i = 0; i < 2; i++) {
        uint16_t *half = code + i * HALF;
        // 10 + 15 + 14 + 31 * 31 = 1,000 steps of 1 us
        half[0] = pio_encode_set(pio_pindirs, i ? 3 : 1) | pio_encode_delay(9);
        half[1] = pio_encode_set(pio_pindirs, 0) | pio_encode_delay(14);
        half[2] = pio_encode_set(pio_x, 30) | pio_encode_delay(13);
        half[3] = pio_encode_jmp_x_dec(i * HALF + 3) | pio_encode_delay(30);
    }

    const pio_program_t program = {.instructions = code, .length = 2 * HALF, .origin = 0};
    pio_add_program(pio0, &program);
    pio_sm_config c = pio_get_default_sm_config();
    sm_config_set_wrap(&c, 0, 2 * HALF - 1);
    sm_config_set_set_pins(&c, PULSE_PIN, 2);
    sm_config_set_clkdiv_int_frac(&c, clock_get_hz(clk_sys) / 1000000, 0);
    pio_sm_init(pio0, 0, 0, &c);
    pio_sm_set_pins_with_mask(pio0, 0, 3u << PULSE_PIN, 3u << PULSE_PIN);
    for (uint pin = PULSE_PIN; pin < PULSE_PIN + 2; pin++) {
        gpio_disable_pulls(pin);
        pio_gpio_init(pio0, pin);
    }
    pio_sm_set_enabled(pio0, 0, true);
}
