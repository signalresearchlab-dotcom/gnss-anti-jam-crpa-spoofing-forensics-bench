from __future__ import annotations
import hashlib, math
from pathlib import Path
import numpy as np

# GPS L1 C/A G2 tap pairs (IS-GPS-200) for PRN 1..10
PRN_TAPS = {
    1: (2, 6), 2: (3, 7), 3: (4, 8), 4: (5, 9), 5: (1, 9),
    6: (2, 10), 7: (1, 8), 8: (2, 9), 9: (3, 10), 10: (2, 3),
}

def generate_ca_code(prn: int = 7) -> np.ndarray:
    """Generate 1023-chip BPSK (+1/-1) GPS L1 C/A Gold code."""
    t1, t2 = PRN_TAPS.get(prn, (1, 8))
    g1 = np.ones(10, dtype=int)
    g2 = np.ones(10, dtype=int)
    chips = np.empty(1023, dtype=np.float64)
    for i in range(1023):
        out_g1 = g1[9]
        out_g2 = g2[t1 - 1] ^ g2[t2 - 1]
        chips[i] = -1.0 if (out_g1 ^ out_g2) else 1.0
        fb1 = g1[2] ^ g1[9]
        fb2 = g2[1] ^ g2[2] ^ g2[5] ^ g2[7] ^ g2[8] ^ g2[9]
        g1 = np.roll(g1, 1); g1[0] = fb1
        g2 = np.roll(g2, 1); g2[0] = fb2
    return chips

def synthesize_crpa_gnss_capture(
    n_ant: int = 4,
    fs: float = 2_046_000.0,
    duration_ms: float = 4.0,
    sat_az_deg: float = 12.0,
    sat_snr_db: float = -14.0,
    jammers: list[tuple[float, float]] | None = None,
    spoof_delay_chips: float | None = None,
    spoof_rel_db: float = 4.5,
    seed: int = 2026,
) -> dict:
    """Synthesize 4-element CRPA complex baseband array capture (n_ant, n_samples)."""
    rng = np.random.default_rng(seed)
    n_samples = int(round(fs * duration_ms * 1e-3))
    ca = generate_ca_code(prn=7)
    chips_per_sample = 1_023_000.0 / fs
    sample_idx = np.arange(n_samples, dtype=np.float64)

    # Authentic satellite PRN-7 code delayed by 210.0 chips
    auth_delay = 210.0
    auth_code = ca[np.floor((sample_idx * chips_per_sample - auth_delay) % 1023).astype(int)]

    ant_idx = np.arange(n_ant, dtype=np.float64)
    a_sat = np.exp(-1j * math.pi * ant_idx * math.sin(math.radians(sat_az_deg)))

    # Set unit thermal noise floor (sigma^2 = 1.0)
    noise = (rng.normal(0.0, math.sqrt(0.5), (n_ant, n_samples))
             + 1j * rng.normal(0.0, math.sqrt(0.5), (n_ant, n_samples)))

    sat_amp = math.sqrt(10.0 ** (sat_snr_db / 10.0))
    rx = noise + sat_amp * (a_sat[:, None] * auth_code[None, :])

    # Optional spoofer signal arriving from +28 deg with shifted code peak
    if spoof_delay_chips is not None:
        sp_code = ca[np.floor((sample_idx * chips_per_sample - (auth_delay + spoof_delay_chips)) % 1023).astype(int)]
        a_sp = np.exp(-1j * math.pi * ant_idx * math.sin(math.radians(28.0)))
        sp_amp = sat_amp * math.sqrt(10.0 ** (spoof_rel_db / 10.0))
        rx += sp_amp * (a_sp[:, None] * sp_code[None, :])

    # High-power wideband barrage jammers (az_deg, jsr_db)
    if jammers is None:
        jammers = [(-32.0, 26.0), (41.0, 24.0)]

    for jam_az, jsr_db in jammers:
        a_jam = np.exp(-1j * math.pi * ant_idx * math.sin(math.radians(jam_az)))
        jam_pwr = (10.0 ** (sat_snr_db / 10.0)) * (10.0 ** (jsr_db / 10.0))
        j_sig = (rng.normal(0.0, math.sqrt(jam_pwr / 2.0), n_samples)
                 + 1j * rng.normal(0.0, math.sqrt(jam_pwr / 2.0), n_samples))
        rx += a_jam[:, None] * j_sig[None, :]

    return {
        "rx": rx,
        "fs": fs,
        "sat_az_deg": sat_az_deg,
        "sat_snr_db": sat_snr_db,
        "jammers": jammers,
        "spoof_delay_chips": spoof_delay_chips,
    }

