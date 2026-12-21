from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from gnss_crpa.engine import (
    generate_ca_code,
    synthesize_crpa_gnss_capture,
    process_crpa_antijam_and_spoof,
)

def circular_code_correlation(sig: np.ndarray, prn: int = 7, fs: float = 2_046_000.0) -> np.ndarray:
    ca = generate_ca_code(prn)
    sps = int(round(fs / 1_023_000.0))
    ca_up = np.repeat(ca, sps)
    N = len(ca_up)
    epochs = len(sig) // N
    folded = sig[: epochs * N].reshape(epochs, N).mean(axis=0)
    corr = np.abs(np.fft.ifft(np.fft.fft(folded) * np.conj(np.fft.fft(ca_up))))
    return corr / (np.max(corr) + 1e-12)

def main():
    out = Path("plots")
    out.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-darkgrid")

    cap_clean = synthesize_crpa_gnss_capture(spoof_delay_chips=None)
    res_clean = process_crpa_antijam_and_spoof(cap_clean)

    cap_spoof = synthesize_crpa_gnss_capture(spoof_delay_chips=3.5, spoof_rel_db=5.0)
    res_spoof = process_crpa_antijam_and_spoof(cap_spoof)

    # Plot 1: CRPA Post-Correlation SNR Recovery
    fig, ax = plt.subplots(figsize=(8, 5))
    scenarios = ["Clean + Jammed", "Meaconing Spoof (+3.5c) + Jammed"]
    x = np.arange(len(scenarios))
    w = 0.34
    b1 = ax.bar(x - w/2, [res_clean["raw_corr_snr_db"], res_spoof["raw_corr_snr_db"]], w, label="Single Element (Raw)", color="#d95f02")
    b2 = ax.bar(x + w/2, [res_clean["crpa_corr_snr_db"], res_spoof["crpa_corr_snr_db"]], w, label="4-Element CRPA Nulling", color="#1b9e77")
    for b in list(b1) + list(b2):
        h = b.get_height()
        ax.annotate(f"{h:.2f} dB", (b.get_x() + b.get_width()/2, h), ha="center", va="bottom", fontweight="bold")
    ax.set_ylabel("Post-Correlation SNR (dB)")
    ax.set_title("01. CRPA Spatial Anti-Jamming Correlation SNR Gain (PRN 7)")
    ax.set_xticks(x)
    ax.set_xticklabels(scenarios)
    ax.legend()
    plt.tight_layout()
    plt.savefig(out / "01_crpa_snr_recovery.png", dpi=300)
    plt.close()

    # Plot 2: Forensic Decision Gates (Jammer Suppression vs SQM Threshold)
    fig, ax = plt.subplots(figsize=(8, 5))
    metrics = ["Jammer Suppression (dB)", "SQM Peak Ratio (x10)"]
    b3 = ax.bar(x - w/2, [res_clean["jammer_suppression_db"], res_clean["sqm_secondary_peak_ratio"] * 10], w, label="Clean-Jammed", color="#7570b3")
    b4 = ax.bar(x + w/2, [res_spoof["jammer_suppression_db"], res_spoof["sqm_secondary_peak_ratio"] * 10], w, label="Spoofed-Jammed", color="#e7298a")
    ax.axhline(15.0, color="black", linestyle="--", label="Anti-Jam Gate (15.0 dB)")
    ax.axhline(5.0, color="red", linestyle=":", linewidth=1.4, label="SQM Spoof Gate (0.50 x10)")
    for b in list(b3) + list(b4):
        h = b.get_height()
        ax.annotate(f"{h:.2f}", (b.get_x() + b.get_width()/2, h), ha="center", va="bottom", fontweight="bold")
    ax.set_ylabel("Metric Value")
    ax.set_title("02. Forensic Detection Gates: Jammer Suppression & SQM")
    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.legend()
    plt.tight_layout()
    plt.savefig(out / "02_forensic_gates.png", dpi=300)
    plt.close()

    # Plot 3: SQM Code-Phase Correlation Distortion Profile
    bf_clean = np.asarray(res_clean.get("y_bf", cap_clean["rx"][0]))
    bf_spoof = np.asarray(res_spoof.get("y_bf", cap_spoof["rx"][0]))
    prof_clean = circular_code_correlation(bf_clean, prn=7)
    prof_spoof = circular_code_correlation(bf_spoof, prn=7)
    chips = np.linspace(0, 1023, len(prof_clean), endpoint=False)
    pk = int(np.argmax(prof_clean))
    win = slice(max(0, pk - 12), min(len(chips), pk + 20))

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(chips[win], prof_clean[win], "o-", color="#1b9e77", label="Authentic Signal (Single Peak)")
    ax.plot(chips[win], prof_spoof[win], "s--", color="#e7298a", label="Meaconing Spoof (+3.5 Chips Secondary Peak)")
    ax.set_xlabel("GPS L1 C/A Code Phase (Chips)")
    ax.set_ylabel("Normalized Correlation Amplitude")
    ax.set_title("03. Signal Quality Monitoring (SQM) Correlation Peak Forensics")
    ax.legend()
    plt.tight_layout()
    plt.savefig(out / "03_sqm_correlation_profile.png", dpi=300)
    plt.close()

    # Plot 4: 2D SQM Sensitivity Heatmap (Delay vs Spoof-to-Signal Ratio)
    delays = [1.5, 2.5, 3.5, 5.0, 7.0]
    powers = [-3.0, 0.0, 3.0, 5.0]
    mat = np.zeros((len(powers), len(delays)))
    for i, p in enumerate(powers):
        for j, d in enumerate(delays):
            r = process_crpa_antijam_and_spoof(synthesize_crpa_gnss_capture(spoof_delay_chips=d, spoof_rel_db=p))
            mat[i, j] = r["sqm_secondary_peak_ratio"]

    fig, ax = plt.subplots(figsize=(8, 5))
    im = ax.imshow(mat, aspect="auto", cmap="magma", origin="lower", vmin=0.0, vmax=1.0)
    ax.set_xticks(np.arange(len(delays)))
    ax.set_xticklabels([f"{d}c" for d in delays])
    ax.set_yticks(np.arange(len(powers)))
    ax.set_yticklabels([f"{p:+.0f} dB" for p in powers])
    ax.set_xlabel("Meaconing Code Delay (Chips)")
    ax.set_ylabel("Spoofer-to-Authentic Power Ratio (dB)")
    ax.set_title("04. SQM Secondary Peak Ratio Sensitivity Matrix (Threshold > 0.50)")
    for i in range(len(powers)):
        for j in range(len(delays)):
            v = mat[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", color="white" if v < 0.6 else "black", fontweight="bold")
    fig.colorbar(im, ax=ax, label="SQM Secondary Peak Ratio")
    plt.tight_layout()
    plt.savefig(out / "04_sqm_sensitivity_heatmap.png", dpi=300)
    plt.close()

if __name__ == "__main__":
    main()
