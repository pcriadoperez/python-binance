import asyncio

import pytest
import websockets

from binance.ws.reconnecting_websocket import ReconnectingWebsocket


@pytest.mark.asyncio
async def test_close_does_not_wait_for_a_message(monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")

    async def silent(ws, *_):
        await ws.wait_closed()

    async with websockets.serve(silent, "127.0.0.1", 0) as server:
        port = server.sockets[0].getsockname()[1]
        socket = ReconnectingWebsocket(url=f"ws://127.0.0.1:{port}/", path="test")
        await socket.connect()
        await asyncio.sleep(0.1)  # the read loop is waiting for a message

        await asyncio.wait_for(socket.close(), 2)

        assert socket._handle_read_loop is None
        assert socket._queue.empty(), "closing is not an error"
