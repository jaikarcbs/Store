import datetime
import decimal
import re

from catalog.models import DeliveryOption, StateProvince, VendorAdminUser,VendorZipCode
from coupon.models import Coupon
from crispy_forms.bootstrap import FormActions
from crispy_forms.helper import FormHelper
from crispy_forms.layout import (HTML, ButtonHolder, Div, Field, Fieldset,
                                 Layout, Submit)
from dateutil.relativedelta import relativedelta
from django import forms
from django.contrib.auth.models import User
from django.db.models import Prefetch, Q
from django.utils import timezone
from django.utils.translation import ugettext_lazy as _
from accounts.models import UserAddress
from .models import (CourierPartner, FetchWayBills, NonDeliveryReportData,
                     Order, OrderEditDetail, OrderItem, OrderReturn, Shipment,
                     ShipmentCancelReason, TrackingOrWayBillNumber,ServiceCode,ServPoint)

from myecommshop.settings import ECOMM_COUNTRY
from django.conf import settings
import phonenumbers

from phonenumbers import NumberParseException

def strip_non_numbers(data):
    """ gets rid of all non-number characters """
    non_numbers = re.compile('\D')
    return non_numbers.sub('', data)

def get_delivery_options(ship_to_serv_point=False):
    choices=[]
    # if settings.ALLOW_CLICK_AND_COLLECT:
    #     choices = [(-1, 'Standard Delivery'),(-2, 'Click and Collect'),]
    # else:
    #     choices = [(-1, 'Standard Delivery'),]
    if settings.ECOMM_COUNTRY != "UK":
        if not settings.USE_SVC_CODE:
            options = DeliveryOption.objects.all()
        else:
            if ship_to_serv_point:
                options = ServiceCode.objects.filter(del_api_enum="self").order_by('disp_ord')
            else:
                # if dunzo available
                options = ServiceCode.objects.filter(del_api_enum="dunzo").order_by('disp_ord')
                # if not available
                if not options:
                    options = ServiceCode.objects.all().order_by('disp_ord')

    else:
        options = ServiceCode.objects.all().order_by('disp_ord')
        
    # print(options)
    for opt in options:
        choices.append((opt.id, opt.title))
    return choices


def get_payment_methods():

    if settings.ECOMM_COUNTRY == "UK":
        choices = Order.PAYMENT_METHODS[2:]
    else:
        if settings.PAYMENT_METHODS:
            choices = []
            for pymethod  in Order.PAYMENT_METHODS:
                if pymethod[0] in settings.PAYMENT_METHODS:
                    choices.append(pymethod)
        else:
            choices = Order.PAYMENT_METHODS[2:3]

    return choices


class PayPalCheckoutForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.cart = kwargs.get('cart', {})
        super(PayPalCheckoutForm, self).__init__(*args, **kwargs)
        self.fields['shipping_zip'].widget.attrs['size'] = '6'
        self.fields['billing_zip'].widget.attrs['size'] = '6'

        self.fields['shipping_country'].required = False
        self.fields['billing_country'].required = False
        self.fields['billing_name'].required = False
        self.fields['billing_zip'].required = False
        self.fields['billing_address_1'].required = False
        self.fields['shipping_name'].required = False
        self.fields['shipping_zip'].required = False
        self.fields['shipping_address_1'].required = False
        self.fields['email'].required = False
        self.fields['phone'].required = False


    class Meta:
        model = Order
        # exclude = ('status', 'ip_address', 'user', 'transaction_id',)

        fields = (
            u'id',
            # 'created',
            # 'modified',
            'email',
            'phone',
            'gst_no',
            'shipping_name',
            'shipping_phone_no',
            'shipping_address_1',
            'shipping_address_2',
            'shipping_city',
            'shipping_city_name',
            'shipping_state_name',
            'shipping_state',
            'shipping_country',
            'shipping_zip',
            'billing_name',
            'billing_phone_no',
            'billing_address_1',
            'billing_address_2',
            'billing_city',
            'billing_city_name',
            'billing_state_name',
            'billing_state',
            'billing_country',
            'billing_zip',
            'shipping_county',
            'billing_county',
            # 'order_date',
            # 'status',
            # 'ip_address',
            # 'user',
            # 'transaction_id',
            'vendor',
            'vendor_title',
            'vendor_state_id',
            'payment_method',
            'delivery_instructions',
            'cash_on_delivery_percent',
            'cash_on_delivery_charges',
            'shipping_charges_slab_from_gms',
            'shipping_charges_slab_to_gms',
            'shipping_charges',
            # 'delivery_option',
            # 'delivery_option_title',
            # 'delivery_option_percent',
            # 'delivery_option_charges',
            'avail_credit',
            'availed_credit_amount',
            'redeem_reward_points',
            'redeemed_reward_points',
            'entry_tax_percent',
            'entry_tax',
            'balance_payable_by_payment_method',
            'order_total',

            # 'coupon_code',
            # 'coupon_discount_percent',
            # 'coupon_discount_amount',
        )







class CheckoutForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.cart = kwargs.get('cart', {})
        super(CheckoutForm, self).__init__(*args, **kwargs)
        self.fields['shipping_zip'].widget.attrs['size'] = '6'
        self.fields['billing_zip'].widget.attrs['size'] = '6'

        self.fields['shipping_country'].required = False
        self.fields['billing_country'].required = False


    class Meta:
        model = Order
        # exclude = ('status', 'ip_address', 'user', 'transaction_id',)

        fields = (
            u'id',
            # 'created',
            # 'modified',
            'email',
            'phone',
            'gst_no',
            'ship_to_serv_point',
            'ship_serv_point',
            'shipping_name',
            'shipping_phone_no',
            'shipping_address_1',
            'shipping_address_2',
            'shipping_city',
            'shipping_city_name',
            'shipping_state_name',
            'shipping_state',
            'shipping_country',
            'shipping_zip',
            'billing_name',
            'billing_phone_no',
            'billing_address_1',
            'billing_address_2',
            'billing_city',
            'billing_city_name',
            'billing_state_name',
            'billing_state',
            'billing_country',
            'billing_zip',
            'shipping_county',
            'billing_county',
            # 'order_date',
            # 'status',
            # 'ip_address',
            # 'user',
            # 'transaction_id',
            'vendor',
            'vendor_title',
            'vendor_state_id',
            'payment_method',
            'delivery_instructions',
            'cash_on_delivery_percent',
            'cash_on_delivery_charges',
            'shipping_charges_slab_from_gms',
            'shipping_charges_slab_to_gms',
            'shipping_charges',
            # 'delivery_option',
            # 'delivery_option_title',
            # 'delivery_option_percent',
            # 'delivery_option_charges',
            'avail_credit',
            'availed_credit_amount',
            'redeem_reward_points',
            'redeemed_reward_points',
            'entry_tax_percent',
            'entry_tax',
            'balance_payable_by_payment_method',
            'order_total',

            # 'coupon_code',
            # 'coupon_discount_percent',
            # 'coupon_discount_amount',
        )

        # fields = (
        #     u'id',
        #     # 'created',
        #     # 'modified',
        #     'email',
        #     'phone',
        #     'shipping_name',
        #     'shipping_address_1',
        #     'shipping_address_2',
        #     'shipping_city',
        #     'shipping_state',
        #     'shipping_country',
        #     'shipping_zip',
        #     'billing_name',
        #     'billing_address_1',
        #     'billing_address_2',
        #     'billing_city',
        #     'billing_state',
        #     'billing_country',
        #     'billing_zip',
        #     # 'order_date',
        #     # 'status',
        #     # 'ip_address',
        #     # 'user',
        #     # 'transaction_id',
        #     'vendor',
        #     'payment_method',
        #     'delivery_instructions',
        #     'cash_on_delivery_percent',
        #     'cash_on_delivery_charges',
        #     'shipping_charges_slab_from_gms',
        #     'shipping_charges_slab_to_gms',
        #     'shipping_charges',
        #     # 'delivery_option',    # need to fix this
        #     # 'delivery_option_percent',
        #     # 'delivery_option_charges',
        #     'avail_credit',
        #     'availed_credit_amount',
        #     'entry_tax',
        #     'balance_paid_by_payment_method',

        #     )

    payment_method = forms.ChoiceField(
        widget=forms.RadioSelect, choices=get_payment_methods(), required=False)

    # def clean(self):
    #     print "in clean"
    #     # import pdb; pdb.set_trace()

    #     print self.cleaned_data

    #     # self.cleaned_data['shipping_charges'] = self.cart.shipping_charges
    #     self.cleaned_data['shipping_charges_slab_to_gms'] = self.cart.shipping_charges_slab_to_gms
    #     self.cleaned_data['shipping_charges_slab_from_gms'] = self.cart.shipping_charges_slab_from_gms

    #     self.cleaned_data['balance_paid_by_payment_method'] = self.cart.balance_payable_by_payment_method
    #     self.cleaned_data['availed_credit_amount'] = self.cart.availed_credit_amount
    #     self.cleaned_data['order_total'] = self.cart.total

    #     payment_method = form_dict['payment_method']
    #     if payment_method == Order.CASH_ON_DELIVERY and self.cart.balance_payable_by_payment_method > 0:
    #         self.cleaned_data['cash_on_delivery_percent'] = self.cart.cash_on_delivery_percent
    #         self.cleaned_data['cash_on_delivery_charges'] = self.cart.cash_on_delivery_charges
    #     else:
    #         self.cleaned_data['cash_on_delivery_charges'] = decimal.Decimal(0)
    #         self.cleaned_data['cash_on_delivery_percent'] = decimal.Decimal(0)

    #     # attach order to vendor
    #     self.cleaned_data['vendor_id'] = self.cart.vendor_id
    #     self.cleaned_data['vendor_title'] = self.cart.vendor.title
    #     self.cleaned_data['vendor_state_id'] = self.cart.vendor.state_id

    #     delivery_option = self.cleaned_data.get('delivery_option', None)

    #     if delivery_option:
    #         self.cleaned_data['delivery_option_percent'] =  delivery_option.percent
    #         self.cleaned_data['delivery_option_title'] =  delivery_option.title
    #         self.cleaned_data['delivery_option_charges'] =  decimal.Decimal(0)

    #     shipping_city = self.cleaned_data.get('shipping_city', None)
    #     if shipping_city:
    #         self.cleaned_data['shipping_city_name'] = shipping_city.name
    #     billing_city = self.cleaned_data.get('billing_city', None)
    #     if billing_city:
    #         self.cleaned_data['billing_city_name'] = billing_city.name

    #     shipping_state = self.cleaned_data.get('shipping_state', None)
    #     if shipping_state:
    #         self.cleaned_data['shipping_state_name'] = shipping_state.name

    #     billing_state = self.cleaned_data.get('billing_state', None)
    #     if billing_state:
    #         self.cleaned_data['billing_state_name'] = billing_state.name

    #     entry_tax = self.cleaned_data.get('entry_tax', None)
    #     if entry_tax:
    #         self.cleaned_data['entry_tax_percent'] = entry_tax.tax_percent
    #     else:
    #         self.cleaned_data['entry_tax_percent'] = decimal.Decimal(0)

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        stripped_phone = strip_non_numbers(phone)
        if len(stripped_phone) < 10:
            raise forms.ValidationError('Enter a valid phone number with area code.(e.g 555-555-5555)')
        return self.cleaned_data['phone']

class CheckoutCouponForm(forms.Form):
    coupon_code = forms.CharField(required=False)

    def clean_coupon_code(self):
        # cleaned_data = super(CheckoutAddressForm, self).clean()
        code = self.cleaned_data['coupon_code']
        # print code
        if code:
            try:
                coupon = Coupon.objects.get(coupon_code=code)
            except Coupon.DoesNotExist:
                raise forms.ValidationError(_("This code is not valid."))
            self.coupon = coupon

            if coupon.is_redeemed:
                raise forms.ValidationError(_("This code has already been redeemed."))

            if coupon.campaign_not_started():
                raise forms.ValidationError(_("This Coupon Campaign has still not started."))

            if coupon.expired():
                raise forms.ValidationError(_("This code is expired."))
        else:
            pass
        return code




