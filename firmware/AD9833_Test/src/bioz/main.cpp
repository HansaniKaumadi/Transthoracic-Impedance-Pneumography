/*
 * Thoracic bio-impedance front end  -  Main_PCB_V3, Seeed XIAO nRF52840
 * ===========================================================================
 *
 * Signal chain (from the V3 schematic):
 *   AD9833 (U9) 50 kHz sine -> control_signal -> current injector -> body
 *   INA_Vout (U7 out, voltage across the body) -> XIAO D0 / A0  (AIN0, P0.02)
 *   INA_Iout (U4 out, injected-current sense)  -> XIAO D1 / A1  (AIN1, P0.03)
 *
 * Digital lock-in (quadrature demodulation)
 * -----------------------------------------
 * The SAADC scans A0 and A1 at fs = 40 kHz, triggered by TIMER4 through PPI.
 * The 50 kHz excitation is deliberately UNDER-sampled: 50 kHz - 40 kHz = 10 kHz
 * = fs/4. Because the AD9833 MCLK (PWM3) and the sample clock (TIMER4) both come
 * from the same 16 MHz HFCLK, the alias sits exactly at fs/4, so the two
 * self-generated references, 90 degrees apart, are just
 *
 *     ref_I[n] = cos(pi*n/2) = { 1,  0, -1,  0 }
 *     ref_Q[n] = sin(pi*n/2) = { 0,  1,  0, -1 }   (used as -sin below)
 *
 * Each channel is multiplied by both references and averaged over one block
 * (N = 1600 samples = 40 ms) -> four signals per block:
 *
 *     V_I, V_Q   (voltage sense, in-phase / quadrature)
 *     I_I, I_Q   (current sense, in-phase / quadrature)
 *
 * Impedance = V / I as complex numbers:
 *     Z_raw = (V_I + jV_Q) / (I_I + jI_Q)
 *     Z     = K * Z_raw   ->  R = Re{Z} (X axis), X = Im{Z} (Y axis)
 *
 * Dividing V by I removes everything the two channels share: excitation
 * amplitude, the reference phase, and the tiny drift because the AD9833
 * output is 49 999.997 Hz rather than exactly 50 kHz. K is a complex
 * calibration constant that removes the different analogue gains of the two
 * paths and the 5 us sampling skew between A0 and A1. Set it with a known
 * resistor:  "CAL 1000"  (over USB serial or BLE). It is stored in flash.
 *
 * Output (USB serial and BLE Nordic UART, 25 lines/s):
 *   D,<ms>,<V_I uV>,<V_Q uV>,<I_I uV>,<I_Q uV>,<R mOhm>,<X mOhm>,<flags>
 *   flags: bit0 = calibrated, bit1 = A0 clipping, bit2 = A1 clipping
 *   Lines starting with '#' are human-readable status messages.
 *   Uncalibrated, R/X are the raw ratio x1000 (K = 1).
 *
 * Commands (USB serial or BLE, newline-terminated):
 *   CAL <ohms>   calibrate against a known resistor across the electrodes
 *   CLR          clear calibration (K = 1)
 *   ?            print status
 */

#include <Arduino.h>
#include <Adafruit_TinyUSB.h>
#include <bluefruit.h>
#include <Adafruit_LittleFS.h>
#include <InternalFileSystem.h>
#include <nrf_soc.h>

using namespace Adafruit_LittleFS_Namespace;

// ---------------------------------------------------------------- pin map --
static const uint8_t PIN_MCLK  = D7;
static const uint8_t PIN_SCLK  = D8;
static const uint8_t PIN_FSYNC = D9;
static const uint8_t PIN_SDATA = D10;
static const uint8_t PIN_VSENSE = A0;   // INA_Vout
static const uint8_t PIN_ISENSE = A1;   // INA_Iout

// ------------------------------------------------------------ parameters --
static const uint32_t MCLK_HZ        = 4000000UL;   // 16 MHz / 4 (PWM3)
static const uint16_t PWM_COUNTERTOP = 4;
static const float    EXC_FREQ_HZ    = 50000.0f;    // AD9833 sine, ~0.6 Vpp fixed

