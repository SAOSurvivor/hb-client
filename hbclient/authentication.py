import base64
from anticaptchaofficial.geetestproxyless import *
from twocaptcha import TwoCaptcha
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5 as Cipher_PKCS1_v1_5

def _(status):
    pass

def login(email="", password="", phone="", authenticator_code="", anti_captcha=None, two_captcha=None, logger=_):
    if password == "":
        exit("hb-client | Please provide a password")
    elif email == "" and phone == "":
        exit("hb-client | Please provide an email or phone number")
    elif anti_captcha == None and two_captcha == None:
        exit("hb-client | Please provide a captcha key")

    session = requests.session()

    session.get("http://hotbit.pro/")

    headers = {
        "accept": "application/json, text/plain, */*",
        "accept-language": "da-DK,da;q=0.9,en-US;q=0.8,en;q=0.7",
        "cache-control": "no-cache",
        "pragma": "no-cache",
        "referer": "https://www.hotbit.pro/",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "sec-gpc": "1",
        "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/98.0.4758.102 Safari/537.36",
    }
    resp = session.get("https://www.hotbit.pro/v1/info?platform=web", headers=headers)
    if resp.status_code != 200 or resp.json()["Msg"] != "success":
        print(resp.content)
        exit(resp.status_code)
    pkey_b64 = base64.b64decode(resp.json()["Content"]["pkey"].encode()).decode()
    pkey = RSA.importKey(pkey_b64)
    cipher = Cipher_PKCS1_v1_5.new(pkey)

    email = base64.b64encode(cipher.encrypt(email.encode())).decode()
    phone = base64.b64encode(cipher.encrypt(phone.encode())).decode()
    password = base64.b64encode(cipher.encrypt(password.encode())).decode()
    if authenticator_code:
        authenticator_code = base64.b64encode(cipher.encrypt(authenticator_code.encode())).decode()

    headers = {
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'en-DK,en;q=0.9,da-DK;q=0.8,da;q=0.7,en-US;q=0.6',
        'referer': 'https://www.hotbit.pro/login',
        'sec-ch-ua': '" Not A;Brand";v="99", "Chromium";v="98", "Google Chrome";v="98"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Linux"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-origin',
        'user-agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/98.0.4758.102 Safari/537.36',
    }
    resp = session.get("https://www.hotbit.pro/v1/security/gtcode?source=web&scene=login&platform=web", headers=headers)
    if resp.status_code != 200:
        print(resp.content)
        exit(resp.status_code)

    logger("Solving captcha")

    if anti_captcha:
        solver = geetestProxyless()
        solver.set_key(anti_captcha)
        solver.set_website_url("https://www.hotbit.pro/")
        solver.set_gt_key(resp.json()["Content"]["captcha_id"])
        solver.set_challenge_key(resp.json()["Content"]["challenge"])

        result = solver.solve_and_return_solution()
        if result == 0:
            exit(f"task finished with error {solver.error_code}")

        geetest_challenge = result["challenge"]
        geetest_validate = result["validate"]
        geetest_seccode = result["seccode"]
    elif two_captcha:
        solver = TwoCaptcha(two_captcha)
        result = solver.geetest(gt=resp.json()["Content"]["captcha_id"],
                                challenge=resp.json()["Content"]["challenge"],
                                url='https://www.hotbit.pro/')

        geetest_challenge = result["code"]["geetest_challenge"]
        geetest_validate = result["code"]["geetest_validate"]
        geetest_seccode = result["code"]["geetest_seccode"]

    logger("Captcha solved")

    _encode_map = {
        "+": "%2B",
        "/": "%2F",
        "=": "%3D",
        "|": "%7C"
    }

    def _encode_field(string):
        for key, value in _encode_map.items():
            string = string.replace(key, value)
        return string

    payload = \
        "type=1&" \
        f"email={_encode_field(email)}&" \
        f"phone={_encode_field(phone)}&" \
        f"captcha={_encode_field(authenticator_code)}&" \
        f"password={_encode_field(password)}&" \
        f"geetest_challenge={_encode_field(geetest_challenge)}&" \
        f"geetest_validate={_encode_field(geetest_validate)}&" \
        f"geetest_seccode={_encode_field(geetest_seccode)}&" \
        "geetest_success=1&" \
        "source=web&" \
        "scene=login"

    logger("Logging in ...")
    headers = {
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'en-DK,en;q=0.9,da-DK;q=0.8,da;q=0.7,en-US;q=0.6',
        'client': '1',
        'content-length': str(len(payload)),
        'content-type': 'application/x-www-form-urlencoded',
        'origin': 'https://www.hotbit.pro',
        'referer': 'https://www.hotbit.pro/login',
        'sec-ch-ua': '" Not A;Brand";v="99", "Chromium";v="98", "Google Chrome";v="98"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Linux"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-origin',
        'user-agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/98.0.4758.102 Safari/537.36',
    }
    session.post("https://www.hotbit.pro/v1/account/login?platform=web", headers=headers, data=payload)

    return session.cookies.get_dict()


def cookie(cookies):
    if type(cookies) == dict:
        pass
    elif type(cookies) == str:
        _cookies = cookies.split("; ")
        cookies = {}
        for item in _cookies:
            parts = item.split("=")
            cookies[parts[0]] = parts[1]
    else:
        exit(f"hb-client | Type: {type(cookies)} is not supported for cookies")

    return cookies

def api(api_key, api_secret):
    return [api_key, api_secret]
