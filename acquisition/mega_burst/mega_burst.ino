// Independent count fixture. See validation.md before connecting any output.
#include <Arduino.h>
#if !defined(__AVR_ATmega2560__) || F_CPU != 16000000UL
#error Select the 16 MHz Arduino Mega 2560
#endif

void setup() {
  digitalWrite(11, LOW);
  pinMode(11, OUTPUT);
  Serial.begin(115200);
  Serial.println(F("Idle. Send b for one 10000-pulse burst on D11."));
}

void loop() {
  if (Serial.read() != 'b') return;
  Serial.println(F("Starting"));
  Serial.flush();
  // Timer1 CTC, 16 MHz / 8 / 2000 = 1 kHz. No other Timer1 users.
  TCCR1B = 0;
  TCCR1A = 0;
  TCNT1 = 0;
  OCR1A = 1999;
  TIFR1 = _BV(OCF1A);
  TCCR1B = _BV(WGM12) | _BV(CS11);
  for (uint16_t i = 0; i < 10000; ++i) {
    while (!(TIFR1 & _BV(OCF1A))) {}
    TIFR1 = _BV(OCF1A);
    // Keep serial and millis interrupts out of the pulse itself.
    noInterrupts();
    PORTB |= _BV(PB5);
    delayMicroseconds(10);
    PORTB &= ~_BV(PB5);
    interrupts();
  }
  TCCR1B = 0;
  while (Serial.available()) Serial.read();
  Serial.println(F("Done. 10000 pulses commanded."));
}
