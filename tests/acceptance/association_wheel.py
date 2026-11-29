"""Verify association resources and offline CLI behavior in a regular wheel install."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from importlib.metadata import distribution
from importlib.resources import files
from pathlib import Path
from unittest.mock import patch

import pandas as pd

import zoo_index.association_live as live

ASSETS = (
    "published/data/association_registration.json",
    "published/association-study/cohort-20261104/sample.json",
    "published/association-study/cohort-20261104/protocol.json",
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    module = Path(live.__file__).resolve()
    assert module.is_relative_to(Path(sys.prefix).resolve()), module
    origin = json.loads(distribution("a-share-zoo-garden").read_text("direct_url.json") or "{}")
    assert not origin.get("dir_info", {}).get("editable", False), origin
    root = files("zoo_index").joinpath("_association_data")
    digests = {}
    for asset in ASSETS:
        actual = root.joinpath(asset).read_bytes()
        expected = (args.expected_root / asset).read_bytes()
        assert actual == expected, asset
        digests[asset] = hashlib.sha256(actual).hexdigest()
    entries = json.loads(root.joinpath(ASSETS[1]).read_bytes())["entries"]

    class Source:
        def get_trade_calendar_range(self, start_date, end_date):
            dates = pd.date_range(start_date, end_date)
            return pd.DataFrame(
                {
                    "cal_date": dates.strftime("%Y%m%d"),
                    "is_open": [int(day.weekday() < 5) for day in dates],
                }
            )

        def get_daily(self, day):
            return pd.DataFrame([{"ts_code": e["ts_code"], "close": 10.0} for e in entries])

        def get_adj_factor(self, day):
            return self.get_daily(day).rename(columns={"close": "adj_factor"})

        def get_fund_daily(self, day, code):
            return pd.DataFrame([{"ts_code": code, "close": 4.0}])

        def get_fund_adj(self, day, code):
            return pd.DataFrame([{"ts_code": code, "adj_factor": 2.0}])

    class Broken(Source):
        def get_fund_adj(self, day, code):
            raise RuntimeError("https://synthetic.invalid?token=never-publish")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    output = args.output_dir / "observation.json"
    argv = ["--runtime-dir", str(args.output_dir / "runtime"), "--public-output", str(output)]
    with patch.dict(os.environ, {"TUSHARE_TOKEN": "synthetic-only"}, clear=True):
        with patch.object(live, "TushareClient", return_value=Source()):
            assert live.main(argv) == 0
        report = json.loads(output.read_text())
        assert report["status"] == "registered_observation"
        assert report["input_check"]["complete_stocks"] == 11
        assert report["input_hashes"]["registration"] == digests[ASSETS[0]]
        with patch.object(live, "TushareClient", return_value=Broken()):
            assert live.main(argv) == 1
        failure = json.loads(output.read_text())
        assert failure["failure_stage"] == "get_fund_adj"
        assert "never-publish" not in output.read_text()
        assert "synthetic.invalid" not in output.read_text()
    (args.output_dir / "acceptance.json").write_text(
        json.dumps({"status": "passed", "module": str(module), "asset_sha256": digests}, indent=2)
    )
    print("Installed association resources and offline CLI checks passed")


if __name__ == "__main__":
    main()
