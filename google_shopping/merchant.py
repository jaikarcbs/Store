import os
from requests import request
from .products import ProductManager
from .product_statuses import ProductStatusManager
from google_shopping.oauth import OAuth
from myecommshop import settings


class MerchantBase(object):

    BASE_CONTENT_API_URL = 'https://www.googleapis.com/content/v2'
    oauth_class = OAuth

    # Resource manager classes
    product_manager = ProductManager
    product_status_manager = ProductStatusManager


class Merchant(MerchantBase):

    def __init__(self, merchant_id, country_code, **kwargs):
        self.merchant_id = merchant_id
        self.country_code = country_code
        self.max_results = kwargs.get('max_results', 200)
        self.oauth = self.oauth_class(
            client_id=settings.GOOGLE_SHOPPING_CLIENT_ID,
            client_secret=settings.GOOGLE_SHOPPING_CLIENT_SECRET,
            refresh_token=settings.GOOGLE_SHOPPING_REFRESH_TOKEN,
        )

        self.oauth.refresh_access_token()

        self.products = ProductManager(self)
        self.product_statuses = ProductStatusManager(self)

    def request(self, url, method='POST', *args, **kwargs):
        headers = {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer %s' % self.oauth.access_token
        }
        if 'headers' in kwargs:
            kwargs['headers'].update(headers)
        else:
            kwargs['headers'] = headers
        parse_json = kwargs.pop('json', True)

        response = request(method, url, *args, **kwargs)
        # print(response)
        if parse_json:
            response = response.json()
        return response
