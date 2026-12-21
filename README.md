# GNSS Anti-Jam CRPA & Spoofing Forensics Benchmark

**Author:** Shahnawaz Khurram  
**Organization:** Signal Research Lab  

A Python benchmark and signal forensics suite for evaluating **Controlled Reception Pattern Antenna (CRPA)** spatial nulling against broadband/CW jammers alongside **Signal Quality Monitoring (SQM)** for meaconing and spoofing detection on GPS L1 C/A signals.

## Features
- **4-Element CRPA Spatial Processing:** Suppresses high-power interference (>15 dB jammer suppression gate) while recovering PRN correlation SNR.
- **Meaconing & Spoofing Forensics (SQM):** Detects secondary correlation peaks (`sqm_secondary_peak_ratio > 0.5`) induced by delayed spoofing signals.
- **CLI & Synthetic Capture Pipeline:** Supports `--self-test`, `synth` (`.cf32` IQ generation), `analyze`, and automated `benchmark` modes.

## Quickstart
```bash
# 1. Run test suite
PYTHONPATH=. pytest -v

# 2. Run CLI benchmark
PYTHONPATH=. python3 -m gnss_crpa benchmark

# 3. Generate 4-panel forensic plots & JSON summary
PYTHONPATH=. python3 scripts/generate_forensic_plots.py
```

## Forensic Benchmark Results
![GNSS CRPA Forensic Benchmark](benchmarks/crpa_forensic_benchmark.png)
