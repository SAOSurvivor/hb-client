import requests
import requestsWS
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from decimal import *

def _truncate_decimal(value, decimals):
    with localcontext() as ctx:
        ctx.rounding = ROUND_DOWN
        return round(value, decimals)

class HotbitClient:
    def __init__(self, auth):
        print("Bypassing Cloudflare — allow up to 5s")
        driver = uc.Chrome()
        driver.implicitly_wait(15)
        driver.get("https://www.hotbit.io/")
        driver.find_element(By.XPATH, '/html/body/div[1]/div[1]/div[1]/div/div[1]/p[1]')

        browser_cookies = driver.get_cookies()
        ua = driver.execute_script("return navigator.userAgent")

        cf_cookie = [c for c in browser_cookies if c['name'] == 'cf_clearance'][0]['value']
        self.cookies = {"cf_clearance": cf_cookie}
        self.headers = {"user-agent": ua}
        driver.close()
        print('Cloudflare bypassed successfully')

        self.session = requests.Session()
        self.ws_session = requestsWS.Session()

        for key, value in auth.items():
            self.session.cookies.set(key, value, domain="hotbit.io")

        self.session.headers['User-Agent'] = ua
        self.session.headers['referer'] = 'https://www.hotbit.io/dw'
        resp = self.session.get('https://www.hotbit.io/v1/info?platform=web', headers=self.headers, cookies=self.cookies)

        if resp.json()['Msg'] != 'success' or resp.status_code != 200:
            print(resp.content)
            exit(resp.status_code)

        where_from = resp.json()["Content"]["user_sign"]["from"]
        sign = resp.json()["Content"]["user_sign"]["sign"]
        time = resp.json()["Content"]["user_sign"]["time"]
        self.uid = resp.json()["Content"]["user_sign"]["uid"]

        self.auth_payload = {
            "id": 300,
            "method": "server.auth2",
            "params": [self.uid, time, where_from, sign]
        }
        self._ws_post('wss://ws.hotbit.io/', self.ws_session, json=self.auth_payload, encryption="gzip", identifiers={"id": 300})

        ping_payload = {
            "method": "server.ping",
            "params": [],
            "id": 104
        }
        self.ws_session.keepConnection('wss://ws.hotbit.io/', interval=20, json=ping_payload)

        self.precision_map = {}
        for market in self.list_markets():
            self.precision_map[market["name"]] = market["money_prec"]

    def _ws_get(self, ws_url, session, headers={}, encryption=None, identifiers=None, timeout=None, debug=False):
        try:
            return session.get(ws_url, headers=headers, encryption=encryption, identifiers=identifiers, timeout=timeout, debug=debug)
        except Exception:
            session.wsData = {"CURRENT_URL": None}
            session.post('wss://ws.hotbit.io/', json=self.auth_payload, encryption="gzip", identifiers={"id": 300})
            return session.get(ws_url, headers=headers, encryption=encryption, identifiers=identifiers, timeout=timeout, debug=debug)

    def _ws_post(self, ws_url, session, headers={}, encryption=None, data=None, json=None, wait_for_response=True, identifiers=None, timeout=None, debug=False):
        try:
            return session.post(ws_url, headers=headers, encryption=encryption, data=data, json=json, waitForResponse=wait_for_response, identifiers=identifiers, timeout=timeout, debug=debug)
        except Exception:
            session.wsData = {"CURRENT_URL": None}
            session.post('wss://ws.hotbit.io/', json=self.auth_payload, encryption="gzip", identifiers={"id": 300})
            return session.post(ws_url, headers=headers, encryption=encryption, data=data, json=json, waitForResponse=wait_for_response, identifiers=identifiers, timeout=timeout, debug=debug)

    def get_server_time(self):
        payload = {
            "method": "server.time",
            "params": [],
            "id": 10
        }
        resp = self._ws_post('wss://ws.hotbit.io/', self.ws_session, json=payload, encryption="gzip", identifiers={"id": 10})
        return resp.json()

    def get_balance(self):
        payload = {
            "id": 405,
            "method": "balance.query",
            "params": []
        }
        resp = self._ws_post('wss://ws.hotbit.io/', self.ws_session, json=payload, encryption="gzip", identifiers={"id": 405})
        return resp.json()

    def get_order_book(self, market, interval="1e-8", limit=100):
        market = market.replace("/", "")
        payload = {
            "method": "depth.query",
            "params": [market, limit, interval],
            "id": 20
        }
        resp = self._ws_post('wss://ws.hotbit.io/', self.ws_session, json=payload, encryption="gzip", identifiers={"id": 20})
        return resp.json()

    def list_orders(self, offset=0, limit=50):
        payload = {
            "method": "order.query",
            "params": [[], offset, limit],
            "id": 13
        }
        resp = self._ws_post('wss://ws.hotbit.io/', self.ws_session, json=payload, encryption="gzip", identifiers={"id": 13})
        return resp.json()

    def calculate_price(self, market, side, amount=0):
        market = market.replace("/", "")
        payload = {
            "method": "depth.query",
            "params": [market, 100, "1e-8"],
            "id": 20
        }
        resp = self._ws_post('wss://ws.hotbit.io/', self.ws_session, json=payload, encryption="gzip", identifiers={"id": 20})
        if side.lower() == "buy":
            asks = resp.json()["result"]["asks"]
            _amount = 0
            for ask in asks:
                if ask == None:
                    break
                _amount += float(ask[0]) * float(ask[1])
                if _amount >= amount:
                    sell_price = ask[0]
                    break

            return float(_truncate_decimal(Decimal(sell_price), self.precision_map[market]))
        elif side.lower() == "sell":
            bids = resp.json()["result"]["bids"]
            _amount = 0
            for bid in bids:
                if bid == None:
                    break
                _amount += float(bid[0]) * float(bid[1])
                if _amount >= amount:
                    buy_price = bid[0]
                    break

            return float(_truncate_decimal(Decimal(buy_price), self.precision_map[market]))
        else:
            exit(f"hb-client | side must be 'buy' or 'sell'")

    def list_markets(self):
        resp = self.session.get("https://api.hotbit.io/api/v1/market.list")
        if resp.json()["error"] != None:
            print(resp.content)
            exit(resp.status_code)
        return resp.json()["result"]

    def get_tickers(self):
        resp = self.session.get("https://api.hotbit.io/api/v1/allticker")
        return resp.json()["ticker"]

    def cancel_order(self, market, order_id):
        market = market.replace("/", "")
        payload = {
            "market": market.upper(),
            "order_id": order_id
        }
        resp = self.session.post("https://www.hotbit.io/v1/order/cancel?platform=web", headers=self.headers, data=payload, cookies=self.cookies)
        return resp.json()

    def place_order(self, price, amount, market, side, type="LIMIT", hide=False, use_discount=False):
        asks = self.get_order_book(market)["result"]["asks"]
        decimals = 0
        for ask in asks[:2]:
            if "." in ask[1]:
                decimals = len(ask[1].split(".")[1])

        payload = {
            "price": price,
            "quantity": _truncate_decimal(amount, decimals),
            "market": market,
            "side": side.upper(),
            "type": type.upper(),
            "hide": hide,
            "use_discount": use_discount
        }
        resp = self.session.post("https://www.hotbit.io/v1/order/create?platform=web", headers=self.headers, cookies=self.cookies, data=payload)
        return resp.json()

    def fetch_price(self, market):
        market = market.replace("/", "")
        payload = {
            "method": "price.query",
            "params": [market],
            "id": 100
        }
        resp = self.ws_session.post('wss://ws.hotbit.io/', json=payload, encryption="gzip", identifiers={"id": 100})
        return resp.json()

    def get_trade_history(self, market, limit, last_id=0):
        payload = {
            "market": market,
            "limit": limit,
            "last_id": last_id
        }
        resp = self.session.post(f'https://api.hotbit.io/api/v1/market.deals?market={market}&limit={limit}&last_id={last_id}', data=payload, headers=self.headers, cookies=self.cookies)
        return resp.json()

    def subscribe_all_states(self, receiver):
        payload = {
            "method": "state.subscribeall",
            "params": [],
            "id": 402
        }
        self._ws_post('wss://ws.hotbit.io/', self.ws_session, json=payload, encryption="gzip", wait_for_response=False)

        while True:
            resp = self._ws_get('wss://ws.hotbit.io/', self.ws_session, encryption="gzip", identifiers={"id": 0})
            receiver(resp.json())

    def send_ws(self, payload):
        resp = self._ws_post('wss://ws.hotbit.io/', self.ws_session, json=payload, encryption="gzip").text
        return resp

    def send_http(self, url, payload):
        resp = self.session.post(url, json=payload).text
        return resp
