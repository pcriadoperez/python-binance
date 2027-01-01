<!-- claude-projects-attribution: {"github_login":"pcriadoperez"} -->

This includes the commit from the pull request "fix: batch orders, WebSocket API recovery, depth cache resync and other bugs". Merge that one first.

Signed requests were signed over the plain parameter values, and then encoded by `requests` or `aiohttp` when sending. For values that encoding changes (`:`, `/`, spaces, `&`, `+`, non-ASCII), such as a client order id or a withdrawal name, the signature did not match the request.

Binance requires the payload to be percent-encoded before signing and rejects other requests with `-1022 INVALID_SIGNATURE` since 2026-01-15 ([change log](https://developers.binance.com/en/docs/products/algo/change-log)).

Signed REST requests are now encoded once in `BaseClient`, and the signed string is sent unchanged, in both clients and for HMAC, RSA and Ed25519 keys. Requests without a signature and WebSocket API requests are unchanged.

**Behaviour change:** callers that percent-encoded a value themselves should now pass it plain, because every value is encoded. Only the lists of batch requests may still be passed already encoded. Leaving values that look encoded alone would let a value such as `x%20&amount=999` add a parameter to a signed request.

**Testing**

- On futures testnet, an order with the client order id `py:test/…` fails on master with -1022. Here it can be placed, fetched and cancelled by that id, sync and async (`tests/test_live_signed_requests.py`).
- The spot tests in that file have not run yet, because the hosts are blocked where this was written. The CI of this pull request runs them.
- A local server checks the signature against the exact bytes received, for GET, POST and DELETE.
- The rest of the suite has no new failure compared with master on Python 3.13. Ruff and Pyright pass.
