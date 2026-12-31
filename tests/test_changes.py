"""前回からの変化と通知のテスト：python tests/test_changes.py"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import changes as C  # noqa: E402

ng = 0


def check(label, ok, info=""):
    global ng
    print("OK" if ok else "NG", label, info)
    ng += not ok


def qs(jobs, fin):
    return [{"id": "jobs", "name": "雇用", "state": jobs, "reasons": ["値", "理由A"]},
            {"id": "financial", "name": "金融環境", "state": fin, "reasons": ["値", "理由B"]}]


D = dt.date(2027, 1, 1)
NEED = {"financial": 3}
W, K = "warn", "caution"


def step(prev, jobs, days, day, event="workflow_dispatch", ok=True):
    q = qs(jobs, days[-1])
    return {"questions": q, "change_log": C.update(prev, ok, q, {"financial": days}, NEED, day, event)}


s0 = step({"questions": qs(K, K)}, K, [W, W, W, K, K], D)
log = s0["change_log"]
check("初回：2営業日目はまだ変化にしない", log["notice"] == "" and log["pending"][0]["days"] == 2, C.headline(log, D))
check("通知なしの行", C.notice_line(log) == "【通知】なし")
s1 = step(s0, K, [W, W, W, K, K, K], D + dt.timedelta(1), "push")
check("3営業日目に変化", s1["change_log"]["notice"] == "金融環境 警戒→注意（理由B）", C.headline(s1["change_log"], D + dt.timedelta(1)))
check("修正の反映では知らせた印を付けない", not s1["change_log"]["changes"][-1]["notified"])
s2 = step(s1, K, [W, W, W, K, K, K], D + dt.timedelta(4))
check("次の予約で抜けずに知らせる", "金融環境 警戒→注意" in s2["change_log"]["notice"])
s3 = step(s2, K, [W, W, K, K, K, K], D + dt.timedelta(5))
check("二度は知らせない", s3["change_log"]["notice"] == "" and C.headline(s3["change_log"], D + dt.timedelta(5)) == "前回からの変化：なし")
s4 = step(s3, "good", [W, K, K, K, K, W], D + dt.timedelta(6))
check("ほかの問いはその日に変化。金融環境の1日だけの動きは入れない", s4["change_log"]["notice"] == "雇用 注意→良好（理由A）", C.headline(s4["change_log"], D + dt.timedelta(6)))
s5 = step(s4, "good", [K, K, K, K, W, K], D + dt.timedelta(7))
check("1日で戻れば変化なし・確認中も消える", s5["change_log"]["notice"] == "" and not s5["change_log"]["pending"])
a = step(s5, K, [K] * 5, D + dt.timedelta(8), "push")
b = step(a, "good", [K] * 5, D + dt.timedelta(9))
check("知らせる前に元へ戻れば通知しない", b["change_log"]["notice"] == "")
c = step(s5, "na", [K] * 5, D + dt.timedelta(8))
check("データ不足は変化にしない", c["change_log"]["notice"] == "" and c["change_log"]["states"]["jobs"] == "good")
d = step(None, K, [K] * 5, D, ok=False)
check("前回を読めない時は、そう出す", C.notice_line(d["change_log"]).startswith("【通知】確認できず") and "確認できない" in C.headline(d["change_log"], D))
e = step(None, K, [K] * 5, D)
check("初めての公開は変化なし", e["change_log"]["notice"] == "")
check("古い記録は60日で消える", step(s4, "good", [K] * 5, D + dt.timedelta(100))["change_log"]["changes"] == [])
sys.exit(1 if ng else 0)
