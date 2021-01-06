import json
import requests
import attr
from myecommshop.settings import GOOGLE_GEOCODE_KEY

@attr.s
class ShipAddr(object):
    """docstring for ShipAddr"""
    shipping_address_1 = attr.ib()
    shipping_city_name = attr.ib()
    shipping_state = attr.ib()
    shipping_zip = attr.ib()
    shipping_country = attr.ib(default=None)
    shipping_address_id = attr.ib(default=None)
    shipping_address_2 = attr.ib(default=None)
    shipping_address_lat = attr.ib(default=None)
    shipping_address_lng = attr.ib(default=None)



def get_address_lat_lng(useraddress):
    address = "%s, %s, %s, %s" % (useraddress.shipping_address_1, useraddress.shipping_city_name, useraddress.shipping_state, useraddress.shipping_zip)
    google_geocode_key = GOOGLE_GEOCODE_KEY
    google_api_response = requests.get('https://maps.googleapis.com/maps/api/geocode/json?address={0}&key={1}'.format(address, google_geocode_key))
    google_api_response_dict = google_api_response.json()

    addr_lat = google_api_response_dict['results'][0]['geometry']['location']['lat']
    addr_lng = google_api_response_dict['results'][0]['geometry']['location']['lng']
    print(addr_lat,addr_lng, "address",useraddress.shipping_address_1 )
    return addr_lat, addr_lng