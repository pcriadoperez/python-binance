<!-- claude-projects-attribution: {"github_login":"pcriadoperez"} -->

## Problem

`user_socket`, `margin_socket` and `isolated_margin_socket` subscribe through the shared WebSocket API connection. When that connection drops, `ws_api` reconnects but nothing subscribes again. The socket reports the disconnect and then `recv()` waits forever with no events. #1682 described the same problem and was closed without being merged.

## Change

- `WebsocketAPI` runs registered callbacks each time it connects, in a separate task so the read loop can deliver their responses.
- `KeepAliveWebsocket` uses this to subscribe again and route the new subscription ID to its queue. It retries up to 5 times, then puts an error message on the queue.

## Testing

`tests/test_ws_api_resubscribe.py` runs against a local server and covers a reconnect with two sockets, a retry after a rejected subscribe and a closed socket. All three tests fail on master and pass here with websockets 13.1 and 17.4, as do the existing reconnect and error propagation tests. Pyright and Ruff pass.

Not tested against Binance itself, as that needs API keys.

`tests/test_live_resubscribe.py` drops the connection twice on demo trading and expects the events of a new order each time. It has not run yet, because the host is blocked where this was written. The CI of this pull request runs it.
