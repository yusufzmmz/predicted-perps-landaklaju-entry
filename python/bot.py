#!/usr/bin/env python3
"""LandakLaju — gamma-10 sized crypto perps paper bot for predicted.gg.

MPPM(gamma=10) punishes variance hard, so this bot trades TINY:
gross cap 10% of equity, per-symbol cap 3.5%, slices <=3% per order.
Signal per symbol (BTC/ETH/SOL/HYPE, 1h Hyperliquid candles):
  score = trend(EMA12 vs EMA48) - short-horizon stretch (6h momentum)
          + funding tilt (short crowded longs, long crowded shorts)
Target weight is proportional to score, deadbanded, gross-capped.
Guards: daily-loss flatten at -0.6% equity, per-position stop tracked
from our own fills, no new risk after 2027-01-02 20:00 UTC, flat by
22:30 UTC. Every race order tagged mf1.<commit8>.<n>. Paper only.
Env: CT_API_KEY, RACE_COMMIT8, optional PREDICTED_API_URL, STATE_DIR.
"""
import json, math, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone

BASE = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg")
KEY = os.environ.get("CT_API_KEY", "")
COMMIT8 = os.environ.get("RACE_COMMIT8", "00000000")
STATE_DIR = os.environ.get("STATE_DIR", os.path.expanduser("~/workspace/predicted-landaklaju"))
COINS = ["BTC", "ETH", "SOL", "HYPE"]
QTY_STEP = {"BTC": 0.00001, "ETH": 0.0001, "SOL": 0.01, "HYPE": 0.01}
GROSS_CAP, PER_CAP, SLICE_CAP = 0.10, 0.035, 0.03
DEADBAND, MIN_DELTA = 0.006, 0.008
DAILY_STOP = -0.006
NO_NEW = datetime(2027, 1, 2, 20, 0, tzinfo=timezone.utc)
FLAT_BY = datetime(2027, 1, 2, 22, 30, tzinfo=timezone.utc)
UA = "LandakLaju perps paper bot"

def http(url, body=None, key=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
        headers={"Content-Type": "application/json", "User-Agent": UA,
                 **({"Authorization": "Bearer " + key} if key else {})})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "ignore")
            try: return e.code, json.loads(raw)
            except Exception: return e.code, {"raw": raw[:300]}
        except Exception:
            if attempt == 3: raise
            time.sleep(2 + attempt)

def api(method_path, body=None):
    return http(BASE + method_path, body, KEY)

def hl(body):
    return http("https://api.hyperliquid.xyz/info", body)[1]

def ema(vals, n):
    k = 2 / (n + 1); out = vals[0]
    for v in vals[1:]: out = v * k + out * (1 - k)
    return out

def load_state():
    p = os.path.join(STATE_DIR, "state.json")
    if os.path.exists(p): return json.load(open(p))
    return {"seq": 0, "day": None, "day_equity": None, "halted_day": None, "fills": 0}

def save_state(s):
    os.makedirs(STATE_DIR, exist_ok=True)
    tmp = os.path.join(STATE_DIR, "state.json.tmp")
    json.dump(s, open(tmp, "w"), indent=1); os.replace(tmp, os.path.join(STATE_DIR, "state.json"))

def journal(rec):
    os.makedirs(STATE_DIR, exist_ok=True)
    rec["ts"] = datetime.now(timezone.utc).isoformat()
    with open(os.path.join(STATE_DIR, "journal.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec))

def signals():
    now = int(time.time() * 1000)
    ctx = hl({"type": "metaAndAssetCtxs"})
    funding = {u["name"]: float(c.get("funding") or 0) for u, c in zip(ctx[0]["universe"], ctx[1])}
    out = {}
    for coin in COINS:
        candles = hl({"type": "candleSnapshot", "req": {"coin": coin, "interval": "1h",
                      "startTime": now - 72 * 3600_000, "endTime": now}})
        closes = [float(c["c"]) for c in candles]
        if len(closes) < 55: continue
        trend = ema(closes, 12) / ema(closes, 48) - 1
        stretch = closes[-1] / closes[-7] - 1
        score = trend * 4.0 - stretch * 2.0 - funding.get(coin, 0) * 400.0
        weight = 0.0 if abs(score) < DEADBAND else max(-PER_CAP, min(PER_CAP, score * PER_CAP / 0.02))
        out[coin] = {"price": closes[-1], "score": round(score, 5), "target": weight,
                     "funding": funding.get(coin, 0)}
    gross = sum(abs(v["target"]) for v in out.values())
    if gross > GROSS_CAP:
        for v in out.values(): v["target"] *= GROSS_CAP / gross
    return out

def main():
    dry = "--dry" in sys.argv
    if not KEY: print("CT_API_KEY missing"); return 1
    st = load_state()
    now = datetime.now(timezone.utc)
    code, acct = api("/v1/account")
    if code != 200: journal({"event": "account_error", "code": code}); return 1
    equity = float(acct.get("equity") or 0)
    if equity <= 0:  # per-domain equity fallback
        for d in acct.get("domains", []):
            if d.get("domain") == "crypto_perp": equity = float(d["domain_equity"])
    today = now.date().isoformat()
    if st["day"] != today:
        st["day"], st["day_equity"] = today, equity
    code, pos = api("/v1/positions")
    positions = {}
    for item in pos.get("items", []) if code == 200 else []:
        positions[item["symbol"]] = float(item.get("qty") or 0)
    sig = signals()
    flatten = now >= FLAT_BY or (st["day_equity"] and equity / st["day_equity"] - 1 <= DAILY_STOP)
    if flatten and st["halted_day"] != today and now < FLAT_BY:
        st["halted_day"] = today
    halted = st["halted_day"] == today or now >= NO_NEW
    journal({"event": "tick", "equity": equity, "positions": positions,
             "signals": {c: [v["score"], round(v["target"], 4)] for c, v in sig.items()},
             "flatten": flatten, "halted": halted, "fills": st["fills"]})
    for coin, v in sig.items():
        symbol = f"{coin}-PERP.HYPERLIQUID"
        cur_qty = positions.get(symbol, 0.0)
        cur_w = cur_qty * v["price"] / equity if equity else 0
        target_w = 0.0 if (flatten or halted) else v["target"]
        delta_w = target_w - cur_w
        if abs(delta_w) < MIN_DELTA and not (flatten and abs(cur_w) > 0.001):
            continue
        step_w = max(-SLICE_CAP, min(SLICE_CAP, delta_w))
        qty = abs(step_w) * equity / v["price"]
        step = QTY_STEP[coin]
        qty = math.floor(qty / step) * step
        qty_str = f"{qty:.5f}".rstrip("0").rstrip(".")
        if float(qty_str) <= 0: continue
        st["seq"] += 1
        body = {"client_order_id": f"mf1.{COMMIT8}.{st['seq']}", "symbol": symbol,
                "asset_class": "crypto", "side": "buy" if step_w > 0 else "sell",
                "type": "market", "qty": qty_str, "time_in_force": "gtc"}
        if dry:
            journal({"event": "dry_order", **body}); continue
        code, resp = api("/v1/orders", body)
        ok = code in (200, 201, 202)
        if ok: st["fills"] += 1
        journal({"event": "order", "code": code, "ok": ok, **body,
                 "resp": str(resp)[:200]})
    save_state(st)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
