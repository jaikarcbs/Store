import calendar
import collections
import datetime
import decimal
# import the logging library
import logging
# from datetime import *
from datetime import datetime, timedelta, timezone

# from checkout.models import FinancialYear
import attr
import django.utils.timezone
#-------------Vendor Catalog Setup --------------
import django_filters
import unicodecsv as csv
from accounts.models import (CustomerCategoryPricing,
                             CustomerCategoryRewardPoint,
                             CustomerCategoryRewardPointPercentage,
                             RewardPointPercentage, UserProfile)
from cart import cart2
from catalog.models import (AttributeOption, Brand, Category, HsnCode,
                            InterStateTax, IntraStateTax, PayableToVendor,
                            PayableToVendorDetail, Product, ProductAttribute,
                            ProductCategories, ProductVariationAttribute,
                            StateProvince, Taxclass, Vendor, VendorAdminUser,
                            VendorProduct,DeliveryOption,VendorZipCode,VendorShippingChargesGroup,ShippingChargesSlab,FreeShippingOrderValue,VenFreeShpOrdVal,Picture)
# from django.core.context_processors import csrf
from catalog.views import get_product_reward_points
from checkout.models import (Invoice, InvoiceLineItem, InvoiceSetupException,
                             Order, OrderCancel, OrderConversation, OrderEdit,
                             OrderEditDetail, OrderItem, OrderItemTax,
                             OrderPickupRequest, OrderReturn, OrderReturnItem,
                             ProductStockSummary, Refund,
                             ShippingChargeReconciliation,ConsignStatus, OrdCnsgnStatus)
# from jsonview.decorators import json_view
from crispy_forms.utils import render_crispy_form
from customercredit.models import CustomerCredit
from dateutil.parser import *
from dateutil.relativedelta import *
from dateutil.rrule import *
from django import forms
from django.contrib import messages
from django.core.mail import mail_managers
from django.db import connection
from django.db import models as django_models
from django.db import transaction
from django.db.models import Count, Max, Min, Q, Sum
from django.forms import modelformset_factory,formset_factory
from django.forms.models import inlineformset_factory, model_to_dict
from django.http import (Http404, HttpResponse, HttpResponseRedirect,
                         JsonResponse)
from django.shortcuts import get_object_or_404, redirect, render
from django.template import RequestContext
from checkout.models import Order, ProductStockSummary,ProductStockRecord, OrderItem, \
    Invoice, InvoiceLineItem, InvoiceSetupException, OrderItemTax
from django.db.models import Sum
from catalog.models import VendorAdminUser, VendorProduct, Category, Product, Brand,HsnCode,AttributeOption,ProductAttribute,ProductVariationAttribute,Taxclass, ProductCategories, StateProvince
from django.urls import reverse
# import calendarr
from django.utils import timezone
from django.utils.encoding import force_text
from django.utils.text import slugify
from emailtemplate.models import EmailTemplate
from facetednav.models import CategorySummary
from mascat import models as mascat_models
from myecommshop.settings import EMAIL_SUPERADMIN_USER, SITE_URL,USE_SHARED_CATALOG
from myutils.decimal_utils import round_decimal
from myutils.mail_utils import send_mail_util
from support.models import Conversation, Query
from wkhtmltopdf.views import PDFTemplateView
from myutils.import_csv import import_vendor_product_rank,import_categories,import_vendor_price,import_inventory,import_vendor_zipcodes
from django.conf import settings
from myecommshop.settings import NO_IMAGE_PLACEHOLDER_NAME_250x250
# Create your views here.
from .forms import (AirwayBillNoUpdateForm, AttributeoptionForm, BrandForm,
                    CancelAdminForm, CategoryForm,VendorProductForm, ConversationForm,
                    CustomerSearchForm, DownloadOrdersForm,
                    FinanceFromToThruForm, HsnCodeForm, InvoiceDocUploadForm,
                    InvoiceForm, OrderCancelStatusUpdateForm,
                    OrderConversationForm, OrderCourierPartnerUpdateForm,
                    OrderFilterForm, OrderForm, OrderItemFormset,
                    OrderPickupRequestForm, OrderReturnUpdateForm,OrderReturnItemUpdateFormSet,
                    OrderStatusUpdateForm, OrderValueForm, PaidToVendorForm,
                    PendingOrderForm, ProductFilterForm, ProductForm,
                    ProductStockFormset, QueryForm, ReconciliationsFormSet,
                    RefundAdminForm, RRefundAdminForm, ShipDocUploadForm,
                    ShippingChargeReconUpdateForm, StockRangeForm,
                    SuperAdminDaywiseFilterForm, SuperAdminMonthwiseFilterForm,
                    TaxclassForm, VendorAdminDaywiseFilterForm,
                    VendorAdminMonthwiseFilterForm,CsvImportForm,DeliveryOptionForm,VendorZipCodeForm,VenFreeShpOrdValForm,
                    FreeShippingOrderValueForm,VendorDelOptForm,VendorPayOptForm,SuperAdminVendorPayOptForm,CollectionRequestForm, NewDownloadOrdersForm)
