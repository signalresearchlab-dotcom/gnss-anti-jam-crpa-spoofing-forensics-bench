import json
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from gnss_crpa.engine import (
    generate_ca_code,
    synthesize_crpa_gnss_capture,
    process_crpa_antijam_and_spoof,
)

def circular_code_correlation(sig: np.ndarray, prn: int = 7, fs: float = 2_046_000.0) -> np.ndarray:
    """Computes normalized circular correlation profile across 1023 C/A chips."""
    ca = generate_ca_code(prn)
    sps = int(round(fs / 1_023_000.0))  # 2 samples per chip at 2.046 MHz
    ca_upsampled = np.repeat(ca, sps)
    N = len(ca_upsampled)
    # Coherent integration across available epochs
    epochs = len(sig) // N
    sig_folded = sig[: epochs * N].reshape(epochs, N).mean(axis=0)
    corr = np.abs(np.fft.ifft(np.fft.fft(sig_folded) * np.conj(np.fft.fft(ca_upsampled))))
    return corr / (np.max(corr) + 1e-12)

def main():
    out_dir = Path("benchmarks")
    out_dir.mkdir(parents=True, exist_ok=True)

    # --- 1. Sweep Spoofing Delay & Power for SQM Sensitivity ---
    delays = [1.5, 2.5, 3.5, 5.0, 7.0]
    spoof_powers = [-3.0, 0.0, 3.0, 5.0]
    sqm_matrix = np.zeros((len(spoof_powers), len(delays)))
    corr_snr_clean_vs_spoof = []

    for i, p_db in enumerate(spoof_powers):
        for j, d_chips in enumerate(delays):
            cap = synthesize_crpa_gnss_capture(spoof_delay_chips=d_chips, spoof_rel_db=p_db)
            res = process_crpa_antijam_and_spoof(cap)
            sqm_matrix[i, j] = res["sqm_secondary_peak_ratio"]

    # --- 2. Baseline Clean-Jammed vs Spoofed-Jammed Comparison ---
    cap_clean = synthesize_crpa_gnss_capture(spoof_delay_chips=None)
    res_clean = process_crpa_antijam_and_spoof(cap_clean)

    cap_spoof = synthesize_crpa_gnss_capture(spoof_delay_chips=3.5, spoof_rel_db=5.0)
    res_spoof = process_crpa_antijam_and_spoof(cap_spoof)

    # Extract correlation profiles (Element 0 raw vs CRPA beamformed if returned, else raw element 0)
    raw_prof_clean = circular_code_correlation(np.asarray(cap_clean["rx"])[0], prn=7)
    raw_prof_spoof = circular_code_correlation(np.asarray(cap_spoof["rx"])[0], prn=7)
    # Use beamformed output if exposed by engine, otherwise fall back to element 0 for shape demo
    bf_clean = np.asarray(res_clean.get("y_bf", cap_clean["rx"][0]))
    bf_spoof = np.asarray(res_spoof.get("y_bf", cap_spoof["rx"][0]))
    prof_clean = circular_code_correlation(bf_clean, prn=7)
    prof_spoof = circular_code_correlation(bf_spoof, prn=7)
    chip_axis = np.linspace(0, 1023, len(prof_clean), endpoint=False)

    # --- 3. Plot 2x2 Benchmark Dashboard ---
    plt.style.use("seaborn-v0_8-darkgrid")
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle(
        "GNSS CRPA Anti-Jam & Spoofing Forensics Benchmark (PRN 7 | Fs = 2.046 MHz)",
        fontsize=14,
        fontweight="bold",
    )

    # Panel A: Raw vs CRPA Post-Correlation SNR Gain
    ax = axes[0, 0]
    scenarios = ["Clean + Jammed", "Spoofed (3.5c) + Jammed"]
    raw_snrs = [res_clean["raw_corr_snr_db"], res_spoof["raw_corr_snr_db"]]
    crpa_snrs = [res_clean["crpa_corr_snr_db"], res_spoof["crpa_corr_snr_db"]]
    x = np.arange(len(scenarios))
    width = 0.34
    b1 = ax.bar(x - width / 2, raw_snrs, width, label="Single Element (Raw)", color="#d95f02")
    b2 = ax.bar(x + width / 2, crpa_snrs, width, label="4-Element CRPA Nulling", color="#1b9e77")
    ax.set_ylabel("Post-Correlation SNR (dB)")
    ax.set_title("A. CRPA Anti-Jamming Correlation SNR Recovery")
    ax.set_xticks(x)
    ax.set_xticklabels(scenarios)
    ax.legend()
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.annotate(f"{h:.1f} dB", (bar.get_x() + bar.get_width() / 2, h),
                    ha="center", va="bottom", fontsize=9, fontweight="bold")

    # Panel B: Jammer Suppression & SQM Metric Comparison
    ax = axes[0, 1]
    metrics = ["Jammer Supp. (dB)", "SQM Peak Ratio (x10)"]
    clean_vals = [res_clean["jammer_suppression_db"], res_clean["sqm_secondary_peak_ratio"] * 10.0]
    spoof_vals = [res_spoof["jammer_suppression_db"], res_spoof["sqm_secondary_peak_ratio"] * 10.0]
    b3 = ax.bar(x - width / 2, clean_vals, width, label="Clean-Jammed", color="#7570b3")
    b4 = ax.bar(x + width / 2, spoof_vals, width, label="Spoofed-Jammed", color="#e7298a")
    ax.axhline(15.0, color="black", linestyle="--", linewidth=1, label="Jammer Supp. Gate (15 dB)")
    ax.axhline(5.0, color="red", linestyle=":", linewidth=1.2, label="SQM Spoof Threshold (0.5 x10)")
    ax.set_ylabel("Metric Value")
    ax.set_title("B. Forensic Gate Thresholds (Anti-Jam vs SQM)")
    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.legend(fontsize=8)

    # Panel C: Code-Phase Correlation Profile (Zoomed around Authentic Peak)
    ax = axes[1, 0]
    peak_idx = int(np.argmax(prof_clean))
    win = slice(max(0, peak_idx - 12), min(len(chip_axis), peak_idx + 20))
    ax.plot(chip_axis[win], prof_clean[win], "o-", color="#1b9e77", label="Clean-Jammed (Single Peak)")
    ax.plot(chip_axis[win], prof_spoof[win], "s--", color="#e7298a", label="Meaconing Spoof (+3.5 Chips)")
    ax.set_xlabel("C/A Code Phase (Chips)")
    ax.set_ylabel("Normalized Correlation Amplitude")
    ax.set_title("C. Signal Quality Monitoring (SQM) Multi-Peak Detection")
    ax.legend()

    # Panel D: SQM Secondary Peak Ratio Heatmap across Delay & Spoof Power
    ax = axes[1, 1]
    im = ax.imshow(sqm_matrix, aspect="auto", cmap="magma", origin="lower", vmin=0.0, vmax=1.0)
    ax.set_xticks(np.arange(len(delays)))
    ax.set_xticklabels([f"{d}c" for d in delays])
    ax.set_yticks(np.arange(len(spoof_powers)))
    ax.set_yticklabels([f"{p:+.0f} dB" for p in spoof_powers])
    ax.set_xlabel("Meaconing Delay (Chips)")
    ax.set_ylabel("Spoofer-to-Authentic Power Ratio (dB)")
    ax.set_title("D. SQM Secondary Peak Ratio Sweep (Threshold > 0.5)")
    for i in range(len(spoof_powers)):
        for j in range(len(delays)):
            val = sqm_matrix[i, j]
            ax.text(j, i, f"{val:.2f}", ha="center", va="center",
                    color="white" if val < 0.6 else "black", fontsize=9, fontweight="bold")
    fig.colorbar(im, ax=ax, label="SQM Secondary Peak Ratio")

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig_path = out_dir / "crpa_forensic_benchmark.png"
    plt.savefig(fig_path, dpi=300)

    summary = {
        "author": "Shahnawaz Khurram",
        "organization": "Signal Research Lab",
        "plot_artifact": str(fig_path),
        "clean_jammed": res_clean,
        "spoofed_jammed": res_spoof,
    }
    # Remove large arrays if present before JSON dump
    for k in ("clean_jammed", "spoofed_jammed"):
        summary[k] = {m: v for m, v in summary[k].items() if not isinstance(v, (np.ndarray, list))}

    json_path = out_dir / "benchmark_summary.json"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Saved plots to {fig_path} and summary to {json_path}")

if __name__ == "__main__":
    main()
