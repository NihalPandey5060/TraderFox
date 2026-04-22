from binance.client import Client

class BinanceClient:
    def __init__(self, api_key, api_secret):
        self.client = Client(api_key, api_secret)
        self.client.FUTURES_URL = "https://testnet.binancefuture.com/fapi"

    def get_client(self):
        return self.client
    
    # Delegate Binance client methods
    def futures_create_order(self, **kwargs):
        return self.client.futures_create_order(**kwargs)
    
    def futures_exchange_info(self, **kwargs):
        return self.client.futures_exchange_info(**kwargs)
    
    def futures_mark_price(self, **kwargs):
        return self.client.futures_mark_price(**kwargs)