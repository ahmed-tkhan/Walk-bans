/* ATtiny1626: pins, clock, timers, serial ports, ADC, sleep and watchdog.
   Clock: 20 MHz oscillator divided by 6 (the reset setting). VDD must be at
   least 3.0 V for the 2.5 V ADC reference. */
#include <avr/interrupt.h>
#include <avr/io.h>
#include <avr/sleep.h>
#include <avr/wdt.h>
#include <util/atomic.h>
#include "app.h"

#define BAUD_REG   ((uint16_t)((64UL * F_CPU) / (16UL * 9600UL)))

#define LINK_PIN    PIN1_bm   /* PA1 */
#define STAT1_PIN   PIN2_bm
#define STAT2_PIN   PIN3_bm
#define VBUS_PIN    PIN4_bm
#define VBAT_PIN    PIN5_bm
#define HALL_PIN    PIN6_bm
#define LED_PIN     PIN7_bm
#define VCAM_PIN    PIN0_bm   /* PB0 */
#define AMP_PIN     PIN1_bm
#define TXM_PIN     PIN2_bm
#define RXM_PIN     PIN3_bm
#define SYS_PIN     PIN4_bm
#define RST_PIN     PIN5_bm
#define PLAY_PIN    PIN3_bm   /* PC3 */

typedef struct { volatile uint8_t data[64], head, tail; } ring_t;
static ring_t link_in, music_in;
static volatile uint8_t ticks;

static void put(ring_t *r, uint8_t c)
{
    uint8_t next = (r->head + 1) & 63;
    if (next != r->tail) {
        r->data[r->head] = c;
        r->head = next;
    }
}

static bool get(ring_t *r, uint8_t *c)
{
    if (r->head == r->tail)
        return false;
    *c = r->data[r->tail];
    r->tail = (r->tail + 1) & 63;
    return true;
}

/* Bytes with a framing error are dropped: that is the record button. */
static void receive(USART_t *u, ring_t *r)
{
    uint8_t flags = u->RXDATAH, c = u->RXDATAL;
    if (!(flags & USART_FERR_bm))
        put(r, c);
}

ISR(USART0_RXC_vect) { receive(&USART0, &music_in); }
ISR(USART1_RXC_vect) { receive(&USART1, &link_in); }
ISR(TCB0_INT_vect)   { TCB0.INTFLAGS = TCB_CAPT_bm; ticks++; }
ISR(RTC_PIT_vect)    { RTC.PITINTFLAGS = RTC_PI_bm; }
ISR(PORTA_PORT_vect) { PORTA.INTFLAGS = 0xFF; }
ISR(PORTC_PORT_vect) { PORTC.INTFLAGS = 0xFF; }

static void out_b(uint8_t pin, bool high)
{
    if (high) PORTB.OUTSET = pin;
    else      PORTB.OUTCLR = pin;
}

void hal_vcam(bool on)      { out_b(VCAM_PIN, on); }
void hal_amp(bool on)       { out_b(AMP_PIN, on); }
void hal_sysctrl(bool high) { out_b(SYS_PIN, high); }

void hal_led(bool on)
{
    if (on) PORTA.OUTSET = LED_PIN;
    else    PORTA.OUTCLR = LED_PIN;
}

/* Open drain: drive low or let go. */
void hal_reset_module(bool hold)
{
    if (hold) PORTB.DIRSET = RST_PIN;
    else      PORTB.DIRCLR = RST_PIN;
}

static void send(USART_t *u, const char *s)
{
    while (*s) {
        while (!(u->STATUS & USART_DREIF_bm))
            ;
        u->TXDATAL = (uint8_t)*s++;
        wdt_reset();
    }
}

void hal_link_send(const char *line)  { send(&USART1, line); }
void hal_music_send(const char *line) { send(&USART0, line); }

static void pins_init(void)
{
    /* Output levels first, then directions, so nothing pulses. */
    PORTA.OUTCLR = LED_PIN;
    PORTA.DIRSET = LED_PIN;
    PORTB.OUTCLR = VCAM_PIN | AMP_PIN | SYS_PIN | RST_PIN;
    PORTB.OUTSET = TXM_PIN;
    PORTB.DIRSET = VCAM_PIN | AMP_PIN | SYS_PIN | TXM_PIN;

    PORTA.PIN1CTRL = PORT_ISC_BOTHEDGES_gc;                       /* LINK */
    PORTA.PIN2CTRL = PORT_PULLUPEN_bm;
    PORTA.PIN3CTRL = PORT_PULLUPEN_bm;
    PORTA.PIN4CTRL = PORT_ISC_BOTHEDGES_gc;                       /* VBUS */
    PORTA.PIN5CTRL = PORT_ISC_INPUT_DISABLE_gc;                   /* battery */
    PORTA.PIN6CTRL = PORT_PULLUPEN_bm;                            /* hall */
    PORTB.PIN2CTRL = PORT_ISC_INPUT_DISABLE_gc;                   /* only sends */
    PORTB.PIN3CTRL = PORT_PULLUPEN_bm;
    PORTC.PIN0CTRL = PORT_PULLUPEN_bm | PORT_ISC_BOTHEDGES_gc;    /* buttons */
    PORTC.PIN1CTRL = PORT_PULLUPEN_bm | PORT_ISC_BOTHEDGES_gc;
    PORTC.PIN2CTRL = PORT_PULLUPEN_bm | PORT_ISC_BOTHEDGES_gc;
}

