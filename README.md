# hb-client

Unofficial Python wrapper for the Hotbit exchange. Supports both cookie-based access (no API key needed) and the official REST API.

Coverage is partial — only the most commonly used endpoints are implemented.

## Setup

```
pip install hb-client
```

## Getting started

Pick one of three ways to authenticate, then pass the result to `HotbitClient`.

**Cookie string** (simplest — grab it from your browser's devtools):
```python
import hbclient

auth = hbclient.authentication.cookie("cookie_name=value; another=value")
client = hbclient.HotbitClient(auth)
```

**Email + password** (needs [Anti-Captcha](https://anti-captcha.com/) or [2Captcha](https://2captcha.com/)):
```python
auth = hbclient.authentication.login(
    email="user@example.com",
    password="secret",
    authenticator_code="123456",   # optional TOTP code
    anti_captcha="your-api-key"    # or: two_captcha="your-api-key"
)
client = hbclient.HotbitClient(auth)
```

> Captcha solving costs roughly $0.002–0.003 per login.

**Official API key**:
```python
auth = hbclient.authentication.api(api_key="...", api_secret="...")
client = hbclient.HotbitClient(auth)
```

---

## API reference

### Market data

```python
client.list_markets()                             # all trading pairs
client.get_tickers()                              # ticker data for every market
client.get_order_book("BTC/USDT")                 # bids and asks
client.fetch_price("BTC/USDT")                    # last traded price
client.get_trade_history("BTC/USDT", limit=100)   # recent trades
```

### Pricing

Returns the effective fill price for a given notional amount:

```python
# How much will 500 USDT worth of BTC cost right now?
price = client.calculate_price(market="BTC/USDT", side="buy", amount=500)
```

### Account

```python
client.get_balance()
client.get_server_time()
client.list_orders()              # open/recent orders
```

### Trading

```python
client.place_order(market="BTC/USDT", side="BUY", price=30000, amount=0.001)
client.cancel_order(market="BTC/USDT", order_id="12345678")
```

### Low-level access

Send raw payloads directly if you need an endpoint not covered above:

```python
client.send_ws({"method": "server.time", "params": [], "id": 1})
```