from .models import SuperAdminDashboardPref, VendorAdminDashboardPref
from checkout.models import VendorDelOpt,VendorPayOpt,PaymentGateway, PaymentGatewayParam,CollectionRequest,VendorDelApiParam, DhlAuthToken
from checkout.views import paypal_refund_amount
from dashboard.forms import PaymentGatewayForm, PaymentGatewayParamForm, VendorPaymentGatewayForm
from catalog.models import VendorOrderComm
from myutils.decimal_utils import round_decimal
from mascat import models as mascat_models
from catalog import models as catalog_models
from myutils import import_csv as myutils
from . import forms
from django.contrib.auth.models import User
from django.db.models import ProtectedError
from math import ceil
import requests
# Get an instance of a logger
logger = logging.getLogger(__name__)
# from . import order_edit
# from .order_edit import make_initial_order_edit_obj, make_updated_order_edit_object

import datetime
from decimal import Decimal
import json
import pprint
import requests
from urllib.parse import urlencode
from base64 import b64decode


def vendor_dashboard_mng_dunzo_shipment(request, vendor_slug=None, template_name='dashboard/vendor_dashboard_mng_dunzo_shipment.html'):

    allow_admin_users_only(request)

    context = {'vendor_slug':vendor_slug,}
    vendor = Vendor.objects.get(slug=vendor_slug)
    order_qs=Order.objects.filter(vendor__slug = vendor_slug, del_api_enum="dunzo", status=Order.SUBMITTED)
    order_dict = {}
    for order in order_qs :
        order_dict[order.id] = order
    if request.method == "POST":
        postdata = request.POST.copy()
        order_id = postdata.get('order_id', None)


        url = 'https://<dunzo_host>/api/v1/tasks'
        payload = {
            "request_id": "b115d54b-c044-4387-a629-4df0a3c0af17",
            "pickup_details": {
                "lat": 12.97239,
                "lng": 12.92239,
                "address": {
                "apartment_address" : "200 Block 4",
                "street_address_1": "Suncity Apartments",
                "street_address_2": "Bellandur",
                "landmark": "Iblur lake",
                "city": "Bangalore",
                "state": "Karnataka",
                "pincode": "560103",
                "country": "India"
            }
            },
            "drop_details": {
                "lat": 12.97239,
                "lng": 12.97239,
                "address": {
                    "apartment_address" : "204 Block 4",
                    "street_address_1": "Suncity Apartments",
                    "street_address _2": "Bellandur",
                    "landmark": "Iblur lake",
                    "city": "Bangalore",
                    "state": "Karnataka",
                    "pincode": "560103",
                    "country": "India"
                    }
            },
            "sender_details": {
                "name": "Puneet",
                "phone_number": "9999999999"
            },
            "receiver_details": {
                "name": "Vijendra",
                "phone_number": "9999999998"
            },
            "otp_required": true,
            "package_content": [“Documents | Books”, “Clothes | Ac
            cessories”, “Electronic Items”],
            "package_approx_value": 250,
            "special_instructions": "Fragile items. Handle with great care!!",
            "payment_method": "COD",
            "payment_data": {
                "amount": 990.0,
                "collect_delivery_charge": true
            },
            "delivery_type": "SCHEDULED",
            "schedule_time": 1597095046
        }
        headers = { 'client-id':client_id, 'Authorization': auth_token, 
                    'Content-Type': 'application/json', 'Accept-Language': 'en_US', }
        r = requests.post(url, data=payload, headers=headers)


    context.update({'order_list':order_qs, 'vendor_title':vendor.title})
    return render(request, template_name, context)


def get_dunzo_authtoken(request):
    url = 'https://<dunzo_host>/api/v1/token'

    headers = { 'client-id':client_id, 'Authorization': auth_token, 
                'Content-Type': 'application/json', 'Accept-Language': 'en_US', }
    r = requests.get(url, headers=headers)
    
    auth_token = r.json()[0].get("token")

    return {
    'auth_token':auth_token,
    }

# (have_authtoken ? (is_valid ? (create_task [order_id/orer_ids, drop_location/drop_locations] [task_id, state, price, eta, ]) : (get_dunzo_authtoken [credentials] [token])) : get_dunzo_authtoken(::repeat loop))