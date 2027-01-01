"""Standalone MicroPython preflight on a Pico. See README before connecting."""
def classify(adc_volts):
    # TP6 has 1 k series resistance, plus external 10 k / 10 k divider.
    csa = adc_volts * 2.1
    if csa < .15 or csa > 4.85:
        return 'CHECK RAIL OR WIRING'
    if csa < .55 or csa > 4.45:
        return 'LOW HEADROOM'
    return 'IN RANGE'

def main():
    from machine import ADC, Pin
    import time
    channel = ADC(Pin(27))
    time.sleep_ms(500)
    while True:
        volts = 3.3 * sum(channel.read_u16() for _ in range(32)) / (65535 * 32)
        print('ADC1 %.3f V   estimated CSA %.3f V   %s' % (volts, volts*2.1, classify(volts)))
        time.sleep_ms(500)

if __name__ == '__main__':
    main()
