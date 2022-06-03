# -*- coding: utf-8 -*-
# Create your views here.
import collections
import datetime
import decimal
import hashlib
import itertools
import json
import requests
# import the logging library
import logging
import operator
import os
import random
import threading
import urllib
from functools import reduce
from http.client import HTTPConnection
from io import BytesIO

import attr
import phonenumbers
from accounts.forms import (CustomerCartDescForm, CustomerCartItemFormSet,
                            UserEmailForm, UserFirstNameLastNameForm,
                            UserMobilPhoneAsUsernameForm,
                            UserPasswordChangeForm,
                            UserProfileBillingAddressForm,
                            UserProfileDoctorGSTForm,
                            UserProfileDoctorRegistrationNumberForm,
                            UserProfileShippingAddressForm, VendorCreationForm,ProductSubscribe,SubscriptionForm,SubscriptionSkipForm)
# import the logging library
from cart.models import CartItem
from catalog.forms import ProductReviewForm
from catalog.models import (City, IntraStateTax, ProductReview,
                            ProductReviewSummary, StateProvince, Vendor,
                            VendorAdminUser, VendorProduct, ZipCode,ProductStockRecord,ProductStockSummary,Package,Subscription)
from catalog.views import get_product_reward_points
from checkout import checkout2
from checkout.checkout2 import deduct_reward_points
from checkout.models import (Invoice, InvoiceLineItem, Order, OrderCancel,
                             OrderItem, OrderReturn, OrderReturnItem,
                             OrderReturnPolicy, ProductStockIssue, Refund,
                             ReturnProductStockRecord, Shipment,
                             VendorProductOrderReturnPolicy,OrderCancelItem,OrderReturnItemImage, ConsignStatus)


from company.models import CompanyProfile
from customercredit.models import CreditReconciliationSummary, CustomerCredit
from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import (authenticate, login, logout,
                                 update_session_auth_hash)
from django.contrib.auth.decorators import login_required
from accounts.forms import AuthenticationForm
from django.contrib.auth.forms import (PasswordChangeForm,
                                       SetPasswordForm, UserCreationForm)
from django.contrib.auth.models import User
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import F, Q, Sum
from django.forms.models import model_to_dict
from django.http import (HttpResponse, HttpResponseBadRequest,
                         HttpResponseRedirect, JsonResponse)
from django.shortcuts import get_object_or_404, redirect, render
from django.template import loader
from django.template.context import Context, RequestContext
from django.template.defaultfilters import striptags
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.http import urlencode
from formtools.wizard.views import SessionWizardView
from myecommshop.settings import (EMAIL_HOST_USER, EMAIL_SUPERADMIN_USER,
                                  SITE_URL, ECOMM_COUNTRY, SITE_NAME)
from myutils.forms import CaptchaForm
from myutils.mail_utils import send_mail_util
from myutils.msg91 import SendMessage, SendOTP
from myutils.views import validate_mobile_phone_number
from myutils.xmltojson import xml_to_json
from phonenumbers import NumberParseException
from rest_framework import status
from support.models import Query
from wishlist.models import Wishlist, WishlistItem
from xhtml2pdf import pisa

from . import profile
from .forms import (ExampleFormSetHelper, OrderCancel2Form, OrderCancel3Form,OrderCancelItemForm,
                    OrderItemFormSet, OrderReturn2Form, OrderReturnForm,
                    OrderReturnItemForm, OrderReturnItemFormSet, RefundForm,
                    UserCreateForm, UsernameChangeForm,
                    UserPreferredVendorForm, UserProfileAddressForm,
                    UserProfileForm, VendorAdminCreateForm,OrderReturn3Form,OrderReturnItemForm1)
from .models import (CustomerCart, CustomerCartDesc, CustomerCartItem,
                     CustomerCategoryRewardPoint, CustomerSummary,
                     EmailSubscriber, RegisteredYearCode, UserAddress,
                     UserPreferredVendor, UserProfile, MobileOTP)
from catalog.models import Country,Product

from myutils.decimal_utils import round_decimal
from checkout.views import paypal_refund_amount
from cart import cart2
from cart.cart2 import calc_shp_chargs,get_free_shp_charges,get_free_shp_charges_by_order_date
from random import randint
# Get an instance of a logger
logger = logging.getLogger(__name__)

FORMS = [("user_profile", UserProfileForm),
         ("preferred_vendors", UserPreferredVendorForm),
         ("user_auth_info", UserCreateForm), ]

TEMPLATES = {"user_profile": "registration/user_profile.html",
             "preferred_vendors": "registration/preferred_vendors.html",
             "user_auth_info": "registration/user_auth_info.html", }

class Error(Exception):
    """Base class for exceptions in this module."""
    pass

class UserRegistrationWizard(SessionWizardView):

    # XXX: not used

    def get_context_data(self, form, **kwargs):
        context = super(UserRegistrationWizard, self).get_context_data(form=form, **kwargs)

        #company_profile = CompanyProfile.objects.first()
        # context.update( {'company_profile': company_profile})
        return context

    def get_template_names(self):
        return [TEMPLATES[self.steps.current]]

    def get_form_kwargs(self, step=None):
        kwargs = {}
        if step == 'preferred_vendors':
            city = self.get_cleaned_data_for_step('user_profile')['city']
            # print self.get_cleaned_data_for_step('user_profile')
            kwargs.update({'city': city, })
        return kwargs

    def done(self, form_list, **kwargs):

        form_dict = {k: v for form in form_list for k, v in form.cleaned_data.items()}
        # print form_dict

        # take a back of city and put cityid value in city field
        if "city" in form_dict:
            city = form_dict["city"]
            if isinstance(city, City):
                form_dict["city"] = city.id
                form_dict["city_back"] = city

        # if "shipping_city" in form_dict:
        #     shipping_city = form_dict["shipping_city"]
        #     if isinstance(shipping_city, City):
        #         form_dict["shipping_city"] = shipping_city.id
        #         form_dict["shipping_city_back"] = shipping_city

        # if "billing_city" in form_dict:
        #     billing_city = form_dict["billing_city"]
        #     if isinstance(billing_city, City):
        #         form_dict["billing_city"] = billing_city.id
        #         form_dict["billing_city_back"] = billing_city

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

        user=None
        user_profile=None
        username=None
        email=None

        with transaction.atomic():
            username = form_dict['username']
            email = form_dict['email']

            # save user ************
            user_form=UserCreateForm(form_dict)
            user=user_form.save(commit=False)
            user.is_active = False # not active until he opens activation link
            user.email= email
            user.save()

            salt = hashlib.sha1(str(random.random()).encode('utf-8')).hexdigest()[:5]
            activation_key = hashlib.sha1(salt+email).hexdigest()
            key_expires = datetime.datetime.today() + datetime.timedelta(2)

            # save user profile ***********************

            user_profile_form=UserProfileForm(form_dict)
            # if not user_profile_form.is_valid():
            #     print user_profile_form.errors
            user_profile= user_profile_form.save(commit=False)

            # tag to user
            user_profile.user = user
            # update activation key and key expiration
            user_profile.activation_key = activation_key
            user_profile.key_expires = key_expires
            user_profile.save()

            # if none of vendors are selected, select all the preferred vendors for that city
            # for the customer *********
            atleastOneVendorSelected=False
            for field, value in form_dict.items():
                vendor_id=None
                if field.startswith('vendor:') and value==True:
                    atleastOneVendorSelected=True

            if atleastOneVendorSelected:
                for field, value in form_dict.items():
                    vendor_id=None
                    if field.startswith('vendor:') and value==True:
                        vendor_id=field.split('vendor:',1)[1]

                        UserPreferredVendor.objects.create(user_profile=user_profile,vendor_id= vendor_id)

            else:
                for field, value in form_dict.items():
                    vendor_id=None
                    if field.startswith('vendor:') :
                        vendor_id=field.split('vendor:',1)[1]

                        UserPreferredVendor.objects.create(user_profile=user_profile,vendor_id= vendor_id)

            # ****************************************************

        if user and user_profile :
            # send mail for email confirmation ***************
            username = form_dict['username']
            email = form_dict['email']

            context =  { 'username' :  username, 'SITE_URL': SITE_URL,'activation_key': activation_key}
            try:
                send_mail_util('mailers_inline_css/account-confirmation.html', "Account confirmation",  EMAIL_SUPERADMIN_USER.split(','), self.request, context)
            except Exception as e:
                logger.exception("error while sending account confirmation mail to customer")
                # raise e

            # Send email with activation key
            # email_subject = 'Account confirmation'
            # email_body = "Hey %s, thanks for signing up. To activate your account, click this link within \
            # 48hours %s/accounts/confirm/%s" % (username, SITE_URL, activation_key)

            # try:
            #     send_mail(email_subject, email_body, EMAIL_HOST_USER, [email], fail_silently=False)
            # except Exception as e:
            #     # log error to logfile
            #     logger.exception("error while sending account confirmation mail.")
            #     # raise e

            # # **************************************************

            # emailTemplates=EmailTemplate.objects.filter(slug__in= ['customer-registration', 'customer-registration-mail-to-superadmin'])
            # emailTemplates_dict= dict([ (tmpl.slug, tmpl) for tmpl in emailTemplates])

            try:
                # context = RequestContext(self.request, { 'username' :  username, 'SITE_URL': SITE_URL,})
                send_mail_util('mailers_inline_css/customer-registration.html', "Customer Registration", EMAIL_SUPERADMIN_USER.split(','), self.request, {'username': username})
            except Exception as e:
                logger.exception("error while sending customer-registration-mail-to-superadmin")
                # raise e

            # try:
            #     send_mail_util('customer-registration', emailTemplates_dict, [user_profile.email], { 'user': user})
            # except Exception as e:
            #     logger.exception("error while sending customer registration mail.")
            #     # raise e

            url = reverse('register_success')
            return HttpResponseRedirect(url)
            # this needs to change*******
            # user verification needs to happen
            # we need to show a message that user has been registered and
            # user needs to verify it by clicking a link in a mail send to him.

            # ***************************
            # login the user into the my_account page
            # un = form_dict.get('username', '')
            # pw = form_dict.get('password1', '')
            # from django.contrib.auth import login, authenticate
            # new_user = authenticate(username=un, password=pw)
            # if new_user and new_user.is_active:
            #     login(self.request, new_user)
            #     url = reverse('your_account')
            #     return HttpResponseRedirect(url)

        return HttpResponse("error")
        # if len(response) > 0:
        #     self.request.session['order_number'] = response
        #     receipt_url = reverse('checkout_receipt')
        #     return HttpResponseRedirect(receipt_url)
        # else:
        #     # error
        #     return render(request, 'checkout/done.html', {
        #         'form_data': 'some error occured!',
        #     })

class VendorAdminRoleDoesNotExistError(Exception):

    def __init__(self, value):
        self.value = value

    def __str__(self):
        return repr(self.value)

#not used
# def get_preferred_vendors(request):

#     # XXX: not used ?

#     response=None
#     if request.method == 'POST':
#         postdata = request.POST.copy()
#         city_id = postdata.get('city_id', None)
#         # print city_id
#         if city_id:
#             form =UserPreferredVendorForm(None, city_id = city_id)

#             # html = form.as_ul()
#             template_name = "registration/preferred_vendors_partial.html"
#             from django.template.loader import render_to_string
#             html = render_to_string(template_name, locals())

#             data = {}
#             data['html'] = html
#             data['success'] = True
#             response = json.dumps(data)

#     return HttpResponse(response, content_type="application/json; charset=utf-8")

#not used
# def register(request, template_name="registration/register.html"):
#     # XXX: NOT USED
#     #company_profile = CompanyProfile.objects.first()
#     if request.method == 'POST':
#         postdata = request.POST.copy()
#         user_form = UserCreateForm(postdata)
#         user_profile_form = UserProfileForm(postdata)

#         if user_form.is_valid() and user_profile_form.is_valid():

#             with transaction.atomic():
#                 # create a user
#                 user = user_form.save()
#                 user_profile = user_profile_form.save(commit=False)

#                 user_profile.user = user
#                 user_profile.save()

#                 # # create his/her profile and attach him to vendor in current
#                 # # context
#                 # vendor_id=None
#                 # if "vendor_id" in request.session:
#                 #     vendor_id = request.session["vendor_id"]
#                 # UserProfile.objects.create(user=user, vendor_id=vendor_id)

#             # emailTemplates=EmailTemplate.objects.filter(slug__in= ['customer-registration', 'customer-registration-mail-to-superadmin'])
#             # emailTemplates_dict= dict([ (tmpl.slug, tmpl) for tmpl in emailTemplates])
#             # try:
#             #     send_mail_util('customer-registration-mail-to-superadmin', emailTemplates_dict, EMAIL_SUPERADMIN_USER.split(','), {'user': user})
#             # except Exception as e:
#             #     logger.exception("error while  sending  customer-registration-mail-to-superadmin")
#             #     # raise e

#             # try:
#             #     send_mail_util('customer-registration', emailTemplates_dict, [user_profile.email], { 'user': user})
#             # except Exception as e:
#             #     logger.exception("error while sending customer registration mail")
#             #     # raise e

#             # msg = EmailMessage("Example Store Notifications","Hi " +user.username +",<br> Thanks For registering with Example Store.<br><br>Sincerely,<br>The Example Store team.", EMAIL_HOST_USER, to=[user.email])
#             # msg.content_subtype = "html"
#             # msg.send()

#             # login the user into the my_account page
#             un = postdata.get('username', '')
#             pw = postdata.get('password1', '')
#             from django.contrib.auth import login, authenticate
#             new_user = authenticate(username=un, password=pw)
#             if new_user and new_user.is_active:
#                 login(request, new_user)
#                 url = reverse('your_account')
#                 return HttpResponseRedirect(url)
#     else:
#         user_form = UserCreateForm()
#         user_profile_form = UserProfileForm()

#     page_title = 'User Registration'

#     return render(request, template_name, locals())
#     # return render(request, template_name, locals()    )

def register_vendor_success(request, template_name="registration/register_vendor_success.html"):
    #company_profile = CompanyProfile.objects.first()
    return render(request, template_name, locals()  )

def user_profile_validate(request):

    # shd always be ajax call****
    if not request.is_ajax():
        raise Error("should be ajax call")
    if not settings.PINCODE_VALIDATE:
        return HttpResponse('OK')
    if request.method == 'POST':
        form = UserProfileForm(request.POST)

        if form.is_valid():

            city = form.cleaned_data['city']
            pref_vendor_form =UserPreferredVendorForm(None, city = city)

            # html = form.as_ul()
            template_name = "registration/preferred_vendors_partial.html"
            from django.template.loader import render_to_string
            html = render_to_string(template_name, locals())
            return HttpResponse(html)

        else:
            print(form.errors,'kdkdkdkd')

            # Prepare JSON for parsing
            errors_dict = {}
            if form.errors:
                for error in form.errors:
                    e = form.errors[error]
                    errors_dict[error] = str(striptags(e))

            return HttpResponseBadRequest(json.dumps(errors_dict))

    else:
        raise Error("should always be a post")

def user_create_validate(request):

    # shd always be ajax call****
    if not request.is_ajax():
        raise Error("should be ajax call")

    if request.method == 'POST':
        form = UserCreateForm(request.POST)
        #print  "UserCreateForm",request.POST
        if form.is_valid():

            return HttpResponse('OK')

        else:

            # Prepare JSON for parsing
            errors_dict = {}
            if form.errors:
                for error in form.errors:
                    e = form.errors[error]
                    errors_dict[error] = str(striptags(e))
            return HttpResponseBadRequest(json.dumps(errors_dict))

    else:
        raise Error("should always be a post")

def pref_vendors_validate(request):

    # shd always be ajax call****
    if not request.is_ajax():
        raise Error("should be ajax call")

    if request.method == 'POST':
        form = UserProfileForm(request.POST)

        if form.is_valid():

            city = form.cleaned_data['city']
            pref_vendor_form =UserPreferredVendorForm(request.POST, city = city)

            if pref_vendor_form.is_valid():
                return HttpResponse('OK')

            else:
                errors_dict = {}
                if pref_vendor_form.errors:
                    for error in pref_vendor_form.errors:
                        e = pref_vendor_form.errors[error]
                        errors_dict[error] = str(striptags(e))

                return HttpResponseBadRequest(json.dumps(errors_dict))
            # html = form.as_ul()
            # template_name = "registration/preferred_vendors_partial.html"
            # from django.template.loader import render_to_string
            # html = render_to_string(template_name, locals())
            # return HttpResponse(html)

        else:

            # Prepare JSON for parsing
            errors_dict = {}
            if form.errors:
                for error in form.errors:
                    e = form.errors[error]
                    errors_dict[error] = str(striptags(e))

            return HttpResponseBadRequest(json.dumps(errors_dict))

    else:
        raise Error("should always be a post")

class AccountConfirmationThread( threading.Thread ):
    # Override Thread's __init__ method to accept the parameters needed:
    def __init__ ( self, request, username, email, activation_key ):

        self.request = request
        self.username = username

        self.email = email
        self.activation_key = activation_key
        threading.Thread.__init__( self )

    def run ( self ):
        try:
            send_account_confirmation(self.request, self.username, self.email, self.activation_key)
        except Exception as e:
            # raise
            logger.exception("Error sending account confirmation email.")

def send_account_confirmation(request, username, email, activation_key):
    # username = form_dict['username']
    # email = form_dict['email']

    context =  { 'username' :  username, 'SITE_URL': SITE_URL,'activation_key': activation_key}
    try:
        send_mail_util('mailers_inline_css/account-confirmation.html', "Account confirmation",  [email], request, context)
    except Exception as e:
        logger.exception("error while sending account confirmation mail to customer")
        # raise e

    context =  { 'username' :  username, 'SITE_URL': SITE_URL,}
    try:
        send_mail_util('mailers_inline_css/customer-registration.html', "Customer Registration", EMAIL_SUPERADMIN_USER.split(','), request, context)
    except Exception as e:
        logger.exception("error while sending customer-registration-mail-to-superadmin")
        # raise e

def register2(request, template_name="registration/register_onepage.html"):


    if request.method == 'POST':
        # create a form instance and populate it with data from the request:
        user_pref_form= UserProfileForm(request.POST)
        #print request.POST
        create_user_form = UserCreateForm(request.POST)
        if user_pref_form.is_valid() and create_user_form.is_valid():
            city = user_pref_form.cleaned_data['city']

            pref_vendors_form = UserPreferredVendorForm(request.POST, city= city)

            # check whether it's valid:
            if user_pref_form.is_valid() and pref_vendors_form.is_valid() \
                and create_user_form.is_valid() :

                user=None
                user_profile=None

                username=None
                email=None

                form_dict = request.POST

                with transaction.atomic():
                    username = form_dict['username']
                    email = form_dict['email']

                    # save user ************
                    user_form=UserCreateForm(form_dict)
                    user=user_form.save(commit=False)
                    user.is_active = True # not active until he opens activation link
                    user.email= email
                    user.save()

                    salt = hashlib.sha1(str(random.random()).encode('utf-8')).hexdigest()[:5]
                    activation_key = hashlib.sha1(salt+email).hexdigest()
                    key_expires = datetime.datetime.today() + datetime.timedelta(2)

                    # save user profile ***********************

                    user_profile_form=UserProfileForm(form_dict)
                    # if not user_profile_form.is_valid():
                    #     print user_profile_form.errors
                    user_profile= user_profile_form.save(commit=False)

                    # tag to user
                    user_profile.user = user
                    # update activation key and key expiration
                    user_profile.activation_key = activation_key
                    user_profile.key_expires = key_expires

                    registered_year_code = None

                    try:
                        reg_code=RegisteredYearCode.objects.get(year = datetime.datetime.now().year )

                        registered_year_code= reg_code.code
                    except RegisteredYearCode.DoesNotExist:
                        raise e

                    state_id = user_profile.city.state_id
                    city_soundex_code = user_profile.city.soundex_code

                    customer_num = 0

                    last_customer_num = 0

                    try:
                        cust_summ=CustomerSummary.objects.get(state_id=state_id, city_soundex_code=city_soundex_code)
                        last_customer_num = cust_summ.last_customer_num
                        customer_num =  last_customer_num + 1

                        rows_affected=CustomerSummary.objects.filter(state_id=state_id, city_soundex_code=city_soundex_code, last_customer_num=last_customer_num).update(last_customer_num = F('last_customer_num') + 1 )

                        if rows_affected ==0:
                            raise Exception("Not able to update customer Information. please try again !")

                    except CustomerSummary.DoesNotExist:
                        # create new record
                        CustomerSummary.objects.create(state_id=state_id, city_soundex_code=city_soundex_code, last_customer_num=1)
                        customer_num=1
                        # raise e

                    user_profile.registered_year_code = registered_year_code
                    user_profile.nth_customer_in_city = last_customer_num
                    user_profile.city_soundex_code = city_soundex_code

                    user_profile.save()

                    # raise Exception("testing")

                    # if none of vendors are selected, select all the preferred vendors for that city
                    # for the customer *********
                    atleastOneVendorSelected=False
                    for field, value in form_dict.items():
                        vendor_id=None
                        if field.startswith('vendor:') and value==True:
                            atleastOneVendorSelected=True

                    if atleastOneVendorSelected:
                        for field, value in form_dict.items():
                            vendor_id=None
                            if field.startswith('vendor:') and value==True:
                                vendor_id=field.split('vendor:',1)[1]

                                UserPreferredVendor.objects.create(user_profile=user_profile,vendor_id= vendor_id)

                    else:
                        for field, value in form_dict.items():
                            vendor_id=None
                            if field.startswith('vendor:') :
                                vendor_id=field.split('vendor:',1)[1]

                                UserPreferredVendor.objects.create(user_profile=user_profile,vendor_id= vendor_id)

                    # ****************************************************

                if user and user_profile :
                    # send mail for email confirmation ***************
                    username = form_dict['username']
                    email = form_dict['email']

                    # AccountConfirmationThread(request, username,email, activation_key).start()
                    context =  { 'username' :  username, 'SITE_URL': SITE_URL,'activation_key': activation_key}

                    # commenting user email confirmation ************
                    # try:
                    #     send_mail_util('mailers_inline_css/account-confirmation.html', "Account confirmation",  [email], request, context)
                    # except Exception as e:
                    #     logger.exception("error while sending account confirmation mail to customer")
                        # raise e

                    context =  { 'username' :  username, 'SITE_URL': SITE_URL,}
                    try:
                        send_mail_util('mailers_inline_css/customer-registration.html', "Customer Registration", EMAIL_SUPERADMIN_USER.split(','), request,context)
                    except Exception as e:
                        logger.exception("error while sending customer-registration-mail-to-superadmin")
                        # raise e

                    url = reverse('register_success')
                    return HttpResponseRedirect(url)
                else:
                    pass
#print "some error occured."

            else:
                #print user_pref_form.errors
                #print create_user_form.errors

                pass
        else:
            #print user_pref_form.errors
            #print create_user_form.errors
            pass
    # if a GET (or any other method) we'll create a blank form
    else:

        user_pref_form= UserProfileForm()
        pref_vendors_form = UserPreferredVendorForm(city=None)
        create_user_form = UserCreateForm()
    return render(request, template_name, locals()  )
    # return render(request, 'name.html', locals())

    # return form(context=RequestContext(request), request=request)


def vendor_validate(request):

    # shd always be ajax call****
    if not request.is_ajax():
        raise Error("should be ajax call")

    if request.method == 'POST':
        form = VendorCreationForm(request.POST)

        if form.is_valid():

            return HttpResponse('OK')

        else:
            errors_dict = {}
            if form.errors:
                for error in form.errors:
                    e = form.errors[error]
                    errors_dict[error] = str(striptags(e))

            return HttpResponseBadRequest(json.dumps(errors_dict))

    else:
        raise Error("should always be a post")

def vendoradmin_validate(request):

    # shd always be ajax call****
    if not request.is_ajax():
        raise Error("should be ajax call")

    if request.method == 'POST':
        form = VendorAdminCreateForm(request.POST)

        if form.is_valid():

            return HttpResponse('OK')

        else:
            errors_dict = {}
            if form.errors:
                for error in form.errors:
                    e = form.errors[error]
                    errors_dict[error] = str(striptags(e))

            return HttpResponseBadRequest(json.dumps(errors_dict))

    else:
        raise Error("should always be a post")

class VendorAccountConfirmationThread( threading.Thread ):
    # Override Thread's __init__ method to accept the parameters needed:
    def __init__ ( self, request, username , activation_key, email, vendor, user):

        self.request = request
        self.username = username
        self.activation_key = activation_key
        self.email = email
        self.vendor = vendor
        self.user = user
        threading.Thread.__init__( self )

    def run ( self ):
        try:
            send_vendor_account_confirmation(self.request, self.username, self.activation_key, self.email, self.vendor, self.user)
        except Exception as e:
            # raise
            logger.exception("Error sending order notify email.")
        else:
            pass
        finally:
            pass

def send_vendor_account_confirmation(request, username, activation_key, email, vendor, user):
    context =  { 'username' :  username, 'SITE_URL': SITE_URL,'activation_key': activation_key}
    try:
        send_mail_util('mailers_inline_css/vendor-account-confirmation.html', "Vendor Account confirmation",  [email], request, context)
    except Exception as e:
        logger.exception("error while sending vendor account confirmation mail to vendor")
        # raise e

    context =  { 'SITE_URL': SITE_URL,'vendor': vendor, 'user': user}
    try:
        send_mail_util('mailers_inline_css/vendor-registration.html', "Vendor Registration", EMAIL_SUPERADMIN_USER.split(','), request, context)
    except Exception as e:
        logger.exception("error while sending vendor-registration-mail-to-superadmin")

