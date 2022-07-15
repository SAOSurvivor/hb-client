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
