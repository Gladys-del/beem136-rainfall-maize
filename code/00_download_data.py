"""Step 0: obtain raw data.

* WFP prices: a snapshot is committed in data/raw/, so this step only downloads it if the
  file is missing (or with --refresh). Re-downloading gives a newer file than the one the
  paper was built on.
* CHIRPS rainfall: monthly GeoTIFFs for Africa are downloaded from Digital Earth Africa's
  public S3 copy into a git-ignored cache (data/raw/chirps_cache/). Files already present
  are skipped, so reruns are quick.
"""
import argparse
import datetime as dt
import json
from concurrent.futures import ThreadPoolExecutor

import boto3
import pandas as pd
import requests
from botocore import UNSIGNED
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

import config

HDX_API = "https://data.humdata.org/api/3/action/package_show?id={id}"


def download_wfp(refresh: bool = False) -> None:
    if config.WFP_FILE.exists() and not refresh:
        print(f"WFP prices: using committed snapshot {config.WFP_FILE.relative_to(config.ROOT)}")
        return
    meta = requests.get(HDX_API.format(id=config.HDX_DATASET_ID), timeout=60).json()
    resources = meta["result"]["resources"]
    # The dataset also has a small 'QuickCharts' CSV (qc_*.csv); we want the full file.
    full = [r for r in resources
            if r["format"].upper() == "CSV" and not r["url"].split("/")[-1].startswith("qc_")]
    if not full:
        raise RuntimeError("No full CSV resource found in the HDX dataset listing.")
    res = full[0]
    config.RAW.mkdir(parents=True, exist_ok=True)
    config.WFP_FILE.write_bytes(requests.get(res["url"], timeout=300).content)
    info = {"dataset": f"https://data.humdata.org/dataset/{config.HDX_DATASET_ID}",
            "resource_url": res["url"], "resource_last_modified": res.get("last_modified"),
            "accessed_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    (config.RAW / "wfp_SOURCE.json").write_text(json.dumps(info, indent=2))
    print("WFP prices: downloaded", info["resource_url"])


def s3_client():
    return boto3.client(
        "s3", region_name=config.CHIRPS_REGION,
        config=Config(signature_version=UNSIGNED,          # public bucket: no account needed
                      connect_timeout=15, read_timeout=60,
                      retries={"max_attempts": 3}, max_pool_connections=16))


def list_available(s3) -> set:
    """All object keys under the CHIRPS prefix (about 1,100 keys, two or three pages)."""
    keys = set()
    for page in s3.get_paginator("list_objects_v2").paginate(
            Bucket=config.CHIRPS_BUCKET, Prefix=config.CHIRPS_PREFIX):
        keys.update(o["Key"] for o in page.get("Contents", []))
    return keys


def download_chirps() -> None:
    config.CHIRPS_CACHE.mkdir(parents=True, exist_ok=True)
    s3 = s3_client()
    try:                                   # fail fast instead of retrying 256 times
        available = list_available(s3)
    except (BotoCoreError, ClientError) as e:
        raise SystemExit(f"Cannot reach s3://{config.CHIRPS_BUCKET}/ "
                         f"({type(e).__name__}). Check your internet connection.")

    months = pd.date_range(config.RAIN_START, config.RAIN_END, freq="MS")
    todo, missing = [], []
    for m in months:
        name = config.chirps_filename(m)
        if config.CHIRPS_PREFIX + name not in available:
            missing.append(f"{m:%Y-%m}")                    # not published (yet)
        elif not (config.CHIRPS_CACHE / name).exists():
            todo.append(name)

    def fetch(name):
        path = config.CHIRPS_CACHE / name
        tmp = path.with_suffix(".part")
        try:
            s3.download_file(config.CHIRPS_BUCKET, config.CHIRPS_PREFIX + name, str(tmp))
            tmp.rename(path)               # rename only when complete: no half-written files
            return None
        except (BotoCoreError, ClientError) as e:
            return f"{name}: {type(e).__name__}"

    print(f"CHIRPS: {len(months) - len(missing)} months published, {len(todo)} to download")
    with ThreadPoolExecutor(max_workers=4) as pool:
        errors = [e for e in pool.map(fetch, todo) if e]
    (config.CHIRPS_CACHE / "MISSING.txt").write_text("\n".join(missing))
    print(f"CHIRPS: downloaded {len(todo) - len(errors)} files; "
          f"months not published: {missing if missing else 'none'}")
    if errors:
        raise SystemExit(f"{len(errors)} downloads failed, e.g. {errors[:3]}. Rerun to resume.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="re-download the WFP file")
    args = ap.parse_args()
    download_wfp(args.refresh)
    download_chirps()