from myutils.geo_code import ShipAddr, get_address_lat_lng
 
def register_vendor(request, template_name="registration/register_vendor.html"):
    #company_profile = CompanyProfile.objects.first()
    if ECOMM_COUNTRY == "UK" and not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    else:
        pass
    vendor=None
    user=None
    ecomm_country = ECOMM_COUNTRY
    # vendor_list = Vendor.objects.filter(user_id = request.user.id).order_by('created')
    if request.method == 'POST':
        postdata = request.POST.copy()
        form = VendorCreationForm(request.POST, request.FILES)
        vendoradmin_form = VendorAdminCreateForm(request.POST)

        un=None
        email=None
        activation_key=None
        if form.is_valid() and vendoradmin_form.is_valid():
            # transaction

            shipaddr = ShipAddr(
                shipping_address_1 = postdata.get('addressline1', None),
                shipping_city_name = postdata.get('city', None),
                shipping_state = postdata.get('state', None),
                shipping_country = postdata.get('shipping_country', None),
                shipping_zip = postdata.get('zipcode', None),
                
                )

            vendor_addr_lat, vendor_addr_lng = get_address_lat_lng(shipaddr)

            with transaction.atomic():
                vendor = form.save(commit=False)
                
                vendor.lat = vendor_addr_lat
                vendor.lng = vendor_addr_lng
                # print(vendor.lat)
                # print(vendor.lng)
                if settings.ECOMM_COUNTRY != "UK":
                    vendor.status = Vendor.VENDOR_STATUSES.requested
                form.save()

                form.save_m2m()

                un = postdata.get('username', '')
                pw = postdata.get('password', '')
                email = postdata.get('useremail', '')
                

                # create vendor admin user -as staff user
                user = User.objects.create_user(un, email, pw)
                user.is_active= False
                user.is_staff = True

                # add role - vendoradmin to admin user
                from django.contrib.auth.models import Group
                try:
                    group = Group.objects.get(name='vendoradmin')
                except ObjectDoesNotExist:
                    group = Group.objects.create(name='vendoradmin')
                    # raise VendorAdminRoleDoesNotExistError('vendoradmin')

                user.groups.add(group)
                user.save()

                # username = form_dict['username']
                # email = form_dict['email']
                salt = hashlib.sha1(str(random.random()).encode('utf-8')).hexdigest()[:5]
                activation_key = hashlib.sha1(str(salt+email).encode('utf-8')).hexdigest()
                key_expires = datetime.datetime.today() + datetime.timedelta(2)

                # associate adminuser with vendor
                VendorAdminUser.objects.create(vendor=vendor, user=user, activation_key=activation_key, key_expires= key_expires)

                # messages.add_message(
                #     request, messages.SUCCESS, 'vendor successfully  created. vendor account will be activated on approval by admin. vendor admin user will be intimated by mail on approval.')

            # VendorAccountConfirmationThread(request, un, activation_key, email, vendor, user).start()

            context =  { 'username' :  un,'password' :pw, 'SITE_URL': SITE_URL,'activation_key': activation_key,'ecomm_country': ecomm_country}
            try:
                send_mail_util('mailers_inline_css/vendor-account-confirmation.html', "Vendor Account confirmation",  [email], request, context)
            except Exception as e:
                logger.exception("error while sending vendor account confirmation mail to vendor")
                # raise e

            context =  { 'SITE_URL': SITE_URL,'vendor': vendor, 'user': user,'ecomm_country':ecomm_country}
            try:
                send_mail_util('mailers_inline_css/vendor-registration.html', "Vendor Registration", EMAIL_SUPERADMIN_USER.split(','), request, context)
            except Exception as e:
                logger.exception("error while sending vendor-registration-mail-to-superadmin")
                # raise e

            #***********************************************

            # rediect vendor to his page
            url = reverse('register_vendor_success')
            return HttpResponseRedirect(url)

            # authenticate user
            # from django.contrib.auth import login, authenticate
            # new_user = authenticate(username=un, password=pw)
            # if new_user and new_user.is_active:
            # login user into ecomm portal
            #   login(request, new_user)
            #   url = reverse('vendor_catalog', kwargs={'vendor_slug': postdata.get('slug','')})

            #   return HttpResponseRedirect(url)
    else:
        form = VendorCreationForm(initial={'year_established': 0, 'no_of_employees':0,})
        vendoradmin_form = VendorAdminCreateForm()

    page_title = 'Vendor Registration'
    context ={'ecomm_country' : ecomm_country}
    return render(request, template_name, locals()  )

@login_required
def order_list_partial(request, template_name="registration/order_list_partial.html"):
    orders_qs = Order.objects.prefetch_related('vendor').select_related().filter(user=request.user)
    return render(request, template_name, locals()  )

@login_required
def my_account(request, template_name="registration/my_account.html"):
    # redirect to dashboard page for admin users****************
    if request.user.is_staff and not request.user.is_superuser:
        vendor_admin = VendorAdminUser.objects.select_related('vendor').get(user=request.user ,  vendor__status='approved')
        vendor_slug = vendor_admin.vendor.slug

        return redirect("vendor_dashboard_order", vendor_slug = vendor_slug)

    elif request.user.is_superuser:
        return redirect("superadmin_dashboard_vendors")

    # **********************************************************************

    #company_profile = CompanyProfile.objects.first()
    page_title = 'My Account'

    orders_qs=None
    # shd i also filter by vendor as well ?
    # if request.method == 'POST':
    #     form = SearchOrderForm(request.POST)
    #     if form.is_valid():

    #         order_date_from = form.cleaned_data['order_date_from']
    #         order_date_to = form.cleaned_data['order_date_to']
    #         vendor = form.cleaned_data['vendor']

    #         orders_qs = Order.objects.prefetch_related('vendor').select_related().filter(user=request.user)

    #         if order_date_from:
    #             orders_qs = orders_qs.filter( order_date__gte = order_date_from)

    #         if order_date_to:
    #             orders_qs = orders_qs.filter( order_date__lte= order_date_to)

    #         if vendor:
    #             orders_qs = orders_qs.filter( vendor = vendor )

    #         # print form.cleaned_data
    # else:
    #     form = SearchOrderForm()

    #     orders_qs = Order.objects.prefetch_related('vendor').select_related().filter(user=request.user)

    # my orders ************************
    orders_qs = Order.objects.prefetch_related('vendor').select_related()\
        .filter(user=request.user).order_by('-order_date')

    # my invoices *********
    invoices_qs=Invoice.objects.filter(order__user = request.user).order_by('-order_date')

    # my returns **************
    order_returns = OrderReturn.objects.filter(customer=request.user)

    # my queries *********
    queries = Query.objects.filter(customer=request.user)

    # my wishlist *************************
    wishlist = Wishlist.objects.filter(customer=request.user)
    wishlist_items = None
    if wishlist:
        wishlist_items = WishlistItem.objects.select_related().filter(wishlist=wishlist)

    # *************************
    prod_tax_dict = collections.defaultdict(list)
    if wishlist_items:

        p_ids = [ item.vendor_product.product_id for item in wishlist_items]

        intra_state_taxes =IntraStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
        # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

        for t in intra_state_taxes:
            prod_tax_dict[t.product_id].append( t.tax_class )

        for item in wishlist_items:
            item.vendor_product.set_tax_classes( prod_tax_dict.get(item.vendor_product.product_id, []) )

        # update cust category *****
        for vp in wishlist_items:
            vp.set_customer_category( cust_category )

    # customer credit************************
    credit_summaries = CreditReconciliationSummary.objects.filter(
        customer=request.user, status=CreditReconciliationSummary.APPROVED)
    customer_credits =CustomerCredit.objects.filter(customer = request.user, status=CreditReconciliationSummary.APPROVED)

    total_credit=decimal.Decimal(0)
    for credit in customer_credits:
        total_credit += credit.amount

    credit_available=decimal.Decimal(0)
    for summ in credit_summaries:
        credit_available += summ.amount

    credit_used = total_credit - credit_available

    # my name **************
    name = request.user.username

    # #paging my orders ***************
    # page=None
    # paginator=None
    # orders=None
    # if orders_qs:
    #     try:

    #         page = int(request.GET.get('page', 1))
    #     except ValueError:
    #         page = 1

    #     paginator = Paginator(orders_qs, settings.PRODUCTS_PER_PAGE)
    #     try:
    #         orders = paginator.page(page).object_list
    #     except (InvalidPage, EmptyPage):
    #         orders = paginator.page(1).object_list

    #****************************

    return render(request, template_name, locals()  )

@login_required
def order_details(request, order_id, template_name="registration/order_details.html"):
    #company_profile = CompanyProfile.objects.first()

    # order = None
    # try:
    #     order = Order.objects.select_related().get(pk=order_id, user=request.user)
    # except Order.DoesNotExist:
    #     raise Http404("order# %s does not exist !" % order_id )
    # else:
    #     pass
    # finally:
    #     pass

    vendor_slug = None
    if request.user.is_superuser:
        order=get_object_or_404(Order.objects.select_related(), pk=order_id)
    elif request.user.is_staff:

        vendor_admin=get_object_or_404(VendorAdminUser.objects.select_related(), user= request.user)
        vendor_slug = vendor_admin.vendor.slug
        order=get_object_or_404(Order.objects.select_related(), pk=order_id, vendor= vendor_admin.vendor)

    else:
        order=get_object_or_404(Order.objects.select_related(), pk=order_id, user=request.user)

    # order = get_object_or_404(Order, id=order_id, user=request.user)
    page_title = 'Order Details for Order #' + order_id
    order_items = OrderItem.objects.filter(order=order).select_related('vendor_product__product')

    return render(request, template_name, locals()  )

@login_required
def order_details_partial(request, order_id, template_name="registration/order_details_partial.html"):
    #company_profile = CompanyProfile.objects.first()
    # order = Order.objects.select_related().get(pk=order_id)

    order=get_object_or_404(Order.objects.select_related(), pk=order_id, user=request.user)

    # order = get_object_or_404(Order, id=order_id, user=request.user)
    page_title = 'Order Details for Order #' + order_id
    order_items = OrderItem.objects.filter(order=order).select_related('vendor_product__product')
    return render(request, template_name, locals()  )

@login_required
def order_return_details_partial(request, order_id, template_name="registration/order_return_details_partial.html"):
    #company_profile = CompanyProfile.objects.first()
    # order = Order.objects.select_related().get(pk=order_id)

    order=get_object_or_404(Order.objects.select_related(), pk=order_id, user=request.user)

    # print(order,order_items)
    # order = get_object_or_404(Order, id=order_id, user=request.user)
    page_title = 'Order Details for Order #' + order_id
    order_return = OrderReturn.objects.filter(order=order)
    order_return_items = OrderReturnItem.objects.filter(order_return__in=order_return)
    order_items = OrderItem.objects.filter(order=order).select_related('vendor_product__product')
    return render(request, template_name, locals()  )

@login_required
def order_info(request, template_name="registration/order_info.html"):
    #company_profile = CompanyProfile.objects.first()
    ecomm_country = ECOMM_COUNTRY
    if request.method == 'POST':
        postdata = request.POST.copy()
        form = UserProfileForm(postdata)
        if form.is_valid():
            profile.set(request)
            url = reverse('your_account')
            return HttpResponseRedirect(url)

    else:
        user_profile = profile.retrieve(request)
        form = UserProfileForm(instance=user_profile)
    context =  {'ecomm_country' : ecomm_country}    
    page_title = 'Edit Order Information'
    return render(request, template_name, locals() )

@login_required
def order_info_partial(request, template_name="registration/order_info_partial.html"):
    #company_profile = CompanyProfile.objects.first()
    user_profile = profile.retrieve(request)
    if request.method == 'POST':
        postdata = request.POST.copy()
        form = UserProfileForm(postdata, instance=user_profile)
        if form.is_valid():
            profile.set(request)
            # url = reverse('your_account')
            # return HttpResponseRedirect(url)
            return HttpResponse('OK')
        else:

            errors_dict = {}
            if form.errors:
                for error in form.errors:
                    e = form.errors[error]
                    errors_dict[error] = str(striptags(e))

            return HttpResponseBadRequest(json.dumps(errors_dict))
    else:
        form = UserProfileForm(instance=user_profile)

    page_title = 'Edit Order Information'
    return render(request, template_name, locals() )

class OrderReturnException(Exception):
    """docstring for OrderReturnException"""
    def __init__(self, message):
        super(OrderReturnException, self).__init__(message)
        self.message = message

def return_order_transaction(order_return_dict, order_return_items, order, order_items, request):
    error_return = True
    # for item_dict in order_return_items:
    #     return_quantity = item_dict.get('quantity_to_return',0)
    #     order_quantity = item_dict.get('quantity',0)
    #     refund = item_dict.get('refund')
    #     return_opt = item_dict.get('return_opt',False)
    #     refund_opt = item_dict.get('refund_opt')
    #     actual_order_quantity = item_dict.get('actual_order_quantity')
    #     # if return_quantity is None or return_quantity == 0:
    #     #     msg = 'return quantity should be > 0.'
    #     #     raise OrderReturnException(msg)
    #     # elif return_quantity > order_quantity:
    #     #     msg = 'return quantity cant be > order quantity.'
    #     #     raise OrderReturnException(msg)
    #     if return_quantity:
    #         if return_quantity > order_quantity:
    #             msg = 'return quantity cant be > order quantity.'
    #             raise OrderReturnException(msg)

    #         error_return  = False
    #         if not return_opt:
    #             msg = 'enter return/repace option'
    #             raise OrderReturnException(msg)
    #             # error_return = True
    #         if return_opt =='return' and not refund_opt:
    #             msg = 'enter return/repace option'
    #             raise OrderReturnException(msg)
    #             # error_return = True

    #         if return_opt == 'return':
    #             if refund_opt == 'bank_transfer' or refund_opt == 'cust_credit':

    #                 returned_qty = ReturnProductStockRecord.objects.filter(
    #                     order=order, vendor_product=item_dict.get('vendor_product',None)).aggregate(Sum('quantity'))

    #                 if returned_qty['quantity__sum'] is None or (returned_qty['quantity__sum'] + return_quantity) <= actual_order_quantity:
    #                     pass
    #                 else:
    #                     msg = 'The item might already have been returned.Cant Return More than order quantity for product-%s by vendor-%s. order quantity-%s. return quantity-%s .!' % (item_dict.get('vendor_product',None), order.vendor, order_quantity, return_quantity)
    #                     raise OrderReturnException(msg)
    #             else:
    #                 msg = 'enter return payment option'
    #                 raise OrderReturnException(msg)

    # if error_return:
    #     msg = 'enter the data for return/replace'
    #     raise OrderReturnException(msg)

    # if not anything_to_return:
    #     raise OrderReturnException("Nothing to return !")

    comments = order_return_dict.get('comments')
    reason = order_return_dict.get('reason')
    account_no = order_return_dict.get('account_no')
    bank = order_return_dict.get('bank')
    branch_name = order_return_dict.get('branch_name')
    ifsc_code = order_return_dict.get('ifsc_code')
    return_amount_total = order_return_dict.get('return_amount_total')
    refund_amt_total =decimal.Decimal(0.00)
    # save order return ******************
    order_return = OrderReturn.objects.create(order=order, vendor_id=order.vendor_id, customer=request.user, comments=comments, reason=reason, status=OrderReturn.SUBMITTED)

    for item_dict in order_return_items:
        return_quantity = item_dict.get('quantity_to_return', 0)
        order_quantity = item_dict.get('quantity', 0)
        refund = item_dict.get('refund')
        return_opt = item_dict.get('return_opt')
        refund_opt = item_dict.get('refund_opt')
        actual_order_quantity = item_dict.get('actual_order_quantity')
         
        if return_quantity and return_opt:
            refund_amt = item_dict.get('refund_amount')
            print(refund_amt,'asadd')
            refund_amt_total += decimal.Decimal(refund_amt)
            print(refund_amt_total,'return_amount_total')
            if settings.ECOMM_COUNTRY == "UK":
                # old_order_value = round_decimal(order.order_total - refund_amt_total)
                # print(old_order_value,refund_amt_total,'---------------',order.order_total)

                # refund_date = timezone.now()
                # payment_txnid = None
                # refund_response = None
                # refund_ins = Refund.objects.create(order_return=order_return,refund_date=refund_date,payment_txnid=payment_txnid,refund_amt=refund_amt,refund_response=refund_response)
                # order_return.refund = refund_ins
                # order_return.save()
                if return_quantity:
                    if return_quantity > order_quantity:
                        msg = 'return quantity cant be > order quantity.'
                        raise OrderReturnException(msg)
                    error_return = False
            else:
                # order_return = OrderReturn.objects.create(order=order, vendor_id=order.vendor_id, customer=request.user, comments=comments, reason=reason, status=OrderReturn.SUBMITTED,refund=refund)
                if account_no:
                    refund_ins = Refund.objects.create(order_return=order_return,account_no=account_no,bank=bank,branch_name=branch_name,ifsc_code=ifsc_code)
                    order_return.refund = refund_ins
                    order_return.save()
                if return_quantity:
                    if refund_opt == 'bank_transfer' and not account_no:
                        msg = 'enter bank details.'
                        raise OrderReturnException(msg)
                    if return_quantity > order_quantity:
                        msg = 'return quantity cant be > order quantity.'
                        raise OrderReturnException(msg)
                    error_return = False
                    if not return_opt:
                        msg = 'enter return/repace option'
                        raise OrderReturnException(msg)
                    if return_opt =='return' and not refund_opt:
                        msg = 'enter payment option'
                        raise OrderReturnException(msg)

            if return_opt == 'return':
                returned_qty = ReturnProductStockRecord.objects.filter(
                    order=order, vendor_product=item_dict.get('vendor_product', None)).aggregate(Sum('quantity'))
                # returned_qty = ReturnProductStockRecord.objects.filter(
                #     order=order, vendor_id=order.vendor_id, product=orderitem.product).aggregate(Sum('quantity'))
                # print returned_qty['quantity__sum']

                # *********************************
                orderitem=None
                for oi in order_items:
                    if oi.vendor_product == item_dict.get('vendor_product', None):
                        orderitem = oi
                assert orderitem
                # *********************************

                if returned_qty['quantity__sum'] is None or (returned_qty['quantity__sum'] + return_quantity) <= actual_order_quantity:

                    stock_issue = ProductStockIssue.objects.filter(order_line=orderitem)
                    order_return_item = OrderReturnItem.objects.create(
                        order_return=order_return, order=order, order_line=orderitem,refund_amt=refund_amt, vendor_product=orderitem.vendor_product, stock_record=stock_issue.first().stock_record, quantity=return_quantity,return_opt=return_opt,refund_opt=refund_opt)
                    order_return.refund =refund
                    order_return.refund_amt_total =refund_amt_total
                    order_return.save()

                    if settings.ECOMM_COUNTRY == "UK":
                        files = []
                        files.append(item_dict.get('image',None))
                        files.append(item_dict.get('image1',None))
                        files.append(item_dict.get('image2',None))
                        files.append(item_dict.get('image3',None))
                        files.append(item_dict.get('image4',None))
                        image =item_dict.get('image',None)
                        image1 =item_dict.get('image1',None)
                        if not image1 and not image:
                            msg = 'Please add image for the item.'
                            raise OrderReturnException(msg)

                        for file in files:
                            if file:
                                OrderReturnItemImage.objects.create(order_return_item=order_return_item,image=file)
                   
                    ReturnProductStockRecord.objects.create(
                        order_return=order_return, order_return_item=order_return_item, order=order, vendor_product=orderitem.vendor_product, quantity=return_quantity)
                else:
                    raise OrderReturnException('Cant Return More than order quantity !')
            else:
                orderitem=None
                for oi in order_items:
                    if oi.vendor_product == item_dict.get('vendor_product', None):
                        orderitem = oi
                assert orderitem
                order_return_item = OrderReturnItem.objects.create(
                        order_return=order_return, order=order, order_line=orderitem, vendor_product=orderitem.vendor_product, quantity=return_quantity,return_opt=return_opt,refund_opt=refund_opt)
        else:
            pass
    if error_return:
        msg = 'enter the data for return/replace'
        raise OrderReturnException(msg)

    return order_return

def get_return_items_list(order_items):
    ordered_product_ids = [oi.vendor_product.product.id for oi in order_items]
    ordered_product_ids = list(set(ordered_product_ids))


    order_return_window = OrderReturnPolicy.objects.first()
    assert order_return_window, "order return policy need to be setup !"

    today = timezone.now()
    order_delivery_date_dict = {}
    for oi in order_items:
        order_delivery_date_dict[oi.id] = oi.order.delivery_date
    return_items_list = []

    product_order_return_policy = VendorProductOrderReturnPolicy.objects.filter(
        vendor_product__product_id__in=ordered_product_ids)

    prod_return_window_dict = {}
    for i in product_order_return_policy:
        prod_return_window_dict[i.vendor_product.product.id] = i.return_window

    for order_item in order_items:
        order_item_id = order_item.id
        prod_id = order_item.vendor_product.product.id
        if int(prod_id) in prod_return_window_dict.keys():
            return_window = prod_return_window_dict[prod_id]
            delivery_date = order_delivery_date_dict.get(order_item_id)
            if delivery_date:
                date_diff = today - delivery_date
            # print("--------------------------",date_diff.days, return_window)
            if return_window >= date_diff.days:
                return_items_list.append(order_item_id)
        else:
            delivery_date = order_delivery_date_dict.get(order_item_id)
            if delivery_date:
                date_diff = today - delivery_date
                # print("hdjhhdshjh",date_diff.days, order_return_window.return_window)
            if order_return_window.return_window >= date_diff.days:
                return_items_list.append(order_item_id)

    return return_items_list

@login_required
def order_return_amount(request):
    quantity_to_return = request.GET.get("quantity_to_return")
    order_item_id = request.GET.get("order_item_id")
    order_item = OrderItem.objects.get(id=order_item_id)
    refund_amount = 0
    if order_item.quantity > 0:
        if order_item.quantity == int(quantity_to_return):
            refund_amount = order_item.item_total
        else:
            per_item = order_item.item_total / order_item.quantity
            refund_amount = per_item * int(quantity_to_return)
    data = {
        'refund_amount': refund_amount,
    }

    return JsonResponse(data)

@login_required
def order_return(request, order_id, template_name="registration/order_return_partial2.html"):
    order = get_object_or_404(Order.objects.select_related(), pk=order_id, user=request.user)
    order_items = OrderItem.objects.select_related('vendor_product').select_related('vendor_product__product').filter(
        order=order)

    order_items_list = list(order_items)
    avail_return_items_list = get_return_items_list(order_items_list)
    initial = {'comments': '', 'refund_amount': '0.00'}

    initial_return_items = []

    order_returned_dict = collections.defaultdict(list)
    order_return_items = OrderReturnItem.objects.filter(order=order)
    for order_return_item in order_return_items:
        order_returned_dict[order_return_item.order_line.id].append(order_return_item.quantity)

    # todo - fetch already returned items and their quantities
    for oi in order_items:
        if oi.id in avail_return_items_list:
            returned_quantity = 0
            if oi.id in order_returned_dict.keys():
                returned_quantity = sum(order_returned_dict[oi.id])
            avail_quant = oi.quantity - returned_quantity
            per_item_amt = oi.item_total / oi.quantity
            avail_amount = round(avail_quant * per_item_amt, 2)
            if avail_quant > 0:
                initial_return_items.append(
                    {'vendor_product': oi.vendor_product,
                     'actual_order_quantity': oi.quantity,
                     'quantity': avail_quant,
                     'vendor_product_name': oi.vendor_product.product.title,
                     'quantity_to_return': 0,
                     'return_this_item': False,
                     'item_total': avail_amount,
                     'order_item_id': oi.id,
                     'refund_amount': '0.00',
                     })

    if request.POST:
        order_return_item_formset = OrderReturnItemFormSet(request.POST)
        order_return_item_formset.extra = len(initial_return_items)
        # if order_return_form.is_valid() and order_return_item_formset.is_valid():
        if order_return_item_formset.is_valid():
            refund_opt = order_return_item_formset.cleaned_data
            for i in refund_opt:
                refund_opt = i.get("refund_opt")
            order_return_form = OrderReturn2Form(request.POST, refund_opt=refund_opt)
            if order_return_form.is_valid():
                try:
                    with transaction.atomic():
                        order_return = return_order_transaction(order_return_form.cleaned_data,
                                                                order_return_item_formset.cleaned_data, order, order_items,
                                                                request)

                except OrderReturnException as return_err:

                    # log
                    messages.add_message(request, messages.ERROR, return_err.message)
                    return render(request, "registration/order_return_partial2.html", locals())

                except Exception as e:
                    # log
                    # print e
                    logger.exception("Error occured while returning order")
                    messages.add_message(request, messages.ERROR, "Error occured")
                    return render(request, "registration/order_return_partial2.html", locals())
                    # raise e

                return HttpResponse("Order Return request has been  submitted.")
            else:

                print(order_return_form.errors)
                return render(request, "registration/order_return_partial2.html", locals())
        else:

            print(order_return_item_formset.errors)

            return render(request, "registration/order_return_partial2.html", locals())

            # return HttpResponseRedirect(reverse('return_detail', kwargs={'order_return_id': order_return.id}))
    else:
        # refund_form = RefundForm()
        order_return_form = OrderReturn2Form(initial=initial)
        order_return_item_formset = OrderReturnItemFormSet(initial=initial_return_items,
                                                           queryset=OrderReturnItem.objects.none())
        order_return_item_formset.extra = len(initial_return_items)

    return render(request, "registration/order_return_partial2.html", locals())

