import datetime
import decimal
import hashlib
import json as simplejson
import logging
import uuid
import json
import attr
# import cart.cart2 as cart
from accounts import profile
from accounts.models import (CustomerCategoryRewardPoint, UserAddress,
                             UserProfile)
from cart import cart2
# from cart import cart2 as cart
from cart.cart2 import get_cart_items_by_cartid
from cart.models import CartItem
from catalog.models import (City, EntryTax, OrderThankYouBanner,
                            ProductStockRecord, ProductStockSummary,
                            StateProvince, Vendor,VendorZipCode)
from catalog.templatetags import catalog_filters
from catalog.views import (get_models_by_page_type, get_product_reward_points,
                           get_related_chunk_types, make_pagechunks)
from checkout import Checksum
from company.models import CompanyProfile
from coupon.forms import CouponForm
from coupon.models import Coupon
from customercredit.models import CreditReconciliationSummary, CustomerCredit
from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.forms.models import model_to_dict
from django.http import (HttpResponse, HttpResponseBadRequest,
                         HttpResponseRedirect)
# Create your views here.
from django.shortcuts import render
from django.template import RequestContext, loader
from django.template.defaultfilters import striptags
from django.urls import reverse
from django.utils.http import urlencode
from django.utils.translation import get_language
from django.views.decorators.csrf import csrf_exempt
# from django.contrib.formtools.wizard.views import SessionWizardView
from formtools.wizard.views import SessionWizardView
# from myecommshop.settings import (HASH_SEQUENCE, PAYMENT_GATEWAY_PROD_URL,
#                                   PAYMENT_GATEWAY_RETURN_CANCEL_URL,
#                                   PAYMENT_GATEWAY_RETURN_FAILURE_URL,
#                                   PAYMENT_GATEWAY_RETURN_SUCCESS_URL,
#                                   PAYMENT_GATEWAY_TEST_URL,RETURN_HASH_SEQUENCE,
#                                   USE_TEST_PAYMENT_GATEWAY,ECOMM_COUNTRY)
from myecommshop.settings import (ECOMM_COUNTRY)
from myutils.msg91 import SendMessage, send_sms_response_for_orders

from . import checkout2
from .forms import (CheckoutAddressForm, CheckoutConfirmationForm,
                    CheckoutCouponForm, CheckoutForm, CheckoutPaymentForm,
                    CheckoutShippingChargesForm)
from .forms import get_payment_methods,PaypalAddressForm,PaypalCheckoutEditAddressForm

from .models import (Cash_On_Delivery_Charges, NoStockError, Order, OrderItem,
                     PaytmPaymentHistory, PayuMoneyPaymentHistory,
                     ProductStockIssue, UserRewardPoint,VendorPayOpt,OrderPayment,PaymentGateway,PaymentGatewayParam, ServPoint)
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from myutils.shipstation import ShipStation, ShipStationWeight, ShipStationOrder,ShipStationItem, ShipStationAddress

import myutils.postcodes  as postcodes
api  = postcodes.Api(debug_http=True)
from django.contrib.auth.models import User
import urllib
from django.contrib.auth import login
from myutils.decimal_utils import round_decimal
from myutils.geo_code import get_address_lat_lng, ShipAddr
# from checkout.checkout2 import update_reward_points
logger = logging.getLogger(__name__)


FORMS = [("address", CheckoutAddressForm),
         ("shipping_charges", CheckoutShippingChargesForm),
         ("paytype", CheckoutPaymentForm),
         ("confirmation", CheckoutConfirmationForm)]

TEMPLATES = {"address": "checkout/billingaddress.html",
             "shipping_charges": "checkout/shipping.html",
             "paytype": "checkout/paymentmethod.html",
             "confirmation": "checkout/confirmation.html"}

payment_gateway_error_dict = {
    'e314': ('e314', 'Address_failure', 'Address_failure'),
    'e304': ('e304', 'Address_invalid', 'Address_invalid'),
    'e702': ('e702', 'Amount_difference', 'Amount_difference'),
    'e303': ('e303', 'Authentication_error', 'Authentication_error'),
    'e335': ('e335', 'Authentication_incomplete', 'Authentication_incomplete'),
    'e334': ('e334', 'Authentication_service_unavailable', 'Authentication_service_unavailable'),
    'e505': ('e505', 'Awaiting_processing', 'Awaiting_processing'),
    'e312': ('e312', 'Bank_denied', 'Bank_denied'),
    'e208': ('e208', 'Bank_server_error', 'Bank_server_error'),
    'e216': ('e216', 'Batch_error', 'Batch_error'),
    'e201': ('e201', 'Brand_invalid', 'Brand_invalid'),
    'e324': ('e324', 'Card_fraud_suspected', 'Card_fraud_suspected'),
    'e218': ('e218', 'Card_issuer_timed_out', 'Card_issuer_timed_out'),
    'e900': ('e900', 'Card_not_enrolled', 'Card_not_enrolled'),
    'e305': ('e305', 'Card_number_invalid', 'Card_number_invalid'),
    'e213': ('e213', 'Checksum_failure', 'Checksum_failure'),
    'e210': ('e210', 'Communication_error', 'Communication_error'),
    'e214': ('e214', 'Curl_call_failure', 'Curl_call_failure'),
    'e203': ('e203', 'Curl_error_card_verification', 'Curl_error_card_verification'),
    'e205': ('e205', 'Curl_error_enrolled', 'Curl_error_enrolled'),
    'e204': ('e204', 'Curl_error_not_enrolled', 'Curl_error_not_enrolled'),
    'e206': ('e206', 'Cutoff_error', 'Cutoff_error'),
    'e315': ('e315', 'Cvc_address_failure', 'Cvc_address_failure'),
    'e313': ('e313', 'Cvc_failure', 'Cvc_failure'),
    'e504': ('e504', 'Duplicate_transaction', 'Duplicate_transaction'),
    'e311': ('e311', 'Expired_card', 'Expired_card'),
    'e336': ('e336', 'Expiry_date_low_funds', 'Expiry_date_low_funds'),
    'e219': ('e219', 'Incomplete_bank_response', 'Incomplete_bank_response'),
    'e712': ('e712', 'Incomplete_data', 'Incomplete_data'),
    'e706': ('e706', 'Insufficient_funds', 'Insufficient_funds'),
    'e719': ('e719', 'Insufficient_funds_authentication_failure', 'Insufficient_funds_authentication_failure'),
    'e713': ('e713', 'Insufficient_funds_expiry_invalid', 'Insufficient_funds_expiry_invalid'),
    'e718': ('e718', 'Insufficient_funds_invalid_cvv', 'Insufficient_funds_invalid_cvv'),
    'e903': ('e903', 'International_card_not_allowed', 'International_card_not_allowed'),
    'e717': ('e717', 'Invalid_account_number', 'Invalid_account_number'),
    'e715': ('e715', 'Invalid_amount', 'Invalid_amount'),
    'e709': ('e709', 'Invalid_card_name', 'Invalid_card_name'),
    'e902': ('e902', 'Invalid_card_type', 'Invalid_card_type'),
    'e333': ('e333', 'Invalid_contact', 'Invalid_contact'),
    'e331': ('e331', 'Invalid_email_id', 'Invalid_email_id'),
    'e323': ('e323', 'Invalid_expiry_date', 'Invalid_expiry_date'),
    'e332': ('e332', 'Invalid_fax', 'Invalid_fax'),
    'e327': ('e327', 'Invalid_login', 'Invalid_login'),
    'e707': ('e707', 'Invalid_pan', 'Invalid_pan'),
    'e710': ('e710', 'Invalid_pin', 'Invalid_pin'),
    'e207': ('e207', 'Invalid_transaction_type', 'Invalid_transaction_type'),
    'e711': ('e711', 'Invalid_user_defined_data', 'Invalid_user_defined_data'),
    'e714': ('e714', 'Invalid_zip', 'Invalid_zip'),
    'e329': ('e329', 'Issuer_declined_low_funds', 'Issuer_declined_low_funds'),
    'e310': ('e310', 'Lost_card', 'Lost_card'),
    'e200': ('e200', 'Merchant_invalid_pg', 'Merchant_invalid_pg'),
    'e211': ('e211', 'Network_error', 'Network_error'),
    'e209': ('e209', 'No_bank_response', 'No_bank_response'),
    'e000': ('e000', 'No_error', 'No_error'),
    'e337': ('e337', 'Not_captured', 'Not_captured'),
    'e328': ('e328', 'Parameters_mismatch', 'Parameters_mismatch'),
    'e326': ('e326', 'Password_error', 'Password_error'),
    'e330': ('e330', 'Payment_gateway_validation_failure', 'Payment_gateway_validation_failure'),
    'e600': ('e600', 'PayUMoney_api_error', 'PayUMoney_api_error'),
    'e716': ('e716', 'Permitted_bank_settings_error', 'Permitted_bank_settings_error'),
    'e708': ('e708', 'Pin_retries_exceeded', 'Pin_retries_exceeded'),
    'e800': ('e800', 'Prefered_gateway_not_set', 'Prefered_gateway_not_set'),
    'e704': ('e704', 'Receipt_number_error', 'Receipt_number_error'),
    'e215': ('e215', 'Reserved_usage_error', 'Reserved_usage_error'),
    'e325': ('e325', 'Restricted_card', 'Restricted_card'),
    'e901': ('e901', 'Retry_limit_exceeded', 'Retry_limit_exceeded'),
    'e307': ('e307', 'Risk_denied_pg', 'Risk_denied_pg'),
    'e317': ('e317', 'Secure_3d_authentication_error', 'Secure_3d_authentication_error'),
    'e302': ('e302', 'Secure_3d_cancelled', 'Secure_3d_cancelled'),
    'e322': ('e322', 'Secure_3d_card_type', 'Secure_3d_card_type'),
    'e319': ('e319', 'Secure_3d_format_error', 'Secure_3d_format_error'),
    'e301': ('e301', 'Secure_3d_incorrect', 'Secure_3d_incorrect'),
    'e316': ('e316', 'Secure_3d_not_enrolled', 'Secure_3d_not_enrolled'),
    'e318': ('e318', 'Secure_3d_not_supported', 'Secure_3d_not_supported'),
    'e300': ('e300', 'Secure_3d_password_error', 'Secure_3d_password_error'),
    'e321': ('e321', 'Secure_3d_server_error', 'Secure_3d_server_error'),
    'e320': ('e320', 'Secure_3d_signature_error', 'Secure_3d_signature_error'),
    'e700': ('e700', 'Secure_hash_failure', 'Secure_hash_failure'),
    'e701': ('e701', 'Secure_hash_skipped', 'Secure_hash_skipped'),
    'e212': ('e212', 'Server_communication_error', 'Server_communication_error'),
    'e309': ('e309', 'System_error_pg', 'System_error_pg'),
    'e217': ('e217', 'Tranportal_id_error', 'Tranportal_id_error'),
    'e502': ('e502', 'Transaction_aborted', 'Transaction_aborted'),
    'e503': ('e503', 'Transaction_cancelled', 'Transaction_cancelled'),
    'e308': ('e308', 'Transaction_failed', 'Transaction_failed'),
    'e202': ('e202', 'Transaction_invalid', 'Transaction_invalid'),
    'e306': ('e306', 'Transaction_invalid_pg', 'Transaction_invalid_pg'),
    'e703': ('e703', 'Transaction_number_error', 'Transaction_number_error'),
    'e501': ('e501', 'Unknown_error', 'Unknown_error'),
    'e500': ('e500', 'Unknown_error_pg', 'Unknown_error_pg'),
    'e705': ('e705', 'User_profile_settings_error', 'User_profile_settings_error'),

}



def get_payment_option(request,vendor_id=None):
    vendorpayopt = None
    pay_method = None
    if vendor_id:
        vendorpayopt = VendorPayOpt.objects.filter(vendor__id=vendor_id)
        if not vendorpayopt:
            vendorpayopt = VendorPayOpt.objects.filter(is_platform=True)
    else:
        vendorpayopt = VendorPayOpt.objects.filter(is_platform=True)
    if not vendorpayopt:
        raise Exception("Payment Options not setup !")
    # print(vendorpayopt,'vendorpayopt')

    if settings.ECOMM_COUNTRY == "UK":
        for pay in vendorpayopt:
            if pay.pay_opt == OrderPayment.PAYPAL:
                pay_method = OrderPayment.PAYPAL
        if not pay_method:
            raise Exception("Payment Options PAYPAL not setup !")

        return pay_method
    else:
        return vendorpayopt

def get_payment_gateway_credential(request,payment_method,vendor_id=None):
    payment_gateway_credential = {}
    # if USE_TEST_PAYMENT_GATEWAY:
    #     if vendor_id:
    #         pg = PaymentGateway.objects.filter(vendor__id=vendor_id,environment='test',payment_method=payment_method,is_active=True).first()
    #         if not pg:
    #             pg = PaymentGateway.objects.filter(is_platform=True,environment='test',payment_method=payment_method,is_active=True).first()
    #     else:
    #         pg = PaymentGateway.objects.filter(is_platform=True,environment='test',payment_method=payment_method,is_active=True).first()
    # else:
    if vendor_id:
        pg = PaymentGateway.objects.filter(vendor__id=vendor_id,payment_method=payment_method,is_active=True).first()
        if not pg:
            pg = PaymentGateway.objects.filter(is_platform=True,payment_method=payment_method,is_active=True).first()
    else:
        pg = PaymentGateway.objects.filter(is_platform=True,payment_method=payment_method,is_active=True).first()

    pg_param = PaymentGatewayParam.objects.filter(payment_gateway=pg)
    for param in pg_param:
        key = param.key
        if key:
            param_key = key.replace(" ", "_")
            payment_gateway_credential.update({param_key.lower():param.value,'env':param.payment_gateway.environment,'is_platform':param.payment_gateway.is_platform})

    # print(payment_gateway_credential,'payment_gateway_credential')
    return payment_gateway_credential

def show_checkout(request, template_name='checkout/checkout.html'):
    # company_profile = CompanyProfile.objects.first()
    ecomm_country=ECOMM_COUNTRY
    if cart2.is_empty(request):
        cart_url = reverse('show_cart')
        return HttpResponseRedirect(cart_url)

    if request.method == 'POST':
        postdata = request.POST.copy()
        form = CheckoutForm(postdata)
        if form.is_valid():
            response = checkout2.process(request)
            order_number = response.get('order_number', 0)
            error_message = response.get('message', '')
            if order_number:
                request.session['order_number'] = order_number
                receipt_url = reverse('checkout_receipt')
                return HttpResponseRedirect(receipt_url)
        else:
            error_message = 'Correct the errors below'
    else:
        if request.user.is_authenticated:
            user_profile = profile.retrieve(request)
            form = CheckoutForm(instance=user_profile)
        else:
            form = CheckoutForm()

    page_title = 'Checkout'
    return render(request, template_name, locals())


@attr.s
class PPageChunk(object):
    """docstring for PageChunk"""
    title = attr.ib()
    chunk_type = attr.ib()
    time_interval_in_secs = attr.ib()
    show_in_app_only = attr.ib()
    vendor_id = attr.ib()
    vendor__slug = attr.ib()
    vendor__title = attr.ib()
    category_id = attr.ib()
    category__slug = attr.ib()
    category__name = attr.ib()
    brand_id = attr.ib()
    brand__slug = attr.ib()
    brand__title = attr.ib()
    limit_to = attr.ib()
    id = attr.ib()
    items = attr.ib(default=attr.Factory(list))


@attr.s
class PPageChunkItem(object):
    """docstring for PageChunkItem"""
    banner_type = attr.ib()
    image = attr.ib()
    vendor_product = attr.ib()
    category = attr.ib()
    brand = attr.ib()
    vendor_product_id = attr.ib()
    category_id = attr.ib()
    brand_id = attr.ib()
    page_chunk_id = attr.ib()
    id = attr.ib()


def make_order_thank_you():
    # company_profile = CompanyProfile.objects.first()
    model_name, rel_model_name = get_models_by_page_type(
        'order-thank-you-banner')
    page_chunk_types = get_related_chunk_types('order-thank-you-banner')
    page_chunk_dict = make_pagechunks(page_chunk_types, {})

    @attr.s
    class POrderThankYouBanner(object):
        """docstring for PShopByBrand"""
        height = attr.ib()
        mobile_view_height = attr.ib()
        page_chunk = attr.ib()

    page_chunk = None
    banner_height = None
    mobile_view_banner_height = None
    todays_date = datetime.datetime.today()
    try:
        cs = model_name.objects.get(
            page_chunk__start__lte=todays_date, page_chunk__end__gte=todays_date)
        if cs:
            banner_height = cs.height
            mobile_view_banner_height = cs.mobile_view_height
            for page_chunk in page_chunk_dict.values():
                page_chunk = page_chunk
                break
    except model_name.DoesNotExist:
        pass

    order_thank_you = POrderThankYouBanner(
        height=banner_height,
        mobile_view_height=mobile_view_banner_height,
        page_chunk=page_chunk,
    )
    return order_thank_you


def receipt(request, template_name='checkout/receipt.html'):
    # order_id = request.GET.get('orderId')
    order_thank_you_obj = make_order_thank_you()
    results = request.session.get('order_number', '')
    order_items_total = decimal.Decimal(0.00)
    # order_items = None
    if results:
        data = []
        total_reward_points = 0
        for result in results:
            if 'order_number' in result:
                order_number = result['order_number']

                order = Order.objects.select_related().filter(
                    id=order_number)[0]
                order_items = OrderItem.objects.select_related().filter(
                    order=order)
                

                # update_reward_points(request, order_items)
                data.append({'order': order, 'order_items': order_items})
                total_reward_points+= get_pending_reward_points(request, order_items)

        
        del request.session['order_number']
    else:
        cart_url = reverse('show_cart')
        return HttpResponseRedirect(cart_url)

    for oi in order_items:
        order_items_total += oi.item_total
    context = {
        'results': results,
        'data': data,
        'order_number': order_number,
        'order': order,
        'order_items': order_items,
        'rewarded': total_reward_points,
        'order_thank_you': order_thank_you_obj,
        'order_items_total':order_items_total
    }
    return render(request, template_name, context)


