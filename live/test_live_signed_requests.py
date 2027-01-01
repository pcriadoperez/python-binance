"""Signed requests with values that change when they are encoded, on demo trading"""

import pytest

from binance.exceptions import BinanceAPIException

SYMBOL = "LTCUSDT"


def _order(price, client_id):
    return {
        "symbol": SYMBOL,
        "side": "BUY",
        "type": "LIMIT",
        "timeInForce": "GTC",
        "quantity": "1",
        "price": str(round(float(price) * 0.8, 1)),
        "newClientOrderId": client_id,
    }


def test_client_order_id_with_reserved_characters(demoClient):
    """Futures ids may contain : and /, which are encoded in the request"""
    import uuid

    client_id = f"py:test/{uuid.uuid4().hex[:16]}"
    price = demoClient.futures_symbol_ticker(symbol=SYMBOL)["price"]
    order = demoClient.futures_create_order(**_order(price, client_id))
    assert order["clientOrderId"] == client_id
    fetched = demoClient.futures_get_order(symbol=SYMBOL, origClientOrderId=client_id)
    assert fetched["orderId"] == order["orderId"]
    canceled = demoClient.futures_cancel_order(
        symbol=SYMBOL, origClientOrderId=client_id
    )
    assert canceled["status"] == "CANCELED"


@pytest.mark.asyncio
async def test_client_order_id_with_reserved_characters_async(demoClientAsync):
    import uuid

    c = demoClientAsync
    client_id = f"py:test/{uuid.uuid4().hex[:16]}"
    price = (await c.futures_symbol_ticker(symbol=SYMBOL))["price"]
    order = await c.futures_create_order(**_order(price, client_id))
    assert order["clientOrderId"] == client_id
    fetched = await c.futures_get_order(symbol=SYMBOL, origClientOrderId=client_id)
    assert fetched["orderId"] == order["orderId"]
    canceled = await c.futures_cancel_order(symbol=SYMBOL, origClientOrderId=client_id)
    assert canceled["status"] == "CANCELED"


@pytest.mark.parametrize("value", ["a b", "a+b", "a&b=c", "a%20b", "ñ", "a:b/c"])
def test_spot_signature_is_accepted(demoClient, value):
    """The id is refused or unknown, but never because of the signature"""
    with pytest.raises(BinanceAPIException) as e:
        demoClient.get_order(symbol="LTCUSDT", origClientOrderId=value)
    assert e.value.code != -1022, e.value
    with pytest.raises(BinanceAPIException) as e:
        demoClient.cancel_order(symbol="LTCUSDT", origClientOrderId=value)
    assert e.value.code != -1022, e.value
    with pytest.raises(BinanceAPIException) as e:
        demoClient.create_test_order(
            symbol="LTCUSDT", side="BUY", type="MARKET", quantity="0", newClientOrderId=value
        )
    assert e.value.code != -1022, e.value


@pytest.mark.asyncio
@pytest.mark.parametrize("value", ["a b", "a+b", "a&b=c", "a%20b", "ñ", "a:b/c"])
async def test_spot_signature_is_accepted_async(demoClientAsync, value):
    with pytest.raises(BinanceAPIException) as e:
        await demoClientAsync.get_order(symbol="LTCUSDT", origClientOrderId=value)
    assert e.value.code != -1022, e.value
    with pytest.raises(BinanceAPIException) as e:
        await demoClientAsync.create_test_order(
            symbol="LTCUSDT", side="BUY", type="MARKET", quantity="0", newClientOrderId=value
        )
    assert e.value.code != -1022, e.value


def test_json_list_parameter(demoClient):
    """Values with quotes, commas and brackets"""
    for method in (demoClient.futures_create_test_order,):
        order = _order(demoClient.futures_symbol_ticker(symbol=SYMBOL)["price"], "py-test")
        assert method(**order) is not None
    price = float(demoClient.futures_symbol_ticker(symbol=SYMBOL)["price"])
    orders = [{k: v for k, v in _order(price, "x").items() if k != "newClientOrderId"}] * 2
    placed = demoClient.futures_place_batch_order(batchOrders=orders)
    assert all("orderId" in order for order in placed), placed
    canceled = demoClient.futures_cancel_orders(
        symbol=SYMBOL, orderidlist=[order["orderId"] for order in placed]
    )
    assert [order.get("status") for order in canceled] == ["CANCELED"] * 2
