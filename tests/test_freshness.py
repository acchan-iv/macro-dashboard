"""更新遅れの判定のテスト：python tests/test_freshness.py"""
import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_data import freshness  # noqa: E402

IND = {i["id"]: i for i in json.loads((ROOT / "config" / "indicators.json").read_text(encoding="utf-8"))["indicators"]}
CASES = [
    # 指標, 最新データの日付, 更新日, 遅れと出すか, 説明
    ("dollar", "2026-12-24", "2027-01-01", False, "祝日の週の8日前は正常"),
    ("dollar", "2026-12-24", "2027-01-05", False, "月曜の公表前（12日前）は正常"),
    ("dollar", "2026-12-18", "2026-12-29", False, "通常の週の火曜（11日前）は正常"),
    ("dollar", "2026-12-24", "2027-01-07", False, "14日前までは正常"),
    ("dollar", "2026-12-24", "2027-01-08", True, "15日前は遅れ"),
    ("dgs10", "2026-12-24", "2027-01-01", True, "ほかの日次の指標は今までどおり8日前で遅れ"),
    ("dgs10", "2026-12-25", "2027-01-01", False, "ほかの日次の指標は7日前まで正常"),
]
ng = 0
for iid, last, today, want, label in CASES:
    got = freshness(pd.Timestamp(last), IND[iid], dt.date.fromisoformat(today))["stale"]
    print("OK" if got == want else "NG", iid, label)
    ng += got != want
sys.exit(1 if ng else 0)
