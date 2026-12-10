"""Figures for the BioZ technical report.

Usage:  python make_figures.py <prosim_recording.csv> <raw_noise_dump.txt>
Writes PNGs into docs/figures/.
"""
import os, re, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
os.makedirs(OUT, exist_ok=True)

BLUE, LBLUE, NAVY, GREEN, ORANGE, INDIGO, GREY = (
    "#1f6fbf", "#dcebf9", "#17324d", "#4caf50", "#e07a2e", "#5a67d8", "#7a8ea3")
plt.rcParams.update({
    "font.family": "Arial", "font.size": 9, "axes.edgecolor": "#9fb6cc",
    "axes.labelcolor": NAVY, "xtick.color": NAVY, "ytick.color": NAVY,
    "axes.grid": True, "grid.color": "#e3edf7", "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 100,
})

def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)

def load_csv(path):
    rows = [l.strip().split(",")[1:] for l in open(path) if l.startswith("D,")]
    return np.array(rows, float)

# ------------------------------------------------------------ 1. system --
def fig_system():
    fig, ax = plt.subplots(figsize=(7.2, 3.3))
    ax.set_xlim(0, 100); ax.set_ylim(0, 46); ax.axis("off")
    def box(x, y, w, h, title, lines, fc=LBLUE):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2",
                                    fc=fc, ec=BLUE, lw=1.1))
        ax.text(x + w / 2, y + h - 2.2, title, ha="center", va="top", fontsize=8.5,
                weight="bold", color=NAVY)
        ax.text(x + w / 2, y + h - 6.4, "\n".join(lines), ha="center", va="top",
                fontsize=6.8, color=NAVY, linespacing=1.35)
    def arrow(x1, y1, x2, y2, label="", dy=1.4):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=9,
                                     color=BLUE, lw=1.1))
        if label:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, label, ha="center", fontsize=6.4, color=GREY)
    # region frames
    ax.add_patch(FancyBboxPatch((0.5, 0.5), 23, 45, boxstyle="round,pad=0,rounding_size=1.5",
                                fc="none", ec="#c8d9ea", ls="--"))
    ax.text(12, 43.5, "Analog front end (PCB)", ha="center", fontsize=7.5, color=GREY)
    ax.add_patch(FancyBboxPatch((25, 0.5), 50, 45, boxstyle="round,pad=0,rounding_size=1.5",
                                fc="none", ec="#c8d9ea", ls="--"))
    ax.text(50, 43.5, "XIAO nRF52840 firmware (src/bioz/main.cpp)", ha="center", fontsize=7.5, color=GREY)
    ax.add_patch(FancyBboxPatch((77, 0.5), 22.5, 45, boxstyle="round,pad=0,rounding_size=1.5",
                                fc="none", ec="#c8d9ea", ls="--"))
    ax.text(88.25, 43.5, "Laptop (viewer/index.html)", ha="center", fontsize=7.5, color=GREY)

    box(2.5, 28, 19, 12, "AD9833 DDS", ["50 kHz sine, ~0.6 Vpp", "MCLK 4 MHz from MCU"])
    box(2.5, 14.5, 19, 11, "Current injector", ["drives the body /", "ProSim 8"])
    box(2.5, 2, 19, 10.5, "INA128 / LMP7701", ["INA_Vout → A0", "INA_Iout → A1"])
    box(27, 28, 21, 12, "Clocks", ["PWM3: MCLK 4 MHz", "TIMER4: 40 kHz", "same 16 MHz crystal"])
    box(27, 2, 21, 23, "SAADC + EasyDMA", ["A0, A1 scan, 12 bit", "TIMER4 →PPI→ SAMPLE",
                                           "END →PPI→ START", "2 × 1600-sample buffers",
                                           "(no CPU per sample)"])
    box(51.5, 21, 21.5, 19, "Lock-in (SAADC ISR)", ["× ref_I {1,0,−1,0}", "× ref_Q {0,−1,0,1}",
                                                     "Σ over 1600 → I, Q", "4 signals / 40 ms"])
    box(51.5, 2, 21.5, 16.5, "loop()", ["Z = K · V / I", "R = Re Z, X = Im Z", "format text line",
                                         "→ BLE + USB, 25 Hz"])
    box(79, 23, 19, 17, "Web Bluetooth", ["Nordic UART service", "notifications", "line parser"])
    box(79, 2, 19, 18.5, "Viewer", ["R, X, |Z|, phase", "charts (canvas)",
                                    "band-pass + DFT", "respiratory rate"])
    arrow(12, 28, 12, 25.5, "", 0)
    arrow(12, 14.5, 12, 12.5, "", 0)
    arrow(27, 34, 21.5, 34)
    ax.text(24.2, 31.2, "MCLK", ha="center", fontsize=5.8, color=GREY)
    arrow(21.5, 7, 27, 7)
    ax.text(24.2, 4.0, "A0, A1", ha="center", fontsize=5.8, color=GREY)
    arrow(37.5, 28, 37.5, 25, "", 0)
    arrow(48, 18, 51.5, 26, "", 0)
    arrow(62, 21, 62, 18.5, "", 0)
    arrow(73, 10, 79, 30)
    ax.text(77.6, 15.5, "BLE", ha="center", fontsize=6.4, color=GREY, rotation=72)
    arrow(88.5, 23, 88.5, 20.5, "", 0)
    save(fig, "fig_system.png")