static const uint32_t TIMER_TICKS    = 400;         // 16 MHz / 400 = 40 kHz scan rate
static const float    FS_HZ          = 16e6f / TIMER_TICKS;
static const uint16_t BLOCK_N        = 1600;        // samples / channel / block (multiple of 4)
                                                    // -> 40 ms, 25 results/s
static const uint8_t  PPI_CH         = 10;          // TIMER4 -> SAMPLE   (SD uses 17..31)
static const uint8_t  PPI_CH_SWAP    = 11;          // SAADC END -> START

static const float    ADC_UV_PER_LSB = 3600000.0f / 4096.0f;  // gain 1/6, 0.6 V ref, 12 bit

static const char    *BLE_NAME       = "BioZ-XIAO";

// ======================================================== AD9833 (as tested) ==
static uint16_t s_pwmSeq[1];

static void mclkStart()
{
  pinMode(PIN_MCLK, OUTPUT);
  digitalWrite(PIN_MCLK, LOW);
  NRF_PWM_Type *pwm = NRF_PWM3;
  pwm->ENABLE      = 0;
  pwm->PSEL.OUT[0] = g_ADigitalPinMap[PIN_MCLK];
  pwm->PSEL.OUT[1] = 0xFFFFFFFFUL;
  pwm->PSEL.OUT[2] = 0xFFFFFFFFUL;
  pwm->PSEL.OUT[3] = 0xFFFFFFFFUL;
  pwm->MODE        = PWM_MODE_UPDOWN_Up;
  pwm->PRESCALER   = PWM_PRESCALER_PRESCALER_DIV_1;
  pwm->COUNTERTOP  = PWM_COUNTERTOP;
  pwm->LOOP        = 0;
  pwm->DECODER     = (PWM_DECODER_LOAD_Common << PWM_DECODER_LOAD_Pos) |
                     (PWM_DECODER_MODE_RefreshCount << PWM_DECODER_MODE_Pos);
  s_pwmSeq[0]      = PWM_COUNTERTOP / 2;
  pwm->SEQ[0].PTR      = (uint32_t)s_pwmSeq;
  pwm->SEQ[0].CNT      = 1;
  pwm->SEQ[0].REFRESH  = 0;
  pwm->SEQ[0].ENDDELAY = 0;
  pwm->SHORTS      = 0;
  pwm->ENABLE      = 1;
  pwm->TASKS_SEQSTART[0] = 1;
}

static inline void tDelay() { delayMicroseconds(1); }

static void ad9833Write(uint16_t word)
{
  digitalWrite(PIN_SCLK, HIGH); tDelay();
  digitalWrite(PIN_FSYNC, LOW); tDelay();
  for (int8_t bit = 15; bit >= 0; --bit) {
    digitalWrite(PIN_SDATA, (word >> bit) & 1u); tDelay();
    digitalWrite(PIN_SCLK, LOW);  tDelay();
    digitalWrite(PIN_SCLK, HIGH);
  }
  tDelay();
  digitalWrite(PIN_FSYNC, HIGH); tDelay();
}

static uint32_t ad9833Start(float fout)
{
  uint32_t fw = (uint32_t)((double)fout * 268435456.0 / (double)MCLK_HZ + 0.5);
  ad9833Write(0x2100);                                   // B28 | RESET
  ad9833Write(0x4000 | (uint16_t)( fw        & 0x3FFF)); // FREQ0 LSB
  ad9833Write(0x4000 | (uint16_t)((fw >> 14) & 0x3FFF)); // FREQ0 MSB
  ad9833Write(0x8000 | (uint16_t)( fw        & 0x3FFF)); // FREQ1 LSB
  ad9833Write(0x8000 | (uint16_t)((fw >> 14) & 0x3FFF)); // FREQ1 MSB
  ad9833Write(0xC000);                                   // PHASE0 = 0
  ad9833Write(0xE000);                                   // PHASE1 = 0
  ad9833Write(0x2000);                                   // run, sine
  return fw;
}

// ======================================================= lock-in results ==
struct Result {
  uint32_t ms;
  float vi, vq, ii, iq;   // ADC counts (amplitude)
  bool clipV, clipI;
};

static const uint8_t  RQ_LEN = 16;
static volatile Result  s_rq[RQ_LEN];
static volatile uint8_t s_rqHead = 0, s_rqTail = 0;
static volatile uint32_t s_dropped = 0;

