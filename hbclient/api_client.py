import hashlib
import requests
import requestsWS

class HotbitClient:
    def __init__(self, api_key, api_secret):
        self.base_url = "https://api.hotbit.io/v2"

        self.api_key = api_key
        self.api_secret = api_secret

        self.ws_session = requestsWS.Session()

    def _ws_get(self, ws_url, session, headers=None, encryption=None, identifiers=None, timeout=None, debug=False):
        return session.get(ws_url, headers=headers, encryption=encryption, identifiers=identifiers, timeout=timeout, debug=debug)

    def _ws_post(self, ws_url, session, headers=None, encryption=None, data=None, json=None, wait_for_response=True, identifiers=None, timeout=None, debug=False):
        return session.post(ws_url, headers=headers, encryption=encryption, data=data, json=json, waitForResponse=wait_for_response, identifiers=identifiers, timeout=timeout, debug=debug)

    def _http_request(self, endpoint, payload, method="GET"):
        if endpoint.split("/")[1] == "p2":
            payload = f"api_key={self.api_key}&{payload}"
            signature = hashlib.md5(f"{payload}&secret_key={self.api_secret}".encode()).hexdigest().upper()
            payload = f"?{payload}&sign={signature}"

        if method == "POST":
            return requests.post(self.base_url + endpoint + payload)
        return requests.get(self.base_url + endpoint + payload)

    def get_server_time(self):
        return self._http_request("/p1/server.time", '').json()

    def get_balance(self):
        return self._http_request("/p2/balance.query", 'assets=[]').json()

    def get_order_book(self, market, interval="0.0000000001", limit=100):
        payload = {
            "method": "depth.query",
            "params": [market.replace("/", ""), limit, interval],
            "id": 100
        }
        return self._ws_post("wss://ws.hotbit.io/v2/", self.ws_session, json=payload, encryption="gzip", identifiers={"id": 100}).json()

    def calculate_price(self, market, side, amount=0):
        resp = self.get_order_book(market)
        if side.lower() == "buy":
            asks = resp["result"]["asks"]
            _amount = 0
            for ask in asks:
                if ask == None:
                    break
                _amount += float(ask[0]) * float(ask[1])
                if _amount >= amount:
                    sell_price = ask[0]
                    break

            return sell_price
        elif side.lower() == "sell":
            bids = resp["result"]["bids"]
            _amount = 0
            for bid in bids:
                if bid == None:
                    break
                _amount += float(bid[0]) * float(bid[1])
                if _amount >= amount:
                    buy_price = bid[0]
                    break

            return buy_price
        else:
            exit(f"hb-client | side must be 'buy' or 'sell'")

    def list_markets(self):
        return self._http_request("/p1/market.list", '').json()

    def get_tickers(self):
        return self._http_request("/p1/allticker", '').json()

    def cancel_order(self, market, order_id):
        return self._http_request("/p2/order.cancel", f"market={market.upper()}&order_id={order_id}").json()

    def place_order(self, market, side, amount, price, isfee=1):
        try:
            if side.upper() == "SELL":
                side = 1
            elif side.upper() == "BUY":
                side = 2
        except Exception:
            pass
        return self._http_request("/p2/order.put_limit", f"market={market.upper()}&side={side}&amount={amount}&price={price}&isfee={isfee}", method="POST").json()
