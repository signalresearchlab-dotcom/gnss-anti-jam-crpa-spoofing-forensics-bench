# GNSS Anti-Jam CRPA & Spoofing Forensics Benchmark (`gnss-crpa-bench`)

**Author:** Shahnawaz Khurram  
**Organization:** [Signal Research Lab (SRL)](https://github.com/signalresearchlab-dotcom) • [Live Portfolio](https://signalresearchlab-dotcom.github.io/signalresearchlab-dotcom/)  
**License:** MIT (`Copyright (c) 2026 Shahnawaz Khurram — Signal Research Lab`)

An industrial-grade RF/DSP benchmark and signal forensics suite evaluating **4-Element Controlled Reception Pattern Antenna (CRPA)** spatial anti-jamming alongside **Signal Quality Monitoring (SQM)** for meaconing and spoofing detection on GPS L1 C/A (`1575.42 MHz`, `Fs = 2.046 MHz`) complex IQ captures.

---

## Verified Benchmark Summary

| Scenario | Jammer Suppression | Raw Corr. SNR | CRPA Corr. SNR | Est. Code Phase | SQM Peak Ratio | Spoofing Detected |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Clean + Jammed (`self-test`)** | `19.15 dB` | `8.91 dB` | **`23.87 dB`** | `210.0 chips` | `< 0.50` | `false` |
| **Meaconing Spoof (`+3.5c`) + Jammed** | `18.75 dB` | `10.14 dB` | **`22.92 dB`** | `210.0 chips` | **`0.858`** | `true` |

---

## Diagnostic Plots

### 1. CRPA Spatial Anti-Jamming Correlation SNR Recovery
![CRPA SNR Recovery](plots/01_crpa_snr_recovery.png)

### 2. Forensic Detection Gates (Anti-Jam vs. SQM Thresholds)
![Forensic Detection Gates](plots/02_forensic_gates.png)

### 3. Signal Quality Monitoring (SQM) Correlation Peak Distortion
![SQM Correlation Profile](plots/03_sqm_correlation_profile.png)

### 4. SQM Secondary Peak Ratio Sensitivity Matrix
![SQM Sensitivity Heatmap](plots/04_sqm_sensitivity_heatmap.png)

---

## CLI Commands & Usage Playbook

### Installation
```bash
pip install --no-build-isolation -e .
```

### 1. Self-Test (End-to-End Engine Verification)
```bash
gnss-crpa --self-test
```

### 2. Synthesize Complex64 (`.cf32`) Multi-Element CRPA IQ Capture
```bash
gnss-crpa synth --spoof-chips 3.5 --out samples/crpa_spoof_3p5chips.cf32
```

### 3. Forensic IQ Analysis & SHA-256 Provenance Report
```bash
gnss-crpa analyze \
  --input samples/crpa_spoof_3p5chips.cf32 \
  --shape "4,8184" \
  --json-out benchmarks/analyze_spoof_report.json
```

### 4. Automated Multi-Scenario Benchmark, Plots & Test Suite
```bash
gnss-crpa benchmark
pytest -v
python3 scripts/generate_4_diagnostic_plots.py
```

---

## Provenance & Integrity Verification
All benchmark artifacts, diagnostic plots, and sample `.cf32` IQ captures are cryptographically hashed in `SHA256SUMS`:
```bash
sha256sum -c SHA256SUMS
```

---

## Author & License

- **Author:** Shahnawaz Khurram — Principal RF & DSP Engineer
- **Organization:** [Signal Research Lab](https://github.com/signalresearchlab-dotcom) ([Interactive Web Portfolio](https://signalresearchlab-dotcom.github.io/signalresearchlab-dotcom/))
- **License:** MIT License (`Copyright (c) 2026 Shahnawaz Khurram — Signal Research Lab`)

---

## Signal Research Lab Services
![Signal Research Lab Services](https://raw.githubusercontent.com/signalresearchlab-dotcom/gnss-anti-jam-crpa-spoofing-forensics-bench/main/SIGNAL_RESEARCH_LAB_SERVICES.png)