class CheckoutWizard(SessionWizardView):

    def get_form_initial(self, step):
        initial = self.initial_dict.get(step, {})

        shipping_state = None
        if step == "shipping_charges":
            shipping_state = self.get_cleaned_data_for_step('address')[
                'shipping_state']
            # print self.get_cleaned_data_for_step('address')
            carts = cart2.get_carts_for_checkout(
                self.request, shipping_state=shipping_state.iso_code)
            initial.update({'shipping_state': shipping_state.iso_code,
                            'shipping_charges': carts.total_shipping_charges}, )

        elif step == "paytype":
            shipping_state = self.get_cleaned_data_for_step('address')[
                'shipping_state']
            delivery_option = self.get_cleaned_data_for_step('shipping_charges')[
                'delivery_option']
            carts = cart2.get_carts_for_checkout(self.request, shipping_state=shipping_state.iso_code,
                                                 delivery_option_id=delivery_option)

            initial.update({'shipping_state': shipping_state.iso_code,
                            'delivery_option': delivery_option,
                            'total': carts.total, 'can_avail_credit': carts.can_avail_credit, 'can_redeem_reward_points': carts.can_redeem_reward_points, })

        # elif step == "confirmation":
        #     shipping_state = self.get_cleaned_data_for_step('address')['shipping_state']
        #     delivery_option = self.get_cleaned_data_for_step('shipping_charges')['delivery_option']
        #     # can_avail_credit = self.get_cleaned_data_for_step('paytype')['can_avail_credit']
        #     payment_method = self.get_cleaned_data_for_step('paytype')['payment_method']

        #     avail_credit=False
        #     if "avail_credit" in self.get_cleaned_data_for_step('paytype'):
        #         avail_credit = self.get_cleaned_data_for_step('paytype')['avail_credit']

        #     carts = cart2.get_carts_for_checkout(self.request, shipping_state=shipping_state.iso_code, \
        #         delivery_option_id=delivery_option, payment_method=payment_method, \
        #         avail_credit = avail_credit)

        #     initial.update({'shipping_charges': carts.total_shipping_charges},)

        return initial

    # def get_form_kwargs(self, step=None):
    #     kwargs = {}

    #     if step == 'shipping_charges':
    #         shipping_state = self.get_cleaned_data_for_step('address')['shipping_state']
    #         kwargs.update({'shipping_state': shipping_state,})

    #     return kwargs

    def get_template_names(self):
        return [TEMPLATES[self.steps.current]]

    def get_context_data(self, form, **kwargs):
        context = super(CheckoutWizard, self).get_context_data(
            form=form, **kwargs)

        # company_profile = CompanyProfile.objects.first()
        # context.update( {'company_profile': company_profile})

        # if self.steps.current == 'address':
        #     entry_taxes=EntryTax.objects.all()
        #     entry_tax_dict=dict([ (tax.state_province_id, tax.tax_percent) for tax in entry_taxes])
        #     context.update( {'entry_tax_dict': entry_tax_dict})

        if self.steps.current == 'confirmation':

            # do payment at this point
            # redirect to payment gateway at this point***
            #
            #

            shipping_state = self.get_cleaned_data_for_step('address')[
                'shipping_state']
            delivery_option = self.get_cleaned_data_for_step('shipping_charges')[
                'delivery_option']
            # can_avail_credit = self.get_cleaned_data_for_step('paytype')['can_avail_credit']
            payment_method = self.get_cleaned_data_for_step('paytype')[
                'payment_method']

            avail_credit = False
            if "avail_credit" in self.get_cleaned_data_for_step('paytype'):
                avail_credit = self.get_cleaned_data_for_step('paytype')[
                    'avail_credit']

            redeem_reward_points = False
            if "redeem_reward_points" in self.get_cleaned_data_for_step('paytype'):
                redeem_reward_points = self.get_cleaned_data_for_step('paytype')[
                    'redeem_reward_points']

            carts = cart2.get_carts_for_checkout(self.request, shipping_state=shipping_state.iso_code,
                                                 delivery_option_id=delivery_option, payment_method=payment_method,
                                                 avail_credit=avail_credit, redeem_reward_points=redeem_reward_points)

            address_dict = self.get_cleaned_data_for_step('address')
            shipping_charges_dict = self.get_cleaned_data_for_step(
                'shipping_charges')
            paytype_dict = self.get_cleaned_data_for_step('paytype')

            context.update({'address_dict': address_dict,
                            'shipping_charges_dict': shipping_charges_dict,
                            'paytype_dict': paytype_dict,

                            'carts': carts,
                            }, )

            # carts = cart2.get_carts_for_checkout(self.request)

            # payment_method = self.get_cleaned_data_for_step('paytype')['payment_method']
            # avail_credit = self.get_cleaned_data_for_step('paytype')['avail_credit']

            # addresses = self.get_cleaned_data_for_step('address')
            # payment_dict = self.get_cleaned_data_for_step('paytype')

            # context.update({'addresses' : addresses,
            #                 'paytype' : payment_dict,

            #                 'payment_method': payment_method,
            #                 'avail_credit': avail_credit,

            #                 'carts': carts,
            #                 },)
        return context

    def done(self, form_list, **kwargs):
        # import pdb; pdb.set_trace()

        form_dict = {k: v for form in form_list for k,
                     v in form.cleaned_data.items()}
        # print form_dict
        # return  HttpResponse(form_dict.items())
        # back up state and city and put stateisocode and cityid in its place *
        if "billing_state" in form_dict:
            state_province = form_dict["billing_state"]
            if isinstance(state_province, StateProvince):
                form_dict["billing_state"] = state_province.iso_code
                form_dict["billing_state_back"] = state_province
        if "shipping_state" in form_dict:
            state_province = form_dict["shipping_state"]
            if isinstance(state_province, StateProvince):
                form_dict["shipping_state"] = state_province.iso_code
                form_dict["shipping_state_back"] = state_province

        # if "billing_city" in form_dict:
        #     city = form_dict["billing_city"]
        #     if isinstance(city, City):
        #         form_dict["billing_city"] = city.id
        #         form_dict["billing_city_back"] = city
        # if "shipping_city" in form_dict:
        #     city = form_dict["shipping_city"]
        #     if isinstance(city, City):
        #         form_dict["shipping_city"] = city.id
        #         form_dict["shipping_city_back"] = city
        # ***************************************************************

        # update delivery option to None if standard delivery*****
        opt = None
        if 'delivery_option' in form_dict:
            opt = form_dict.get('delivery_option', None)
            if opt and opt == '-1'and opt == '-2':
                form_dict['delivery_option'] = None
        # ***************************************

        # print form_dict

        checkout_form = CheckoutForm(form_dict)
        if not checkout_form.is_valid():
            return render(self.request, 'checkout/done.html', {
                'form_data': 'some error occured!',
                'form': checkout_form,
                'form_dict': form_dict,
            })
        # do something with form_list
        response = checkout2.process_2(self.request, form_dict)

        # since all orders in  same cart will have same transaction_id***
        transaction_id = None
        for result in response:
            transaction_id = result["transaction_id"]

        if form_dict["payment_method"] == "credit_or_debit_card" or \
                form_dict["payment_method"] == "net_banking":

            # ***********payment gateway  integration************
            # 1 key ; Compulsory Merchant Key provided by PayUMoney
            # 2 txnid   ; Compulsory
            # 3 amount  ; Compulsory Payment amount (Type cast the amount to float)
            # 4 productinfo ; Compulsory Product Description
            # 5 firstname   ; Compulsory (only alphabets a-z are allowed)
            # 6 lastname    ; (only alphabets a-z are allowed)
            # 7 address1    ; (Length of address1 and address2 must not more than 100 characters each
            #                   and the allowed characters are only) A TO Z, a to z, 0 to 9,
            #                   @, - (Minus), _ (Underscore), / (Backslash), (Space), (Dot)
            # 8 address2    ; (allowed characters are same as for address1)
            # 9 city    ; (allowed characters are same as for address1)
            # 10 state  ; (allowed characters are same as for address1)
            # 11 country    ; (allowed characters are same as for address1)
            # 12 zipcode    ; Numeric value only
            # 13 email  ; Compulsory Customer's email Id
            # 14 phone  ; Compulsory mobile number or landline number (numeric value only)
            # 15 udf1   ; user defined field 1
            # 16 udf2   ; user defined field 2
            # 17 udf3   ; user defined field 3
            # 18 udf4   ; user defined field 4
            # 19 udf5   ; user defined field 5
            # 20 surl   ; Compulsory Success URL where PayUMoney will redirect after successful payment.
            # 21 furl   ; Compulsory Failure URL where PayUMoney will redirect after failed payment.
            # 22 hash   ;(Checksum) Compulsory Hash or
            #               Checksum =sha512(key|txnid|amount|productinfo|firstname|email|udf1|udf2|udf3|udf4|udf5||||||salt)
            #               (SALT will be provided by PayUMoney)
            # 23 service_provider   ; Compulsory payu_paisa

            # get settings based on test or prod
            pay_method = OrderPayment.PAYUMONEY
            payment_gateway_credential = get_payment_gateway_credential(request,pay_method)
            environment = payment_gateway_credential.get('env')
            if environment == "test":
            # if USE_TEST_PAYMENT_GATEWAY:
                # salt = TEST_MERCHANT_SALT
                # key = TEST_MERCHANT_KEY
                salt = payment_gateway_credential.get('salt',None)
                key = payment_gateway_credential.get('key',None)   
                # payment_gateway_url = PAYMENT_GATEWAY_TEST_URL
                payment_gateway_url =  payment_gateway_credential.get('payment_gateway_url',None)
            else:
                # salt = PROD_MERCHANT_SALT
                # key = PROD_MERCHANT_KEY
                salt = payment_gateway_credential.get('salt',None)
                key = payment_gateway_credential.get('key',None)
                # payment_gateway_url = PAYMENT_GATEWAY_PROD_URL
                payment_gateway_url =  payment_gateway_credential.get('payment_gateway_url',None)

            # success_url = PAYMENT_GATEWAY_RETURN_SUCCESS_URL
            # failure_url = PAYMENT_GATEWAY_RETURN_FAILURE_URL
            # cancel_url = PAYMENT_GATEWAY_RETURN_CANCEL_URL
            success_url = payment_gateway_credential.get('success_url',None)
            failure_url = payment_gateway_credential.get('failure_url',None)
            cancel_url = payment_gateway_credential.get('cancel_url',None)

            txnid = transaction_id
            amount = form_dict["balance_payable_by_payment_method"]
            # build product info****
            productinfo = "products"

            first_name = form_dict["billing_name"]
            phone = form_dict["phone"]
            email = form_dict["email"]
            gst_no = form_dict["gst_no"]
            address1 = form_dict["billing_address_1"]
            address2 = form_dict["billing_address_2"]
            city = form_dict["billing_city"]
            state = form_dict["billing_state"]
            country = form_dict["billing_country"]
            zipcode = form_dict["billing_zip"]

            # ('delivery_option', u'-1'),
            # ('payment_method', u'credit_or_debit_card'),
            # ('billing_name', u'k'),465
            # ('availed_credit_amount', Decimal('0.00'), ),
            # ('billing_address_same_as_shipping_address', False),
            # ('billing_address_1', u'#8,2nd main,1st cross'),
            # ('total', Decimal('388.00'), ),
            # ('billing_country', u'India'),
            # ('can_avail_credit', False),
            # ('total_cash_on_delivery_charges', Decimal('0.00'), ),
            # ('email', u'hemanthkumarc@gmail.com'),
            # ('shipping_name', u'k'),
            # ('shipping_charges', Decimal('0.00'), ),
            # ('shipping_city', ),
            # ('delivery_instructions', u''),
            # ('phone', u'1234567890'),
            # ('billing_address_2', u'balajinagar, s.g.palya,'),
            # ('shipping_state', u'KA'),
            # ('shipping_address_1', u'#8,2nd main,1st cross'),
            # ('shipping_address_2', u'balajinagar, s.g.palya,'),
            # ('billing_city', ),
            # ('shipping_zip', u'560029'),
            # ('balance_payable_by_payment_method', Decimal('388.00'), ),
            # ('billing_zip', u'560029'),
            # ('avail_credit', False),
            # ('shipping_country', u'India'),
            # ('billing_state', ),

            # prepare post params *************
            post_dict = {}

            post_dict["txnid"] = txnid

            post_dict["key"] = key
            post_dict["udf1"] = ""
            post_dict["udf2"] = ""
            post_dict["udf3"] = ""
            post_dict["udf4"] = ""
            post_dict["udf5"] = ""
            post_dict["udf6"] = ""
            post_dict["udf7"] = ""
            post_dict["udf8"] = ""
            post_dict["udf9"] = ""
            post_dict["udf10"] = ""
            post_dict["amount"] = amount

            post_dict["productinfo"] = productinfo
            post_dict["phone"] = phone
            post_dict["firstname"] = first_name

            post_dict["email"] = email

            post_dict["address1"] = address1
            post_dict["address2"] = address2
            post_dict["city"] = city
            post_dict["country"] = country
            post_dict["state"] = state
            post_dict["zipcode"] = zipcode

            post_dict["surl"] = success_url
            post_dict["furl"] = failure_url
            post_dict["service_provider"] = "payu_paisa"

            # hashing *********************
            hash_dict = dict(post_dict)
            hash_dict["key"] = key
            hash_dict["salt"] = salt

            # string_to_hash = HASH_SEQUENCE % hash_dict
            hash_sequence = payment_gateway_credential.get('hash_sequence')
            string_to_hash = hash_sequence % hash_dict
            string_to_hash = string_to_hash.encode('utf-8')
            # print HASH_SEQUENCE
            # print hash_dict
            # print string_to_hash

            hash_object = hashlib.sha512(string_to_hash)
            hex_dig = hash_object.hexdigest()
            # print(hex_dig)

            # add hash to post params ***********
            post_dict["hash"] = hex_dig

            # print post_dict

            template = loader.get_template('checkout/payment_gateway.html')
            context = self.request, {'post_dict': post_dict.items(
            ), 'payment_gateway_url': payment_gateway_url}
            response = template.render(context, self.request)
            # print response
            return HttpResponse(response)

            # return render(request, 'checkout/payment_gateway.html', { 'post_dict': post_dict.items(), 'payment_gateway_url': PAYMENT_GATEWAY_TEST_URL })
            # **********************************************************************

        else:
            # if payment_method == "cod":*****

            # order_number = response.get('order_number', 0)
            # error_message = response.get('message', '')
            if len(response) > 0:
                orders = []
                for result in response:
                    orders.append(result['order'])

                if 'order_number' not in self.request.session:
                    checkout2.send_order_notification(self.request, response)
                    # checkout2.OrderNotifyThread(self.request, response).start()
                    send_sms_response_for_orders(
                        self.request, "success", orders)

                modified_response = []
                for result in response:
                    modified_response.append(
                        {'order_number': result['order_number'], })

                self.request.session['order_number'] = modified_response
                receipt_url = reverse('checkout_receipt')
                return HttpResponseRedirect(receipt_url)
            else:
                # error
                return render(self.request, 'checkout/done.html', {
                    'form_data': 'some error occured!',
                })

        # return render(request, 'checkout/done.html', {
        #         'form_data': [form.cleaned_data for form in form_list],
        #         'form_data_2': {k: v for form in form_list for k, v in form.cleaned_data.items()},
        #     })


