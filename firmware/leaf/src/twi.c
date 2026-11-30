#include <avr/io.h>
#include <util/delay.h>
#include "twi.h"
#include "hal.h"

/* 100 kHz from 5 MHz: MBAUD = F_CPU/(2*f_scl) - 5 = 20. Slow and boring on
 * purpose — the bus runs down a harness to Board B.                          */
#define TWI_MBAUD 20
#define TWI_TIMEOUT 5000   /* loop iterations ≈ few ms at 5 MHz */

#define SCL_bm PIN0_bm     /* PB0, TWI0 default pins (pins.h) */
#define SDA_bm PIN1_bm     /* PB1 */

/* ---- stuck-bus recovery ----------------------------------------------------
 * Board B's sensors sit on VBAT with no power gating, so nothing ever resets
 * them. If the leaf resets (a brownout under the radio's TX surge is the
 * usual one) or a transfer times out while a slave is sending a 0 bit, that
 * slave keeps SDA low, waiting for clocks that never come. It will wait
 * forever: SDA held low through a 10 k pull-up is ~330 uA, every second of
 * every sleep, several times the leaf's whole sleep floor. And the bus is
 * dead until something clocks it free.
 *
 * The standard cure (NXP UM10204 §3.1.16): take the pins away from the TWI,
 * clock SCL until the slave lets go of SDA (at most 9 clocks: 8 bits + ack),
 * then make a STOP so every slave is back at idle. Pins are driven open-drain
 * by toggling DIR with OUT = 0: output = low, input = released to the pull-up.
 * Never driven high, so a slave holding a line cannot be fought.
 *
 * Runs at every twi_init() — so at every boot, which is the reset case — and
 * after any timeout, arbitration loss or bus error mid-transfer. Not after a
 * NACK: a NACK means the slave let go, and that is the normal answer of an
 * empty address during sensor probing.
 * Returns the SCL clocks it took to free SDA: 0 = the bus was already idle,
 * 1-9 = a slave was holding it, TWI_RECOVER_STUCK = a line is still low.  */
static uint8_t bus_recover(void)
{
    uint8_t i = 0;
    TWI0.MCTRLA = 0;                            /* PORTB owns the pins again */
    PORTB.OUTCLR = SCL_bm | SDA_bm;
    PORTB.DIRCLR = SCL_bm | SDA_bm;             /* both released */
    _delay_us(5);
    for (; i < 9 && !(PORTB.IN & SDA_bm); i++) {
        PORTB.DIRSET = SCL_bm; _delay_us(5);    /* SCL low  */
        PORTB.DIRCLR = SCL_bm; _delay_us(5);    /* SCL high */
    }
    /* STOP: SDA rises while SCL is high */
    PORTB.DIRSET = SCL_bm; _delay_us(5);
    PORTB.DIRSET = SDA_bm; _delay_us(5);
    PORTB.DIRCLR = SCL_bm; _delay_us(5);
    PORTB.DIRCLR = SDA_bm; _delay_us(5);
    if ((PORTB.IN & (SCL_bm | SDA_bm)) != (SCL_bm | SDA_bm)) return TWI_RECOVER_STUCK;
    return i;
}

/* What the recovery found, for the STATUS packet. The first twi_init() is the
 * boot one, and a slave found holding SDA then is the fingerprint of a reset
 * (usually a brownout) in the middle of a read. Faults count every timeout,
 * arbitration loss and bus error since boot, saturating.                    */
static uint8_t s_boot_recover, s_faults, s_booted;

void twi_init(void)
{
    uint8_t r = bus_recover();
    if (!s_booted) { s_boot_recover = r; s_booted = 1; }
    TWI0.MBAUD  = TWI_MBAUD;
    TWI0.MCTRLA = TWI_ENABLE_bm;
    TWI0.MSTATUS = TWI_BUSSTATE_IDLE_gc;
}

uint8_t twi_boot_recover(void) { return s_boot_recover; }
uint8_t twi_fault_count(void)  { return s_faults; }

/* A transfer went wrong in a way a NACK does not explain: free the bus and
 * start the TWI over. The caller just reports failure; no STOP is needed
 * (bus_recover made one) and none should be issued to a fresh peripheral. */
static uint8_t bus_fault(void)
{
    if (s_faults < 0xFF) s_faults++;
    twi_init();
    return 1;
}

static uint8_t wait_wif(void)       /* 0 = done; 1 = bus fault, already recovered */
{
    uint16_t n = TWI_TIMEOUT;
    while (!(TWI0.MSTATUS & (TWI_WIF_bm | TWI_RIF_bm)))
        if (!--n) return bus_fault();
    if (TWI0.MSTATUS & (TWI_ARBLOST_bm | TWI_BUSERR_bm)) return bus_fault();
    return 0;
}

static void stop(void) { TWI0.MCTRLB = TWI_MCMD_STOP_gc; }

static uint8_t start(uint8_t addr_rw)
{
    TWI0.MADDR = addr_rw;
    if (wait_wif()) return 1;
    if (TWI0.MSTATUS & TWI_RXACK_bm) { stop(); return 1; }  /* NACKed */
    return 0;
}

static uint8_t send(const uint8_t *data, uint8_t len)
{
    while (len--) {
        TWI0.MDATA = *data++;
        if (wait_wif()) return 1;
        if (TWI0.MSTATUS & TWI_RXACK_bm) { stop(); return 1; }
    }
    return 0;
}

uint8_t twi_write(uint8_t addr, const uint8_t *data, uint8_t len)
{
    if (start((uint8_t)(addr << 1))) return 1;
    if (send(data, len)) return 1;
    stop();
    return 0;
}

static uint8_t read_into(uint8_t *data, uint8_t len)
{
    while (len--) {
        uint16_t n = TWI_TIMEOUT;
        while (!(TWI0.MSTATUS & TWI_RIF_bm))
            if (!--n) return bus_fault();
        *data++ = TWI0.MDATA;
        TWI0.MCTRLB = len ? TWI_MCMD_RECVTRANS_gc
                          : (TWI_ACKACT_bm | TWI_MCMD_STOP_gc);
    }
    return 0;
}

uint8_t twi_read(uint8_t addr, uint8_t *data, uint8_t len)
{
    if (start((uint8_t)((addr << 1) | 1))) return 1;
    return read_into(data, len);
}

uint8_t twi_write_read(uint8_t addr, const uint8_t *w, uint8_t wlen,
                       uint8_t *r, uint8_t rlen)
{
    if (start((uint8_t)(addr << 1))) return 1;
    if (send(w, wlen)) return 1;
    /* repeated start into read */
    if (start((uint8_t)((addr << 1) | 1))) return 1;
    return read_into(r, rlen);
}

uint8_t twi_reg_write(uint8_t addr, uint8_t reg, uint8_t val)
{
    uint8_t b[2] = { reg, val };
    return twi_write(addr, b, 2);
}

uint8_t twi_reg_read(uint8_t addr, uint8_t reg, uint8_t *val)
{
    return twi_write_read(addr, &reg, 1, val, 1);
}
