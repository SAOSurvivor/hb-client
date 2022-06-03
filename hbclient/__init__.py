from hbclient import authentication

def HotbitClient(auth):
    if type(auth) == dict:
        from hbclient.web_client import HotbitClient
        return HotbitClient(auth)
    elif type(auth) == list:
        from hbclient.api_client import HotbitClient
        return HotbitClient(auth[0], auth[1])