static int16_t s_buf[2][BLOCK_N * 2];      // interleaved A0,A1  (EasyDMA, RAM)
static volatile uint8_t s_active = 0;

// "RAW" command: copy one complete block for printing (diagnostics)
static int16_t s_raw[BLOCK_N * 2];
static volatile bool s_rawRequest = false, s_rawReady = false;

// Multiply by the two 90-degree references and average  ->  4 signals.
static void demodulate(const int16_t *b)
{
  // ref_I = cos(pi n/2), ref_Q = -sin(pi n/2) so that x = A cos(wn + phi)
  // gives I = A cos(phi), Q = A sin(phi)  (phasor A e^{j phi}).
  static const int8_t refI[4] = { 1,  0, -1, 0 };
  static const int8_t refQ[4] = { 0, -1,  0, 1 };

  int32_t vi = 0, vq = 0, ii = 0, iq = 0;
  int16_t vmin = 32767, vmax = -32768, imin = 32767, imax = -32768;

  for (uint16_t n = 0; n < BLOCK_N; ++n) {
    int16_t v = b[2 * n];
    int16_t i = b[2 * n + 1];
    uint8_t k = n & 3;
    vi += refI[k] * v;  vq += refQ[k] * v;
    ii += refI[k] * i;  iq += refQ[k] * i;
    if (v < vmin) vmin = v;
    if (v > vmax) vmax = v;
    if (i < imin) imin = i;
    if (i > imax) imax = i;
  }

  uint8_t next = (s_rqHead + 1) % RQ_LEN;
  if (next == s_rqTail) { s_dropped++; return; }
  volatile Result &r = s_rq[s_rqHead];
  const float s = 2.0f / BLOCK_N;
  r.ms = millis();
  r.vi = vi * s; r.vq = vq * s;
  r.ii = ii * s; r.iq = iq * s;
  r.clipV = (vmax >= 4090) || (vmin <= 5);
  r.clipI = (imax >= 4090) || (imin <= 5);
  s_rqHead = next;
}

extern "C" void SAADC_IRQHandler(void)
{
  if (NRF_SAADC->EVENTS_END) {                 // a block has been filled
    NRF_SAADC->EVENTS_END = 0;
    uint8_t done = s_active;
    s_active ^= 1;
    demodulate(s_buf[done]);
    if (s_rawRequest && !s_rawReady) {
      memcpy(s_raw, s_buf[done], sizeof s_raw);
      s_rawRequest = false;
      s_rawReady = true;
    }
  }
  if (NRF_SAADC->EVENTS_STARTED) {             // DMA latched PTR -> queue the next buffer
    NRF_SAADC->EVENTS_STARTED = 0;
    NRF_SAADC->RESULT.PTR = (uint32_t)s_buf[s_active ^ 1];
  }
}

static uint8_t pinToAin(uint8_t arduinoPin)
{
  switch (g_ADigitalPinMap[arduinoPin]) {
    case 2:  return SAADC_CH_PSELP_PSELP_AnalogInput0;
    case 3:  return SAADC_CH_PSELP_PSELP_AnalogInput1;
    case 4:  return SAADC_CH_PSELP_PSELP_AnalogInput2;
    case 5:  return SAADC_CH_PSELP_PSELP_AnalogInput3;
    case 28: return SAADC_CH_PSELP_PSELP_AnalogInput4;
    case 29: return SAADC_CH_PSELP_PSELP_AnalogInput5;
    case 30: return SAADC_CH_PSELP_PSELP_AnalogInput6;
    case 31: return SAADC_CH_PSELP_PSELP_AnalogInput7;
  }
  return SAADC_CH_PSELP_PSELP_NC;
}