# checkout wizard
class CheckoutAddressForm(forms.ModelForm):
    billing_address_same_as_shipping_address = forms.BooleanField(required=False,initial=True)
    coupon_code = forms.CharField(max_length=20,required=False)
    shipping_address_id = forms.CharField(max_length=20,required=False)
    billing_address_id = forms.CharField(max_length=20,required=False)
    shipping_phone_no = forms.CharField(max_length=20,required=True)
    billing_phone_no = forms.CharField(max_length=20,required=False)
    # ship_serv_point = forms.ChoiceField(choices=[], label='')
    def __init__(self, *args, **kwargs):
        super(CheckoutAddressForm, self).__init__(*args, **kwargs)
        # self.fields['delivery_option'] = forms.ChoiceField(choices=get_delivery_options(),
        #                                                    widget=forms.RadioSelect())
        # # select standard shipping
        # self.fields['delivery_option'].initial = -1

        # self.fields['ship_serv_point'] = forms.ChoiceField(choices=[(None,"-----------------")]+[(serv.id, serv.title) for serv in ServPoint.objects.filter(is_active=True)])


        

       
        if ECOMM_COUNTRY=='UK':
            self.fields['shipping_county'].required = False
            self.fields['billing_county'].required = False
            self.fields['billing_city_name'].required = False
            self.fields['shipping_city_name'].required = False
            self.fields['shipping_city'].required = False
            self.fields['billing_city'].required = False
            self.fields['shipping_state'].widget = forms.HiddenInput()
            self.fields['billing_state'].widget = forms.HiddenInput()



            self.fields['shipping_city_name'].label = "Shipping Town"
            self.fields['billing_city_name'].label = "Billing Town"
            self.fields['shipping_zip'].label = "Shipping Postcode"
            self.fields['billing_zip'].label = "Billing Postcode"
            self.fields['gst_no'].label = "Vat No"


            self.fields['shipping_country'].initial= 'UK'
            self.fields['billing_country'].initial = 'UK'

            self.helper = FormHelper()
            self.helper.form_tag = False
            self.helper.layout = Layout(

                Fieldset(
                    'Contact Info',
                    'email',
                    'phone',
                    'gst_no',
                    'coupon_code',id='id_coupon_code'),
                Fieldset(
                    'Shipping Address',
                    'ship_to_serv_point',
                    'shipping_name',
                    'shipping_phone_no',
                    'shipping_address_1',
                    'shipping_address_2',
                    'shipping_city_name',
                    'shipping_county',
                    'shipping_country',
                    'shipping_zip',
                    'shipping_address_id',),
                Field('billing_address_same_as_shipping_address'),
                Fieldset(
                    'Billing Address',

                    'billing_name',
                    'billing_phone_no',
                    'billing_address_1',
                    'billing_address_2',
                    'billing_city_name',
                    'billing_county',
                    'billing_country',
                    'billing_zip',
                    'billing_address_id',

                    css_id="blg_address_fldset"
                ),

                ButtonHolder(
                    Submit('submit', 'Continue', )
                )
            )
        else:
            self.fields['billing_name'].required = False
            self.fields['billing_address_1'].required = False

            self.fields['shipping_state'].required = True
            self.fields['billing_state'].required = False
            
            self.fields['shipping_city'].required = False
            self.fields['billing_city'].required = False

            self.fields['billing_country'].required = False
            self.fields['billing_zip'].required = False
            self.fields['coupon_code'].required = False
            self.fields['ship_serv_point'].required = False

            self.fields['ship_to_serv_point'].label = "Ship to Service Point"
            self.fields['ship_serv_point'].label = "Service Point"
            self.helper = FormHelper()
            self.helper.form_tag = False
            self.helper.layout = Layout(

                Fieldset(
                    'Contact Info',
                    'email',
                    'phone',
                    'gst_no',
                    'coupon_code',id='id_coupon_code'),
                Fieldset(
                    'Shipping Address',
                    'ship_to_serv_point',
                    'shipping_name',
                    'shipping_phone_no',
                    'shipping_address_1',
                    'shipping_address_2',
                    
                    'shipping_state',
                    'shipping_country',
                    'shipping_zip',
                    'shipping_address_id',
                    'shipping_city',),
                Field('billing_address_same_as_shipping_address'),
                Fieldset(
                    'Billing Address',

                    'billing_name',
                    'billing_phone_no',
                    'billing_address_1',
                    'billing_address_2',
                    
                    'billing_state',
                    'billing_country',
                    'billing_zip',
                    'billing_address_id',
                    'billing_city',

                    css_id="blg_address_fldset"
                ),

                ButtonHolder(
                    Submit('submit', 'Continue', )
                )
            )

    class Meta:
        model = Order
        fields = (
            'email',
            'phone',
            'gst_no',
            'ship_to_serv_point',
            'ship_serv_point',
            'shipping_name',
            'shipping_address_1',
            'shipping_address_2',
            'shipping_city_name',
            'shipping_city',
            'shipping_state',
            'shipping_country',
            'shipping_zip',
            'billing_phone_no',
            'shipping_phone_no',
            'coupon_code',
            'billing_address_same_as_shipping_address',
            'billing_name',
            'billing_address_1',
            'billing_address_2',
            'billing_city_name',
            'billing_city',
            'billing_state',
            'billing_country',
            'billing_zip',
            'shipping_county',
            'billing_county',
        )

    def clean(self):
        cleaned_data = super(CheckoutAddressForm, self).clean()

        billing_address_same_as_shipping_address = cleaned_data.get(
            'billing_address_same_as_shipping_address')
        shipping_name = cleaned_data.get('shipping_name')
        shipping_phone_no = cleaned_data.get('shipping_phone_no')
        shipping_address_1 = cleaned_data.get('shipping_address_1')
        shipping_address_2 = cleaned_data.get('shipping_address_2')
        shipping_city_name = cleaned_data.get('shipping_city_name')
        shipping_state = cleaned_data.get('shipping_state')
        shipping_country = cleaned_data.get('shipping_country')
        shipping_zip = cleaned_data.get('shipping_zip')

        billing_name = cleaned_data.get('billing_name')
        billing_phone_no = cleaned_data.get('billing_phone_no')
        billing_address_1 = cleaned_data.get('billing_address_1')
        billing_address_2 = cleaned_data.get('billing_address_2')
        billing_city_name = cleaned_data.get('billing_city_name')
        billing_state = cleaned_data.get('billing_state')
        billing_country = cleaned_data.get('billing_country')
        billing_zip = cleaned_data.get('billing_zip')
        delivery_option = cleaned_data.get('delivery_option')


        if not billing_address_same_as_shipping_address:

            if not billing_name:
                self.add_error('billing_name', 'This field is required.')
            if not billing_phone_no:
                self.add_error('billing_phone_no', 'This field is required.')
            if not billing_address_1:
                self.add_error('billing_address_1', 'This field is required.')
            if not billing_city_name:
                self.add_error('billing_city_name', 'This field is required.')
            if not billing_state:
                self.add_error('billing_state', 'This field is required.')
            if not billing_country:
                self.add_error('billing_country', 'This field is required.')
            if not billing_zip:
                self.add_error('billing_zip', 'This field is required.')
        else:
            billing_name = shipping_name
            billing_phone_no = shipping_phone_no
            billing_address_1 = shipping_address_1
            billing_address_2 = shipping_address_2
            billing_city_name = shipping_city_name
            billing_state = shipping_state
            billing_country = shipping_country
            billing_zip = shipping_zip

            cleaned_data['billing_name'] = shipping_name
            cleaned_data['billing_phone_no'] = shipping_phone_no
            cleaned_data['billing_address_1'] = shipping_address_1
            cleaned_data['billing_address_2'] = shipping_address_2
            cleaned_data['billing_city_name'] = shipping_city_name
            cleaned_data['billing_state'] = shipping_state
            cleaned_data['billing_country'] = shipping_country
            cleaned_data['billing_zip'] = shipping_zip
            cleaned_data['billing_address_id'] = None
            # if not billing_name:
            #     self.add_error('billing_name', 'This field is required.')
            # if not billing_address_1:
            #     self.add_error('billing_address_1', 'This field is required.')
            # if not billing_city_name:
            #     self.add_error('billing_city_name', 'This field is required.')
            # if not billing_state:
            #     self.add_error('billing_state', 'This field is required.')
            # if not billing_country:
            #     self.add_error('billing_country', 'This field is required.')
            # if not billing_zip:
            #     self.add_error('billing_zip', 'This field is required.')

        # if not delivery_option:
        #     self.add_error('delivery_option', 'This field is required.')

        return cleaned_data

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        stripped_phone = strip_non_numbers(phone)
        if len(stripped_phone) < 10:
            raise forms.ValidationError(
                'Enter a valid phone number with area code.(e.g 555-555-5555)')
        return self.cleaned_data['phone']
    def clean_coupon_code(self):
        code = self.cleaned_data['coupon_code']

        # print code
        if code:
            try:
                coupon = Coupon.objects.get(coupon_code=code)
            except Coupon.DoesNotExist:
                raise forms.ValidationError(_("This code is not valid."))
            self.coupon = coupon

            if coupon.is_redeemed:
                raise forms.ValidationError(_("This code has already been redeemed."))

            if coupon.campaign_not_started():
                raise forms.ValidationError(_("This Coupon Campaign has still not started."))

            if coupon.expired():
                raise forms.ValidationError(_("This code is expired."))
        else:
            pass
        return code

    def clean_shipping_zip(self):
        import requests
        shipping_data = self.cleaned_data['shipping_zip']
        if ECOMM_COUNTRY == 'UK':
            if not shipping_data:
                self.add_error('shipping_data','This field is required')
            r = requests.get('https://api.postcodes.io/postcodes/%s/validate' % (shipping_data,))
            print(r.json())
            is_valid = r.json().get('result')
            if not is_valid:
                raise forms.ValidationError("Invalid Postcode")
        return shipping_data
   

    
    def clean_billing_zip(self):
        import requests
        data = self.cleaned_data['billing_zip']
        if ECOMM_COUNTRY == 'UK':
            if not data:
                self.add_error('data','This field is required')
            r = requests.get('https://api.postcodes.io/postcodes/%s/validate' % (data,))
            print(r.json())
            is_valid = r.json().get('result')
            if not is_valid:
                raise forms.ValidationError("Invalid Postcode")
        return data








class CheckoutShippingChargesForm(forms.Form):
    shipping_charges = forms.DecimalField(max_digits=9, decimal_places=2)
    delivery_instructions = forms.CharField(max_length=1024, widget=forms.Textarea(attrs={'rows': 2}), required=False)
    shipping_state = forms.CharField(required=False, max_length=2)

    def __init__(self, *args, **kwargs):
        super(CheckoutShippingChargesForm, self).__init__(*args, **kwargs)

        self.fields['delivery_option'] = forms.ChoiceField(choices=get_delivery_options(),
                                                           widget=forms.RadioSelect())
        # select standard shipping
        self.fields['delivery_option'].initial = -1

        self.fields['shipping_charges'].widget.attrs['readonly'] = True

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset(
                'Shipping Charges',

                'delivery_option',
                'shipping_charges',
                'delivery_instructions',
            ),
            Field('shipping_state', type="hidden"),
            ButtonHolder(
                Submit('submit', 'Continue', )
            )
        )


