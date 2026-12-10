"""Builds docs/BioZ_Technical_Report.pdf  (run make_figures.py first).

    python build_report.py
"""
import os
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer,
                                Table, TableStyle, Image, PageBreak, Preformatted,
                                KeepTogether, NextPageTemplate)
from reportlab.platypus.tableofcontents import TableOfContents

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
OUT = os.path.join(HERE, "BioZ_Technical_Report.pdf")

# ------------------------------------------------------------------ fonts --
F = "C:/Windows/Fonts/"
pdfmetrics.registerFont(TTFont("Arial", F + "arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-B", F + "arialbd.ttf"))
pdfmetrics.registerFont(TTFont("Arial-I", F + "ariali.ttf"))
pdfmetrics.registerFont(TTFont("Arial-BI", F + "arialbi.ttf"))
pdfmetrics.registerFont(TTFont("Consolas", F + "consola.ttf"))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-B", italic="Arial-I", boldItalic="Arial-BI")

NAVY = colors.HexColor("#17324d"); BLUE = colors.HexColor("#1f6fbf")
LBLUE = colors.HexColor("#dcebf9"); XLBLUE = colors.HexColor("#eef5fc")
LINE = colors.HexColor("#b9d5f0"); GREY = colors.HexColor("#5b7690")

# ----------------------------------------------------------------- styles --
S = {}
S["body"] = ParagraphStyle("body", fontName="Arial", fontSize=9.6, leading=13.6, textColor=NAVY,
                           alignment=TA_JUSTIFY, spaceAfter=5)
S["h1"] = ParagraphStyle("h1", fontName="Arial-B", fontSize=17, leading=21, textColor=BLUE,
                         spaceBefore=4, spaceAfter=8)
S["h1nt"] = ParagraphStyle("h1nt", parent=S["h1"])
S["h2"] = ParagraphStyle("h2", fontName="Arial-B", fontSize=12, leading=15, textColor=NAVY,
                         spaceBefore=10, spaceAfter=4)
S["h3"] = ParagraphStyle("h3", fontName="Arial-B", fontSize=10, leading=13, textColor=BLUE,
                         spaceBefore=6, spaceAfter=2)
S["bullet"] = ParagraphStyle("bullet", parent=S["body"], leftIndent=14, bulletIndent=4, spaceAfter=2)
S["step"] = ParagraphStyle("step", parent=S["body"], leftIndent=20, bulletIndent=2, spaceAfter=3)
S["eq"] = ParagraphStyle("eq", fontName="Arial-I", fontSize=10, leading=15, textColor=NAVY,
                         alignment=TA_CENTER, spaceBefore=3, spaceAfter=6)
S["cap"] = ParagraphStyle("cap", fontName="Arial-I", fontSize=8.3, leading=11, textColor=GREY,
                          alignment=TA_CENTER, spaceBefore=2, spaceAfter=10)
S["cell"] = ParagraphStyle("cell", fontName="Arial", fontSize=8.4, leading=10.8, textColor=NAVY)
S["cellb"] = ParagraphStyle("cellb", parent=S["cell"], fontName="Arial-B")
S["code"] = ParagraphStyle("code", fontName="Consolas", fontSize=7.6, leading=9.6, textColor=NAVY,
                           backColor=XLBLUE, borderColor=LINE, borderWidth=0.6, borderPadding=6,
                           leftIndent=6, rightIndent=6, spaceBefore=4, spaceAfter=10)
S["note"] = ParagraphStyle("note", parent=S["body"], backColor=XLBLUE, borderColor=LINE, borderWidth=0.6,
                           borderPadding=7, leftIndent=7, rightIndent=7, spaceBefore=6, spaceAfter=10)
S["title"] = ParagraphStyle("title", fontName="Arial-B", fontSize=26, leading=32, textColor=NAVY)
S["subtitle"] = ParagraphStyle("subtitle", fontName="Arial", fontSize=13, leading=18, textColor=BLUE)
S["toc1"] = ParagraphStyle("toc1", fontName="Arial-B", fontSize=10, leading=15, textColor=NAVY, leftIndent=6)
S["toc2"] = ParagraphStyle("toc2", fontName="Arial", fontSize=9, leading=12.5, textColor=NAVY, leftIndent=22)

story = []
def P(t, s="body"): story.append(Paragraph(t, S[s]))
def H1(t): story.append(Paragraph(t, S["h1"]))
def H2(t): story.append(Paragraph(t, S["h2"]))
def H3(t): story.append(Paragraph(t, S["h3"]))
def B(items, style="bullet"):
    for it in items: story.append(Paragraph(it, S[style], bulletText="•"))
def STEPS(items):
    for i, it in enumerate(items, 1): story.append(Paragraph(it, S["step"], bulletText=f"{i}."))
def EQ(t): story.append(Paragraph(t, S["eq"]))
def NOTE(t): story.append(Paragraph(t, S["note"]))
def CODE(t): story.append(Preformatted(t.strip("\n"), S["code"]))
def FIGURE(name, caption, width=170 * mm):
    from reportlab.lib.utils import ImageReader
    path = os.path.join(FIG, name)
    iw, ih = ImageReader(path).getSize()
    story.append(KeepTogether([Image(path, width=width, height=width * ih / iw),
                               Paragraph(caption, S["cap"])]))