@csrf_exempt
def payment_gateway_complete(request, template_name='checkout/payment_gateway_complete.html'):
    # name_on_card : payu
    # addedon : 2016-04-25 16:05:55
    # address1 :
    # address2 :
    # amount : 100.0
    # amount_split : {"PAYU":"100.0"}
    # bank_ref_num : 2730133051661161
    # bankcode : CC
    # card_merchant_param : 1
    # cardhash : This field is no longer supported in postback params.
    # cardnum : 512345XXXXXX2346
    # cardToken : 2f10dd6d28894713d5059932f5ce6d401b9ab7bb
    # city :
    # country :
    # discount : 0.00
    # email : hemanthkumarc@gmail.com
    # encryptedPaymentId : 23B7714CB5EF9E4D5CFC068165237122
    # error : E000
    # error_Message : No Error
    # field1 : 61168501122
    # field2 : 999999
    # field3 : 2730133051661161
    # field4 : -1
    # field5 :
    # field6 :
    # field7 :
    # field8 :
    # field9 : SUCCESS
    # firstname : asfd
    # hash : 2d05628bd983e6b4383f3e865376444b8c382680798e1814f761c1108144714f2b28b51e2296cf91662b1c575d5543dbcd82db3d41f3f7384131aa6db7bbd0c0
    # key : O2KhdusG
    # lastname :
    # mihpayid : 403993715514376821
    # mode : CC
    # net_amount_debit : 100
    # payuMoneyId : 1110604601
    # PG_TYPE : HDFCPG
    # phone : 1234567890
    # productinfo : zxcv
    # state :
    # status : success
    # txnid : asdf123
    # udf1 :
    # udf10 :
    # udf2 :
    # udf3 :
    # udf4 :
    # udf5 :
    # udf6 :
    # udf7 :
    # udf8 :
    # udf9 :
    # unmappedstatus : captured
    # zipcode :
    #
    # ******************************************************

    # hashing the response and comparing with hash sent from payment gateway**
    # print request.POST
    hash_dict = {}

    keys = "key|txnid|amount|productinfo|firstname|email|udf1|udf2|udf3|udf4|udf5|udf6|udf7|udf8|udf9|udf10|status".split(
        '|')

    # print keys

    for key in keys:
        if key in request.POST:
            hash_dict[key] = request.POST[key]
        else:
            pass
            # print key,  " not in response"

    salt = None
    pay_method = OrderPayment.PAYUMONEY
    payment_gateway_credential = get_payment_gateway_credential(request,pay_method)
    environment = payment_gateway_credential.get('env')
    if environment == "test":
    # if USE_TEST_PAYMENT_GATEWAY:
    #     salt = TEST_MERCHANT_SALT
        salt = payment_gateway_credential.get('salt',None)
    else:
    #     salt = PROD_MERCHANT_SALT
        salt = payment_gateway_credential.get('salt',None)

    hash_dict["salt"] = salt
    return_hash_sequence = payment_gateway_credential.get('return_hash_sequence')
    string_to_hash = return_hash_sequence % hash_dict
    # string_to_hash = RETURN_HASH_SEQUENCE % hash_dict
    string_to_hash = string_to_hash.encode('utf-8')
    # print RETURN_HASH_SEQUENCE
    # print hash_dict

    # print string_to_hash
    hash_object = hashlib.sha512(string_to_hash)
    hex_dig = hash_object.hexdigest()
    # print(hex_dig)

    hash_from_response = request.POST["hash"]

    # **************
    # update things of  interest from the response into the order ********
    # mode
    # pg_type
    # bank_ref_num
    # status
    # payumoneyid
    # mihpayid
    # error
    # error_Message
    #

    transaction_id = None
    transaction_id = request.POST["txnid"]

    mode = request.POST["mode"]
    pg_type = request.POST["PG_TYPE"]
    bank_ref_num = request.POST["bank_ref_num"]
    status = request.POST["status"]
    payu_money_id = request.POST["payuMoneyId"]
    mihpayid = request.POST["mihpayid"]
    error = request.POST["error"]
    error_message = request.POST["error_Message"]
    if hex_dig == hash_from_response:

        # print "hash match"

        if transaction_id:

            # fetch orders related to payment transaction***
            orders = Order.objects.filter(transaction_id=transaction_id)

            # is_payment_done
            # # txnid
            # mihpayid
            # # CC/DC/NB
            # payment_gateway_mode
            # # success/failure
            # payment_gateway_status
            # payment_gateway_type
            # bank_ref_num
            # payu_money_id
            # error_code
            # error_message
            checkout_order_list = []
            data = []
            payu_instance = None
            total_reward_points = 0
            order_thank_you_obj = make_order_thank_you()
            user = None
            username = request.POST['udf1']
            user_pref_pincode = request.POST['udf2']
            try:
                user = User.objects.get(username=username)
            except User.DoesNotExist as e:
                logger.exception("user does not exists")
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            request.session["user_pref_pincode"] = user_pref_pincode
            try:
                payu_instance = PayuMoneyPaymentHistory.objects.get(
                    transaction_id=transaction_id)
                for order in orders:
                    ordr = Order.objects.select_related().filter(
                    id=order.id)[0]
                    order_items = OrderItem.objects.select_related().filter(
                    order=ordr)
                    data.append({'order': order, })
                    total_reward_points+= get_pending_reward_points(request, order_items)

            except PayuMoneyPaymentHistory.DoesNotExist:
                with transaction.atomic():
                    payu_instance = PayuMoneyPaymentHistory.objects.create(
                        user=request.user, transaction_id=transaction_id, pg_type=pg_type,
                        amount=request.POST[
                            'amount'], bank_ref_num=bank_ref_num, error=error,
                        bankcode=request.POST[
                            'bankcode'], mode=mode, payu_money_id=payu_money_id, mihpayid=mihpayid,
                        error_message=error_message, status=status, unmapped_status=request.POST['unmappedstatus'])
                    
                    payment_dict = {
                        'payment_method':OrderPayment.PAYUMONEY,
                        'online_pay_type':None,
                        'transaction_id':transaction_id,
                        'status':status,
                        'payment_gateway_ref_id':payu_money_id,
                        'payment_gateway_status':None,
                        'payment_gateway_err_code':error,
                        'payment_gateway_err_description':error_message,
                        'payment_gateway_tx_ts':transaction_id,
                        'payment_gateway_attrs':{"payment_gateway_type":pg_type,"bank_ref_num":bank_ref_num,
                        'mihpayid':mihpayid,'unmapped_status':request.POST['unmappedstatus'],
                        'amount':request.POST['amount'], 'bankcode':request.POST['bankcode'], 
                        'mode':mode,
                        },
                    }
                    
                    for order in orders:
                        order.mihpayid = mihpayid
                        order.payment_gateway_mode = mode
                        order.payment_gateway_status = status
                        order.payment_gateway_type = pg_type
                        order.bank_ref_num = bank_ref_num
                        order.payu_money_id = payu_money_id
                        order.error_code = error
                        order.error_message = error_message

                        if status == "success" and error.lower() == "e000":
                            order.is_payment_done = True
                            payment_dict.update({'payment_gateway_status':"Success"})
                            checkout_order_list.append(
                                {'order_number': order.id, })

                        else:
                            # need to log here
                            order.is_payment_done = False
                            payment_dict.update({'payment_gateway_status':"Failed"})

                        order.save()
                        payu_instance.orders.add(order)
                        # try:
                        #     ord_payment = OrderPayment.objects.get(order=order)
                        # except OrderPayment.DoesNotExist:
                        ord_payment = OrderPayment.objects.create(order=order,**payment_dict)
                        ordr = Order.objects.select_related().filter(
                        id=order.id)[0]
                        order_items = OrderItem.objects.select_related().filter(
                        order=ordr)
                        total_reward_points+= get_pending_reward_points(request, order_items)

                        data.append({'order': order, })
                    payu_instance.save()

                if status == "success" and error.lower() == "e000":
                    checkout2.send_order_notification(
                        request, checkout_order_list)
                    # checkout2.OrderNotifyThread(request, checkout_order_list).start()

                    send_sms_response_for_orders(request, "success", orders)
                    print(
                        "Payment is successful. Your order is placed. Now I can Empty the cart ")
                    cart2.empty_cart_payumoney_success(request,user)

            template = loader.get_template(
                'checkout/receipt.html')
            context = {'post_dict': request.POST.items(),'order': order,
                'order_items': order_items, 'rewarded': total_reward_points, 'order_thank_you': order_thank_you_obj, 'data': data, 'status': status, 'error': error,
                       'error_message': error_message, }
            response = template.render(context, request)
            # print response
            return HttpResponse(response)

        else:
            # need to log here
            message = "There was a error while doing payment !"
            template = loader.get_template(
                'checkout/payment_gateway_failure.html')
            context = {'post_dict': request.POST.items(), 'message': message, 'status': status, 'error': error,
                       'error_message': error_message, }
            response = template.render(context, request)
            return HttpResponse(response)

    else:
        # need to log here
        message = "Hash did not match !"
        template = loader.get_template('checkout/payment_gateway_failure.html')
        context = {'post_dict': request.POST.items(), 'message': message, 'status': status, 'error': error,
                   'error_message': error_message, }
        response = template.render(context, request)
        return HttpResponse(response)

        # print message
        # raise error

    # return HttpResponse()


@csrf_exempt
def payment_gateway_failure(request, template_name='checkout/payment_gateway_failure.html'):
    # post response ****************************
    # addedon : 2016-07-05 14:35:34
    # address1 : #8,2nd main,1st cross
    # address2 : balajinagar, s.g.palya,
    # amount : 480.0
    # amount_split : {}
    # bank_ref_num : 1110710052
    # bankcode : PAYUW
    # city : 35
    # country :
    # email : hemanthkumarc@gmail.com
    # error : E000
    # error_Message : No Error
    # field1 :
    # field2 :
    # field3 :
    # field4 :
    # field5 :
    # field6 :
    # field7 :
    # field8 :
    # field9 : Cancelled by user
    # firstname : k
    # hash : ed39dc98b83c54e7e3d8373663baa61cffe9e1e829cf30631c28df704f23e3233bab578892f4e0f308ac0ba55c5fd135919224f91b1b5deb0c5e2e4268eaba0b
    # key : O2KhdusG
    # lastname :
    # mihpayid : 1110710052
    # mode :
    # payuMoneyId : 1110710052
    # PG_TYPE : PAISA
    # phone : 1234567890
    # productinfo : products
    # state :
    # status : failure
    # txnid : 9738e716-428f-11e6-aaba-b82a72b441fe
    # udf1 :
    # udf10 :
    # udf2 :
    # udf3 :
    # udf4 :
    # udf5 :
    # udf6 :
    # udf7 :
    # udf8 :
    # udf9 :
    # unmappedstatus : userCancelled
    # zipcode : 560029
    # ***********************************************

    # log post_dict to log ************
    logger.error("payment gateway failure")
    logger.error(json.dumps(request.POST))

    hash_dict = {}

    keys = "key|txnid|amount|productinfo|firstname|email|udf1|udf2|udf3|udf4|udf5|udf6|udf7|udf8|udf9|udf10|status".split(
        '|')

    # print keys
    for key in keys:
        if key in request.POST:
            hash_dict[key] = request.POST[key]
        else:
            pass
            # print key,  " not in response"

    salt = None
    pay_method = OrderPayment.PAYUMONEY
    payment_gateway_credential = get_payment_gateway_credential(request,pay_method)
    environment = payment_gateway_credential.get('env')
    if environment == "test":
    # if USE_TEST_PAYMENT_GATEWAY:
    #     salt = TEST_MERCHANT_SALT
        salt = payment_gateway_credential.get('salt',None)
    else:
    #     salt = PROD_MERCHANT_SALT
        salt = payment_gateway_credential.get('salt',None)


    hash_dict["salt"] = salt
    return_hash_sequence = payment_gateway_credential.get('return_hash_sequence')
    string_to_hash = return_hash_sequence % hash_dict
    # string_to_hash = RETURN_HASH_SEQUENCE % hash_dict
    string_to_hash = string_to_hash.encode('utf-8')
    # print RETURN_HASH_SEQUENCE
    # print hash_dict

    # print string_to_hash
    hash_object = hashlib.sha512(string_to_hash)
    hex_dig = hash_object.hexdigest()
    # print(hex_dig)

    hash_from_response = request.POST["hash"]

    # **************
    # update things of  interest from the response into the order ********

    transaction_id = None
    transaction_id = request.POST["txnid"]

    mode = request.POST["mode"]
    pg_type = request.POST["PG_TYPE"]
    # bank_ref_num = request.POST["bank_ref_num"]
    status = request.POST["status"]
    payu_money_id = request.POST["payuMoneyId"]
    mihpayid = request.POST["mihpayid"]
    error = request.POST["error"]
    error_message = request.POST["error_Message"]

    message = ""
    orders = []
    is_repeating = False

    if hex_dig == hash_from_response:
        # print "hash match"

        if transaction_id:

            # fetch orders related to payment transaction***
            orders = Order.objects.filter(transaction_id=transaction_id)

            # is_payment_done
            # # txnid
            # mihpayid
            # # CC/DC/NB
            # payment_gateway_mode
            # # success/failure
            # payment_gateway_status
            # payment_gateway_type
            # bank_ref_num
            # payu_money_id
            # error_code
            # error_message
            checkout_order_list = []
            data = []
            payu_instance = None
            user = None
            username = request.POST['udf1']
            user_pref_pincode = request.POST['udf2']
            try:
                user = User.objects.get(username=username)
            except User.DoesNotExist as e:
                logger.exception("user does not exists")
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            request.session["user_pref_pincode"] = user_pref_pincode
            try:
                payu_instance = PayuMoneyPaymentHistory.objects.get(
                    transaction_id=transaction_id)
                is_repeating = True
            except PayuMoneyPaymentHistory.DoesNotExist:
                try:
                    with transaction.atomic():
                        payu_instance = PayuMoneyPaymentHistory.objects.create(
                            user=request.user, transaction_id=transaction_id, pg_type=pg_type,
                            amount=request.POST[
                                'amount'], error=error, bankcode=request.POST['bankcode'],
                            mode=mode, payu_money_id=payu_money_id, mihpayid=mihpayid, error_message=error_message,
                            status=status, unmapped_status=request.POST['unmappedstatus'])
                        for order in orders:
                            # cancelling the order ***************
                            order.status = Order.CANCELLED

                            order.mihpayid = mihpayid
                            order.payment_gateway_mode = mode
                            order.payment_gateway_status = status
                            order.payment_gateway_type = pg_type
                            # order.bank_ref_num = bank_ref_num
                            order.payu_money_id = payu_money_id
                            order.error_code = error
                            order.error_message = error_message
                            order.is_payment_done = False

                            # if using coupon revert back****

                            order.save()
                            payu_instance.orders.add(order)

                            data.append({'order': order, })

                            order_items = OrderItem.objects.filter(
                                order_id=order.id)

                            # add back the stock*****
                            for oi in order_items:

                                issue_qs = ProductStockIssue.objects.filter(order_line=oi) \
                                    .select_related('stock_record')
                                if issue_qs:
                                    issue = issue_qs.first()

                                    # stock_record= issue.stock_record

                                    # stock_record=ProductStockRecord.objects.get(pk = issue.stock_record.id)
                                    affected_rows = ProductStockRecord.objects.filter(id=issue.stock_record.id).update(
                                        allocated_quantity=F('allocated_quantity') - oi.quantity)

                                    issue.quantity = 0
                                    issue.save()

                                    affected_rows = ProductStockSummary.objects.filter(vendor_product=oi.vendor_product) \
                                        .update(quantity=F('quantity') + oi.quantity)
                        payu_instance.save()

                except Exception as e:
                    logger.exception("payment gateway failure -error while updating order status. request.POST - %s" % (
                        json.dumps(request.POST)))
                    # pass
                    # log here ***
                    # raise e
                finally:
                    pass

            if status == "failure" and \
                    error.lower() == "e000" and \
                    request.POST["unmappedstatus"] == "userCancelled":

                message = "You have cancelled the order."
            else:
                message = "There was a error while doing payment !"

            if not is_repeating:
                send_sms_response_for_orders(request, "failure", orders)
                send_sms_response_for_orders(request, "cancel", orders)

        else:
            # need to log here
            message = "There was a error while doing payment !"

    else:
        # need to log here
        message = "There was a error while doing payment. Hash did not match !"

    if not is_repeating:
        send_sms_response_for_orders(request, "failure", orders)
        send_sms_response_for_orders(request, "cancel", orders)

    template = loader.get_template('checkout/payment_gateway_failure.html')
    context = {'post_dict': request.POST.items(), 'message': message, 'status': status, 'error': error,
               'error_message': error_message, 'data': orders}
    response = template.render(context, request)
    return HttpResponse(response)


@csrf_exempt
def payment_gateway_cancel(request, template_name='checkout/payment_gateway_cancel.html'):
    # update things of  interest from the response into the order ********
    # mode
    # pg_type
    # bank_ref_num
    # status
    # payumoneyid
    # mihpayid
    # error
    # error_Message
    #
    #
    #

    transaction_id = None
    transaction_id = request.POST["txnid"]

    mode = request.POST["mode"]
    pg_type = request.POST["PG_TYPE"]
    bank_ref_num = request.POST["bank_ref_num"]
    status = request.POST["status"]
    payu_money_id = request.POST["payuMoneyId"]
    mihpayid = request.POST["mihpayid"]
    error = request.POST["error"]
    error_message = request.POST["error_Message"]
    orders = []
    user = None
    username = request.POST['udf1']
    user_pref_pincode = request.POST['udf2']
    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist as e:
        logger.exception("user does not exists")
    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
    request.session["user_pref_pincode"] = user_pref_pincode
    try:
        payu_instance = PayuMoneyPaymentHistory.objects.get(
            transaction_id=transaction_id)
    except PayuMoneyPaymentHistory.DoesNotExist:
        with transaction.atomic():
            payu_instance = PayuMoneyPaymentHistory.objects.create(
                user=request.user, transaction_id=transaction_id, pg_type=pg_type, amount=request.POST[
                    'amount'],
                bank_ref_num=bank_ref_num, error=error, bankcode=request.POST[
                    'bankcode'], mode=mode,
                payu_money_id=payu_money_id, mihpayid=mihpayid, error_message=error_message, status=status,
                unmapped_status=request.POST['unmappedstatus'])

            orders = Order.objects.filter(transaction_id=transaction_id)

            for order in orders:
                payu_instance.orders.add(order)

            payu_instance.save()

            send_sms_response_for_orders(request, "cancel", orders)

    template = loader.get_template('checkout/payment_gateway_cancel.html')
    context = {'post_dict': request.POST.items(), 'data': orders,
               'payment_gateway_url': PAYMENT_GATEWAY_PROD_URL}
    response = template.render(context, request)
    # print response
    return HttpResponse(response)
    # print request.POST
    # return HttpResponse()

def shipping_billing_addr_change(request):
    address_type=request.GET.get('action')
    user_addr_id=request.GET.get('addr_id')
    ecomm_country=ECOMM_COUNTRY
    if request.method == 'POST':
        if address_type == 'shipping_address' and user_addr_id:
            shipping_addr_qs = UserAddress.objects.get(id=user_addr_id)
            shipping_addr_dict = model_to_dict(shipping_addr_qs)
            initial_shipping_data_dict = {}
            initial_shipping_data_dict['shipping_name'] = shipping_addr_dict['name']
            initial_shipping_data_dict['shipping_phone_no'] = shipping_addr_dict['phone_no']
            initial_shipping_data_dict['shipping_address_1'] = shipping_addr_dict['address_1']
            initial_shipping_data_dict['shipping_address_2'] = shipping_addr_dict['address_2']
            initial_shipping_data_dict['shipping_city_name'] = shipping_addr_dict['city']
            initial_shipping_data_dict['shipping_state'] = shipping_addr_dict['state']
            initial_shipping_data_dict['shipping_county'] = shipping_addr_dict['county']
            initial_shipping_data_dict['shipping_country'] = shipping_addr_dict['country']
            initial_shipping_data_dict['shipping_zip'] = shipping_addr_dict['pincode']
            initial_shipping_data_dict['shipping_address_id'] = shipping_addr_dict['id']
           
            address_form = CheckoutAddressForm(initial=initial_shipping_data_dict)
            template = loader.get_template(
                'checkout/shipping_partial.html')
            context = {'address_form': address_form,'ecomm_country': ecomm_country, }
            response = template.render(context, request)
            return HttpResponse(response)
        if address_type == 'billing_address' and user_addr_id:
            billing_addr_qs = UserAddress.objects.get(id=user_addr_id)
            billing_addr_dict = model_to_dict(billing_addr_qs)
            initial_billing_data_dict = {}
            initial_billing_data_dict['billing_name'] = billing_addr_dict['name']
            initial_billing_data_dict['billing_phone_no'] = billing_addr_dict['phone_no']
            initial_billing_data_dict['billing_address_1'] = billing_addr_dict['address_1']
            initial_billing_data_dict['billing_address_2'] = billing_addr_dict['address_2']
            initial_billing_data_dict['billing_city_name'] = billing_addr_dict['city']
            initial_billing_data_dict['billing_state'] = billing_addr_dict['state']
            initial_billing_data_dict['billing_county'] = billing_addr_dict['county']
            initial_billing_data_dict['billing_country'] = billing_addr_dict['country']
            initial_billing_data_dict['billing_zip'] = billing_addr_dict['pincode']
            initial_billing_data_dict['billing_address_id'] = billing_addr_dict['id']
            address_form = CheckoutAddressForm(initial=initial_billing_data_dict)

            template = loader.get_template(
                'checkout/billing_partial.html')
            context = {'address_form': address_form,'ecomm_country': ecomm_country, }
            response = template.render(context, request)
            return HttpResponse(response)
        else:
            raise RuntimeError("should always be a post")