# @login_required
# def order_return(request, order_id, template_name="registration/order_return_partial.html"):

#     order=get_object_or_404(Order.objects.select_related(), pk=order_id, user=request.user)
#     order_items = OrderItem.objects.select_related().filter(order=order)

#     if request.POST:

#         form = OrderReturnForm(request.POST, instance=order)
#         orderitem_formset = OrderItemFormSet(request.POST, queryset=order_items)

#         if not form.is_valid():
#             print form.errors

#         if not orderitem_formset.is_valid():
#             print orderitem_formset.errors

#         if form.is_valid() and orderitem_formset.is_valid():
#             anything_to_return = False
#             for f in orderitem_formset:
#                 orderitem = f.save(commit=False)
#                 return_this_item = f.cleaned_data.get('return_this_item')
#                 return_quantity = f.cleaned_data.get('return_quantity')
#                 order_quantity = f.cleaned_data.get('quantity')

#                 if return_this_item:
#                     anything_to_return = True
#                     returned_qty = ReturnProductStockRecord.objects.filter(
#                         order=order, vendor_product=orderitem.vendor_product).aggregate(Sum('quantity'))

#                     if returned_qty['quantity__sum'] is None or (returned_qty['quantity__sum'] + return_quantity) <= order_quantity:
#                         pass
#                     else:
#                         messages.add_message(request, messages.INFO, 'The item might already have been returned.Cant Return More than order quantity for product-%s by vendor-%s. order quantity-%s. return quantity-%s .!' % (
#                             orderitem.vendor_product, order.vendor, order_quantity, return_quantity))
#                         return render(request, "registration/order_return_partial.html", {
#                             "order_id" : order_id,
#                             "form": form,
#                             "orderitem_formset": orderitem_formset,
#                         } )

#             if not anything_to_return:

#                 messages.add_message(
#                     request, messages.INFO, 'Nothing to return !!!')
#                 return render(request, "registration/order_return_partial.html", {
#                     "order_id" : order_id,
#                     "form": form,
#                     "orderitem_formset": orderitem_formset,
#                 } )

#             comments = form.cleaned_data.get('comments')
#             order_return = OrderReturn.objects.create(
#                 order=order, vendor_id=order.vendor_id, customer=request.user, comments=comments, status=OrderReturn.SUBMITTED)

#             for f in orderitem_formset:
#                 orderitem = f.save(commit=False)
#                 cleaned_data = f.cleaned_data
#                 return_this_item = cleaned_data.get('return_this_item')
#                 return_quantity = cleaned_data.get('return_quantity')
#                 order_quantity = cleaned_data.get('quantity')
#                 # if return_this_item:
#                 # print return_this_item
#                 # print return_quantity

#                 if return_this_item:
#                     returned_qty = ReturnProductStockRecord.objects.filter(
#                         order=order, vendor_product=orderitem.vendor_product).aggregate(Sum('quantity'))
#                     # returned_qty = ReturnProductStockRecord.objects.filter(
#                     #     order=order, vendor_id=order.vendor_id, product=orderitem.product).aggregate(Sum('quantity'))
#                     # print returned_qty['quantity__sum']

#                     if returned_qty['quantity__sum'] is None or (returned_qty['quantity__sum'] + return_quantity) <= order_quantity:
#                         stock_issue = ProductStockIssue.objects.select_related().get(
#                             order_line=orderitem)
#                         order_return_item = OrderReturnItem.objects.create(
#                             order_return=order_return, order=order, order_line=orderitem, vendor_product=orderitem.vendor_product, stock_record=stock_issue.stock_record, quantity=return_quantity)

#                         ReturnProductStockRecord.objects.create(
#                             order_return=order_return, order_return_item=order_return_item, order=order, vendor_product=orderitem.vendor_product, quantity=return_quantity)
#                     else:
#                         messages.add_message(
#                             request, messages.INFO, 'Cant Return More than order quantity !')
#                         return render(request, "registration/order_return_partial.html", {
#                             "order_id" : order_id,
#                             "form": form,
#                             "orderitem_formset": orderitem_formset,
#                         } )
#             return HttpResponse("Order Return request has been  submitted.")
#             # return HttpResponseRedirect(reverse('return_detail', kwargs={'order_return_id': order_return.id}))
#     else:

#         form = OrderReturnForm(instance=order)
#         orderitem_formset = OrderItemFormSet(queryset=order_items)

#     return render(request, "registration/order_return_partial.html", {
#             "order_id" : order_id,
#             "form": form,
#             "orderitem_formset": orderitem_formset,
#         } )

@login_required
def return_detail(request, order_return_id, template_name="registration/return_detail.html"):
    #company_profile = CompanyProfile.objects.first()
    order_return = OrderReturn.objects.select_related().get(pk=order_return_id)

    order_return=get_object_or_404(OrderReturn.objects.select_related(), pk=order_return_id, customer=request.user)

    # order = get_object_or_404(Order, id=order_id, user=request.user)
    # page_title = 'Order Details for Order #' + order_id
    order_return_items = OrderReturnItem.objects.select_related().filter(
        order_return=order_return)
    return render(request, template_name, locals()  )


#not used
# def username_change(request, template_name="registration/username_change.html"):
#     #company_profile = CompanyProfile.objects.first()
#     if request.method == 'POST':
#         form = UsernameChangeForm(request.POST)
#         if form.is_valid():

#             new_username = request.POST['new_username']
#             current_username =  request.POST['current_username']

#             User.objects.filter(username=current_username).update(username=new_username)
#             messages.add_message(request, messages.INFO, 'Username successfully changed.')
#             url = reverse('your_account')
#             return HttpResponseRedirect(url)
#     else:
#         form = UsernameChangeForm(initial={'current_username': request.user.username})
#         # form = UsernameChangeForm()

#     page_title = 'Change Username'
#     return render(request, template_name, locals()  )

def vendor_register_confirm(request, activation_key):
    #company_profile = CompanyProfile.objects.first()
    #check if user is already logged in and if he is redirect him to some other url, e.g. home
    if request.user.is_authenticated:
        # url = reverse('your_account')
        HttpResponseRedirect('/admin')

    # check if there is UserProfile which matches the activation key (if not then display 404)
    vendor_admin_user = get_object_or_404(VendorAdminUser, activation_key=activation_key)

    #check if the activation key has expired, if it hase then render confirm_expired.html
    if vendor_admin_user.key_expires < timezone.now():
        return render(request, 'registration/confirm_expired.html'   )

    #if the key hasn't expired save user and set him as active and render some template to confirm activation
    user = vendor_admin_user.user
    user.is_active = True
    user.save()

    return render(request, 'registration/vendor_admin_confirm.html'  )

def register_confirm(request, activation_key):
    #company_profile = CompanyProfile.objects.first()
    #check if user is already logged in and if he is redirect him to some other url, e.g. home
    if request.user.is_authenticated:
        url = reverse('your_account')
        HttpResponseRedirect(url)

    # check if there is UserProfile which matches the activation key (if not then display 404)
    user_profile = get_object_or_404(UserProfile, activation_key=activation_key)
    #check if the activation key has expired, if it hase then render confirm_expired.html
    if user_profile.key_expires < timezone.now():
        return render(request, 'registration/confirm_expired.html'   )

    #if the key hasn't expired save user and set him as active and render some template to confirm activation
    user = user_profile.user
    user.is_active = True
    user.save()

    return render(request, 'registration/confirm.html'  )

def register_success(request):
    #company_profile = CompanyProfile.objects.first()
    return render(request, 'registration/register_success.html'  )

def about_us(request):
    return render(request, 'registration/about_us.html'  )

def terms_and_conditions(request):
    return render(request, 'registration/terms_and_conditions.html'  )


from support.models import HelpCategory
def faq(request):
    faqs = HelpCategory.objects.filter(category__iexact=settings.FAQ_CATEGORY)
    # print(faqs,'adasasa')
    context = {'faqs':faqs}
    return render(request,'registration/faq.html',context )

def privacy_policy(request):
    return render(request, 'registration/privacy_policy.html'  )

def privacy_policy_mobile_app(request):
    return render(request, 'registration/privacy_policy_mobile_app.html'  )

