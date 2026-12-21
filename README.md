# GNSS Anti-Jam CRPA & Spoofing Forensics Benchmark

**Author:** Shahnawaz Khurram  
**Organization:** Signal Research Lab  

A Python benchmark and signal forensics suite for evaluating **Controlled Reception Pattern Antenna (CRPA)** spatial nulling against broadband/CW jammers alongside **Signal Quality Monitoring (SQM)** for meaconing and spoofing detection on GPS L1 C/A signals.

## Verified Benchmark Results

| Scenario | Jammer Suppression | Raw Corr. SNR | CRPA Corr. SNR | SQM Peak Ratio | Spoofing Detected |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Clean + Jammed (`self-test`)** | `19.15 dB` | `8.91 dB` | **`23.87 dB`** | `< 0.50` | `false` |
| **Meaconing Spoof (`+3.5 chips`)** | `> 15.0 dB` | `10.14 dB` | **`22.82 dB`** | **`0.948`** | `true` |

## Quickstart
```bash
# Install editable package
pip install --no-build-isolation -e .

# Run CLI self-test & benchmark
gnss-crpa --self-test
gnss-crpa benchmark

# Run full test suite & generate 4-panel forensic plots
pytest -v
python3 scripts/generate_forensic_plots.py
```

## Forensic Benchmark Dashboard
![GNSS CRPA Forensic Benchmark](benchmarks/crpa_forensic_benchmark.png)
