<!-- claude-projects-attribution: {"github_login":"pcriadoperez"} -->

## Problem

`user_socket`, `margin_socket` and `isolated_margin_socket` subscribe through the shared WebSocket API connection. When that connection drops, `ws_api` reconnects but nothing subscribes again. The socket reports the disconnect and then `recv()` waits forever with no events. #1682 described the same problem and was closed without being merged.

## Change

- `WebsocketAPI` runs registered callbacks each time it connects, in a separate task so the read loop can deliver their responses.
- `KeepAliveWebsocket` uses this to subscribe again and route the new subscription ID to its queue. It retries up to 5 times, then puts an error message on the queue.

## Testing

`tests/test_ws_api_resubscribe.py` runs against a local server and covers a reconnect with two sockets, a retry after a rejected subscribe and a closed socket. All three tests fail on master and pass here with websockets 13.1 and 17.4, as do the existing reconnect and error propagation tests. Pyright and Ruff pass.

`tests/test_live_resubscribe.py` drops the connection twice on demo trading and expects the events of a new order each time. It passed in the CI jobs of this pull request that ran it (Python 3.8 and 3.9).

CI is red because of 15 tests that also fail on master, and options tests that hit a rate limit ban of the CI proxy. `test_user_socket_filter` also failed once, because of an extra CANCELED event. Other runs share that demo account, which is the likely cause.

**Merge #1717 first.** Without it, a request sent at the same moment as the reconnect can fail and, rarely, stop the read loop, so the subscription is lost. With both changes merged locally, the subscription came back in every run of that test.