class CheckoutPaymentForm(forms.Form):
    shipping_state = forms.CharField(required=False, max_length=2)
    # delivery_option= forms.ChoiceField(choices=get_delivery_options(),
                                                           # widget=forms.RadioSelect())
        
    total = forms.DecimalField(max_digits=9, decimal_places=2)
    del_charge = forms.DecimalField(max_digits=9, decimal_places=2, required=False)
    # total_incl_cod_charges = forms.DecimalField(max_digits=9, decimal_places=2)

    total_cash_on_delivery_charges = forms.DecimalField(max_digits=9, decimal_places=2, required=False)
    payment_method = forms.ChoiceField(widget=forms.RadioSelect, choices=get_payment_methods(),
                                       required=False)

    can_avail_credit = forms.BooleanField(required=False)
    avail_credit = forms.BooleanField(required=False)
    cod_applicable = forms.BooleanField(required=False)

    can_redeem_reward_points = forms.BooleanField(required=False)
    redeem_reward_points = forms.BooleanField(required=False)
    redeemed_reward_points = forms.DecimalField(max_digits=9, decimal_places=2, required=False)
    # total_eligible_credit_amount = forms.DecimalField(max_digits=9, decimal_places=2, \
    #     required=False)
    # total_eligible_credit_amount_incl_cod_charges = forms.DecimalField(max_digits=9, \
    #     decimal_places=2, required=False)

    availed_credit_amount = forms.DecimalField(max_digits=9, decimal_places=2, required=False)

    # total_balance_payable = forms.DecimalField(max_digits=9, decimal_places=2, required=False)
    # total_balance_payable_incl_cod_charges = forms.DecimalField(max_digits=9, decimal_places=2, \
    #     required=False)

    balance_payable_by_payment_method = forms.DecimalField(max_digits=9, decimal_places=2,
                                                           required=False)

    # coupon_code_copy = forms.CharField(max_length=30, required=False)
    # coupon_discount_percent = forms.DecimalField(max_digits=5, decimal_places=2, required=False)
    # coupon_discount_amount = forms.DecimalField(max_digits=9, decimal_places=2, required=False)

    def clean(self):
        cleaned_data = super(CheckoutPaymentForm, self).clean()

        can_avail_credit = cleaned_data.get("can_avail_credit")
        can_redeem_reward_points = cleaned_data.get("can_redeem_reward_points")
        payment_method = cleaned_data.get("payment_method")
        balance_payable_by_payment_method = cleaned_data.get("balance_payable_by_payment_method")

        if (can_avail_credit and can_avail_credit == True) or (can_redeem_reward_points and can_redeem_reward_points == True):
            avail_credit = cleaned_data.get("avail_credit")
            redeem_reward_points = cleaned_data.get("redeem_reward_points")

            if avail_credit == True or redeem_reward_points == True :

                if balance_payable_by_payment_method > decimal.Decimal(0.0):
                    if not payment_method:
                        self.add_error("payment_method", 'Please select a Payment Method')
                        # raise forms.ValidationError('Please select a Payment Method')
                # else:
                #     print "here"


            else:
                if not payment_method:
                    self.add_error("payment_method", 'Please select a Payment Method')
                    # raise forms.ValidationError('Please select a Payment Method')

        # else:
        #     if not payment_method:
        #         self.add_error("payment_method", 'Please select a Payment Method')
        # print(can_redeem_reward_points, "----------------")
        # elif can_redeem_reward_points and can_redeem_reward_points == True:
        #     redeem_reward_points = cleaned_data.get("redeem_reward_points")
        #     # print(redeem_reward_points, "redeem_reward_points")

        #     if redeem_reward_points == True:

        #         if balance_payable_by_payment_method > decimal.Decimal(0.0):
        #             if not payment_method:
        #                 self.add_error("payment_method", 'Please select a Payment Method')
        #                 # raise forms.ValidationError('Please select a Payment Method')
        #         # else:
        #         #     print "here"
        #     else:
        #         if not payment_method:
        #             self.add_error("payment_method", 'Please select a Payment Method')
        #             # raise forms.ValidationError('Please select a Payment Method')

        else:
            if not payment_method:
                self.add_error("payment_method", 'Please select a Payment Method')
                # raise forms.ValidationError('Please select a Payment Method')

    # def clean(self):
    #     cleaned_data = super(CheckoutPaymentForm, self).clean()

    #     total_eligible_credit_amount = cleaned_data.get("total_eligible_credit_amount")
    #     total_eligible_credit_amount_incl_cod_charges = cleaned_data.get(
    #         "total_eligible_credit_amount_incl_cod_charges")
    #     if total_eligible_credit_amount > 0 or total_eligible_credit_amount_incl_cod_charges > 0:
    #         avail_credit = cleaned_data.get("avail_credit")

    #         total_balance_payable = cleaned_data.get("total_balance_payable")
    #         total_balance_payable_incl_cod_charges = cleaned_data.get(
    #             "total_balance_payable_incl_cod_charges")
    #         payment_method = cleaned_data.get("payment_method")

    #         if avail_credit == True:

    #             if total_balance_payable > 0 or total_balance_payable_incl_cod_charges > 0:
    #                 if not payment_method:
    #                     raise forms.ValidationError(
    #                         'Please select a Payment Method')
    #         else:
    #             if not payment_method:
    #                 raise forms.ValidationError(
    #                     'Please select a Payment Method')

    #         if avail_credit == True:
    #             if payment_method == "cod":
    #                 cleaned_data[
    #                     'balance_paid_by_payment_method'] = total_balance_payable_incl_cod_charges
    #                 cleaned_data[
    #                     'availed_credit_amount'] = total_eligible_credit_amount_incl_cod_charges

    #             else:
    #                 cleaned_data[
    #                     'balance_paid_by_payment_method'] = total_balance_payable
    #                 cleaned_data[
    #                     'availed_credit_amount'] = total_eligible_credit_amount

    def __init__(self, *args, **kwargs):
        self.ship_to_serv_point = False
        if 'ship_to_serv_point' in kwargs:
            self.ship_to_serv_point = kwargs.pop('ship_to_serv_point')
        super(CheckoutPaymentForm, self).__init__(*args, **kwargs)

        self.fields['delivery_option'] = forms.ChoiceField(choices=get_delivery_options(self.ship_to_serv_point),
                                                           widget=forms.RadioSelect(),initial='-1', required = True,)
        # select standard shipping
        self.fields['delivery_option'].initial = -1

        can_avail_credit = False
        can_redeem_reward_points = False
        initial = kwargs.get('initial', {})

        if initial:
            can_avail_credit = initial.get('can_avail_credit', False)
            can_redeem_reward_points = initial.get('can_redeem_reward_points', False)
            cod_applicable = initial.get('cod_applicable', False)
            avail_credit = initial.get('avail_credit', False)
        else:
            can_avail_credit = self.data.get('can_avail_credit', False)
            can_redeem_reward_points = self.data.get('can_redeem_reward_points', False)
            cod_applicable = self.data.get('cod_applicable', False)
            avail_credit = self.data.get('avail_credit', False)
            


        if not cod_applicable:

            payment_method_list = list(get_payment_methods())
            for payment_method_item in payment_method_list:
                for name in payment_method_item:
                    if  name == Order.CASH_ON_DELIVERY:
                        payment_method_list.remove(payment_method_item)
            payment_method_tuple = tuple(payment_method_list)

            self.fields['payment_method'].choices=payment_method_tuple
        else:
            self.fields['payment_method'].choices=get_payment_methods()

        # if initial:
        #     can_avail_credit = initial.get('can_avail_credit', False)
        # else:
        #     can_avail_credit = self.data.get('can_avail_credit', False)

        # if initial:
        # else:

        # coupon_code_copy = initial.get('coupon_code_copy', '')

        # print "can_avail_credit",can_avail_credit
        # total_eligible_credit_amount = initial['total_eligible_credit_amount']
        # total_eligible_credit_amount_incl_cod_charges = initial[
        #     'total_eligible_credit_amount_incl_cod_charges']

        self.fields['total'].widget.attrs['readonly'] = True

        # self.fields['total_eligible_credit_amount'].widget.attrs['readonly'] = True
        # self.fields['total_eligible_credit_amount_incl_cod_charges'].widget.attrs[
        #     'readonly'] = True
        self.fields['del_charge'].widget.attrs['readonly'] = True
        self.fields['availed_credit_amount'].widget.attrs['readonly'] = True
        self.fields['redeemed_reward_points'].widget.attrs['readonly'] = True
        self.fields['redeem_reward_points'].label='Redeem Reward Points'
        self.fields['redeemed_reward_points'].label='Reward Points'
        self.fields['del_charge'].label='Delivery Charges'

        self.fields['delivery_option'].initial = -1
        self.fields['total_cash_on_delivery_charges'].widget.attrs['readonly'] = True
        # self.fields['total_incl_cod_charges'].widget.attrs['readonly'] = True

        # self.fields['total_balance_payable'].widget.attrs['readonly'] = True
        # self.fields['total_balance_payable_incl_cod_charges'].widget.attrs[
        #     'readonly'] = True
        self.fields['balance_payable_by_payment_method'].widget.attrs['readonly'] = True

        self.helper = FormHelper()
        self.helper.form_tag = False

        self.fields['can_avail_credit'].widget = forms.HiddenInput()
        self.fields['can_redeem_reward_points'].widget = forms.HiddenInput()
        self.fields['cod_applicable'].widget = forms.HiddenInput()
        self.fields['shipping_state'].widget = forms.HiddenInput()

        # self.fields['delivery_option'].widget = forms.HiddenInput()

        if can_avail_credit:
            pass
        else:
            self.fields['avail_credit'].widget = forms.HiddenInput()
            self.fields['availed_credit_amount'].widget = forms.HiddenInput()

        if can_redeem_reward_points:
            pass
        else:
            self.fields['redeem_reward_points'].widget = forms.HiddenInput()
            self.fields['redeemed_reward_points'].widget = forms.HiddenInput()

        # hide coupon code details if no coupon code*********
        # self.fields['coupon_code_copy'].widget=forms.HiddenInput()
        # self.fields['coupon_discount_percent'].widget.attrs['readonly'] = True
        # self.fields['coupon_discount_amount'].widget.attrs['readonly'] = True
        # if not coupon_code_copy:
        #     self.fields['coupon_discount_percent'].widget=forms.HiddenInput()
        #     self.fields['coupon_discount_amount'].widget=forms.HiddenInput()

        if can_avail_credit:
            self.helper.layout = Layout(
                Fieldset(
                    'Total Amount',

                    'total',
                ),
                Fieldset(
                    'Customer Credit',

                    'avail_credit',
                    # 'total_eligible_credit_amount',
                    # 'total_eligible_credit_amount_incl_cod_charges',
                    'availed_credit_amount',
                ),
                 Fieldset(
                'Delivery Option',

                'delivery_option'

                ),

                Fieldset(
                    'Payment Method',

                    'payment_method'
                ),
                Fieldset(
                    'Cash on delivery charges',

                    'total_cash_on_delivery_charges',
                    # 'total_incl_cod_charges',
                ),
                Fieldset(
                    'Balance Payable',

                    # 'total_balance_payable',
                    # 'total_balance_payable_incl_cod_charges',
                    'balance_payable_by_payment_method',
                ),

                Field('can_avail_credit', type="hidden"),
                Field('can_redeem_reward_points', type="hidden"),
                Field('redeem_reward_points', type="hidden"),
                Field('redeemed_reward_points', type="hidden"),
                Field('cod_applicable', type="hidden"),
                Field('shipping_state', type="hidden"),
                # Field('delivery_option', type="hidden"),
                ButtonHolder(
                    Submit('submit', 'Continue', )
                )
            )
        elif can_redeem_reward_points:
            self.helper.layout = Layout(
                Fieldset(
                    'Total Amount',

                    'total',
                ),
                Fieldset(
                    'Reward Points',

                    'redeem_reward_points',
                    # 'total_eligible_credit_amount',
                    # 'total_eligible_credit_amount_incl_cod_charges',
                    'redeemed_reward_points',
                ),
                 Fieldset(
                'Delivery Option',

                'delivery_option'

                ),

                Fieldset(
                    'Payment Method',

                    'payment_method'
                ),
                Fieldset(
                    'Cash on delivery charges',

                    'total_cash_on_delivery_charges',
                    # 'total_incl_cod_charges',
                ),
                Fieldset(
                    'Balance Payable',

                    # 'total_balance_payable',
                    # 'total_balance_payable_incl_cod_charges',
                    'balance_payable_by_payment_method',
                ),

                Field('can_avail_credit', type="hidden"),
                Field('avail_credit', type="hidden"),
                Field('availed_credit_amount', type="hidden"),
                Field('can_redeem_reward_points', type="hidden"),
                Field('cod_applicable', type="hidden"),
                Field('shipping_state', type="hidden"),
                # Field('delivery_option', type="hidden"),
                ButtonHolder(
                    Submit('submit', 'Continue', )
                )
            )
        else:
            self.fields['payment_method'].required = True
            self.helper.layout = Layout(
                Fieldset(
                    'Total Amount',

                    'total',
                ),
                 Fieldset(
                'Delivery Option',

                'delivery_option'

                ),

                Fieldset(
                    'Payment Method',

                    'payment_method'
                ),
                Fieldset(
                    'Cash on delivery charges',

                    'total_cash_on_delivery_charges',
                    # 'total_incl_cod_charges',
                ),

                Fieldset(
                    'Balance Payable',

                    # 'total_balance_payable',
                    # 'total_balance_payable_incl_cod_charges',
                    'balance_payable_by_payment_method',
                ),
                Field('can_avail_credit', type="hidden"),
                Field('avail_credit', type="hidden"),
                Field('can_redeem_reward_points', type="hidden"),
                Field('redeem_reward_points', type="hidden"),
                Field('redeemed_reward_points', type="hidden"),
                Field('cod_applicable', type="hidden"),
                # Field('total_eligible_credit_amount', type="hidden"),
                # Field(
                #     'total_eligible_credit_amount_incl_cod_charges', type="hidden"),
                Field('availed_credit_amount', type="hidden"),

                # Field('total_balance_payable', type="hidden"),
                # Field('total_balance_payable_incl_cod_charges', type="hidden"),
                # Field('balance_payable_by_payment_method', type="hidden"),
                Field('shipping_state', type="hidden"),
                # Field('delivery_option', type="hidden"),

                ButtonHolder(
                    Submit('submit', 'Continue', )
                )
            )

    # def __init__(self, *args, **kwargs):
    #     super(CheckoutPaymentForm, self).__init__(*args, **kwargs)

    #     initial = kwargs.get('initial', {})
    #     total_eligible_credit_amount = initial['total_eligible_credit_amount']
    #     total_eligible_credit_amount_incl_cod_charges = initial[
    #         'total_eligible_credit_amount_incl_cod_charges']

    #     self.fields['total'].widget.attrs['readonly'] = True

    #     self.fields['total_eligible_credit_amount'].widget.attrs['readonly'] = True
    #     self.fields['total_eligible_credit_amount_incl_cod_charges'].widget.attrs[
    #         'readonly'] = True
    #     self.fields['availed_credit_amount'].widget.attrs['readonly'] = True

    #     self.fields['total_cash_on_delivery_charges'].widget.attrs['readonly'] = True
    #     self.fields['total_incl_cod_charges'].widget.attrs['readonly'] = True

    #     self.fields['total_balance_payable'].widget.attrs['readonly'] = True
    #     self.fields['total_balance_payable_incl_cod_charges'].widget.attrs[
    #         'readonly'] = True
    #     self.fields['balance_paid_by_payment_method'].widget.attrs['readonly'] = True

    #     self.helper = FormHelper()
    #     self.helper.form_tag = False

    #     if total_eligible_credit_amount > 0 or total_eligible_credit_amount_incl_cod_charges > 0:
    #         self.helper.layout = Layout(
    #             Fieldset(
    #                 'Total Amount',

    #                 'total',
    #             ),
    #             Fieldset(
    #                 'Customer Credit',

    #                 'avail_credit',
    #                 'total_eligible_credit_amount',
    #                 'total_eligible_credit_amount_incl_cod_charges',
    #                 'availed_credit_amount',
    #             ),
    #             Fieldset(
    #                 'Payment Method',

    #                 'payment_method'
    #             ),
    #             Fieldset(
    #                 'if Cash on delivery selected',

    #                 'total_cash_on_delivery_charges',
    #                 'total_incl_cod_charges',
    #             ),
    #             Fieldset(
    #                 'Balance Payable if Customer Credit availed',

    #                 'total_balance_payable',
    #                 'total_balance_payable_incl_cod_charges',
    #                 'balance_paid_by_payment_method',
    #             ),

    #             Field('can_avail_credit', type="hidden"),
    #             ButtonHolder(
    #                 Submit('submit', 'Continue', )
    #             )
    #         )
    #     else:
    #         self.fields['payment_method'].required = True
    #         self.helper.layout = Layout(
    #             Fieldset(
    #                 'Total Amount',

    #                 'total',
    #             ),
    #             Fieldset(
    #                 'Payment Method',

    #                 'payment_method'
    #             ),
    #             Fieldset(
    #                 'if Cash on delivery selected',

    #                 'total_cash_on_delivery_charges',
    #                 'total_incl_cod_charges',
    #             ),

    #             Field('can_avail_credit', type="hidden"),
    #             Field('avail_credit', type="hidden"),
    #             Field('total_eligible_credit_amount', type="hidden"),
    #             Field(
    #                 'total_eligible_credit_amount_incl_cod_charges', type="hidden"),
    #             Field('availed_credit_amount', type="hidden"),

    #             Field('total_balance_payable', type="hidden"),
    #             Field('total_balance_payable_incl_cod_charges', type="hidden"),
    #             Field('balance_paid_by_payment_method', type="hidden"),

    #             ButtonHolder(
    #                 Submit('submit', 'Continue', )
    #             )
    #         )