static void samplerStart()
{
  // ---- SAADC: 2-channel scan, 12 bit, 0..3.6 V, EasyDMA double buffer
  NRF_SAADC->ENABLE     = 0;
  NRF_SAADC->RESOLUTION = SAADC_RESOLUTION_VAL_12bit;
  NRF_SAADC->OVERSAMPLE = SAADC_OVERSAMPLE_OVERSAMPLE_Bypass;
  NRF_SAADC->SAMPLERATE = SAADC_SAMPLERATE_MODE_Task << SAADC_SAMPLERATE_MODE_Pos;
  for (int c = 0; c < 8; ++c) { NRF_SAADC->CH[c].PSELP = 0; NRF_SAADC->CH[c].PSELN = 0; }

  const uint32_t cfg =
      (SAADC_CH_CONFIG_RESP_Bypass   << SAADC_CH_CONFIG_RESP_Pos)   |
      (SAADC_CH_CONFIG_RESN_Bypass   << SAADC_CH_CONFIG_RESN_Pos)   |
      (SAADC_CH_CONFIG_GAIN_Gain1_6  << SAADC_CH_CONFIG_GAIN_Pos)   |
      (SAADC_CH_CONFIG_REFSEL_Internal << SAADC_CH_CONFIG_REFSEL_Pos) |
      (SAADC_CH_CONFIG_TACQ_3us      << SAADC_CH_CONFIG_TACQ_Pos)   |
      (SAADC_CH_CONFIG_MODE_SE       << SAADC_CH_CONFIG_MODE_Pos)   |
      (SAADC_CH_CONFIG_BURST_Disabled << SAADC_CH_CONFIG_BURST_Pos);
  NRF_SAADC->CH[0].CONFIG = cfg;  NRF_SAADC->CH[0].PSELP = pinToAin(PIN_VSENSE);
  NRF_SAADC->CH[1].CONFIG = cfg;  NRF_SAADC->CH[1].PSELP = pinToAin(PIN_ISENSE);

  NRF_SAADC->ENABLE = 1;
  NRF_SAADC->EVENTS_CALIBRATEDONE = 0;
  NRF_SAADC->TASKS_CALIBRATEOFFSET = 1;
  while (!NRF_SAADC->EVENTS_CALIBRATEDONE) { }
  NRF_SAADC->EVENTS_CALIBRATEDONE = 0;

  s_active = 0;
  NRF_SAADC->RESULT.PTR    = (uint32_t)s_buf[0];
  NRF_SAADC->RESULT.MAXCNT = BLOCK_N * 2;
  // seamless buffer swap: END -> START in hardware (SAADC has no SHORTS register)
  sd_ppi_channel_assign(PPI_CH_SWAP, &NRF_SAADC->EVENTS_END, &NRF_SAADC->TASKS_START);
  sd_ppi_channel_enable_set(1UL << PPI_CH_SWAP);
  NRF_SAADC->EVENTS_END = 0;
  NRF_SAADC->EVENTS_STARTED = 0;
  NRF_SAADC->INTENSET = SAADC_INTENSET_END_Msk | SAADC_INTENSET_STARTED_Msk;
  NVIC_SetPriority(SAADC_IRQn, 3);                            // below the SoftDevice
  NVIC_ClearPendingIRQ(SAADC_IRQn);
  NVIC_EnableIRQ(SAADC_IRQn);
  NRF_SAADC->TASKS_START = 1;

  // ---- TIMER4: 40 kHz compare -> SAADC SAMPLE (via PPI, no CPU involvement)
  NRF_TIMER4->TASKS_STOP  = 1;
  NRF_TIMER4->TASKS_CLEAR = 1;
  NRF_TIMER4->MODE      = TIMER_MODE_MODE_Timer;
  NRF_TIMER4->BITMODE   = TIMER_BITMODE_BITMODE_16Bit;
  NRF_TIMER4->PRESCALER = 0;                                   // 16 MHz
  NRF_TIMER4->CC[0]     = TIMER_TICKS;
  NRF_TIMER4->SHORTS    = TIMER_SHORTS_COMPARE0_CLEAR_Msk;

  sd_ppi_channel_assign(PPI_CH, &NRF_TIMER4->EVENTS_COMPARE[0], &NRF_SAADC->TASKS_SAMPLE);
  sd_ppi_channel_enable_set(1UL << PPI_CH);

  NRF_TIMER4->TASKS_START = 1;
}

// ========================================================== calibration ==
// Z = K * Z_raw, K complex. Stored in internal flash.
struct CalData { uint32_t magic; float kre, kim; };
static const uint32_t CAL_MAGIC = 0xB102CA01;
static const char    *CAL_FILE  = "/bioz_cal.bin";

static float s_kre = 1.0f, s_kim = 0.0f;
static bool  s_calibrated = false;

static float   s_calTarget = 0;    // ohms, > 0 while a calibration is running
static uint16_t s_calCount = 0;
static float   s_calSumRe = 0, s_calSumIm = 0;
static const uint16_t CAL_BLOCKS = 50;   // 2 s of data

