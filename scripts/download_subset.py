"""Download a BigO(Bench) subset (or fall back to built-in mini dataset)."""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "src"))

from bigobench.data_layer import download_subset  # noqa: E402
from bigobench.utils import load_config, setup_logging  # noqa: E402


def main() -> int:
    setup_logging()
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HERE / "config.yaml"))
    ap.add_argument("--size", type=int)
    ap.add_argument("--output", type=str)
    args = ap.parse_args()

    cfg = load_config(args.config)
    ds_cfg = cfg["dataset"]
    size = args.size or ds_cfg["subset_size"]
    output = Path(args.output or HERE / ds_cfg["output_path"])

    n = download_subset(
        output,
        subset_size=size,
        difficulty_balance=ds_cfg.get("difficulty_balance"),
        hf_repo=ds_cfg["hf_repo"],
    )
    logging.info("Wrote %d problems to %s", n, output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