class CheckoutConfirmationForm(forms.Form):

    def __init__(self, *args, **kwargs):
        super(CheckoutConfirmationForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(

            ButtonHolder(
                Submit('submit', 'Place Order', )
            )
        )
    # shipping_charges = forms.DecimalField(max_digits=9, decimal_places=2)
    # shipping_charges_slab_from_gms = forms.DecimalField(
    #     max_digits=9, decimal_places=2)
    # shipping_charges_slab_to_gms = forms.DecimalField(
    #     max_digits=9, decimal_places=2)

    # total_amount = forms.DecimalField(max_digits=9, decimal_places=2)
    # cash_on_delivery_percent = forms.DecimalField(
    #     max_digits=9, decimal_places=2)
    # cash_on_delivery_charges = forms.DecimalField(
    #     max_digits=9, decimal_places=2)
    # payment_method = forms.CharField()

    # def __init__(self, *args, **kwargs):
    #     print "confirm"
    # print kwargs.pop('shipping_charges', decimal.Decimal('0.0'))
    #     initial = kwargs.get('initial', {})
    #     initial['shipping_charges'] = kwargs.pop(
    #         'shipping_charges', decimal.Decimal('0.0'))
    #     initial['shipping_charges_slab_from_gms'] = kwargs.pop(
    #         'shipping_charges_slab_from_gms', decimal.Decimal('0.0'))
    #     initial['shipping_charges_slab_to_gms'] = kwargs.pop(
    #         'shipping_charges_slab_to_gms', decimal.Decimal('0.0'))

    #     initial['payment_method'] = kwargs.pop('payment_method', "")
    #     initial['cash_on_delivery_percent'] = kwargs.pop(
    #         'cash_on_delivery_percent', decimal.Decimal('0.0'))
    #     initial['cash_on_delivery_charges'] = kwargs.pop(
    #         'cash_on_delivery_charges', decimal.Decimal('0.0'))

    #     initial['total_amount'] = kwargs.pop(
    #         'total_amount', decimal.Decimal('0.0'))

    # self.fields['shipping_charges'].initial = kwargs.pop('shipping_charges', decimal.Decimal('0.0'))

    #     kwargs['initial'] = initial
    #     super(CheckoutConfirmationForm, self).__init__(*args, **kwargs)


# class OrderPickupRequestForm(forms.ModelForm):
#     class Meta:
#         model = OrderPickupRequest
#         fields = ('comment',)


class ShipmentCreateForm(forms.Form):
    courier_qs = CourierPartner.objects.all()
    courier_list = []
    courierpartner = forms.ChoiceField(choices=courier_list, widget=forms.Select, required=True)
    payment_mode = forms.ChoiceField(choices=[(TrackingOrWayBillNumber.PRE_PAID, 'Pre-Paid'),
                                              (TrackingOrWayBillNumber.COD, 'COD')],
                                     widget=forms.Select, required=True)
    from_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)
    to_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)
    trackingorwaybill = forms.ChoiceField(choices=[], widget=forms.Select)
    order = forms.ChoiceField(choices=[], widget=forms.Select)

    def __init__(self, *args, **kwargs):
        req_obj = kwargs.pop('req_obj', None)
        super(ShipmentCreateForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.fields['trackingorwaybill'].required = False
        self.fields['order'].required = False
        self.helper.layout = Layout(
            Fieldset(
                '',
                Div('courierpartner', css_class='col-md-3'),
                Div('payment_mode', css_class='col-md-2'),
                Div('from_date', css_class='col-md-2'),
                Div('to_date', css_class='col-md-2'),
                Div('trackingorwaybill', css_class='col-md-4'),
                Div('order', css_class='col-md-2'),
            ),
            # FormActions(
            #     Submit('submit', 'Submit', css_class='inline-block pull-right')
            # )
        )

        if req_obj:
            request = req_obj.get('request', None)

            if request:
                if request.POST:
                    courierpartner = request.POST.get('courierpartner')
                    payment_mode = request.POST.get('payment_mode')
                    from_date = datetime.datetime.strptime(request.POST.get('from_date'), "%Y-%m-%d").date()
                    to_date = datetime.datetime.strptime(request.POST.get('to_date'), "%Y-%m-%d").date()

                    from_date = from_date + relativedelta(hour=0, minute=0)
                    to_date = to_date + relativedelta(hour=23, minute=59)

                    order_qs = []
                    track_qs = []
                    if payment_mode == TrackingOrWayBillNumber.COD:
                        order_qs = Order.objects.filter(
                            status=Order.SUBMITTED, order_date__gte=from_date, order_date__lte=to_date,
                            payment_method=Order.CASH_ON_DELIVERY).order_by('-created')
                        track_qs = TrackingOrWayBillNumber.objects.select_related('courierpartner') \
                            .filter(courierpartner=courierpartner, payment_mode=payment_mode,
                                    status=TrackingOrWayBillNumber.UNUSED)
                    elif payment_mode == TrackingOrWayBillNumber.PRE_PAID:
                        order_qs = Order.objects.filter(
                            ~Q(payment_method=Order.CASH_ON_DELIVERY), order_date__gte=from_date,
                            order_date__lte=to_date + relativedelta(hour=23, minute=59), status=Order.SUBMITTED) \
                            .order_by('-created')
                        track_qs = TrackingOrWayBillNumber.objects.select_related('courierpartner') \
                            .filter(courierpartner=courierpartner, payment_mode=payment_mode,
                                    status=TrackingOrWayBillNumber.UNUSED)
                    else:
                        self.add_error('payment_mode', 'Reverse shipment can\'t create here.')

                    if not request.user.is_superuser:
                        try:
                            vendor_admin = VendorAdminUser.objects.get(request.user)
                            order_qs = order_qs.select_related('vendor').filter(vendor=vendor_admin.vendor)
                            order_list = [(order.id, order) for order in order_qs]
                            self.fields['order'].choices = order_list
                        except VendorAdminUser.DoesNotExist:
                            pass
                    else:
                        order_list = [(order.id, order) for order in order_qs]
                        self.fields['order'].choices = order_list

                        track_list = [(track.id, track) for track in track_qs]
                        self.fields['trackingorwaybill'].choices = track_list

    def clean(self):
        cleaned_data = super(ShipmentCreateForm, self).clean()
        courierpartner = cleaned_data.get('courierpartner')
        payment_mode = cleaned_data.get('payment_mode')
        from_date = cleaned_data.get('from_date')
        to_date = cleaned_data.get('to_date')
        trackingorwaybill = cleaned_data.get('trackingorwaybill')
        order = cleaned_data.get('order')

        if not courierpartner:
            self.add_error('courierpartner', 'Please Select Courier service provider.')
        if not payment_mode:
            self.add_error('payment_mode', 'Please select payment mode e.g. like Pre-Paid or COD.')
        if from_date and to_date:
            if to_date <= from_date:
                self.add_error('', 'From date should be less than To date !')
        if not trackingorwaybill:
            self.add_error('trackingorwaybill', 'Please Select Tracking or WayBill Number.')
        if not order:
            self.add_error('order', 'Please Select Order.')

        return self.cleaned_data


class ShipmentReverseForm(forms.Form):
    courier_qs = CourierPartner.objects.all()
    courier_list = []
    courierpartner = forms.ChoiceField(choices=courier_list, widget=forms.Select, required=True)
    payment_mode = forms.ChoiceField(choices=[(TrackingOrWayBillNumber.REVERSE, 'Reverse'), ],
                                     widget=forms.Select, required=True)
    trackingorwaybill = forms.ChoiceField(choices=[], widget=forms.Select, required=False)
    order = forms.ChoiceField(choices=[], widget=forms.Select, required=False)

    def __init__(self, *args, **kwargs):
        req_obj = kwargs.pop('req_obj', None)
        super(ShipmentReverseForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset(
                '',
                Div('courierpartner', css_class='col-md-3'),
                Div('payment_mode', css_class='col-md-3'),
                Div('trackingorwaybill', css_class='col-md-3'),
                Div('order', css_class='col-md-3'),
            ),
            # FormActions(
            #     Submit('submit', 'Submit', css_class='inline-block pull-right')
            # )
        )

        if req_obj:
            request = req_obj.get('request', None)

            if request:
                if request.POST:
                    courierpartner = request.POST.get('courierpartner')
                    payment_mode = request.POST.get('payment_mode')

                    order_qs = []
                    track_qs = []

                    one_week_ago = datetime.date.today() - datetime.timedelta(days=7)
                    # from_date = one_week_ago + relativedelta(hour=0, minute=0)
                    # to_date = datetime.date.today() + relativedelta(hour=23, minute=59)
                    if payment_mode == str(TrackingOrWayBillNumber.REVERSE):
                        # order_ids = Shipment.objects.filter(Q(Q(modified__gte=from_date, modified__lte=to_date) |
                        #                                       Q(created__gte=from_date, created__lte=to_date)),
                        #                                     status=Shipment.DELIVERED).values('order__id', )
                        order_ids = OrderReturn.objects.select_related('vendor', 'customer', 'order', 'reason') \
                            .prefetch_related(Prefetch('customer', queryset=User.objects.filter(
                            is_active=True, is_staff=False, is_superuser=False))).filter(status=OrderReturn.SUBMITTED) \
                            .values('order__id')

                        order_qs = Order.objects.filter(id__in=order_ids).order_by('-created')
                        track_qs = TrackingOrWayBillNumber.objects.select_related('courierpartner') \
                            .filter(courierpartner=courierpartner, payment_mode=payment_mode,
                                    status=TrackingOrWayBillNumber.UNUSED)
                    else:
                        self.add_error('payment_mode', 'You can create only reverse pick-up here.')
                    if not request.user.is_superuser:
                        try:
                            vendor_admin = VendorAdminUser.objects.get(request.user)
                            order_qs = order_qs.select_related('vendor').filter(vendor=vendor_admin.vendor)
                            order_list = [(order.id, order) for order in order_qs]
                            self.fields['order'].choices = order_list
                        except VendorAdminUser.DoesNotExist:
                            pass
                    else:
                        order_list = [(order.id, order) for order in order_qs]
                        self.fields['order'].choices = [('', 'Select')] + order_list

                        track_list = [(track.id, track) for track in track_qs]
                        self.fields['trackingorwaybill'].choices = [('', 'Select')] + track_list

    def clean(self):
        cleaned_data = super(ShipmentReverseForm, self).clean()
        courierpartner = cleaned_data.get('courierpartner')
        payment_mode = cleaned_data.get('payment_mode')
        trackingorwaybill = cleaned_data.get('trackingorwaybill')
        order = cleaned_data.get('order')

        if not courierpartner:
            self.add_error('courierpartner', 'Please Select Courier service provider.')
        if not payment_mode:
            self.add_error('payment_mode', 'Please select payment mode reverse.')
        if not trackingorwaybill:
            self.add_error('trackingorwaybill', 'Please Select Tracking or WayBill Number.')
        if not order:
            self.add_error('order', 'Please Select Order.')

        return self.cleaned_data


class ShipmentCancelForm(forms.ModelForm):
    # shipment_qs = Shipment.objects.select_related('courierpartner', 'created_by') \
    #     .prefetch_related(Prefetch('created_by', queryset=User.objects.filter(is_staff=True, is_superuser=True))
    #                       ).filter(status__in=[Shipment.IN_PROGRESS, Shipment.IN_TRANSIT])
    # shipment_list = [(shipment.id, shipment) for shipment in shipment_qs]
    # shipment = forms.MultipleChoiceField(choices=shipment_list, widget=forms.SelectMultiple, required=True)
    comments = forms.CharField(max_length=256, widget=forms.Textarea(attrs={'rows': 3, 'cols': 40}), required=False)

    class Meta:
        model = ShipmentCancelReason

        exclude = (
            'success',
            'reason',
            'cancelled_by'
        )

    def __init__(self, *args, **kwargs):
        super(ShipmentCancelForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset(
                '',
                Div('shipment', css_class='col-md-5'),
                Div('comments', css_class='col-md-4'),
            ),
            # FormActions(
            #     Submit('submit', 'Submit', css_class='inline-block pull-right')
            # )
        )

        shipment_qs = Shipment.objects.select_related('courierpartner', 'created_by') \
            .prefetch_related(Prefetch('created_by', queryset=User.objects.filter(is_staff=True, is_superuser=True))
                              ).filter(status__in=[Shipment.PICKUP_REGISTERED, Shipment.IN_PROGRESS,
                                                   Shipment.PICKUP_NOT_DONE, Shipment.PICKUP_DONE, Shipment.IN_TRANSIT])

        self.fields['shipment'].queryset = shipment_qs

    def clean(self):
        cleaned_data = super(ShipmentCancelForm, self).clean()
        shipment = cleaned_data['shipment']
        comments = cleaned_data['comments']

        if not shipment:
            self.add_error('shipment', 'Please Select shipment.')

        if not comments:
            self.add_error('comments', 'Please give reason for cancel the shipment.')

        return self.cleaned_data


class ShipmentManifestFilterForm(forms.Form):
    from_date = forms.DateField(initial=datetime.date.today(), widget=forms.TextInput(attrs={'type': 'date'}),
                                required=True)
    to_date = forms.DateField(initial=datetime.date.today(), widget=forms.TextInput(attrs={'type': 'date'}),
                              required=True)

    def __init__(self, *args, **kwargs):
        super(ShipmentManifestFilterForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset(
                '',
                Div('from_date', css_class='col-md-2'),
                Div('to_date', css_class='col-md-2'),
                FormActions(
                    Submit('submit', 'Submit', css_class='inline-block pull-right')
                )
            )
        )

    def clean(self):
        cleaned_data = super(ShipmentManifestFilterForm, self).clean()

        from_date = cleaned_data.get('from_date')
        to_date = cleaned_data.get('to_date')

        if from_date and to_date:

            if to_date <= from_date:
                raise forms.ValidationError("From date should be less than To date !")

        return self.cleaned_data


class NonDeliveryReportDataForm(forms.ModelForm):
    # shipment = forms.ChoiceField(widget=forms.Select, required=True)
    # instruction = forms.ChoiceField(choices=NonDeliveryReportData.INSTRUCTIONS, widget=forms.Select, required=True)
    comments = forms.CharField(max_length=256, widget=forms.Textarea(attrs={'rows': 4, 'cols': 40}), required=False)

    class Meta:
        model = NonDeliveryReportData
        exclude = (
            'status',
            'error_message',
            'updated_by'
        )

    def __init__(self, *args, **kwargs):
        super(NonDeliveryReportDataForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset(
                '',
                Div('shipment', css_class='col-md-5'),
                Div('instruction', css_class='col-md-2'),
                Div('comments', css_class='col-md-4'),
                FormActions(
                    Submit('submit', 'Submit', css_class='inline-block pull-right')
                )
            ),
        )

        shipment_ids = NonDeliveryReportData.objects.filter(status=True).values_list('shipment__id')

        shipment_qs = Shipment.objects.select_related('courierpartner', 'created_by') \
            .prefetch_related(Prefetch('created_by', queryset=User.objects.filter(is_staff=True, is_superuser=True))
                              ).filter(~Q(id__in=shipment_ids), courierpartner__api_name=CourierPartner.ECOMEXPRESS,
                                       status=Shipment.NDR)

        self.fields['shipment'].queryset = shipment_qs

    def clean(self):
        cleaned_data = super(NonDeliveryReportDataForm, self).clean()
        shipment = cleaned_data['shipment']
        comments = cleaned_data['comments']
        instruction = cleaned_data['instruction']

        if not shipment:
            self.add_error('shipment', 'Please Select shipment.')

        if not instruction:
            self.add_error('instruction', 'Please select instruction.')

        if not comments:
            self.add_error('comments', 'Please give text commets.')

        return self.cleaned_data


class FetchWayBillsForm(forms.ModelForm):
    class Meta:
        model = FetchWayBills
        exclude = (
            'reference_id',
            'success',
            'awb',
            'fetched_by'
        )

    def __init__(self, *args, **kwargs):
        super(FetchWayBillsForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset(
                '',
                Div('courierpartner', css_class='col-md-3'),
                Div('type', css_class='col-md-3'),
                Div('count', css_class='col-md-3'),
            ),
            FormActions(
                Submit('submit', 'Submit', css_class='inline-block pull-right')
            )
        )

    def clean(self):
        cleaned_data = super(FetchWayBillsForm, self).clean()
        courierpartner = cleaned_data['courierpartner']
        type = cleaned_data['type']
        count = cleaned_data['count']

        if not courierpartner:
            self.add_error('shipment', 'Please Select shipment.')

        if not type:
            self.add_error('type', 'Please select type.')

        if not count:
            self.add_error('count', 'Enter the number of AWB to be fetched from the API in one go.')

        if int(count) >= 50000 or int(count) < 10:
            self.add_error('count', 'It must be less than or equal to Max fetch AWB. e.g. 100,130,200,1000 etc.'
                                    ' (MAX <50000)')

        return self.cleaned_data


class ShipmentTrackingForm(forms.Form):
    last_30_days_from_today = timezone.now() + relativedelta(months=-1)
    shipment_qs = Shipment.objects.select_related('courierpartner').prefetch_related(
        Prefetch('courierpartner', queryset=CourierPartner.objects.all())).filter(modified__lt=last_30_days_from_today)
    track_list = []
    tracking_or_waybill_no = forms.MultipleChoiceField(choices=track_list, widget=forms.SelectMultiple, required=False)
    tracking_or_waybill_nos = forms.CharField(max_length=256, widget=forms.Textarea(attrs={'rows': 4, 'cols': 40}),
                                              required=False, help_text="Multiple numbers seperated with (,)"
                                                                        " coma mandatory.")

    def __init__(self, *args, **kwargs):
        super(ShipmentTrackingForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.fields['tracking_or_waybill_no'].widget.attrs['size'] = '10'
        self.helper.layout = Layout(
            Fieldset(
                '',
                Div('tracking_or_waybill_no', css_class='col-md-4'),
                Div(HTML('<label><br/>or enter</label>'), css_class='col-md-1'),
                Div('tracking_or_waybill_nos', css_class='col-md-4'),
            ),
            FormActions(
                Submit('submit', 'Submit', css_class='inline-block pull-right')
            )
        )

    def clean(self):
        cleaned_data = super(ShipmentTrackingForm, self).clean()
        tracking_or_waybill_no = cleaned_data['tracking_or_waybill_no']
        tracking_or_waybill_nos = cleaned_data['tracking_or_waybill_nos']

        if not tracking_or_waybill_no and not tracking_or_waybill_nos:
            self.add_error('', 'Please Select or enter tracking or waybill(s).')

        if tracking_or_waybill_no and tracking_or_waybill_nos:
            self.add_error('', 'Please Select or enter tracking or waybill(s) either one field only.')

        return self.cleaned_data


class EcomPincodeServiceableFilterForm(forms.Form):
    state = forms.ChoiceField(choices=[], widget=forms.Select, required=False)
    date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=False)
    download_as_csv_only = forms.BooleanField(widget=forms.CheckboxInput, required=False)

    def __init__(self, *args, **kwargs):
        super(EcomPincodeServiceableFilterForm, self).__init__(*args, **kwargs)

        states = StateProvince.objects.all()
        state_choices = [(state.iso_code, state) for state in states]

        self.fields['state'].choices=[('', 'All States')] + state_choices

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset(
                'Filters wise',
                Div('state', css_class='col-md-3'),
                Div('date', css_class='col-md-3'),
                Div('download_as_csv_only', css_class='col-md-1'),
            ),
            # FormActions(
            #     Submit('submit', 'Submit', css_class='inline-block pull-right')
            # )
        )

    def clean(self):
        cleaned_data = super(EcomPincodeServiceableFilterForm, self).clean()

        return self.cleaned_data