def process_crpa_antijam_and_spoof(meta: dict, diag_load: float = 1e-2) -> dict:
    """Apply 4-element CRPA MVDR/LCMV null-steering, PRN-7 acquisition & SQM spoofing forensics."""
    rx = meta["rx"]
    n_ant, n_samples = rx.shape
    fs = meta["fs"]
    sat_az = meta["sat_az_deg"]

    # Sample spatial covariance matrix Rxx and MVDR weights protecting satellite direction
    Rxx = (rx @ rx.conj().T) / float(n_samples)
    R_inv = np.linalg.inv(Rxx + diag_load * np.eye(n_ant, dtype=np.complex128))
    ant_idx = np.arange(n_ant, dtype=np.float64)
    a_sat = np.exp(-1j * math.pi * ant_idx * math.sin(math.radians(sat_az)))
    w_mvdr = (R_inv @ a_sat) / (a_sat.conj().T @ R_inv @ a_sat)

    # Beamformed output vs unmitigated Antenna-0 output
    y_bf = w_mvdr.conj().T @ rx
    y_raw = rx[0]

    # Measure jammer suppression (output power drop vs raw antenna power)
    p_raw = float(np.mean(np.abs(y_raw) ** 2))
    p_bf = float(np.mean(np.abs(y_bf) ** 2))
    suppression_db = round(10.0 * math.log10(max(p_raw, 1e-12) / max(p_bf, 1e-12)), 2)

    # Beampattern across -90..+90 deg
    angles = np.linspace(-90.0, 90.0, 721)
    steer = np.exp(-1j * math.pi * np.outer(ant_idx, np.sin(np.radians(angles))))
    bp_db = 20.0 * np.log10(np.maximum(np.abs(w_mvdr.conj().T @ steer), 1e-6))

    # Circular FFT cross-correlation with local PRN-7 C/A code (1 ms coherent integration)
    n_1ms = int(round(fs * 1e-3))
    ca = generate_ca_code(prn=7)
    chips_per_sample = 1_023_000.0 / fs
    loc_code = ca[np.floor((np.arange(n_1ms) * chips_per_sample) % 1023).astype(int)]
    LOC_F = np.conj(np.fft.fft(loc_code))

    corr_raw = np.abs(np.fft.ifft(np.fft.fft(y_raw[:n_1ms]) * LOC_F)) ** 2
    corr_bf = np.abs(np.fft.ifft(np.fft.fft(y_bf[:n_1ms]) * LOC_F)) ** 2

    def peak_metrics(c: np.ndarray) -> tuple[float, float, int]:
        pk_idx = int(np.argmax(c))
        pk_val = float(c[pk_idx])
        guard = np.ones(len(c), dtype=bool)
        for g in range(-6, 7):
            guard[(pk_idx + g) % len(c)] = False
        noise_floor = float(np.mean(c[guard]))
        snr_post = 10.0 * math.log10(max(pk_val, 1e-12) / max(noise_floor, 1e-12))
        return round(snr_post, 2), round(pk_idx * chips_per_sample, 2), pk_idx

    raw_snr_db, _, _ = peak_metrics(corr_raw)
    bf_snr_db, est_code_phase, pk_idx = peak_metrics(corr_bf)

    # Signal Quality Monitoring (SQM) Ratio Metric: early/late symmetry + secondary peak ratio
    c_norm = corr_bf / max(float(corr_bf[pk_idx]), 1e-12)
    guard_sec = np.ones(len(c_norm), dtype=bool)
    for g in range(-4, 5):
        guard_sec[(pk_idx + g) % len(c_norm)] = False
    secondary_peak_ratio = round(float(np.max(c_norm[guard_sec])), 3)
    spoofing_detected = bool(secondary_peak_ratio > 0.35 or bf_snr_db > 28.5)

    return {
        "jammer_suppression_db": suppression_db,
        "raw_corr_snr_db": raw_snr_db,
        "crpa_corr_snr_db": bf_snr_db,
        "est_code_phase_chips": est_code_phase,
        "sqm_secondary_peak_ratio": secondary_peak_ratio,
        "spoofing_detected": spoofing_detected,
        "angles_deg": angles,
        "beampattern_db": bp_db,
        "corr_raw_norm": corr_raw / max(float(np.max(corr_raw)), 1e-12),
        "corr_bf_norm": c_norm,
    }

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