def shipping_billing_addr_new(request):
    ecomm_country=ECOMM_COUNTRY
    if request.method == 'POST':
        address_type=request.GET.get('action')
        
        if address_type == 'shipping_address':
            address_form = CheckoutAddressForm()
            template = loader.get_template(
                'checkout/shipping_partial.html')
            context = {'address_form': address_form,'ecomm_country':ecomm_country}
            response = template.render(context, request)
            return HttpResponse(response)
        if address_type == 'billing_address':
            address_form = CheckoutAddressForm()
            template = loader.get_template(
                'checkout/billing_partial.html')
            context = {'address_form': address_form, 'ecomm_country':ecomm_country}
            response = template.render(context, request)
            return HttpResponse(response)

def ship_to_service_point(request):
    ecomm_country=ECOMM_COUNTRY
    if request.method == 'POST':
        # address_type=request.GET.get('action')
        # if address_type == "serve_point":
        user = request.user
        userprofile_ins = UserProfile.objects.get(user__username=user)
        serve_point_id=request.GET.get('serve_point_id')
        if serve_point_id:
            # pass
            servpoint_instance = ServPoint.objects.get(id=serve_point_id)
            shipping_addr_dict = model_to_dict(servpoint_instance)
            initial_shipping_data_dict = {}
            initial_shipping_data_dict['shipping_name'] = shipping_addr_dict['title']
            initial_shipping_data_dict['shipping_phone_no'] = shipping_addr_dict['phone_no']
            initial_shipping_data_dict['shipping_address_1'] = shipping_addr_dict['address_1']
            initial_shipping_data_dict['shipping_address_2'] = shipping_addr_dict['address_2']
            initial_shipping_data_dict['shipping_city_name'] = shipping_addr_dict['city']
            initial_shipping_data_dict['shipping_state'] = shipping_addr_dict['state']
            initial_shipping_data_dict['shipping_county'] = shipping_addr_dict['county']
            initial_shipping_data_dict['shipping_country'] = shipping_addr_dict['country']
            initial_shipping_data_dict['shipping_zip'] = shipping_addr_dict['pincode']
            initial_shipping_data_dict['billing_address_same_as_shipping_address'] = False
            # UserAddress.objects.get(userprofile_insro)
            shipping_addr_instance = None
            try:
                # pass
                shipping_addr_instance = UserAddress.objects.get(user_name=userprofile_ins, address_type="shipping_information", name=shipping_addr_dict['title'])
            except Exception as e:
                pass
            if shipping_addr_instance:
                initial_shipping_data_dict['shipping_address_id'] = shipping_addr_instance.id
           
            address_form = CheckoutAddressForm(initial=initial_shipping_data_dict)
        # else:
            # shipping_addr_instance = UserAddress.objects.get(username=userprofile_ins, address_type="shipping_information", set_default_address=True)
            # address_form = CheckoutAddressForm()

        template = loader.get_template(
            'checkout/shipping_partial.html')
        context = {'address_form': address_form,'ecomm_country': ecomm_country, }
        response = template.render(context, request)
        return HttpResponse(response)

def coupon_info_validate(request):
    if not request.is_ajax():
        raise RuntimeError("should be ajax call")
    if request.GET.get('coupon_code', ''):
        coupon_code = request.GET.get('coupon_code', '')
    else:
        coupon_code = request.POST.get('coupon_code', '')

    ecomm_country = ECOMM_COUNTRY
    if request.method == 'POST':
        form=CheckoutCouponForm(request.POST)
        if form.is_valid():
            user_profile = profile.retrieve(request)
            user = request.user
            user_address_default = UserAddress.objects.filter(
                user_name__user__username=user,set_default_address=True)
            if user_address_default:
                shipping_addr_qs = UserAddress.objects.filter(
                user_name__user__username=user,address_type='shipping_information')

                billimg_addr_qs = UserAddress.objects.filter(
                user_name__user__username=user,address_type='billing_information')
                initial_data_dict = {}
                user_profile = model_to_dict(user_profile)
                for useraddress in user_address_default:
                    user_address_dict = model_to_dict(useraddress)
                    initial_data_dict['email'] = user_profile['email']
                    initial_data_dict['phone'] = user_profile['phone']
                    initial_data_dict['gst_no'] = user_profile['gst_no']
                    if user_address_dict['address_type'] == 'shipping_information':
                        initial_data_dict['shipping_name'] = user_address_dict['name']
                        initial_data_dict['shipping_phone_no'] = user_address_dict['phone_no']
                        initial_data_dict['shipping_address_1'] = user_address_dict['address_1']
                        initial_data_dict['shipping_address_2'] = user_address_dict['address_2']
                        initial_data_dict['shipping_city_name'] = user_address_dict['city']
                        initial_data_dict['shipping_state'] = user_address_dict['state']
                        initial_data_dict['shipping_county'] = user_address_dict['county']
                        initial_data_dict['shipping_country'] = user_address_dict['country']
                        initial_data_dict['shipping_zip'] = user_address_dict['pincode']
                        initial_data_dict['shipping_address_id'] = user_address_dict['id']
                    if user_address_dict['address_type'] == 'billing_information':
                        initial_data_dict['billing_name'] = user_address_dict['name']
                        initial_data_dict['billing_phone_no'] = user_address_dict['phone_no']
                        initial_data_dict['billing_address_1'] = user_address_dict['address_1']
                        initial_data_dict['billing_address_2'] = user_address_dict['address_2']
                        initial_data_dict['billing_city_name'] = user_address_dict['city']
                        initial_data_dict['billing_state'] = user_address_dict['state']
                        initial_data_dict['billing_county'] = user_address_dict['county']
                        initial_data_dict['billing_country'] = user_address_dict['country']
                        initial_data_dict['billing_zip'] = user_address_dict['pincode']
                        initial_data_dict['billing_address_id'] = user_address_dict['id']
                        initial_data_dict['coupon_code'] = coupon_code
                address_form = CheckoutAddressForm(initial=initial_data_dict)
                template = loader.get_template('checkout/address_partial.html')
                context = {'address_form':address_form,'user_profile':user_profile,'ecomm_country':ecomm_country,'user_address_default':user_address_default,'shipping_addresses':shipping_addr_qs,'billing_addresses':billimg_addr_qs}
                response = template.render(context, request)

                return HttpResponse(response)
            else:
                initial_data_dict = {}
                user_address_dict = model_to_dict(user_profile)
                initial_data_dict['email'] = user_address_dict['email']
                initial_data_dict['phone'] = user_address_dict['phone']
                initial_data_dict['gst_no'] = user_address_dict['gst_no']
                address_form = CheckoutAddressForm(initial=initial_data_dict)

                template = loader.get_template('checkout/address_partial.html')

                context = {'address_form':address_form,'ecomm_country':ecomm_country,'user_profile':user_profile}
                response = template.render(context, request)
                return HttpResponse(response)
        else:
            errors_dict = {}
            if form.errors:
                for error in form.errors:
                    e = form.errors[error]
                    errors_dict[error] = str(striptags(e))

            return HttpResponseBadRequest(json.dumps(errors_dict))
    else:
        raise RuntimeError("should always be a post")

def address_info_validate(request):
    # shd always be ajax call****

    if not request.is_ajax():
        raise RuntimeError("should be ajax call")

    coupon_code = request.POST.get('coupon_code', '')
    if request.method == 'POST':
        addr_form = CheckoutAddressForm(request.POST)
        # shp_charges_form = CheckoutShippingChargesForm(request.POST)


        if addr_form.is_valid() :
            ship_to_serv_point = addr_form.cleaned_data['ship_to_serv_point']
            shipping_state = addr_form.cleaned_data['shipping_state']
            # delivery_option = addr_form.cleaned_data['delivery_option']
            if ECOMM_COUNTRY != "UK":
                carts = cart2.get_carts_for_checkout(request, shipping_state=shipping_state.iso_code,
                                                coupon_code=coupon_code)
            else:
                carts = cart2.get_carts_for_checkout(request, shipping_state=None,
                                                coupon_code=coupon_code)

            initial = {}

            # print("initial in 1203,1205,1206")
            is_cod = False
            payment_method_list = list(get_payment_methods())
            for payment_method_item in payment_method_list:
                for name in payment_method_item:
                    if  name == Order.CASH_ON_DELIVERY:
                        is_cod = True

            if is_cod:
                initial.update({'delivery_option':-1,
                            'total': carts.total, 'can_avail_credit': carts.can_avail_credit,
                            'can_redeem_reward_points': carts.can_redeem_reward_points, 'cod_applicable': carts.cod_applicable, }, )
            elif settings.USE_ONLY_STORE_CREDIT:
                initial.update({'delivery_option':-1,
                            'total': carts.total, 'can_avail_credit': carts.can_avail_credit,
                            'can_redeem_reward_points': carts.can_redeem_reward_points, 'cod_applicable':False, }, )
            else:
                initial.update({'delivery_option':-1,
                            'total': carts.total, 'can_avail_credit': carts.can_avail_credit,
                            'can_redeem_reward_points': carts.can_redeem_reward_points, 'cod_applicable':False, }, )
            
            if ECOMM_COUNTRY != "UK":
                initial.update({'shipping_state': shipping_state.iso_code,})
            else:
                if settings.USE_ONLY_STORE_CREDIT:
                    initial.update({'avail_credit': True,})

                initial.update({'shipping_state': None,})
           
            payment_method_form = CheckoutPaymentForm(initial=initial, ship_to_serv_point=ship_to_serv_point)

            template = loader.get_template(
                'checkout/payment_method_partial.html')
            context = {'form': payment_method_form, }
            response = template.render(context, request)

            return HttpResponse(response)

        else:
            # print(addr_form.errors,'kkkkkkkk')
            errors_dict = {}
            # if shp_charges_form.errors:
            #     for error in shp_charges_form.errors:
            #         e = shp_charges_form.errors[error]
            #         errors_dict[error] = str(striptags(e))

            return HttpResponseBadRequest(json.dumps(errors_dict))

    else:
        raise RuntimeError("should always be a post")



# def shipping_charges_validate(request):
#     # shd always be ajax call****
#     if not request.is_ajax():
#         raise RuntimeError("should be ajax call")

#     coupon_code = request.POST.get('coupon_code', '')
#     if request.method == 'POST':
#         addr_form = CheckoutAddressForm(request.POST)
#         shp_charges_form = CheckoutShippingChargesForm(request.POST)

#         if addr_form.is_valid() and shp_charges_form.is_valid():

#             shipping_state = addr_form.cleaned_data['shipping_state']
#             delivery_option = shp_charges_form.cleaned_data['delivery_option']
#             carts = cart2.get_carts_for_checkout(request, shipping_state=shipping_state.iso_code,
#                                                  delivery_option_id=delivery_option, coupon_code=coupon_code)

#             initial = {}

#             # print("initial in 1203,1205,1206")
#             initial.update({'shipping_state': shipping_state.iso_code, 'delivery_option': delivery_option,
#                             'total': carts.total, 'can_avail_credit': carts.can_avail_credit,
#                             'can_redeem_reward_points': carts.can_redeem_reward_points, 'cod_applicable': carts.cod_applicable, }, )

#             payment_method_form = CheckoutPaymentForm(initial=initial)

#             template = loader.get_template(
#                 'checkout/payment_method_partial.html')
#             context = {'form': payment_method_form, }
#             response = template.render(context, request)

#             return HttpResponse(response)

#         else:
#             errors_dict = {}
#             if shp_charges_form.errors:
#                 for error in shp_charges_form.errors:
#                     e = shp_charges_form.errors[error]
#                     errors_dict[error] = str(striptags(e))

#             return HttpResponseBadRequest(json.dumps(errors_dict))

#     else:
#         raise RuntimeError("should always be a post")


def payment_method_validate(request):
    # shd always be ajax call****
    if not request.is_ajax():
        raise RuntimeError("should be ajax call")

    if request.method == 'POST':
        addr_form = CheckoutAddressForm(request.POST)
        ship_to_serv_point = request.POST.get("ship_to_serv_point", False)
        # print("request.post in 1236,1237,1238")
        # del_opt_form = CheckoutShippingChargesForm(request.POST)

        payment_method_form = CheckoutPaymentForm(request.POST, ship_to_serv_point=ship_to_serv_point)

        coupon_code = request.POST.get('coupon_code', '')
        coupon_code = coupon_code.strip()
        if coupon_code:
            # coupon *************
            vendor_qs = Vendor.objects.filter(status='approved')
            vendor_dict = dict([(str(v.id), v) for v in vendor_qs])

            cart_items = cart2.get_cart_items(request)
            vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
            coupon_form = CouponForm(
                request.POST, user=request.user, request=request, vendor_carts=vendor_carts)

            if coupon_form.is_valid():
                pass
            else:
                errors_dict = {}
                if coupon_form.errors:
                    for error in coupon_form.errors:
                        e = coupon_form.errors[error]
                        errors_dict[error] = str(striptags(e))

                return HttpResponseBadRequest(json.dumps(errors_dict))

        if addr_form.is_valid() and payment_method_form.is_valid() :

            shipping_state = addr_form.cleaned_data['shipping_state']
            # can_avail_credit = self.get_cleaned_data_for_step('paytype')['can_avail_credit']
            payment_method = payment_method_form.cleaned_data['payment_method']
            delivery_option = payment_method_form.cleaned_data['delivery_option']
            # print(delivery_option,"delivery_option")
            delivery_choice = None
            delivery_slot = None
            shipaddr = ShipAddr(
                shipping_address_1 = addr_form.cleaned_data.get('shipping_address_1', None),
                shipping_city_name = addr_form.cleaned_data.get('shipping_city_name', None),
                shipping_state = addr_form.cleaned_data.get('shipping_state', None),
                shipping_country = addr_form.cleaned_data.get('shipping_country', None),
                shipping_zip = addr_form.cleaned_data.get('shipping_zip', None),
                shipping_address_id = addr_form.cleaned_data.get('shipping_address_id', None),
                shipping_address_2 = addr_form.cleaned_data.get('shipping_address_2', None),
                )
            delivery_args =  {
                    'svc_code_id':delivery_option,
                    'del_choice_id':delivery_choice,
                    'del_slot_id':delivery_slot,
                    'shipaddr_data':shipaddr
                }
            avail_credit = False
            if "avail_credit" in payment_method_form.cleaned_data:
                avail_credit = payment_method_form.cleaned_data['avail_credit']

            redeem_reward_points = False
            if "redeem_reward_points" in payment_method_form.cleaned_data:
                redeem_reward_points = payment_method_form.cleaned_data[
                    'redeem_reward_points']
            if ECOMM_COUNTRY != "UK":
                
                carts = cart2.get_carts_for_checkout(request, shipping_state=shipping_state.iso_code,
                                                payment_method=payment_method,delivery_option_id=delivery_option,
                                                 avail_credit=avail_credit, coupon_code=coupon_code, redeem_reward_points=redeem_reward_points, delivery_args=delivery_args)
            else:  
                carts = cart2.get_carts_for_checkout(request, shipping_state=None,
                                                payment_method=payment_method,delivery_option_id=delivery_option,
                                                 avail_credit=avail_credit, coupon_code=coupon_code, redeem_reward_points=redeem_reward_points, delivery_args=delivery_args)
            

            address_dict = addr_form.cleaned_data
            # print(address_dict,"address_dict")
            paytype_dict = payment_method_form.cleaned_data

            checkout_dict = {}
            
            checkout_dict.update({'address_dict': address_dict,
                                  'paytype_dict': paytype_dict,

                                  'carts': carts,
                                  }, )

            template = loader.get_template(
                'checkout/confirmation_partial.html')
            context = checkout_dict
            response = template.render(context, request)

            return HttpResponse(response)

        else:
            errors_dict = {}
            # print payment_method_form.errors
            if payment_method_form.errors:
                for error in payment_method_form.errors:
                    e = payment_method_form.errors[error]
                    errors_dict[error] = str(striptags(e))
            print(addr_form.errors, payment_method_form.errors)
            return HttpResponseBadRequest(json.dumps(errors_dict))

    else:
        raise RuntimeError("should always be a post")



