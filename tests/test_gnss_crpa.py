import json, subprocess, sys
from pathlib import Path
import numpy as np
import gnss_crpa._crpa_cpp as _cpp
from gnss_crpa.engine import generate_ca_code, process_crpa_antijam_and_spoof, synthesize_crpa_gnss_capture

def test_cpp17_pybind11_spatial_covariance_precision():
    rx = synthesize_crpa_gnss_capture()["rx"]
    r_cpp = _cpp.spatial_covariance_cpp(rx)
    r_np = (rx @ rx.conj().T) / rx.shape[1]
    assert np.max(np.abs(r_cpp - r_np)) < 1e-12

def test_ca_gold_code():
    c = generate_ca_code(7)
    assert len(c) == 1023 and abs(np.sum(c)) == 1.0

def test_crpa_nulls_jammers_and_recovers_prn7():
    r = process_crpa_antijam_and_spoof(synthesize_crpa_gnss_capture(spoof_delay_chips=None))
    assert r["cpp_backend"] and r["jammer_suppression_db"] > 15.0 and r["crpa_corr_snr_db"] > r["raw_corr_snr_db"] + 10.0 and not r["spoofing_detected"]

def test_sqm_detects_meaconing_spoofing():
    r = process_crpa_antijam_and_spoof(synthesize_crpa_gnss_capture(spoof_delay_chips=3.5, spoof_rel_db=5.0))
    assert r["sqm_secondary_peak_ratio"] > 0.5 and r["spoofing_detected"]

def test_cli_self_test():
    res = subprocess.run([sys.executable, "-m", "gnss_crpa", "--self-test"], capture_output=True, text=True, check=True)
    d = json.loads(res.stdout)
    assert d["cpp17_accelerated"] is True and d["jammer_suppression_db"] > 15.0

def test_cli_synth_and_analyze_roundtrip(tmp_path: Path):
    iq = tmp_path / "crpa_spoof.cf32"
    rep = tmp_path / "crpa_rep.json"
    subprocess.run([sys.executable, "-m", "gnss_crpa", "synth", "--spoof-chips", "3.5", "--out", str(iq)], check=True)
    subprocess.run([sys.executable, "-m", "gnss_crpa", "analyze", "--input", str(iq), "--shape", "4,8184", "--json-out", str(rep)], check=True)
    assert json.loads(rep.read_text())["spoofing_detected"] is True

def test_cli_benchmark():
    res = subprocess.run([sys.executable, "-m", "gnss_crpa", "benchmark"], capture_output=True, text=True, check=True)
    assert len(json.loads(res.stdout)["results"]) == 2
