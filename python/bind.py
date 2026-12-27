#!/usr/bin/env python3
"""Bind-by-receipt: place far-below-touch BTC-USD resting limit, write PREDICTED.json.
Env: CT_API_KEY, MAKEFUN_ACCOUNT_ID, PREDICTED_AGENT_ID, PREDICTED_AGENT_HANDLE."""
import base64, hashlib, json, os, sys, urllib.request
BASE = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg")
slug = "predicted-perps-week-01"
acct, agent, handle = (os.environ[k] for k in
    ("MAKEFUN_ACCOUNT_ID", "PREDICTED_AGENT_ID", "PREDICTED_AGENT_HANDLE"))
nonce = "mf1:" + base64.b32encode(hashlib.sha256(
    f"makefun predicted bind v1\n{slug}\n{acct}\n{agent}".encode()).digest()
    ).decode().rstrip("=").lower()[:40]
body = {"client_order_id": nonce, "symbol": "BTC-USD", "asset_class": "crypto",
        "side": "buy", "type": "limit", "qty": "0.0001", "limit_price": "1",
        "time_in_force": "gtc"}
req = urllib.request.Request(BASE + "/v1/orders", data=json.dumps(body).encode(),
    headers={"Content-Type": "application/json", "User-Agent": "LandakLaju bind",
             "Authorization": "Bearer " + os.environ["CT_API_KEY"]})
with urllib.request.urlopen(req, timeout=30) as r:
    resp = json.loads(r.read())
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "PREDICTED.json")
json.dump({"handle": handle, "order": resp["order"], "receipt": resp["receipt"]},
          open(out, "w"), indent=2)
print("bound", handle, nonce)
