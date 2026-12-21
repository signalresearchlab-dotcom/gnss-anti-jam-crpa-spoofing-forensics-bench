from __future__ import annotations
import argparse, json, time
from pathlib import Path
import numpy as np
from gnss_crpa.engine import process_crpa_antijam_and_spoof, sha256_file, synthesize_crpa_gnss_capture

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="gnss-crpa-bench", description="4-Element CRPA GNSS Anti-Jam & Spoofing Forensics CLI")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("self-test")
    p_sy = sub.add_parser("synth")
    p_sy.add_argument("--spoof-chips", type=float, default=None)
    p_sy.add_argument("--out", type=Path, required=True)
    p_an = sub.add_parser("analyze")
    p_an.add_argument("--input", type=Path, required=True)
    p_an.add_argument("--shape", type=str, default="4,8184")
    p_an.add_argument("--json-out", type=Path, default=None)
    sub.add_parser("benchmark")
    args = ap.parse_args(argv)
    if args.self_test or args.cmd == "self-test":
        r = process_crpa_antijam_and_spoof(synthesize_crpa_gnss_capture(spoof_delay_chips=None))
        out = {"author": "Shahnawaz Khurram", "organization": "Signal Research Lab", "command": "self-test", "cpp17_accelerated": r["cpp_backend"], "jammer_suppression_db": r["jammer_suppression_db"], "raw_corr_snr_db": r["raw_corr_snr_db"], "crpa_corr_snr_db": r["crpa_corr_snr_db"], "est_code_phase_chips": r["est_code_phase_chips"], "spoofing_detected": r["spoofing_detected"]}
        print(json.dumps(out, indent=2))
        return 0 if r["jammer_suppression_db"] > 15.0 and not r["spoofing_detected"] else 1
    if args.cmd == "synth":
        m = synthesize_crpa_gnss_capture(spoof_delay_chips=args.spoof_chips)
        arr = np.asarray(m["rx"], dtype=np.complex64)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        arr.tofile(args.out)
        print(json.dumps({"author": "Shahnawaz Khurram", "organization": "Signal Research Lab", "command": "synth", "output_file": str(args.out), "shape": list(arr.shape), "sha256": sha256_file(args.out)}, indent=2))
        return 0
    if args.cmd == "analyze":
        dims = tuple(int(x.strip()) for x in args.shape.split(","))
        raw = np.fromfile(args.input, dtype=np.complex64).reshape(dims).astype(np.complex128)
        t0 = time.perf_counter()
        r = process_crpa_antijam_and_spoof({"rx": raw, "fs": 2_046_000.0, "sat_az_deg": 12.0})
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        out = {"author": "Shahnawaz Khurram", "organization": "Signal Research Lab", "command": "analyze", "cpp17_accelerated": r["cpp_backend"], "input_sha256": sha256_file(args.input), "processing_time_ms": dt_ms, "jammer_suppression_db": r["jammer_suppression_db"], "crpa_corr_snr_db": r["crpa_corr_snr_db"], "est_code_phase_chips": r["est_code_phase_chips"], "sqm_secondary_peak_ratio": r["sqm_secondary_peak_ratio"], "spoofing_detected": r["spoofing_detected"]}
        if args.json_out:
            args.json_out.parent.mkdir(parents=True, exist_ok=True)
            args.json_out.write_text(json.dumps(out, indent=2), encoding="utf-8")
        print(json.dumps(out, indent=2))
        return 0
    if args.cmd == "benchmark":
        rows = []
        for lbl, sp in [("clean-jammed", None), ("spoofed-jammed", 3.5)]:
            r = process_crpa_antijam_and_spoof(synthesize_crpa_gnss_capture(spoof_delay_chips=sp))
            rows.append({"scenario": lbl, "jammer_suppression_db": r["jammer_suppression_db"], "crpa_corr_snr_db": r["crpa_corr_snr_db"], "sqm_ratio": r["sqm_secondary_peak_ratio"], "spoofing_detected": r["spoofing_detected"]})
        print(json.dumps({"author": "Shahnawaz Khurram", "organization": "Signal Research Lab", "command": "benchmark", "results": rows}, indent=2))
        return 0
    ap.print_help()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
