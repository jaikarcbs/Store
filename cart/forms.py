import datetime
import decimal
import re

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

class CartDeliveryOptionForm(forms.Form):
       
    def __init__(self, *args, **kwargs):
        super(CartDeliveryOptionForm, self).__init__(*args, **kwargs)


        self.fields['delivery_option'] = forms.ChoiceField(choices=get_delivery_options(),
                                                           widget=forms.RadioSelect(),initial='-1', required = True,)
        # select standard shipping
        self.fields['delivery_option'].initial = -1
            # self.fields['avail_credit'].widget = forms.HiddenInput()

        self.helper = FormHelper()
        self.helper.form_tag = False
        