def ajax_login(request, template_name='accounts/login.html'):
    if request.is_ajax and request.method == 'GET':
        if 'req_type' in request.GET:
            req = request.GET['req_type']
            if req == 'login':
                t = loader.get_template('accounts/form_login.html')
                context = {}
                request_context = RequestContext(request, context)
                return HttpResponse(t.template.render(request_context))
        else:
            next = request.GET.get('next', '/')
            return render(request, template_name, locals())
    elif request.method == 'POST' and request.is_ajax:
        form = AuthenticationForm(request, request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            # if settings.ECOMM_COUNTRY == "IN":
            if '@' in username:
                user=User.objects.get(email=username)
                user = authenticate(username=user, password=password)
            else:
                user = authenticate(username=username, password=password)
            # else:
            #     user = authenticate(username=username, password=password)        

                
            if user.is_active:
                login(request, user)
                if request.user.is_authenticated and request.user.is_staff == False and request.user.is_superuser ==False:
                    # CartItem.objects.filter(user=request.user,is_buy_now=True).delete()
                    cart_item_qs=CartItem.objects.filter(user=request.user,is_buy_now=False).order_by('-created')
                    cart_id=''
                    for cart in cart_item_qs[:1]:
                        cart_id= str(cart.cart_id)
                    request.session['cart_id'] = cart_id
                    try:
                        user_profile = UserProfile.objects.get(user=request.user)
                        request.session['user_pref_pincode'] = user_profile.shipping_zip
                    except UserProfile.DoesNotExist:
                        pass
                data = '/'
                if username == 'Brand_admin':
                    data = 'Brandadmin'
                elif request.user.is_staff == True and request.user.is_superuser == False:
                    data = 'staff'
                elif request.user.is_superuser == True:
                    data = 'admin'
        
                else:
                    data = '/'

                if request.POST.get('next'):
                    return HttpResponse(request.POST.get('next', data))
                else:
                    return HttpResponse(data)
            else:
                # Return a 'disabled account' error message
                return HttpResponseBadRequest(json.dumps("User is Inactive."))
        else:
            # Return an 'invalid login' error message.
            return HttpResponseBadRequest(json.dumps(form.errors))
    # Return an 'Invalid request' error message
    return HttpResponseBadRequest(json.dumps("Request Error Please Try again..."))

def ajax_signup(request, template_name='accounts/register.html'):
    if request.is_ajax and request.method == 'GET':
        if 'req_type' in request.GET:
            req = request.GET['req_type']
            if req == 'signup':
                t = loader.get_template('accounts/form_signup.html')
                context = {'USE_OTP':settings.USE_OTP}
                request_context = RequestContext(request, context)
                # print("request_context",request_context)
                return HttpResponse(t.template.render(request_context))
        else:
            next = request.GET.get('next', '/')
            return render(request, template_name, locals())
    elif request.method == 'POST' and request.is_ajax:
        # create a form instance and populate it with data from the request:
        user_pref_form = UserProfileForm(request.POST)
        form_dict = request.POST.copy()
        if  settings.ECOMM_COUNTRY == "UK":
            form_dict['username'] = form_dict['email']
        else:
            form_dict['username'] = form_dict['phone']
        form_dict['password1'] = form_dict['password']
        form_dict['password2'] = form_dict['password']

        # user_form =UserCreationForm()
        # print request.POST
        create_user_form = UserCreateForm(form_dict)
        if settings.EMAIL_MANDATORY:
            ex_user = User.objects.filter(email=form_dict['email'])
            if ex_user:
                resp = {'message': "", 'type': "error"}
                str_error = ""
                messages = {}
               
                resp['email'] = "There is already a user registered with this emailid !"
                status_code = status.HTTP_400_BAD_REQUEST
                return HttpResponse(json.dumps(resp), status=status_code)
   
        if user_pref_form.is_valid() and create_user_form.is_valid():
            city = user_pref_form.cleaned_data['city']

            # pref_vendors_form = UserPreferredVendorForm(request.POST, city=city)

            # check whether it's valid:
            # if user_pref_form.is_valid():# and create_user_form.is_valid():# \
                    # and pref_vendors_form.is_valid():

            user = None
            user_profile = None

            username = None
            email = None

            with transaction.atomic():
                if settings.ECOMM_COUNTRY == "UK":
                    username = form_dict['username']
                else:
                    username = form_dict['phone']
                email = form_dict['email']

                # save user ************
                user_form = UserCreateForm(form_dict)
                # user_form = UserCreationForm(form_dict)
                # user_form.is_valid()
                # print(user_form.errors)
                

                user = user_form.save(commit=False)
                user.is_active = True
                user.email = email
                user.save()

                salt = hashlib.sha1(str(random.random()).encode('utf-8')).hexdigest()[:5]
                activation_key = hashlib.sha1(str(salt + email).encode('utf-8')).hexdigest()
                key_expires = datetime.datetime.today() + datetime.timedelta(2)

                # save user profile ***********************

                user_profile_form = UserProfileForm(form_dict)
                # if not user_profile_form.is_valid():
                #     print user_profile_form.errors
                user_profile = user_profile_form.save(commit=False)

                if city:
                    user_profile.city_soundex_code = city.soundex_code

                # tag to user
                user_profile.user = user
                # update activation key and key expiration
                user_profile.activation_key = activation_key
                user_profile.key_expires = key_expires
                user_profile.save()

                # if none of vendors are selected, select all the preferred vendors for that city
                # for the customer *********
                # atleastOneVendorSelected = False
                # for field, value in form_dict.items():
                #     vendor_id = None
                #     if field.startswith('vendor:') and value == True:
                #         atleastOneVendorSelected = True

                # if atleastOneVendorSelected:
                #     for field, value in form_dict.items():
                #         vendor_id = None
                #         if field.startswith('vendor:') and value == True:
                #             vendor_id = field.split('vendor:', 1)[1]

                #             UserPreferredVendor.objects.create(user_profile=user_profile, vendor_id=vendor_id)

                # else:
                #     for field, value in form_dict.items():
                #         vendor_id = None
                #         if field.startswith('vendor:'):
                #             vendor_id = field.split('vendor:', 1)[1]

                #             UserPreferredVendor.objects.create(user_profile=user_profile, vendor_id=vendor_id)

                            # ****************************************************

            if user and user_profile:
                if settings.ECOMM_COUNTRY == "UK":
                    #assigning guest checkout orders to user 
                    orders = Order.objects.filter(email=user.email).update(user=user)
                # send mail for email confirmation ***************
                username = form_dict['username']
                email = form_dict['email']

                # AccountConfirmationThread(request, username,email, activation_key).start()
                context =  {'username': username, 'SITE_URL': SITE_URL,
                                                   'activation_key': activation_key}
                try:
                    send_mail_util('mailers_inline_css/account-confirmation.html', "Account confirmation", [email], request, context)
                except Exception as e:
                    logger.exception("error while sending account confirmation mail to customer")
                    # raise e

                context =  {'username': username, 'SITE_URL': SITE_URL, }
                try:
                    send_mail_util('mailers_inline_css/customer-registration.html', "Customer Registration", [EMAIL_SUPERADMIN_USER], request, context)
                except Exception as e:
                    logger.exception("error while sending customer-registration-mail-to-superadmin")
                    # raise e
                if settings.ECOMM_COUNTRY != "UK":
                    try:
                        mobiles = form_dict['phone']

                        message = "Thank you for choosing %s. We look forward to serve you." %SITE_NAME
                        SendMessage().send(mobiles, message)
                    except Exception as e:
                        logger.exception("error while sending account confirmation message to customer")

                return HttpResponse("Success")
            else:
                pass
                # print "some error occured."

            # else:
            #     print user_pref_form.errors
            #     # print create_user_form.errors

        else:
            # print("outer validation")
            resp = {'message': "", 'type': "error"}
            str_error = ""
            messages = {}
            for fld, errors in create_user_form.errors.as_data().items():
                if fld == "password2":
                    fld = "password"
                for err in errors:
                    str_error += str(err.message)
                resp[fld] = str_error
            status_code = status.HTTP_400_BAD_REQUEST
            return HttpResponse(json.dumps(resp), status=status_code)
            # print( user_pref_form.errors)
            # print create_user_form.errors
    # if a GET (or any other method) we'll create a blank form
    # else:
    #     return HttpResponseBadRequest("error")
    return HttpResponseBadRequest("error")

def ajax_logout(request):
    logout(request)
    return HttpResponseRedirect(request.GET.get('next', SITE_URL))

def custom_cart_opt1_add(request):
    user_profile = UserProfile.objects.get(user__username=request.user)
    # if "cancel" in request.POST:
    #     url = reverse('custom_cart_opt1')
    #     return HttpResponseRedirect(url)
    if request.method == 'POST':
        form = CustomerCartDescForm(request.POST)
        if form.is_valid():

            try:
                with transaction.atomic():

                    instance=form.save(commit=False)
                    instance.order_date= datetime.datetime.today()
                    instance.user_profile = user_profile
                    instance.save()

                    # cart_text = form.cleaned_data['cart_text']
                    # order_date = datetime.datetime.today()
                    # p = CustomerCartDesc(cart_text=cart_text, order_date=order_date,user_profile = user_profile)
                    # p.save()
                url = reverse('custom_cart_opt1')
                return HttpResponseRedirect(url)

            except Exception as e:
                import traceback; traceback.print_exc();
                messages.error(request , "Error Occured while Submitting data to server. Please check with System Admin.")

                # raise e
    else:
        form = CustomerCartDescForm()
    return render(request,'accounts/custom_cart_desc.html',{'form':form,'user_profile':user_profile })

def custom_cart_opt2_add(request):
    user_profile = UserProfile.objects.get(user__username=request.user)
    helper = ExampleFormSetHelper()
    # if "cancel" in request.POST:
    #     url = reverse('custom_cart_opt2')
    #     return HttpResponseRedirect(url)
    if request.method == 'POST':
        formset = CustomerCartItemFormSet(request.POST)

        if formset.is_valid():

            with transaction.atomic():
                order_date =CustomerCart.objects.create(user_profile = user_profile,order_date=datetime.datetime.today())
                for form in formset:
                    if form.cleaned_data.get('item'):
                        item = form.cleaned_data['item']
                        quantity = form.cleaned_data['quantity']
                        CustomerCartItem.objects.create(cust_cart=order_date,item=item, quantity=quantity)

            url = reverse('custom_cart_opt2')
            return HttpResponseRedirect(url)

    else:
        formset = CustomerCartItemFormSet()

        return render(request,'accounts/custom_cart_item.html',{'formset':formset,'user_profile':user_profile , 'helper' : helper,})

@attr.s
class CustCartShow(object):
    id = attr.ib()
    order_date = attr.ib()
    cart_id = attr.ib()
    cart_text = attr.ib(default=None)
    cart_items = attr.ib(default=attr.Factory(list))
    cart_id_show = attr.ib(default=False)

def custom_cart_opt1(request):
    carts_to_show = []
    carts = CustomerCartDesc.objects.filter(user_profile__user=request.user)
    for crt in carts:
        custcartshow = CustCartShow(
            id = crt.id,
            order_date = crt.order_date,
            cart_id = crt.cart_id,
            cart_text = crt.cart_text,
            cart_items = [],
            )
        if crt.cart_text:
            crt_itms = None
            crt_itms = CartItem.objects.filter(cart_id=crt.cart_id)
            if crt_itms:
                custcartshow.cart_id_show = True
            else:
                custcartshow.cart_id_show = False
        carts_to_show.append(custcartshow)
    return render(request,'accounts/custom_cart.html',{'carts':carts_to_show })

@attr.s
class CartItemData(object):
    item = attr.ib(default=None)
    quantity = attr.ib(default=None)

@attr.s
class CartItemMain(object):
    """docstring for CartItemMain"""
    order_date = attr.ib(default=None)
    id = attr.ib(default=None)
    cart_id = attr.ib(default=None)
    item_list = attr.ib(default=attr.Factory(list))

def custom_cart_opt2(request):
    carts_to_show = []
    carts = CustomerCart.objects.filter(user_profile__user=request.user)
    for crt in carts:
        custcartshow = CustCartShow(
            id = crt.id,
            order_date = crt.order_date,
            cart_id = crt.cart_id,
            cart_items = crt.cart_items.all(),
            )
        if crt.cart_id:
            crt_itms = None
            crt_itms = CartItem.objects.filter(cart_id=crt.cart_id)
            if crt_itms:
                custcartshow.cart_id_show = True
            else:
                custcartshow.cart_id_show = False
        carts_to_show.append(custcartshow)

    return render(request,'accounts/custom_cart2.html',{'carts':carts_to_show })

def custom_cart_opt1_edit(request, edit_id):
    post = CustomerCartDesc.objects.get(id=edit_id)
    user_profile = UserProfile.objects.get(user__username=request.user)
    # if "cancel" in request.POST:
    #     url = reverse('custom_cart_opt1')
    #     return HttpResponseRedirect(url)
    if request.method == 'POST':
        form = CustomerCartDescForm(request.POST,instance=post)
        if form.is_valid():
            cart_text = form.cleaned_data['cart_text']
            order_date = datetime.datetime.today()
            post.cart_text=cart_text
            post.order_date=order_date
            post.save()
            messages.success(request,"Successfully Edited")
            url = reverse('custom_cart_opt1')
            return HttpResponseRedirect(url)
    else:
        form = CustomerCartDescForm(instance=post)
    return render(request,'accounts/custom_cart_desc.html',{'post':post, 'form':form,})

def custom_cart_opt1_delete(request, delete_id):
    post = CustomerCartDesc.objects.get(id=delete_id)
    post.delete()
    messages.success(request,"Successfully Deleted")
    url = reverse('custom_cart_opt1')
    return HttpResponseRedirect(url)

def custom_cart_opt2_delete(request, delete_id):
    post = CustomerCart.objects.get(id=delete_id)
    post.delete()
    messages.success(request,"Successfully Deleted")
    url = reverse('custom_cart_opt2')
    return HttpResponseRedirect(url)

def custom_cart_opt2_edit(request, edit_id, ):
    post =CustomerCart.objects.get(id=edit_id)
    customercartitem_qs=CustomerCartItem.objects.filter(cust_cart=post)
    initial_data=list()
    for p in customercartitem_qs:
        tmp_dict={'item':p.item,'quantity':p.quantity, 'item_id':p.id}
        initial_data.append(tmp_dict)
    helper = ExampleFormSetHelper()
    # if "cancel" in request.POST:
    #     url = reverse('custom_cart_opt2')
    #     return HttpResponseRedirect(url)
    if request.method == 'POST':
        formset = CustomerCartItemFormSet(request.POST)
        if formset.is_valid():
            post.order_date=datetime.datetime.today()
            for form in formset:
                if form.cleaned_data.get('item'):
                    item = form.cleaned_data['item']
                    quantity = form.cleaned_data['quantity']
                    try:
                        item_id = form.cleaned_data['item_id']
                        if item_id:
                            item_inst=CustomerCartItem.objects.get(cust_cart=post,id=item_id)
                            item_inst.item=item
                            item_inst.quantity=quantity
                            item_inst.save()
                        else:
                            CustomerCartItem.objects.create(cust_cart=post,item=item, quantity=quantity)
                    except CustomerCartItem.DoesNotExist:
                        CustomerCartItem.objects.create(cust_cart=post,item=item, quantity=quantity)
            messages.success(request,"Successfully Edited")
            url = reverse('custom_cart_opt2')
            return HttpResponseRedirect(url)

    else:
        formset = CustomerCartItemFormSet(initial=initial_data)

        return render(request,'accounts/custom_cart_item.html',{'formset':formset,'helper' : helper,})

# ./manage.py notes
# Show all annotations like TODO, FIXME, BUG, HACK, WARNING, NOTE or XXX in your py and HTML files.

def ajax_mobile_validate(request):
    # XXX: used
    if request.method == 'GET' and request.is_ajax:
        return HttpResponse(status=status.HTTP_400_BAD_REQUEST)
    elif request.method == 'POST' and request.is_ajax:
        data = request.POST
        req_type = data.get('req_type')
        errors = {}

        phone = data.get('phone')

        if phone:
            if req_type == 'otp_verify' and (request.user is None or str(request.user) == 'AnonymousUser'):
                form = UserCreateForm({"username": phone, "password1": data.get("password"),
                                       "password2": data.get("password")})
            else:
                form = UserCreateForm({"username": phone})

            errors_dict = {}
            if settings.ECOMM_COUNTRY == "UK":
                country_code = '+44'
                country_name = 'GB'
            else:
                country_code = '+91'
                country_name = 'IN'

            if not phone.startswith(country_code):
                in_phone = country_code + phone
            else:
                in_phone = phone

            try:
                if settings.ECOMM_COUNTRY == "UK":
                    z = phonenumbers.parse(phone, country_name)  # phone number must include country code (e.g India '+91')
                else:
                    z = phonenumbers.parse(in_phone, country_name) 
                if phonenumbers.is_possible_number(z) and phonenumbers.is_valid_number(z):
                    pass
                else:
                    errors_dict['phone'] = 'This number is not valid'
                    return HttpResponseBadRequest(json.dumps(errors_dict))
            except NumberParseException:
                errors_dict['phone'] = 'This number is not valid'
                return HttpResponseBadRequest(json.dumps(errors_dict))

            if form.is_valid():
                pass
            else:
                if not settings.USE_OTP and 'username' in form.errors:
                    errors_dict = {"phone": form.errors["username"]}
                    return HttpResponseBadRequest(json.dumps(errors_dict))
                if req_type == 'otp_verify' and request.user is None:
                    return HttpResponseBadRequest(json.dumps(form.errors))
                elif req_type != 'otp_verify' and "username" in form.errors:
                    errors_dict = {"phone": form.errors["username"]}
                    return HttpResponseBadRequest(json.dumps(errors_dict))
        if not settings.USE_OTP:
            resp = {'message': "", 'type': "success"}
            status_code = status.HTTP_200_OK
            return HttpResponse(json.dumps(resp), status=status_code)
        if req_type == 'otp_req':
            if "phone" in data and data["phone"] is not None:
                # commented for testing, need to uncomment *********
                # otp = randint(100000, 999999)
                mobile = data["phone"]
                # otp_message = "Dear Customer, %s is your OTP(One Time Password) to authenticate your mobile number to %s . Please Do not share it with anyone." %(otp, SITE_NAME)

                status_code, otp = SendMessage().send_otp(mobile)
                # SendMessage().send(mobile, otp_message)

                try:
                    mobileotp = MobileOTP.objects.get(phone=mobile)
                    mobileotp.otp = otp
                    mobileotp.save()
                except MobileOTP.DoesNotExist:
                    MobileOTP.objects.create(otp=otp,phone=mobile)
                    
                # status_code = status.HTTP_200_OK
                resp = {}
                if status_code == status.HTTP_200_OK:
                    resp["type"] = "success"
                    resp["message"] = "OTP sent successfully."
                else:
                    resp["message"] = 'Something went wrong please try again.'
                    resp["type"] = "error"
                # print(status_code)


                # old msg91 code------------------------

                # send_otp = SendOTP()
                # if "email" in data and data["email"] is not None:
                #     try:
                #         validate_email(data["email"])
                #         resp = send_otp.send(mobile=data["phone"], email=data["email"])
                #     except ValidationError:
                #         resp = send_otp.send(mobile=data["phone"])
                # else:
                #     resp = send_otp.send(mobile=data["phone"])

                # resp = {'message': "", 'type': "success"}
                # if resp.get('type', '') == 'success':
                    # status_code = status.HTTP_200_OK
                # else:
                #     resp['message'] = 'Something went wrong please try again.'
                #     status_code = status.HTTP_400_BAD_REQUEST
                return HttpResponse(json.dumps(resp), status=status_code)
            else:
                return HttpResponseBadRequest(json.dumps({"phone": "This field required."}),
                                              status=status.HTTP_400_BAD_REQUEST)
        if req_type == 'otp_verify':
            if "phone" in data and data["phone"] is not None:
                mobile = data["phone"]
                if "otp" in data and data["otp"] is not None:
                    otp = data["otp"]
                    if len(otp) != 6:
                        errors["otp"] = "Enter 6 digit valid otp."

                    else:
                        resp = {'message': "", 'type': "success"}
                        mobileotp = None
                        try:
                            mobileotp = MobileOTP.objects.get(phone=mobile)
                        except MobileOTP.DoesNotExist:
                            resp['otp'] = '! Please check OTP entered is correct.'
                            status_code = status.HTTP_400_BAD_REQUEST
                        if mobileotp and str(mobileotp.otp) == str(otp):
                            status_code = status.HTTP_200_OK

                        else:
                            resp['otp'] = '! Please check OTP entered is correct.'
                            status_code = status.HTTP_400_BAD_REQUEST
                        return HttpResponse(json.dumps(resp), status=status_code)

                    # old msg91 code------------------------
                    # if len(otp) == int(settings.MSG91_OTP_LENGTH):
                    #     # commented for testing, need to uncomment *********
                    #     send_otp = SendOTP()
                    #     resp = send_otp.verify(mobile=data["phone"], otp=otp)
                    #     resp = {'message': "", 'type': "success"}
                    #     if resp.get('type', '') == 'success':
                    #         status_code = status.HTTP_200_OK
                    #     else:
                    #         status_code = status.HTTP_400_BAD_REQUEST
                    #         resp['otp'] = '! Please check OTP entered is correct.'
                    #         resp['message'] = str(resp.get('message', '')).replace('_', ' ').capitalize()
                    #     return HttpResponse(json.dumps(resp), status=status_code)
                    # else:
                    #     errors["otp"] = "Enter " + settings.MSG91_OTP_LENGTH + " digit valid otp."
                else:
                    errors["otp"] = "This field required."
            else:
                errors["phone"] = "This field required."
            return HttpResponseBadRequest(json.dumps(errors), status=status.HTTP_400_BAD_REQUEST)

        if req_type == 'otp_resend':
            errors = {}
            if "phone" in data and data["phone"] is not None:
                mobile = data["phone"]
                status_code, otp = SendMessage().send_otp(mobile)
                
                # otp = randint(100000, 999999)
                # mobile = data["phone"]
                # otp_message = "Dear Customer, %s is your OTP(One Time Password) to authenticate your mobile number to %s . Please Do not share it with anyone." %(otp, SITE_NAME)

                # SendMessage().send(mobile, otp_message)

                try:
                    mobileotp = MobileOTP.objects.get(phone=mobile)
                    mobileotp.otp = otp
                    mobileotp.save()
                except MobileOTP.DoesNotExist:
                    MobileOTP.objects.create(otp=otp,phone=mobile)
                
                resp = {}
                if status_code == status.HTTP_200_OK:
                    resp["type"] = "success"
                    resp["message"] = "OTP sent successfully."
                else:
                    resp["message"] = 'Something went wrong please try again.'
                    resp["type"] = "error"  
                # status_code = status.HTTP_200_OK
                
                return HttpResponse(json.dumps(resp), status=status_code)

                # old msg91 code------------------------
                # if "retrytype" in data and data["retrytype"] is not None:
                #     send_otp = SendOTP()
                #     resp = send_otp.resend(mobile=data["phone"], retrytype=data["retrytype"])
                #     # resp = {'message': "386c72726777323731383237", 'type': "success"}
                #     return HttpResponse(json.dumps(resp), status=status.HTTP_200_OK)
                # else:
                #     errors["retrytype"] = "This field required."

            else:
                errors["phone"] = "This field required."
            return HttpResponseBadRequest(json.dumps(errors), status=status.HTTP_400_BAD_REQUEST)

@login_required
def mobile_update_as_username_info(request, template_name="accounts/update_mobile_username.html"):
    user_profile = profile.retrieve(request)
    user = request.user
    phone = request.POST.get('phone')
    errors_dict = {}
    if request.method == 'POST':
        if user.is_authenticated:
            if not phone.startswith('+91'):
                in_phone = '+91' + phone
            else:
                in_phone = phone

            try:
                z = phonenumbers.parse(in_phone, 'IN')
                if phonenumbers.is_possible_number(z) and phonenumbers.is_valid_number(z):
                    user_profile.phone = phone
                    user.username = phone
                    user.save()
                    return HttpResponse('OK')
                else:
                    errors_dict['phone'] = 'This number is not valid'
            except NumberParseException as e:
                errors_dict['phone'] = 'This number is not valid'
            return HttpResponseBadRequest(json.dumps(errors_dict))
    else:
        form = UserProfileForm(instance=user_profile)

    page_title = 'Update Mobile Number'
    return render(request, template_name, locals())

@login_required
def your_account(request, template_name="accounts/your_account.html"):
    return render(request, template_name, locals())

@attr.s
class OrderItemInfo(object):
    order_item_id = attr.ib()
    order_item = attr.ib()
    product_id = attr.ib()
    return_quantity_sum = attr.ib()
    can_return = attr.ib(default=False)

@attr.s
class OrderInfo(object):
    order_id = attr.ib()
    order = attr.ib()
    order_item_list = attr.ib(default=attr.Factory(list))

def order_return_sum(order_dict,return_items_list):
    order_return_window = OrderReturnPolicy.objects.first()
    today = timezone.now()
    order_list = []
    for order_id, order in order_dict.items():
        orderinfo = OrderInfo(
        order_id = order_id,
        order=order
        )
        order_return = OrderReturn.objects.filter(order=order)
        order_return_items = OrderReturnItem.objects.filter(order_return__in=order_return).select_related('vendor_product').select_related('vendor_product__product')
        order_item_return = collections.defaultdict(list)
        return_quantity_sum = 0
        for oi in order_return_items:
            order_item_return[oi.order_line.id].append(oi.quantity)
        order_item_list = []
        for order_item in order.order_items.all().select_related('vendor_product').select_related('vendor_product__product'):
            order_item_id = order_item.id
            date_diff = today - order_item.order.delivery_date
            if order_return_window.return_window >= date_diff.days:
                if order_item_id in return_items_list and order_item_id in order_item_return.keys():
                    orderiteminfo=OrderItemInfo(
                            order_item_id = order_item_id,
                            order_item = order_item,
                            product_id = order_item.vendor_product.product.id,
                            return_quantity_sum = sum(order_item_return[order_item_id]),
                            can_return = True,
                            )
                else:
                     orderiteminfo=OrderItemInfo(
                            order_item_id = order_item_id,
                            order_item = order_item,
                            product_id = order_item.vendor_product.product.id,
                            return_quantity_sum = return_quantity_sum,
                            can_return = True,
                            )
            else:
                orderiteminfo=OrderItemInfo(
                            order_item_id = order_item_id,
                            order_item = order_item,
                            product_id = order_item.vendor_product.product.id,
                            return_quantity_sum = return_quantity_sum,
                            can_return = False,
                            )

            order_item_list.append(orderiteminfo)

        orderinfo.order_item_list = order_item_list
        order_list.append(orderinfo)
    order_list.sort(reverse = True)
    return order_list

@login_required
def your_orders(request, template_name="accounts/your_orders.html"):
    time_periods = [{"value": "last30", "text": "last 30 days"}, {"value": "months-6", "text": "past 6 months"}]
    for year in reversed(range(request.user.date_joined.year, (datetime.datetime.now().year + 1))):
        time_periods.append({"value": "year-" + str(year), "text": str(year)})

    order_filters = [{"filter": "months-6", "text": "Orders"},]

    submitted = Order.SUBMITTED
    processed = Order.PROCESSED
    shipped = Order.SHIPPED
    cancelled = Order.CANCELLED
    completed = Order.COMPLETED

    order_status_headings = {
        submitted: "Submitted",
        processed: "Processed",
        shipped: "Shipped",
        cancelled: "Cancelled",
        completed: "Delivered"
    }

    order_return_status_headings = {
        OrderReturn.SUBMITTED: "Return/Replace Submitted",
        OrderReturn.APPROVED: "Return/Replace Approved",
        OrderReturn.DECLINED: "Return/Replace Declined"
    }

    orders_qs = []
    heading_text = "Your Orders"

    order_filter = None
    search_text = None
    search = False
    time_filter = False
    open_orders = False
    return_orders = False
    cancelled_orders = False

    today = timezone.now()
    last_7_days_from_today = today + relativedelta(days=-7)
    last_15_days_from_today = today + relativedelta(days=-15)
    last_30_days_from_today = today + relativedelta(months=-1)
    this_month_start = today + relativedelta(months=-1, day=1, hour=0, minute=0, second=0, microsecond=0)
    last_month_till_prev_month = today + relativedelta(day=1, hour=0, minute=0, second=0, microsecond=0)
    last_six_months_from_today = today + relativedelta(months=-6, hour=0, minute=0, second=0, microsecond=0)
    lst_six_months_till_prev_month = today + relativedelta(months=-6, day=1, hour=0, minute=0, second=0,
                                                           microsecond=0)

    if request.method == 'GET' and "orderFilter" in request.GET:
        order_filter = request.GET.get("orderFilter")

    if request.method == 'GET' and "search" in request.GET:
        search = True
        search_text = request.GET.get("search")
        heading_text = "Search Results"

    if search:
        # orders_qs = []

        # search in product title, order number, address, or recipient
        orders_items = OrderItem.objects.select_related().filter(order__user=request.user).filter(
            reduce(operator.or_, [Q(order__id__icontains=search_text),
                                  Q(title__icontains=search_text),
                                  Q(order__vendor_title__icontains=search_text),
                                  Q(order__shipping_name__icontains=search_text),
                                  Q(order__shipping_address_1__icontains=search_text),
                                  Q(order__shipping_address_2__icontains=search_text),
                                  Q(order__shipping_city_name__icontains=search_text),
                                  Q(order__shipping_state_name__icontains=search_text)]
                   )
        )

        found_orders_count = orders_items.values_list('order_id').distinct().count()

        # orders_items = OrderItem.objects.select_related().filter(order__user=request.user).filter(
        #     Q(title__icontains=search_text))

        return render(request, template_name, locals())

    else:
        if order_filter == "open":
            open_orders = True
            heading_text = "Open Orders"
            orders_qs = Order.objects.prefetch_related('vendor').select_related() \
                .filter(user=request.user, status=processed).order_by('-created')
            order_id = request.GET.get('orderId')
        else:
            if order_filter is None:
                order_filter = "months-6"

            time_filter = True

            start = last_six_months_from_today
            end = today
            year = None
            criteria= Q(Q(status=cancelled) & Q(cancel_reason__isnull=False)) | Q(status__in=[submitted, processed, shipped, completed])
            order_id = request.GET.get('orderId')
            orders_qs = Order.objects.prefetch_related('vendor') \
                .filter(criteria,user=request.user) \
                .order_by('-created')
            order_delivery_date_dict = {}
            ordered_product_ids = []
            order_item_dict = collections.defaultdict(list)
            order_dict = {}
            check_order_items_list = []
            for order in orders_qs:
                order_dict[order.id]=order
                for oi in order.order_items.all():
                    check_order_items_list.append(oi)
                    order_item_dict[oi.id].append(oi.vendor_product.product.id)
                    ordered_product_ids.append(oi.vendor_product.product.id)
            return_items_list = get_return_items_list(check_order_items_list)

            order_list = order_return_sum(order_dict,return_items_list)
            if order_filter == "last30":
                start = last_30_days_from_today
            elif order_filter == "months-6":
                start = last_six_months_from_today
            elif order_filter.startswith("year-"):
                year = order_filter.replace("year-", "")

            if year:
                orders_qs = orders_qs.filter(created__year=year)

            else:
                orders_qs = orders_qs.filter(created__gte=start, created__lte=end)
        order_return_form = OrderReturn2Form()
        order_return_item_formset = OrderReturnItemFormSet()
        order_cancel_form = OrderCancel2Form()
        order_cancel_form_cod = OrderCancel3Form()
        refund_form = RefundForm()

    return render(request, template_name, locals())

@login_required
def track_package_progress(request, template_name="accounts/trackpackage.html"):
    order_id = request.GET.get('orderId')
    shipment_id = request.GET.get('shipmentId')
    orderitem_id = request.GET.get('itemId')

    order = get_object_or_404(Order, pk=order_id)
    shipments = Shipment.objects.select_related('order').filter(order=order, trackingorwaybill__tracking_or_waybill_no=shipment_id)

    order_item = get_object_or_404(OrderItem, pk=orderitem_id, order=order)

    out_for_delivery_status_code = '006'

    f_shipment = None
    r_shipment = None
    shipment_current_status = None
    shipment_out_for_delivery_status = None
    is_out_for_delivery = False

    order_shipped_date = None

    order_submitted = Order.SUBMITTED
    order_processed = Order.PROCESSED
    order_shipped = Order.SHIPPED
    order_cancelled = Order.CANCELLED
    order_completed = Order.COMPLETED

    pickup_registered = Shipment.PICKUP_REGISTERED
    in_progress = Shipment.IN_PROGRESS
    pickup_done = Shipment.PICKUP_DONE
    pickup_not_done = Shipment.PICKUP_NOT_DONE
    pickup_cancelled = Shipment.PICKUP_CANCELLED
    in_transit = Shipment.IN_TRANSIT
    ndr = Shipment.NDR
    delivered = Shipment.DELIVERED
    in_rto = Shipment.IN_RTO
    rto_delivered = Shipment.RTO_DELIVERED
    cancelled = Shipment.CANCELLED

    progress_tracking_switcher = {
        pickup_registered: {
            1: {"start": "ORDERED", "end": "SHIPPED", "reached": "reached", "percent_complete": "25",
                "milestone": "alpha", "class": "reached lastReached"},
            2: {"start": "SHIPPED", "end": "OUT_FOR_DELIVERY", "reached": "notReached", "percent_complete": "0",
                "milestone": "beta", "class": "notReached"},
            3: {"start": "OUT_FOR_DELIVERY", "end": "DELIVERED", "reached": "notReached", "percent_complete": "0",
                "milestone": "beta", "class": "notReached"},
            4: {"start": "DELIVERED", "end": "DELIVERED", "reached": "notReached", "percent_complete": "0",
                "milestone": "beta", "class": "notReached last-milestone"}
        },
        in_progress: {
            1: {"start": "ORDERED", "end": "SHIPPED", "reached": "reached", "percent_complete": "60",
                "milestone": "alpha", "class": "reached lastReached"},
            2: {"start": "SHIPPED", "end": "OUT_FOR_DELIVERY", "reached": "notReached", "percent_complete": "0",
                "milestone": "beta", "class": "notReached"},
            3: {"start": "OUT_FOR_DELIVERY", "end": "DELIVERED", "reached": "notReached", "percent_complete": "0",
                "milestone": "beta", "class": "notReached"},
            4: {"start": "DELIVERED", "end": "DELIVERED", "reached": "notReached", "percent_complete": "0",
                "milestone": "beta", "class": "notReached last-milestone"}
        },
        pickup_done: {
            1: {"start": "ORDERED", "end": "SHIPPED", "reached": "reached", "percent_complete": "90",
                "milestone": "alpha", "class": "reached lastReached"},
            2: {"start": "SHIPPED", "end": "OUT_FOR_DELIVERY", "reached": "notReached", "percent_complete": "0",
                "milestone": "beta", "class": "notReached"},
            3: {"start": "OUT_FOR_DELIVERY", "end": "DELIVERED", "reached": "notReached", "percent_complete": "0",
                "milestone": "beta", "class": "notReached "},
            4: {"start": "DELIVERED", "end": "DELIVERED", "reached": "notReached", "percent_complete": "0",
                "milestone": "beta", "class": "notReached last-milestone"}
        },
        in_transit: {
            1: {"start": "ORDERED", "end": "SHIPPED", "reached": "reached", "percent_complete": "100",
                "milestone": "beta", "class": "reached"},
            2: {"start": "SHIPPED", "end": "OUT_FOR_DELIVERY", "reached": "reached", "percent_complete": "25",
                "milestone": "alpha", "class": "reached lastReached"},
            3: {"start": "OUT_FOR_DELIVERY", "end": "DELIVERED", "reached": "notReached", "percent_complete": "0",
                "milestone": "beta", "class": "notReached"},
            4: {"start": "DELIVERED", "end": "DELIVERED", "reached": "notReached", "percent_complete": "0",
                "milestone": "beta", "class": "notReached last-milestone"}
        },
        ndr: {
            1: {"start": "ORDERED", "end": "SHIPPED", "reached": "reached", "percent_complete": "100",
                "milestone": "beta", "class": "reached"},
            2: {"start": "SHIPPED", "end": "OUT_FOR_DELIVERY", "reached": "reached", "percent_complete": "50",
                "milestone": "alpha", "class": "reached lastReached"},
            3: {"start": "OUT_FOR_DELIVERY", "end": "DELIVERED", "reached": "notReached", "percent_complete": "0",
                "milestone": "beta", "class": "notReached"},
            4: {"start": "DELIVERED", "end": "DELIVERED", "reached": "notReached", "percent_complete": "0",
                "milestone": "beta", "class": "notReached last-milestone"}
        },
        True: {
            1: {"start": "ORDERED", "end": "SHIPPED", "reached": "reached", "percent_complete": "100",
                "milestone": "beta", "class": "reached"},
            2: {"start": "SHIPPED", "end": "OUT_FOR_DELIVERY", "reached": "reached", "percent_complete": "100",
                "milestone": "beta", "class": "reached"},
            3: {"start": "OUT_FOR_DELIVERY", "end": "DELIVERED", "reached": "reached", "percent_complete": "25",
                "milestone": "alpha", "class": "reached lastReached"},
            4: {"start": "DELIVERED", "end": "DELIVERED", "reached": "notReached", "percent_complete": "0",
                "milestone": "beta", "class": "notReached last-milestone"}
        },
        delivered: {
            1: {"start": "ORDERED", "end": "SHIPPED", "reached": "reached", "percent_complete": "100",
                "milestone": "beta", "class": "reached"},
            2: {"start": "SHIPPED", "end": "OUT_FOR_DELIVERY", "reached": "reached", "percent_complete": "100",
                "milestone": "beta", "class": "reached"},
            3: {"start": "OUT_FOR_DELIVERY", "end": "DELIVERED", "reached": "reached", "percent_complete": "100",
                "milestone": "beta", "class": "reached"},
            4: {"start": "DELIVERED", "end": "DELIVERED", "reached": "reached", "percent_complete": "0",
                "milestone": "alpha", "class": "reached lastReached last-milestone"}
        }
    }

    for s in shipments:
        if s.shipment_type == Shipment.FORWARD:
            f_shipment = s
            result_list = []
            if f_shipment:
                username = settings.ECOMEXPRESS_ID
                password = settings.ECOMEXPRESS_KEY

                conn = HTTPConnection("plapi.ecomexpress.in")
                params = urllib.urlencode({
                    "username": username, "password": password,
                    "awb": f_shipment.trackingorwaybill.tracking_or_waybill_no
                })
                headers = {"Content-type": "application/x-www-form-urlencoded", "Accept": "text/plain"}
                conn.request("POST", "/track_me/api/mawbd/", body=params, headers=headers)
                response = conn.getresponse()

                data = response.read()
                # data = '<ecomexpress-objects version="1.0"> <object pk="1" model="awb"> <field type="BigIntegerField" name="awb_number">106752031</field> <field type="CharField" name="orderid">706409098-001</field> <field type="FloatField" name="actual_weight">0.5</field> <field type="CharField" name="origin">DELHI-DSW</field> <field type="CharField" name="destination">DELHI-DSW</field> <field type="CharField" name="current_location_name">DELHI-DSW</field> <field type="CharField" name="current_location_code">DSW</field> <field type="CharField" name="customer">Ecom Express Private Limited - 32012</field> <field type="CharField" name="consignee">Suraj Sud</field> <field type="CharField" name="pickupdate">19-Dec-2017</field> <field type="CharField" name="status">Delivered / Closed</field> <field type="CharField" name="tracking_status">Delivered</field> <field type="CharField" name="reason_code">999 - Delivered</field> <field type="CharField" name="reason_code_description">Delivered</field> <field type="CharField" name="reason_code_number">999</field> <field type="CharField" name="receiver">flip kart (09090909) : Android</field> <field type="CharField" name="expected_date">27-Feb-2019</field> <field type="CharField" name="last_update_date">19-Dec-2017</field> <field type="CharField" name="delivery_date">2017-12-19 11:22:00</field> <field type="CharField" name="ref_awb">106752025</field> <field type="CharField" name="rts_shipment">1</field> <field type="CharField" name="system_delivery_update">2017-12-19 11:23:17</field> <field type="CharField" name="rts_system_delivery_status">Undelivered</field> <field type="CharField" name="rts_reason_code_number">777</field> <field type="CharField" name="rts_last_update">19 Dec, 2017, 10:54 </field> <field type="CharField" name="pincode">110037</field> <field type="CharField" name="city">DELHI</field> <field type="CharField" name="state">New Delhi</field> <field name="scans"> <object pk="1" model="scan_stages"> <field type="DateTimeField" name="updated_on">19 Dec, 2017, 11:23 </field> <field type="CharField" name="status">Shipment delivered</field> <field type="CharField" name="reason_code">999 - Delivered</field> <field type="CharField" name="reason_code_number">999</field> <field type="CharField" name="scan_status">HOLD</field> <field type="CharField" name="location">DSW</field> <field type="CharField" name="location_city">DELHI</field> <field type="CharField" name="location_type">Service Center</field> <field type="CharField" name="city_name">DELHI</field> <field type="CharField" name="Employee">Dhananjay Kumar - 33003</field> </object> <object pk="2" model="scan_stages"> <field type="DateTimeField" name="updated_on">19 Dec, 2017, 10:57 </field> <field type="CharField" name="status"> Shipment out for delivery, assigned to Employeesantoshkumar </field> <field type="CharField" name="reason_code"> - </field> <field type="CharField" name="reason_code_number">006</field> <field type="CharField" name="scan_status">OUT</field> <field type="CharField" name="location">DSW</field> <field type="CharField" name="location_city">DELHI</field> <field type="CharField" name="location_type">Service Center</field> <field type="CharField" name="city_name">DELHI</field> <field type="CharField" name="Employee">santosh kumar - 32578</field> </object><object pk="3" model="scan_stages"> <field type="DateTimeField" name="updated_on">19 Dec, 2017, 10:56 </field> <field type="CharField" name="status">Shipment in-scan at DC</field> <field type="CharField" name="reason_code"> - </field> <field type="CharField" name="reason_code_number">005</field> <field type="CharField" name="scan_status">IN</field> <field type="CharField" name="location">DSW</field> <field type="CharField" name="location_city">DELHI</field> <field type="CharField" name="location_type">Service Center</field> <field type="CharField" name="city_name">DELHI</field> <field type="CharField" name="Employee">santosh kumar - 32578</field> </object> <object pk="4" model="scan_stages"> <field type="DateTimeField" name="updated_on">19 Dec, 2017, 10:54 </field> <field type="CharField" name="status">Shipment Picked Up</field> <field type="CharField" name="reason_code">777 - RTS - Return To Shipper</field> <field type="CharField" name="reason_code_number">0011</field> <field type="CharField" name="scan_status">HOLD</field> <field type="CharField" name="location">DSW</field> <field type="CharField" name="location_city">DELHI</field> <field type="CharField" name="location_type">Service Center</field> <field type="CharField" name="city_name">DELHI</field> <field type="CharField" name="Employee">santosh kumar - 32578</field> </object> </field> </object> </ecomexpress-objects>'
                try:
                    json_data = json.loads(xml_to_json(data))

                    ecomexpress_objects = json_data.get('ecomexpress-objects', None)
                    object = ecomexpress_objects.get('object', None)
                    ecom_objects = ecomexpress_objects.get('ecomexpress-objects', None)
                    if object:
                        objects = object.get('object', None)
                        if objects and len(objects) > 0:
                            shipment_info = {}
                            scans = []
                            for obj in objects:
                                if isinstance(obj['field'], list):
                                    field = obj['field']
                                    for o in field:
                                        sobjs = o.get('object')
                                        sobj_info = {}
                                        for sobj in sobjs:
                                            sobj_info.update({sobj.get('name', None): sobj.get('field')})
                                        scans.append(sobj_info)
                                else:
                                    shipment_info.update({obj.get('name', None): obj.get('field')})
                            result_list.append((shipment_info, scans))

                    if ecom_objects:
                        for ecom_obj in ecom_objects:
                            if ecom_obj:
                                objects = ecom_obj.get('object', None)
                                if objects and len(objects) > 0:
                                    shipment_info = {}
                                    scans = []
                                    for obj in objects:
                                        if isinstance(obj['field'], list):
                                            field = obj['field']
                                            for o in field:
                                                sobjs = o.get('object')
                                                sobj_info = {}
                                                for sobj in sobjs:
                                                    sobj_info.update({sobj.get('name', None): sobj.get('field')})
                                                scans.append(sobj_info)
                                        else:
                                            shipment_info.update({obj.get('name', None): obj.get('field')})
                                    result_list.append((shipment_info, scans))
                    # json_resp = json.loads(xml_to_json(data))
                except Exception as e:
                    messages.error(request, "Something went wrong... %s" % e.message)

            # String into datetime
            # date_time = datetime.strptime('22 Feb, 2019, 06:50', '%d %b, %Y, %H:%M')
            # template convert
            # {{ value|date:"h:i:s a" }}   # '18:30:00' would appear as  6:30:00 p.m.
            # {{ value|date:"g:i:s a" }}   # '18:30:00' would appear as 06:30:00 p.m.

                json_scanlist = []
                if len(result_list) > 0:
                    json_shipment, s_list = result_list[0]

                    shipment_current_status = s_list[0].copy()
                    order_shipped_date = json_shipment.get('pickupdate')

                    progress_tracking = progress_tracking_switcher.get(f_shipment.status)

                    if f_shipment.status == Shipment.IN_TRANSIT:

                        for s in s_list:
                            if s.get('reason_code_number') == out_for_delivery_status_code:
                                out_for_delivery_status_qs = s.copy()
                                is_out_for_delivery = True
                                progress_tracking = progress_tracking_switcher.get(is_out_for_delivery)

                    # s_list = sorted(s_list, key='updated_on')
                    for key, group in itertools.groupby(s_list, key=lambda x: x['updated_on'][:12]):
                        scan_list = []
                        for element in group:
                            element['updated_on'] = datetime.datetime.strptime(element.get('updated_on'),
                                                                               '%d %b, %Y, %H:%M') \
                                .strftime('%H:%M %p')
                            scan_list.append(element)
                        json_scanlist.append(
                            {'date': datetime.datetime.strptime(key, '%d %b, %Y').strftime('%A, %d %B'),
                             'list': scan_list})
    else:
        if order.status == Order.SUBMITTED:
            progress_tracking = progress_tracking_switcher.get(Shipment.PICKUP_REGISTERED)
        if order.status == Order.PROCESSED:
            progress_tracking = progress_tracking_switcher.get(Shipment.IN_TRANSIT)
        if order.status == Order.COMPLETED:
            progress_tracking = progress_tracking_switcher.get(Shipment.DELIVERED)

    return render(request, template_name, locals())

# @login_required
def account_order_details(request, template_name="accounts/order_details.html"):
    if request.method == 'GET':
        order_items_sub_total = decimal.Decimal(0.00)
        shipping_amt = decimal.Decimal(0.00)
        cod_amt = decimal.Decimal(0.00)
        is_cod = False
        order_total = decimal.Decimal(0.00)
        grand_total = decimal.Decimal(0.00)
        payment_method = ''

        submitted = Order.SUBMITTED
        processed = Order.PROCESSED
        shipped = Order.SHIPPED
        cancelled = Order.CANCELLED
        completed = Order.COMPLETED

        today = timezone.now()
        last_7_days_from_today = today + relativedelta(days=-7)
        last_15_days_from_today = today + relativedelta(days=-15)
        last_30_days_from_today = today + relativedelta(months=-1)
        this_month_start = today + relativedelta(months=-1, day=1, hour=0, minute=0, second=0, microsecond=0)
        last_month_till_prev_month = today + relativedelta(day=1, hour=0, minute=0, second=0, microsecond=0)
        last_six_months_from_today = today + relativedelta(months=-6, hour=0, minute=0, second=0, microsecond=0)
        lst_six_months_till_prev_month = today + relativedelta(months=-6, day=1, hour=0, minute=0, second=0,
                                                               microsecond=0)


        order = None
        order_placed = request.GET.get('ord')
        if 'orderId' in request.GET:
            order_id = request.GET.get('orderId')
            order = get_object_or_404(Order, pk=order_id)

        if order:
            order_items = order.order_items.all()
            order_items_list = list(order_items)
            avail_return_items_list = get_return_items_list(order_items_list)
            order_returned_dict = collections.defaultdict(list)
            order_return_items = OrderReturnItem.objects.filter(order=order)
            for order_return_item in order_return_items:
                order_returned_dict[order_return_item.order_line.id].append(order_return_item.quantity)

            for oi in order_items:
                if oi.id in avail_return_items_list:
                    returned_quantity = 0
                    if oi.id in order_returned_dict.keys():
                        returned_quantity = sum(order_returned_dict[oi.id])
                    avail_quant = oi.quantity - returned_quantity
                    if avail_quant > 0:
                        avail_quantity=avail_quant

            grand_total = order.order_total
            if order.payment_method == 'cod':
                payment_method = 'Cash On Delivery'
                is_cod = True

            if order_items:
                for oi in order_items:
                    order_items_sub_total += oi.item_total

                order_total = order.shipping_charges + order_items_sub_total

                if is_cod:
                    cod_amt = order.cash_on_delivery_charges
                    order_total += order.cash_on_delivery_charges
        if order_placed:
            messages.success(request,"Thank You For Ordering! Your Order has been Placed Successfully")

        return render(request, template_name, locals())

    return redirect('your_orders')

from math import ceil
@attr.s
class TrackerData(object):
    """docstring for TrackerData"""
    date = attr.ib(default=None)
    status = attr.ib(default=None)

@login_required
def order_tracking(request, template_name="accounts/order_tracking.html"):
    orders_qs = []
    heading_text = "Your Orders"

    order_filter = None
    search_text = None
    search = False
    time_filter = False
    open_orders = False
    return_orders = False
    cancelled_orders = False

    today = timezone.now()
    last_7_days_from_today = today + relativedelta(days=-7)
    last_15_days_from_today = today + relativedelta(days=-15)
    last_30_days_from_today = today + relativedelta(months=-1)
    this_month_start = today + relativedelta(months=-1, day=1, hour=0, minute=0, second=0, microsecond=0)
    last_month_till_prev_month = today + relativedelta(day=1, hour=0, minute=0, second=0, microsecond=0)
    last_six_months_from_today = today + relativedelta(months=-6, hour=0, minute=0, second=0, microsecond=0)
    lst_six_months_till_prev_month = today + relativedelta(months=-6, day=1, hour=0, minute=0, second=0,
                                                           microsecond=0)
   
    
    if request.method == 'GET':
        order_items_sub_total = decimal.Decimal(0.00)
        shipping_amt = decimal.Decimal(0.00)
        cod_amt = decimal.Decimal(0.00)
        is_cod = False
        order_total = decimal.Decimal(0.00)
        grand_total = decimal.Decimal(0.00)
        payment_method = ''

        submitted = Order.SUBMITTED
        processed = Order.PROCESSED
        shipped = Order.SHIPPED
        cancelled = Order.CANCELLED
        completed = Order.COMPLETED
        show_submitted = True
        show_cancelled = False
        show_processing = False
        show_shipped = False
        show_completed = False
        order = None
        if 'orderId' in request.GET:
            order_id = request.GET.get('orderId')
            order = get_object_or_404(Order, pk=order_id)

        if order:

            store_ord_status_track_dict = {
                1:1,
                2:35,
                3:63,
                4:35,
                5:100,
                6:1,
            }

            order_consigns_qs = order.order_consigns.all().select_related('status').order_by('status_dt')
            trackerdata_list = []
            trackerdata_list_2 = []
            ord_date = order.order_date.strftime("%b %d %Y")
            del_api_enum = order.del_api_enum
            delivered = False
            if order.status == Order.COMPLETED:
                delivered = True
            # else:
            #     del_status = "not delivered"


            # if order.del_api_enum == "self":
            #     order_consigns_qs = order_consigns_qs.exclude(status__code=1)
            latest_status = None
            avail_sts_list = []
            for order_consign in order_consigns_qs:
                sts = order_consign.status.title
                trackerdata = TrackerData(
                    date = order_consign.status_dt.strftime("%b %d %Y"),
                    status = sts,
                    )
                avail_sts_list.append(sts)
                trackerdata_list.append(trackerdata)
                trackerdata_list_2.append(trackerdata)

                if sts == "Submitted":
                    show_submitted = True
                if sts == "Processing":
                    show_processing = True
                if sts == "Shipped":
                    show_shipped = True
                if sts == "Delivered":
                    show_completed = True
                if sts == "Cancelled":
                    show_cancelled = True
            latest_status = order_consigns_qs.last()
            if latest_status:
                # pass
                latest_status_title = latest_status.status.title
                latest_status_is_end = latest_status.status.milestone_type
                show_last = False

                del_api_enum = order.del_api_enum
                consign_statuses = ConsignStatus.objects.filter(del_api_enum=del_api_enum).exclude(milestone_type="opt").order_by('disp_ord')
                # consign_statuses_count = 10
                consign_statuses_count = consign_statuses.count()
                curr_status_count = len(trackerdata_list_2)

                left_sts_list = []
                for consign_status in consign_statuses:
                    if consign_status.title not in avail_sts_list:
                        left_sts_list.append(consign_status.title)
                # left_sts_count_range = []
                if  latest_status_is_end != "end":
                    width_c = ceil(75/consign_statuses_count)
                    # left_sts_count = consign_statuses_count - curr_status_count + 1
                    # left_sts_count_range = range(left_sts_count)
                    # print(left_sts_count_range, consign_statuses_count)
                else:
                    width_c = ceil(75/curr_status_count)
                # print(width_c, len(trackerdata_list_2))

            ord_exp_del_dt =  order.delivery_date.strftime("%b %d") if order.delivery_date else None
            # if order.del_api_enum == "self":
            #     bar_width = store_ord_status_track_dict.get(order.status)
            #     rest_col = 4 - len(trackerdata_list)
            #     rest_col_md = rest_col*3
            #     if rest_col:
            #         for i in range(0, rest_col-1):
            #             trackerdata = TrackerData()
            #             trackerdata_list.append(trackerdata)

            #     if not order.status in [4,6]:
            #         show_last = True
            #     else:
            #         show_last = False
            # else:
            #     bar_width = 1
            #     rest_col = 3 - len(trackerdata_list)
            #     rest_col_md = rest_col*3
            #     if rest_col:
            #         for i in range(0, rest_col-1):
            #             trackerdata = TrackerData()
            #             trackerdata_list.append(trackerdata)

            #     if not order.status in [4,6]:
            #         show_last = True
            #     else:
            #         show_last = False

            order_items = order.order_items.all()
            order_items_list = list(order_items)
            avail_return_items_list = get_return_items_list(order_items_list)
            order_returned_dict = collections.defaultdict(list)
            order_return_items = OrderReturnItem.objects.filter(order=order)
            for order_return_item in order_return_items:
                order_returned_dict[order_return_item.order_line.id].append(order_return_item.quantity)

            for oi in order_items:
                if oi.id in avail_return_items_list:
                    returned_quantity = 0
                    if oi.id in order_returned_dict.keys():
                        returned_quantity = sum(order_returned_dict[oi.id])
                    avail_quant = oi.quantity - returned_quantity
                    if avail_quant > 0:
                        avail_quantity=avail_quant

            grand_total = order.order_total
            if order.payment_method == 'cod':
                payment_method = 'Cash On Delivery'
                is_cod = True

            if order_items:
                for oi in order_items:
                    order_items_sub_total += oi.item_total

                order_total = order.shipping_charges + order_items_sub_total

                if is_cod:
                    cod_amt = order.cash_on_delivery_charges
                    order_total += order.cash_on_delivery_charges

        if order_filter == "open":
            open_orders = True
            heading_text = "Open Orders"
            orders_qs = Order.objects.prefetch_related('vendor').select_related() \
                .filter(user=request.user, status=processed).order_by('-created')
            order_id = request.GET.get('orderId')
        else:
            if order_filter is None:
                order_filter = "months-6"

            time_filter = True
            start = last_six_months_from_today
            end = today
            year = None
            criteria= Q(Q(status=cancelled) & Q(cancel_reason__isnull=False)) | Q(status__in=[submitted, processed, shipped, completed])
            order_id = request.GET.get('orderId')
            orders_qs = Order.objects.prefetch_related('vendor') \
                .filter(criteria,user=request.user) \
                .order_by('-created')
            order_delivery_date_dict = {}
            ordered_product_ids = []
            order_item_dict = collections.defaultdict(list)
            order_dict = {}
            check_order_items_list = []
            for ordr in orders_qs:
                order_dict[ordr.id]=ordr
                for oi in ordr.order_items.all():
                    check_order_items_list.append(oi)
                    order_item_dict[oi.id].append(oi.vendor_product.product.id)
                    ordered_product_ids.append(oi.vendor_product.product.id)
            return_items_list = get_return_items_list(check_order_items_list)

            order_list = order_return_sum(order_dict,return_items_list)
            # print(order_list,"lit")

            if order_filter == "last30":
                start = last_30_days_from_today
            elif order_filter == "months-6":
                start = last_six_months_from_today
            elif order_filter.startswith("year-"):
                year = order_filter.replace("year-", "")

            if year:
                orders_qs = orders_qs.filter(created__year=year)
            else:
                orders_qs = orders_qs.filter(created__gte=start, created__lte=end)
        order_return_form = OrderReturn2Form()
        order_return_item_formset = OrderReturnItemFormSet()
        order_cancel_form = OrderCancel2Form()
        order_cancel_form_cod = OrderCancel3Form()
        refund_form = RefundForm()            

        return render(request, template_name, locals())
    
    


@login_required
def printable_order_summary(request, template_name="accounts/printable_order_summary.html"):
    order_id = request.GET.get('orderId')
    order = get_object_or_404(Order, pk=order_id)
    order_items = OrderItem.objects.filter(order=order)
    order_items_total = decimal.Decimal(0.00)
    order_status = 'Preparing for Dispatch'
    payment_method = order.get_payment_method_display()
    try:
        shipment = Shipment.objects.get(order=order)
        order_status = 'Dispatched on ' + str(shipment.created.strftime("%d %B %Y"))
    except Shipment.DoesNotExist:
        order_status = 'Dispatched'

    for oi in order_items:
        order_items_total += oi.item_total

    return render(request, template_name, locals())

def link_callback(uri, rel):
    """
    Convert HTML URIs to absolute system paths so xhtml2pdf can access those
    resources
    """
    # use short variable names
    sUrl = settings.STATIC_URL      # Typically /static/
    sRoot = settings.STATIC_ROOT    # Typically /home/userX/project_static/
    mUrl = settings.MEDIA_URL       # Typically /static/media/
    mRoot = settings.MEDIA_ROOT     # Typically /home/userX/project_static/media/

    # convert URIs to absolute system paths
    if uri.startswith(mUrl):
        path = os.path.join(mRoot, uri.replace(mUrl, ""))
    elif uri.startswith(sUrl):
        path = os.path.join(sRoot, uri.replace(sUrl, ""))
    else:
        return uri  # handle absolute uri (ie: http://some.tld/foo.png)

    # make sure that file exists
    if not os.path.isfile(path):
            raise Exception(
                'media URI must start with %s or %s' % (sUrl, mUrl)
            )
    return path

def render_pdf_view(request, order_id):
    template_path = 'accounts/order_invoice_pdf.html'

    order = get_object_or_404(Order, pk=order_id)
    # invoice = get_object_or_404(Invoice, order=order)

    try:
        invoice = Invoice.objects.get(order=order)
    except Invoice.DoesNotExist:
        invoice = Invoice.create_from_order(order, request.user)

    line_items = InvoiceLineItem.objects.filter(invoice=invoice)

    filename = "invoice_for_order_no_%s.pdf" % str(order_id)

    context = dict()

    context.update({'invoice': invoice})
    context.update({'line_items': line_items})
    context.update({'site_url': SITE_URL})

    # Create a Django response object, and specify content_type as pdf
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename=' + filename
    # find the template and render it.
    html = render_to_string(template_path, context)

    # create a pdf
    # pisaStatus = pisa.CreatePDF(html, dest=response, link_callback=link_callback)
    response = BytesIO()
    pisaStatus = pisa.pisaDocument(BytesIO(html.encode("UTF-8")), response, link_callback=link_callback)
    # if error then show some funy view

    # TODO pdf not rendering properly need fix

    if not pisaStatus.err:
        # return HttpResponse(response.getvalue(), content_type='application/pdf')
        return HttpResponse(html)
    else:
        return HttpResponse("Error Rendering PDF", status=400)

@login_required
def login_security(request, template_name="accounts/login_security.html"):
    """
    Change Name, Email, Phone, Password
    --------------------------------------
    :param request: request
    :param template_name: "accounts/login_security.html"
    :return: render(request, template_name, locals())
    """
    user_profile = profile.retrieve(request)
    user = request.user

    is_name = False
    is_email = False
    is_mobile_phone = False
    is_registration_no = False
    is_gst = False
    is_password = False
    default = True

    nav_link_root_name = "Login & Security"

    if request.method == "GET":
        action = request.GET.get("action")
        if action == "CNEPP_NAME":
            is_name = True
            nav_link_root_name = "Change Your Name"
            name_form = UserFirstNameLastNameForm(instance=user)

        if action == "CNEPP_EMAIL":
            is_email = True
            nav_link_root_name = "Change E-mail"
            captcha_form = CaptchaForm()

        if action == "CNEPP_MOBILE_PHONE":
            is_mobile_phone = True
            nav_link_root_name = "Change Mobile Number"

        if action == "CNEPP_DOCTOR_REGISTRATION":
            is_registration_no = True
            nav_link_root_name = "Update Doctor Registration Number"
            doc_reg_no_form = UserProfileDoctorRegistrationNumberForm(instance=user_profile)

        if action == "CNEPP_DOCTOR_GST":
            is_gst = True
            nav_link_root_name = "Update Doctor GST"
            doc_gst_form = UserProfileDoctorGSTForm(instance=user_profile)

        if action == "CNEPP_PASSWORD":
            is_password = True
            nav_link_root_name = "Change Password"

    elif request.method == "POST":
        action = request.POST.get("action")
        if action == "CNEPP_NAME_CHANGE":
            is_name = True
            nav_link_root_name = "Change Your Name"

            name_form = UserFirstNameLastNameForm(request.POST, instance=user)

            if name_form.is_valid():
                name_form.save()
                is_name = False
                messages.add_message(request, messages.SUCCESS, "You successfully changed your account! ")
                return redirect('login_security')
            else:
                for error in name_form.errors:
                    messages.add_message(request, messages.ERROR, error)

        if action == "CNEPP_EMAIL_CHANGE":
            is_email = True
            nav_link_root_name = "Change E-mail"

            success = user.check_password(request.POST.get('password'))

            human = False
            captcha_form = CaptchaForm(request.POST)
            is_errors = False

            # Validate the form: the captcha field will automatically
            # check the input
            if captcha_form.is_valid():
                human = True

            if not success:
                is_errors = True
                messages.add_message(request, messages.ERROR, "Invalid Password!")

            if not human:
                is_errors = True
                messages.add_message(request, messages.ERROR, "Please Enter text same as Captcha image.")

            email_form = UserEmailForm(request.POST, instance=user)
            email = request.POST.get('email')
            if email == user.email:
                messages.add_message(request, messages.ERROR, "The new e-mail address you have provided is"
                                                              " the same as your current e-mail address.")
                is_errors = True

            if email_form.is_valid() and not is_errors:
                email_form.save()
                is_email = False
                messages.add_message(request, messages.SUCCESS, "You successfully changed your account! ")
                return redirect('login_security')
            else:
                captcha_form = CaptchaForm()
                for key, value in json.loads(email_form.errors.as_json()).items():
                    messages.add_message(request, messages.ERROR, value[0]['message'])

        is_mobile_exist = False
        otp_sent = False
        otp_verified = False

        if action == "CNEPP_MOBILE_PHONE_CHANGE":
            is_mobile_phone = True
            nav_link_root_name = "Change Mobile Number"

            mobile_phone = request.POST.get("mobile_phone")

            if validate_mobile_phone_number(mobile_phone):
                user_phone_form = UserMobilPhoneAsUsernameForm(request.POST, instance=user)
                if not user_phone_form.is_valid():
                    is_mobile_exist = True
                    messages.add_message(request, messages.ERROR,
                                         'Mobile number already in use. Another Example-Store account exist.')
                else:
                    send_otp = SendOTP()
                    if user.email is not None:
                        resp = send_otp.send(mobile=mobile_phone, email=user.email)
                    else:
                        resp = send_otp.send(mobile=mobile_phone)
                    # resp = {'message': "386c72726777323731383237", 'type': "success"}
                    if resp['type'] == 'success':
                        otp_sent = True

                return render(request, 'accounts/mobile_number_change.html', locals())
            else:
                messages.add_message(request, messages.ERROR, 'Invalid mobile number you have entered.')

        if action == "CHANGE_MOBILE_PHONE_CONFLICT_WARNED_VERIFY":
            # If Mobile Phone Number got conflict then disable other accounts excluding current logged in account
            mobile_phone = request.GET.get("mobile_phone")

            users = User.objects.filter(username=mobile_phone).exclude(id=user.id)

            account_count = 0
            for u in users:
                account_count += 1
                u.username = '{0}_{1}_disabled_by_user__mobile_phone_conflict_acc_{2}'.format(str(u.username), str(mobile_phone), str(account_count))
                u.is_active = False
                u.save()

            user.is_active = True
            user.save()
            send_otp = SendOTP()
            if user.email is not None:
                resp = send_otp.send(mobile=mobile_phone, email=user.email)
            else:
                resp = send_otp.send(mobile=mobile_phone)
            # resp = {'message': "386c72726777323731383237", 'type': "success"}
            if resp['type'] == 'success':
                otp_sent = True

            return render(request, 'accounts/mobile_number_change.html', locals())

        if action == "MOBILE_PHONE_VERIFICATION":
            mobile_phone = request.POST.get('mobile_phone')
            code = request.POST.get('code')
            if len(code) == int(settings.MSG91_OTP_LENGTH):
                send_otp = SendOTP()
                resp = send_otp.verify(mobile=mobile_phone, otp=code)
                # resp = {'message': "386c72726777323731383237", 'type': "success"}
                otp_verified = True
            else:
                otp_verified = False
            return render(request, 'accounts/mobile_number_change.html', locals())

        if action == "CHANGE_PHONE_CONFIRMED":
            mobile_phone = request.POST.get('mobile_phone')
            password = request.POST.get('password')

            success = user.check_password(password)
            if success:
                if settings.ECOMM_COUNTRY != "UK":
                    user.username = mobile_phone
                    user.save()
                user_profile.phone = mobile_phone
                user_profile.save()
                if settings.ECOMM_COUNTRY == "UK":
                    messages.add_message(request, messages.SUCCESS, "You successfully changed your contact number! ")
                else:
                    messages.add_message(request, messages.SUCCESS, "You successfully changed your account! ")
                return redirect('login_security')
            else:
                otp_verified = True
            return render(request, 'accounts/mobile_number_change.html', locals())

        if action == "CNEPP_DOCTOR_REGISTRATION_CHANGE":
            is_registration_no = True
            nav_link_root_name = "Update Doctor Registration Number"

            doc_reg_no_form = UserProfileDoctorRegistrationNumberForm(request.POST, instance=user_profile)

            if doc_reg_no_form.is_valid():
                doc_reg_no_form.save(commit=True)

                is_registration_no = False
                messages.add_message(request, messages.SUCCESS, "You successfully changed your account! ")
                return redirect('login_security')
            else:
                for key, value in json.loads(doc_reg_no_form.errors.as_json()).items():
                    messages.add_message(request, messages.ERROR, value[0]['message'])

        if action == "CNEPP_DOCTOR_GST_CHANGE":
            is_gst = True
            nav_link_root_name = "Update Doctor GST"

            doc_gst_form = UserProfileDoctorGSTForm(request.POST, instance=user_profile)

            if doc_gst_form.is_valid():
                doc_gst_form.save(commit=True)

                is_gst = False
                messages.add_message(request, messages.SUCCESS, "You successfully changed your account! ")
                return redirect('login_security')
            else:
                for key, value in json.loads(doc_gst_form.errors.as_json()).items():
                    messages.add_message(request, messages.ERROR, value[0]['message'])

        if action == "CNEPP_PASSWORD_CHANGE":
            is_password = True
            nav_link_root_name = "Change Password"

            # This is a very quick tip about how to create a change password view using the built-in PasswordChangeForm.
            # For that matter, using a function-based view is easier, because the PasswordChangeForm is slightly
            # different. It does not inherit from ModelForm and it takes an user argument in its constructor.
            password_change_form = UserPasswordChangeForm(request.user, request.POST)

            if password_change_form.is_valid():
                user = password_change_form.save()

                # Now an important bit is to call update_session_auth_hash() after you save the form.
                # Otherwise the user’s auth session will be invalidated and she/he will have to log in again.
                update_session_auth_hash(request, user)  # Important!

                messages.success(request, 'You successfully changed your account!')
                is_password = False
                return redirect('login_security')
            else:
                for key, value in json.loads(password_change_form.errors.as_json()).items():
                    messages.add_message(request, messages.ERROR, value[0]['message'])

    if is_name or is_email or is_mobile_phone or is_registration_no or is_gst or is_password:
        user_profile = profile.retrieve(request)
        user = user_profile.user

        default = False

    return render(request, template_name, locals())

# Check manually csrf token
# def check_csrf(request):
#   reason = CsrfViewMiddleware().process_view(request, None, (), {})
#   if reason:
#     # CSRF failed
#     raise PermissionException() # do what you need to do here

@login_required
def resent_otp(request):
    if request.is_ajax() and request.POST:
        data = request.GET
        if "phone" in data and data["phone"] is not None:
            if "retrytype" in data and data["retrytype"] is not None:
                if ECOMM_COUNTRY == "IN":
                    otp = randint(100000, 999999)
                    mobile = data["phone"]
                    otp_message = "Dear Customer, %s is your OTP(One Time Password) to authenticate your mobile number to %s . Please Do not share it with anyone." %(otp, SITE_NAME)

                    SendMessage().send(mobile, otp_message)

                    try:
                        mobileotp = MobileOTP.objects.get(phone=mobile)
                        mobileotp.otp = otp
                        mobileotp.save()
                    except MobileOTP.DoesNotExist:
                        MobileOTP.objects.create(otp=otp,phone=mobile)

                    status_code = status.HTTP_200_OK
                    return HttpResponse(json.dumps({"type":"success","message":"otp sent successfully"}), status=status_code)
                else:

                    status_code = status.HTTP_200_OK
                    send_otp = SendOTP()
                    resp = send_otp.resend(mobile=data["phone"], retrytype=data["retrytype"])
                    # resp = {'message': "386c72726777323731383237", 'type': "success"}
                    return HttpResponse(json.dumps(resp), status=status.HTTP_200_OK)

    return HttpResponseBadRequest(status=status.HTTP_400_BAD_REQUEST)

@login_required
def wishlist(request, template_name="accounts/wishlist.html"):
    # wishlist = Wishlist.objects.filter(customer=request.user)
    # wishlist_items = None
    # if wishlist:
    #     wishlist_items = WishlistItem.objects.filter(wishlist=wishlist)
    # wishlist = Wishlist.objects.filter(customer=request.user)
    # wishlist_items = None
    # if wishlist:
    wishlist_items = WishlistItem.objects.filter(wishlist__customer=request.user)

    prod_tax_dict = collections.defaultdict(list)
    if wishlist_items:

        p_ids = [item.vendor_product.product_id for item in wishlist_items]

        intra_state_taxes = IntraStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
        # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

        for t in intra_state_taxes:
            prod_tax_dict[t.product_id].append(t.tax_class)

        for item in wishlist_items:
            item.vendor_product.set_tax_classes(prod_tax_dict.get(item.vendor_product.product_id, []))
    return render(request, template_name, locals())

@login_required
def address_delete(request,address_id):
    UserAddress.objects.filter(id=address_id).delete()
    return redirect('your_addresses')

@login_required
def address_update(request, address_id, template_name="accounts/addresses_update.html"):
    cancel_url = reverse('your_addresses')
    user_profile = profile.retrieve(request)
    user = request.user
    user_addressess = UserAddress.objects.get(id=address_id)
    # print(user_addressess, user_addressess.address_type,"jjjjjjjjj")
    initial={'user' : user}
    if request.method == 'POST':
        new_address_form = UserProfileAddressForm(request.POST,instance=user_addressess)
        if new_address_form.is_valid():
            with transaction.atomic():
                new_address_form.save()
                auto_save_user_addressess = UserAddress.objects.get(id=address_id)
                auto_save_user_addressess.address_type = 'shipping_information'
                auto_save_user_addressess.save()


        return redirect('your_addresses')
    else:
        new_address_form = UserProfileAddressForm(initial=initial,instance=user_addressess)
    context = {
        'new_address_form':new_address_form,
        'cancel_url':cancel_url,
        'address_id':address_id,
    }
    return render(request, template_name, context)

@login_required
def address_default_set(request, address_id,address_type):
    user = request.user
    user_address = UserAddress.objects.get(id=address_id)
    user_address_already_set=None
    if address_type == 'shipping_information':

        try:
            user_address_already_set = UserAddress.objects.get(user_name__user__username=user,set_default_address=True,address_type='shipping_information')
        except UserAddress.DoesNotExist:
            UserAddress.objects.filter(id=address_id,address_type='shipping_information').update(set_default_address=True)

        if user_address_already_set:
            with transaction.atomic():
                user_address_already_set.set_default_address=False
                user_address_already_set.save()
                user_address.set_default_address=True
                user_address.save()
        return redirect('your_addresses')
    else:
        try:
            user_address_already_set = UserAddress.objects.get(user_name__user__username=user,set_default_address=True,address_type='billing_information')
        except UserAddress.DoesNotExist:
            UserAddress.objects.filter(user_name__user__username=user,address_type='billing_information').update(set_default_address=True)
        if user_address_already_set:
            with transaction.atomic():
                user_address_already_set.set_default_address=False
                user_address_already_set.save()
                user_address.set_default_address=True
                user_address.save()
        return redirect('your_addresses')

@login_required
def new_address(request, template_name="checkout/new_address.html"):
    user = request.user
    initial={'user' : user}
    action = request.GET.get('action')
    coupon_code = request.GET.get('coupon_code', '')
    cart_id = request.GET.get('cart_id')
    address_type = request.GET.get('address_type')
    if request.method == 'POST':
        postdata = request.POST.copy()
        if action == 'NEW_ADDRESS':
            new_address_form = UserProfileAddressForm(request.POST)
            if new_address_form.is_valid():
                with transaction.atomic():
                    cleaned_data = new_address_form.cleaned_data
                    profile_user = cleaned_data.get('user_profile')
                    country = cleaned_data.get('country')
                    name = cleaned_data.get('name')
                    phone_no = cleaned_data.get('phone_no')
                    pincode = cleaned_data.get('pincode')
                    address_1 = cleaned_data.get('address_1')
                    address_2 = cleaned_data.get('address_2')
                    city = cleaned_data.get('city')
                    state = cleaned_data.get('state')
                    userprofile = UserProfile.objects.get(user__username=profile_user)
                    user_address=new_address_form.save(commit=False)
                    user_address.user_name=userprofile
                    user_address.save()

                    user_profile = profile.retrieve(request)

                    if address_type == 'shipping_info':
                        #for saving userprofile
                        user_profile.shipping_name = name
                        user_profile.shipping_address_1 = address_1
                        user_profile.shipping_address_2 = address_2
                        user_profile.shipping_state = state
                        user_profile.shipping_city2 = city
                        user_profile.shipping_country = country
                        user_profile.shipping_zip = pincode
                        user_profile.save()
                    else:
                        #for saving userprofile
                        user_profile.billing_name = name
                        user_profile.billing_address_1 = address_1
                        user_profile.billing_address_2 = address_2
                        user_profile.billing_state = state
                        user_profile.billing_city2 = city
                        user_profile.billing_country = country
                        user_profile.billing_zip = pincode
                        user_profile.save()

                checkout_url = "%s?%s" % (reverse('checkout'), urlencode({'cart_id' : request.GET.get('cart_id')}))
                # return redirect('checkout')
                checkout_url = checkout2.get_checkout_url(request)
                # coupon_code = postdata.get('coupon_code', '')
                coupon_code = request.GET.get('coupon_code', '')

                if request.GET.get('cart_id'):
                    return HttpResponseRedirect("%s&coupon_code=%s" % (checkout_url, coupon_code))
                else:
                    return HttpResponseRedirect("%s?coupon_code=%s" % (checkout_url, coupon_code))
    else:
        new_address_form = UserProfileAddressForm(initial=initial)
    
    return render(request, template_name, locals())

@login_required
def addresses(request, template_name="accounts/addresses.html"):
    cancel_url = reverse('your_addresses')
    user_profile = profile.retrieve(request)
    user = request.user
    initial={'user' : user}
    is_default_view = True
    ecomm_country = ECOMM_COUNTRY
    action = request.GET.get('action')

    if action == 'NEW_ADDRESS':
        is_default_view = False
        new_address_form = UserProfileAddressForm(initial=initial)

    user_addressess_default = UserAddress.objects.filter(user_name__user__username=user,set_default_address=True)
    if settings.ECOMM_COUNTRY == "UK":
        user_addressess = UserAddress.objects.filter(user_name__user__username=user,set_default_address=False,address_type="shipping_information")
    else:
        user_addressess = UserAddress.objects.filter(user_name__user__username=user,set_default_address=False)
    
    if request.method == 'POST':
        if action == 'NEW_ADDRESS':
            new_address_form = UserProfileAddressForm(request.POST)

            # if request.is_ajax():
            #     country = request.POST.get("country")
            #     print(country)
            #     initial['country']=country
            #     new_address_form = UserProfileAddressForm(request.POST,initial=initial)
            #     return render(request, 'accounts/addresses_partial.html', locals())
                
            if new_address_form.is_valid():
                with transaction.atomic():
                    user_address=new_address_form.save(commit=False)
                    user_address.user_name=user_profile
                    user_address.save()
                    auto_save_data = UserAddress.objects.get(id=user_address.id)
                    auto_save_data.address_type = "shipping_information"
                    auto_save_data.save()
                    return redirect('your_addresses')
        
    else:
        pass
    ecomm_country = ECOMM_COUNTRY
    context = {'ecomm_country':ecomm_country}
    return render(request, template_name, locals())

@login_required
def credits_usage(request, template_name="accounts/credits_usage.html"):
    credit_summaries = CreditReconciliationSummary.objects.filter(
        customer=request.user, status=CreditReconciliationSummary.APPROVED)
    customer_credits = CustomerCredit.objects.filter(customer=request.user, status=CreditReconciliationSummary.APPROVED)

    total_credit = decimal.Decimal(0)
    for credit in customer_credits:
        total_credit += credit.amount

    credit_available = decimal.Decimal(0)
    for summ in credit_summaries:
        credit_available += summ.amount

    credit_used = total_credit - credit_available

    return render(request, template_name, locals())

@login_required
def get_pincode_location_info(request):
    if request.is_ajax() and request.method == 'POST':

        pincode = request.POST.get('pincode')
        zipcodes = ZipCode.objects.filter(zipcode=pincode)

        if zipcodes.count() > 0:
            zipcode = zipcodes.first()
            data = {
                "cityName": zipcode.city.name,
                "state_iso_code": zipcode.state_id,
                "isAjaxError": False
            }
        else:
            data = {
                "cityName": "",
                "state_iso_code": "",
                "isAjaxError": False
            }
    elif request.method == 'GET':
        return addresses(request)
    else:
        data = {
            "cityName": "",
            "state_iso_code": "",
            "isAjaxError": True
        }

    return HttpResponse(json.dumps(data), status=status.HTTP_200_OK)

def subscribe_for_news_letter(request):
    errors = {}
    if request.is_ajax():
        email = request.GET.get('subscribe_email')
        try:
            validate_email(email)
            s, created = EmailSubscriber.objects.get_or_create(email=email)
            return HttpResponse('Success', status=status.HTTP_202_ACCEPTED)
        except ValidationError:
            errors.update({'email': '! Please enter valid email.'})

    return HttpResponse(json.dumps(errors), status=status.HTTP_406_NOT_ACCEPTABLE)

def ajax_reset_password(request, template_name='accounts/reset_password.html'):
    if request.is_ajax and request.method == 'GET':
        if 'action' in request.GET:
            data = request.GET
            action = data.get('action')
            phone = data.get('username')
            if action == 'reset_password':
                t = loader.get_template('accounts/form_reset_password.html')
                context = {'phone': phone}
                request_context = RequestContext(request, context)
                return HttpResponse(t.template.render(request_context))
        else:
            next = request.GET.get('next', '/')
            return render(request, template_name, locals())
    elif request.method == 'POST' and request.is_ajax:
        data = request.POST
        req_type = data.get('req_type')
        errors_dict = {}

        if settings.ECOMM_COUNTRY == "UK":
            email = data.get('email')
            if email:
                try:
                    user = User.objects.get(username=email)
                except User.DoesNotExist:
                    errors_dict['email'] = 'User does not exist with this Email ID. Please register.'
                    return HttpResponseBadRequest(json.dumps(errors_dict))

                form_data = {
                    'new_password1': data.get('password'),
                    'new_password2': data.get('password')
                }

                reset_password_form = SetPasswordForm(user, data=form_data)

                if reset_password_form.is_valid():
                    # send_otp = SendOTP()
                    # resp = send_otp.verify(mobile=data["phone"], otp=otp)
                    resp = {'message': "", 'type': "success"}
                    if resp.get('type', '') == 'success':
                        status_code = status.HTTP_200_OK
                        reset_password_form.save(commit=True)
                        user = authenticate(username=email, password=data.get('password'))
                        if user.is_active:
                            login(request, user)

                        if request.POST.get('next'):
                            resp['url'] = request.POST.get('next', '/')
                        else:
                            resp['url'] = '/'
                    else:
                        status_code = status.HTTP_400_BAD_REQUEST
                        resp['otp'] = '! Please check OTP entered is correct.'
                        resp['message'] = str(resp.get('message', '')).replace('_', ' ').capitalize()
                    return HttpResponse(json.dumps(resp), status=status_code)
                else:
                    status_code = status.HTTP_400_BAD_REQUEST

                    for key, value in json.loads(reset_password_form.errors.as_json()).items():
                        errors_dict["password"] = errors_dict.get("password", "") + str(value[0]['message'])
            else:
                errors_dict["phone"] = "This field required."
            return HttpResponseBadRequest(json.dumps(errors_dict), status=status.HTTP_400_BAD_REQUEST)

        else: 
            phone = data.get('phone')

            try:
                user = User.objects.get(username=phone)
            except User.DoesNotExist:
                errors_dict['phone'] = 'Mobile Phone number does not exist. Please register.'
                return HttpResponseBadRequest(json.dumps(errors_dict))

            if not phone.startswith('+91'):
                in_phone = '+91' + phone
            else:
                in_phone = phone

            try:
                z = phonenumbers.parse(in_phone, 'IN')
                if phonenumbers.is_possible_number(z) and phonenumbers.is_valid_number(z):
                    pass
                else:
                    errors_dict['phone'] = 'This number is not valid'
                    return HttpResponseBadRequest(json.dumps(errors_dict))
            except NumberParseException:
                errors_dict['phone'] = 'This number is not valid'
                return HttpResponseBadRequest(json.dumps(errors_dict))

            if phone and req_type:

                if req_type == 'otp_req':
                    if "phone" in data and data["phone"] is not None:
                        otp = randint(100000, 999999)
                        mobile = data["phone"]
                        otp_message = "Dear Customer, %s is your OTP(One Time Password) to authenticate your mobile number to %s . Please Do not share it with anyone." %(otp, SITE_NAME)
                        SendMessage().send(mobile, otp_message)

                        try:
                            mobileotp = MobileOTP.objects.get(phone=mobile)
                            mobileotp.otp = otp
                            mobileotp.save()
                        except MobileOTP.DoesNotExist:
                            MobileOTP.objects.create(otp=otp,phone=mobile)

                        status_code = status.HTTP_200_OK
                        return HttpResponse(json.dumps({"type":"success","message":"otp sent successfully"}), status=status_code)

                        # old msg91 code------------------------
                        # send_otp = SendOTP()
                        # if "email" in data and data["email"] is not None:
                        #     try:
                        #         validate_email(data["email"])
                        #         resp = send_otp.send(mobile=data["phone"], email=data["email"])
                        #     except ValidationError:
                        #         resp = send_otp.send(mobile=data["phone"])
                        # else:
                        #     resp = send_otp.send(mobile=data["phone"])

                        # resp = {'message': "386c72726777323731383237", 'type': "success"}
                        # resp = {'message': "", 'type': "success"}
                        # if resp.get('type', '') == 'success':
                        #     status_code = status.HTTP_200_OK
                        # else:
                        #     resp['message'] = 'Something went wrong please try again.'
                        #     status_code = status.HTTP_400_BAD_REQUEST
                        # return HttpResponse(json.dumps(resp), status=status_code)
                    else:
                        return HttpResponseBadRequest(json.dumps({"phone": "This field required."}),
                                                      status=status.HTTP_400_BAD_REQUEST)

                if req_type == 'otp_verify':
                    # print("otp is verify")
                    if "phone" in data and data["phone"] is not None:
                        if "otp" in data and data["otp"] is not None:
                            mobile = data["phone"]
                            otp = data["otp"]
                            if len(otp) != 6:
                                errors_dict["otp"] = "Enter 6 digit valid otp."

                            else:

                                form_data = {
                                        'new_password1': data.get('password'),
                                        'new_password2': data.get('password')
                                    }

                                reset_password_form = SetPasswordForm(user, data=form_data)

                                if reset_password_form.is_valid():
                                    # print("reset_password_form.is_valid()")

                                    resp = {'message': "", 'type': "success"}
                                    mobileotp = None
                                    try:
                                        mobileotp = MobileOTP.objects.get(phone=mobile)
                                    except MobileOTP.DoesNotExist:
                                        resp['otp'] = '! Please check OTP entered is correct.'
                                        status_code = status.HTTP_400_BAD_REQUEST
                                    if mobileotp and str(mobileotp.otp) == str(otp):
                                        status_code = status.HTTP_200_OK
                                        reset_password_form.save()
                                        user = authenticate(username=phone, password=data.get('password'))
                                        # print(reset_password_form)
                                        if user.is_active:
                                            login(request, user)

                                        if request.POST.get('next'):
                                            resp['url'] = request.POST.get('next', '/')
                                        else:
                                            resp['url'] = '/'
                                    else:
                                        resp['otp'] = '! Please check OTP entered is correct.'
                                        status_code = status.HTTP_400_BAD_REQUEST
                                # print(status_code, re)

                                return HttpResponse(json.dumps(resp), status=status_code)

                            # old msg91 code------------------------

                            # otp = data["otp"]
                            # if len(otp) == int(settings.MSG91_OTP_LENGTH):

                                # form_data = {
                                #     'new_password1': data.get('password'),
                                #     'new_password2': data.get('password')
                                # }

                                # reset_password_form = SetPasswordForm(user, data=form_data)

                                # if reset_password_form.is_valid():
                                #     # send_otp = SendOTP()
                                #     # resp = send_otp.verify(mobile=data["phone"], otp=otp)
                                #     resp = {'message': "", 'type': "success"}
                                #     if resp.get('type', '') == 'success':
                                #         status_code = status.HTTP_200_OK
                                #         reset_password_form.save(commit=True)
                                #         user = authenticate(username=phone, password=data.get('password'))
                                #         if user.is_active:
                                #             login(request, user)

                                #         if request.POST.get('next'):
                                #             resp['url'] = request.POST.get('next', '/')
                                #         else:
                                #             resp['url'] = '/'
                                #     else:
                                #         status_code = status.HTTP_400_BAD_REQUEST
                                #         resp['otp'] = '! Please check OTP entered is correct.'
                                #         resp['message'] = str(resp.get('message', '')).replace('_', ' ').capitalize()
                                #     return HttpResponse(json.dumps(resp), status=status_code)
                                # else:
                                #     status_code = status.HTTP_400_BAD_REQUEST

                                #     for key, value in json.loads(reset_password_form.errors.as_json()).items():
                            #             errors_dict["password"] = errors_dict.get("password", "") + str(value[0]['message'])
                            # else:
                            #     errors_dict["otp"] = "Enter" + settings.MSG91_OTP_LENGTH + " digit valid otp."
                        else:
                            errors_dict["otp"] = "This field required."
                    else:
                        errors_dict["phone"] = "This field required."
                return HttpResponseBadRequest(json.dumps(errors_dict), status=status.HTTP_400_BAD_REQUEST)

            if req_type == 'otp_resend':
                if "phone" in data and data["phone"] is not None:
                    if "retrytype" in data and data["retrytype"] is not None:
                        send_otp = SendOTP()
                        resp = send_otp.resend(mobile=data["phone"], retrytype=data["retrytype"])
                        # resp = {'message': "386c72726777323731383237", 'type': "success"}
                        return HttpResponse(json.dumps(resp), status=status.HTTP_200_OK)
                    else:
                        errors_dict["retrytype"] = "This field required."
                else:
                    errors_dict["phone"] = "This field required."
                return HttpResponseBadRequest(json.dumps(errors_dict), status=status.HTTP_400_BAD_REQUEST)

@login_required
def order_product_review(request, vpId, template_name="registration/order_product_review.html"):
    product_review_summary = None
    product_rating = None
    vendor_product = VendorProduct.objects.get(id=vpId)
    try:
        product_review_summary = ProductReviewSummary.objects.get(
            vendor_product=vendor_product)

        # rating starts from 0-9
        # minus 1 is for correcting this
        product_rating = round(product_review_summary.rating * 2) / 2
    except Exception as e:
        pass
    product_reviews = ProductReview.approved.filter(
        vendor_product_id=vpId, is_approved=True,user=request.user).order_by('-created')
    review_form = ProductReviewForm()
    return render(request, template_name, locals()  )

# @login_required
def order_cancel_partial(request, order_id, template_name="registration/order_cancel_partial.html"):

    order=get_object_or_404(Order.objects.select_related(), pk=order_id, user=request.user)
    # order = get_object_or_404(Order, id=order_id, user=request.user)
    page_title = 'Order Details for Order #' + order_id
    order_items = OrderItem.objects.filter(order=order).select_related('vendor_product__product')
    # print(request.POST)
    today = timezone.now()
    if request.method == 'POST':
        order_cancel_form = OrderCancel2Form(request.POST)
        order_cancel_form_cod = OrderCancel3Form(request.POST)
        if order_cancel_form.is_valid():
            with transaction.atomic():
                reason = order_cancel_form.cleaned_data.get('reason')
                refund_opt = order_cancel_form.cleaned_data.get('refund_opt')
                order_id=request.POST.get('order')
                order=Order.objects.get(id=order_id)
                refund_form  = RefundForm(request.POST,refund_opt=refund_opt)
                order.status=4
                order.save()
                if settings.ECOMM_COUNTRY == "UK":
                    refund = paypal_refund_amount(request,order_id,order.order_total)
                deduct_reward_points(order)
                if refund_form.is_valid():
                    order_cancel = OrderCancel.objects.create(order=order,reason=reason,refund_opt=refund_opt,cancel_date=today)
                    response = {}
                    if refund_opt == "bank_transfer":
                        refund = refund_form.save(commit=False)
                        refund.order_cancel=order_cancel
                        refund.save()
                        send_order_cancel_notification(request,order_id,reason)
                        status = 1
                        message = "Order Cancel request has been submitted."
                        response.update({'message':messages.success(request,message)})
                    return HttpResponse(response)
                else:
                    print(refund_form.errors)
        else:
            print(order_cancel_form.errors)

        if order_cancel_form_cod.is_valid() and not order_cancel_form.is_valid():
            with transaction.atomic():
                reason = order_cancel_form_cod.cleaned_data.get('reason')
                order_id=request.POST.get('order')
                order=Order.objects.get(id=order_id)
                
                if settings.ECOMM_COUNTRY == "UK":
                    order_cancel = OrderCancel.objects.create(order=order,cancel_status=OrderCancel.CANCELLED,reason=reason,cancel_date=today)
                    refund = paypal_refund_amount(request,order_id,order.order_total)
                    order_items = OrderItem.objects.filter(order__id=order_id)
                    for order_item in order_items:
                        issue_qs = ProductStockIssue.objects.filter(order_line=order_item).select_related('stock_record')
                        if issue_qs:
                            # print(order_item.quantity,'order_item.quantity')
                            issue = issue_qs.first()
                            affected_rows = ProductStockRecord.objects.filter(id=issue.stock_record.id).update(allocated_quantity=F('allocated_quantity') - order_item.quantity)
                            issue.quantity = 0
                            issue.save()
                            affected_rows = ProductStockSummary.objects.filter(vendor_product=order_item.vendor_product).update(quantity=F('quantity') + order_item.quantity)
                    if refund:
                        if refund.status_code == 201:
                            print('Order Cancel Amount Refunded Successfully')
                            refund = refund.json()
                            status = refund.get('status','')
                            refund_id = refund.get('id','')
                            link = refund.get('links',[])
                            order_refund = Refund.objects.create(order_cancel=order_cancel,payment_txnid=refund_id,refund_amt=order.order_total,refund_response=refund,refund_date=today)
                            order.status=4
                            order.save()
                            send_order_cancel_notification(request,order_id,reason)
                            deduct_reward_points(order)
                            status = 1
                            message = messages.success(request,"Your order has been successfully cancelled.")
                    else:
                        status = 0
                        message = messages.error(request,"Unable to process refund at this time.")
                else:
                    order.status=4
                    order.save()
                    order_cancel = OrderCancel.objects.create(order=order,reason=reason,cancel_date=today)
                    status = 1
                    message = messages.success(request,"Order Cancel request has been submitted.")
                    send_order_cancel_notification(request,order_id,reason)
                    deduct_reward_points(order)
                response = {'message':message,'status':status}
                return HttpResponse(json.dumps(response), content_type='application/json')
        else:
            print(order_cancel_form_cod.errors)

        # return render(request, "registration/order_cancel_partial.html", locals()  )

    else:
        order_cancel_form = OrderCancel2Form(initial={'order':order.id, 'return_amount_total':order.order_total})
        order_cancel_form_cod = OrderCancel3Form(initial={'order':order.id})
        refund_form = RefundForm()

    return render(request, template_name, locals()  )

def send_order_cancel_notification(request,order_id,reason):
    email_list = []
    today = timezone.now().date()
    data =[]
    # order=Order.objects.get(id=order_id)
    order = Order.objects.select_related().filter(id=order_id).first()
    order_items = OrderItem.objects.select_related().filter(order=order)
    data.append({'order': order, 'order_items': order_items})

    vendor_admin = VendorAdminUser.objects.select_related().filter(vendor_id=order.vendor_id).first()
    if EMAIL_SUPERADMIN_USER:

        email_list = EMAIL_SUPERADMIN_USER.split(',')

    if settings.ECOMM_COUNTRY == "UK":
        if vendor_admin:
            email_list.append(vendor_admin.user.email)
    else:
        if vendor_admin and order.visible_to_vendor==True:
            email_list.append(vendor_admin.user.email)
        else:
            pass

    user_name = ""
    user_email = ""
    if request.user.first_name:
        user_name += request.user.first_name
    if user_name and request.user.first_name:
        user_name += " " + request.user.last_name

    user_email = order.email
    try:
        logger.error("order cancel notification to customer")
        send_mail_util('mailers_inline_css/customer-order-cancel-notification.html',
                       "Order Cancel Notification for order# %s" % (order.id),
                       [user_email],
                       request, {'order_id': order_id,'data': data,'today':today,'items':None,'status':'Processed', 'username': user_name, 'SITE_URL': SITE_URL}, email_list)
    except Exception as e:
        # log errrors to log file
        logger.exception("error while sending order cancel notification email to customer.")
        # raise e

    try:
        logger.error("order notification to admin")
        send_mail_util('mailers_inline_css/order-cancel-notification.html', "Order Cancel Notification", email_list,
                       request, {'order_id': order_id,'data': data,'items':None, 'username': user_name, 'reason' : reason, 'SITE_URL': SITE_URL})
    except Exception as e:
        # log errors to log file
        logger.exception("error while sending order notification email to admins.")


@login_required
def your_orders_cencel(request, template_name="accounts/your_orders_cencel.html"):
    time_periods = [{"value": "last30", "text": "last 30 days"}, {"value": "months-6", "text": "past 6 months"}]
    for year in reversed(range(request.user.date_joined.year, (datetime.datetime.now().year + 1))):
        time_periods.append({"value": "year-" + str(year), "text": str(year)})

    order_filters = [{"filter": "months-6", "text": "Orders"},]

    submitted = Order.SUBMITTED
    processed = Order.PROCESSED
    shipped = Order.SHIPPED
    cancelled = Order.CANCELLED
    completed = Order.COMPLETED

    order_status_headings = {
        processed: "Processed",
        shipped: "Shipped",
        cancelled: "Cancelled",
        completed: "Delivered"
    }

    orders_qs = []
    heading_text = "Your Orders"

    order_filter = None
    search_text = None
    search = False

    if request.method == 'GET' and "orderFilter" in request.GET:
        order_filter = request.GET.get("orderFilter")

    if request.method == 'GET' and "search" in request.GET:
        search = True
        search_text = request.GET.get("search")
        heading_text = "Search Results"

    if search:
        orders_qs = []

        # search in product title, order number, address, or recipient
        orders_items = OrderItem.objects.select_related().filter(order__user=request.user).filter(
            reduce(operator.or_, [Q(order__id__icontains=search_text),
                                  Q(title__icontains=search_text),
                                  Q(order__vendor_title__icontains=search_text),
                                  Q(order__shipping_name__icontains=search_text),
                                  Q(order__shipping_address_1__icontains=search_text),
                                  Q(order__shipping_address_2__icontains=search_text),
                                  Q(order__shipping_city_name__icontains=search_text),
                                  Q(order__shipping_state_name__icontains=search_text)]
                   )
        )

        found_orders_count = orders_items.values_list('order_id').distinct().count()

        # orders_items = OrderItem.objects.select_related().filter(order__user=request.user).filter(
        #     Q(title__icontains=search_text))

        return render(request, template_name, locals())

    else:
        heading_text = "Cancelled Orders"
        criteria= Q(status=cancelled) & Q(cancel_reason=None)
        orders_qs = Order.objects.prefetch_related('vendor').select_related() \
            .filter(criteria,user=request.user).order_by('-created')
        order_list=[]
        for i in orders_qs:
            order_list.append(i)
        order_cancel_qs=OrderCancel.objects.filter(order__in=order_list)

    return render(request, template_name, locals())

@attr.s
class  OrderRewardPoint(object):
    order_id = attr.ib()
    order_date = attr.ib()
    order_status = attr.ib()
    order_total = attr.ib()
    redeemed_reward_point = attr.ib(default=decimal.Decimal(0))
    earned_reward_point = attr.ib(default=decimal.Decimal(0))
    pending_reward_points = attr.ib(default=decimal.Decimal(0))

@login_required
def reward_points(request, template_name="accounts/reward_points.html"):
    context = {}
    earned_reward_points = 0
    redeemed_reward_points = 0
    available_reward_points = 0
    id_order_dict = {}
    # providing reward points start
    rewarding_date = datetime.date(2019, 10, 1)
    criteria = Q(reward_points__gt=0) | Q(order__redeem_reward_points=True)
    reward_points_qs = OrderItem.objects.filter(criteria, order__user=request.user,order__order_date__gt=rewarding_date).order_by('-order').select_related('order')

    order_items_qs = OrderItem.objects.filter(order__user=request.user, order__status__in=[1,2,3],order__order_date__gt=rewarding_date).order_by('-order').select_related('order')
    if order_items_qs:
        for ord_item in order_items_qs:
            # print(ord_item.order,"df")
            id_order_dict[ord_item.order.id]= ord_item.order
    pending_reward_points_dict = get_orderwise_pending_reward_points(request.user, order_items_qs)
    order_reward_dict = collections.defaultdict(list)
    if reward_points_qs:
        for reward_point in reward_points_qs:
            # print(reward_point.order)
            id_order_dict[reward_point.order.id]= reward_point.order
            order_reward_dict[reward_point.order.id].append(reward_point)

    reward_list = []
    order_reward_data_dict = {}
    for order_id, item_rewards in order_reward_dict.items():
        order_earned_reward = 0
        for item_reward in item_rewards:
            order_earned_reward += item_reward.reward_points
            earned_reward_points += item_reward.reward_points
        order = id_order_dict[order_id]
        orderrewardpoint = OrderRewardPoint(
            order_id = order_id,
            order_date= order.order_date,
            order_status = order.get_status_display,
            order_total= order.order_total,
            redeemed_reward_point= order.redeemed_reward_points,
            earned_reward_point= order_earned_reward,
            )
        order_reward_data_dict[order_id] = orderrewardpoint
        redeemed_reward_points += order.redeemed_reward_points

    total_pending_reward_points = 0
    for order_id, order_reward_values in pending_reward_points_dict.items():
        pending_reward_points = sum(order_reward_values)
        if pending_reward_points:
            total_pending_reward_points = sum(order_reward_values)
            order = id_order_dict[order_id]
            if order_id in order_reward_data_dict.keys():
                order_rd_obj = order_reward_data_dict[order_id]
                order_rd_obj.pending_reward_points = pending_reward_points
            else:
                orderrewardpoint = OrderRewardPoint(
                    order_id = order_id,
                    order_date= order.order_date,
                    order_status = order.get_status_display,
                    order_total= order.order_total,
                    redeemed_reward_point= order.redeemed_reward_points,
                    pending_reward_points= pending_reward_points,
                    )
                order_reward_data_dict[order_id] = orderrewardpoint

    reward_list = sorted(order_reward_data_dict.values(),reverse=True)
    available_reward_points = earned_reward_points - redeemed_reward_points

    context.update({
        'rewards_list':reward_list,
        'earned_reward_points':earned_reward_points,
        'redeemed_reward_points':redeemed_reward_points,
        'available_reward_points':available_reward_points,
        'pending_reward_points':total_pending_reward_points,
        })

    return render(request, template_name, context)

def get_orderwise_pending_reward_points(user, order_items):
    order_reward_dict = collections.defaultdict(list)
    user_category = None
    prof=UserProfile.objects.get(user=user)
    user_category=prof.customer_cat
    products_in_cust_cat_reward_dict = {}
    if user_category:
        products_in_cust_cat = CustomerCategoryRewardPoint.objects.filter(customer_category=user_category).select_related('vendor_product')
        for prd in products_in_cust_cat:
            products_in_cust_cat_reward_dict[prd.vendor_product.id]=prd.reward_points
    for order_item in order_items:
        vp_id = int(order_item.vendor_product.id)
        p_reward_point = get_product_reward_points(user, order_item.vendor_product)

        # p_reward_point = order_item.vendor_product.get_product_reward_point()
        if vp_id in products_in_cust_cat_reward_dict.keys():
            p_reward_point = products_in_cust_cat_reward_dict[vp_id]

        earned_reward_points = p_reward_point * order_item.quantity
        order_reward_dict[order_item.order.id].append(earned_reward_points)
    return order_reward_dict


def send_item_order_cancel_notification(request,order,order_item,reason):
    email_list = []
    today = timezone.now().date()
    order_id = order.id
    data = []
    order = Order.objects.select_related().filter(id=order_id).first()
    data.append({'order': order, 'order_items': order_item})

    vendor_admin = VendorAdminUser.objects.select_related().filter(vendor_id=order.vendor_id).first()
    if EMAIL_SUPERADMIN_USER:

        email_list = EMAIL_SUPERADMIN_USER.split(',')

    if settings.ECOMM_COUNTRY == "UK":
        if vendor_admin:
            email_list.append(vendor_admin.user.email)
    else:
        if vendor_admin and order.visible_to_vendor==True:
            email_list.append(vendor_admin.user.email)
        else:
            pass

    user_name = ""
    user_email = ""
    if request.user.first_name:
        user_name += request.user.first_name
    if user_name and request.user.first_name:
        user_name += " " + request.user.last_name

    user_email = order.email
    try:
        logger.error("order cancel notification to customer")
        send_mail_util('mailers_inline_css/customer-order-cancel-notification.html',
                       "Order Cancel Notification for order# %s" % (order.id),
                       [user_email],
                       request, {'order_id': order_id,'data': data,'today':today,'items':order_item,'status':'Processed', 'username': user_name, 'SITE_URL': SITE_URL}, email_list)
    except Exception as e:
        # log errrors to log file
        logger.exception("error while sending order cancel notification email to customer.")
        # raise e

    try:
        logger.error("order notification to admin")
        send_mail_util('mailers_inline_css/order-cancel-notification.html', "Order Cancel Notification", email_list,
                       request, {'order_id': order_id, 'username': user_name,'items':order_item, 'reason' : reason, 'SITE_URL': SITE_URL})
    except Exception as e:
        # log errors to log file
        logger.exception("error while sending order notification email to admins.")



def get_shipping_charges_after_cancel_item(request,vendor,order,item_id):
    shipping_charges = decimal.Decimal('0.00')
    total = decimal.Decimal('0.00')
    total_weight_in_grams = decimal.Decimal('0.00')
    items = OrderItem.objects.exclude(id=item_id).filter(order__id=order.id).select_related('vendor_product')
    total = 0
    total_weight_in_grams = 0
    for item in items:
        total += item.item_total
        total_weight_in_grams += item.total_weight_in_grams
   
    delivery_args = {
        'svc_code_id':order.svc_code.id if order.svc_code else None,
        'del_choice_id':order.del_choice.id if order.del_choice else None,
        'del_slot_id':order.del_slot.id if order.del_slot else None,
    }                        
   
    del_api_enum = order.del_api_enum,
    delivery_data = cart2.get_delivery_data(delivery_args,vendor.id,del_api_enum,total_weight_in_grams)
    # print(delivery_data, "delivery_data")
    if delivery_data:
        shipping_charges = delivery_data.sum_ship_charge

    shp_chrgs = get_free_shp_charges(vendor,total,shipping_charges)
    # tup=calc_shp_chargs(vendor,total,total_weight_in_grams)
    shipping_charges = decimal.Decimal(shp_chrgs)

    # shipping_charges = get_free_shp_charges(vendor,total,shp_chrgs)
    # print(shipping_charges,shp_chrgs,'----------------------')
    return shipping_charges,total

# def update_order(request,order,item_id,order_item,total,shipping_charges):
#     #add back to stock
#     issue_qs = ProductStockIssue.objects.filter(order_line=order_item).select_related('stock_record')
#     if issue_qs:
#         issue = issue_qs.first()
#         affected_rows = ProductStockRecord.objects.filter(id=issue.stock_record.id).update(allocated_quantity=F('allocated_quantity') - order_item.quantity)
#         issue.quantity = 0
#         issue.save()
#         affected_rows = ProductStockSummary.objects.filter(vendor_product=order_item.vendor_product).update(quantity=F('quantity') + order_item.quantity)

#     order_items=OrderItem.objects.filter(id=item_id).delete()
#     order.shipping_charges = round_decimal(shipping_charges)
#     order.paypal_refund_total = round_decimal(order.paypal_refund_total - order_item.item_total)
#     order.balance_payable_by_payment_method = round_decimal(total + shipping_charges)
#     order.order_total = round_decimal(total + shipping_charges)
#     order.save()
#     deduct_reward_points(order)

def order_item_cancel_partial_old(request, order_id,item_id, template_name="accounts/order_item_cancel_partial.html"):

    order=get_object_or_404(Order.objects.select_related(), pk=order_id, user=request.user)
    order_item=get_object_or_404(OrderItem.objects.select_related('vendor_product'), pk=item_id,order=order)
    page_title = 'Order Item Details for Order #' + order_id
    today = timezone.now()
    response = {}
    if request.method == 'POST':
        order_cancel_form = OrderCancelItemForm(request.POST)
        if order_cancel_form.is_valid():
            with transaction.atomic():
                reason = order_cancel_form.cleaned_data.get('reason')
                if settings.ECOMM_COUNTRY == "UK":
                    refund = None
                    vendor = order_item.vendor_product.vendor
                    refund_amt = order_item.item_total
                    old_order_value = order.order_total
                    shipping_charges,total=get_shipping_charges_after_cancel_item(request,vendor,order,item_id) 
                    new_order_value = round_decimal(total + shipping_charges)
                    print(new_order_value,'new_order_value',old_order_value,'s',shipping_charges)
                    if new_order_value < old_order_value:
                        refund_amt = round_decimal(order_item.item_total - shipping_charges)
                        print('you are going to cancel your order hence we deduct shipping charges')
                        refund = paypal_refund_amount(request,order_id,refund_amt)
                        
                    elif new_order_value < old_order_value:
                            order_cancel_item = OrderCancelItem.objects.create(order=order,vendor_product=order_item.vendor_product,quantity=order_item.quantity,reason=reason,cancel_status=OrderCancel.CANCELLED,cancel_date=today)
                            update_order(request,order,item_id,order_item,total,shipping_charges)
                            send_item_order_cancel_notification(request,order,order_item,reason)
                            print('you are going to cancel your order hence we deduct shipping charges')
                            message = messages.success(request,"Your order has been successfully cancelled.")
                    else:
                        message = messages.error(request,"Unable to process cancel at this time.")

                    #refund
                    if refund and refund.status_code == 201:
                        print('Order Item Cancel Amount Refunded Successfully')
                        refund = refund.json()
                        status = refund.get('status','')
                        refund_id = refund.get('id','')
                        link = refund.get('links',[])
                        order_cancel_item = OrderCancelItem.objects.create(order=order,vendor_product=order_item.vendor_product,quantity=order_item.quantity,reason=reason,cancel_status=OrderCancel.CANCELLED,cancel_date=today)
                        order_refund = Refund.objects.create(order_cancel_item=order_cancel_item,payment_txnid=refund_id,refund_amt=refund_amt,refund_response=refund,refund_date=today)
                       
                        update_order(request,order,item_id,order_item,total,shipping_charges)
                        print('you are going to cancel your order hence we deduct shipping charges')
                        send_item_order_cancel_notification(request,order,order_item,reason)
                        message = messages.success(request,"Your order has been successfully cancelled.")
                    elif refund and refund.status_code != 201:
                        message = messages.error(request,"Unable to process cancel at this time.")
                else:
                    order_cancel = OrderCancelItem.objects.create(order=order,vendor_product=order_item.vendor_product,quantity=order_item.quantity,reason=reason,cancel_status=OrderCancel.CANCELLED,cancel_date=today)
                    order_items=OrderItem.objects.filter(id=item_id).delete()
                    message = messages.success(request,"Order Cancel request has been submitted.")
                    deduct_reward_points(order)
                    send_item_order_cancel_notification(request,order,order_item,reason)
                response.update({'message':message})

            return HttpResponse(response)
        else:
            print(order_cancel_form.errors)

    else:
        order_cancel_form = OrderCancelItemForm()

    return render(request, template_name, locals())




def update_order(request,order,item_id,order_item,total,shipping_charges):
    #add back to stock
    try:
        issue_qs = ProductStockIssue.objects.filter(order_line=order_item).select_related('stock_record')
        if issue_qs:
            issue = issue_qs.first()
            affected_rows = ProductStockRecord.objects.filter(id=issue.stock_record.id).update(allocated_quantity=F('allocated_quantity') - order_item.quantity)
            issue.quantity = 0
            issue.save()
            affected_rows = ProductStockSummary.objects.filter(vendor_product=order_item.vendor_product).update(quantity=F('quantity') + order_item.quantity)
    except Exception as e:
        print("not able to add stock back",e)
        
    order_items=OrderItem.objects.filter(id=item_id).delete()
    order.shipping_charges = round_decimal(shipping_charges)
    order.paypal_refund_total = round_decimal(order.paypal_refund_total - order_item.item_total)
    order.balance_payable_by_payment_method = round_decimal(total + shipping_charges)
    order.order_total = round_decimal(total + shipping_charges)
    order.save()
    deduct_reward_points(order)

def order_item_cancel_partial(request, order_id,item_id, template_name="accounts/order_item_cancel_partial.html"):

    order=get_object_or_404(Order.objects.select_related(), pk=order_id, user=request.user)
    order_item=get_object_or_404(OrderItem.objects.select_related('vendor_product'), pk=item_id,order=order)
    page_title = 'Order Item Details for Order #' + order_id
    today = timezone.now()
    response = {}
    if request.method == 'POST':
        order_cancel_form = OrderCancelItemForm(request.POST)
        if order_cancel_form.is_valid():
            with transaction.atomic():
                reason = order_cancel_form.cleaned_data.get('reason')
                if settings.ECOMM_COUNTRY == "UK":
                    refund = None
                    vendor = order_item.vendor_product.vendor
                    refund_amt = order_item.item_total
                    old_order_value = order.order_total
                    shipping_charges,total=get_shipping_charges_after_cancel_item(request,vendor,order,item_id) 
                    new_order_value = round_decimal(total + shipping_charges)
                    if not order.shipping_charges:
                        if shipping_charges:
                            print('shipping charges Applied,Unable to cancel')
                        else:
                            refund = paypal_refund_amount(request,order_id,refund_amt)
                    else:
                        refund = paypal_refund_amount(request,order_id,refund_amt)
                    
                    if refund and refund.status_code == 201:
                        print('Order Item Cancel Amount Refunded Successfully')
                        refund = refund.json()
                        status = refund.get('status','')
                        refund_id = refund.get('id','')
                        link = refund.get('links',[])
                        order_cancel_item = OrderCancelItem.objects.create(order=order,vendor_product=order_item.vendor_product,quantity=order_item.quantity,reason=reason,cancel_status=OrderCancel.CANCELLED,cancel_date=today)
                        order_refund = Refund.objects.create(order_cancel_item=order_cancel_item,payment_txnid=refund_id,refund_amt=refund_amt,refund_response=refund,refund_date=today)
                        update_order(request,order,item_id,order_item,total,shipping_charges)
                        # print('you are going to cancel your order hence we deduct shipping charges')
                        send_item_order_cancel_notification(request,order,order_item,reason)
                        status = 1
                        message = messages.success(request,"Your order item has been successfully cancelled.")
                    elif refund and refund.status_code != 201:
                        status = 0
                        message = messages.error(request,"Unable to process cancel at this time.")
                    elif shipping_charges:
                        status = 0
                        message = messages.error(request,"Sorry.You are not able to cancel items of Free Delivery ")
                    else:
                        status = 0
                        message = messages.error(request,"Unable to process cancel item at this time.")
                else:
                    order_cancel = OrderCancelItem.objects.create(order=order,vendor_product=order_item.vendor_product,quantity=order_item.quantity,reason=reason,cancel_status=OrderCancel.CANCELLED,cancel_date=today)
                    order_items=OrderItem.objects.filter(id=item_id).delete()
                    status = 1
                    message = messages.success(request,"Order Cancel request has been submitted.")
                    deduct_reward_points(order)
                    send_item_order_cancel_notification(request,order,order_item,reason)
                
                response.update({'message':message,'status':status})

            return HttpResponse(json.dumps(response), content_type='application/json')
        else:
            print(order_cancel_form.errors)

    else:
        order_cancel_form = OrderCancelItemForm()
        order_cancel_form_cod = OrderCancelItemForm()

    return render(request, template_name, locals())



def send_item_order_return_notification(request,order,comments,reason,status,order_return):
    email_list = []
    today = timezone.now().date()
    data = []
    order_id = order.id
    # print(order_return,'order_return')
    # order_return_item = OrderReturnItem.objects.filter(order=order,order_return__status=1)
    # return_id = None
    # refund_amt = decimal.Decimal('0.00')
    # for i in order_return_item:
    #     return_id = i.id
    # order_item = []
    # for key,item in item_ids.items():
    #     for itm in item:
    #         if itm:
    #             order_item.append(key)
    #             refund_amt +=round_decimal(decimal.Decimal(key.price * int(itm)))

    data.append({'order': order, 'order_return': order_return,})

    vendor_admin = VendorAdminUser.objects.select_related().filter(vendor_id=order.vendor_id).first()
    if EMAIL_SUPERADMIN_USER:

        email_list = EMAIL_SUPERADMIN_USER.split(',')

    if vendor_admin:
        email_list.append(vendor_admin.user.email)

    user_name = ""
    user_email = ""
    if request.user.first_name:
        user_name += request.user.first_name
    if user_name and request.user.first_name:
        user_name += " " + request.user.last_name

    user_email = order.email
    try:
        logger.error("order return notification to customer")
        send_mail_util('mailers_inline_css/customer-order-return-notification.html',
                       "Order Return Notification for order# %s" % (order.id),
                       [user_email],
                       request, {'order_id': order_id,'order_return': [order_return],'today':today,'status':status, 'username': user_name, 'SITE_URL': SITE_URL}, email_list)
    except Exception as e:
        # log errrors to log file
        logger.exception("error while sending order return notification email to customer.")
        # raise e

    try:
        logger.error("order notification to admin")
        send_mail_util('mailers_inline_css/order-return-notification.html', "Order Return Notification", email_list,
                       request, {'order_id': order_id, 'username': user_name,'order_return': [order_return],'status':status, 'reason' : reason,'comments' : comments, 'SITE_URL': SITE_URL})
    except Exception as e:
        # log errors to log file
        logger.exception("error while sending order notification email to admins.")




def get_shipping_charges_after_return_item(request,order,item_ids,order_returned_dict):
    shipping_charges = decimal.Decimal('0.00')
    vendor = order.vendor
    total = decimal.Decimal('0.00')
    total_weight_in_grams = decimal.Decimal('0.00')
    for item,qty in item_ids.items():
        if item.id not in order_returned_dict.keys():
            for qt in qty:
                if qt and qt <  item.quantity:
                    remaining_qt = item.quantity - qt
                    total += round_decimal(decimal.Decimal(item.price * remaining_qt))
                    total_weight_in_grams += round_decimal(decimal.Decimal(item.weight_in_grams * remaining_qt))
                    # print(total_weight_in_grams,total,'ifffffffff')
                elif not qt :
                    total += item.item_total
                    total_weight_in_grams += item.total_weight_in_grams
        if item.id in order_returned_dict.keys():
            returned_quantity = order_returned_dict[item.id]
            if returned_quantity and int(sum(returned_quantity)) < item.quantity:
                add_qty = int(sum(returned_quantity)) + int(qty[0])
                remaining_qt = int(item.quantity) - int(add_qty)
                if remaining_qt <= item.quantity:
                    total += round_decimal(decimal.Decimal(item.price * remaining_qt))
                    total_weight_in_grams += round_decimal(decimal.Decimal(item.weight_in_grams * remaining_qt))
                
    
    delivery_args = {
        'svc_code_id':order.svc_code.id if order.svc_code else None,
        'del_choice_id':order.del_choice.id if order.del_choice else None,
        'del_slot_id':order.del_slot.id if order.del_slot else None,
    }                        
   
    del_api_enum = order.del_api_enum,
    delivery_data = cart2.get_delivery_data(delivery_args,vendor.id,del_api_enum,total_weight_in_grams)
    if delivery_data:
        shipping_charges = delivery_data.sum_ship_charge

    shp_chrgs = get_free_shp_charges(vendor,total,shipping_charges)
    # shp_chrgs = get_free_shp_charges_by_order_date(vendor,total,shipping_charges,order.order_date)
    # tup=calc_shp_chargs(vendor,total,total_weight_in_grams)
    shipping_charges = decimal.Decimal(shp_chrgs)

    print(shipping_charges,total,'new_order_value')
    return shipping_charges,total


def return_entire_order_transaction(order_return_dict, order_return_items, order, order_items, request):
    # error_return = True
    comments = order_return_dict.get('comments')
    reason = order_return_dict.get('reason')
    account_no = order_return_dict.get('account_no')
    bank = order_return_dict.get('bank')
    branch_name = order_return_dict.get('branch_name')
    ifsc_code = order_return_dict.get('ifsc_code')
    return_amount_total = order_return_dict.get('return_amount_total')
    refund_amt_total =decimal.Decimal(0.00)
    # save order return ******************
    order_return = OrderReturn.objects.create(order=order, vendor_id=order.vendor_id, customer=request.user, comments=comments, reason=reason, status=OrderReturn.SUBMITTED)

    for item_dict in order_return_items:
        return_quantity = item_dict.get('quantity_to_return', 0)
        order_quantity = item_dict.get('quantity', 0)
        item_total = item_dict.get('item_total', 0)
        refund = item_dict.get('refund')
        return_opt = item_dict.get('return_opt')
        refund_opt = item_dict.get('refund_opt')
        actual_order_quantity = item_dict.get('actual_order_quantity')
         
        if order_quantity and return_opt:
            orderitem=None
            for oi in order_items:
                if oi.vendor_product == item_dict.get('vendor_product', None):
                    orderitem = oi
            assert orderitem
            # refund_amt = item_dict.get('refund_amt')
            refund_amt_total += item_total
            returned_qty = ReturnProductStockRecord.objects.filter(
                order=order, vendor_product=item_dict.get('vendor_product', None)).aggregate(Sum('quantity'))
            # *********************************
            if returned_qty['quantity__sum'] is None or (returned_qty['quantity__sum'] + order_quantity) <= actual_order_quantity:

                stock_issue = ProductStockIssue.objects.filter(order_line=orderitem)
                order_return_item = OrderReturnItem.objects.create(
                    order_return=order_return, order=order, order_line=orderitem,refund_amt=item_total, vendor_product=orderitem.vendor_product, stock_record=stock_issue.first().stock_record, quantity=order_quantity,return_opt=return_opt,refund_opt=refund_opt)
                order_return.refund =refund
                order_return.refund_amt_total =refund_amt_total
                order_return.save()

                #update order to know this order return request submitted
                order.is_order_returned = True
                order.save()

                # if settings.ECOMM_COUNTRY == "UK":
                #     files = []
                #     files.append(item_dict.get('image',None))
                #     files.append(item_dict.get('image1',None))
                #     files.append(item_dict.get('image2',None))
                #     files.append(item_dict.get('image3',None))
                #     files.append(item_dict.get('image4',None))
                #     if not files:
                #         msg = 'Please add image for the item.'
                #         raise OrderReturnException(msg)

                #     for file in files:
                #         if file:
                #             OrderReturnItemImage.objects.create(order_return_item=order_return_item,image=file)
               
                ReturnProductStockRecord.objects.create(
                    order_return=order_return, order_return_item=order_return_item, order=order, vendor_product=orderitem.vendor_product, quantity=order_quantity)
            else:
                raise OrderReturnException('Cant Return More than order quantity !')
        else:
            pass
    # if error_return:
    #     msg = 'enter the data for return/replace'
    #     raise OrderReturnException(msg)

    return order_return


@login_required
def order_return_new(request, order_id, template_name="registration/order_return_partial2.html"):
    order = get_object_or_404(Order.objects.select_related(), pk=order_id, user=request.user)
    order_items = OrderItem.objects.select_related('vendor_product').select_related('vendor_product__product').filter(
        order=order)

    order_items_list = list(order_items)
    avail_return_items_list = get_return_items_list(order_items_list)
    initial = {'comments': '', 'refund_amount': '0.00'}

    initial_return_items = []

    order_returned_dict = collections.defaultdict(list)
    order_return_items = OrderReturnItem.objects.filter(order=order)
    for order_return_item in order_return_items:
        order_returned_dict[order_return_item.order_line.id].append(order_return_item.quantity)

    # todo - fetch already returned items and their quantities
    for oi in order_items:
        if oi.id in avail_return_items_list:
            returned_quantity = 0
            if oi.id in order_returned_dict.keys():
                returned_quantity = sum(order_returned_dict[oi.id])
            avail_quant = oi.quantity - returned_quantity
            per_item_amt = oi.item_total / oi.quantity
            avail_amount = round(avail_quant * per_item_amt, 2)
            if avail_quant > 0:
                initial_return_items.append(
                    {'vendor_product': oi.vendor_product,
                     'actual_order_quantity': oi.quantity,
                     'quantity': avail_quant,
                     'vendor_product_name': oi.vendor_product.product.title,
                     'quantity_to_return': 0,
                     'return_this_item': False,
                     'item_total': avail_amount,
                     'order_item_id': oi.id,
                     'refund_amount': '0.00',
                     })
    if request.method == 'POST':
        order_return_item_formset = OrderReturnItemFormSet(request.POST,request.FILES)
        order_return_item_formset.extra = len(initial_return_items)
        # if order_return_form.is_valid() and order_return_item_formset.is_valid():
        order_return_form = OrderReturn3Form(request.POST)
        item_ids = collections.defaultdict(list)
        order_return = []
        if order_return_item_formset.is_valid() and order_return_form.is_valid():
            try:
                with transaction.atomic():
                    order_return_items = order_return_item_formset.cleaned_data
                    order_return_form_data = order_return_form.cleaned_data
                    return_entire_order = order_return_form_data.get('return_entire_order')
                    ship_charges = decimal.Decimal('0.00')
                    total = decimal.Decimal('0.00')
                    item_rtrn = False
                    if return_entire_order:
                        order_return = return_entire_order_transaction(order_return_form.cleaned_data,
                                                                order_return_item_formset.cleaned_data, order, order_items,
                                                                request)
                    else:
                        for item_dict in order_return_items:
                            return_quantity = item_dict.get('quantity_to_return', 0)
                            order_quantity = item_dict.get('quantity', 0)
                            return_opt = item_dict.get('return_opt')
                            for oi in order_items:
                                if oi.vendor_product == item_dict.get('vendor_product', None) and oi not in item_ids:
                                    item_ids[oi].append(return_quantity)
                    
                            if return_quantity:
                                if return_quantity > order_quantity:
                                    msg = 'return quantity can not be more than order quantity.'
                                    raise OrderReturnException(msg)

                        if not order.shipping_charges:
                            shipping_charges,total=get_shipping_charges_after_return_item(request,order,item_ids,order_returned_dict) 
                            ship_charges =shipping_charges

                            if ship_charges and not total:
                                item_rtrn = True
                            elif not ship_charges and total:
                                item_rtrn = True
                        else:
                            item_rtrn = True

                        if item_rtrn:
                            order_return = return_order_transaction(order_return_form.cleaned_data,
                                                                order_return_item_formset.cleaned_data, order, order_items,
                                                                request)
                        else:
                            msg = 'Sorry! You are not eligble to return free shipped order items.You can return the entire order.'
                            raise OrderReturnException(msg)

            except OrderReturnException as return_err:

                # log
                msg = messages.add_message(request, messages.ERROR, return_err.message)
                return render(request, "registration/order_return_partial2.html", locals())

            except Exception as e:
                # log
                # print e
                logger.exception("Error occured while returning order")
                messages.add_message(request, messages.ERROR, "Error occured")
                return render(request, "registration/order_return_partial2.html", locals())
                # raise e

            msg = messages.add_message(request, messages.SUCCESS, "Order Return request has been  submitted.")
            comments = order_return_form.cleaned_data.get('comments')
            reason = order_return_form.cleaned_data.get('reason')
            status = "Submitted"
            send_item_order_return_notification(request,order,comments,reason,status,order_return)

            base_url = reverse('account_order_details')  
            query_string =  urllib.parse.urlencode({'orderId': order_id})  
            url = '{}?{}'.format(base_url, query_string)  
            return redirect(url) 
            # return HttpResponse(response)
        else:

            print(order_return_form.errors)
            print(order_return_item_formset.errors)

            return render(request, "registration/order_return_partial2.html", locals())

            # return HttpResponseRedirect(reverse('return_detail', kwargs={'order_return_id': order_return.id}))
    else:
        # refund_form = RefundForm()
        order_return_form = OrderReturn3Form()
        order_return_item_formset = OrderReturnItemFormSet(initial=initial_return_items,
                                                           queryset=OrderReturnItem.objects.none())
        order_return_item_formset.extra = len(initial_return_items)

    return render(request, "registration/order_return_partial2.html", locals())



def get_order_item_return_avail_quantity(order,order_item):
    remaining_qt = 0
    item_returned = False
    order_returned_dict = collections.defaultdict(list)
    order_return_items = OrderReturnItem.objects.filter(order=order)
    for order_return_item in order_return_items:
        order_returned_dict[order_return_item.order_line.id].append(order_return_item.quantity)

    if order_item.id in order_returned_dict.keys():
        returned_quantity = order_returned_dict.get(order_item.id)
        if int(sum(returned_quantity)) < order_item.quantity:
            remaining_qt =order_item.quantity - int(sum(returned_quantity))
        elif int(sum(returned_quantity)) == order_item.quantity:
            remaining_qt = 0
            item_returned = True
    else:
        remaining_qt =order_item.quantity

    return remaining_qt,item_returned


def Convert(tup, di): 
    di = dict(tup)
    val = [] 
    for key, value in di.items():
        val.append(value)
    return val
      
def returnNotMatches(a, b):
    return [x for x in a if x not in b]

def productsubscribe(request, template_name='accounts/productsubscribe.html'):

    # if (request.user.is_authenticated):
    #     return render(request, '404.html')
    package_dict = {}
    package_ = []

    package = Package.objects.all()

    for pack in package:
        package_.append(pack.title)
        package_dict[pack.id] = pack

    # sub_ = []
    # sub_dic = []
    sub = Subscription.objects.all()
    # for su in sub:
    #     print(su.package.id, 'kkkkkkkkkkkkkkkkkkkkkkkkkk')
    #     sub_dic.append(su.package.id)
    #     sub_.append(su.package.title)

    # package_list = []

    # for id, pack in package_dict.items():
    #     if id not in sub_dic:
    #         package_list.append(pack)

    # none_match = returnNotMatches(package_, sub_)
    # print(none_match, "oooooooooooooooo")

    # print(package_list, "package")



    # for pa in package_dict.items():
    #     for su in sub_:
    #         print(pa,"dict")
    #         if 
    # data = Subscription.FREQ_CHOICES
    # tup = list(data)

    # data_2 = ProductSubscribe.WEEKS
    # tup_ = list(data_2)
    # dic = {}
    # dic_ = {}
    # weeks = Convert(tup_, dic_)
    # orig = Convert(tup, dic)

    success_url = reverse('productsubscribe')
    form = ProductSubscribe()
    if request.method == "POST":
        print(request.POST)
        user_ = request.user
        qty = request.POST.get('qty')
        # check_in_date = request.POST.get('dpd1')
        # check_out_date = request.POST.get('dpd2')
        # adult = request.POST.get('adult_value')
        # children = request.POST.get('child_value')
        print(qty,'qty')
        # pack = request.POST.get('pck')
        # frequency = request.POST.get('frq')
        # qty = request.POST.get('qty')
        # ondate = request.POST.get('on_date')
        # week = request.POST.get('week')
        # startdate = request.POST.get('start_time')
        # enddate = request.POST.get('end_time')
        # # print(pack,frequency, qty, ondate, week, startdate, enddate,"jjjjjjjjjjjjjjjjjjjjjj")
        # # data = Package.objects.get(title=pack)
        # if pack and frequency and qty and ondate and week and startdate and enddate:
        #     save_data = Subscription.objects.create(user = user_ ,package =data ,quantity = qty,frequency =frequency ,
        #                 on_date =ondate ,week_days = week,time_st = startdate ,time_end=enddate)

        #     print(save_data)
        # else:
        #     print('some value is missing so i can not save please fix it...')




        form = ProductSubscribe(request.POST)

        if form.is_valid():
            return HttpResponseRedirect(success_url)


    context = {'form':form,'sub' : sub,'package_dict':package_dict,'title':"Product Subscribe"}
    return render(request, template_name,context )


# 

    # if request.method == 'POST':
    #     form = AccomodationPricingForm(request.POST, instance=instance)
    #     if form.is_valid():
    #         with transaction.atomic():
    #             form.save()
    #         return HttpResponseRedirect(success_url)
    # else:
    #     form = AccomodationPricingForm(instance=instance)
    # context = {'form' : form, 'title' : 'Update Accomodation Pricing'}
    # return render(request, template_name, context)





def delete_subscription(request, pk):
    # if request.user.is_authenticated:
    #     return render(request, '404.html')
    success_url = reverse('productsubscribe')
    subs = Subscription.objects.get(pk=pk)
    subs.delete()
    messages.error(request, "Successfully Deleted Subscription")
    return HttpResponseRedirect(success_url)



def subscription_active_deactive(request, pk, value):

    success_url = reverse('productsubscribe')
    # print(value,"value")
    # subs = Subscription.objects.get(id=pk)
    # print(subs, 'id')
    subs = Subscription.objects.get(pk=pk)
    print(subs)
    if value == 'subscribe':
        subs.active = True
        subs.save()
        messages.error(request, "Successfully Subscribe Subscription")
        print(subs.active,'successfully subscribe')
    elif value == 'unsubscribe':
        subs.active = False
        subs.save()
        messages.error(request, "Successfully UnSubscribe Subscription")
        print('successfully unsubscribe')

    return HttpResponseRedirect(success_url)







# SubscriptionForm
# subscriptionform

def subscription_list(request, template_name='subscription_list.html'):
    if not (request.user.is_authenticated):
        return render(request, '404.html')
    success_url = reverse('subscription_list')
    accopri = Subscription.objects.all()
    return render(request, template_name, locals())



def add_subscription(request,package_id,template_name='accounts/add_subscription.html'):
    # print(value,"value")
    # if not (request.user.is_authenticated):
    #     return render(request, '404.html')
    print(package_id,'kkkkkkkkkkkkkkkk')
    print(request.POST)
    success_url = reverse('productsubscribe')
    accompri = Subscription.objects.all()
    if request.method == 'POST':
        form = SubscriptionForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = SubscriptionForm(initial={'package':package_id})
    context = {'accompri' : accompri, 'form' : form, 'title' : 'Add Subscription'}
    return render(request, template_name, context)



def edit_subscription_(request,pk, template_name='accounts/subscription_form.html'):
    # if not (request.user.is_authenticated):
        # return render(request, '404.html')
    # instance = Subscription.objects.get(id=pk)
    # form1 = ProductSubscribe()
    success_url = reverse('productsubscribe')
    instance = Subscription.objects.get(pk=pk)
    if request.method == 'POST':
        print(request.POST,"555555555555555555555555555555555555")
        form = SubscriptionForm(request.POST, instance=instance)
        if form.is_valid():
            # week_days = form.cleaned_data.get('week_days')
            # print(week_days, type(week_days), "www")
            # str_week = ""
            # for week in week_days:
            #     if str_week:
            #         str_week = "%s," %str_week
            #     # str_week += week
            #     str_week = "%s%s" %(str_week,week)

            # curr_weekdays = ",".join(week_days)
            # print(curr_weekdays, type(curr_weekdays))
            with transaction.atomic():
                form.save()
                # form.week_days = str_week
                # form.save()
                # print(form.week_days)
            return HttpResponseRedirect(success_url)
    else:
        form = SubscriptionForm(instance=instance)
    context = {'form' : form, 'title' : 'Update Subscription'}
    return render(request, template_name, context)

def skip_subscription(request,pk, template_name='accounts/subscription_skip.html'):
    # if not (request.user.is_authenticated):
        # return render(request, '404.html')
    # instance = Subscription.objects.get(id=pk)
    # form1 = ProductSubscribe()
    success_url = reverse('productsubscribe')
    instance = Subscription.objects.get(pk=pk)
    if request.method == 'POST':
        # print(request.POST,"555555555555555555555555555555555555")
        form = SubscriptionSkipForm(request.POST, instance=instance)
        if form.is_valid():
            week_days = form.cleaned_data.get('week_days')
            skip_dates = form.cleaned_data.get('skip_dates')
            parts= skip_dates.split(',')
            temp=[]
            print(parts,"parts")
            temp_days = ",".join(parts)
            print(temp_days,"temp_days",type(temp_days))
            # assert False
            # print(week_days, type(week_days), "www")
            str_week = ""
            for week in week_days:
                if str_week:
                    str_week = "%s," %str_week
                # str_week += week
                str_week = "%s%s" %(str_week,week)

            # print(curr_weekdays, type(curr_weekdays))
            with transaction.atomic():
                form.save()
                form.week_days = str_week
                form.save()
                # print(form.week_days)
            return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
    else:
        form = SubscriptionSkipForm(instance=instance)
    context = {'form' : form, 'title' : 'Update Subscription'}
    return render(request, template_name, context)


def delete_subscription(request, pk):
    if not (request.user.is_authenticated):
        return render(request, '404.html')
    success_url = reverse('subscription_list')
    accompri = Subscription.objects.get(pk=pk)
    accompri.delete()
    messages.error(request, "Successfully Deleted Subscription")
    return HttpResponseRedirect(success_url)



















def basket_landing_page(request,template_name='tags/basket_landing_page.html'):
    # basket = 'basket'
    # context = {'basket' : basket}
    pack = Package.objects.all()


    context = {'pack' : pack}
    return render(request, template_name, context)


from cart import cart2
def add_basket_subscription(request,package_id,template_name='tags/basket_landing_page.html'):

    print(request.POST)
    basket = 'detail and add page'
    success_url = reverse('basket_landing_page')
    accompri = Subscription.objects.all()
    package = Package.objects.get(id=package_id)
    package_exclude = Package.objects.exclude(id=package_id)
    if request.method == 'POST':
        form = SubscriptionForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                sub = form.save(commit=False)
                sub.package_id = package_id
                # sub.package
                sub.save()
                print(sub, sub.id,"hhhhhhhhhhhhhhhhhh")
                subscription_id = sub.id
                # if subscribe == true
                # subscribe save here
                # else
                # pass a variable here withname subscription id get it in checkout if true save the address to that subscription id

                # post checkout check username and package id is created for this 
                package_vps = package.get_products_qs()
                # request.session['subscription_id'] = subscription_id

                for package_vp in package_vps:
                    product_slug = package_vp.product.slug
                    vendor_id = package_vp.vendor_id
                    quantity = sub.quantity
                    try:
                        cart2.add_to_cart(request, product_slug, vendor_id, quantity, package_id,subscription_id)


                        # get cart item here and update package_id and subscription id
                    except Exception as e:
                        print(e)
                        raise e

            # add_package_to_cart(request, package_id, subscribe=True)


            return HttpResponseRedirect(success_url)
    else:
        frequency_list = []
        days_list = []
        frq = Subscription.FREQ_CHOICES
        week = Subscription.DAY_CHOICES
        for key, value in dict(frq).items():
            frequency_list.append(value)
        for key, value in dict(week).items():
            days_list.append(value)
        form = SubscriptionForm(initial={'package':package_id,'quantity':1})
    context = {'accompri' : accompri,'package' :package, 'form' : form,'package_exclude':package_exclude,'basket' : basket, 'title' : 'Add Subscription','frequency_list' : frequency_list ,'days_list' :days_list, 'package_id':package_id}
    return render(request, template_name, context)



def save_subscription(request):
    if request.method == "POST":
        qty = request.POST.get('qty', None)
        frq = request.POST.get('frq', None)
        start_time = request.POST.get('start_time', None)
        end_time = request.POST.get('end_time', None)
        on_date = request.POST.get('on_time', None)
        radio_checked = request.POST.get('radio_checked', None)
        check_sun = request.POST.get('check_sun', None)
        check_mon = request.POST.get('check_mon', None)
        check_tue = request.POST.get('check_tue', None)
        check_wed = request.POST.get('check_wed', None)
        check_thur = request.POST.get('check_thur', None)
        check_fri = request.POST.get('check_fri', None)
        check_sat = request.POST.get('check_sat', None)
        package = request.POST.get('package', None)

        # print(qty, 'data')
        # print(frq, 'data')
        # print(start_time, 'data')
        # print(end_time, 'data')
        # print(on_date, 'data')
        # print(radio_checked, 'data')
        # print(check_sun, 'data')
        # print(check_mon, 'data')
        # print(check_tue, 'data')
        # print(check_wed, 'data')
        # print(check_thur, 'data')
        # print(check_fri, 'data')
        # print(check_sat, 'data')
        # print(package, 'data')

        weekdays_list = [check_sun,check_mon,check_tue,check_wed,check_thur,check_fri,check_sat,radio_checked]
        weekdays = [(x).lower() for x in weekdays_list if x is not None]
        user = request.user
        pack = Package.objects.get(id=package)

        if frq == "Custom weekdays":
            frq = 'custom_day'
        if frq == "Daily":
            frq = 'daily'
        if frq == "Weekly":
            frq = 'weekly'
        if frq == "Fortnightly":
            frq = 'fortnightly'
        if frq == "Monthly":
            frq = 'monthly'

        if on_date:
            subscription_save = Subscription.objects.create(package=pack, quantity=qty, frequency=frq,
                                             on_date=on_date, weekdays=weekdays, time_st=start_time, time_end=end_time)
        else:
            subscription_save = Subscription.objects.create(package=pack, quantity=qty, frequency=frq,
                                             weekdays=weekdays, time_st=start_time, time_end=end_time)
       

        package = pack
        print(subscription_save.id,"kkkkkkkkkkk")
        package_vps = package.get_products_qs()
        # request.session['subscription_id'] = subscription_id

        for package_vp in package_vps:
            product_slug = package_vp.product.slug
            vendor_id = package_vp.vendor_id
            quantity = qty
            try:
                cart2.add_to_cart(request, product_slug, vendor_id, quantity, package.id,subscription_save.id)


                # get cart item here and update package_id and subscription id
            except Exception as e:
                print(e)
                raise e

        # print(subscription_save)

        data = {'frq' : frq}
    return JsonResponse(data)

def buy_once(request):
    if request.method == "POST":
        package = request.POST.get('package', None)
        quantity = request.POST.get('quantity', None)
        pack = Package.objects.get(id=package)

        package = pack
        package_vps = package.get_products_qs()
         # request.session['subscription_id'] = subscription_id

        for package_vp in package_vps:
            product_slug = package_vp.product.slug
            vendor_id = package_vp.vendor_id
            # quantity = qty
            try:
                cart2.add_to_cart(request, product_slug, vendor_id, quantity, package.id, None)


                # get cart item here and update package_id and subscription id
            except Exception as e:
                print(e)
                raise e

        data = {'qty_val_buy_once' : quantity}
    return JsonResponse(data)