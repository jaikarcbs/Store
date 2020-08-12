import datetime
import decimal
import re
import requests

from catalog.models import DeliveryOption, StateProvince, VendorAdminUser
from coupon.models import Coupon
from crispy_forms.bootstrap import FormActions
from crispy_forms.helper import FormHelper
from crispy_forms.layout import (HTML, ButtonHolder, Div, Field, Fieldset,
                                 Layout, Submit)
from dateutil.relativedelta import relativedelta
from django import forms
from django.contrib.auth.models import User
from django.db.models import Prefetch, Q

from myecommshop.settings import ECOMM_COUNTRY
from django.conf import settings
from checkout.forms import get_delivery_options





url = "https://ssapi.shipstation.com/carriers"
key="c87c1deac55a46d4bd82be8c48f8d20e"
secret="aafc37acdca845a8b6b3291101313ca5"
payload = {}
# get_delivery_options
# get_rates ------
# url = "https://ssapi.shipstation.com/shipments/getrates"

#payload =  {
#   "carrierCode": "fedex",
#   "serviceCode": null,
#   "packageCode": null,
#   "fromPostalCode": "78703",
#   "toState": "DC",
#   "toCountry": "US",
#   "toPostalCode": "20500",
#   "toCity": "Washington",
#   "weight": {
#     "value": 3,
#     "units": "ounces"
#   },
#   "dimensions": {
#     "units": "inches",
#     "length": 7,
#     "width": 5,
#     "height": 6
#   },
#   "confirmation": "delivery",
#   "residential": false
# }


def shistation_delivery_options():
    if settings.ALLOW_CLICK_AND_COLLECT:
        choices = [(-1, 'Standard Delivery'),(-2, 'Click and Collect'),]
    else:
        choices = [(-1, 'Standard Delivery'),]

    response = requests.get(url, auth=(key, secret), params=payload)
    response = response.json()
    for resp in response:
        carrier_code = resp.get('code')
        if carrier_code:
            service_url = "https://ssapi.shipstation.com/carriers/listservices?carrierCode={0}".format(carrier_code)
            services = requests.get(service_url, auth=(key, secret), data=payload)
            rates_url = "https://ssapi.shipstation.com/shipments/getrates"
            rates_payload = {
            "carrierCode":carrier_code,
            "fromPostalCode":78703,
            "toState":'DC',
            "toCountry":'US',
            "toPostalCode":20500,
            "toCity":'Washington',
            "weight":{
            "value": 3,
            "units": "ounces"
            },

            }
            services = requests.get(rates_url, auth=(key, secret), data=rates_payload)
            
            for serv in services.json():
                choices.append((serv.get('code'), serv.get('name')))

    # print(choices)
    return choices

class CartDeliveryOptionForm(forms.Form):
       
    def __init__(self, *args, **kwargs):
        super(CartDeliveryOptionForm, self).__init__(*args, **kwargs)


        self.fields['delivery_option'] = forms.ChoiceField(choices=shistation_delivery_options(),
                                                           widget=forms.RadioSelect(),initial='-1', required = True,)
        # select standard shipping
        self.fields['delivery_option'].initial = -1
            # self.fields['avail_credit'].widget = forms.HiddenInput()

        self.helper = FormHelper()
        self.helper.form_tag = False
        