class ForwardShipmentForm(forms.Form):
    AWB_NUMBER = forms.CharField(max_length=32, required=True, help_text="Pre-allocated unused AWB number.")
    ORDER_NUMBER = forms.CharField(max_length=16, required=True)
    PRODUCT = forms.CharField(max_length=8, required=True, help_text="Ecom product type. It can be COD or PPD")
    CONSIGNEE = forms.CharField(max_length=80, required=True, help_text="Name of the Consignee")
    CONSIGNEE_ADDRESS1 = forms.CharField(max_length=256, required=True)
    CONSIGNEE_ADDRESS2 = forms.CharField(max_length=256, required=False)
    CONSIGNEE_ADDRESS3 = forms.CharField(max_length=256, required=False)
    DESTINATION_CITY = forms.CharField(max_length=80, required=False, help_text="Consignee City")
    PINCODE = forms.CharField(max_length=12, required=True,
                              help_text="Consignee Pin Code. Based on this pin code, Shipment will be allocated to Ecom"
                                        " branch for delivery.")
    STATE = forms.CharField(max_length=80, required=True, help_text="Consignee State")
    MOBILE = forms.CharField(max_length=15, required=True,
                             help_text="Mobile number of Consignee. SMS alerts will be send to this number")
    TELEPHONE = forms.CharField(max_length=15, required=False)
    ITEM_DESCRIPTION = forms.CharField(max_length=256, required=True)
    PIECES = forms.CharField(max_length=2, required=True,
                             help_text="Specify number of items that are there in the package.")
    COLLECTABLE_VALUE = forms.CharField(max_length=16, required=True,
                                        help_text="Mandatory for COD shipments. For PPD  shipments pass 0. This is the "
                                                  "amount which will be collected from consignee.")
    DECLARED_VALUE = forms.CharField(max_length=16, required=True,
                                     help_text="Declared (Invoice) value of the shipment. Thisis the value on which all"
                                               " tax amounts will be calculated e.g. Octroi/Entry Tax")
    ACTUAL_WEIGHT = forms.CharField(max_length=8, required=True, help_text="Actual Dead weight of the shipment in"
                                                                           " KGs. Pass 0.5 for 500 Grams.")
    VOLUMETRIC_WEIGHT = forms.CharField(max_length=8, required=False)
    LENGTH = forms.CharField(max_length=8, required=True)
    BREADTH = forms.CharField(max_length=8, required=True)
    HEIGHT = forms.CharField(max_length=8, required=True)
    PICKUP_NAME = forms.CharField(max_length=80, required=True)
    PICKUP_ADDRESS_LINE1 = forms.CharField(max_length=256, required=True)
    PICKUP_ADDRESS_LINE2 = forms.CharField(max_length=256, required=False)
    PICKUP_PINCODE = forms.CharField(max_length=12, required=True)
    PICKUP_PHONE = forms.CharField(max_length=15, required=True)
    PICKUP_MOBILE = forms.CharField(max_length=15, required=True)
    RETURN_NAME = forms.CharField(max_length=80, required=True)
    RETURN_ADDRESS_LINE1 = forms.CharField(max_length=256, required=True)
    RETURN_ADDRESS_LINE2 = forms.CharField(max_length=256, required=False)
    RETURN_PINCODE = forms.CharField(max_length=12, required=True)
    RETURN_PHONE = forms.CharField(max_length=15, required=True)
    RETURN_MOBILE = forms.CharField(max_length=15, required=True)
    ADDONSERVICE = forms.CharField(max_length=256, required=False,
                                   help_text="For value added services pass the corresponding VAS code e.g. To have "
                                             "Next day delivery mention \'NDD\'. VAS services are chargeable extra "
                                             "hence pass only when you have agreed on extra charges.")
    DG_SHIPMENT = forms.CharField(max_length=8, required=True,
                                  help_text="Pass \'True\' in case shipment package contains any item that is"
                                            " restricted for air travel as per DGCA guidelines. "
                                            "Otherwise pass \'False\'")

    class Meta:
        fieldsets = ('AWB_NUMBER',
                     'ORDER_NUMBER',
                     'PRODUCT',
                     'CONSIGNEE',
                     'CONSIGNEE_ADDRESS1',
                     'CONSIGNEE_ADDRESS2',
                     'CONSIGNEE_ADDRESS3',
                     'DESTINATION_CITY',
                     'PINCODE',
                     'STATE',
                     'MOBILE',
                     'TELEPHONE',
                     'ITEM_DESCRIPTION',
                     'PIECES',
                     'COLLECTABLE_VALUE',
                     'DECLARED_VALUE',
                     'ACTUAL_WEIGHT',
                     'VOLUMETRIC_WEIGHT',
                     'LENGTH',
                     'BREADTH',
                     'HEIGHT',
                     'PICKUP_NAME',
                     'PICKUP_ADDRESS_LINE1',
                     'PICKUP_ADDRESS_LINE2',
                     'PICKUP_PINCODE',
                     'PICKUP_PHONE',
                     'PICKUP_MOBILE',
                     'RETURN_NAME',
                     'RETURN_ADDRESS_LINE1',
                     'RETURN_ADDRESS_LINE2',
                     'RETURN_PINCODE',
                     'RETURN_PHONE',
                     'RETURN_MOBILE',
                     'ADDONSERVICE',
                     'DG_SHIPMENT'
                     )

    def __init__(self, *args, **kwargs):
        super(ForwardShipmentForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False

        self.fields['AWB_NUMBER'].widget.attrs['readonly'] = True
        self.fields['ORDER_NUMBER'].widget.attrs['readonly'] = True
        self.fields['PRODUCT'].widget.attrs['readonly'] = True

        initial = kwargs.get('initial', {})
        self.helper.layout = Layout(
            Fieldset(
                'Edit %s - %s Shipment' % (initial.get('ORDER_NUMBER'), initial.get('AWB_NUMBER')),
                Fieldset('Order Shipment',
                         Div('AWB_NUMBER', css_class='col-md-4 inline-block'),
                         Div('ORDER_NUMBER', css_class='col-md-4 inline-block'),
                         Div('PRODUCT', css_class='col-md-4 inline-block')
                         ),
                Fieldset('Customer Details',
                         Div('CONSIGNEE', css_class='col-md-4 inline-block'),
                         Div('CONSIGNEE_ADDRESS1', css_class='col-md-4 inline-block'),
                         Div('CONSIGNEE_ADDRESS2', css_class='col-md-4 inline-block'),
                         Div('CONSIGNEE_ADDRESS3', css_class='col-md-4 inline-block'),
                         Div('DESTINATION_CITY', css_class='col-md-4 inline-block'),
                         Div('PINCODE', css_class='col-md-4 inline-block'),
                         Div('STATE', css_class='col-md-4 inline-block'),
                         Div('MOBILE', css_class='col-md-4 inline-block'),
                         Div('TELEPHONE', css_class='col-md-4 inline-block')
                         ),
                Fieldset('Shipment Details',
                         Div('ITEM_DESCRIPTION', css_class='col-md-4 inline-block'),
                         Div('PIECES', css_class='col-md-4 inline-block'),
                         Div('COLLECTABLE_VALUE', css_class='col-md-4 inline-block'),
                         Div('DECLARED_VALUE', css_class='col-md-4 inline-block'),
                         Div('ACTUAL_WEIGHT', css_class='col-md-4 inline-block'),
                         Div('VOLUMETRIC_WEIGHT', css_class='col-md-4 inline-block'),
                         Div('LENGTH', css_class='col-md-4 inline-block'),
                         Div('BREADTH', css_class='col-md-4 inline-block'),
                         Div('HEIGHT', css_class='col-md-4 inline-block')
                         ),
                Fieldset('Pickup Address',
                         Div('PICKUP_NAME', css_class='col-md-4 inline-block'),
                         Div('PICKUP_ADDRESS_LINE1', css_class='col-md-4 inline-block'),
                         Div('PICKUP_ADDRESS_LINE2', css_class='col-md-4 inline-block'),
                         Div('PICKUP_PINCODE', css_class='col-md-4 inline-block'),
                         Div('PICKUP_PHONE', css_class='col-md-4 inline-block'),
                         Div('PICKUP_MOBILE', css_class='col-md-4 inline-block')
                         ),
                Fieldset('Return Address',
                         Div('RETURN_NAME', css_class='col-md-4 inline-block'),
                         Div('RETURN_ADDRESS_LINE1', css_class='col-md-4 inline-block'),
                         Div('RETURN_ADDRESS_LINE2', css_class='col-md-4 inline-block'),
                         Div('RETURN_PINCODE', css_class='col-md-4 inline-block'),
                         Div('RETURN_PHONE', css_class='col-md-4 inline-block'),
                         Div('RETURN_MOBILE', css_class='col-md-4 inline-block')
                         ),
                Fieldset('Other Details',
                         Div('ADDONSERVICE', css_class='col-md-4 inline-block'),
                         Div('DG_SHIPMENT', css_class='col-md-4 inline-block')
                         ),
                css_class='small',
            ),
        )

    def clean(self):
        cleaned_data = super(ForwardShipmentForm, self).clean()

        PRODUCT = cleaned_data.get('PRODUCT')
        COLLECTABLE_VALUE = cleaned_data.get('COLLECTABLE_VALUE')
        MOBILE = cleaned_data.get('MOBILE')
        TELEPHONE = cleaned_data.get('TELEPHONE')
        PICKUP_PHONE = cleaned_data.get('PICKUP_PHONE')
        PICKUP_MOBILE = cleaned_data.get('PICKUP_MOBILE')
        RETURN_PHONE = cleaned_data.get('RETURN_PHONE')
        RETURN_MOBILE = cleaned_data.get('RETURN_MOBILE')
        if PRODUCT == TrackingOrWayBillNumber.PRE_PAID:
            if int(float(COLLECTABLE_VALUE)) > 0:
                self.add_error('COLLECTABLE_VALUE', 'Collectable value must zero, if PPD')

        if PRODUCT == TrackingOrWayBillNumber.COD:
            if int(float(COLLECTABLE_VALUE)) <= 0:
                self.add_error('COLLECTABLE_VALUE', 'Collectable value must not zero, if COD')

        if len(MOBILE) != 10:
            self.add_error('MOBILE', 'Enter valid RevPickup Mobile Number')

        if len(TELEPHONE) != 10:
            self.add_error('TELEPHONE', 'Enter valid RevPickup Telephone Number')

        if len(PICKUP_PHONE) != 10:
            self.add_error('PICKUP_PHONE', 'Enter valid Pickup Phone Number')

        if len(PICKUP_MOBILE) != 10:
            self.add_error('PICKUP_MOBILE', 'Enter valid Pickup Mobile Number')

        if len(RETURN_PHONE) != 10:
            self.add_error('RETURN_PHONE', 'Enter valid Return Phone Number')

        if len(RETURN_MOBILE) != 10:
            self.add_error('RETURN_MOBILE', 'Enter valid Return Mobile Number')

        return self.cleaned_data


class SingleItemInfoForm(forms.Form):
    SELLER_TIN = forms.CharField(max_length=32, required=False)
    INVOICE_NUMBER = forms.CharField(max_length=64, required=True, help_text="Invoice Number of the shipment")
    INVOICE_DATE = forms.CharField(max_length=32, required=True, help_text="Invoice date in the format of DD-MMM-YYYY")
    ESUGAM_NUMBER = forms.CharField(max_length=32, required=False, help_text="eSugam number for eligible shipments")
    ITEM_CATEGORY = forms.CharField(max_length=128, required=True,
                                    help_text="Item Category for the purposes of Octroi/GST/Entry tax")
    PACKING_TYPE = forms.CharField(max_length=8, required=False,
                                   help_text="Type of packaging. Specify either Box or Flier")
    PICKUP_TYPE = forms.CharField(max_length=8, required=False,
                                  help_text="Pickup location type i.e. Warehouse or Market Place Seller. Specify WH for"
                                            " Warehouse and SL for Seller, RH for Regional handover.")
    RETURN_TYPE = forms.CharField(max_length=8, required=False,
                                  help_text="Drop location type i.e. Warehouse or Market Place Seller. Specify WH for"
                                            " Warehouse and SL for Seller, RH for Regional handover location")
    PICKUP_LOCATION_CODE = forms.CharField(max_length=40, required=False,
                                           help_text="Unique identifier for this pickup location (WH or Seller) to"
                                                     " uniquely identify this pickup location. Based on this code Ecom "
                                                     "system will")
    SELLER_GSTIN = forms.CharField(max_length=32, required=True, help_text="Seller GST Number")
    GST_HSN = forms.CharField(max_length=32, required=True, help_text="Item\'s HSN code number")
    GST_ERN = forms.CharField(max_length=32, required=False, help_text="GST E-Waybill number")
    GST_TAX_NAME = forms.CharField(max_length=80, required=True, help_text="Which GST tax has been collected e.g."
                                                                           " Delhi GST, Karnataka GST, IGSTN etc.")
    GST_TAX_BASE = forms.CharField(max_length=32, required=True, help_text="Total taxable shipment value on which GST"
                                                                           " has been deducted.")
    DISCOUNT = forms.CharField(max_length=32, required=False)
    GST_TAX_RATE_CGSTN = forms.CharField(max_length=32, required=True)
    GST_TAX_CGSTN = forms.CharField(max_length=32, required=True)
    GST_TAX_RATE_SGSTN = forms.CharField(max_length=32, required=True)
    GST_TAX_SGSTN = forms.CharField(max_length=32, required=True)
    GST_TAX_RATE_IGSTN = forms.CharField(max_length=32, required=True)
    GST_TAX_IGSTN = forms.CharField(max_length=32, required=True)
    GST_TAX_TOTAL = forms.CharField(max_length=32, required=True)

    def __init__(self, *args, **kwargs):
        super(SingleItemInfoForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        initial = kwargs.get('initial', {})
        self.helper.layout = Layout(
            Fieldset('Additional Info',
                     Div('SELLER_TIN', css_class='col-md-4 inline-block'),
                     Div('INVOICE_NUMBER', css_class='col-md-4 inline-block'),
                     Div('INVOICE_DATE', css_class='col-md-4 inline-block'),
                     Div('ESUGAM_NUMBER', css_class='col-md-4 inline-block'),
                     Div('ITEM_CATEGORY', css_class='col-md-4 inline-block'),
                     Div('PACKING_TYPE', css_class='col-md-4 inline-block'),
                     Div('PICKUP_TYPE', css_class='col-md-4 inline-block'),
                     Div('RETURN_TYPE', css_class='col-md-4 inline-block'),
                     Div('PICKUP_LOCATION_CODE', css_class='col-md-4 inline-block'),
                     Div('SELLER_GSTIN', css_class='col-md-4 inline-block'),
                     Div('GST_HSN', css_class='col-md-4 inline-block'),
                     Div('GST_ERN', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_NAME', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_BASE', css_class='col-md-4 inline-block'),
                     Div('DISCOUNT', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_RATE_CGSTN', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_CGSTN', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_RATE_SGSTN', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_SGSTN', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_RATE_IGSTN', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_IGSTN', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_TOTAL', css_class='col-md-4 inline-block'),
                     css_class='small',
                     ),
        )

    def clean(self):
        return super(SingleItemInfoForm, self).clean()


class MultiSellerInfoForm(forms.Form):
    ITEM_DESCRIPTION = forms.CharField(max_length=256, required=True, help_text="")
    ITEM_VALUE = forms.CharField(max_length=16, required=True, help_text="")
    SELLER_TIN = forms.CharField(max_length=32, required=False)
    INVOICE_NUMBER = forms.CharField(max_length=64, required=True, help_text="Invoice Number of the shipment")
    INVOICE_DATE = forms.CharField(max_length=32, required=True, help_text="Invoice date in the format of DD-MMM-YYYY")
    ESUGAM_NUMBER = forms.CharField(max_length=32, required=False, help_text="eSugam number for eligible shipments")
    ITEM_CATEGORY = forms.CharField(max_length=80, required=True,
                                    help_text="Item Category for the purposes of Octroi/GST/Entry tax")
    SELLER_NAME = forms.CharField(max_length=80, required=True, help_text="")
    SELLER_ADDRESS = forms.CharField(max_length=256, required=True, help_text="")
    SELLER_STATE = forms.CharField(max_length=80, required=True, help_text="")
    SELLER_PINCODE = forms.CharField(max_length=12, required=True, help_text="")
    SELLER_GSTIN = forms.CharField(max_length=32, required=True, help_text="Seller GST Number")
    GST_HSN = forms.CharField(max_length=32, required=True, help_text="Item\'s HSN code number")
    GST_ERN = forms.CharField(max_length=32, required=False, help_text="GST E-Waybill number")
    GST_TAX_NAME = forms.CharField(max_length=80, required=True, help_text="Which GST tax has been collected e.g."
                                                                           " Delhi GST, Karnataka GST, IGSTN etc.")
    GST_TAX_BASE = forms.CharField(max_length=32, required=True, help_text="Total taxable shipment value on which GST"
                                                                           " has been deducted.")
    DISCOUNT = forms.CharField(max_length=32, required=False)
    GST_TAX_RATE_CGSTN = forms.CharField(max_length=32, required=True)
    GST_TAX_CGSTN = forms.CharField(max_length=32, required=True)
    GST_TAX_RATE_SGSTN = forms.CharField(max_length=32, required=True)
    GST_TAX_SGSTN = forms.CharField(max_length=32, required=True)
    GST_TAX_RATE_IGSTN = forms.CharField(max_length=32, required=True)
    GST_TAX_IGSTN = forms.CharField(max_length=32, required=True)
    GST_TAX_TOTAL = forms.CharField(max_length=32, required=True)

    def __init__(self, *args, **kwargs):
        super(MultiSellerInfoForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        initial = kwargs.get('initial', {})
        self.helper.layout = Layout(
            Fieldset('Multi Seller Info - %s' % (initial.get("ITEM_DESCRIPTION")),
                     Div('ITEM_DESCRIPTION', css_class='col-md-4 inline-block'),
                     Div('ITEM_VALUE', css_class='col-md-4 inline-block'),
                     Div('ITEM_CATEGORY', css_class='col-md-4 inline-block'),
                     Div('SELLER_NAME', css_class='col-md-4 inline-block'),
                     Div('SELLER_ADDRESS', css_class='col-md-4 inline-block'),
                     Div('SELLER_STATE', css_class='col-md-4 inline-block'),
                     Div('SELLER_PINCODE', css_class='col-md-4 inline-block'),
                     Div('SELLER_TIN', css_class='col-md-4 inline-block'),
                     Div('INVOICE_NUMBER', css_class='col-md-4 inline-block'),
                     Div('INVOICE_DATE', css_class='col-md-4 inline-block'),
                     Div('ESUGAM_NUMBER', css_class='col-md-4 inline-block'),
                     Div('SELLER_GSTIN', css_class='col-md-4 inline-block'),
                     Div('GST_HSN', css_class='col-md-4 inline-block'),
                     Div('GST_ERN', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_NAME', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_BASE', css_class='col-md-4 inline-block'),
                     Div('DISCOUNT', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_RATE_CGSTN', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_CGSTN', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_RATE_SGSTN', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_SGSTN', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_RATE_IGSTN', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_IGSTN', css_class='col-md-4 inline-block'),
                     Div('GST_TAX_TOTAL', css_class='col-md-4 inline-block'),
                     css_class='small',
                     ),
        )

    def clean(self):
        return super(MultiSellerInfoForm, self).clean()


class ReverseShipmentValidateForm(forms.Form):
    AWB_NUMBER = forms.CharField(max_length=32, required=True, help_text="Pre-allocated unused AWB number.")
    ORDER_NUMBER = forms.CharField(max_length=16, required=True)
    PRODUCT = forms.CharField(max_length=8, required=True, help_text="Ecom product type. It must be REV")
    REVPICKUP_NAME = forms.CharField(max_length=80, required=True)
    REVPICKUP_ADDRESS1 = forms.CharField(max_length=256, required=True)
    REVPICKUP_ADDRESS2 = forms.CharField(max_length=256, required=False)
    REVPICKUP_ADDRESS3 = forms.CharField(max_length=256, required=False)
    REVPICKUP_CITY = forms.CharField(max_length=80, required=True)
    REVPICKUP_PINCODE = forms.CharField(max_length=12, required=True, help_text="REV pickup pincode. Based on this pin"
                                                                                " code, Shipment will be allocated to"
                                                                                " Ecom branch for REV Pickup.")
    REVPICKUP_STATE = forms.CharField(max_length=80, required=True)
    REVPICKUP_MOBILE = forms.CharField(max_length=15, required=True,
                                       help_text="Pass only 10 DIGIT mobile number without any spaces or any other"
                                                 " character. SMS alerts will be send to this number.")
    REVPICKUP_TELEPHONE = forms.CharField(max_length=15, required=False,
                                          help_text="Pass only 10 DIGIT Telephone number without any spaces or any"
                                                    " other character.")
    PIECES = forms.CharField(max_length=2, required=True,
                             help_text="Specify number of items that are there in the package.")
    COLLECTABLE_VALUE = forms.CharField(max_length=16, required=True,
                                        help_text="This is the amount which will be collected from consignee. Cash "
                                                  "amount to be collected if any of the activity is of Cash collection."
                                                  " Pass 0 if nothing to be collected")
    DECLARED_VALUE = forms.CharField(max_length=16, required=True,
                                     help_text="Declared (Invoice) value of the shipment. This is the value on which"
                                               " all tax amounts will be calculated e.g. Octroi/Entry Tax")
    ITEM_DESCRIPTION = forms.CharField(max_length=256, required=True, help_text="Item Description of the package.")
    ACTUAL_WEIGHT = forms.CharField(max_length=8, required=False,
                                    help_text="Actual Dead weight of the shipment in KGs. Pass 0.5 for 500 Gms")
    VOLUMETRIC_WEIGHT = forms.CharField(max_length=8, required=True, help_text="Volumetric weight for the shipment")
    LENGTH = forms.CharField(max_length=8, required=True,
                             help_text="Length of the Shipment package with packing material.")
    BREADTH = forms.CharField(max_length=8, required=True,
                              help_text="Breadth of the Shipment package with packing material.")
    HEIGHT = forms.CharField(max_length=8, required=True,
                             help_text="Height of the Shipment package with packing material.")
    VENDOR_ID = forms.CharField(max_length=128, required=False, help_text="Vendor ID is optional. However, if provided "
                                                                          "the other pickup fields will be ignored.")
    DROP_NAME = forms.CharField(max_length=80, required=True,
                                help_text="Drop point name from where collected shipments should be dropped.")
    DROP_ADDRESS_LINE1 = forms.CharField(max_length=256, required=True)
    DROP_ADDRESS_LINE2 = forms.CharField(max_length=256, required=False)
    DROP_PINCODE = forms.CharField(max_length=12, required=True)
    DROP_MOBILE = forms.CharField(max_length=15, required=False,
                                  help_text="Mobile number of Drop Location contact person. Pass only 10 DIGIT mobile"
                                            " number without any spaces or any other character.")
    DROP_PHONE = forms.CharField(max_length=15, required=True,
                                 help_text="Telephone number of Drop point. Pass only 10 DIGIT mobile number without "
                                           "any spaces or any other character.")
    EXTRA_INFORMATION = forms.CharField(max_length=256, required=False,
                                        help_text="This information is printed on e.g. additional order number or "
                                                  "Reverse Shipment Pack slip")
    DG_SHIPMENT = forms.CharField(max_length=16, required=True,
                                  help_text="Pass \'True\' in case shipment package contains any item that is "
                                            "restricted for air travel as per DGCA guidelines. Otherwise pass \'False\'")
    SELLER_TIN = forms.CharField(max_length=32, required=False)
    INVOICE_NUMBER = forms.CharField(max_length=40, required=True, help_text="Invoice Number of the shipment")
    INVOICE_DATE = forms.CharField(max_length=32, required=True,
                                   help_text="Invoice date in the format of \"DD-MMM-YYYY\"")
    ESUGAM_NUMBER = forms.CharField(max_length=40, required=False, help_text="eSugam number for eligible shipments")
    ITEM_CATEGORY = forms.CharField(max_length=128, required=True, help_text="Item Category for Octroi/GST/Entry tax")
    ITEM_VALUE = forms.CharField(max_length=256, required=False)
    PACKING_TYPE = forms.CharField(max_length=32, required=False,
                                   help_text="Type of packaging. Specify either Box or Flier")
    PICKUP_TYPE = forms.CharField(max_length=16, required=False,
                                  help_text="Pickup location type i.e. Warehouse or Market Place Seller. "
                                            "Specify WH for Warehouse and SL for Seller, RH for Regional handover")
    RETURN_TYPE = forms.CharField(max_length=16, required=False,
                                  help_text="Drop location type i.e. Warehouse or Market Place Seller. Specify WH "
                                            "for Warehouse and SLfor Seller, RH for Regional handover location")
    PICKUP_LOCATION_CODE = forms.CharField(max_length=32, required=False,
                                           help_text="Unique identifier for this pickup location (WH or Seller) to "
                                                     "uniquely identify this pickup location.")
    SELLER_GSTIN = forms.CharField(max_length=32, required=True)
    GST_HSN = forms.CharField(max_length=32, required=True, help_text="Item's HSN code number")
    GST_ERN = forms.CharField(max_length=32, required=False, help_text="GST E-Waybill number")
    GST_TAX_NAME = forms.CharField(max_length=80, required=True,
                                   help_text="Which GST tax has been collected e.g. Delhi GST,")
    GST_TAX_BASE = forms.CharField(max_length=16, required=True,
                                   help_text="Total taxable shipment value on which GST has")
    GST_TAX_RATE_CGSTN = forms.CharField(max_length=8, required=True)
    GST_TAX_RATE_SGSTN = forms.CharField(max_length=8, required=True)
    GST_TAX_RATE_IGSTN = forms.CharField(max_length=8, required=True)
    GST_TAX_TOTAL = forms.CharField(max_length=16, required=True)
    GST_TAX_CGSTN = forms.CharField(max_length=16, required=True,
                                    help_text="Central GST share out of total tax deducted.")
    GST_TAX_SGSTN = forms.CharField(max_length=16, required=True,
                                    help_text="State GST share out of total tax deducted.")
    GST_TAX_IGSTN = forms.CharField(max_length=16, required=True, help_text="Interstate GST share out of total tax")
    DISCOUNT = forms.CharField(max_length=16, required=False,
                               help_text="Discount given on the item in absolute number.")

    class Meta:
        fieldsets = (
            'AWB_NUMBER',
            'ORDER_NUMBER',
            'PRODUCT',
            'REVPICKUP_NAME',
            'REVPICKUP_ADDRESS1',
            'REVPICKUP_ADDRESS2',
            'REVPICKUP_ADDRESS3',
            'REVPICKUP_CITY',
            'REVPICKUP_PINCODE',
            'REVPICKUP_STATE',
            'REVPICKUP_MOBILE',
            'REVPICKUP_TELEPHONE',
            'PIECES',
            'COLLECTABLE_VALUE',
            'DECLARED_VALUE',
            'ACTUAL_WEIGHT',
            'VOLUMETRIC_WEIGHT',
            'LENGTH',
            'BREADTH',
            'HEIGHT',
            'VENDOR_ID',
            'DROP_NAME',
            'DROP_ADDRESS_LINE1',
            'DROP_ADDRESS_LINE2',
            'DROP_PINCODE',
            'DROP_MOBILE',
            'ITEM_DESCRIPTION',
            'DROP_PHONE',
            'EXTRA_INFORMATION',
            'DG_SHIPMENT',
            'SELLER_TIN',
            'INVOICE_NUMBER',
            'INVOICE_DATE',
            'ESUGAM_NUMBER',
            'ITEM_CATEGORY',
            'ITEM_VALUE',
            'PACKING_TYPE',
            'PICKUP_TYPE',
            'RETURN_TYPE',
            'PICKUP_LOCATION_CODE',
            'SELLER_GSTIN',
            'GST_HSN',
            'GST_ERN',
            'GST_TAX_NAME',
            'GST_TAX_BASE',
            'GST_TAX_RATE_CGSTN',
            'GST_TAX_RATE_SGSTN',
            'GST_TAX_RATE_IGSTN',
            'GST_TAX_TOTAL',
            'GST_TAX_CGSTN',
            'GST_TAX_SGSTN',
            'GST_TAX_IGSTN',
            'DISCOUNT'
        )

    def __init__(self, *args, **kwargs):
        super(ReverseShipmentValidateForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False

        self.fields['AWB_NUMBER'].widget.attrs['readonly'] = True
        self.fields['ORDER_NUMBER'].widget.attrs['readonly'] = True
        self.fields['PRODUCT'].widget.attrs['readonly'] = True

        initial = kwargs.get('initial', {})
        self.helper.layout = Layout(
            Fieldset('Edit %s - %s Shipment' % (initial.get('ORDER_NUMBER'), initial.get('AWB_NUMBER')),
                     Fieldset('Order Shipment',
                              Div('AWB_NUMBER', css_class='col-md-4 inline-block'),
                              Div('ORDER_NUMBER', css_class='col-md-4 inline-block'),
                              Div('PRODUCT', css_class='col-md-4 inline-block')
                              ),
                     Fieldset('Reverse Pickup Location',
                              Div('REVPICKUP_NAME', css_class='col-md-4 inline-block'),
                              Div('REVPICKUP_ADDRESS1', css_class='col-md-4 inline-block'),
                              Div('REVPICKUP_ADDRESS2', css_class='col-md-4 inline-block'),
                              Div('REVPICKUP_ADDRESS3', css_class='col-md-4 inline-block'),
                              Div('REVPICKUP_CITY', css_class='col-md-4 inline-block'),
                              Div('REVPICKUP_PINCODE', css_class='col-md-4 inline-block'),
                              Div('REVPICKUP_STATE', css_class='col-md-4 inline-block'),
                              Div('REVPICKUP_MOBILE', css_class='col-md-4 inline-block'),
                              Div('REVPICKUP_TELEPHONE', css_class='col-md-4 inline-block')
                              ),
                     Fieldset('Drop Location',
                              Div('DROP_NAME', css_class='col-md-4 inline-block'),
                              Div('DROP_ADDRESS_LINE1', css_class='col-md-4 inline-block'),
                              Div('DROP_ADDRESS_LINE2', css_class='col-md-4 inline-block'),
                              Div('DROP_PINCODE', css_class='col-md-4 inline-block'),
                              Div('DROP_MOBILE', css_class='col-md-4 inline-block'),
                              Div('DROP_PHONE', css_class='col-md-4 inline-block')
                              ),
                     Fieldset('Shipment Details',
                              Div('ITEM_DESCRIPTION', css_class='col-md-4 inline-block'),
                              Div('PIECES', css_class='col-md-4 inline-block'),
                              Div('COLLECTABLE_VALUE', css_class='col-md-4 inline-block'),
                              Div('DECLARED_VALUE', css_class='col-md-4 inline-block'),
                              Div('ACTUAL_WEIGHT', css_class='col-md-4 inline-block'),
                              Div('VOLUMETRIC_WEIGHT', css_class='col-md-4 inline-block'),
                              Div('LENGTH', css_class='col-md-4 inline-block'),
                              Div('BREADTH', css_class='col-md-4 inline-block'),
                              Div('HEIGHT', css_class='col-md-4 inline-block')
                              ),
                     Fieldset('Other Info',
                              Div('VENDOR_ID', css_class='col-md-4 inline-block'),
                              Div('EXTRA_INFORMATION', css_class='col-md-4 inline-block'),
                              Div('DG_SHIPMENT', css_class='col-md-4 inline-block')
                              ),
                     Fieldset('Additional Info',
                              Div('SELLER_TIN', css_class='col-md-4 inline-block'),
                              Div('INVOICE_NUMBER', css_class='col-md-4 inline-block'),
                              Div('INVOICE_DATE', css_class='col-md-4 inline-block'),
                              Div('ESUGAM_NUMBER', css_class='col-md-4 inline-block'),
                              Div('ITEM_CATEGORY', css_class='col-md-4 inline-block'),
                              Div('ITEM_VALUE', css_class='col-md-4 inline-block'),
                              Div('PACKING_TYPE', css_class='col-md-4 inline-block'),
                              Div('PICKUP_TYPE', css_class='col-md-4 inline-block'),
                              Div('RETURN_TYPE', css_class='col-md-4 inline-block'),
                              Div('PICKUP_LOCATION_CODE', css_class='col-md-4 inline-block'),
                              Div('SELLER_GSTIN', css_class='col-md-4 inline-block'),
                              Div('GST_HSN', css_class='col-md-4 inline-block'),
                              Div('GST_ERN', css_class='col-md-4 inline-block'),
                              Div('GST_TAX_NAME', css_class='col-md-4 inline-block'),
                              Div('GST_TAX_BASE', css_class='col-md-4 inline-block'),
                              Div('GST_TAX_RATE_CGSTN', css_class='col-md-4 inline-block'),
                              Div('GST_TAX_RATE_SGSTN', css_class='col-md-4 inline-block'),
                              Div('GST_TAX_RATE_IGSTN', css_class='col-md-4 inline-block'),
                              Div('GST_TAX_TOTAL', css_class='col-md-4 inline-block'),
                              Div('GST_TAX_CGSTN', css_class='col-md-4 inline-block'),
                              Div('GST_TAX_SGSTN', css_class='col-md-4 inline-block'),
                              Div('GST_TAX_IGSTN', css_class='col-md-4 inline-block'),
                              Div('DISCOUNT', css_class='col-md-4 inline-block')
                              ),
                     css_class='small'
                     )
        )

    def clean(self):
        cleaned_data = super(ReverseShipmentValidateForm, self).clean()

        PRODUCT = cleaned_data.get('PRODUCT')
        REVPICKUP_MOBILE = cleaned_data.get('REVPICKUP_MOBILE')
        REVPICKUP_TELEPHONE = cleaned_data.get('REVPICKUP_TELEPHONE')
        DROP_MOBILE = cleaned_data.get('DROP_MOBILE')
        DROP_PHONE = cleaned_data.get('DROP_PHONE')
        COLLECTABLE_VALUE = cleaned_data.get('COLLECTABLE_VALUE')
        if int(float(COLLECTABLE_VALUE)) > 0:
            if PRODUCT == TrackingOrWayBillNumber.REVERSE:
                self.add_error('COLLECTABLE_VALUE', 'Collectable value must zero, if Reverse')

        if REVPICKUP_MOBILE != "" and len(REVPICKUP_MOBILE) != 10:
            self.add_error('REVPICKUP_MOBILE', 'Enter valid RevPickup Mobile Number')

        if REVPICKUP_TELEPHONE != "" and len(REVPICKUP_TELEPHONE) != 10:
            self.add_error('REVPICKUP_TELEPHONE', 'Enter valid RevPickup telephone Number')

        if DROP_MOBILE != "" and len(DROP_MOBILE) != 10:
            self.add_error('DROP_MOBILE', 'Enter valid Drop Mobile Number')

        if DROP_PHONE != "" and len(DROP_PHONE) != 10:
            self.add_error('DROP_PHONE', 'Enter valid Drop Mobile Number')

        return self.cleaned_data



class OrderEditDetailForm(forms.ModelForm):

    class Meta:
        model = OrderEditDetail
        fields = (
            'comments',
            )

    def __init__(self, *args, **kwargs):
        super(OrderEditDetailForm, self).__init__(*args, **kwargs)

        comments = False
        initial = kwargs.get('initial', {})


        if initial:
            comments = initial.get('comments', False)

        else:
            comments = self.data.get('comments', False)

        self.helper = FormHelper()
        if self.initial and 'comments' in self.initial:
            self.fields['comments'].required = self.initial.get('comments')

        self.fields['comments'].required = True
        self.helper.layout = Layout(
             Div(
                Div('comments', css_class='col-md-5'),
            )
            )


def validate_address(postcode,transaction_id):
    orders = Order.objects.filter(transaction_id=transaction_id)
    zipcode = []
    vendors = []
    for order in orders:
        if not order.vendor.all_postcode:
            vendors.append(order.vendor.id)
        else:
            zipcode.append(True)

    # print(vendors,'-------')
    if vendors:
        postcodes_split = str(postcode).split(" ")
        outcode = postcodes_split[0]
        for vendor in vendors:
            postcode_qs = VendorZipCode.objects.filter(vendor__id=vendor,outward_code__iexact=outcode)
            if postcode_qs:
                zipcode.append(True)
            else:
                zipcode.append(False)


    # print(zipcode,'zipcode------')
    return zipcode


class PaypalAddressForm(forms.Form):
    """docstring for PaypalAddressForm"""
    shipping_name = forms.CharField(max_length=50,required=True)
    shipping_address_1 = forms.CharField(max_length=250,required=True)
    shipping_address_2 = forms.CharField(max_length=250,required=False)
    shipping_city_name = forms.CharField(max_length=50,required=False)
    shipping_state_name = forms.CharField(max_length=50,required=False)
    shipping_county = forms.CharField(max_length=50,required=False)
    shipping_country = forms.CharField(max_length=50,required=False)
    shipping_zip = forms.CharField(max_length=10,required=True)
    shipping_phone_no = forms.CharField(max_length=10,required=True)
    shipping_address_id = forms.CharField(max_length=10,required=False)


    def __init__(self, *args, **kwargs):
        self.orders = kwargs.pop('order')
        super(PaypalAddressForm, self).__init__(*args, **kwargs)
        self.fields['shipping_address_id'].widget = forms.HiddenInput()
        self.fields['shipping_name'].label='Full Name'
        self.fields['shipping_address_1'].label='Address Line 1'
        self.fields['shipping_address_2'].label='Address Line 2'
        self.fields['shipping_city_name'].label='Town/City'
        self.fields['shipping_county'].label='County'
        self.fields['shipping_country'].label='Country'
        self.fields['shipping_zip'].label='Postcode'
        self.fields['shipping_phone_no'].label='Phone Number'
        self.fields['shipping_address_1'].widget.attrs['placeholder'] ='Address Line 1'
        self.fields['shipping_phone_no'].widget.attrs['placeholder'] ='Enter Number'

        # self.fields['delivery_option'] = forms.ChoiceField(choices=get_delivery_options(),
        #                                                    widget=forms.RadioSelect())
        # # select standard shipping
        # self.fields['delivery_option'].initial = -1

        # self.fields['shipping_charges'].widget.attrs['readonly'] = True

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Div(
                Div('shipping_name', css_class="col-md-6"),
                Div('shipping_phone_no', css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div('shipping_zip', css_class="col-md-6"),
                Div('shipping_address_1', css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div('shipping_address_2', css_class="col-md-6"),
                Div('shipping_city_name', css_class="col-md-6"),
                css_class='row'
            ), 
           
            Div(
                Div('shipping_county', css_class="col-md-6"),
                Div('shipping_country', css_class="col-md-6"),
                css_class='row'
            ),
        ) 
 
      
    def clean_shipping_phone_no(self):
        if settings.ECOMM_COUNTRY == "UK":
            phone = self.cleaned_data['shipping_phone_no']
            country_code = '+44'
            country_name = 'GB'

            if not phone.startswith(country_code):
                phone_with_country_code = country_code + phone
            else:
                phone=phone
            try:
                # if settings.ECOMM_COUNTRY == "UK":
                z = phonenumbers.parse(phone, country_name)  # phone number must include country code (e.g India '+91')
                # print(z,'zzzzzz')
                # print(z.national_number,'djdjdj')
                # print(phonenumbers.format_number(z, phonenumbers.PhoneNumberFormat.NATIONAL))
                if phonenumbers.is_possible_number(z) and phonenumbers.is_valid_number(z):
                    return self.cleaned_data['shipping_phone_no']
                else:
                    # self.add_error('phone', 'This number is not valid!')
                    raise forms.ValidationError('This number is not valid')
            except NumberParseException as e:
                raise forms.ValidationError('This number is not valid')
                # self.add_error('phone', 'This number is not valid!')
                
        else:
            return self.cleaned_data['shipping_phone_no']


    def clean_shipping_zip(self):
        import requests
        orders = self.orders
        transaction_id = None
        for order in orders:
            transaction_id = order.transaction_id
            # vendors.append(order.vendor.id)

        shipping_data = self.cleaned_data['shipping_zip']
        # shipping_data = "SW1W ONY"
        if ECOMM_COUNTRY == 'UK':
            if not shipping_data:
                self.add_error('shipping_data','This field is required')
            r = requests.get('https://api.postcodes.io/postcodes/%s/validate' % (shipping_data,))
            # print(r.json())
            is_valid = r.json().get('result')
            if not is_valid:
                raise forms.ValidationError("Invalid Postcode")
            if is_valid:
                zipcode = validate_address(shipping_data,transaction_id)

                # postcodes_split = str(shipping_data).split(" ")
                # outcode = postcodes_split[0]   
                # zipcode = VendorZipCode.objects.filter(vendor__id__in=vendors,outward_code=outcode)
                if False in zipcode:
                    raise forms.ValidationError("The Postcode You Have Entered Is Not Serviceable")

        return shipping_data
   

class PaypalCheckoutEditAddressForm(forms.ModelForm):
    # user_profile = forms.CharField(required=False)
    # country = forms.ChoiceField(choices=[], widget=forms.Select)

    def __init__(self, *args, **kwargs):
        self.orders = kwargs.pop('order')
        super(PaypalCheckoutEditAddressForm, self).__init__(*args, **kwargs)

        # country_qs = Country.objects.all()
        # country_list = [(country.name, country) for country in country_qs]

        # self.fields['country'].choices=country_list

        # if self.initial and 'user' in self.initial:
        #     self.fields['user_profile'].initial = self.initial.get('user')
        # # self.fields['address_type'].initial = 'shipping_information'
        # self.fields['user_profile'].widget = forms.HiddenInput()
        self.fields['city'].required = True
        self.fields['name'].required = True
        self.fields['phone_no'].required = True
        self.fields['pincode'].required = True
        self.fields['address_1'].required = True
        self.fields['address_2'].required = False
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.fields['country'].required = True
        self.fields['county'].required = False
        self.fields['city_name'].required = True
        self.fields['city'].required = False
        self.fields['city_name'].label = "Town/City"
        self.fields['pincode'].label = "Postcode"

         
        self.helper.layout = Layout(
            HTML('<h2 class="d-spacing-none">Delivery Address</h2>'),
            Div(
                Div(
                    Div(Field('name', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                    Div(Field('phone_no', css_class='d-input-text',maxlength='10',), css_class='d-row d-spacing-large'),
                    Div(Field('pincode', css_class='d-input-text', maxlength='8',
                              placeholder='Enter Postcode'), css_class='d-row d-spacing-large'),
                    Div(Field('address_1', css_class='d-input-text',
                              placeholder='Flat / House No. / Floor / Building'), css_class='d-row d-spacing-large'),
                    Div(Field('address_2', css_class='d-input-text', placeholder='Colony / Street / Locality'),
                        css_class='d-row d-spacing-large'),
                    Div(Field('city_name', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                    Div(Field('county', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                    Div(Field('country', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                    css_class='d-input-text-group d-spacing-medium d-spacing-top-medium'
                ),
                    Div(Field('user_profile')),
                css_class='small d-row'
            )
        )
       
    class Meta:
        model = UserAddress
        fields = (
            # 'user_name',
            'country',
            'name',
            'phone_no',
            'address_1',
            'address_2',
            'city',
            'pincode',
            'county',
            'city_name'

                )

    def clean_phone_no(self):
        if settings.ECOMM_COUNTRY == "UK":
            phone = self.cleaned_data['phone_no']
            country_code = '+44'
            country_name = 'GB'

            if not phone.startswith(country_code):
                phone_with_country_code = country_code + phone
            else:
                phone=phone
            try:
                z = phonenumbers.parse(phone, country_name)  # phone number must include country code (e.g India '+91')
                if phonenumbers.is_possible_number(z) and phonenumbers.is_valid_number(z):
                    return self.cleaned_data['phone_no']
                else:
                    # self.add_error('phone', 'This number is not valid!')
                    raise forms.ValidationError('This number is not valid')
            except NumberParseException as e:
                raise forms.ValidationError('This number is not valid')
                # self.add_error('phone', 'This number is not valid!')
                
        else:
            return self.cleaned_data['phone_no']


    def clean_pincode(self):
        import requests
        orders = self.orders
        vendors = []
        # for order in orders:
        #     vendors.append(order.vendor.id)

        shipping_data = self.cleaned_data['pincode']
        # shipping_data = "SW1W ONY"
        if ECOMM_COUNTRY == 'UK':
            if not shipping_data:
                self.add_error('shipping_data','This field is required')
            r = requests.get('https://api.postcodes.io/postcodes/%s/validate' % (shipping_data,))
            # print(r.json())
            is_valid = r.json().get('result')
            if not is_valid:
                raise forms.ValidationError("Invalid Postcode")
            # if is_valid:
            #     postcodes_split = str(shipping_data).split(" ")
            #     outcode = postcodes_split[0]   
            #     zipcode = VendorZipCode.objects.filter(vendor__id__in=vendors,outward_code=outcode)
            #     if not zipcode:
            #         raise forms.ValidationError("The Postcode You Have Entered Is Not Serviceable")

        return shipping_data