static void calLoad()
{
  File f(InternalFS);
  if (f.open(CAL_FILE, FILE_O_READ)) {
    CalData d;
    if (f.read(&d, sizeof d) == sizeof d && d.magic == CAL_MAGIC) {
      s_kre = d.kre; s_kim = d.kim; s_calibrated = true;
    }
    f.close();
  }
}

static void calSave()
{
  InternalFS.remove(CAL_FILE);
  File f(InternalFS);
  if (f.open(CAL_FILE, FILE_O_WRITE)) {
    CalData d{ CAL_MAGIC, s_kre, s_kim };
    f.write((const uint8_t *)&d, sizeof d);
    f.close();
  }
}

// ============================================================ messaging ==
BLEUart bleuart;
BLEDis   bledis;

static void sendLine(const char *s)
{
  size_t n = strlen(s);
  if (Serial) Serial.write(s, n);
  if (Bluefruit.connected() && bleuart.notifyEnabled()) bleuart.write(s, n);
}

static void msg(const char *fmt, ...)
{
  char buf[160];
  buf[0] = '#'; buf[1] = ' ';
  va_list ap; va_start(ap, fmt);
  vsnprintf(buf + 2, sizeof buf - 3, fmt, ap);
  va_end(ap);
  strncat(buf, "\n", sizeof buf - strlen(buf) - 1);
  sendLine(buf);
}

static void printStatus()
{
  msg("BioZ  f_exc=%ld Hz  fs=%ld Hz  N=%u  out=%ld Hz",
      (long)EXC_FREQ_HZ, (long)FS_HZ, BLOCK_N, (long)(FS_HZ / BLOCK_N));
  msg("cal=%s  K=%ld%+ldj (x1e6)  dropped=%lu",
      s_calibrated ? "yes" : "no (raw ratio)",
      (long)(s_kre * 1e6f), (long)(s_kim * 1e6f), (unsigned long)s_dropped);
  msg("H,ms,VI_uV,VQ_uV,II_uV,IQ_uV,R_mOhm,X_mOhm,flags");
}

static void handleCommand(char *cmd)
{
  while (*cmd == ' ') cmd++;
  if (!strncasecmp(cmd, "CAL", 3)) {
    float r = atof(cmd + 3);
    if (r <= 0) { msg("usage: CAL <ohms>"); return; }
    s_calSumRe = s_calSumIm = 0; s_calCount = 0; s_calTarget = r;
    msg("calibrating against %ld mOhm, hold still...", (long)(r * 1000));
  } else if (!strncasecmp(cmd, "CLR", 3)) {
    s_kre = 1; s_kim = 0; s_calibrated = false;
    InternalFS.remove(CAL_FILE);
    msg("calibration cleared");
  } else if (!strncasecmp(cmd, "RAW", 3)) {
    s_rawRequest = true;
  } else if (cmd[0] == '?') {
    printStatus();
  } else if (cmd[0]) {
    msg("unknown command: %s", cmd);
  }
}

static void pollInput(Stream &in, char *line, uint8_t &len)
{
  while (in.available()) {
    char c = in.read();
    if (c == '\r' || c == '\n') {
      line[len] = 0;
      if (len) handleCommand(line);
      len = 0;
    } else if (len < 39) {
      line[len++] = c;
    }
  }
}

static void bleStart()
{
  Bluefruit.configPrphBandwidth(BANDWIDTH_MAX);   // big MTU / more packets per event
  Bluefruit.begin();
  Bluefruit.setTxPower(4);
  Bluefruit.setName(BLE_NAME);
  Bluefruit.Periph.setConnInterval(12, 24);        // 15..30 ms

  bledis.setManufacturer("UoM IP");
  bledis.setModel("BioZ Main_PCB_V3");
  bledis.begin();
  bleuart.begin();

  Bluefruit.Advertising.addFlags(BLE_GAP_ADV_FLAGS_LE_ONLY_GENERAL_DISC_MODE);
  Bluefruit.Advertising.addTxPower();
  Bluefruit.Advertising.addService(bleuart);
  Bluefruit.ScanResponse.addName();
  Bluefruit.Advertising.restartOnDisconnect(true);
  Bluefruit.Advertising.setInterval(32, 244);
  Bluefruit.Advertising.setFastTimeout(30);
  Bluefruit.Advertising.start(0);
}