# -------------------------------------------------------- 2. undersampling --
def fig_undersampling():
    fs, f = 40e3, 50e3
    t = np.linspace(0, 200e-6, 4000)
    n = np.arange(0, 9)
    fig, ax = plt.subplots(figsize=(7.2, 2.3))
    ax.plot(t * 1e6, np.cos(2 * np.pi * f * t), color="#9fc3e8", lw=1, label="50 kHz excitation (real signal)")
    ax.plot(t * 1e6, np.cos(2 * np.pi * (f - fs) * t), color=ORANGE, lw=1.4, ls="--",
            label="10 kHz alias = fs/4 (what the samples describe)")
    ax.plot(n / fs * 1e6, np.cos(2 * np.pi * f * n / fs), "o", color=BLUE, ms=5,
            label="ADC samples every 25 µs (fs = 40 kHz)")
    for k in n:
        ax.annotate(f"n={k}", (k / fs * 1e6, np.cos(2 * np.pi * f * k / fs)),
                    textcoords="offset points", xytext=(0, 7 if np.cos(np.pi * k / 2) >= 0 else -12),
                    ha="center", fontsize=6.3, color=NAVY)
    ax.set_xlabel("time (µs)"); ax.set_ylabel("amplitude"); ax.set_ylim(-1.45, 1.45)
    ax.legend(loc="upper right", fontsize=6.6, ncol=3, frameon=False, bbox_to_anchor=(1, 1.22))
    save(fig, "fig_undersampling.png")

# ---------------------------------------------------- 3. reference products --
def fig_references():
    n = np.arange(12)
    phi = np.deg2rad(35)
    x = np.cos(np.pi * n / 2 + phi)
    rI = np.array([1, 0, -1, 0])[n % 4]; rQ = np.array([0, -1, 0, 1])[n % 4]
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.0), sharey=True)
    for ax, y, title, c in ((axs[0], x, "signal x[n] = cos(πn/2 + 35°)", BLUE),
                            (axs[1], x * rI, "x[n] · ref_I  → mean = cos 35°/2", GREEN),
                            (axs[2], x * rQ, "x[n] · ref_Q  → mean = sin 35°/2", INDIGO)):
        ax.stem(n, y, linefmt=c, markerfmt="o", basefmt=" ")
        ax.set_title(title, fontsize=7.5, color=NAVY); ax.set_xlabel("sample n")
        ax.axhline(y.mean(), color=ORANGE, lw=1, ls="--")
    axs[0].set_ylim(-1.2, 1.2)
    axs[1].text(11.3, x.dot(rI) / len(n) + 0.08, "mean", color=ORANGE, fontsize=6.5, ha="right")
    save(fig, "fig_references.png")