def TABLE(rows, widths, header=True):
    data = [[Paragraph(str(c), S["cellb"] if (header and r == 0) else S["cell"]) for c in row]
            for r, row in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.5, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
          ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
    if header: st.append(("BACKGROUND", (0, 0), (-1, 0), LBLUE))
    for r in range(1 if header else 0, len(rows)):
        if r % 2 == 0: st.append(("BACKGROUND", (0, r), (-1, r), XLBLUE))
    t.setStyle(TableStyle(st))
    story.append(KeepTogether([t]) if len(rows) <= 14 else t); story.append(Spacer(1, 8))

# ================================================================ content ==
# ---- title page
story.append(Spacer(1, 45 * mm))
P("Thoracic Bio-Impedance and Respiratory Rate System", "title")
story.append(Spacer(1, 6))
P("Firmware, digital lock-in demodulation, Bluetooth transmission and the laptop viewer: "
  "theory and step-by-step operation of the code", "subtitle")
story.append(Spacer(1, 14 * mm))
TABLE([["Hardware", "Main_PCB_V3: Seeed XIAO nRF52840 (U10), AD9833 DDS (U9), INA128 / LMP7701 sense amplifiers"],
       ["Firmware", "src/bioz/main.cpp (PlatformIO environment <i>bioz</i>)"],
       ["Viewer", "viewer/index.html (single-page Web Bluetooth application)"],
       ["Test setup", "Fluke ProSim 8 patient simulator, respiration 20 breaths/min"],
       ["Date", "20 November 2026"]], [32, 138], header=False)
story.append(Spacer(1, 10 * mm))
NOTE("<b>How to read this document.</b> Chapter 1 gives the whole system on one page. Chapter 2 lists the "
     "hardware connections the code depends on. Chapters 3 to 6 follow a measurement from the moment the "
     "board powers up to the number shown on the laptop: firmware start-up and sampling (3), the lock-in "
     "demodulation theory (4), the Bluetooth link (5) and the viewer, including the respiratory-rate "
     "algorithm (6). Chapter 7 lists what was measured to verify each stage, and chapter 8 the known limits.")
story.append(NextPageTemplate("main"))
story.append(PageBreak())

# ---- contents
story.append(Paragraph("Contents", S["h1nt"]))
toc = TableOfContents()
toc.levelStyles = [S["toc1"], S["toc2"]]
story.append(toc)
story.append(PageBreak())

# ================================================================ 1 ==
H1("1  System overview")
H2("1.1  What the system does")
P("The device measures the electrical impedance of the chest (thoracic bio-impedance) at 50 kHz and "
  "derives the respiratory rate from it. Breathing changes the amount of air in the lungs and therefore "
  "the impedance between electrodes on the chest by a fraction of a percent; tracking that small, slow "
  "change gives the breathing waveform and its rate.")
P("A small, known 50 kHz current is injected through the body. Two signals are measured: the voltage "
  "that develops across the body and the current that actually flows. Their complex ratio is the "
  "impedance <i>Z = V / I = R + jX</i>, where <i>R</i> (resistance) is plotted on the X axis and <i>X</i> "
  "(reactance) on the Y axis of an impedance plane.")
H2("1.2  Architecture")
FIGURE("fig_system.png", "Figure 1. Signal and data flow. Blue boxes are hardware blocks or code modules; "
       "arrows show the direction of the signal or data.")
P("The work is split so that each part does what it is good at:")
B(["<b>Analog front end</b> (PCB): generates the excitation, injects the current and amplifies the two "
   "sense signals into the 0 to 3.6 V range of the microcontroller's ADC.",
   "<b>Microcontroller firmware</b> (XIAO nRF52840): clocks the AD9833, samples both sense signals, "
   "demodulates them into in-phase and quadrature components (the four lock-in signals), computes R and X "
   "and streams the results over Bluetooth Low Energy (BLE) 25 times per second.",
   "<b>Laptop viewer</b> (web page in Chrome or Edge): receives the stream, displays R, X, |Z| and phase, "
   "and estimates the respiratory rate from the last 32 seconds of data."])
H2("1.3  Key parameters")
TABLE([["Parameter", "Value", "Where it is set"],
       ["Excitation frequency", "50 kHz (actual 49 999.997 Hz), sine, ~0.6 Vpp", "EXC_FREQ_HZ, AD9833 FREQ0"],
       ["AD9833 master clock", "4 MHz, generated by the MCU", "PWM3, PWM_COUNTERTOP = 4"],
       ["Sample rate", "40 kHz per channel, A0 and A1", "TIMER4, TIMER_TICKS = 400"],
       ["Lock-in block length", "N = 1600 samples = 40 ms", "BLOCK_N"],
       ["Output rate", "25 results per second", "fs / N"],
       ["ADC", "12 bit, 0 to 3.6 V, 0.88 mV per step", "SAADC, gain 1/6, 0.6 V reference"],
       ["Radio link", "BLE, Nordic UART Service, MTU 247", "bleStart()"],
       ["Respiratory window", "last 32 s, updated every 1 s, 6 to 60 br/min", "viewer: RR_WINDOW_S"]],
      [42, 70, 58])
H2("1.4  Software and technologies used")
TABLE([["Layer", "Technology", "Role"],
       ["Build system", "PlatformIO, platform fork <i>maxgerhardt/platform-nordicnrf52</i>",
        "Compiles and flashes the firmware; provides the XIAO nRF52840 board definition"],
       ["Arduino core", "Seeed / Adafruit nRF52 core", "setup()/loop(), pin mapping, Serial, timing functions"],
       ["Real-time OS", "FreeRTOS (inside the core)", "Runs loop() as a task next to the BLE and USB tasks"],
       ["BLE stack", "Nordic SoftDevice S140 + Adafruit Bluefruit library",
        "Advertising, connection, GATT server, Nordic UART Service"],
       ["USB", "Adafruit TinyUSB (CDC class)", "USB serial port for debugging and commands"],
       ["Storage", "LittleFS on internal flash (InternalFS)", "Keeps the calibration constant across resets"],
       ["Peripherals", "Direct register access via nRF MDK / nrfx headers",
        "PWM3, TIMER4, PPI, SAADC with EasyDMA"],
       ["Viewer", "HTML5 + JavaScript, Web Bluetooth API, Canvas 2D",
        "One self-contained file, no external libraries, works offline"]],
      [26, 62, 82])
story.append(PageBreak())

# ================================================================ 2 ==
H1("2  Hardware interface used by the code")
P("The firmware drives the board's peripherals directly, so it depends on the exact wiring. The pin "
  "assignment below was taken from the netlist of the Main_PCB_V3 schematic (sheet MCU, U10 = XIAO).")
TABLE([["XIAO pin", "nRF52840 pin", "Net", "Connected to", "Used as"],
       ["D7", "P1.12", "MCLK", "AD9833 pin 5", "PWM3 output, 4 MHz clock"],
       ["D8", "P1.13", "SCK", "AD9833 pin 7 (SCLK)", "bit-banged serial clock"],
       ["D9", "P1.14", "FSYNC", "AD9833 pin 8", "frame sync (active low)"],
       ["D10", "P1.15", "MOSI", "AD9833 pin 6 (SDATA)", "serial data"],
       ["D0 / A0", "P0.02 (AIN0)", "INA_Vout", "LMP7701 (U7) output", "voltage sense, SAADC channel 0"],
       ["D1 / A1", "P0.03 (AIN1)", "INA_Iout", "INA128 (U4) output", "current sense, SAADC channel 1"],
       ["D3", "P0.29", "D3", "SW2 + 10 kΩ pull-up", "button (bring-up test only)"]],
      [18, 26, 22, 44, 60])
B(["The AD9833 is <b>write-only</b>: it has no data output pin and no ID register, so the firmware can "
   "never read it back. Correct operation is confirmed only by its output signal (bring-up test, chapter 7).",
   "The AD9833 output (control_signal) is AC-coupled into the current injector. Both sense amplifiers are "
   "referenced to 1.65 V, so with no signal A0 and A1 sit near mid-scale and the 50 kHz component rides on "
   "that DC level.",
   "The analog stages run from the ±3.3 V rails. The negative rail comes from U2 (LM27762), which is "
   "powered from the battery: with USB power only, the front end is off and A0/A1 carry only noise."])
story.append(PageBreak())

# ================================================================ 3 ==
H1("3  Microcontroller firmware")
H2("3.1  Project structure")
P("The PlatformIO project contains two independent firmwares, selected by environment:")
TABLE([["Environment", "Source", "Purpose"],
       ["bioz (default)", "src/bioz/main.cpp", "Impedance measurement, lock-in, BLE streaming"],
       ["bringup", "src/bringup/main.cpp", "AD9833 bring-up and detection test (clock, lines, output)"]],
      [32, 50, 88])
CODE("""
pio run -e bioz    -t upload      # build and flash the measurement firmware
pio run -e bringup -t upload      # build and flash the bring-up test
""")
H2("3.2  Start-up sequence: what setup() does, step by step")
P("Everything below runs once after reset or power-up. The order matters: the AD9833 must have a clock "
  "before it is programmed, and the sampling clock must come from the same crystal as that clock.")
STEPS([
    "<b>USB serial.</b> <font face='Consolas'>Serial.begin(115200)</font> starts the USB CDC port "
    "(TinyUSB). The code waits up to 2 s for a terminal so the first messages are not lost, then "
    "continues regardless.",
    "<b>Serial-interface idle state.</b> FSYNC is set high (no frame in progress), SCLK high (the AD9833 "
    "requires SCLK high when FSYNC falls) and SDATA low.",
    "<b>Calibration from flash.</b> <font face='Consolas'>InternalFS.begin()</font> mounts the LittleFS "
    "file system; <font face='Consolas'>calLoad()</font> reads <i>/bioz_cal.bin</i>. If the file exists "
    "and starts with the marker 0xB102CA01, the stored complex constant K is used; otherwise K = 1 "
    "(uncalibrated).",
    "<b>Bluetooth.</b> <font face='Consolas'>bleStart()</font> enables the SoftDevice and starts "
    "advertising as <i>BioZ-XIAO</i> (details in chapter 5).",
    "<b>Crystal oscillator.</b> <font face='Consolas'>sd_clock_hfclk_request()</font> asks the "
    "SoftDevice to keep the 32 MHz crystal running permanently. Without this the 16 MHz system clock "
    "would switch between the RC oscillator (±1.5 %) and the crystal whenever the radio is used.",
    "<b>AD9833 clock.</b> <font face='Consolas'>mclkStart()</font> starts PWM3 to output 4 MHz on D7.",
    "<b>AD9833 programming.</b> <font face='Consolas'>ad9833Start(50000)</font> writes the frequency "
    "and phase registers and releases reset; the 50 kHz sine appears at the AD9833 output.",
    "<b>Sampling engine.</b> <font face='Consolas'>samplerStart()</font> configures the SAADC, the two "
    "PPI channels and TIMER4, then starts them. From here on, sampling runs in hardware.",
    "<b>Status.</b> The frequency word, crystal status and the column header of the data lines are "
    "printed (lines starting with #)."])

H2("3.3  Generating the AD9833 clock with PWM3")
P("The AD9833 needs a master clock (MCLK) from which it builds the sine wave. Instead of a separate "
  "oscillator, the nRF52840's PWM peripheral generates it. The PWM counter runs at 16 MHz and counts "
  "0 to COUNTERTOP = 4, so its period is 4 / 16 MHz = 250 ns, i.e. 4 MHz. The compare value is 2, giving a "
  "50 % duty cycle. A one-value sequence is loaded through EasyDMA; when it ends, the PWM keeps repeating "
  "the last value, so the clock runs forever without any CPU involvement.")
NOTE("<b>Why the clock source matters.</b> PWM3 (the AD9833 clock) and TIMER4 (the ADC sampling clock) are "
     "both derived from the same 16 MHz system clock. The excitation frequency and the sample rate are "
     "therefore locked together in a fixed ratio, which the demodulation in chapter 4 relies on.")

H2("3.4  Programming the AD9833")
P("<b>Serial protocol.</b> Each write is one 16-bit word. FSYNC is pulled low to start a frame, the 16 bits "
  "are shifted out most significant bit first, and the AD9833 latches each bit on the <i>falling</i> edge "
  "of SCLK. SCLK idles high. The protocol is generated in software (bit-banging) in "
  "<font face='Consolas'>ad9833Write()</font> because on this board FSYNC is on D9, which the core "
  "reserves as the hardware SPI data-in pin. Every delay is 1 µs, far longer than the datasheet minimums "
  "(5 to 25 ns).")
P("<b>Frequency word.</b> The AD9833 contains a 28-bit phase accumulator that advances by the frequency "
  "word FW on every MCLK cycle. The output frequency is:")
EQ("f<sub>out</sub> = FW · f<sub>MCLK</sub> / 2<super>28</super>     →     "
   "FW = round(50 000 · 2<super>28</super> / 4 000 000) = 3 355 443 = 0x333333")
P("This gives f<sub>out</sub> = 49 999.997 Hz. The step size is 4 MHz / 2<super>28</super> = 0.0149 Hz, "
  "so exactly 50 kHz is not representable; chapter 4.8 shows why the 0.003 Hz difference does not matter.")
P("<b>Write sequence</b> (datasheet initialisation flow, Figure 27):")
TABLE([["#", "Word", "Meaning"],
       ["1", "0x2100", "Control: B28 = 1 (28-bit writes in two parts), RESET = 1 (output held at mid-scale)"],
       ["2-3", "0x4000 | FW[13:0], 0x4000 | FW[27:14]", "FREQ0 register, lower then upper 14 bits"],
       ["4-5", "0x8000 | FW[13:0], 0x8000 | FW[27:14]", "FREQ1 register (same value, unused)"],
       ["6-7", "0xC000, 0xE000", "PHASE0 = 0, PHASE1 = 0"],
       ["8", "0x2000", "Control: RESET = 0, sine output, FREQ0 and PHASE0 selected: output starts"]],
      [10, 62, 98])

H2("3.5  The sampling engine: TIMER4, PPI, SAADC and EasyDMA")
P("Sampling 2 × 40 000 values per second with the CPU would leave little time for anything else and "
  "would make the sample timing depend on interrupts and the BLE stack. Instead, the nRF52840's "
  "<b>Programmable Peripheral Interconnect (PPI)</b> connects hardware events directly to hardware tasks, "
  "and <b>EasyDMA</b> writes the results straight into RAM. The CPU is involved only once per 40 ms block.")
TABLE([["Peripheral", "Configuration", "Effect"],
       ["TIMER4", "16 MHz, CC[0] = 400, short COMPARE0 → CLEAR",
        "Generates a COMPARE event every 25 µs (40 kHz), exactly periodic"],
       ["PPI channel 10", "TIMER4 EVENTS_COMPARE[0] → SAADC TASKS_SAMPLE",
        "Every timer event triggers one scan of both ADC channels"],
       ["SAADC", "12 bit, gain 1/6, internal 0.6 V reference, TACQ 3 µs, single-ended, CH0 = AIN0, CH1 = AIN1",
        "Each scan converts A0 then A1 (about 10 µs) and stores two 16-bit results"],
       ["EasyDMA", "RESULT.PTR = buffer, MAXCNT = 3200", "Results are written to RAM; after 1600 scans the END event fires"],
       ["PPI channel 11", "SAADC EVENTS_END → SAADC TASKS_START", "The next buffer starts immediately: no gap between blocks"],
       ["Interrupt", "SAADC_IRQn, priority 3, on END and STARTED", "Runs the lock-in once per block (every 40 ms)"]],
      [24, 70, 76])
P("The PPI channels are assigned through <font face='Consolas'>sd_ppi_channel_assign()</font>, because "
  "while the SoftDevice is running it owns the PPI registers. Channels 17 to 31 are reserved by the "
  "SoftDevice; 10 and 11 are free. Interrupt priority 3 is the highest the application may use; levels 0, "
  "1 and 4 belong to the SoftDevice, so the radio timing is never disturbed by the lock-in.")
H3("Double buffering")
P("Two RAM buffers <font face='Consolas'>s_buf[2][3200]</font> alternate. While the DMA fills one, the "
  "other is processed. The nRF52 SAADC latches the buffer address when a conversion run starts, which "
  "makes the hand-over race-free:")
STEPS(["<b>START</b> (first time by software, afterwards by PPI channel 11) begins filling buffer <i>a</i>; "
       "the hardware raises the <b>STARTED</b> event once it has latched the address.",
       "The interrupt sees STARTED and writes the address of the other buffer <i>b</i> into RESULT.PTR. "
       "This does not affect the run in progress; it is used by the next START.",
       "After 1600 scans buffer <i>a</i> is full: <b>END</b> fires. Through PPI, END immediately triggers "
       "START, so buffer <i>b</i> begins filling with no lost samples.",
       "The interrupt sees END, marks buffer <i>a</i> as done, swaps the index and demodulates buffer "
       "<i>a</i> (section 3.6). Buffer <i>a</i> will not be overwritten for another 40 ms."])
CODE("""
extern "C" void SAADC_IRQHandler(void) {
  if (NRF_SAADC->EVENTS_END) {               // a block has been filled
    NRF_SAADC->EVENTS_END = 0;
    uint8_t done = s_active;  s_active ^= 1;
    demodulate(s_buf[done]);                 // lock-in on the finished block
  }
  if (NRF_SAADC->EVENTS_STARTED) {           // DMA latched PTR -> queue the next buffer
    NRF_SAADC->EVENTS_STARTED = 0;
    NRF_SAADC->RESULT.PTR = (uint32_t)s_buf[s_active ^ 1];
  }
}
""")
H2("3.6  Lock-in inside the interrupt")
P("<font face='Consolas'>demodulate()</font> walks through the 1600 sample pairs of the finished block. "
  "For each sample it multiplies the A0 (voltage) and A1 (current) values by the two reference values for "
  "that position (n mod 4) and adds them to four accumulators. It also records the minimum and maximum of "
  "each channel to detect clipping. The theory behind this loop is chapter 4.")
CODE("""
static const int8_t refI[4] = { 1,  0, -1, 0 };    // cos(pi n / 2)
static const int8_t refQ[4] = { 0, -1,  0, 1 };    // -sin(pi n / 2)
for (uint16_t n = 0; n < BLOCK_N; ++n) {
  int16_t v = b[2*n];  int16_t i = b[2*n + 1];       // interleaved A0, A1
  uint8_t k = n & 3;
  vi += refI[k] * v;  vq += refQ[k] * v;               // voltage: in-phase, quadrature
  ii += refI[k] * i;  iq += refQ[k] * i;               // current: in-phase, quadrature
}
r.vi = vi * 2.0f / BLOCK_N;  ...                       // scale to amplitude in ADC counts
""")
P("The four results, a time stamp and two clipping flags are put into a 16-entry ring queue. The "
  "interrupt is the only producer and <font face='Consolas'>loop()</font> the only consumer, so the "
  "queue needs no locks; <font face='Consolas'>loop()</font> briefly disables interrupts only while it "
  "copies one entry. If the queue were ever full, the block would be counted in "
  "<i>dropped</i> (reported by the ? command); in all tests it stayed at 0.")
P("<b>Cost.</b> The loop uses integer additions only (the reference values are ±1 or 0), so one block "
  "takes a fraction of a millisecond of CPU time every 40 ms.")

H2("3.7  The main loop: from four signals to an impedance line")
P("<font face='Consolas'>loop()</font> runs as a FreeRTOS task. Each pass does the following:")
STEPS(["<b>Commands.</b> <font face='Consolas'>pollInput()</font> reads characters from USB serial and "
       "from the BLE UART, assembles them into lines and passes complete lines to "
       "<font face='Consolas'>handleCommand()</font> (section 3.9).",
       "<b>Raw dump.</b> If a RAW command is pending and a block has been copied, its 1600 sample pairs are "
       "printed to USB serial (for diagnostics only).",
       "<b>Results.</b> For every entry in the queue:"
       "<br/>a) compute the complex ratio <i>Z<sub>raw</sub> = V / I</i> from the four signals (equation below);"
       "<br/>b) if a calibration is running, add <i>Z<sub>raw</sub></i> to the running sum (section 3.8);"
       "<br/>c) apply the calibration constant: <i>Z = K · Z<sub>raw</sub></i>, so <i>R = Re Z</i>, <i>X = Im Z</i>;"
       "<br/>d) format the data line and send it to USB and BLE (chapter 5).",
       "A 2 ms <font face='Consolas'>delay()</font> yields the CPU to the BLE and USB tasks."])
EQ("Z<sub>raw</sub> = (V<sub>I</sub> + jV<sub>Q</sub>) / (I<sub>I</sub> + jI<sub>Q</sub>) = "
   "[ (V<sub>I</sub>I<sub>I</sub> + V<sub>Q</sub>I<sub>Q</sub>) + j(V<sub>Q</sub>I<sub>I</sub> − V<sub>I</sub>I<sub>Q</sub>) ] "
   "/ (I<sub>I</sub><super>2</super> + I<sub>Q</sub><super>2</super>)")
H2("3.8  Calibration")
P("The two sense paths have different gains and phase shifts, and the ADC samples A1 about 5 µs after A0. "
  "All of these are fixed, so they combine into one complex factor that relates the raw ratio to the true "
  "impedance. With a known resistor R<sub>known</sub> in place of the body, the command "
  "<font face='Consolas'>CAL &lt;ohms&gt;</font> averages <i>Z<sub>raw</sub></i> over 50 blocks (2 s) and computes:")
EQ("K = R<sub>known</sub> / mean(Z<sub>raw</sub>)        (complex)")
P("K is stored in flash and applied to every later result, so <i>R</i> and <i>X</i> are reported in ohms. "
  "<font face='Consolas'>CLR</font> deletes it. Until calibrated, K = 1 and the viewer shows the values as "
  "\"(raw)\". The calibration was checked in simulation: with arbitrary path gains, phases and the 5 µs "
  "skew, a 1 kΩ calibration recovered a test impedance of 100 Ω at −20° to better than 0.001 %.")
H2("3.9  Command interface")
TABLE([["Command", "Action"],
       ["CAL &lt;ohms&gt;", "Calibrate against a known resistor (2 s average); saves K to flash"],
       ["CLR", "Delete the calibration (K = 1)"],
       ["?", "Print status: frequencies, block size, calibration constant, dropped blocks, column header"],
       ["RAW", "Print one block of 1600 raw A0, A1 sample pairs (USB serial only)"]],
      [32, 138])
story.append(PageBreak())

# ================================================================ 4 ==
H1("4  Demodulation theory: the digital lock-in")
H2("4.1  The lock-in principle")
P("A lock-in amplifier extracts the amplitude and phase of a signal at one known frequency, even when it "
  "is much smaller than the noise around it. For a signal <i>x(t) = A cos(ωt + φ)</i> it does three things:")
STEPS(["multiply the signal by a reference <i>cos ωt</i> (in-phase channel),",
       "multiply it by a reference shifted by 90°, <i>sin ωt</i> (quadrature channel),",
       "low-pass filter both products."])
EQ("A cos(ωt + φ) · cos ωt  =  ½A cos φ  +  ½A cos(2ωt + φ)")
P("The first term is constant and is kept; the second is at twice the frequency and is removed by the "
  "filter. The two outputs are <i>I = A cos φ</i> and <i>Q = A sin φ</i>, from which")
EQ("amplitude = √(I<super>2</super> + Q<super>2</super>),        phase = atan2(Q, I)")
P("The firmware performs exactly these three steps on each channel. What makes the digital version "
  "simple is the choice of sample rate.")

H2("4.2  Undersampling: the 50 kHz signal appears at 10 kHz")
P("The ADC samples at f<sub>s</sub> = 40 kHz, which is below the 50 kHz signal frequency. By the sampling "
  "theorem, a sampled signal cannot be distinguished from any other frequency that differs from it by a "
  "whole multiple of f<sub>s</sub>. For the sample instants <i>t = n / f<sub>s</sub></i>:")
EQ("cos(2π · 50 kHz · n / 40 kHz)  =  cos(2πn + 2π · 10 kHz · n / 40 kHz)  =  cos(2π · 10 kHz · n / 40 kHz)")
P("The term 2πn is a whole number of turns and disappears. The samples of the 50 kHz signal are therefore "
  "identical to those of a 10 kHz signal, which is exactly <b>f<sub>s</sub> / 4</b>: four samples per "
  "cycle, each 90° further on than the previous one. This deliberate use of aliasing is called "
  "<i>bandpass sampling</i> or <i>undersampling</i>.")
FIGURE("fig_undersampling.png", "Figure 2. Samples taken every 25 µs (dots) from the 50 kHz excitation "
       "(light line) lie exactly on a 10 kHz wave (dashed). Successive samples are 90° apart.")

H2("4.3  The references become +1, 0, −1, 0")
P("With the signal at f<sub>s</sub>/4, the digital references <i>cos(2π · (f<sub>s</sub>/4) · n / "
  "f<sub>s</sub>) = cos(πn/2)</i> and <i>−sin(πn/2)</i> take only four values, repeating:")
TABLE([["n", "angle 90° · n", "ref_I = cos", "ref_Q = −sin", "sample of A cos(90°n + φ)"],
       ["0", "0°", "+1", "0", "+A cos φ"],
       ["1", "90°", "0", "−1", "−A sin φ"],
       ["2", "180°", "−1", "0", "−A cos φ"],
       ["3", "270°", "0", "+1", "+A sin φ"]],
      [12, 28, 28, 28, 74])
P("Multiplying by these values needs no multiplier and no sine table: each sample is added, subtracted "
  "or skipped. Summing the products over one group of four samples gives:")
EQ("Σ x[n] · ref_I[n]  =  A cos φ + A cos φ  =  2A cos φ")
EQ("Σ x[n] · ref_Q[n]  =  A sin φ + A sin φ  =  2A sin φ")
P("A block of N = 1600 samples contains 400 such groups, so scaling the sums by 2/N yields exactly "
  "<i>I = A cos φ</i> and <i>Q = A sin φ</i>, the same values an analog lock-in would produce.")
FIGURE("fig_references.png", "Figure 3. A sampled signal with φ = 35° (left) and its products with the two "
       "references. The averages of the products (dashed) are proportional to cos φ and sin φ.")

H2("4.4  The averaging is the low-pass filter")
P("Summing N samples and dividing by N is a moving-average (boxcar) filter that is read out once per "
  "block (an integrate-and-dump filter). Its frequency response, as a function of the distance Δf from "
  "the carrier after mixing, is the Dirichlet kernel:")
EQ("|H(Δf)| = | sin(π Δf N / f<sub>s</sub>) / ( N sin(π Δf / f<sub>s</sub>) ) |")
TABLE([["Property", "Value for f<sub>s</sub> = 40 kHz, N = 1600"],
       ["Zeros (nulls)", "every multiple of f<sub>s</sub>/N = 25 Hz"],
       ["−3 dB half-bandwidth", "≈ 0.443 · f<sub>s</sub>/N ≈ ±11 Hz around 50 kHz"],
       ["Noise-equivalent bandwidth", "f<sub>s</sub>/N = 25 Hz"],
       ["Side lobes", "−13 dB first, then falling 6 dB per octave"]],
      [55, 115])
FIGURE("fig_filter.png", "Figure 4. Effective frequency response of the lock-in around the 50 kHz carrier.")
H3("What the averaging removes, and why")
B(["<b>DC offset (the ≈1.65 V bias): exactly zero.</b> A constant D contributes "
   "D · (1 + 0 − 1 + 0) = 0 per group of four. In filter terms, mixing moves DC to 10 kHz, which is a "
   "multiple of 25 Hz and falls on a null. Slow drift of the bias is suppressed in the same way.",
   "<b>The 2ω product: exactly zero.</b> After multiplication the double-frequency term lies at "
   "f<sub>s</sub>/2: it alternates sign every sample and cancels over any even number of samples. "
   "An analog lock-in needs an RC filter here and is left with some ripple.",
   "<b>Interference at other frequencies</b> is attenuated by |H(Δf)|. Mains hum at 50 Hz ends up "
   "10 kHz away from the reference after mixing: about −61 dB.",
   "<b>Random noise</b> is averaged (next section)."])
H2("4.5  Noise reduction, verified with measurements")
P("If each sample carries independent noise with standard deviation σ, half of the reference values are "
  "zero and the other half ±1, so the variance of each output is:")
EQ("Var(I) = (2/N)<super>2</super> · σ<super>2</super> · N/2 = 2σ<super>2</super>/N      →      "
   "σ<sub>I</sub> = σ √(2/N) = 0.035 σ")
P("That is an improvement of √(N/2) ≈ 28, or 29 dB, for every 40 ms output. Measured with the analog "
  "front end unpowered (only noise present): σ = 2.8 mV per sample on A0 and 3.1 mV on A1 "
  "(Figure 5), predicting ≈ 0.1 mV on the lock-in outputs, which is what was observed (values of about "
  "±0.1 mV). With the ProSim connected the voltage amplitude was 1188 mV, an SNR of about 80 dB per "
  "output. Because the input noise spans several ADC steps it acts as dither, so averaging also resolves "
  "the amplitude well below one ADC step (0.88 mV).")
FIGURE("fig_rawnoise.png", "Figure 5. One raw block with the front end unpowered: only noise (left), and "
       "its spectrum (right). The 10 kHz bin where the 50 kHz signal would appear holds only noise.")
H2("4.6  Limits of undersampling")
P("Sampling at 40 kHz folds every frequency <i>f</i> with |f − m · 40 kHz| = 10 kHz onto the reference. "
  "The lock-in therefore also responds, with full gain, within ±11 Hz of <b>10, 30, 50, 70, 90, 110 … kHz</b>:")
B(["Noise in those narrow bands passes. Only the analog bandwidth of the amplifiers and the ADC limits it.",
   "The AD9833's third harmonic (150 kHz) folds onto 30 kHz and from there onto the 10 kHz position. "
   "Its spurious level is around −60 dBc, an error of about 0.1 %, and because it is present in both V and "
   "I it largely cancels in their ratio.",
   "A band-pass or anti-aliasing filter around 50 kHz in front of the ADC would remove these "
   "contributions; it is a candidate for the next board revision.",
   "The output rate of 25 Hz means impedance changes faster than 12.5 Hz would alias in the output stream. "
   "Breathing (0.1 to 1 Hz) and cardiac impedance changes (1 to 3 Hz) are far below that."])
H2("4.7  The four signals and the impedance")
P("Each channel's pair (I, Q) is a phasor, a complex number describing amplitude and phase of the "
  "50 kHz component: V = V<sub>I</sub> + jV<sub>Q</sub> for the voltage sense and "
  "I = I<sub>I</sub> + jI<sub>Q</sub> for the current sense. These are the four lock-in signals that are "
  "transmitted. Their ratio is the impedance (section 3.7).")
H2("4.8  What cancels in the ratio V / I")
P("Any factor that multiplies both channels in the same way divides out:")
B(["the excitation amplitude and its drift;",
   "the absolute phase of the excitation relative to the sampling grid;",
   "the frequency offset: the AD9833 runs at 49 999.997 Hz, so its alias is 0.003 Hz away from "
   "f<sub>s</sub>/4 and both phasors rotate slowly (one turn per 333 s). The rotation is identical in V and "
   "I, so Z is unaffected. Within one 40 ms block the rotation is negligible (0.04°)."])
P("What does <i>not</i> cancel are differences between the two paths (gains, phase shifts, the 5 µs "
  "sampling skew). These are fixed and are removed by the calibration constant K (section 3.8).")
H2("4.9  Measurement on the ProSim 8")
FIGURE("fig_lockin.png", "Figure 6. 40 s recorded over BLE with the ProSim 8 at 20 breaths/min: "
       "amplitudes of the two sense channels (top) and the raw impedance components (bottom).")
P("Both sense channels show the 20 breaths/min modulation (0.53 % on |V|, 0.50 % on |I|), in the same "
  "direction and by nearly the same fraction, so it cancels in V / I and R shows mainly slow drift. "
  "This indicates that with the present lead wiring the simulator's respiration resistance lies in the "
  "current-injection path but outside the pair of electrodes sensed by the voltage channel. The viewer "
  "therefore offers |V| and |I| as respiration sources (chapter 6).")
story.append(PageBreak())

# ================================================================ 5 ==
H1("5  Transmission")
H2("5.1  Bluetooth Low Energy in brief")
P("BLE devices take one of two roles. The XIAO is the <b>peripheral</b>: it advertises its presence and "
  "accepts a connection. The laptop is the <b>central</b>: it scans, connects and then exchanges data. "
  "After connection, data is organised by the <b>GATT</b> protocol into <i>services</i> that contain "
  "<i>characteristics</i>. A peripheral can push the value of a characteristic to the central with a "
  "<b>notification</b>, without being asked; this is how the stream is sent.")
H2("5.2  BLE configuration in bleStart(), step by step")
STEPS(["<font face='Consolas'>configPrphBandwidth(BANDWIDTH_MAX)</font>: reserves SoftDevice memory for a "
       "large ATT MTU (247 bytes) and several packets per connection event.",
       "<font face='Consolas'>Bluefruit.begin()</font>: enables the SoftDevice S140 (the BLE stack).",
       "Transmit power +4 dBm; device name <b>BioZ-XIAO</b>.",
       "Preferred connection interval 15 to 30 ms (12 to 24 units of 1.25 ms): the radio exchanges data with "
       "the laptop at least every 30 ms, so each 40 ms result is sent in the next event.",
       "Services: Device Information (manufacturer, model) and the <b>Nordic UART Service (NUS)</b>.",
       "Advertising: flags, TX power, NUS UUID; the name goes in the scan response. Interval 20 ms "
       "for the first 30 s, then 152.5 ms; advertising restarts automatically after a disconnect."])
TABLE([["Nordic UART Service", "UUID", "Direction / property"],
       ["Service", "6e400001-b5a3-f393-e0a9-e50e24dcca9e", "-"],
       ["TX characteristic", "6e400003-b5a3-f393-e0a9-e50e24dcca9e", "device → laptop, notify (data stream)"],
       ["RX characteristic", "6e400002-b5a3-f393-e0a9-e50e24dcca9e", "laptop → device, write (commands)"]],
      [36, 70, 64])
H2("5.3  Data format")
P("Each lock-in result becomes one line of comma-separated integers. Text was chosen so the same stream "
  "can be read in any serial terminal; integers in µV and mΩ avoid floating-point formatting on the MCU "
  "while keeping enough resolution.")
CODE("""
D,<ms>,<V_I uV>,<V_Q uV>,<I_I uV>,<I_Q uV>,<R mOhm>,<X mOhm>,<flags>\\n
D,97369,1183527,48630,319384,-21551,3678,400,0          <- example from the ProSim test
""")
TABLE([["Field", "Unit", "Meaning"],
       ["D", "-", "Line type: data"],
       ["ms", "ms", "Device time stamp (millis()) when the block finished"],
       ["V_I, V_Q", "µV", "Voltage-sense in-phase and quadrature amplitude at the ADC input"],
       ["I_I, I_Q", "µV", "Current-sense in-phase and quadrature amplitude at the ADC input"],
       ["R, X", "mΩ (calibrated) or ratio × 1000 (raw)", "Real and imaginary part of Z = K · V / I"],
       ["flags", "bits", "bit 0 = calibrated, bit 1 = A0 clipping, bit 2 = A1 clipping"]],
      [22, 48, 100])
P("Status messages start with # (for example the column header "
  "<font face='Consolas'># H,ms,VI_uV,…</font>). A line is about 45 to 55 bytes, so at 25 lines per second "
  "the stream is about 1.3 kB/s. With the negotiated MTU of 247 bytes, each line fits in a single "
  "notification. <font face='Consolas'>sendLine()</font> writes every line to USB serial (if a terminal is "
  "open) and to the NUS TX characteristic (if a central is connected and has enabled notifications).")
H2("5.4  Commands from the laptop")
P("The viewer writes text commands (section 3.9) to the RX characteristic, split into 20-byte pieces so "
  "they also work with the smallest MTU. The firmware's <font face='Consolas'>pollInput()</font> "
  "reassembles them into lines. On connecting, the viewer sends <font face='Consolas'>?</font> so the "
  "device reports its status.")
H2("5.5  Measured link performance")
TABLE([["Item", "Result"],
       ["Negotiated MTU", "247 bytes"],
       ["Data lines received", "25.0 to 25.6 per second (expected 25)"],
       ["Dropped blocks reported by the device", "0"],
       ["Command round trip (? → status lines)", "works over BLE and USB"]],
      [80, 90])
story.append(PageBreak())

# ================================================================ 6 ==
H1("6  The laptop viewer")
H2("6.1  Technology")
P("The viewer is one HTML file with embedded CSS and JavaScript and no external libraries, so it also "
  "works without an internet connection. It uses three browser features:")
B(["<b>Web Bluetooth API</b> (Chrome and Edge) to scan for, connect to and receive notifications from the "
   "device. Browsers only allow it in a secure context (a local file or localhost) and only after a user "
   "action, which is why connecting always starts with the Connect BLE button and a device chooser.",
   "<b>Canvas 2D</b> to draw the charts, redrawn on every display frame.",
   "<b>Blob URLs</b> to save the recorded CSV file."])
H2("6.2  Screen layout")
TABLE([["Area", "Content"],
       ["Header", "Connect BLE, Disconnect, Record CSV, connection status"],
       ["Tiles", "R, X, |Z|, phase (latest values) and respiratory rate with its source and peak strength"],
       ["Charts", "R and X over the last 30 s, and the band-passed respiration waveform"]],
      [30, 140])
H2("6.3  Connecting, step by step")
STEPS(["<font face='Consolas'>navigator.bluetooth.requestDevice()</font> opens the browser's device chooser, "
       "filtered to devices offering the Nordic UART Service or named BioZ*.",
       "<font face='Consolas'>device.gatt.connect()</font> opens the BLE connection; the MTU and connection "
       "interval are negotiated by the operating system.",
       "The NUS service and its TX and RX characteristics are looked up by UUID.",
       "<font face='Consolas'>tx.startNotifications()</font> enables notifications; from now on every data "
       "line triggers a <i>characteristicvaluechanged</i> event.",
       "The viewer sends <font face='Consolas'>?</font>; the status lines are written to the browser console.",
       "On disconnection (<i>gattserverdisconnected</i>) the buttons are reset; the device restarts "
       "advertising automatically."])
H2("6.4  From notification to data point")
STEPS(["<b>onText()</b>: decodes the received bytes to text (TextDecoder) and appends them to a buffer. "
       "Because a notification may contain part of a line, the buffer is split at newline characters and "
       "only complete lines are passed on.",
       "<b>onLine()</b>: lines starting with # go to the console. Lines starting with D, are split at the "
       "commas and converted: time ms → s, µV → mV, mΩ → Ω.",
       "<b>push()</b>: appends the values to arrays (t, R, X, V<sub>I</sub>, V<sub>Q</sub>, I<sub>I</sub>, "
       "I<sub>Q</sub>, flags) and removes points older than 32 s. If the device time goes backwards (the "
       "board was reset), the arrays and the respiratory-rate state are cleared.",
       "If recording is active, the raw line is also stored for the CSV file."])
H2("6.5  Rendering loop")
P("<font face='Consolas'>render()</font> is called by <font face='Consolas'>requestAnimationFrame</font>, "
  "about 60 times per second, independently of the 25 Hz data rate:")
B(["<b>Tiles:</b> latest R and X; |Z| = √(R<super>2</super> + X<super>2</super>); phase = atan2(X, R) "
   "in degrees. The unit shows Ω if flag bit 0 (calibrated) is set, otherwise \"(raw)\".",
   "<b>Respiratory rate:</b> <font face='Consolas'>updateRR()</font> runs the estimator once per second "
   "(section 6.6).",
   "<b>Charts:</b> <font face='Consolas'>drawChart()</font> scales the canvas for high-resolution displays, "
   "finds the minimum and maximum of the visible 30 s, adds 8 % margin, chooses grid steps of 1, 2 or 5 × "
   "10<super>k</super>, and draws the line."])

H2("6.6  Respiratory-rate estimation")
P("The estimator looks for the dominant periodic component between 6 and 60 breaths per minute in the "
  "last 32 s of one signal. It runs once per second.")
H3("Step 1: choose the source signal")
TABLE([["Source", "Signal"],
       ["R", "R[n]"], ["|Z|", "√(R<super>2</super> + X<super>2</super>)"],
       ["|V| sense", "√(V<sub>I</sub><super>2</super> + V<sub>Q</sub><super>2</super>)"],
       ["|I| sense", "√(I<sub>I</sub><super>2</super> + I<sub>Q</sub><super>2</super>)"],
       ["Auto (default)", "all four are evaluated; the one with the strongest valid peak (step 5) is used"]],
      [30, 140])
H3("Step 2: band-pass filter")
EQ("y[n] = MA<sub>0.5 s</sub>{x}[n] − MA<sub>10 s</sub>{x}[n]")
P("MA is a centred moving average (the window shrinks at the ends of the buffer). The 0.5 s average "
  "(about 13 samples) removes noise: its −3 dB point is about 0.9 Hz and its first null 2 Hz, while a "
  "breathing rate of 20 per minute is attenuated by only 0.4 dB. Subtracting the 10 s average (250 "
  "samples) removes drift such as electrode settling or temperature effects. The 10 s average has a null at "
  "exactly 0.1 Hz (6 per minute), so breathing from 6 per minute upward passes at full amplitude. "
  "Together they form a band-pass of roughly 0.05 to 0.9 Hz. y[n] is the curve in the Respiration chart.")
H3("Step 3: spectrum")
EQ("w[n] = 0.5 − 0.5 cos(2πn / (M−1))")
EQ("P(f) = | Σ w[n] · y[n] · e<super>−j2πf t<sub>n</sub></super> |<super>2</super>")
P("A Hann window w[n] reduces spectral leakage (side lobes at −31 dB), so remaining drift or a strong "
  "peak does not spread into other frequencies. P(f) is evaluated directly (a DFT, not an FFT) at 181 "
  "frequencies from 0.100 to 1.000 Hz in 0.005 Hz steps, using the device time stamps t<sub>n</sub>, "
  "so a lost packet or uneven arrival does not shift the result. The natural resolution of a 32 s window is "
  "1/32 Hz (1.9 per minute); the 0.005 Hz step samples the spectrum about six times more finely.")
H3("Step 4: peak and sub-step refinement")
P("The largest value P[k] is located. A parabola is fitted through the logarithm of the power at the peak "
  "and its two neighbours, a = ln P[k−1], b = ln P[k], c = ln P[k+1]:")
EQ("δ = 0.5 (a − c) / (a − 2b + c)")
EQ("f<sub>RR</sub> = f<sub>min</sub> + (k + δ) · Δf,      RR = 60 · f<sub>RR</sub>  (breaths per minute)")
P("The main lobe of a Hann window is close to a parabola on a logarithmic scale, so this places the peak "
  "between the 0.3 per minute grid points with negligible bias.")
H3("Step 5: validity check")
P("The peak strength is q = P[k] / median(P). The median is used instead of the mean because the peak "
  "itself would inflate a mean. A result is rejected if q &lt; 50, or if the peak lies at the edge of the "
  "search range (k &lt; 2 or k &gt; 178), which indicates leftover drift rather than breathing. On the "
  "ProSim recording, real breathing in |I| and |V| scored q = 130 to more than 4000; the residual drift and "
  "noise in R scored at most 35 away from the edges.")
FIGURE("fig_resp.png", "Figure 7. The estimator on the ProSim recording: |I| over the last 32 s (1), after "
       "the band-pass (2), and the normalised spectrum (3). |I| gives a peak at 20.04 br/min with q = 4299; "
       "R stays below the threshold away from the band edge and is rejected.")
H3("Step 6: display smoothing")
B(["Normal update: shown = 0.7 · shown + 0.3 · new (time constant about 2.8 s).",
   "A change of more than 3 per minute is held back until the next estimate confirms it, so a single "
   "disturbed window cannot make the display jump.",
   "After three invalid estimates in a row the tile shows \"–\" and \"no clear breathing\". Before 12 s of "
   "data it shows \"collecting…\"."])
TABLE([["Property", "Value"],
       ["First reading", "after 12 s of data"],
       ["Analysis window", "32 s, updated every second"],
       ["Response to a rate change", "about 16 s until the new rate dominates the window, plus 2 s confirmation"],
       ["Range", "6 to 60 breaths per minute"],
       ["Measured on ProSim (20 br/min)", "19.9 to 20.1 br/min"]],
      [60, 110])
H2("6.7  CSV recording")
P("Record CSV starts storing every incoming data line; pressing it again (Stop &amp; save) writes them, "
  "with a header row, into a file named <i>bioz_&lt;date-time&gt;.csv</i> that the browser downloads. The "
  "columns are the raw transmitted fields, so recordings can be re-analysed offline exactly as the viewer "
  "sees them.")
story.append(PageBreak())

# ================================================================ 7 ==
H1("7  Verification summary")
TABLE([["Stage", "Test", "Result"],
       ["AD9833 clock and interface", "Bring-up firmware: MCLK sampled, FSYNC/SCLK/SDATA driven high and low",
        "MCLK 50/50 duty; all lines OK (after fixing a pin read-back issue in the test)"],
       ["AD9833 output", "Scope at TP15 by the user", "Sine present; IC confirmed working"],
       ["Frequency word", "Firmware report", "0x333333 → 49 999.997 Hz"],
       ["Sampling and lock-in rate", "Stream timing over USB and BLE", "25 results/s, 0 dropped blocks"],
       ["Noise floor", "RAW dump, front end unpowered", "σ = 2.8 / 3.1 mV per sample; ≈ 0.1 mV after lock-in"],
       ["Demodulation maths", "Offline simulation with arbitrary gains, phase and 5 µs skew",
        "Calibrated Z matches the true value (100 Ω, −20°)"],
       ["Signal with ProSim", "40 s BLE recording",
        "|V| 1187 mV, |I| 321 mV, ±0.4 %; no clipping"],
       ["BLE link", "Python BLE client (bleak) and the viewer", "MTU 247, commands and stream working"],
       ["Respiratory rate", "Replay of the ProSim recording through the viewer code",
        "Auto / |I| / |V|: 19.9 to 20.1 br/min (truth 20); R rejected"]],
      [36, 66, 68])

# ================================================================ 8 ==
H1("8  Known limitations and next steps")
B(["<b>Respiration in R.</b> With the current ProSim lead wiring, breathing cancels in V / I. The electrodes "
   "(or the ProSim respiration lead setting) should be arranged so that the respiration resistance lies "
   "between the voltage-sense electrodes; R should then carry the breathing signal.",
   "<b>Calibration</b> has not yet been performed with a known resistor, so R and X are still raw ratios.",
   "<b>Anti-aliasing.</b> Frequencies near 10, 30, 70, 90 kHz … fold onto the measurement; an analog "
   "band-pass around 50 kHz would make the measurement more robust.",
   "<b>Breath-by-breath rate.</b> The spectral method reports an average over 32 s. Irregular breathing "
   "widens the peak and may be rejected; a time-domain method (zero crossings of y[n]) could complement it.",
   "<b>Harmonics.</b> Strongly non-sinusoidal breathing could make the second harmonic the largest peak; "
   "a check for a peak at half the frequency would guard against reporting double the rate.",
   "<b>Motion artefacts</b> cause large steps; the 10 s high-pass limits their duration, but readings can be "
   "affected for up to one window length."])

H1("Appendix A  File map")
TABLE([["File", "Content"],
       ["platformio.ini", "Board, platform and the two build environments (bioz, bringup)"],
       ["src/bioz/main.cpp", "Measurement firmware: AD9833, sampling, lock-in, calibration, BLE, commands"],
       ["src/bringup/main.cpp", "AD9833 bring-up and detection test"],
       ["viewer/index.html", "Laptop viewer: BLE connection, parsing, charts, respiratory rate, CSV"],
       ["docs/make_figures.py", "Generates the figures of this report from recorded data"],
       ["docs/build_report.py", "Generates this PDF"]],
      [45, 125])
H1("Appendix B  Function reference")
TABLE([["Function", "File", "Purpose"],
       ["mclkStart()", "main.cpp", "4 MHz clock on D7 via PWM3"],
       ["ad9833Write(), ad9833Start()", "main.cpp", "16-bit serial writes; initialisation sequence"],
       ["samplerStart()", "main.cpp", "SAADC, TIMER4 and PPI configuration and start"],
       ["SAADC_IRQHandler()", "main.cpp", "Buffer hand-over and call of the lock-in"],
       ["demodulate()", "main.cpp", "Multiplication by the references and averaging → 4 signals"],
       ["loop()", "main.cpp", "Commands, V/I division, calibration, output lines"],
       ["calLoad(), calSave()", "main.cpp", "Calibration constant in flash"],
       ["bleStart(), sendLine()", "main.cpp", "BLE set-up; output to BLE and USB"],
       ["connectBle()", "index.html", "Web Bluetooth connection and notifications"],
       ["onText(), onLine(), push()", "index.html", "Line assembly, parsing, data buffers"],
       ["respSignal(), estimateRR()", "index.html", "Band-pass filter; spectrum, peak, validity"],
       ["bestEstimate(), updateRR()", "index.html", "Auto source selection; display smoothing"],
       ["render(), drawChart()", "index.html", "Tiles and charts"]],
      [52, 24, 94])

# ================================================================ build ==
class Doc(BaseDocTemplate):
    def afterFlowable(self, f):
        if isinstance(f, Paragraph):
            st = f.style.name
            if st == "h1": self.notify("TOCEntry", (0, f.getPlainText(), self.page))
            elif st == "h2": self.notify("TOCEntry", (1, f.getPlainText(), self.page))

def on_page(c, doc):
    c.saveState()
    w, h = A4
    c.setStrokeColor(LINE); c.setLineWidth(0.7)
    c.line(18 * mm, h - 14 * mm, w - 18 * mm, h - 14 * mm)
    c.setFont("Arial", 7.5); c.setFillColor(GREY)
    c.drawString(18 * mm, h - 12 * mm, "Thoracic Bio-Impedance and Respiratory Rate System: Technical Report")
    c.line(18 * mm, 13 * mm, w - 18 * mm, 13 * mm)
    c.drawRightString(w - 18 * mm, 9 * mm, f"Page {doc.page}")
    c.restoreState()

def on_title(c, doc):
    c.saveState()
    w, h = A4
    c.setFillColor(LBLUE); c.rect(0, h - 30 * mm, w, 30 * mm, stroke=0, fill=1)
    c.setFillColor(BLUE); c.rect(0, h - 31.5 * mm, w, 1.5 * mm, stroke=0, fill=1)
    c.restoreState()

doc = Doc(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm,
          bottomMargin=18 * mm, title="Thoracic Bio-Impedance and Respiratory Rate System",
          subject="Firmware, lock-in demodulation, BLE transmission and viewer")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
doc.addPageTemplates([PageTemplate("title", [frame], onPage=on_title),
                      PageTemplate("main", [frame], onPage=on_page)])
doc.multiBuild(story)
print("written", OUT)