// ========================================================= Arduino hooks ==
void setup()
{
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && (millis() - t0) < 2000) delay(10);

  pinMode(PIN_FSYNC, OUTPUT); digitalWrite(PIN_FSYNC, HIGH);
  pinMode(PIN_SCLK,  OUTPUT); digitalWrite(PIN_SCLK,  HIGH);
  pinMode(PIN_SDATA, OUTPUT); digitalWrite(PIN_SDATA, LOW);

  InternalFS.begin();
  calLoad();

  bleStart();
  sd_clock_hfclk_request();          // keep the 32 MHz crystal on: MCLK and the
  uint32_t running = 0;              // sample clock then share a stable source
  for (int i = 0; i < 100 && !running; ++i) { sd_clock_hfclk_is_running(&running); delay(1); }

  mclkStart();
  delay(1);
  uint32_t fw = ad9833Start(EXC_FREQ_HZ);
  delay(5);
  samplerStart();

  msg("AD9833 FREQ word 0x%lX, HFXO %s", (unsigned long)fw, running ? "on" : "NOT running");
  printStatus();
}

void loop()
{
  static char serLine[40], bleLine[40];
  static uint8_t serLen = 0, bleLen = 0;
  pollInput(Serial, serLine, serLen);
  pollInput(bleuart, bleLine, bleLen);

  if (s_rawReady && Serial) {            // USB only: 1600 lines is too much for BLE
    Serial.println(F("# RAW begin (A0,A1 counts)"));
    for (uint16_t n = 0; n < BLOCK_N; ++n) {
      Serial.print(s_raw[2 * n]); Serial.print(','); Serial.println(s_raw[2 * n + 1]);
    }
    Serial.println(F("# RAW end"));
    s_rawReady = false;
  }

  while (s_rqTail != s_rqHead) {
    Result r;
    noInterrupts();
    r.ms = s_rq[s_rqTail].ms;
    r.vi = s_rq[s_rqTail].vi; r.vq = s_rq[s_rqTail].vq;
    r.ii = s_rq[s_rqTail].ii; r.iq = s_rq[s_rqTail].iq;
    r.clipV = s_rq[s_rqTail].clipV; r.clipI = s_rq[s_rqTail].clipI;
    s_rqTail = (s_rqTail + 1) % RQ_LEN;
    interrupts();

    // Z_raw = V / I  (complex)
    float den = r.ii * r.ii + r.iq * r.iq;
    float zr = 0, zi = 0;
    if (den > 1e-6f) {
      zr = (r.vi * r.ii + r.vq * r.iq) / den;
      zi = (r.vq * r.ii - r.vi * r.iq) / den;
    }

    if (s_calTarget > 0) {
      s_calSumRe += zr; s_calSumIm += zi;
      if (++s_calCount >= CAL_BLOCKS) {
        float ar = s_calSumRe / s_calCount, ai = s_calSumIm / s_calCount;
        float m = ar * ar + ai * ai;
        if (m > 1e-12f) {
          // K = R_known / Z_raw_avg
          s_kre =  s_calTarget * ar / m;
          s_kim = -s_calTarget * ai / m;
          s_calibrated = true;
          calSave();
          msg("calibration done, saved");
        } else {
          msg("calibration FAILED: no current signal");
        }
        s_calTarget = 0;
        printStatus();
      }
    }

    // Z = K * Z_raw
    float R = s_kre * zr - s_kim * zi;
    float X = s_kre * zi + s_kim * zr;

    uint8_t flags = (s_calibrated ? 1 : 0) | (r.clipV ? 2 : 0) | (r.clipI ? 4 : 0);
    char line[128];
    snprintf(line, sizeof line, "D,%lu,%ld,%ld,%ld,%ld,%ld,%ld,%u\n",
             (unsigned long)r.ms,
             (long)(r.vi * ADC_UV_PER_LSB), (long)(r.vq * ADC_UV_PER_LSB),
             (long)(r.ii * ADC_UV_PER_LSB), (long)(r.iq * ADC_UV_PER_LSB),
             (long)(R * 1000.0f), (long)(X * 1000.0f), flags);
    sendLine(line);
  }
  delay(2);
}
