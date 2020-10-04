import datetime
import decimal
import re
import requests
import json
import logging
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
from . import cart2 as cart
from accounts.models import UserProfile
from . import views
from catalog.models import Vendor
logger = logging.getLogger(__name__)
# import pycountry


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


def shistation_delivery_options(request):
    if settings.ALLOW_CLICK_AND_COLLECT:
        choices = [(-1, 'Standard Delivery'),(-2, 'Click and Collect'),]
    else:
        choices = [(-1, 'Standard Delivery'),]

    if request.user.is_authenticated and request.user.is_staff == False and request.user.is_superuser == False:
        cart_id  = None
        vendor_qs = Vendor.objects.filter(status='approved')
        vendor_dict = dict([(str(v.id), v) for v in vendor_qs])
        is_single_vendor_cart,current_vendor=views.get_cart_vendors(request,cart_id,vendor_dict)
        user = request.user
        userprofile_ins = UserProfile.objects.get(user__username=user)
        # user_postcode = userprofile_ins.shipping_zip
        cart_items = cart.get_cart_items(request, cart_id)

        if userprofile_ins.shipping_city_name:
            tocity = userprofile_ins.shipping_city_name
        else:
            tocity = userprofile_ins.shipping_city2

        tostate = userprofile_ins.shipping_county
        # user_country= userprofile_ins.shipping_country
        # countries_iso = {}
        # for country in pycountry.countries:
        #     countries_iso[country.name] = country.alpha_2

        # toCountry = countries_iso.get(user_country, None)
        toCountry= settings.ECOMM_COUNTRY
        
        total_weight = 0
        fromPostalCode_list = []
        for i in cart_items:
            total_weight += int(i.vendor_product.product.weight_in_grams) * i.quantity
            if i.vendor_product.vendor not in fromPostalCode_list:
                fromPostalCode_list.append(i.vendor_product.vendor)
        
        try:
            carriers = requests.get(url, auth=(key, secret), params=payload)
            carriers = carriers.json()
            for carrier in carriers:
                carrier_code = carrier.get('code')
                if carrier_code:
                   
                    # rates_url = "https://ssapi.shipstation.com/shipments/getrates"
                    for fromPostalCode in fromPostalCode_list:
                        rates_payload =json.dumps( {
                        "carrierCode":carrier_code,
                        "fromPostalCode":fromPostalCode.zipcode,
                        "toState":tostate,
                        "toCountry":toCountry,
                        "toPostalCode":userprofile_ins.shipping_zip,
                        "toCity":tocity,
                        "weight":{
                        "value": str(total_weight),
                        "units": "ounces"
                        },

                        })

                        # print(rates_payload,'skskdj')
                        # headers = {
                        #       'Content-Type': 'application/json'
                        # }
                        # rates = requests.post(rates_url, auth=(key, secret), headers=headers, data=rates_payload)
                        # print(rates,'dkdkddk')
                        # print(rates.text.encode('utf8'))
                        # for serv in rates.json():
                        #     name = serv.get('serviceName')+"-" + serv.get('shipmentCost')
                        #     choices.append((serv.get('serviceCode'), name))
                    service_url = "https://ssapi.shipstation.com/carriers/listservices?carrierCode={0}".format(carrier_code)
                    services = requests.get(service_url, auth=(key, secret), data=payload)
                    print(services)
                    for serv in services.json():
                        name = serv.get('name')
                        code = carrier_code+"-"+serv.get('code')+"-" + "1"
                        choices.append((code, name))
        except Exception as e:
            logger.exception("Error while fetching Shipstation Services - %s" % (e))

    # print(choices)
    return choices

