"""
前回の更新からの「判定の変化」を記録する。

・前回公開した summary.json の判定と比べる（先月比では、月の途中の変化が抜けるため）。
・金融環境は境目を行き来しやすいので、3営業日続いた時だけ「変わった」とする。画面の判定はその日のまま。
・毎朝の予約（workflow_dispatch）が、まだ知らせていない変化だけを通知する。
  知らせた印は workflow_dispatch の時だけ付けるので、修正の反映などで作り直しても通知は抜けない。
"""
from __future__ import annotations

import datetime as dt
import time

import requests

KEEP_DAYS = 60
LABEL = {"good": "良好", "caution": "注意", "warn": "警戒", "na": "データ不足"}


def load_previous(site_url: str | None, offline: bool) -> tuple[dict | None, bool]:
    """前回公開した summary.json。戻り値：(中身, 読めたか)。まだ公開されていない時（404）は (None, True)"""
    if offline or not site_url:
        return None, True
    for attempt in range(3):
        try:
            r = requests.get(f"{site_url.rstrip('/')}/data/summary.json", params={"t": int(time.time())}, timeout=30)
            if r.status_code == 404:
                return None, True
            r.raise_for_status()
            d = r.json()
            if isinstance(d, dict) and d.get("questions"):
                return d, True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(3 * (attempt + 1))
    return None, False


def confirmed_from_days(days: list[str], need: int) -> str | None:
    """日ごとの判定（古い順）から、直近で need 日続いた判定を返す"""
    for end in range(len(days), need - 1, -1):
        w = days[end - need:end]
        if w[0] != "na" and len(set(w)) == 1:
            return w[0]
    return None


def run_length(days: list[str]) -> int:
    n = 0
    while n < len(days) and days[-1 - n] == days[-1]:
        n += 1
    return n


def update(prev: dict | None, prev_ok: bool, q_out: list[dict], day_states: dict[str, list[str]],
           confirm_days: dict[str, int], today: dt.date, event: str) -> dict:
    """day_states は確認日数が必要な問いの、営業日ごとの判定（古い順）"""
    log = (prev or {}).get("change_log") or {}
    base = dict(log.get("states") or {})
    old = {q["id"]: q["state"] for q in (prev or {}).get("questions", [])}
    cutoff = (today - dt.timedelta(days=KEEP_DAYS)).isoformat()
    changes = [dict(c) for c in log.get("changes", []) if c["date"] >= cutoff]
    states, pending = {}, []
    for q in q_out:
        qid, now = q["id"], q["state"]
        need = confirm_days.get(qid, 1)
        days = day_states.get(qid) or [now]
        before = base.get(qid) or (confirmed_from_days(days, need) if need > 1 else None) or old.get(qid) or now
        states[qid] = before
        if now == "na" or now == before:
            continue
        n = run_length(days)
        if need > 1 and n < need:
            pending.append({"id": qid, "name": q["name"], "from": before, "to": now, "days": n, "need": need})
            continue
        states[qid] = now
        changes.append({"date": today.isoformat(), "id": qid, "name": q["name"], "from": before, "to": now,
                        "reason": q["reasons"][1] if len(q["reasons"]) > 1 else "", "notified": False})
    todo = [c for c in changes if not c["notified"]]
    # 知らせる前に元の判定へ戻った時などは、同じ問いの変化を1つにまとめる
    merged: dict[str, dict] = {}
    for c in todo:
        merged[c["id"]] = {**c, "from": merged[c["id"]]["from"]} if c["id"] in merged else c
    notice = "／".join(text(c) for c in merged.values() if c["from"] != c["to"])
    if event == "workflow_dispatch":
        for c in changes:
            c["notified"] = True
    return {"states": states, "changes": changes, "pending": pending, "notice": notice, "compared": prev_ok}


def text(c: dict, reason: bool = True) -> str:
    r = f"（{c['reason']}）" if reason and c.get("reason") else ""
    return f"{c['name']} {LABEL[c['from']]}→{LABEL[c['to']]}{r}"


def headline(res: dict, today: dt.date) -> str:
    t = [text(c, reason=False) for c in res["changes"] if c["date"] == today.isoformat()]
    s = "、".join(t) if t else ("なし" if res["compared"] else "前回の判定を読めず確認できない")
    for p in res["pending"]:
        s += f"（{p['name']}は{LABEL[p['to']]}に変わって{p['days']}営業日目。{p['need']}営業日続いたら変化とする）"
    return "前回からの変化：" + s


def notice_line(res: dict) -> str:
    """毎朝の予約が読む1行"""
    if res["notice"]:
        return "【通知】" + res["notice"]
    return "【通知】なし" if res["compared"] else "【通知】確認できず（前回の判定を読めなかった）"
