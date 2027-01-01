"""Send each changed path, before and after, to Binance with a made-up API key.

No account is involved: the key does not exist, so nothing can be read or changed.
An existing path answers with an API key error, a path that does not exist with 404.
"""
import json
import sys
import time
import requests

KEY = "A" * 64
endpoints = json.load(open(sys.argv[1]))
s = requests.Session()
s.headers["X-MBX-APIKEY"] = KEY
seen = {}


def probe(method, url, signed):
    if (method, url) in seen:
        return seen[(method, url)]
    params = {"timestamp": int(time.time() * 1000), "signature": "0" * 64} if signed else {}
    try:
        r = s.request(method, url, params=params, timeout=15)
    except Exception as e:
        res = [0, type(e).__name__]
    else:
        try:
            body = r.json()
            res = [r.status_code, body.get("code"), str(body.get("msg"))[:80]] if isinstance(body, dict) else [r.status_code, "list", len(body)]
        except ValueError:
            res = [r.status_code, "not json", r.text[:40]]
        if r.status_code in (418, 429):
            print("RATE LIMITED, stopping")
            sys.exit(1)
    seen[(method, url)] = res
    time.sleep(0.25)
    return res


for host in ("https://api.binance.com/sapi/v1", "https://papi.binance.com/papi/v1", "https://fapi.binance.com/fapi/v1", "https://eapi.binance.com/eapi/v1"):
    print("CONTROL missing path", host, probe("GET", host + "/doesNotExist", True), probe("POST", host + "/doesNotExist", True))
for host in ("https://api.binance.com/sapi/v1/account/status", "https://papi.binance.com/papi/v1/balance", "https://fapi.binance.com/fapi/v2/balance", "https://eapi.binance.com/eapi/v1/position"):
    print("CONTROL real path", host, probe("GET", host, True))
extra = {"name": "margin_manual_liquidation (batch PR)", "old": [["GET", "https://api.binance.com/sapi/v1/margin/manual-liquidation", True]], "new": [["POST", "https://api.binance.com/sapi/v1/margin/manual-liquidation", True]]}
for e in endpoints + [extra]:
    for which in ("old", "new"):
        for method, url, signed in e[which]:
            print(which, e["name"], method, url.split(".com")[1], probe(method, url, signed))
