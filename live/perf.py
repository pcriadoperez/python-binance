"""Time the hot paths with real Binance data. Run with PYTHONPATH set to a checkout."""
import asyncio, json, logging, os, statistics, sys, time
from decimal import Decimal
import requests

logging.getLogger().setLevel(logging.WARNING)
D = sys.argv[1]
os.makedirs(D, exist_ok=True)


def fetch(name, url, **params):
    path = os.path.join(D, name)
    if not os.path.exists(path):
        r = requests.get(url, params=params, timeout=60)
        r.raise_for_status()
        open(path, "wb").write(r.content)
    return open(path, "rb").read()


# futures testnet is reachable where the live hosts are not
T = "https://testnet.binancefuture.com/fapi/v1/"
klines = fetch("klines.json", T + "klines", symbol="BTCUSDT", interval="1m", limit=1000)
info = fetch("info.json", T + "exchangeInfo")
# a made-up book with 5,000 levels per side, in the format of GET /api/v3/depth
book = json.dumps({
    "lastUpdateId": 1000,
    "bids": [[f"{90000 - i * 0.01:.8f}", f"{1 + i % 7}.12300000"] for i in range(5000)],
    "asks": [[f"{90000.01 + i * 0.01:.8f}", f"{1 + i % 5}.45600000"] for i in range(5000)],
}).encode()
from binance.client import Client
from binance.async_client import AsyncClient
from binance.ws.depthcache import DepthCache, DepthCacheManager


def med(fn, n, rep=7):
    fn()
    out = []
    for _ in range(rep):
        t = time.perf_counter()
        for _ in range(n):
            fn()
        out.append((time.perf_counter() - t) / n * 1e6)
    return round(statistics.median(out), 1)


res = {}
c = Client(ping=False)


def response(body):
    r = requests.Response()
    r.status_code = 200
    r._content = body
    return r


res["rest klines 1000"] = med(lambda: c._handle_response(response(klines)), 100)
res["rest exchange info"] = med(lambda: c._handle_response(response(info)), 2)
b = json.loads(book)
for conv in (float, Decimal):
    for size in (500, 5000):
        dc = DepthCache("BTCUSDT", conv)
        for x in b["bids"][:size]:
            dc.add_bid(x)
        ups = b["bids"][:100]
        state = [0]

        def cycle(read):
            state[0] += 1
            for i, (p, q) in enumerate(ups):
                dc.add_bid([p, "0.00000000" if (i + state[0]) % 10 == 0 else str(1 + (i + state[0]) % 7)])
            read()

        def top():
            try:
                dc.get_bids(limit=5)
            except TypeError:
                dc.get_bids()[:5]

        k = f"{conv.__name__} {size}"
        res[k + " top5"] = med(lambda: cycle(top), 50 if size == 500 else 10)
        res[k + " all"] = med(lambda: cycle(dc.get_bids), 50 if size == 500 else 10)
        res[k + " no read"] = med(lambda: cycle(lambda: None), 50)


async def snapshot():
    client = AsyncClient()

    async def ob(**kw):
        return b

    client.get_order_book = ob
    m = DepthCacheManager(client, "BTCUSDT")
    await m._init_cache()
    out = []
    for _ in range(50):
        t = time.perf_counter()
        await m._init_cache()
        out.append((time.perf_counter() - t) * 1e6)
    u = b["lastUpdateId"]
    msgs = [{"e": "depthUpdate", "E": 1, "U": u + i + 1, "u": u + i + 1, "b": b["bids"][:100], "a": b["asks"][:100]} for i in range(3000)]
    m._last_update_id = u
    t = time.perf_counter()
    for x in msgs:
        await m._depth_event(x)
    ev = (time.perf_counter() - t) / 3000 * 1e6
    await client.close_connection()
    return statistics.median(out), ev


s, ev = asyncio.run(snapshot())
res["depth snapshot 5000"] = round(s, 1)
res["depth event 100+100"] = round(ev, 1)
print(json.dumps(res))
