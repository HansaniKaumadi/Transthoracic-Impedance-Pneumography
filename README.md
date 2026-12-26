# Respiratory Rate Monitor using Transthoracic Impedance Pneumography

A battery-powered, wireless device that measures how fast a person is breathing from electrodes on the chest. This repository contains the whole project: circuit simulations, PCB, enclosure, firmware and the browser page that displays the results.

![The device with its lid removed: battery holder, main PCB, electrode cable gland and power switch](hardware/Enclosure/Renders/assembly_open_iso.png)

> [!WARNING]
> This is a prototype, not a certified medical device. It must not be used for diagnosis or patient monitoring. The results below come from a patient simulator, not from people. The circuit drives current through the electrodes, so have its electrical safety reviewed before connecting it to a person.

**Contents:** [The idea](#the-idea) · [How it works](#how-it-works) · [Results](#results-so-far) · [Repository layout](#repository-layout) · [Getting started](#getting-started) · [Hardware](#hardware) · [Data format and commands](#data-format-and-commands) · [Limitations](#known-limitations)

## The idea

Air conducts electricity poorly. When you breathe in, your lungs fill with air and the electrical impedance of your chest rises slightly. When you breathe out, it falls again. Measuring that rise and fall gives a breathing waveform, and counting its cycles gives the respiratory rate. This technique is called **transthoracic impedance pneumography**.

The difficulty is that breathing changes the impedance by only a fraction of a percent, so the change is easily buried in noise and slow drift. Most of the design exists to recover that small change:

- **A 50 kHz test signal.** The device passes a small alternating current through the chest and measures the voltage it produces.
- **Four electrodes.** Two carry the current and two separate ones sense the voltage, which reduces the effect of the electrode and skin contact on the measurement.
- **Lock-in detection.** The firmware extracts only the 50 kHz part of each signal and rejects nearly everything else.

## How it works

![Block diagram: electrodes, analog front end, microcontroller and laptop viewer](firmware/AD9833_Test/docs/ip.drawio.png)

1. **Generate.** An AD9833 signal generator, clocked by the microcontroller, produces a 50 kHz sine wave.
2. **Inject.** An op-amp circuit turns the sine wave into a current through the two driving electrodes.
3. **Sense.** One INA128 amplifier measures the current that actually flows. A second one measures the voltage across the two sensing electrodes.
4. **Sample.** The nRF52840 microcontroller digitises both signals at 40 kHz per channel.
5. **Demodulate.** The firmware reduces every 40 ms of samples to the amplitude and phase of the voltage and the current.
6. **Calculate.** Dividing voltage by current gives the impedance `Z = V / I = R + jX`, where `R` is resistance and `X` is reactance.
7. **Transmit.** Results are sent 25 times per second over Bluetooth Low Energy (BLE) and USB.
8. **Display.** A web page on a laptop plots the signals and estimates the respiratory rate.

<details>
<summary><b>Why sample a 50 kHz signal at only 40 kHz?</b></summary>

Sampling this slowly is deliberate. At 40 kHz, the 50 kHz signal appears as a 10 kHz one, which is exactly a quarter of the sample rate. Each sample is then 90° further along the wave than the last, so the reference signals needed for lock-in detection are just `1, 0, -1, 0` and `0, -1, 0, 1`. The firmware only has to add, subtract or skip samples.

This works because the signal generator and the sampling timer share the same clock, so their frequencies stay locked together. Averaging 1600 samples per result also cancels the DC offset and strongly reduces noise.

</details>

<details>
<summary><b>How is the respiratory rate calculated?</b></summary>

Once per second, the viewer analyses the last 32 seconds of data:

1. It smooths the signal over 0.5 s to remove noise, and subtracts a 10 s average to remove drift.
2. It computes the frequency spectrum between 6 and 60 breaths per minute.
3. It takes the strongest peak as the breathing rate.
4. It rejects the result if the peak does not stand out clearly, and shows "–" instead of a wrong number.

In **Auto** mode it does this for `R`, `|Z|`, `|V|` and `|I|`, and uses whichever has the clearest peak. The first reading appears after about 12 seconds.

</details>

The full theory and a walkthrough of the code are in the [technical report](docs/BioZ_Technical_Report.pdf).

## Results so far

The device was tested with a Fluke ProSim 8 patient simulator set to 20 breaths per minute:

| Measurement | Result |
| --- | --- |
| Respiratory rate shown | 19.9 to 20.1 breaths per minute |
| Data rate over BLE | 25 results per second, no dropped blocks |
| Breathing signal size | About 0.5 % change in the voltage and current amplitudes |

![The viewer replaying the simulator recording and showing 20.0 breaths per minute](firmware/AD9833_Test/docs/figures/gui_screenshot.jpg)

In this test the rate came from the voltage and current amplitudes, not from the impedance itself. [Known limitations](#known-limitations) explains why.

## Repository layout

```text
respiratory_IP/
├── docs/                    Technical report, block diagram, PCB assembly view
├── firmware/
│   └── AD9833_Test/         The PlatformIO project (all firmware is here)
│       ├── src/bioz/        Main measurement firmware
│       ├── src/bringup/     Self-test for a newly assembled board
│       ├── viewer/          Laptop viewer (Bluetooth)
│       ├── index.html       Extended viewer: adds USB, calibration and a demo
│       └── docs/            Report source, figures and block diagrams
├── hardware/
│   ├── Simulation/          LTspice circuit simulations
│   ├── PCB/                 KiCad boards V1 to V3, plus component libraries
│   └── Enclosure/           SolidWorks case, STEP/STL exports and renders
└── software/                Placeholder; the viewer is in firmware/AD9833_Test
```

Despite its name, `AD9833_Test` contains the main firmware as well as the original AD9833 test.

| If you want to... | Start here |
| --- | --- |
| Understand the theory | [Technical report](docs/BioZ_Technical_Report.pdf) |
| Read the main firmware | [src/bioz/main.cpp](firmware/AD9833_Test/src/bioz/main.cpp) |
| See the rate algorithm | [viewer/index.html](firmware/AD9833_Test/viewer/index.html) |
| Open the current PCB | [hardware/PCB/Main_PCB_V3](hardware/PCB/Main_PCB_V3) |
| Print the case | [hardware/Enclosure/Export](hardware/Enclosure/Export) |

## Getting started

### Try the viewer without any hardware

1. Clone or download this repository.
2. Open `firmware/AD9833_Test/index.html` in Chrome or Edge.
3. Click **Demo**. After about 12 seconds the page should show roughly 15 breaths per minute from simulated data.

### Run the real device

You need an assembled Main_PCB_V3, a battery, a USB cable, [PlatformIO](https://platformio.org/install/cli) and Git. Use Chrome or Edge, because the viewer depends on browser features (Web Bluetooth and Web Serial) that other browsers may not support.

**1. Test the board (recommended for a new board).** Connect a resistor of about 1 kΩ across `J5`, connect the battery and switch the device on. Then flash the self-test and open the serial monitor:

```sh
cd firmware/AD9833_Test
pio run -e bringup -t upload
pio device monitor
```

It checks the clock, the control lines and the AD9833 output. Press `SW2` to run it again.

**2. Flash the measurement firmware.** From the same folder:

```sh
pio run -e bioz -t upload
```

**3. Connect the viewer.** Open `firmware/AD9833_Test/index.html`, click **Connect BLE** and choose **BioZ-XIAO**. To use a cable instead, close the serial monitor and click **Connect USB**.

**4. Calibrate.** Until it is calibrated, the device reports `R` and `X` as raw ratios instead of ohms. Put a known resistor in place of the body, enter its value next to **Cal R** and click **Calibrate**. This takes about 2 seconds, and the result is kept after power-off.

**5. Measure.** Connect the electrodes or a patient simulator, and wait for the rate to appear. **Record CSV** saves the data for later analysis.

> [!IMPORTANT]
> The battery must be connected and the power switch on. On USB power alone the analog circuits are off, so the device still connects and streams, but the data is only noise.

## Hardware

### Main components (V3)

| Part | Job |
| --- | --- |
| Seeed XIAO nRF52840 Plus | Microcontroller, sampling, Bluetooth and USB |
| AD9833 | Generates the 50 kHz sine wave |
| TL072 (×2) | Op-amps in the analog circuits |
| INA128 (×2) | Amplify the current and voltage signals |
| LMP7701 | Buffers the voltage signal before the microcontroller |
| LM27762 | Makes the +3.3 V and −3.3 V analog supplies from the battery |

### Board revisions

| Version | What changed |
| --- | --- |
| [V1](hardware/PCB/Main_PCB) | First version. AD8436 chips convert the signals to RMS levels in hardware; uses a bare nRF52840 module. |
| [V2](hardware/PCB/Main_PCB_V2) | The AD8436 chips are removed and an LMP7701 buffer is added. |
| [V3](hardware/PCB/Main_PCB_V3) | **Current version.** A XIAO nRF52840 Plus replaces the bare module, and the separate battery charger and USB connector are removed. |

> [!CAUTION]
> Check the files before ordering V3. Its KiCad project and Gerbers are still named `Main_PCB_V2`, and `Production/Main_PCB_JLC.csv` is an unchanged copy of the V2 parts list. The part position files in `Production_PCBWAY/` are older still and list V1 parts.

### Microcontroller connections

| XIAO pin | Connected to | Purpose |
| --- | --- | --- |
| `D0` / `A0` | LMP7701 output | Voltage signal |
| `D1` / `A1` | INA128 (`U4`) output | Current signal |
| `D3` | Button `SW2` | Repeats the self-test |
| `D7` | AD9833 `MCLK` | 4 MHz clock |
| `D8` | AD9833 `SCLK` | Serial clock |
| `D9` | AD9833 `FSYNC` | Frame select |
| `D10` | AD9833 `SDATA` | Serial data |

The current-driving electrodes connect to `J5` and the voltage-sensing electrodes to `J6`. The battery connects to `J2` and the power switch to `J4`.

## Data format and commands

Both USB (115200 baud) and BLE (Nordic UART Service) carry the same text stream, so you can also use your own software. Each result is one line:

```text
D,<ms>,<V_I>,<V_Q>,<I_I>,<I_Q>,<R>,<X>,<flags>
D,97369,1183527,48630,319384,-21551,3678,400,0
```

| Field | Meaning |
| --- | --- |
| `ms` | Time since the device started, in milliseconds |
| `V_I`, `V_Q` | In-phase and quadrature (90° shifted) parts of the voltage signal, in µV |
| `I_I`, `I_Q` | The same two parts of the current signal, in µV at the ADC input |
| `R`, `X` | Resistance and reactance in mΩ, or the raw ratio × 1000 if not calibrated |
| `flags` | Sum of: 1 = calibrated, 2 = voltage input clipping, 4 = current input clipping |

Lines starting with `#` are status messages. The device accepts these commands, each ending with a newline:

| Command | Action |
| --- | --- |
| `CAL <ohms>` | Calibrate against a known resistor, for example `CAL 1000` |
| `CLR` | Delete the saved calibration |
| `?` | Print the current settings and status |
| `RAW` | Print one block of raw samples (USB only) |

## Known limitations

- **Breathing does not yet show up in the impedance.** In the simulator test, the voltage and current changed by almost the same percentage, so the change cancelled out in `V / I`. The likely cause is the lead wiring: the changing resistance was outside the pair of sensing electrodes. The electrode arrangement needs to be revised.
- **Not yet calibrated.** The recorded tests used raw ratios, not ohms.
- **Slow to react.** The rate is an average over 32 seconds, so a change takes around 16 seconds to show, and irregular breathing may be rejected.
- **Sensitive to movement.** Moving can disturb the reading for up to 32 seconds.
- **No analog filter around 50 kHz.** Interference close to certain other frequencies, such as 10, 30, 70 and 90 kHz, can leak into the measurement.