# ------------------------------------------------- 4. lock-in filter shape --
def fig_filter():
    fs, N = 40e3, 1600
    df = np.linspace(-150, 150, 3001)
    H = np.abs(np.sinc(df * N / fs) / np.sinc(df / fs))
    fig, ax = plt.subplots(figsize=(7.2, 2.2))
    ax.plot(df, 20 * np.log10(np.maximum(H, 1e-6)), color=BLUE, lw=1.2)
    for k in range(-6, 7):
        if k: ax.axvline(25 * k, color="#f2c9a5", lw=0.7)
    ax.axhline(-3, color=ORANGE, lw=0.8, ls="--"); ax.text(-146, -9, "−3 dB level (±11 Hz)", fontsize=6.5, color=ORANGE, bbox=dict(fc="white", ec="none", pad=1))
    ax.set_xlim(-150, 150); ax.set_ylim(-60, 3)
    ax.set_xlabel("offset from the 50 kHz carrier (Hz)"); ax.set_ylabel("gain (dB)")
    ax.text(60, -56, "nulls every 25 Hz (= fs / N)", fontsize=6.5, color=GREY, bbox=dict(fc="white", ec="none", pad=1))
    save(fig, "fig_filter.png")

# ---------------------------------------------------------- 5. raw noise --
def fig_rawnoise(raw_path):
    L = open(raw_path).read().splitlines()
    a = L.index("# RAW begin (A0,A1 counts)"); b = L.index("# RAW end")
    d = np.array([[int(v) for v in l.split(",")] for l in L[a + 1:b]
                  if re.fullmatch(r"-?\d+,-?\d+", l.strip())], float)
    lsb = 3.6 / 4096 * 1000
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.0))
    t = np.arange(len(d)) / 40e3 * 1e3
    axs[0].plot(t[:400], d[:400, 0] * lsb, color=BLUE, lw=0.8, label="A0 (V sense)")
    axs[0].plot(t[:400], d[:400, 1] * lsb, color=GREEN, lw=0.8, label="A1 (I sense)")
    axs[0].set_xlabel("time (ms)"); axs[0].set_ylabel("ADC input (mV)")
    axs[0].legend(fontsize=6.5, frameon=False); axs[0].set_title("raw samples, no excitation path (noise floor)", fontsize=7.5)
    x = d[:, 0] - d[:, 0].mean()
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)))) / len(x) * 4 * lsb
    f = np.fft.rfftfreq(len(x), 1 / 40e3) / 1e3
    axs[1].plot(f, X, color=BLUE, lw=0.7); axs[1].axvline(10, color=ORANGE, ls="--", lw=0.8)
    axs[1].text(10.3, X.max() * 0.9, "10 kHz bin\n(50 kHz alias)", fontsize=6.3, color=ORANGE)
    axs[1].set_xlabel("frequency in the sampled data (kHz)"); axs[1].set_ylabel("amplitude (mV)")
    axs[1].set_title("spectrum of one 1600-sample block (A0)", fontsize=7.5)
    save(fig, "fig_rawnoise.png")
    return float(d[:, 0].std() * lsb), float(d[:, 1].std() * lsb)

# ------------------------------------------------------- 6. lock-in data --
def fig_lockin(d):
    t = (d[:, 0] - d[0, 0]) / 1000
    V = np.hypot(d[:, 1], d[:, 2]) / 1000; I = np.hypot(d[:, 3], d[:, 4]) / 1000
    R = d[:, 5] / 1000; X = d[:, 6] / 1000
    fig, axs = plt.subplots(2, 2, figsize=(7.2, 3.4), sharex=True)
    for ax, y, lab, c in ((axs[0, 0], V, "|V| sense amplitude (mV)", BLUE),
                          (axs[0, 1], I, "|I| sense amplitude (mV)", GREEN),
                          (axs[1, 0], R, "R = Re{V/I} (raw)", BLUE),
                          (axs[1, 1], X, "X = Im{V/I} (raw)", "#6cc56b")):
        ax.plot(t, y, color=c, lw=0.8); ax.set_title(lab, fontsize=7.5)
    for ax in axs[1]: ax.set_xlabel("time (s)")
    fig.tight_layout()
    save(fig, "fig_lockin.png")

