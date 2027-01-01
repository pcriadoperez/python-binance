<!-- claude-projects-attribution: {"github_login":"pcriadoperez"} -->

Bugs found by auditing the code, including a comparison of the request each sync and async method builds. Each fix has a regression test. Except for the COIN-M batch cancel problem (#1332) and the camelCase id lists (#1185), I found no open report of these.

**Orders and authentication**
- `futures_coin_place_batch_order` and `futures_coin_cancel_orders` url-encoded their list twice, so it did not arrive as JSON. Related to #1332.
- `options_place_batch_order` sent a Python `repr` under the wrong parameter name (`batchOrders`, documented as `orders`). `batchOrders` is still accepted as an argument.
- Futures batch orders broke with booleans (Binance refuses JSON `false` with -1102, so values are sent as strings), with any extra argument such as `recvWindow`, and with Ed25519/RSA keys. They also wrote the generated client order id into the caller's orders, so sending the same list again reused the id.
- Batch cancel also accepts `orderIdList` / `origClientOrderIdList` and JSON strings (#1185).
- Ed25519/RSA signatures were url-encoded inside the JSON of futures WebSocket API requests.
- Ed25519 keys with a passphrase or Windows line endings were treated as RSA and rejected.
- `recvWindow` passed by the caller was always replaced by the default of 10000.

**WebSockets**
- An error response that matched no pending request (for example `id: null` when a key becomes invalid) stopped the WebSocket API reader, and every later request timed out.
- `futures_ticker_socket()` and `futures_coin_ticker_socket()` (and other all-market streams) returned the same connection, so the second caller got the wrong market.
- With `time_unit` set, multiplex stream URLs were malformed and closed sockets were reused.
- The spot depth cache fetched the snapshot again when the first update overlapped it, and applied updates older than the new snapshot.
- The options depth cache kept price levels that had left the book.

**Historical klines**
- `1M` raised `TypeError` when a page was full, for example with `limit=3`.
- The candle at `end_str` was dropped when it fell on a page boundary.
- With `limit`, one unnecessary request was made after the limit was reached.

**AsyncClient only**
- `get_all_tickers(symbol=...)` always raised `TypeError`. It now returns a list with one ticker.
- `margin_manual_liquidation` used GET instead of POST.
- Error messages for non-JSON responses showed a method object instead of the body.
- `close_connection` left the futures WebSocket API connections open.

**Behaviour changes to be aware of**
- A `recvWindow` that was ignored until now takes effect.
- `get_historical_klines` can return one more candle than before when `end_str` is on a page boundary.

**Testing**

- `tests/test_live_batch_orders.py` has 12 tests against Binance. All passed in the CI jobs of this pull request that ran them (Python 3.8 and 3.9).
- On futures testnet, the USD-M and COIN-M batch orders, sync and async, all fail on master (-1130 and -1022) and pass here. Multiplex sockets with `time_unit` answer HTTP 400 on master and work here.
- The live tests also found that a request sent while the WebSocket API was reconnecting timed out, because it opened a second connection that nobody read. Requests now wait for the reconnect, up to 10 seconds. Closing a socket during a reconnect no longer hangs.
- **Not tested live:** options batch orders and `margin_manual_liquidation`. Binance has no testnet for these that I could use.
- CI is red because of 15 tests that also fail on master. The rest of the suite has no new failure compared with master on Python 3.13. Ruff and Pyright pass.