from checkout.models import DelChoiceSvcCodeMap, SvcCodeDelSlotMap, ServiceCode
from datetime import datetime, timedelta
class CartDeliveryOptionForm(forms.Form):
       
    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request")
        self.del_choice = None
        if 'del_choice' in kwargs:
            self.del_choice = kwargs.pop("del_choice")
        super(CartDeliveryOptionForm, self).__init__(*args, **kwargs)
        if settings.ECOMM_COUNTRY == "UK":
            self.fields['delivery_option'] = forms.ChoiceField(choices=get_delivery_options(),
                                                               widget=forms.RadioSelect(),initial='-1', required = True,)
        else:
            self.fields['delivery_option'] = forms.ChoiceField(choices=get_delivery_options(),
                                                               widget=forms.RadioSelect(),initial='-1', required = True,)
        del_slot_choices = []
        # print(self.del_choice,"self.del_choice")
        if self.del_choice and self.del_choice not in ["-1","-2"]:
            servicecode_instance = ServiceCode.objects.get(id=self.del_choice)
            deltypes = DelChoiceSvcCodeMap.objects.filter(svc_code_id=self.del_choice)
            delslots = SvcCodeDelSlotMap.objects.filter(svc_code_id=self.del_choice)
            today_date = datetime.today()
            current_time = today_date.time()
            current_time_plus_two = today_date + timedelta(hours=2)
            today_weekday = today_date.weekday()
            # if servicecode_instance.is_weekday:
            if servicecode_instance.is_sat:
                if today_weekday == 5:
                    next_date = today_date + timedelta(days=2)
                else:
                    next_date = today_date + timedelta(days=1)

            elif servicecode_instance.is_sunday:

                if today_weekday == 4:
                    next_date = today_date + timedelta(days=2)
                else:
                    next_date = today_date + timedelta(days=1)
            else:
                if today_weekday == 4:
                    next_date = today_date + timedelta(days=3)
                elif today_weekday == 5:
                    next_date = today_date + timedelta(days=2)
                else:
                    next_date = today_date + timedelta(days=1)

            del_slots_options =[]
            # self.fields['reload_form'] = forms.BooleanField(required=False, initial=False)
        

            for del_slot in delslots:
                if current_time_plus_two.time() < del_slot.del_slot.from_time:
                    del_slots_options.append(del_slot)

            for del_slot_opt in del_slots_options:
                curr_date_slot = "%s - %s" %(del_slot_opt.del_slot.title, str(today_date.date()))
                curr_date_slot_id = "1-%s" %(del_slot_opt.id)
                del_slot_choices.append((curr_date_slot_id, curr_date_slot))
            for del_slot in delslots:
                # print(next_date)
                next_date_slot_id = "2-%s" %(del_slot.id)

                next_date_slot = "%s - %s" %(del_slot.del_slot.title, str(next_date.date()) )
                del_slot_choices.append((next_date_slot_id, next_date_slot))


        else:
            # self.fields['reload_form'] = forms.BooleanField(required=False, initial=True)
            deltypes = []
            delslots = []
        del_type_choices = []
        # del_type_choices = [(-1,"Type One"),]
        for opt in deltypes:
            del_type_choices.append((opt.id, opt.del_choice.title))
        if del_slot_choices:
            # pass
            self.fields['show_slot'] = forms.BooleanField(required=False, initial=True)
        else:
            self.fields['show_slot'] = forms.BooleanField(required=False, initial=False)
            # SvcCodeDelSlotMap
       
        if del_type_choices:
            # pass
            self.fields['show_choice'] = forms.BooleanField(required=False, initial=True)
        else:
            self.fields['show_choice'] = forms.BooleanField(required=False, initial=False)
            
        # if del_slot_choices and del_type_choices:
        self.fields['delivery_type'] = forms.ChoiceField(choices=del_type_choices,widget=forms.RadioSelect(attrs = {'onclick' : "submitForm();",}), required = False)
        self.fields['delivery_slot'] = forms.ChoiceField(choices=del_slot_choices,widget=forms.RadioSelect(attrs = {'onclick' : "submitForm();",}), required = False)
        
        # if not del_type_choices and del_slot_choices:
        #     self.fields['delivery_type'] = forms.ChoiceField(choices=del_type_choices,widget=forms.RadioSelect(), required = False)
        #     self.fields['delivery_slot'] = forms.ChoiceField(choices=del_slot_choices,widget=forms.RadioSelect(attrs = {'onclick' : "submitForm();",}), required = False)
        
        # if not del_slot_choices and del_type_choices:
        #     self.fields['delivery_type'] = forms.ChoiceField(choices=del_type_choices,widget=forms.RadioSelect(attrs = {'onclick' : "submitForm();",}), required = False)
        #     self.fields['delivery_slot'] = forms.ChoiceField(choices=del_slot_choices,widget=forms.RadioSelect(), required = False)
        
        # if not self.del_choice:
        #     self.fields['delivery_type'].widget = forms.HiddenInput()
        #     self.fields['delivery_slot'].widget = forms.HiddenInput()
            
        # select standard shipping
        self.fields['delivery_option'].initial = -1
        # self.fields['delivery_type'].initial = -1
        # self.fields['delivery_slot'].initial = -1
            # self.fields['avail_credit'].widget = forms.HiddenInput()

        self.helper = FormHelper()
        self.helper.form_tag = False
        

