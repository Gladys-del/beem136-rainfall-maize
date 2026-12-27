"""Single entry point: python run_all.py

Runs every step in order from the repository root and recreates everything in
data/derived/, output/tables/ and output/figures/. Use --skip-download to reuse already
downloaded CHIRPS files without even checking for new ones.
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = ["00_download_data.py", "01_clean_prices.py", "02_extract_rainfall.py",
         "03_build_panel.py", "04_descriptives.py", "05_estimate.py", "06_bootstrap.py",
         "07_smooth_lags.py", "08_robustness.py", "09_site_clustering.py",
         "10_paper_numbers.py"]

ap = argparse.ArgumentParser()
ap.add_argument("--skip-download", action="store_true")
args = ap.parse_args()

start = time.time()
for step in STEPS:
    if args.skip_download and step.startswith("00_"):
        continue
    print(f"\n=== {step} ===", flush=True)
    t0 = time.time()
    subprocess.run([sys.executable, str(ROOT / "code" / step)], cwd=ROOT, check=True)
    print(f"[{step} finished in {time.time() - t0:.0f}s]")
print(f"\nAll steps finished in {(time.time() - start) / 60:.1f} minutes.")