# -------------------------------------------- 7. respiration pipeline (I) --
def movavg(x, w):
    n = len(x); c = np.concatenate([[0], np.cumsum(x)]); h = w // 2
    a = np.maximum(0, np.arange(n) - h); b = np.minimum(n, np.arange(n) + h + 1)
    return (c[b] - c[a]) / (b - a)

def rr_pipeline(t, x):
    fs = (len(t) - 1) / (t[-1] - t[0])
    y = movavg(x, max(1, round(0.5 * fs))) - movavg(x, max(1, round(10 * fs)))
    hw = y * (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(len(t)) / (len(t) - 1)))
    f = np.arange(0.1, 1.0 + 1e-9, 0.005)
    P = np.abs(np.exp(-2j * np.pi * f[:, None] * t[None, :]) @ hw) ** 2
    k = int(P.argmax()); q = P[k] / np.median(P)
    a, b, c = np.log(P[k - 1]), np.log(P[k]), np.log(P[k + 1])
    off = 0.5 * (a - c) / (a - 2 * b + c)
    return y, f, P, k, q, (0.1 + (k + off) * 0.005) * 60

def fig_resp(d):
    t = (d[:, 0] - d[0, 0]) / 1000
    m = t >= t[-1] - 32
    t = t[m]
    I = np.hypot(d[m, 3], d[m, 4]) / 1000
    R = d[m, 5] / 1000
    yI, f, PI, kI, qI, rrI = rr_pipeline(t, I)
    yR, _, PR, kR, qR, _ = rr_pipeline(t, R)
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.3))
    axs[0].plot(t, I, color=GREEN, lw=0.8); axs[0].set_title("(1) source: |I| (mV), last 32 s", fontsize=7.5)
    axs[0].set_xlabel("time (s)")
    axs[1].plot(t, yI, color=INDIGO, lw=0.9); axs[1].set_title("(2) band-passed y[n]", fontsize=7.5)
    axs[1].set_xlabel("time (s)")
    axs[2].semilogy(f * 60, PI / np.median(PI), color=INDIGO, lw=1, label=f"|I|: q = {qI:.0f}")
    axs[2].semilogy(f * 60, PR / np.median(PR), color=GREY, lw=0.9, label=f"R: q = {qR:.0f} (rejected)")
    axs[2].axhline(50, color=ORANGE, ls="--", lw=0.8); axs[2].text(42, 60, "q = 50 threshold", fontsize=6.3, color=ORANGE)
    axs[2].plot(rrI, PI[kI] / np.median(PI), "o", color=ORANGE, ms=4)
    axs[2].annotate(f"{rrI:.2f} br/min", (rrI, PI[kI] / np.median(PI)), xytext=(-62, -3),
                    textcoords="offset points", fontsize=6.8, color=NAVY)
    axs[2].set_title("(3) DFT power / median, 6–60 br/min", fontsize=7.5)
    axs[2].set_xlabel("breaths per minute"); axs[2].legend(fontsize=6.3, frameon=False, loc="lower left", bbox_to_anchor=(0.0, -0.02))
    fig.tight_layout()
    save(fig, "fig_resp.png")
    return rrI, qI, qR

if __name__ == "__main__":
    prosim, raw = sys.argv[1], sys.argv[2]
    d = load_csv(prosim)
    fig_system(); fig_undersampling(); fig_references(); fig_filter()
    sv, si = fig_rawnoise(raw)
    fig_lockin(d)
    rr, qI, qR = fig_resp(d)
    print(f"noise A0 {sv:.2f} mV, A1 {si:.2f} mV; RR {rr:.2f} q_I {qI:.0f} q_R {qR:.0f}")