def payumoney_handler(request,transaction_id,form_dict):
        # ***********payment gateway  integration************
        # 1 key ; Compulsory Merchant Key provided by PayUMoney
        # 2 txnid   ; Compulsory
        # 3 amount  ; Compulsory Payment amount (Type cast the amount to float)
        # 4 productinfo ; Compulsory Product Description
        # 5 firstname   ; Compulsory (only alphabets a-z are allowed)
        # 6 lastname    ; (only alphabets a-z are allowed)
        # 7 address1    ; (Length of address1 and address2 must not more than 100 characters each
        #                   and the allowed characters are only) A TO Z, a to z, 0 to 9,
        #                   @, - (Minus), _ (Underscore), / (Backslash), (Space), (Dot)
        # 8 address2    ; (allowed characters are same as for address1)
        # 9 city    ; (allowed characters are same as for address1)
        # 10 state  ; (allowed characters are same as for address1)
        # 11 country    ; (allowed characters are same as for address1)
        # 12 zipcode    ; Numeric value only
        # 13 email  ; Compulsory Customer's email Id
        # 14 phone  ; Compulsory mobile number or landline number (numeric value only)
        # 15 udf1   ; user defined field 1
        # 16 udf2   ; user defined field 2
        # 17 udf3   ; user defined field 3
        # 18 udf4   ; user defined field 4
        # 19 udf5   ; user defined field 5
        # 20 surl   ; Compulsory Success URL where PayUMoney will redirect after successful payment.
        # 21 furl   ; Compulsory Failure URL where PayUMoney will redirect after failed payment.
        # 22 hash   ;(Checksum) Compulsory Hash or
        #               Checksum =sha512(key|txnid|amount|productinfo|firstname|email|udf1|udf2|udf3|udf4|udf5||||||salt)
        #               (SALT will be provided by PayUMoney)
        # 23 service_provider   ; Compulsory payu_paisa

        # get settings based on test or prod

        pay_method = OrderPayment.PAYUMONEY
        payment_gateway_credential = get_payment_gateway_credential(request,pay_method)
        environment = payment_gateway_credential.get('env')
        if environment == "test":
        # if USE_TEST_PAYMENT_GATEWAY:
            # salt = TEST_MERCHANT_SALT
            # key = TEST_MERCHANT_KEY
            salt = payment_gateway_credential.get('salt',None)
            key = payment_gateway_credential.get('key',None)   
            # payment_gateway_url = PAYMENT_GATEWAY_TEST_URL
            payment_gateway_url =  payment_gateway_credential.get('payment_gateway_url',None)
        else:
            # salt = PROD_MERCHANT_SALT
            # key = PROD_MERCHANT_KEY
            salt = payment_gateway_credential.get('salt',None)
            key = payment_gateway_credential.get('key',None)
            # payment_gateway_url = PAYMENT_GATEWAY_PROD_URL
            payment_gateway_url =  payment_gateway_credential.get('payment_gateway_url',None)

        # success_url = PAYMENT_GATEWAY_RETURN_SUCCESS_URL
        # failure_url = PAYMENT_GATEWAY_RETURN_FAILURE_URL
        # cancel_url = PAYMENT_GATEWAY_RETURN_CANCEL_URL
        success_url = payment_gateway_credential.get('success_url',None)
        failure_url = payment_gateway_credential.get('failure_url',None)
        cancel_url = payment_gateway_credential.get('cancel_url',None)

        txnid = transaction_id
        amount = form_dict["balance_payable_by_payment_method"]
        # build product info****
        productinfo = "products"

        first_name = form_dict["billing_name"]
        phone = form_dict["phone"]
        email = form_dict["email"]
        gst_no = form_dict["gst_no"]
        address1 = form_dict["billing_address_1"]
        address2 = form_dict["billing_address_2"]
        city = form_dict["billing_city_name"]
        state = form_dict["billing_state"]
        country = form_dict["billing_country"]
        zipcode = form_dict["billing_zip"]

        # ('delivery_option', u'-1'),
        # ('payment_method', u'credit_or_debit_card'),
        # ('billing_name', u'k'),465
        # ('availed_credit_amount', Decimal('0.00'), ),
        # ('billing_address_same_as_shipping_address', False),
        # ('billing_address_1', u'#8,2nd main,1st cross'),
        # ('total', Decimal('388.00'), ),
        # ('billing_country', u'India'),
        # ('can_avail_credit', False),
        # ('total_cash_on_delivery_charges', Decimal('0.00'), ),
        # ('email', u'hemanthkumarc@gmail.com'),
        # ('shipping_name', u'k'),
        # ('shipping_charges', Decimal('0.00'), ),
        # ('shipping_city', ),
        # ('delivery_instructions', u''),
        # ('phone', u'1234567890'),
        # ('billing_address_2', u'balajinagar, s.g.palya,'),
        # ('shipping_state', u'KA'),
        # ('shipping_address_1', u'#8,2nd main,1st cross'),
        # ('shipping_address_2', u'balajinagar, s.g.palya,'),
        # ('billing_city', ),
        # ('shipping_zip', u'560029'),
        # ('balance_payable_by_payment_method', Decimal('388.00'), ),
        # ('billing_zip', u'560029'),
        # ('avail_credit', False),
        # ('shipping_country', u'India'),
        # ('billing_state', ),

        # prepare post params *************
        post_dict = {}

        post_dict["txnid"] = txnid

        post_dict["key"] = key
        post_dict["udf1"] = ""
        post_dict["udf2"] = ""
        post_dict["udf3"] = ""
        post_dict["udf4"] = ""
        post_dict["udf5"] = ""
        post_dict["udf6"] = ""
        post_dict["udf7"] = ""
        post_dict["udf8"] = ""
        post_dict["udf9"] = ""
        post_dict["udf10"] = ""
        post_dict["amount"] = amount

        post_dict["productinfo"] = productinfo
        post_dict["phone"] = phone
        post_dict["firstname"] = first_name

        post_dict["email"] = email

        post_dict["address1"] = address1
        post_dict["address2"] = address2
        post_dict["city"] = city
        post_dict["country"] = country
        post_dict["state"] = state
        post_dict["zipcode"] = zipcode

        post_dict["surl"] = success_url
        post_dict["furl"] = failure_url
        post_dict["service_provider"] = "payu_paisa"

        # hashing *********************
        hash_dict = dict(post_dict)
        hash_dict["key"] = key
        hash_dict["salt"] = salt

        # string_to_hash = HASH_SEQUENCE % hash_dict
        hash_sequence = payment_gateway_credential.get('hash_sequence')
        string_to_hash = hash_sequence % hash_dict
        string_to_hash = string_to_hash.encode('utf-8')
        # print HASH_SEQUENCE
        # print hash_dict
        # print(string_to_hash)

        hash_object = hashlib.sha512(string_to_hash)
        hex_dig = hash_object.hexdigest()
        # print(hex_dig)

        # add hash to post params ***********
        post_dict["hash"] = hex_dig

        # print post_dict

        template = loader.get_template('checkout/payment_gateway.html')
        context = {'post_dict': post_dict.items(
        ), 'payment_gateway_url': payment_gateway_url}
        response = template.render(context, request)
        # print response
        return HttpResponse(response)

        # return render(request, 'checkout/payment_gateway.html', { 'post_dict': post_dict.items(), 'payment_gateway_url': PAYMENT_GATEWAY_TEST_URL })
        # **********************************************************************



def show_onepage_checkout(request,  template_name="checkout/checkout_onepage.html"):
    if not request.user.is_authenticated:
        raise Exception("you need to be logged in to checkout !")

    serv_points  = ServPoint.objects.all()
    if serv_points:
        show_serv_point = True
    else:
        show_serv_point = False

    coupon_code = request.GET.get('coupon_code', '')
    cart_id = request.GET.get('cart_id', '')
    user = request.user
    userprofile_ins = UserProfile.objects.get(user__username=user)
    ecomm_country = ECOMM_COUNTRY
    # if this is a POST request we need to process the form data
    if request.method == 'POST':

        addr_form = CheckoutAddressForm(request.POST)
        # del_opt_form = CheckoutShippingChargesForm(request.POST)
        # print("request.post in 1328,1329,1330")

        payment_method_form = CheckoutPaymentForm(request.POST)
        form_dict = {}
        if addr_form.is_valid() and payment_method_form.is_valid():

            ship_to_serv_point = addr_form.cleaned_data['ship_to_serv_point']
            ship_serv_point = addr_form.cleaned_data['ship_serv_point']
            shipping_address_id = addr_form.cleaned_data['shipping_address_id']
            shipping_name = addr_form.cleaned_data['shipping_name']
            shipping_address_1 = addr_form.cleaned_data['shipping_address_1']
            shipping_address_2 = addr_form.cleaned_data['shipping_address_2']
            shipping_city_name = addr_form.cleaned_data['shipping_city_name']
            shipping_state = addr_form.cleaned_data['shipping_state']
            shipping_country = addr_form.cleaned_data['shipping_country']
            shipping_zip = addr_form.cleaned_data['shipping_zip']

            billing_address_id = addr_form.cleaned_data['billing_address_id']
            billing_name = addr_form.cleaned_data['billing_name']
            billing_address_1 = addr_form.cleaned_data['billing_address_1']
            billing_address_2 = addr_form.cleaned_data['billing_address_2']
            billing_city_name = addr_form.cleaned_data['billing_city_name']
            billing_state = addr_form.cleaned_data['billing_state']
            billing_country = addr_form.cleaned_data['billing_country']
            billing_zip = addr_form.cleaned_data['billing_zip']

            billing_address_same_as_shipping_address = addr_form.cleaned_data['billing_address_same_as_shipping_address']

            phone = addr_form.cleaned_data['phone']
            shipping_data_dict = {
                    'user_name': userprofile_ins,
                    'address_type':'shipping_information',
                    'name':shipping_name,
                    'phone_no': phone,
                    'address_1':shipping_address_1,
                    'address_2':shipping_address_2,
                    'state':shipping_state,
                    'city':shipping_city_name,
                    'country':shipping_country,
                    'pincode':shipping_zip,
            }
            billing_data_dict = {
                    'user_name': userprofile_ins,
                    'address_type':'billing_information',
                    'name':billing_name,
                    'phone_no': phone,
                    'address_1':billing_address_1,
                    'address_2':billing_address_2,
                    'state':billing_state,
                    'city':billing_city_name,
                    'country':billing_country,
                    'pincode':billing_zip,
            }
            user_address = UserAddress.objects.filter(user_name__user__username=user,set_default_address=True)
            if user_address:
                if not shipping_address_id:
                    UserAddress.objects.create(**shipping_data_dict)
                else:
                    UserAddress.objects.filter(id=shipping_address_id).update(**shipping_data_dict)

                if not billing_address_same_as_shipping_address:
                    if not billing_address_id:
                        UserAddress.objects.create(**billing_data_dict)
                    else:
                        UserAddress.objects.filter(id=billing_address_id).update(**billing_data_dict)
            else:
                if not shipping_address_id:
                    UserAddress.objects.create(set_default_address=True,**shipping_data_dict)
                if not billing_address_id:
                    UserAddress.objects.create(set_default_address=True,**billing_data_dict)

            form_dict.update(addr_form.cleaned_data)
            form_dict.update(payment_method_form.cleaned_data)
            # form_dict.update(del_opt_form.cleaned_data)

        else:
            print(addr_form.errors, payment_method_form.errors)
            return render(request, 'checkout/error.html', locals())

        coupon_code = request.POST.get('coupon_code', '')
        if coupon_code:
            # coupon**********
            vendor_qs = Vendor.objects.filter(status='approved')
            vendor_dict = dict([(str(v.id), v) for v in vendor_qs])

            if cart_id:
                cart_items = get_cart_items_by_cartid(cart_id)
            else:
                cart_items = cart2.get_cart_items(request, cart_id)

            vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)

            coupon_form = CouponForm(
                request.POST, user=request.user, request=request, vendor_carts=vendor_carts)
            if coupon_form.is_valid():
                form_dict.update(coupon_form.cleaned_data)
            else:

                return render(request, 'checkout/error.html', locals())

        # back up state and city and put stateisocode and cityid in its place *
        if "billing_state" in form_dict:
            state_province = form_dict["billing_state"]
            if isinstance(state_province, StateProvince):
                form_dict["billing_state"] = state_province.iso_code
                form_dict["billing_state_back"] = state_province
        if "shipping_state" in form_dict:
            state_province = form_dict["shipping_state"]
            if isinstance(state_province, StateProvince):
                form_dict["shipping_state"] = state_province.iso_code
                form_dict["shipping_state_back"] = state_province

        # if "billing_city" in form_dict:
        #     city = form_dict["billing_city"]
        #     if isinstance(city, City):
        #         form_dict["billing_city"] = city.id
        #         form_dict["billing_city_back"] = city
        # if "shipping_city" in form_dict:
        #     city = form_dict["shipping_city"]
        #     if isinstance(city, City):
        #         form_dict["shipping_city"] = city.id
        #         form_dict["shipping_city_back"] = city
        # ***************************************************************
        # update delivery option to None if standard delivery*****
        opt = None
        if 'delivery_option' in form_dict:
            opt = form_dict.get('delivery_option', None)
            if opt and opt == '-1' or opt == '-2' :
                form_dict['delivery_option'] = None
        # ***************************************
        if form_dict.get("ship_serv_point"):
            form_dict["ship_serv_point"]= form_dict.get("ship_serv_point").id

        checkout_form = CheckoutForm(form_dict)
        if not checkout_form.is_valid():
            print(checkout_form.errors)
            return render(request, 'checkout/error.html', locals())

        response = None
        checkout_errors = []
        try:
            response = checkout2.process_2(request, form_dict)
        except checkout2.NotEnoughCreditError as e1:
            logger.exception("error while processing order.")
            checkout_errors.append(
                "Unable to place order. you do not have sufficient credit.")
            return render(request, 'checkout/error.html', locals())

        except NoStockError as e2:
            logger.exception("error while processing order.")
            checkout_errors.append(
                "Unable to place order. Product -%s does not have sufficient stock." % (e2))
            return render(request, 'checkout/error.html', locals())

        except Exception as e3:
            print("e", e3)
            logger.exception("error while processing order.")
            return render(request, 'checkout/error.html', locals())
        else:
            pass
        finally:
            pass

        # since all orders in  same cart will have same transaction_id***
        transaction_id = None
        for result in response:
            transaction_id = result["transaction_id"]

        if form_dict["payment_method"] == "credit_or_debit_card" or \
                form_dict["payment_method"] == "net_banking":
            # payumoney = payumoney_handler(request,transaction_id,form_dict)
            # ***********payment gateway  integration************
            # 1 key ; Compulsory Merchant Key provided by PayUMoney
            # 2 txnid   ; Compulsory
            # 3 amount  ; Compulsory Payment amount (Type cast the amount to float)
            # 4 productinfo ; Compulsory Product Description
            # 5 firstname   ; Compulsory (only alphabets a-z are allowed)
            # 6 lastname    ; (only alphabets a-z are allowed)
            # 7 address1    ; (Length of address1 and address2 must not more than 100 characters each
            #                   and the allowed characters are only) A TO Z, a to z, 0 to 9,
            #                   @, - (Minus), _ (Underscore), / (Backslash), (Space), (Dot)
            # 8 address2    ; (allowed characters are same as for address1)
            # 9 city    ; (allowed characters are same as for address1)
            # 10 state  ; (allowed characters are same as for address1)
            # 11 country    ; (allowed characters are same as for address1)
            # 12 zipcode    ; Numeric value only
            # 13 email  ; Compulsory Customer's email Id
            # 14 phone  ; Compulsory mobile number or landline number (numeric value only)
            # 15 udf1   ; user defined field 1
            # 16 udf2   ; user defined field 2
            # 17 udf3   ; user defined field 3
            # 18 udf4   ; user defined field 4
            # 19 udf5   ; user defined field 5
            # 20 surl   ; Compulsory Success URL where PayUMoney will redirect after successful payment.
            # 21 furl   ; Compulsory Failure URL where PayUMoney will redirect after failed payment.
            # 22 hash   ;(Checksum) Compulsory Hash or
            #               Checksum =sha512(key|txnid|amount|productinfo|firstname|email|udf1|udf2|udf3|udf4|udf5||||||salt)
            #               (SALT will be provided by PayUMoney)
            # 23 service_provider   ; Compulsory payu_paisa

            # get settings based on test or prod

            pay_method = OrderPayment.PAYUMONEY
            payment_gateway_credential = get_payment_gateway_credential(request,pay_method)
            environment = payment_gateway_credential.get('env')
            if environment == "test":
            # if USE_TEST_PAYMENT_GATEWAY:
                # salt = TEST_MERCHANT_SALT
                # key = TEST_MERCHANT_KEY
                salt = payment_gateway_credential.get('salt',None)
                key = payment_gateway_credential.get('key',None)   
                # payment_gateway_url = PAYMENT_GATEWAY_TEST_URL
                payment_gateway_url =  payment_gateway_credential.get('payment_gateway_url',None)
            else:
                # salt = PROD_MERCHANT_SALT
                # key = PROD_MERCHANT_KEY
                salt = payment_gateway_credential.get('salt',None)
                key = payment_gateway_credential.get('key',None)
                # payment_gateway_url = PAYMENT_GATEWAY_PROD_URL
                payment_gateway_url =  payment_gateway_credential.get('payment_gateway_url',None)

            # success_url = PAYMENT_GATEWAY_RETURN_SUCCESS_URL
            # failure_url = PAYMENT_GATEWAY_RETURN_FAILURE_URL
            # cancel_url = PAYMENT_GATEWAY_RETURN_CANCEL_URL
            success_url = payment_gateway_credential.get('success_url',None)
            failure_url = payment_gateway_credential.get('failure_url',None)
            cancel_url = payment_gateway_credential.get('cancel_url',None)

            txnid = transaction_id
            amount = form_dict["balance_payable_by_payment_method"]
            # build product info****
            productinfo = "products"

            first_name = form_dict["billing_name"]
            phone = form_dict["phone"]
            email = form_dict["email"]
            gst_no = form_dict["gst_no"]
            address1 = form_dict["billing_address_1"]
            address2 = form_dict["billing_address_2"]
            city = form_dict["billing_city_name"]
            state = form_dict["billing_state"]
            country = form_dict["billing_country"]
            zipcode = form_dict["billing_zip"]

            # ('delivery_option', u'-1'),
            # ('payment_method', u'credit_or_debit_card'),
            # ('billing_name', u'k'),465
            # ('availed_credit_amount', Decimal('0.00'), ),
            # ('billing_address_same_as_shipping_address', False),
            # ('billing_address_1', u'#8,2nd main,1st cross'),
            # ('total', Decimal('388.00'), ),
            # ('billing_country', u'India'),
            # ('can_avail_credit', False),
            # ('total_cash_on_delivery_charges', Decimal('0.00'), ),
            # ('email', u'hemanthkumarc@gmail.com'),
            # ('shipping_name', u'k'),
            # ('shipping_charges', Decimal('0.00'), ),
            # ('shipping_city', ),
            # ('delivery_instructions', u''),
            # ('phone', u'1234567890'),
            # ('billing_address_2', u'balajinagar, s.g.palya,'),
            # ('shipping_state', u'KA'),
            # ('shipping_address_1', u'#8,2nd main,1st cross'),
            # ('shipping_address_2', u'balajinagar, s.g.palya,'),
            # ('billing_city', ),
            # ('shipping_zip', u'560029'),
            # ('balance_payable_by_payment_method', Decimal('388.00'), ),
            # ('billing_zip', u'560029'),
            # ('avail_credit', False),
            # ('shipping_country', u'India'),
            # ('billing_state', ),

            # prepare post params *************
            post_dict = {}

            post_dict["txnid"] = txnid

            post_dict["key"] = key
            post_dict["udf1"] = request.user.username
            post_dict["udf2"] = request.session.get("user_pref_pincode")
            post_dict["udf3"] = ""
            post_dict["udf4"] = ""
            post_dict["udf5"] = ""
            post_dict["udf6"] = ""
            post_dict["udf7"] = ""
            post_dict["udf8"] = ""
            post_dict["udf9"] = ""
            post_dict["udf10"] = ""
            post_dict["amount"] = amount

            post_dict["productinfo"] = productinfo
            post_dict["phone"] = phone
            post_dict["firstname"] = first_name

            post_dict["email"] = email

            post_dict["address1"] = address1
            post_dict["address2"] = address2
            post_dict["city"] = city
            post_dict["country"] = country
            post_dict["state"] = state
            post_dict["zipcode"] = zipcode

            post_dict["surl"] = success_url
            post_dict["furl"] = failure_url
            post_dict["service_provider"] = "payu_paisa"

            # hashing *********************
            hash_dict = dict(post_dict)
            hash_dict["key"] = key
            hash_dict["salt"] = salt

            # string_to_hash = HASH_SEQUENCE % hash_dict
            hash_sequence = payment_gateway_credential.get('hash_sequence')
            string_to_hash = hash_sequence % hash_dict
            string_to_hash = string_to_hash.encode('utf-8')
            # print HASH_SEQUENCE
            # print hash_dict
            # print(string_to_hash)

            hash_object = hashlib.sha512(string_to_hash)
            hex_dig = hash_object.hexdigest()
            # print(hex_dig)

            # add hash to post params ***********
            post_dict["hash"] = hex_dig

            # print post_dict

            template = loader.get_template('checkout/payment_gateway.html')
            context = {'post_dict': post_dict.items(
            ), 'payment_gateway_url': payment_gateway_url}
            response = template.render(context, request)
            # print response
            return HttpResponse(response)

            # return render(request, 'checkout/payment_gateway.html', { 'post_dict': post_dict.items(), 'payment_gateway_url': PAYMENT_GATEWAY_TEST_URL })
            # **********************************************************************

            
        elif form_dict["payment_method"] == "paytm_wallet":
            pay_method = OrderPayment.PAYTM
            payment_gateway_credential = get_payment_gateway_credential(request,pay_method)
          
            MERCHANT_KEY = payment_gateway_credential.get('merchant_key')
            MERCHANT_ID = payment_gateway_credential.get('merchant_id')
            CALLBACK_URL = payment_gateway_credential.get('callback_url')
            PAYTM_PAYMENT_GATEWAY_URL = payment_gateway_credential.get('payment_gateway_url')
            PAYTM_TRANSACTION_STATUS_URL = payment_gateway_credential.get('transaction_status_url')
            PAYTM_INDUSTRY_TYPE_ID = payment_gateway_credential.get('industry_type_id')
            PAYTM_WEBSITE = payment_gateway_credential.get('website')
            PAYTM_CHANNEL_ID = payment_gateway_credential.get('channel_id')


            txnid = transaction_id
            amount = form_dict["balance_payable_by_payment_method"]

            order_details = "products"

            first_name = form_dict["billing_name"]
            phone = form_dict["phone"]
            email = form_dict["email"]
            gst_no = form_dict["gst_no"]
            address1 = form_dict["billing_address_1"]
            address2 = form_dict["billing_address_2"]
            city = form_dict["billing_city_name"]
            state = form_dict["billing_state"]
            zipcode = form_dict["billing_zip"]

            # prepare post params *************
            # params : (MID, ORDER_ID, TXN_AMOUNT, CUST_ID, MOBILE_NO, EMAIL, INDUSTRY_TYPE_ID, WEBSITE, CHANNEL_ID,
            # REQUEST_TYPE, PAYMENT_MODE_ONLY, AUTH_MODE, PAYMENT_TYPE_ID, CARD_TYPE, BANK_CODE, PROMO_CAMP_ID,
            # ORDER_DETAILS, DOB, VERIFIED_BY, IS_USER_VERIFIED, ADDRESS_1, ADDRESS_2, CITY, STATE, PINCODE,
            # LOGIN_THEME, CALLBACK_URL, THEME)

            data_dict = {
                "MID": MERCHANT_ID,
                "ORDER_ID": txnid,
                "TXN_AMOUNT": amount,
                "ORDER_DETAILS": order_details,
                "CUST_ID": request.user.id,
                "MOBILE_NO": phone,
                "EMAIL": email,
                "GST_NO": gst_no,
                "ADDRESS_1": address1,
                "ADDRESS_2": address2,
                "CITY": city,
                "STATE": state,
                "PINCODE": zipcode,
                "INDUSTRY_TYPE_ID": PAYTM_INDUSTRY_TYPE_ID,
                "WEBSITE": PAYTM_WEBSITE,
                "CHANNEL_ID": PAYTM_CHANNEL_ID,
                "CALLBACK_URL": CALLBACK_URL,
            }
            param_dict = data_dict
            param_dict["CHECKSUMHASH"] = Checksum.generate_checksum(
                data_dict, MERCHANT_KEY)

            # return render(request, "checkout/paytm_payment_gateway.html",
            # {'paytmdict': param_dict})

            template = loader.get_template(
                'checkout/paytm_payment_gateway.html')
            context = {'paytmdict': param_dict,
                       'paytm_payment_gateway_url': PAYTM_PAYMENT_GATEWAY_URL}
            response = template.render(context, request)
            # print response
            return HttpResponse(response)
        else:
            # if payment_method == "cod":*****

            # order_number = response.get('order_number', 0)
            # error_message = response.get('message', '')
            if len(response) > 0:

                orders = []
                for result in response:
                    orders.append(result['order'])

                if 'order_number' not in request.session:
                    checkout2.send_order_notification(request, response)
                    # checkout2.OrderNotifyThread(request, response).start()
                    send_sms_response_for_orders(request, "success", orders)

                modified_response = []
                for result in response:
                    modified_response.append(
                        {'order_number': result['order_number'], })

                request.session['order_number'] = modified_response
                receipt_url = reverse('checkout_receipt')
                return HttpResponseRedirect(receipt_url)
            else:
                # error
                return render(request, 'checkout/error.html', locals())

    # if a GET (or any other method) we'll create a blank form
    else:
        initial_data_dict = {}
        initial_data_dict['coupon_code'] = coupon_code
        coupon_form = CheckoutCouponForm(initial=initial_data_dict)
        # udpate cart with user
        cart2.update_cart_with_user(request, cart_id)
        # coupon **********
        vendor_qs = Vendor.objects.filter(status='approved')
        vendor_dict = dict([(str(v.id), v) for v in vendor_qs])

        if cart_id:
            cart_items = cart2.get_cart_items_by_cartid(cart_id)
        else:
            cart_items = cart2.get_cart_items(request, cart_id)

        vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
        cart_total = cart2.get_vendor_carts_total(vendor_carts)
        if coupon_code:
            coupon = Coupon.objects.get(coupon_code=coupon_code)
            vendor_carts = cart.group_cart_by_vendor(cart_items, vendor_dict, coupon)

            cart_total_discount = decimal.Decimal(0)
            coupon_discount = decimal.Decimal(0)
            for v_cart in vendor_carts:
                cart_total_discount += v_cart.total
                coupon_discount += v_cart.coupon_discount_amount
    return render(request, template_name, locals())


