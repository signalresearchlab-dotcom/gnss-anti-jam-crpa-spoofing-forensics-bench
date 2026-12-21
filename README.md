# 4-Element GNSS CRPA Anti-Jamming & SQM Spoofing Forensics Bench

> **C++17 (`pybind11`) + Python Linear-Algebra Spatial Null-Steering & GPS L1 C/A Meaconing Forensics Workbench**

[![CI](https://github.com)](https://github.com)
[![License: MIT](https://shields.io)](LICENSE)

## Key Verified Performance
- **C++17 Zero-Copy `pybind11` Kernel (`cpp/crpa_fast.cpp`):** Exact spatial covariance $\mathbf{R}_{xx} = \frac{1}{N}\mathbf{X}\mathbf{X}^H$ verified against NumPy to `< 1e-12` machine precision.
- **Dual-Jammer CRPA Suppression:** Suppresses dual wideband jammers (`+26 dB` and `+24 dB J/S` at `-32°` and `+41°`) by **`19.15 dB`**, lifting GPS L1 PRN-7 post-correlation SNR from **`8.91 dB` to `23.87 dB` (`+14.96 dB` gain)**.
- **Meaconing / Spoofing SQM Forensics:** Detects delayed meaconing/spoofing peaks via Signal Quality Monitoring (`SQM Ratio = 0.948` vs `0.35` threshold).

## Diagnostic Plots

| CRPA Spatial Null Steering | PRN-7 Post-Correlation Recovery |
| :---: | :---: |
| ![CRPA Beampattern](plots/01_crpa_spatial_beampattern_nulls.png) | ![PRN-7 Recovery](plots/02_prn7_correlation_recovery.png) |

| SQM Spoofing Peak Forensics | J/S Sweep Suppression Benchmark |
| :---: | :---: |
| ![SQM Forensics](plots/03_sqm_spoofing_forensics.png) | ![J/S Benchmark](plots/04_crpa_jsr_sweep_benchmark.png) |

## CLI Commands & Usage Playbook

```bash
# 1. Build C++17 pybind11 extension & run 7/7 pytest suite
python3 setup.py build_ext --inplace
PYTHONPATH=. pytest -v

# 2. Run built-in 4-element CRPA anti-jamming self-test
PYTHONPATH=. python3 -m gnss_crpa --self-test

# 3. Synthesize a spoofed + jammed 4-antenna .cf32 capture
PYTHONPATH=. python3 -m gnss_crpa synth --spoof-chips 3.5 --out /tmp/crpa_spoof.cf32

# 4. Analyze any 4-channel .cf32 baseband capture & export JSON report
PYTHONPATH=. python3 -m gnss_crpa analyze --input data/gnss_l1_4element_crpa_jammed_4x8184.cf32 --shape 4,8184 --json-out /tmp/crpa_report.json

# 5. Run clean vs. spoofed benchmark sweep
PYTHONPATH=. python3 -m gnss_crpa benchmark
```

## Consulting, Custom R&D & Research Collaboration

![Signal Research Lab — Consulting & Collaboration](SIGNAL_RESEARCH_LAB_SERVICES.png)

---

## Author & License
- **Author:** Shahnawaz Khurram — Principal RF & DSP Systems Architect
- **Organization:** [Signal Research Lab](https://github.io)
- **License:** MIT License (`Copyright (c) 2026 Shahnawaz Khurram — Signal Research Lab`)