static void peripherals_init(void)
{
    TCB0.CCMP = (uint16_t)(F_CPU / 2 / (1000 / TICK_MS)) - 1;
    TCB0.INTCTRL = TCB_CAPT_bm;
    TCB0.CTRLA = TCB_CLKSEL_DIV2_gc | TCB_ENABLE_bm;

    USART0.BAUD = BAUD_REG;
    USART0.CTRLA = USART_RXCIE_bm;
    USART0.CTRLB = USART_RXEN_bm | USART_TXEN_bm;

    /* One wire, open drain: TxD (PA1) is both directions. The pin must stay an
       input: as an output the chip also drives it high (Microchip errata
       DS80000902, "Open-Drain Mode Does Not Work When TXD is Configured as
       Output"). As an input the USART still pulls it low. */
    USART1.BAUD = BAUD_REG;
    USART1.CTRLA = USART_RXCIE_bm | USART_LBME_bm;
    USART1.CTRLB = USART_RXEN_bm | USART_TXEN_bm | USART_ODME_bm;
    PORTA.DIRCLR = LINK_PIN;

    ADC0.CTRLB = ADC_PRESC_DIV4_gc;
    ADC0.CTRLC = (4 << ADC_TIMEBASE_gp) | ADC_REFSEL_2500MV_gc;
    ADC0.CTRLE = 20;                       /* sample time for the dividers */

    while (RTC.PITSTATUS)
        ;
    RTC.CLKSEL = RTC_CLKSEL_INT1K_gc;
    RTC.PITINTCTRL = RTC_PI_bm;
    RTC.PITCTRLA = RTC_PERIOD_CYC1024_gc | RTC_PITEN_bm;   /* 1 s */
}

/* While the music module is off, the wires to it are let go. A high level
   would feed the module through its input pin and drain the battery. */
static void module_port(bool on)
{
    static bool was_on = true;

    if (on == was_on)
        return;
    was_on = on;
    if (on) {
        PORTB.OUTSET = TXM_PIN;
        PORTB.DIRSET = TXM_PIN;
        PORTB.PIN3CTRL = PORT_PULLUPEN_bm;
        PORTC.PIN3CTRL = 0;
        USART0.CTRLB = USART_RXEN_bm | USART_TXEN_bm;
    } else {
        USART0.CTRLB = 0;
        PORTB.DIRCLR = TXM_PIN;
        PORTB.PIN3CTRL = PORT_ISC_INPUT_DISABLE_gc;
        PORTC.PIN3CTRL = PORT_ISC_INPUT_DISABLE_gc;    /* its level is unknown then */
    }
}

/* Pin voltage in millivolts. The ADC is on only while reading. */
static uint16_t adc_mv(uint8_t channel)
{
    uint16_t raw;

    ADC0.CTRLA = ADC_ENABLE_bm;
    ADC0.MUXPOS = channel;
    ADC0.COMMAND = ADC_MODE_SINGLE_12BIT_gc | ADC_START_IMMEDIATE_gc;
    while (!(ADC0.INTFLAGS & ADC_RESRDY_bm))
        ;
    raw = (uint16_t)ADC0.RESULT;
    ADC0.CTRLA = 0;
    return (uint16_t)(((uint32_t)raw * 2500u) >> 12);
}

static void read_inputs(inputs_t *in)
{
    uint8_t a = PORTA.IN, c = PORTC.IN;

    in->link_low = !(a & LINK_PIN);
    in->stat1 = a & STAT1_PIN;
    in->stat2 = a & STAT2_PIN;
    in->folded = !(a & HALL_PIN);
    in->playing = c & PLAY_PIN;
    in->button[0] = !(c & PIN0_bm);
    in->button[1] = !(c & PIN1_bm);
    in->button[2] = !(c & PIN2_bm);
    in->vbus = adc_mv(ADC_MUXPOS_AIN4_gc) > 2000;          /* VBUS / 2 */
    in->batt_mv = 2 * adc_mv(ADC_MUXPOS_AIN5_gc);          /* VBAT / 2 */
}

static void watchdog(bool on)
{
    while (WDT.STATUS & WDT_SYNCBUSY_bm)
        ;
    _PROTECTED_WRITE(WDT.CTRLA, on ? WDT_PERIOD_1KCLK_gc : WDT_PERIOD_OFF_gc);
}

/* Power down until a pin changes or the 1 s timer fires. */
static void deep_sleep(void)
{
    cli();
    if ((PORTA.IN & LINK_PIN) && (PORTC.IN & 0x07) == 0x07) {
        watchdog(false);
        PORTA.PIN5CTRL = PORT_ISC_INPUT_DISABLE_gc;
        set_sleep_mode(SLEEP_MODE_PWR_DOWN);
        sleep_enable();
        sei();
        sleep_cpu();
        sleep_disable();
        watchdog(true);
    }
    sei();
}

int main(void)
{
    static app_t app;
    inputs_t in;
    uint8_t byte, done = 0;

    pins_init();
    peripherals_init();
    app_init(&app);
    watchdog(true);
    sei();

    for (;;) {
        wdt_reset();
        while (get(&link_in, &byte))
            app_link_byte(&app, byte);
        while (get(&music_in, &byte))
            app_music_byte(&app, byte);

        if (done != ticks) {
            done++;
            read_inputs(&in);
            app_tick(&app, &in);
            module_port(!music_off(&app.music));
            if (app_can_sleep(&app)) {
                hal_led(false);
                deep_sleep();
                /* One look at the inputs right after waking. */
                read_inputs(&in);
                app_tick(&app, &in);
                module_port(!music_off(&app.music));
                done = ticks;
            }
            continue;
        }
        set_sleep_mode(SLEEP_MODE_IDLE);
        sleep_mode();
    }
}