# FORMS = [("address", CheckoutAddressForm),
#          ("shipping_charges", CheckoutShippingChargesForm),
#          ("paytype", CheckoutPaymentForm),
#          ("confirmation", CheckoutConfirmationForm)]

# TEMPLATES = {"address": "checkout/billingaddress.html",
#              "shipping_charges": "checkout/shipping.html",
#              "paytype": "checkout/paymentmethod.html",
#              "confirmation": "checkout/confirmation.html"}

def show_checkout_wizard(request):
    # company_profile = CompanyProfile.objects.first()
    if not request.user.is_authenticated:
        raise Exception("you need to be logged in to checkout !")

    # fetch user preferences
    user_profile = profile.retrieve(request)

    # udpate cart with user
    cart2.update_cart_with_user(request)
    # get cart
    carts = cart2.get_carts_for_checkout(request)

    initial = {
        'address': model_to_dict(user_profile),
        # 'shipping_charges':
        #     {
        #     'shipping_charges': carts.total_shipping_charges},

        # 'paytype':
        #     {
        #     'total': carts.total,
        #     'total_incl_cod_charges': carts.total_incl_cod_charges,
        #     'total_cash_on_delivery_charges': carts.total_cash_on_delivery_charges,
        #     'total_eligible_credit_amount': carts.total_eligible_credit_amount,
        #     'total_eligible_credit_amount_incl_cod_charges': carts.total_eligible_credit_amount_incl_cod_charges,
        #     'total_balance_payable': carts.total_balance_payable,
        #     'total_balance_payable_incl_cod_charges': carts.total_balance_payable_incl_cod_charges,
        # },
    }

    form = CheckoutWizard.as_view(FORMS, initial_dict=initial)
    return form(context=RequestContext(request), request=request)


def get_shipping_charges(request):
    postdata = request.POST.copy()
    delivery_option = postdata.get('delivery_option', None)
    print ("delivery_option is ", delivery_option)
    carts = cart2.get_carts_for_checkout(
        request, delivery_option_id=delivery_option)

    data = {}
    data['shipping_charges'] = str(carts.total_shipping_charges)
    data['success'] = True
    response = simplejson.dumps(data)

    return HttpResponse(response)


# def get_customer_credit(request):

#     postdata = request.POST.copy()
#     delivery_option= postdata.get('delivery_option', -1)
#     shipping_state= postdata.get('shipping_state', None)
#     avail_credit= postdata.get('avail_credit', None)
#     if not avail_credit:
#         avail_credit=False
#     if avail_credit == "true":
#         avail_credit=True
#     elif avail_credit == "false":
#         avail_credit=False
#     else:
#         avail_credit=False

#     print delivery_option
#     carts = cart2.get_carts_for_checkout(request, shipping_state=shipping_state, \
#         delivery_option_id=delivery_option, avail_credit =avail_credit)

#     data = {}
#     # data['shipping_charges'] = str(carts.total_shipping_charges)
#     data['availed_credit_amount'] = str(carts.total_availed_credit_amount)
#     data['balance_payable_by_payment_method'] = str(carts.total_balance_payable)
#     data['cash_on_delivery_charges'] = str(carts.total_cash_on_delivery_charges)
#     data['success'] = True
#     response = simplejson.dumps(data)

# return HttpResponse(response, content_type="application/json;
# charset=utf-8")


    

def get_cash_on_delivery_charges(request):
    postdata = request.POST.copy()
    shipping_address_id = postdata.get('shipping_address_id', None),
    shipaddr = ShipAddr(
        shipping_address_1 = postdata.get('shipping_address_1', None),
        shipping_city_name = postdata.get('shipping_city_name', None),
        shipping_state = postdata.get('shipping_state', None),
        shipping_country = postdata.get('shipping_country', None),
        shipping_zip = postdata.get('shipping_zip', None),
        shipping_address_id = shipping_address_id,
        shipping_address_2 = postdata.get('shipping_address_2', None),
        )
    useraddress_instance =  None
    if shipping_address_id:
        try:
            useraddress_instance = UserAddress.objects.get(id=shipping_address_id)
        except Exception as e:
            pass


    if useraddress_instance:
        if useraddress_instance.lat and useraddress_instance.lng:
            shipaddr.shipping_address_lat = useraddress_instance.lat
            shipaddr.shipping_address_lng = useraddress_instance.lng
        else:
            shipaddr_lat, shipaddr_lng = get_address_lat_lng(shipaddr)
            shipaddr.shipping_address_lat = shipaddr_lat
            shipaddr.shipping_address_lng = shipaddr_lng

    else:
        pass
        # change later
        # shipaddr_lat, shipaddr_lng = get_address_lat_lng(shipaddr)
        
        # shipaddr.shipping_address_lat = shipaddr_lat
        # shipaddr.shipping_address_lng = shipaddr_lng
    

 

    delivery_option = postdata.get('delivery_option', None)
    delivery_choice = postdata.get('delivery_choice', None)
    delivery_slot = postdata.get('delivery_slot', None)
    shipping_state = postdata.get('shipping_state', None)
    payment_method = postdata.get('payment_method', None)
    avail_credit = postdata.get('avail_credit', None)
    redeem_reward_points = postdata.get('redeem_reward_points', None)
    coupon_code = postdata.get('coupon_code', None)

    # print "get_cash_on_delivery_charges"
    # print postdata

    # print "coupon_code", coupon_code

    if avail_credit and avail_credit == "on":
        avail_credit = True
    else:
        avail_credit = False

    if redeem_reward_points and redeem_reward_points == "on":
        redeem_reward_points = True
    else:
        redeem_reward_points = False

    # if not avail_credit:
    #     avail_credit=False
    # if avail_credit == "true":
    #     avail_credit=True
    # elif avail_credit == "false":
    #     avail_credit=False
    # else:
    #     avail_credit=False

    # print delivery_option
    delivery_args = {
                    'svc_code_id':delivery_option,
                    'del_choice_id':delivery_choice,
                    'del_slot_id':delivery_slot,
                    'shipaddr_data':shipaddr

                }
    carts = cart2.get_carts_for_checkout(request, shipping_state=shipping_state,
                                         delivery_option_id=delivery_option, avail_credit=avail_credit,
                                         payment_method=payment_method,
                                         coupon_code=coupon_code, redeem_reward_points=redeem_reward_points,delivery_args=delivery_args)

    # print carts.__dict__

    data = {}
    # data['shipping_charges'] = str(carts.total_shipping_charges)
    data['availed_credit_amount'] = str(carts.total_availed_credit_amount)
    data['redeemed_reward_points'] = str(carts.total_redeemed_reward_points)
    data['balance_payable_by_payment_method'] = str(
        carts.total_balance_payable)
    data['cash_on_delivery_charges'] = str(
        carts.total_cash_on_delivery_charges)

    data['del_charge'] = str(carts.total_shipping_charges)
    data['total'] = str(carts.total)
    data['del_error'] = carts.error_line
    data['success'] = True
    if settings.USE_ONLY_STORE_CREDIT and avail_credit and carts.total_balance_payable > 0:
        data['success'] = False
        data['del_error'] = "Can not place an order because of insufficient credit balance..!!!"
    else:
        data['del_error'] = ''
    response = simplejson.dumps(data)

    return HttpResponse(response)


# @login_required
@csrf_exempt
def paytm_payment_gateway_response(request, template_name="checkout/paytm_gateway_response.html"):
    # success response *****************
    # ORDERID = lNEP01
    # STATUS = TXN_SUCCESS
    # GATEWAYNAME = WALLET
    # RESPCODE = 01
    # TXNDATE = 2018-03-07 13:42:22.0
    # TXNID = 70000704898
    # BANKTXNID = 1076526
    # BANKNAME =
    # PAYMENTMODE = PPI
    # MID = amitgo59443067266036
    # CURRENCY = INR
    # RESPMSG = Txn Successful.
    # TXNAMOUNT = 1000.00

    # failure response *****************
    # STATUS = TXN_FAILURE
    # ORDERID = 8ClzXM
    # RESPCODE = 14112
    # TXNID = 70000703930
    # MID = amitgo59443067266036
    # RESPMSG = Looks like you cancelled the payment. You can try again now or if you faced any issues in completing
    # the payment, please contact us
    # TXNAMOUNT = 1000.00

    if request.method == "POST":
        pay_method = OrderPayment.PAYTM
        payment_gateway_credential = get_payment_gateway_credential(request,pay_method)
          
        MERCHANT_KEY = payment_gateway_credential.get('merchant_key')
        # MERCHANT_KEY = settings.PAYTM_MERCHANT_KEY
        data_dict = {}
        for key in request.POST:
            data_dict[key] = request.POST[key]
        # verify = False
        verify = Checksum.verify_checksum(
            data_dict, MERCHANT_KEY, data_dict['CHECKSUMHASH'])

        data_obj = {'user': request.user,
                    'transaction_id': data_dict['ORDERID'],
                    'status': data_dict['STATUS'],
                    'respcode': data_dict['RESPCODE'],
                    'txnid': data_dict['TXNID'],
                    'mid': data_dict['MID'],
                    'respmsg': data_dict['RESPMSG'],
                    'txnamount': data_dict['TXNAMOUNT']
                    }

        if data_obj['status'] == "TXN_SUCCESS" and str(data_obj['respcode']) == "01":
            # data_obj['txndate'] = data_dict['TXNDATE']
            data_obj['banktxnid'] = data_dict['BANKTXNID']
            data_obj['bankname'] = data_dict['BANKNAME']
            data_obj['paymentmode'] = data_dict['PAYMENTMODE']
            data_obj['currency'] = data_dict['CURRENCY']
            data_obj['gatewayname'] = data_dict['GATEWAYNAME']

        if verify:
            paytm_instance = None
            is_repeating = False

            if data_obj['transaction_id']:

                # fetch orders related to payment transaction***
                orders = Order.objects.filter(
                    transaction_id=data_obj['transaction_id'])

                checkout_order_list = []
                data = []
                try:
                    paytm_instance = PaytmPaymentHistory.objects.get(
                        transaction_id=data_obj['transaction_id'])
                    is_repeating = True
                except PayuMoneyPaymentHistory.DoesNotExist:
                    with transaction.atomic():
                        paytm_instance = PaytmPaymentHistory.objects.create(
                            **data_obj)
                        payment_dict = {
                            'payment_method':OrderPayment.PAYTM,
                            'online_pay_type':None,
                            'transaction_id':data_obj['transaction_id'],
                            'status':data_obj['status'],
                            'payment_gateway_ref_id':data_obj['txnid'],
                            'payment_gateway_status':data_obj['status'],
                            'payment_gateway_err_code':None,
                            'payment_gateway_err_description':None,
                            'payment_gateway_tx_ts':data_obj['txnid'],
                            'payment_gateway_attrs':data_obj,
                        }
                        for order in orders:
                            order.paytm_payment_status = data_obj['status']
                            order.paytm_payment_txnid = data_obj['txnid']
                            order.paytm_payment_merchant_id = data_obj['mid']
                            order.paytm_payment_respmsg = data_obj['respmsg']

                            if data_obj['status'] == "TXN_SUCCESS" and str(data_obj['respcode']) == "01":
                                order.is_paytm_payment_done = True
                                order.paytm_payment_banktxnid = data_obj[
                                    'banktxnid']
                                order.paytm_payment_bankname = data_obj[
                                    'bankname']
                                order.paytm_payment_respcode = data_obj[
                                    'respcode']
                                order.paytm_payment_paymentmode = data_obj[
                                    'paymentmode']
                                order.paytm_payment_gatewayname = data_obj[
                                    'gatewayname']

                                checkout_order_list.append(
                                    {'order_number': order.id, })

                            else:
                                # need to log here
                                order.is_paytm_payment_done = False
                                order.status = Order.CANCELLED

                            order.save()
                            order_payment = OrderPayment.objects.create(order=order,**payment_dict)
                            data.append({'order': order, })

                    if data_obj['status'] == "success" and str(data_obj['respcode']) == "01":
                        checkout2.send_order_notification(
                            request, checkout_order_list)
                        # checkout2.OrderNotifyThread(request, checkout_order_list).start()

                        send_sms_response_for_orders(
                            request, "success", orders)
                        print(
                            "Payment is successful. Your order is placed. Now I can Empty the cart ")
                        cart2.empty_cart(request)
                    else:
                        send_sms_response_for_orders(request, "cancel", orders)

                template = loader.get_template(template_name)
                context = {'post_dict': request.POST.items(), 'data': data, 'status': data_obj['status'],
                           'respcode': str(data_obj['respcode']), 'respmsg': data_obj['respmsg'], }
                response = template.render(context, request)
                # print response
                return HttpResponse(response)

            else:
                if not is_repeating and data_obj['status'] != "success" and str(data_obj['respcode']) != "01":
                    if data_obj['transaction_id']:
                        # fetch orders related to payment transaction***
                        orders = Order.objects.filter(
                            transaction_id=data_obj['transaction_id'])
                        send_sms_response_for_orders(request, "cancel", orders)
                    else:
                        send_sms_response_for_orders(request, "failure", [])

                # need to log here
                message = "There was a error while doing payment !"
                template = loader.get_template(template_name)
                context = {'post_dict': request.POST.items(), 'message': message, 'status': data_obj['status'],
                           'respcode': str(data_obj['respcode']), 'respmsg': data_obj['respmsg'], }
                response = template.render(context, request)
                return HttpResponse(response)

        else:
            if data_obj['status'] != "success" and str(data_obj['respcode']) != "01":
                send_sms_response_for_orders(request, "failure", [])

            # need to log here
            message = "Hash did not match !"
            template = loader.get_template(template_name)
            context = {'post_dict': request.POST.items(), 'message': message, 'status': data_obj['status'],
                       'respcode': str(data_obj['respcode']), 'respmsg': data_obj['respmsg'], }
            response = template.render(context, request)
            return HttpResponse(response)
    return HttpResponse(status=400)

# # @login_required
# def home(request):
#     return HttpResponse("<html><a href='" + settings.HOST_URL + "/checkout/payment'>PayNow</html>")
#
#
# # @login_required
# def paytm_payment(request):
#     MERCHANT_KEY = settings.PAYTM_MERCHANT_KEY
#     MERCHANT_ID = settings.PAYTM_MERCHANT_ID
#     get_lang = "/" + get_language() if get_language() else ''
#     CALLBACK_URL = settings.PAYTM_CALLBACK_URL
#     # Generating unique temporary ids
#     order_id = Checksum.__id_generator__()
#
#     # bill_amount = request.GET.get("bill_amount")
#     bill_amount = "1000"
#     if bill_amount:
#         data_dict = {
#             'MID': MERCHANT_ID,
#             'ORDER_ID': order_id,
#             'TXN_AMOUNT': bill_amount,
#             'CUST_ID': 'manjunath22691@gmail.com',
#             'INDUSTRY_TYPE_ID': 'Retail',
#             'WEBSITE': settings.PAYTM_WEBSITE,
#             'CHANNEL_ID': 'WEB',
#             'CALLBACK_URL': CALLBACK_URL,
#         }
#         param_dict = data_dict
#         param_dict['CHECKSUMHASH'] = Checksum.generate_checksum(data_dict, MERCHANT_KEY)
#         return render(request, "checkout/paytm_payment_gateway.html", {'paytmdict': param_dict})
#     return HttpResponse("Bill Amount Could not find. ?bill_amount=10")

def get_pending_reward_points(request, order_items):
    user_category = None
    user=request.user
    prof=UserProfile.objects.get(user=user)
    user_category=prof.customer_cat
    products_in_cust_cat_reward_dict = {}
    total_reward_points = 0
    if user_category:
        products_in_cust_cat = CustomerCategoryRewardPoint.objects.filter(customer_category=user_category).select_related('vendor_product')
        for prd in products_in_cust_cat:
            products_in_cust_cat_reward_dict[prd.vendor_product.id]=prd.reward_points
    available_reward_points = decimal.Decimal(0)
    for order_item in order_items:
        vp_id = int(order_item.vendor_product.id)
        p_reward_point = get_product_reward_points(request.user, order_item.vendor_product)

        # p_reward_point = order_item.vendor_product.get_product_reward_point()
        if vp_id in products_in_cust_cat_reward_dict.keys():
            p_reward_point = products_in_cust_cat_reward_dict[vp_id]

        earned_reward_points = p_reward_point * order_item.quantity
        available_reward_points += int(earned_reward_points)
    return available_reward_points




@csrf_exempt
def paypal_payment_gateway_response(request):
    # print("you called me right??")
    checkout_dict = {}
    vendor_qs = Vendor.objects.filter(status='approved')
    vendor_dict = dict([(str(v.id), v) for v in vendor_qs])
    ecomm_country = settings.ECOMM_COUNTRY
    shipping_state = None
    payment_method = None
    redeem_reward_points = None
    avail_credit = False
    # del_choice_id = request.session.get('del_choice_id')
    # del_slot_id = request.session.get('del_slot_id')
    # print(del_choice_id, del_slot_id, "del_choice_id-del_slot_id")
    userprofile_ins = None
    if request.user.is_authenticated:
        user = request.user
        userprofile_ins = UserProfile.objects.get(user__username=user)

    postdata=request.POST.get('data')
    data = json.loads(postdata)
    used_buy_now_option = False
    cart_id = data.get('cart_id',None)
    if cart_id:
        used_buy_now_option = True

    # transaction_id = data.get('transaction_id', None)
    authorization_id = data.get('authorizationID', None)
    paypal_orderid = data.get('orderID', None)
    paypal_data = data.get('authorization', None)
    # print(paypal_data,'paypal_data')
    form_dict = {}
    response = {}

    coupon_code = data.get('coupon_code', None)
    delivery_option = data.get('delivery_option', '')
    delivery_type = data.get('delivery_type', '')
    delivery_slot = data.get('delivery_slot', '')
    delivery_args = {
                    'svc_code_id':delivery_option,
                    'del_choice_id':delivery_type,
                    'del_slot_id':delivery_slot,
                }
    # print("delivery_args",delivery_args)
    delivery_option_percent = None
    delivery_option_title = None
    carrier_code = None
    service_code = None
    package_code = None
    if str(delivery_option) == '-1' or str(delivery_option) == '-2' :
        form_dict['delivery_option'] = None
        delivery_option_title= str(delivery_option)
        delivery_option= str(delivery_option)
        
    else:
        form_dict['delivery_option'] = delivery_option

    if cart_id:
        carts = cart2.get_carts_for_checkout(request, shipping_state=shipping_state, delivery_option_id=delivery_option, avail_credit=avail_credit, payment_method=payment_method,cart_id=cart_id, coupon_code=coupon_code, redeem_reward_points=redeem_reward_points, delivery_args=delivery_args)
    else:
        carts = cart2.get_carts_for_checkout(request, shipping_state=shipping_state, delivery_option_id=delivery_option, avail_credit=avail_credit, payment_method=payment_method, coupon_code=coupon_code, redeem_reward_points=redeem_reward_points, delivery_args=delivery_args)
        # del_opt = delivery_option.split("-")
        # delivery_option_percent = int(del_opt[2])
        # delivery_option_title = del_opt[1]
        # carrier_code = del_opt[0]
        # service_code = del_opt[1]

    order = None
    checkout_order_dict ={}
    order_items = []
    form_dict.update({
        'delivery_option_title':delivery_option_title,
        'delivery_option_percent':delivery_option_percent,
        'avail_credit':avail_credit,
        'coupon_code':coupon_code,
        'redeem_reward_points':redeem_reward_points,
        'carrier_code':carrier_code,
        'service_code':service_code,
        'package_code':package_code,
        })

    if paypal_data:

        payer = paypal_data.get('payer',None)
        payer_name = payer.get('name','')
        status = None
        billing_name = None
        if payer_name:
            name = payer_name.get('given_name','')
            surname = payer_name.get('surname','')
            billing_name ='%s %s' %(name,surname)

        billing_address = payer.get('address','')
        purchase_units = paypal_data.get('purchase_units',[])
        shipping = None
        shipping_address = None
        shipping_name = None
        paypal_payment = None
        payee = None
        paypal_order_url = None

        for purchase in purchase_units:
            shipping = purchase.get('shipping',None)
            paypal_payment = purchase.get('payments',None)
            payee = purchase.get('payee',None)

        if shipping:
            shipping_address = shipping.get('address','')
            shipping_name = shipping.get('name','')


        if shipping_name:
            form_dict.update({
            'shipping_name':shipping_name.get('full_name',''),
            })
        if shipping_address:
            form_dict.update({
            'shipping_address_1':shipping_address.get('address_line_1',''),
            'shipping_address_2':shipping_address.get('address_line_2',''),
            'shipping_city_name':shipping_address.get('admin_area_2',''),
            'shipping_state_name':shipping_address.get('admin_area_1',''),
            'shipping_county':shipping_address.get('admin_area_1',''),
            'shipping_country':shipping_address.get('country_code',''),
            'shipping_zip':shipping_address.get('postal_code',''),
            })
        if billing_name:
            form_dict.update({
            'billing_name':billing_name,
            })

        if billing_address:
            form_dict.update({
            # 'billing_name':billing_name,
            'billing_address_1':billing_address.get('address_line_1',''),
            'billing_address_2':billing_address.get('address_line_2',''),
            'billing_city_name':billing_address.get('admin_area_2',''),
            'billing_state_name':billing_address.get('admin_area_1',''),
            'billing_county':billing_address.get('admin_area_1',''),
            'billing_country':billing_address.get('country_code',''),
            'billing_zip':billing_address.get('postal_code',''),
            })

        for link in paypal_data.get('links',[]):
            if link.get('rel') == 'self':
                paypal_order_url = link.get('href') 

        form_dict.update({
        'payment_method':Order.PAYPAL_CHECKOUT,
        'status' :Order.DRAFT,
        'used_buy_now_option' :used_buy_now_option,
        'paypal_auth_id':authorization_id,
        'paypal_order_id':paypal_orderid,
        'paypal_order_url':paypal_order_url,
        })
        

        payer_number = None
        payer_id = None
        email_address = None
        refund_url = None
        update_url = None 
        payment_gateway_ref_id = None
        payment_gateway_status = None

        payer_phone = payer.get('phone')
        if payer_phone:
            phone_number = payer_phone.get('phone_number')
            payer_number = phone_number.get('national_number','')

        if payer:
            payer.get('payer_id',None)
            payer.get('email_address','')

        if userprofile_ins:
            form_dict.update({
            'email':userprofile_ins.email,
            'phone':userprofile_ins.phone,
            'shipping_phone_no':userprofile_ins.phone,
            })
        else:
            if payer_number:
                 form_dict.update({
                    'phone':payer_number,
                    'shipping_phone_no':payer_number,
                    })
            if payer:
                 form_dict.update({
                    'email':payer.get('email_address',''),
                    })

        
        order_number = None
        # same payment transaction_id for all orders in same  cart***
        try:
            transaction_id = uuid.uuid1()
            for c in carts.vendor_carts:
                order, order_items = checkout2.create_order_2(request, form_dict, transaction_id, c)
                order_number = order.id
                checkout_order_dict.update({'status':1,'order_number': order.id, 'message': '', 'transaction_id': str(transaction_id) })
                response.update({'status':1,"message":"Your order needs confirmation"})
        except NoStockError as e2:
            print(e2)
            logger.exception("error while processing order.",(e2))
            err = "Unable to checkout. Product -{0} does not have sufficient stock.".format(e2)
            checkout_order_dict.update({'status':0,'error':err,'type':'nostock'})
            # return render(request, 'checkout/payment_gateway_failure.html', locals())

        except Exception as e:
            logger.exception("error while processing order.",e)
            print(e)
            checkout_order_dict.update({'status':0,'error':e})
            # return render(request, 'checkout/payment_gateway_failure.html', locals())

    

    else:
        checkout_order_dict.update({'status':0,"message":"Your order needs confirmation"})
        logger.exception("Unable to Place Order")

    return HttpResponse(json.dumps(checkout_order_dict), content_type='application/json')


def validate_address(request,postcode,transaction_id):
    orders = Order.objects.filter(transaction_id=transaction_id)
    zipcode = []
    vendors = []
    for order in orders:
        if not order.vendor.all_postcode:
            vendors.append(order.vendor.id)
        else:
            zipcode.append(True)

    if vendors:
        postcodes_split = str(postcode).split(" ")
        outcode = postcodes_split[0]
        for vendor in vendors:
            postcode_qs = VendorZipCode.objects.filter(vendor__id=vendor,outward_code__iexact=outcode)
            if postcode_qs:
                zipcode.append(True)
            else:
                zipcode.append(False)


    return zipcode

def paypal_confirmation(request,template_name='checkout/paypal_confirmation.html'):
    transaction_id = request.GET.get('transaction_id', '')
    orders = Order.objects.filter(transaction_id=transaction_id,status=Order.DRAFT)
    # vendors = []
    shipping_zip = None
    shipping_phone_no = None
    shipping_addr_qs = None
    billimg_addr_qs = None
    is_servicable_postcode = False
    user_address_default = None
    ecomm_country = settings.ECOMM_COUNTRY
    grand_total = decimal.Decimal(0)
    total_shipping_charges = decimal.Decimal('0.00')
    order_sub_total = decimal.Decimal('0.00')
    total_coupon_discount_amount = decimal.Decimal('0.00')
    initial_data_dict = {}

    if request.user.is_authenticated:
        user_profile = profile.retrieve(request)
        user = request.user
        user_address_default = UserAddress.objects.filter(
            user_name__user__username=user,set_default_address=True)
        if user_address_default:
            shipping_addr_qs = UserAddress.objects.filter(
            user_name__user__username=user,address_type='shipping_information',set_default_address=True)

            billimg_addr_qs = UserAddress.objects.filter(
            user_name__user__username=user,address_type='billing_information')

    for order in orders:
        initial_data_dict.update({
        'shipping_name':order.shipping_name,
        'shipping_phone_no':order.shipping_phone_no,
        'shipping_address_1':order.shipping_address_1,
        'shipping_address_2':order.shipping_address_2,
        'shipping_city_name':order.shipping_city_name,
        'shipping_state_name':order.shipping_state_name,
        'shipping_county':order.shipping_county,
        'shipping_country':order.shipping_country,
        'shipping_zip':order.shipping_zip,
        })

        grand_total +=order.order_total 
        total_shipping_charges +=order.shipping_charges 
        total_coupon_discount_amount +=order.coupon_discount_amount 
        order_sub_total +=order.order_total 
        shipping_phone_no = order.shipping_phone_no
        if order.shipping_zip:
            shipping_zip = order.shipping_zip

    order_sub_total = round_decimal(order_sub_total - total_shipping_charges)
    if shipping_zip:
        zipcode = validate_address(request,shipping_zip,transaction_id)
        if False in zipcode:
            is_servicable_postcode = False
        else:
            is_servicable_postcode = True

    if request.method == 'POST':
        address_form = PaypalAddressForm(request.POST,order=orders)
        if address_form.is_valid():
            with transaction.atomic():
                shipping_address_id = address_form.cleaned_data.pop('shipping_address_id')
                phone_number = address_form.cleaned_data.get('shipping_phone_no')
                orders = Order.objects.filter(transaction_id=transaction_id).update(phone=phone_number,**address_form.cleaned_data)
            base_url = reverse('paypal_confirmation')  
            query_string =  urllib.parse.urlencode({'transaction_id': transaction_id})  
            url = '{}?{}'.format(base_url, query_string)  
            return redirect(url) 
    else:
        address_form = PaypalAddressForm(initial=initial_data_dict,order=orders)
    
    template = loader.get_template('checkout/paypal_confirmation.html')
    context = {'address_form':address_form,'transaction_id':transaction_id,'orders':orders,'shipping_phone_no':shipping_phone_no,'ecomm_country':ecomm_country,'user_address_default':user_address_default,'is_servicable_postcode':is_servicable_postcode,'shipping_addresses':shipping_addr_qs,'grand_total':grand_total,
    'order_sub_total':order_sub_total,'total_coupon_discount_amount':total_coupon_discount_amount,'total_shipping_charges':total_shipping_charges,'billing_addresses':billimg_addr_qs}
    response = template.render(context, request)

    return HttpResponse(response)


def save_address_to_user(request,order):
    user_profile = None
    if request.user.is_authenticated:
        try:
            user_profile = UserProfile.objects.get(user=request.user)
        except UserProfile.DoesNotExist:
            logger.exception('UserProfile Does not Exist')
        # if user_profile:
        user_adress = UserAddress()
        user_adress.user_name = user_profile
        user_adress.address_type ='shipping_information'
        user_adress.name = order.shipping_name
        if order.shipping_phone_no:
            user_adress.phone_no = order.shipping_phone_no
        user_adress.address_1 = order.shipping_address_1
        user_adress.address_2 = order.shipping_address_2
        user_adress.city = order.shipping_city_name
        user_adress.county = order.shipping_county
        user_adress.country = order.shipping_country
        user_adress.pincode = order.shipping_zip
        user_adress.city_name = order.shipping_city_name
        # user_adress.set_default_address = True
        user_adress.save()

        billing_adress = UserAddress()

        billing_adress.user_name = user_profile
        billing_adress.address_type ='billing_information'
        billing_adress.name = order.billing_name
        if order.billing_phone_no:
            billing_adress.phone_no = order.billing_phone_no
        billing_adress.address_1 = order.billing_address_1
        billing_adress.address_2 = order.billing_address_2
        billing_adress.city = order.billing_city_name
        billing_adress.county = order.billing_county
        billing_adress.country = order.billing_country
        billing_adress.pincode = order.billing_zip
        billing_adress.city_name = order.billing_city_name
        # billing_adress.set_default_address = True
        billing_adress.save()

   
    return user_profile

import requests

# def paypal_update_order_items(request,orders,paypal_currency,cid,secret,headers,reference_id,update_url):
#     paypal_items = []
#     paypal_order_id = None
#     item_total =  decimal.Decimal(0)
#     shipping_charges =  decimal.Decimal(0)
#     grand_total = decimal.Decimal(0)
#     shipping_address = {}
#     for order in  orders:
#         paypal_order_id = order.paypal_order_id
#         grand_total += order.order_total
#         shipping_charges += order.shipping_charges
#         shipping_address.update( {
#               "address_line_1": order.shipping_address_1,
#               "address_line_2": order.shipping_address_2,
#               "admin_area_2":order.shipping_city_name,
#               "admin_area_1":order.shipping_county,
#               "postal_code": order.shipping_zip,
#               "country_code":order.shipping_country
#             })
#     #     for item in order.order_items.all():
#     #         item_total +=item.item_total
#     #         paypal_items.append({'name':item.vendor_product.product.title, 'quantity':item.quantity, 'unit_amount':{'currency_code':paypal_currency, 'value':str(item.item_total)}})

#     # total_amount ={
#     #     'currency_code': paypal_currency,
#     #     'value':str(grand_total),
#     #     'breakdown': {
#     #     'item_total': {'currency_code':paypal_currency, 'value':str(item_total)},
#     #     'shipping': {'currency_code':paypal_currency, 'value':str(shipping_charges)}
#     #     }
#     #     }

#     operation = "replace"
#     address_path = "/purchase_units/@reference_id=='{}'/shipping/address".format(reference_id)
#     # item_path = "/purchase_units/@reference_id=='{}'/items".format(reference_id)
#     # amount_path = "/purchase_units/@reference_id=='{}'/amount".format(reference_id)
    
#     # purchase_unit =[ {
#     #     "op": "replace",
#     #     "path": "/purchase_units/@reference_id=='default'/shipping/address",
#     #     "value": {
#     #       "address_line_1": "123 Townsend St",
#     #       "address_line_2": "Floor 6",
#     #       "admin_area_2": "San Francisco",
#     #       "admin_area_1": "CA",
#     #       "postal_code": "94107",
#     #       "country_code": "US"
#     #     }
#     #       }
#      # {
#      #    "op": operation,
#      #    "path": item_path,
#      #    "value": paypal_items
#      #      },
#      #        {
#      #        "op": operation,
#      #        "path": amount_path,
#      #        "value": total_amount
#      #      }
#     # ]

#     purchase_unit = [
#         {
#         "op": operation,
#         "path": address_path,
#         "value": shipping_address
#           }
#         ]
#     paypal_data = json.dumps(purchase_unit)

#     print(paypal_data,'asddfffff---')
#     if update_url:
#         print(update_url,'-----=======')
#         paypal_update = requests.patch(update_url, auth=(cid, secret), headers=headers,data=paypal_data)
#         print(paypal_update.json())

def get_checkout_vendors(request,orders):
    is_single_vendor_checkout = False
    current_vendor = None
    vendors = []
    for ordr in orders:
        if ordr.vendor not in vendors:
            vendors.append(ordr.vendor)

    if len(vendors) == 1:
        is_single_vendor_checkout = True
        current_vendor = vendors[0].id
    else:
        is_single_vendor_checkout = False

    return is_single_vendor_checkout, current_vendor

# @login_required
@csrf_exempt
def paypal_payment_complete(request):
    response = {}
    if request.method == 'POST':
        postdata=request.POST.get('data')
        data = json.loads(postdata)
        transaction_id = data.get('transaction_id', None)
        save_address = data.get('address', None)

        headers = {
          'Content-Type': 'application/json',
        }

        if transaction_id:
            orders = Order.objects.filter(transaction_id=transaction_id)
            order = None
            checkout_order_list = []
            grand_total = decimal.Decimal(0)
            for ordr in orders:
                grand_total += ordr.order_total 
                order = ordr
                checkout_order_list.append({'order_number': order.id, 'message': '', 'transaction_id': transaction_id, 'order': order})

            credentials = {}
            is_single_vendor_checkout,current_vendor=get_checkout_vendors(request,orders)
            if is_single_vendor_checkout:
                credentials= get_payment_gateway_credential(request,OrderPayment.PAYPAL,current_vendor)
            else:
                credentials= get_payment_gateway_credential(request,OrderPayment.PAYPAL)

            cid = credentials.get('client_id')
            secret = credentials.get('client_secret')
            currency = credentials.get('currency')
            is_platform = credentials.get('is_platform')
            capture_amount= json.dumps({
                  "amount": {
                    "currency_code": currency,
                    "value": str(grand_total)
                  },
                  "final_capture": True
                })
            # print(capture_amount,'capture_amount')
            if cid and secret and order:
                if save_address:
                    prof = save_address_to_user(request,order)
                self_get = order.paypal_order_url
                try:
                    paypal_auth = requests.get(self_get, auth=(cid, secret), headers=headers)
                    if paypal_auth.status_code==200:
                        paypal_auth = paypal_auth.json()
                        purchase_units = paypal_auth.get('purchase_units',[])
                        links = []
                        capture_url = None
                        void_url = None
                        reauthorize_url = None
                        update_url = None
                        amount = None
                        reference_id = None
                        for purchase in purchase_units:
                            payments = purchase.get('payments',None)
                            reference_id = purchase.get('reference_id',None)
                            amount = purchase.get('amount',None)
                            if payments:
                                authorizations = payments.get('authorizations',[])
                                for auth in authorizations:
                                    links = auth.get('links',[])

                        for link in links:
                            if link.get('rel') == 'capture':
                                capture_url = link.get('href',None)
                            if link.get('rel') == 'void':
                                void_url = link.get('href',None)
                            if link.get('rel') == 'reauthorize':
                                reauthorize_url = link.get('href',None)
                            if link.get('rel') == 'up':
                                update_url = link.get('href',None)

                        # old_order_total = amount.get('value',None)
                        # print(type(old_order_total),type(grand_total),old_order_total,grand_total)
                        # if update_url:
                        #     paypal_update_order_items(request,orders,currency,cid,secret,headers,reference_id,update_url)
                        # raise Exception('asdf123')
                        
                        if capture_url:
                            capture_response = None
                            try:
                                capture_response = requests.post(capture_url, auth=(cid, secret), headers=headers,data=capture_amount)
                            except Exception as e2:
                                print(e2)
                                logger.exception("Unable to capture Payment -",e2)
                            # print(capture_response.json(),)
                            if capture_response:
                                status_code = capture_response.status_code
                                capture = capture_response.json()
                                status = capture.get('status',None)
                                payment_dict = {}
                                payment_dict.update({
                                    'payment_method':OrderPayment.PAYPAL,
                                    'online_pay_type':None,
                                    'transaction_id':transaction_id,
                                    })

                                # print(status_code,'status_code')
                                if status and status_code == 201:
                                    refund_url = None
                                    for link in capture.get('links',[]):
                                        if link.get('rel') == 'refund':
                                            refund_url = link.get('href',None)

                                    payment_dict.update({
                                        'status':status,
                                        'payment_gateway_ref_id':capture.get('id',None),
                                        'payment_gateway_status':status,
                                        'payment_gateway_err_code':None,
                                        'payment_gateway_err_description':None,
                                        'payment_gateway_tx_ts':None,
                                        'payment_gateway_attrs':{
                                            'status':capture.get('status',None),
                                            'payer_id':capture.get('id',None),
                                            'capture_url':capture_url,
                                            'void_url':void_url,
                                            'reauthorize_url':reauthorize_url,
                                            'links':capture.get('links',[]),
                                        },
                                    })
                                    for ordr in orders:
                                        ord_payment = OrderPayment.objects.create(order=ordr,**payment_dict)
                                    
                                    if status == "COMPLETED":
                                        update_orders = Order.objects.filter(transaction_id=transaction_id).update(status=Order.SUBMITTED,paypal_refund_url=refund_url,payment_is_platform_level=is_platform)
                                        if not order.used_buy_now_option:
                                            print("Payment is successful. Your order is placed. Now I can Empty the cart ")
                                            cart2.empty_cart(request)
                                        else:
                                            print("Payment is successful. Your order is placed.")

                                        checkout2.send_order_notification(request, checkout_order_list)
                                        # send_sms_response_for_orders(request, "success", orders)
                                        response.update({'status':1,"message":"Your order is placed"})

                                else:
                                    payment_dict.update({
                                        'status':"FAILED",
                                        'payment_gateway_ref_id':None,
                                        'payment_gateway_status':None,
                                        'payment_gateway_err_code':capture.get('name',''),
                                        'payment_gateway_err_description':capture.get('details',None),
                                        'payment_gateway_tx_ts':None,
                                        'payment_gateway_attrs':capture
                                    })

                                    # for ordr in orders:
                                    #     ord_payment = OrderPayment.objects.create(order=ordr,**payment_dict)
                                    response.update({'status':0,"message":"Unable to Complete the Payment"})
                                    
                except Exception as e:
                    response.update({'status':0,"message":"Unable to place order"})
                    logger.exception("Unable to capture Payment -",e)
                    print(e)
            else:
                response.update({'status':0,"message":"Unable to place order"})
                logger.exception("Paypal Payment Gateway Params Client Secret and Client Id Not Setup")

        else:
            response.update({'status':0,"message":"Unable to place order"})
            logger.exception("Unable to Place Order")

    return HttpResponse(json.dumps(response), content_type='application/json')




def paypal_payment_gateway_success(request,template_name='checkout/paypal_payment_complete.html'):
    transaction_id = request.GET.get('transaction_id', '')
    # print(transaction_id,'skkkkkakak')
    data = Order.objects.filter(transaction_id=transaction_id)
    order_thank_you= make_order_thank_you()
    status = "success"
    if len(data) <= 1:
        order_id = None
        for ordr in data:
            order_id = ordr.id
        base_url = reverse('account_order_details')  
        query_string =  urllib.parse.urlencode({'orderId': order_id,'ord':True})  
        url = '{}?{}'.format(base_url, query_string)  
        return redirect(url)  
        
    else:
        return render(request,template_name,locals())

# @login_required
def paypal_payment_gateway_cancel(request,template_name='checkout/payment_gateway_cancel.html'):
    message = "Payment Cancelled"
    return render(request,template_name,locals())


# @login_required
@csrf_exempt
def paypal_payment_gateway_failure(request,template_name='checkout/payment_gateway_failure.html'):
    error = request.POST.get('error', '')
    err_type = request.GET.get('type', '')
    status="FAILED"
    if err_type == 'nostock':
        message = "Some product in your basket does not have enough to place order."
    else:
        message = "There was a error while doing Payment, Try After Some time"
    print(error)
    logger.exception(error)
    return render(request,template_name,locals())



def checkout_address_delete(request,address_id):
    UserAddress.objects.filter(id=address_id).delete()
    transaction_id = request.GET.get('transaction_id')
    base_url = reverse('paypal_confirmation')  
    query_string =  urllib.parse.urlencode({'transaction_id': transaction_id})  
    url = '{}?{}'.format(base_url, query_string)  
    
    return redirect(url)


def checkout_order_delete(request,order_id):
    order = Order.objects.get(id=order_id)
    transaction_id = order.transaction_id
    Order.objects.filter(id=order_id).delete()
    base_url = reverse('paypal_confirmation')  
    query_string =  urllib.parse.urlencode({'transaction_id': transaction_id})  
    url = '{}?{}'.format(base_url, query_string)  
    
    return redirect(url)


@login_required
def checkout_address_update(request, address_id,transaction_id, template_name="checkout/checkout_address_update.html"):
    user_profile = profile.retrieve(request)
    user = request.user
    user_addressess = UserAddress.objects.get(id=address_id)
    initial={'user' : user}
    base_url = reverse('paypal_confirmation')  
    query_string =  urllib.parse.urlencode({'transaction_id': transaction_id})  
    url = '{}?{}'.format(base_url, query_string)
    orders = Order.objects.filter(transaction_id=transaction_id)
    if request.method == 'POST':
        address_form = PaypalCheckoutEditAddressForm(request.POST,instance=user_addressess,order=orders)
        if address_form.is_valid():
            with transaction.atomic():
                address_form.save()
                form_dict={
                    'shipping_name':address_form.cleaned_data.get('name'),
                    'shipping_phone_no':address_form.cleaned_data.get('phone_no'),
                    'shipping_address_1':address_form.cleaned_data.get('address_1'),
                    'shipping_address_2':address_form.cleaned_data.get('address_2'),
                    'shipping_city_name':address_form.cleaned_data.get('city_name'),
                    'shipping_state_name':address_form.cleaned_data.get('county'),
                    'shipping_county':address_form.cleaned_data.get('county'),
                    'shipping_country':address_form.cleaned_data.get('country'),
                    'shipping_zip':address_form.cleaned_data.get('pincode'),
                    }
                orders = Order.objects.filter(transaction_id=transaction_id).update(**form_dict)
                
            return redirect(url)
    else:
        address_form = PaypalCheckoutEditAddressForm(initial=initial,instance=user_addressess,order=orders)
    context = {
        'address_form':address_form,
        'address_id':address_id,
        'cancel_url':url,
        'title':"Update",

    }
    return render(request, template_name, context)

@login_required
def checkout_address_add(request, transaction_id, template_name="checkout/checkout_address_update.html"):
    user_profile = profile.retrieve(request)
    user = request.user
    # user_addressess = UserAddress.objects.filter()
    initial={'user' : user}
    base_url = reverse('paypal_confirmation')  
    query_string =  urllib.parse.urlencode({'transaction_id': transaction_id})  
    url = '{}?{}'.format(base_url, query_string)
    orders = Order.objects.filter(transaction_id=transaction_id)
    if request.method == 'POST':
        address_form = PaypalCheckoutEditAddressForm(request.POST,order=orders)
        if address_form.is_valid():
            with transaction.atomic():
                # address_form.save()
                UserAddress.objects.create(user_name=user_profile,address_type="shipping_information",**address_form.cleaned_data)
                form_dict={
                    'shipping_name':address_form.cleaned_data.get('name'),
                    'shipping_phone_no':address_form.cleaned_data.get('phone_no'),
                    'shipping_address_1':address_form.cleaned_data.get('address_1'),
                    'shipping_address_2':address_form.cleaned_data.get('address_2'),
                    'shipping_city_name':address_form.cleaned_data.get('city_name'),
                    'shipping_state_name':address_form.cleaned_data.get('county'),
                    'shipping_county':address_form.cleaned_data.get('county'),
                    'shipping_country':address_form.cleaned_data.get('country'),
                    'shipping_zip':address_form.cleaned_data.get('pincode'),
                    }
                orders = Order.objects.filter(transaction_id=transaction_id).update(**form_dict)
                
            return redirect(url)
    else:
        address_form = PaypalCheckoutEditAddressForm(initial=initial,order=orders)
    context = {
        'address_form':address_form,
        'cancel_url':url,
        'title':"Add",
    }
    return render(request, template_name, context)


def validate_postcode(request):
    if not request.is_ajax():
        raise RuntimeError("should be ajax call")

    if request.method == 'POST' and request.is_ajax():
        transaction_id = request.POST.get('transaction_id',None)
        addr_id = request.POST.get('optShipRadio', '')
        response = {}
        form_dict = {}
        if addr_id and transaction_id:
            if addr_id == 'on':
                orders = Order.objects.filter(transaction_id=transaction_id)
                postcode = None
                for order in orders:
                    postcode = order.shipping_zip

                zipcode = validate_address(request,postcode,transaction_id)
            else:
                try:
                    user_address = UserAddress.objects.get(id=addr_id)
                except UserAddress.DoesNotExist:
                    pass
                if user_address:
                    form_dict.update({
                    'shipping_name':user_address.name,
                    'shipping_phone_no':user_address.phone_no,
                    'shipping_address_1':user_address.address_1,
                    'shipping_address_2':user_address.address_2,
                    'shipping_city_name':user_address.city_name,
                    'shipping_state_name':user_address.county,
                    'shipping_county':user_address.county,
                    'shipping_country':user_address.country,
                    'shipping_zip':user_address.pincode,
                    })
                    postcode = user_address.pincode
                    zipcode = validate_address(request,postcode,transaction_id)
            
            if False in zipcode:
                response.update({'status':0,'addr_id':addr_id,'message':"Sorry, Some item can't be sent to this address."})
            else:
                orders = Order.objects.filter(transaction_id=transaction_id).update(**form_dict)
                response.update({'status':1,'addr_id':addr_id,'message':"The Address Is Serviceable."})
        else:
            response.update({'status':0,'message':"Some Error occured."})

        return HttpResponse(json.dumps(response), content_type='application/json')
        # return HttpResponse(response)
    else:
        raise RuntimeError("should always be a post")




def paypal_refund_amount(request,order_id,amount=None,order_item=None):

    order=get_object_or_404(Order.objects.select_related(), pk=order_id)
    if order.payment_is_platform_level:
        credentials= get_payment_gateway_credential(request,OrderPayment.PAYPAL)
    else:
        credentials= get_payment_gateway_credential(request,OrderPayment.PAYPAL,order.vendor.id)
    
    cid = credentials.get('client_id')
    secret = credentials.get('client_secret')
    currency = credentials.get('currency')

    refund_amount = {}
    refund_amount.update({
        "amount": {
            "value": str(amount),
            "currency_code": currency
        }})
    headers = {
      'Content-Type': 'application/json',
    }
    refund_response = None
    refund_url = order.paypal_refund_url
    refund_data = json.dumps(refund_amount)
    if cid and secret and refund_url:
        try:
            refund_response = requests.post(refund_url, auth=(cid, secret), headers=headers,data=refund_data)
        except Exception as e2:
            print(e2)
            logger.exception("Unable to process refund -",e2)

    return refund_response



def api_paypal_payment_response(request,template_name='checkout/api_payment_gateway_response.html'):
    response ={}
    data = request.GET
    ord_status = data.get('status')
    if ord_status == 'success':
        response.update({"status":200,"message":'Authorization completed.'})
    elif ord_status == 'cancel':
        response.update({"status":400,"message":'Payment Has been cancelled.'})
    else:
        response.update({"status":400,"message":'Oops something happened! Try after sometime.'})

    return render(request,template_name,locals())
