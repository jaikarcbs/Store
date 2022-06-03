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
                            VendorProduct,DeliveryOption,VendorZipCode,VendorShippingChargesGroup,ShippingChargesSlab,FreeShippingOrderValue,VenFreeShpOrdVal,Picture,Package,Subscription)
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
                    FreeShippingOrderValueForm,VendorDelOptForm,VendorPayOptForm,SuperAdminVendorPayOptForm,CollectionRequestForm, NewDownloadOrdersForm,FranchiseForm,ServicePointParamForm)
from .models import SuperAdminDashboardPref, VendorAdminDashboardPref
from checkout.models import VendorDelOpt,VendorPayOpt,PaymentGateway, PaymentGatewayParam,CollectionRequest,VendorDelApiParam, DhlAuthToken,ServPointZipCode,ServPoint
from checkout.views import paypal_refund_amount
from dashboard.forms import PaymentGatewayForm, PaymentGatewayParamForm, VendorPaymentGatewayForm,VendorAdminUserForm,ServicePointForm,AsgnDunzoForm,SubscriptionForm
from catalog.forms import PackageAdminForm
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
from myutils.shipstation import ShipmentLabel , ShipStationAddress , ShipStationContainer , ShipStationWeight
from myutils.dhl_customer import AuthToken, CollectRequest, DomesticConsignment, CollectionInfo, Delivery, Address, Parcel, Recipient, Address, InboxReturnDetail, ReturnCustomsDeclaration
# from . import order_edit
# from .order_edit import make_initial_order_edit_obj, make_updated_order_edit_object

from customercredit.models import CustCredLimit, CustCredAvail, CustCredRepay

class Vector(tuple):

    def __add__(self, other):
        return type(self)(l + r for l, r in zip(self, other))

    def __sub__(self, other):
        return type(self)(l - r for l, r in zip(self, other))

    def __radd__(self, other):
        return type(self)(l + r for l, r in zip(self, other))

    def __lsub__(self, other):
        return type(self)(r - l for l, r in zip(self, other))


def allow_admin_users_only(request):
    if not (request.user.is_authenticated and (request.user.is_staff == True or request.user.is_superuser == True)):
        raise Http404("")
        # return render(request, '404.html')


def get_vendor_slug_and_title(request, vendor_slug):

    vendor_title = None
    vendor_admin = None

    if request.user.is_superuser:
        assert vendor_slug

        vendor = Vendor.objects.get(status='approved', slug=vendor_slug)
        vendor_title = vendor.title

    elif request.user.is_staff:
        vendor_admin = None
        vendor_title = None
        try:

            vendor_admin = VendorAdminUser.objects.select_related('vendor').get(
                user=request.user, vendor__slug=vendor_slug, vendor__status='approved')
            vendor_slug = vendor_admin.vendor.slug
            vendor_title = vendor_admin.vendor.title
        except VendorAdminUser.DoesNotExist:
            raise Http404("")
            # return render(request, '404.html')
    else:
        raise Http404("")

    return vendor_slug, vendor_title, vendor_admin


def get_order_and_order_items(request, order_id):
    vendor_slug = None
    vendor_admin = None

    order = None
    order_items = None

    if request.user.is_staff == True and request.user.is_superuser == False:

        vendor_admin = get_object_or_404(
            VendorAdminUser.objects.select_related(), user=request.user)
        vendor_slug = vendor_admin.vendor.slug

        # if no such order exist, throw 404exception

        order = get_object_or_404(
            Order.objects.select_related(), id=order_id, vendor__slug=vendor_slug)
        order_items = OrderItem.objects.filter(order_id=order_id)

    elif request.user.is_superuser == True:
        order = get_object_or_404(Order.objects.select_related(), id=order_id)
        order_items = OrderItem.objects.filter(order_id=order_id)

    return (order, order_items,)

#not used
# def pending_orders(request, template_name='pending_orders.html'):

#     # permission check *********
#     if not (request.user.is_authenticated and request.user.is_staff == True):
#         return render(request, '404.html')

#     vendor_slug = None
#     vendor_admin = None
#     if vendor_slug:
#         try:
#             vendor_admin = VendorAdminUser.objects.get(
#                 vendor__slug=vendor_slug, user=request.user)
#         except VendorAdminUser.DoesNotExist:
#             return render(request, '404.html')
#     else:
#         try:

#             vendor_admin = VendorAdminUser.objects.select_related(
#                 'vendor').get(user=request.user)
#             vendor_slug = vendor_admin.vendor.slug
#         except VendorAdminUser.DoesNotExist:
#             return render(request, '404.html')

#     total_pending_orders = Order.objects.filter(
#         status__in=[Order.SUBMITTED, Order.PROCESSED], vendor__slug=vendor_slug)
#     PendingOrderFormSet = modelformset_factory(
#         Order, form=PendingOrderForm, extra=0)

#     # AuthorFormSet = modelformset_factory(Author, fields=('name', 'title'))
#     if request.method == "POST":
#         formset = PendingOrderFormSet(request.POST, request.FILES,
#                                       queryset=total_pending_orders)
#         if formset.is_valid():
#             formset.save()
#             # Do something.

#             return redirect('pending_orders')
#         # else:
#         #   print formset.errors
#         #   print "formset invalid"
#     else:
#         formset = PendingOrderFormSet(queryset=total_pending_orders)

#     # return render(request, 'manage_authors.html', {'formset': formset})
#     return render(request, template_name, locals())

#not used
# def pending_orders2(request, template_name='pending_orders.html'):
#     # permission check *********
#     if not (request.user.is_authenticated and request.user.is_superuser == True):
#         return render(request, '404.html')

#     total_pending_orders = Order.objects.filter(
#         status__in=[Order.SUBMITTED, Order.PROCESSED])
#     PendingOrderFormSet = modelformset_factory(
#         Order, form=PendingOrderForm, extra=0)

#     # AuthorFormSet = modelformset_factory(Author, fields=('name', 'title'))
#     if request.method == "POST":
#         formset = PendingOrderFormSet(request.POST, request.FILES,
#                                       queryset=total_pending_orders)
#         if formset.is_valid():
#             formset.save()
#             # Do something.

#             return redirect('pending_orders2')
#         # else:
#         #   print formset.errors
#         #   print "formset invalid"
#     else:
#         formset = PendingOrderFormSet(queryset=total_pending_orders)

#     # return render(request, 'manage_authors.html', {'formset': formset})
#     return render(request, template_name, locals())


def pending_order_list(request, vendor_slug=None, template_name='dashboard/pending_order_list.html'):

    allow_admin_users_only(request)

    # vendor_slug = None
    vendor_admin = None
    pending_orders = None

    order_status = None

    # if this is a POST request we need to process the form data
    if request.method == 'POST':
        # create a form instance and populate it with data from the request:
        form = OrderFilterForm(request.POST)
        # check whether it's valid:
        if form.is_valid():
            # process the data in form.cleaned_data as required
            # ...
            # redirect to a new URL:
            # return HttpResponseRedirect('/thanks/')
            order_status = form.cleaned_data.get(
                'order_status', Order.SUBMITTED)

    # if a GET (or any other method) we'll create a blank form
    else:
        initial = {'order_status': Order.SUBMITTED, }
        order_status = Order.SUBMITTED
        form = OrderFilterForm(initial=initial)

    # return render(request, 'name.html', {'form': form})

# delivery_option
# entry_tax

# ship_doc_upload_by
# inv_doc_upload_by
# courier_partner
# cancel_reason
    orders = Order.objects.filter(status__in=[order_status], del_api_enum="self", on_store_purchase=False).select_related('vendor').select_related('vendor_city').select_related('coupon')

    for ords in orders:
        if request.user.is_staff == True and request.user.is_superuser == False and ords.visible_to_vendor==True:

            vendor_admin = get_object_or_404(
                VendorAdminUser.objects.select_related(), user=request.user)
            vendor_slug = vendor_admin.vendor.slug

            if settings.ECOMM_COUNTRY == "UK":
                pending_orders = Order.objects.filter(status__in=[order_status], vendor__slug=vendor_slug, del_api_enum="self", on_store_purchase=False).select_related('vendor')
            else:
                pending_orders = Order.objects.filter(status__in=[order_status], vendor__slug=vendor_slug,visible_to_vendor=True, del_api_enum="self", on_store_purchase=False).select_related('vendor')
            # pending_orders = Order.objects.filter( status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.CANCELLED], vendor__slug=vendor_slug)

        if request.user.is_superuser == True:
            if vendor_slug :
                pending_orders = Order.objects.filter(
                    status__in=[order_status], vendor__slug=vendor_slug, del_api_enum="self", on_store_purchase=False).select_related('vendor')
            else:
                pending_orders = Order.objects.filter(
                    status__in=[order_status], del_api_enum="self", on_store_purchase=False).select_related('vendor')

        # pending_orders = Order.objects.filter( status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.CANCELLED])

    return render(request, template_name, locals())


def send_mail_to_vendor(request,order_id):
    email_list = []
    order = Order.objects.get(id=order_id)
    vendor_admin = VendorAdminUser.objects.select_related().filter(vendor_id=order.vendor_id).first()
    user_name = order.user.first_name

    if vendor_admin :
        email_list.append(vendor_admin.user.email)
    else:
        pass
    try:
        logger.error("order notification to admin")
        send_mail_util('mailers_inline_css/order-notification.html', "Order Notification", email_list,
                       request, {'order_id': order_id, 'username': user_name, 'SITE_URL': SITE_URL})
    except Exception as e:
        # log errors to log file
        logger.exception("error while sending order notification email to admins.")


def visile_to_vendor(request,order_id):

    if order_id :
        pending_orders = Order.objects.filter(id=order_id,visible_to_vendor=False).update(id=order_id,visible_to_vendor=True)
        send_mail_to_vendor(request,order_id)
    else:
        pass

    success_url = reverse('pending_order_list_all')
    return HttpResponseRedirect(success_url)

def visile_to_vendor_slug(request,order_id,vendor_slug=None):

    if order_id and vendor_slug:
        pending_orders = Order.objects.filter(id=order_id, visible_to_vendor=False).update(id=order_id,visible_to_vendor=True)
        send_mail_to_vendor(request,order_id)

    else:
        pass

    success_url = reverse('pending_order_list', kwargs={'vendor_slug':vendor_slug})
    return HttpResponseRedirect(success_url)



class MyPDF(PDFTemplateView):
    # filename = 'invoice.pdf'
    template_name = 'invoice.html'
    cmd_options = {
        'margin-top': 3,
        'quiet': None, 
        'enable-local-file-access': True
    }

    def get_filename(self):
        order_id = self.kwargs.get('order_id', None)
        return "invoice_for_order_no_%s.pdf" % str(order_id)

    def get_context_data(self, **kwargs):
        context = super(MyPDF, self).get_context_data(**kwargs)
        invoice = Invoice.objects.get(order_id=kwargs['order_id'])
        line_items = InvoiceLineItem.objects.filter(invoice=invoice)

        context['invoice'] = invoice
        context['line_items'] = line_items
        context['site_url'] = SITE_URL

        return context
        # return render(template_name, context)


class MyOrderPDF(PDFTemplateView):
    template_name = 'order_details_pdf.html'
    cmd_options = {
        'margin-top': 3,
    }

    def get_filename(self):
        order_id = self.kwargs.get('order_id', None)
        return "order_details_for_order_no_%s.pdf" % str(order_id)

    def get_context_data(self, **kwargs):
        context = super(MyOrderPDF, self).get_context_data(**kwargs)
        order = Order.objects.get(id=kwargs['order_id'])
        order_items = OrderItem.objects.filter(order=order)

        context['order'] = order
        context['order_items'] = order_items
        context['site_url'] = SITE_URL

        return context


def update_airway_bill_no(request, vendor_slug, order_id, template_name='dashboard/update_airway_bill_no.html'):

    allow_admin_users_only(request)

    order, order_items = get_order_and_order_items(request, order_id)

    airway_bill_no_form = None

    if request.user.is_superuser:

        if request.method == "POST":
            airway_bill_no_form = AirwayBillNoUpdateForm(
                request.POST, request.FILES, instance=order)
            if airway_bill_no_form.is_valid():
                order = airway_bill_no_form.save()

                airway_bill_no_form = AirwayBillNoUpdateForm(instance=order)

                messages.add_message(
                    request, messages.SUCCESS, 'Information updated !')
        else:
            airway_bill_no_form = AirwayBillNoUpdateForm(instance=order)

    return render(request, template_name, locals())


def upload_ship_dispatch_doc(request, vendor_slug, order_id, template_name='dashboard/upload_ship_dispatch_doc.html'):

    allow_admin_users_only(request)

    order, order_items = get_order_and_order_items(request, order_id)

    if request.method == "POST":
        ship_doc_upload_form = ShipDocUploadForm(
            request.POST, request.FILES, instance=order)

        if ship_doc_upload_form.is_valid():
            order = ship_doc_upload_form.save()
            ship_doc_upload_form = ShipDocUploadForm(instance=order)

            messages.add_message(request, messages.SUCCESS,
                                 'Information updated !')
    else:
        ship_doc_upload_form = ShipDocUploadForm(instance=order)

    return render(request, template_name, locals())


def upload_invoice_doc(request, vendor_slug, order_id, template_name='dashboard/upload_invoice_doc.html'):

    allow_admin_users_only(request)

    order, order_items = get_order_and_order_items(request, order_id)

    if request.method == "POST":
        invoice_doc_upload_form = InvoiceDocUploadForm(
            request.POST, request.FILES, instance=order)

        if invoice_doc_upload_form.is_valid():
            order = invoice_doc_upload_form.save()
            invoice_doc_upload_form = InvoiceDocUploadForm(instance=order)

            messages.add_message(request, messages.SUCCESS,
                                 'Information updated !')
    else:
        invoice_doc_upload_form = InvoiceDocUploadForm(instance=order)

    return render(request, template_name, locals())
def update_courier_partner(request, vendor_slug, order_id, template_name='dashboard/update_courier_partner.html'):

    allow_admin_users_only(request)

    order, order_items = get_order_and_order_items(request, order_id)

    if request.method == "POST":
        update_order_courier_partner_form = OrderCourierPartnerUpdateForm(
            request.POST, instance=order)

        if update_order_courier_partner_form.is_valid():
            order = update_order_courier_partner_form.save(commit=False)
            try:
                with transaction.atomic():
                    order.save()
                    messages.add_message(
                        request, messages.SUCCESS, 'Courier Partner updated successfully !')
            except Exception as e:
                # need to log here ************
                logger.exception(e)
                messages.add_message(request, messages.ERROR, 'Update Error !')

    else:
        update_order_courier_partner_form = OrderCourierPartnerUpdateForm(instance=order)

    context = {
        'update_order_courier_partner_form':update_order_courier_partner_form,
        'vendor_slug':vendor_slug,
        'order_id':order_id,
        'order':order,
    }

    return render(request, template_name, context)



def update_order_status(request, vendor_slug, order_id, template_name='dashboard/update_order_status.html'):

    allow_admin_users_only(request)

    order, order_items = get_order_and_order_items(request, order_id)

    invoice = None
    if request.method == "POST":
        update_order_status_form = OrderStatusUpdateForm(
            request.POST, instance=order)

        if update_order_status_form.is_valid():
            order = update_order_status_form.save(commit=False)
            try:
                with transaction.atomic():

                    order.save()
                    # status_consign = status_consign_dict.get(order.status,None)
                    # if status_consign:
                    consign_status = None
                    now_time = datetime.now()
                    try:
                        consign_status = ConsignStatus.objects.get(del_api_enum=order.del_api_enum, code=order.status)
                    except Exception as e:
                        raise e
                        logger.exception(e)
                    if consign_status:
                        OrdCnsgnStatus.objects.create(order=order,del_api_enum=order.del_api_enum,status=consign_status,status_dt=now_time  )
                        order.cnsgn_status = consign_status
                        order.cnsgn_status_dt = now_time
                        order.save()
                    update_order_status_form = OrderStatusUpdateForm(
                        instance=order)
                    # create invoice if status is "completed"
                    if order.status == Order.COMPLETED:
                        # update_stock_records(order)
                        if not order.user.is_superuser:
                            update_reward_points(order)
                        # invoice = Invoice.create_from_order(
                        #     order, request.user)
                        # messages.add_message(
                        #     request, messages.SUCCESS, 'Invoice -%s generated successfully !' % invoice.invoice_number)
                        # messages.add_message(request, messages.SUCCESS, 'Status updated successfully !')
                # print invoice
            # except InvoiceSetupException:
            #     messages.add_message(request, messages.ERROR, 'Update Error. InvoiceSetup needs to be done !')
            except Exception as e:
                # need to log here ************
                # raise
                logger.exception(e)
                messages.add_message(request, messages.ERROR,'Update Error !')
            else:
                messages.add_message(
                    request, messages.SUCCESS, 'Status updated successfully !')
            finally:
                pass

    else:
        update_order_status_form = OrderStatusUpdateForm(instance=order)

    return render(request, template_name, locals())


def order_pickup_request_success(request, vendor_slug, order_id, template_name='dashboard/order_pickup_request_success.html'):
    return render(request, template_name, locals())


def send_mail_to_admin(subject, body):
    try:
        mail_managers(subject, body)

        # send_mail_util('mailers_inline_css/account-confirmation.html', "Account confirmation",  [EMAIL_SUPERADMIN_USER], self.request, context)
    except Exception as e:
        logger.exception(
            "error while sending account confirmation mail to customer")


def order_pickup_request(request, vendor_slug, order_id, template_name='dashboard/order_pickup_request.html'):
    allow_admin_users_only(request)
    # order, order_items = get_order_and_order_items(request, order_id)

    pickup_request = None

    pickup_request_qs = OrderPickupRequest.objects.filter(
        order_id=order_id).order_by('-created')

    if request.method == "POST":
        pickup_request_form = OrderPickupRequestForm(request.POST)

        if pickup_request_form.is_valid():
            pickup_request = pickup_request_form.save(commit=False)
            pickup_request.order_id = order_id
            pickup_request.vendor_admin = request.user
            pickup_request.save()

            # ********************************************************
            subject = 'Pickup request for order# %s' % (str(order_id))

            body = """
                hi Admin,

                Pickup request has been raised for order# {order_id}  by  admin user- {admin}

                vendor - {vendor_slug}

                Pickup request comment - {comment}
                """.format(order_id=order_id, admin=request.user, vendor_slug=vendor_slug, comment=pickup_request.comment)

            send_mail_to_admin(subject, body)
            # ***********************************************************

            messages.add_message(request, messages.SUCCESS,
                                 'Information updated !')

            return redirect('admin_order_pickup_request_success', order_id=order_id, vendor_slug=vendor_slug)

    else:
        pickup_request_form = OrderPickupRequestForm()

    return render(request, template_name, locals())


def order_query_success(request, vendor_slug, order_id, template_name='dashboard/order_query_success.html'):
    return render(request, template_name, locals())


def order_queries(request, vendor_slug, order_id, template_name='dashboard/order_queries.html'):

    allow_admin_users_only(request)

    # order, order_items = get_order_and_order_items(request, order_id)

    conversations = OrderConversation.objects.filter(
        order_id=order_id).order_by('created')

    if request.method == "POST":
        conversation_form = OrderConversationForm(request.POST)

        if conversation_form.is_valid():
            conversation = conversation_form.save(commit=False)
            conversation.order_id = order_id
            if request.user.is_superuser:
                conversation.super_user = request.user
            else:
                conversation.vendor_admin = request.user
            conversation.save()

            # ********************************************************
            subject = 'Query by Vendor for order# %s' % (str(order_id))

            body = """
                hi Admin,

                A Query has been raised for order# {order_id}  by  admin user- {admin}

                vendor - {vendor_slug}

                message - {message}
                """.format(order_id=order_id, admin=request.user, vendor_slug=vendor_slug, message=conversation.message)

            send_mail_to_admin(subject, body)
            # ***********************************************************

            messages.add_message(request, messages.SUCCESS,
                                 'Information updated !')

            return redirect('admin_order_query_success', order_id=order_id, vendor_slug=vendor_slug)

    else:
        conversation_form = OrderConversationForm()

    return render(request, template_name, locals())


def download_invoice(request, vendor_slug, order_id, template_name='dashboard/download_invoice.html'):
    allow_admin_users_only(request)
    order, order_items = get_order_and_order_items(request, order_id)
    try:
        order_completed=Order.objects.filter(id=order_id,status=Order.COMPLETED)
    except Order.DoesNotExist:
        # Order does not yet exist
        # raise e
        pass
    invoice = None
    try:
        invoice = Invoice.objects.get(order_id=order_id)


    except Invoice.DoesNotExist:
        # invoice does not yet exist for this order_id
        # raise e
        pass
    if request.method == "POST":
        form = InvoiceForm(request.POST)

        if form.is_valid():
            invoice_number = form.cleaned_data.get('invoice_number')
            invoice = form.save(commit=False)
            try:
                invoice = Invoice.create_from_order(order, request.user,invoice_number)
                messages.add_message(request, messages.SUCCESS, 'Invoice -%s generated successfully !' % invoice.invoice_number)
            except Exception as e:
                logger.exception('Unable to generate invoice.',e)
                messages.add_message(request, messages.ERROR, 'Unable generate invoice. %s' %e)

    else:
        form =InvoiceForm()
        print(form.errors)


    return render(request, template_name, locals())


def order_detail(request, vendor_slug, order_id, template_name='dashboard/order_detail.html'):

    allow_admin_users_only(request)

    order, order_items = get_order_and_order_items(request, order_id)

    return render(request, template_name, locals())


def order_detail_print(request, vendor_slug, order_id, template_name='dashboard/order_detail_print.html'):

    allow_admin_users_only(request)
    order_items_total = decimal.Decimal(0.00)


    order, order_items = get_order_and_order_items(request, order_id)
    for oi in order_items:
        order_items_total += oi.item_total

    return render(request, template_name, locals())


def get_order_summary(vendor_slug, from_date, thru_date=None):
    assert(from_date)
    # print from_date
    # print vendor_slug

    if thru_date:
        qs = Order.objects.filter(order_date__gte=from_date + relativedelta(hour=0, minute=0), order_date__lte=thru_date + relativedelta(
            hour=23, minute=59), vendor__slug=vendor_slug, status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED])
    else:
        qs = Order.objects.filter(order_date__gte=from_date + relativedelta(hour=0, minute=0),  order_date__lte=from_date + relativedelta(
            hour=23, minute=59), vendor__slug=vendor_slug, status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED],)
    # if thru_date:
    #     qs = Order.objects.filter(order_date__date__range=(from_date, thru_date), vendor__slug=vendor_slug, status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED])
    # else:
    #     qs = Order.objects.filter(order_date__date=from_date, vendor__slug=vendor_slug, status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED],)

    result = qs.values('vendor_id').annotate(
        order_count=Count('vendor_id'), order_value=Sum('order_total'))

    # print result

    order_count = 0
    order_value = decimal.Decimal(0)

    if result:
        order_count = result[0].get('order_count', 0)
        order_value = result[0].get('order_value', decimal.Decimal(0))

        if not order_value:
            order_value = decimal.Decimal(0)
        else:
            order_value = decimal.Decimal(order_value)

    return (order_count, order_value)


def get_order_summary_for_today(vendor_slug):

    TODAY = timezone.now()
    summ = get_order_summary(vendor_slug, from_date=TODAY)
    return summ


def get_order_summary_for_yesterday(vendor_slug):

    TODAY = timezone.now()
    yesterday = TODAY + relativedelta(days=-1)
    summ = get_order_summary(vendor_slug, from_date=yesterday)
    return summ


def get_order_summary_for_this_week(vendor_slug):

    TODAY = timezone.now()
    seven_days_back = TODAY + relativedelta(days=-7)
    summ = get_order_summary(
        vendor_slug, from_date=seven_days_back, thru_date=TODAY)
    return summ


def get_order_summary_for_this_month(vendor_slug):

    TODAY = timezone.now()
    this_month_start = TODAY + relativedelta(day=1)
    summ = get_order_summary(
        vendor_slug, from_date=this_month_start, thru_date=TODAY)
    return summ


def get_order_summary_for_last_month(vendor_slug):

    TODAY = timezone.now()
    last_month_start = TODAY + relativedelta(day=1, months=-1)
    last_month_end = TODAY + relativedelta(day=31, months=-1)
    summ = get_order_summary(
        vendor_slug, from_date=last_month_start, thru_date=last_month_end)

    # print summ
    return summ


def get_order_summary_till_date(vendor_slug):

    result = Order.objects.filter(vendor__slug=vendor_slug, status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED]).values(
        'vendor_id').annotate(order_count=Count('vendor_id'), order_value=Sum('order_total'))

    # print result

    order_count = 0
    order_value = decimal.Decimal(0)

    if result:
        order_count = result[0].get('order_count', 0)
        order_value = result[0].get('order_value', decimal.Decimal(0))

        if not order_value:
            order_value = decimal.Decimal(0)
        else:
            order_value = decimal.Decimal(order_value)

    # print (order_count, order_value)
    return (order_count, order_value)


def get_order_summary_quarterwise(vendor_slug):

    # TODAY = django.utils.timezone.now().date()
    # fin_year=FinancialYear.objects.filter(from_date__lte = TODAY , thru_date__gte = TODAY).first()

    order_date_dict = Order.objects.filter(vendor__status='approved', vendor__slug=vendor_slug, status__in=[
                                           Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED]).aggregate(Min('order_date'), Max('order_date'))

    min_date = order_date_dict.get(
        'order_date__min', timezone.now() + relativedelta(hour=0, minute=0))
    max_date = order_date_dict.get(
        'order_date__max', timezone.now() + relativedelta(hour=23, minute=59))

    if not min_date:
        min_date = timezone.now() + relativedelta(hour=0, minute=0)
    if not max_date:
        max_date = timezone.now() + relativedelta(hour=23, minute=59)

    truncate_month = connection.ops.date_trunc_sql('month', 'order_date')
    result = Order.objects.filter(vendor__status='approved', vendor__slug=vendor_slug, status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED]).extra(
        {'month': truncate_month}).values('vendor_id',  'month',).annotate(order_count=Count('vendor_id'), order_value=Sum('order_total')).order_by('vendor_id',  'month')

    # Order.objects.filter().extra({'month':"Extract(month from created)"}).values_list('month').annotate(Count('id'))

    start = min_date + relativedelta(day=1)
    end = max_date

    # determine start and end of quarter
    q_dates = []
    while start <= max_date:

        # first time *******
        if start == min_date:

            if start.month in [1, 2, 3]:
                end = start + \
                    relativedelta(month=3, day=31, hour=23, minute=59)
            elif start.month in [4, 5, 6]:
                end = start + \
                    relativedelta(month=6, day=31, hour=23, minute=59)
            elif start.month in [7, 8, 9]:
                end = start + \
                    relativedelta(month=9, day=31, hour=23, minute=59)
            elif start.month in [10, 11, 12]:
                end = start + \
                    relativedelta(month=12, day=31, hour=23, minute=59)
        else:
            pass

        q_dates.append((start.date(), end.date()))

        # determine dates of next quarter

        if start.month in [1, 2, 3]:
            start = start + relativedelta(month=4, day=1, hour=0, minute=0)
            end = start + relativedelta(months=+ 2, day=31, hour=23, minute=59)
        elif start.month in [4, 5, 6]:
            start = start + relativedelta(month=7, day=1, hour=0, minute=0)
            end = start + relativedelta(months=+ 2, day=31, hour=23, minute=59)
        elif start.month in [7, 8, 9]:
            start = start + relativedelta(month=10, day=1, hour=0, minute=0)
            end = start + relativedelta(months=+ 2, day=31, hour=23, minute=59)
        elif start.month in [10, 11, 12]:
            start = start + \
                relativedelta(month=1, day=1, years=+ 1, hour=0, minute=0)
            end = start + relativedelta(months=+ 2, day=31, hour=23, minute=59)

    # determine order count and value ****
    qq_summ = []

    for s, e in q_dates:
        summ = decimal.Decimal(0)
        count = decimal.Decimal(0)
        for r in result:
            if isinstance(r.get('month'), str):
                month_date = parse(r.get('month')).date()
            else:
                month_date = r.get('month')

            if isinstance(month_date, datetime):
                month_date = month_date.date()
                
            # if month_date.date() >= s and month_date.date() <= e:
            if month_date >= s and month_date <= e:
                summ += decimal.Decimal(r.get('order_value'))
                count += decimal.Decimal(r.get('order_count'))

        qq_summ.append((s, e, count, summ))

    # quarter_start_date_list = list(rrule(MONTHLY, interval=3, dtstart=fin_year.from_date, until =fin_year.thru_date))
    # q_summ=[]
    # for start in quarter_start_date_list:
    #     end = start+relativedelta(months=+3 , days=-1)

    #     if start.date() > TODAY:
    #         break

    #     c,v = get_order_summary(vendor_slug, from_date=start, thru_date=end)
    #     q_summ.append( (start, end, c,v))
    # return q_summ

    return qq_summ

# from admin_dashboard.views import update_reward_points

def get_order_summary_day_and_month_wise(vendor_slug, daywise_from_date, daywise_thru_date, monthwise_from_date, monthwise_thru_date):

    # daywise_summ_list=Order.objects.filter(vendor__status='approved' ,vendor__slug=vendor_slug, status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED], order_date__date__range=(daywise_from_date, daywise_thru_date)).values('order_date').annotate(order_count=Count('id'), order_value=Sum('order_total'))

    # daywise_summ_list_for_month=Order.objects.filter(vendor__status='approved' ,vendor__slug=vendor_slug, status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED], order_date__date__range=(monthwise_from_date, monthwise_thru_date)).values('order_date').annotate(order_count=Count('id'), order_value=Sum('order_total'))
    daywise_summ_list = Order.objects.extra({'ordered_on': "date(order_date)"}).filter(vendor__status='approved', vendor__slug=vendor_slug, status__in=[
        Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED], order_date__gte=daywise_from_date, order_date__lte=daywise_thru_date).values('ordered_on').annotate(order_count=Count('id'), order_value=Sum('order_total'))

    daywise_summ_list_for_month = Order.objects.extra({'ordered_on': "date(order_date)"}).filter(vendor__status='approved', vendor__slug=vendor_slug, status__in=[
        Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED], order_date__gte=monthwise_from_date, order_date__lte=monthwise_thru_date).values('ordered_on').annotate(order_count=Count('id'), order_value=Sum('order_total'))

    # min and max order dates *******
    order_date_dict = Order.objects.filter(vendor__status='approved', vendor__slug=vendor_slug, status__in=[
                                           Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED], order_date__gte=monthwise_from_date, order_date__lte=monthwise_thru_date).aggregate(Min('order_date'), Max('order_date'))
    # order_date_dict=Order.objects.filter(vendor__status='approved', vendor__slug=vendor_slug, status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED],order_date__date__range=(monthwise_from_date, monthwise_thru_date)).aggregate(Min('order_date'), Max('order_date'))

    min_date = order_date_dict.get(
        'order_date__min', timezone.now() + relativedelta(hour=0, minute=0))
    max_date = order_date_dict.get(
        'order_date__max', timezone.now() + relativedelta(hour=23, minute=59))

    if not min_date:
        min_date = timezone.now() + relativedelta(hour=0, minute=0)
    if not max_date:
        max_date = timezone.now() + relativedelta(hour=23, minute=59)

    # arrive at monthly summ from daywise summ...
    monthly_summ_dict = collections.defaultdict(
        lambda: Vector((0, decimal.Decimal(0.0))))
    for day in daywise_summ_list_for_month:

        # print type(day.get('ordered_on'))
        if isinstance(day.get('ordered_on'), str):
            ordered_on = parse(day.get('ordered_on'))
        else:
            ordered_on = day.get('ordered_on')

        order_count = day.get('order_count')
        order_value = decimal.Decimal(day.get('order_value'))
        # print ordered_on

        key = str(ordered_on + relativedelta(day=1))

        monthly_summ_dict[key] += (order_count,  order_value)

    # ordered in proper way *********
    start_date = min_date.date() + relativedelta(day=1)
    end_date = max_date.date()
    monthly_start_date_list = list(
        rrule(MONTHLY, dtstart=start_date, until=end_date, bymonthday=1))
    monthly_summ = []
    for st in monthly_start_date_list:
        end = st + relativedelta(day=31)
        c, v = monthly_summ_dict.get(str(st.date()), (0, decimal.Decimal(0)))
        monthly_summ.append((st, end, c, v))

    return daywise_summ_list, monthly_summ


def get_pending_orders(vendor_slug):

    status_lst = Order.objects.filter(status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.CANCELLED], vendor__slug=vendor_slug)\
        .values('status').annotate(order_count=Count('id'))

    return status_lst


def download_orders(request, vendor_slug, from_date, thru_date,order_s,order_detailed):
    # print vendor_slug

    assert from_date
    assert thru_date

    # permission check *********
    if not (request.user.is_authenticated and (request.user.is_staff == True or request.user.is_superuser == True)):
        raise Http404("")

    if not vendor_slug:
        raise Http404("")

    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(
        request, vendor_slug)

    # Create the HttpResponse object with the appropriate CSV header.
    filename = "%s_orders_%s.csv" % (vendor_slug, str(datetime.now()))
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="%s"' % (filename)

    writer = csv.writer(response, encoding='utf-8')
    o_items = []
    # orders_qs=Order.objects.filter(vendor__slug=vendor_slug)

    if order_detailed:
        if order_s == "all":
            # print('this all condition')
            o_items = OrderItem.objects.filter(order__vendor__slug=vendor_slug, order__order_date__gte=from_date, order__order_date__lte=thru_date).select_related(
            'order').select_related('order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
        else:
            # print('this not all condition')
            o_items = OrderItem.objects.filter(order__vendor__slug=vendor_slug, order__order_date__gte=from_date, order__order_date__lte=thru_date,order__status=order_s).select_related(
            'order').select_related('order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
        writer.writerow([

            'Order Id',

            'Order Date',
            'Status',
            'Ip Address',
            'User',
            'Transaction Id',
            'Vendor Title',
            'Vendor Business Name',
            'Vendor State Id',
            'Payment Method',
            'Delivery Instructions',
            'Cash On Delivery Percent',
            'Cash On Delivery Charges',
            'Shipping Charges Slab From Gms',
            'Shipping Charges Slab To Gms',
            'Delivery Option Title',
            'Delivery Option Percent',
            'Delivery Option Charges',
            'Avail Credit',
            'Availed Credit Amount',
            'Entry Tax Percent',
            'Entry Tax Title',
            'Entry Tax Amount',
            'Balance Payable By Payment Method',
            'Order Total',
            'Comments',
            'Airway Bill No',
            'Is Payment Done',
            'Mihpayid',
            'Payment Gateway Mode',
            'Payment Gateway Status',
            'Payment Gateway Type',
            'Bank Ref Num',
            'Payu Money Id',
            'Error Code',
            'Error Message',
            'Coupon Code',
            'Coupon Discount Percent',
            'Coupon Discount Amount',
            'Coupon Discount Type',
            'Coupon Applicable Total',
            'Airway Bill No Document',
            'Airway Bill No Doc Upload By',
            'Shipment Dispatch Document',
            'Ship Doc Upload By',
            'Invoice Document',
            'Inv Doc Upload By',
            'Super User Comments',

            'Product',
            'Quantity',
            'Price Excl Tax',
            'Discount Percent',
            'Discounted Price',
            'Tax Class Title',
            'Tax Class Percent',
            'Price',
            'Weight In Grams',
            'Total Weight In Grams',
            'Tax Amount',
            'Item Total',
            'Universal Product Sku',
            'Vendor Sku',
        ])

        for item in o_items:

            writer.writerow([
                item.order_id,

                item.order.order_date,
                item.order.get_status_display(),
                item.order.ip_address,
                item.order.user,
                item.order.transaction_id,
                item.order.vendor_title,
                item.order.vendor_exact_business_name,
                item.order.vendor_state_id,
                item.order.payment_method,
                item.order.delivery_instructions,
                item.order.cash_on_delivery_percent,
                item.order.cash_on_delivery_charges,
                item.order.shipping_charges_slab_from_gms,
                item.order.shipping_charges_slab_to_gms,
                item.order.delivery_option_title,
                item.order.delivery_option_percent,
                item.order.delivery_option_charges,
                item.order.avail_credit,
                item.order.availed_credit_amount,
                item.order.entry_tax_percent,
                item.order.entry_tax_title,
                item.order.entry_tax_amount,
                item.order.balance_payable_by_payment_method,
                item.order.order_total,
                item.order.comments,
                item.order.airway_bill_no,
                item.order.is_payment_done,
                item.order.mihpayid,
                item.order.payment_gateway_mode,
                item.order.payment_gateway_status,
                item.order.payment_gateway_type,
                item.order.bank_ref_num,
                item.order.payu_money_id,
                item.order.error_code,
                item.order.error_message,
                item.order.coupon_code,
                item.order.coupon_discount_percent,
                item.order.coupon_discount_amount,
                item.order.coupon_discount_type,
                item.order.coupon_applicable_total,
                item.order.airway_bill_no_document,
                item.order.airway_bill_no_doc_upload_by,
                item.order.shipment_dispatch_document,
                item.order.ship_doc_upload_by,
                item.order.invoice_document,
                item.order.inv_doc_upload_by,
                item.order.super_user_comments,

                item.title,
                item.quantity,
                item.price_excl_tax,
                item.discount_percent,
                item.discounted_price,
                item.tax_class_title,
                item.tax_class_percent,
                item.price,
                item.weight_in_grams,
                item.total_weight_in_grams,
                item.tax_amount,
                item.item_total,
                item.universal_product_sku,
                item.vendor_sku,
            ])
    else:
        if order_s == "all":
        # print('this all condition')
            o_items = Order.objects.filter(vendor__slug=vendor_slug, order_date__gte=from_date, order_date__lte=thru_date).select_related('user')
        else:
            # print('this not all condition')
            o_items = Order.objects.filter(vendor__slug=vendor_slug, order_date__gte=from_date, order_date__lte=thru_date,status=order_s).select_related('user')

        writer.writerow([

            'Order Id',
            'Order Date',
            'Status',
            'User',
            'Email',
            'Number of items',
            'Transaction Id',
            'Vendor Title',
            'Payment Method',
            'Delivery Option Title',
            'shipping Charges', 
            'order Total',

        ])

        for order in o_items:

            writer.writerow([
                order.id,
                order.order_date,
                order.get_status_display(),
                order.user.first_name if order.user else None,
                order.email,
                len(order.order_items.all()),
                order.transaction_id,
                order.vendor_title,
                order.payment_method,
                order.delivery_option_title,
                order.shipping_charges,
                order.order_total,

            ])


    return response


def vendor_dashboard_order(request, vendor_slug=None, template_name='dashboard/vendor_dashboard_order.html'):

    assert vendor_slug

    get_object_or_404(Vendor, slug=vendor_slug)

    # validate vendor*****

    # permission check *********
    # if not (request.user.is_authenticated and request.user.is_staff == True):
    #     return render(request, '404.html')

    allow_admin_users_only(request)

    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(
        request, vendor_slug)

    today_c, today_v = get_order_summary_for_today(vendor_slug)
    yest_c, yest_v = get_order_summary_for_yesterday(vendor_slug)
    this_week_c, this_week_v = get_order_summary_for_this_week(vendor_slug)
    this_month_c, this_month_v = get_order_summary_for_this_month(vendor_slug)
    last_month_c, last_month_v = get_order_summary_for_last_month(vendor_slug)
    # fin_year_c, fin_year_v =get_order_summary_for_this_financial_year(vendor_slug)
    till_date_c, till_date_v = get_order_summary_till_date(vendor_slug)

    #  daywise - [{'ordered_on' :  , 'order_count' : , 'order_value': ,}]
    # monthwise - [ (st,end,c,v) , (),]

    # update user dashboard pref *********************************************

    daywise_from_date = None
    daywise_thru_date = None

    monthwise_from_date = None
    monthwise_thru_date = None

    user_pref = None
    user_pref_qs = None

    if request.user.is_superuser:
        user_pref_qs = VendorAdminDashboardPref.objects.filter(
            vendor_admin__vendor__slug=vendor_slug)
    else:
        user_pref_qs = VendorAdminDashboardPref.objects.filter(
            vendor_admin=vendor_admin)

    if user_pref_qs:
        user_pref = user_pref_qs.first()

        if daywise_from_date:
            daywise_from_date = user_pref.daywise_from_date + \
                relativedelta(hour=0, minute=0)

        if daywise_thru_date:
            daywise_thru_date = user_pref.daywise_thru_date + \
                relativedelta(hour=23, minute=59)

        if monthwise_from_date:
            monthwise_from_date = user_pref.monthwise_from_date + \
                relativedelta(hour=0, minute=0)

        if monthwise_thru_date:
            monthwise_thru_date = user_pref.monthwise_thru_date + \
                relativedelta(hour=23, minute=59)

    if not daywise_from_date:
        daywise_thru_date = timezone.now() + relativedelta(hour=0, minute=0)
        daywise_from_date = daywise_thru_date + \
            relativedelta(days=- 365, hour=23, minute=59)

    if not monthwise_from_date:

        monthwise_thru_date = timezone.now() + relativedelta(hour=0, minute=0)
        monthwise_from_date = monthwise_thru_date + \
            relativedelta(days=- 365, hour=23, minute=59)

    # if this is a POST request we need to process the form data
    if request.method == 'POST' and request.POST.get('filter_type') == "daywise":

        # create a form instance and populate it with data from the request:
        daywise_form = VendorAdminDaywiseFilterForm(
            request.POST, instance=user_pref)
        # check whether it's valid:
        if daywise_form.is_valid():
            # process the data in daywise_form.cleaned_data as required
            # ...
            f_date = daywise_form.cleaned_data.get('daywise_from_date')
            t_date = daywise_form.cleaned_data.get('daywise_thru_date')


            if not request.user.is_superuser:
                user_pref = daywise_form.save(commit=False)
                user_pref.vendor_admin = vendor_admin
                user_pref.save()

            daywise_from_date = f_date + relativedelta(hour=0, minute=0)
            daywise_thru_date = t_date + relativedelta(hour=23, minute=59)
            # daywise_summ, month_summ =get_all_order_summary_day_and_month_wise(user_pref.from_date, user_pref.thru_date)

            # redirect to a new URL:
            # return HttpResponseRedirect('/thanks/')
        else:
            # print daywise_form.errors
            pass
            # return render(request, template_name, locals() )

    # if a GET (or any other method) we'll create a blank daywise_form
    else:
        daywise_form = VendorAdminDaywiseFilterForm(initial={'daywise_from_date': daywise_from_date.date(
        ), 'daywise_thru_date': daywise_thru_date.date()}, instance=user_pref)

    if request.method == 'POST' and request.POST.get('filter_type') == "download":

        # create a form instance and populate it with data from the request:
        download_form = NewDownloadOrdersForm(request.POST)
        # check whether it's valid:
        if download_form.is_valid():
            # process the data in download_form.cleaned_data as required
            # ...
            f_date = download_form.cleaned_data.get('from_date')
            t_date = download_form.cleaned_data.get('thru_date')
            order_s = download_form.cleaned_data.get('order_status')
            order_detailed = download_form.cleaned_data.get('detailed_orders')

            d_from_date = f_date + relativedelta(hour=0, minute=0)
            d_thru_date = t_date + relativedelta(hour=23, minute=59)

            return download_orders(request, vendor_slug, d_from_date, d_thru_date,order_s,order_detailed)

            # redirect to a new URL:
            # return HttpResponseRedirect('/thanks/')
        else:
            # print daywise_form.errors
            pass
            # return render(request, template_name, locals() )

    # if a GET (or any other method) we'll create a blank daywise_form
    else:
        d_thru_date = timezone.now()
        d_from_date = timezone.now() + relativedelta(years=-1)
        download_form = NewDownloadOrdersForm(
            initial={'thru_date':  d_thru_date.date(), 'from_date':  d_from_date.date()})

    # monthwise filter *********************************

    if request.method == 'POST' and request.POST.get('filter_type') == "monthwise":

        # create a form instance and populate it with data from the request:
        monthwise_form = VendorAdminMonthwiseFilterForm(
            request.POST, instance=user_pref)
        # check whether it's valid:
        if monthwise_form.is_valid():
            # process the data in monthwise_form.cleaned_data as required
            # ...

            f_date = monthwise_form.cleaned_data.get('monthwise_from_date')
            t_date = monthwise_form.cleaned_data.get('monthwise_thru_date')
            if not request.user.is_superuser:
                user_pref = monthwise_form.save(commit=False)
                user_pref.vendor_admin = vendor_admin
                user_pref.save()

            monthwise_from_date = f_date + relativedelta(hour=0, minute=0)
            monthwise_thru_date = t_date + relativedelta(hour=23, minute=59)

        else:
            # print monthwise_form.errors
            pass
            # return render(request, template_name, locals() )

    # if a GET (or any other method) we'll create a blank monthwise_form
    else:
        monthwise_form = VendorAdminMonthwiseFilterForm(initial={'monthwise_from_date': monthwise_from_date.date(
        ), 'monthwise_thru_date': monthwise_thru_date.date()}, instance=user_pref)

    daywise_summ, month_summ = get_order_summary_day_and_month_wise(
        vendor_slug, daywise_from_date, daywise_thru_date, monthwise_from_date, monthwise_thru_date)

    # monthwise - [ (st,end,c,v) , (),]
    quarterwise_summ = get_order_summary_quarterwise(vendor_slug)
    # print(quarterwise_summ,'quarterwise_summ')

    # [{'status': , 'order_count' : ,}]
    status_summ = get_pending_orders(vendor_slug)

    # find out total pending order count
    pending_order_count = 0
    for summ in status_summ:
        pending_order_count += summ.get('order_count')

    # update status name
    for summ in status_summ:
        status = summ.get('status')
        if status == Order.SUBMITTED:
            summ['status_name'] = 'Submitted'
        if status == Order.PROCESSED:
            summ['status_name'] = 'Processed'
        if status == Order.SHIPPED:
            summ['status_name'] = 'Shipped'
        if status == Order.CANCELLED:
            summ['status_name'] = 'Cancelled'

    return render(request, template_name, locals())


def vendor_dashboard_customer(request, vendor_slug=None, template_name='dashboard/vendor_dashboard_customer2.html'):

    if not (request.user.is_authenticated and request.user.is_staff == True):
        return render(request, '404.html')

    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(
        request, vendor_slug)
    context = {'vendor_slug':vendor_slug,'vendor_title':vendor_title,}

    if request.method == 'POST':
        form = CustomerSearchForm(request.POST)

        if form.is_valid():
            customer_order_qs = None
            customer_id = form.cleaned_data['customer_id']
            customer_name = form.cleaned_data['customer_name']
            customer_email = form.cleaned_data['customer_email']
            search = False
           
            if customer_name and customer_email:
                customer_order_qs = Order.objects.filter(user__username=customer_name,email=customer_email, vendor__slug=vendor_slug)
            elif customer_name:
                customer_order_qs = Order.objects.filter(user__username=customer_name,vendor__slug=vendor_slug)
            elif customer_email:
                customer_order_qs = Order.objects.filter(email=customer_email, vendor__slug=vendor_slug)
               
            # if not customer_order_qs:
            #     messages.error(request,"No orders found")
            form = CustomerSearchForm(initial={'customer_email':customer_email})
            
            context.update({'order_list':customer_order_qs,'form':form})

            return render(request, template_name, context)

    else:
        form = CustomerSearchForm()
        
    context.update({'form':form})
    return render(request, template_name, context)




    '''
    code goes here, customer autocomplete and his order details
    # vendor_slug, vendor_title, _ = get_vendor_slug_and_title(
    #     request, vendor_slug)

    # customer_order_summ = Order.objects.filter(vendor__slug=vendor_slug, status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED]).values(
    #     'user__username').annotate(order_count=Count('id'), order_value=Sum('order_total'))

    # orders_by_city_summ = Order.objects.filter(vendor__slug=vendor_slug, status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED]).values(
    #     'shipping_city_name').annotate(order_count=Count('id'), order_value=Sum('order_total'))

    # customers_by_city = Order.objects.filter(vendor__slug=vendor_slug, status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED]).values(
    #     'user__username',  'shipping_city_name').annotate(order_count=Count('id'), order_value=Sum('order_total'))

    return render(request, template_name, locals())

    '''
    # return render(request, template_name, context)

def customer_autocomplete(request):
    if request.is_ajax():
        result_list = []
        q = request.GET.get('search')
        # print(request.GET.get('search'))
        queryset = UserProfile.objects.filter(user__username__icontains=q)
        customer_qs = list(queryset[:100])
        for customer in customer_qs:
            result_list.append({"label": customer.user.username, "id": customer.id})


        data = {
            'result_list': result_list,
        }
        return JsonResponse(data)


def customer_autocomplete_email(request):
    if request.is_ajax():
        result_list2 = []
        q2 = request.GET.get('search2')
        # print(request.GET.get('search'))
        queryset2 = UserProfile.objects.filter(user__email__icontains=q2)
        customer_qs2 = list(queryset2[:100])
        for customer2 in customer_qs2:
            result_list2.append({"label": customer2.user.email})


        data = {
            'result_list2' : result_list2,
        }
        return JsonResponse(data)



@attr.s
class VpBrand(object):
    brand = attr.ib()
    prod_count = attr.ib()
    product_list = attr.ib(default=attr.Factory(list))


def vendor_dashboard_catalog(request, vendor_slug=None, template_name='dashboard/vendor_dashboard_catalog.html'):

    if not (request.user.is_authenticated and request.user.is_staff == True):
        return render(request, '404.html')

    vendor_slug, vendor_title, _ = get_vendor_slug_and_title(
        request, vendor_slug)

    from_range = 0
    to_range = 0
    vp_brand_dict = collections.defaultdict(list)
    vendor_product_brand_qs = VendorProduct.objects.filter(vendor__slug=vendor_slug).select_related(
        'product').select_related('product__brand_info')

    for vp in vendor_product_brand_qs:
        if vp.product.brand_info:
            vp_brand_dict[vp.product.brand_info.title].append(vp.product.title)


    prod_brand_list = []
    for brand, products in vp_brand_dict.items():
        prod_count= len(products)
        vpbrand = VpBrand(
            brand = brand,
            prod_count = prod_count,
            product_list = products,
                        )
        prod_brand_list.append(vpbrand)

    context = {
    'vendor_slug':vendor_slug,
    'vendor_title':vendor_title,
    'prod_brand_list':prod_brand_list,
    }

    if request.method == 'POST':

        stock_range_form = StockRangeForm(request.POST)
        productstock_formset = ProductStockFormset(request.POST,prefix="p_stock")

        if 'search' in request.POST:
            if stock_range_form.is_valid():
                from_range = stock_range_form.cleaned_data['from_range']
                to_range = stock_range_form.cleaned_data['to_range']
                low_stock_products = make_init_data(vendor_slug, from_range, to_range)

                productstock_formset = ProductStockFormset(initial=low_stock_products, prefix="p_stock")
                context.update({'stock_range_form':stock_range_form,'productstock_formset':productstock_formset,})
            else:
                print(stock_range_form.errors)
        elif 'update' in request.POST:
            if productstock_formset.is_valid():
                productstock_form_cleaned_data_list = []
                for productstock_form in productstock_formset:
                    productstock_form_cleaned_data_dict = productstock_form.cleaned_data
                    productstock_form_cleaned_data_list.append(productstock_form_cleaned_data_dict)
                update_stock_records(productstock_form_cleaned_data_list)
                if stock_range_form.is_valid():
                    from_range = stock_range_form.cleaned_data['from_range']
                    to_range = stock_range_form.cleaned_data['to_range']

                low_stock_products = make_init_data(vendor_slug, from_range, to_range)
                productstock_formset = ProductStockFormset(initial=low_stock_products, prefix="p_stock")

                context.update({'stock_range_form':stock_range_form,'productstock_formset':productstock_formset,})
            else:
                print(productstock_formset.errors)
        else:
            if stock_range_form.is_valid():
                    from_range = stock_range_form.cleaned_data['from_range']
                    to_range = stock_range_form.cleaned_data['to_range']

            low_stock_products = make_init_data(vendor_slug, from_range, to_range)
            productstock_formset = ProductStockFormset(initial=low_stock_products, prefix="p_stock")

            context.update({'stock_range_form':stock_range_form,'productstock_formset':productstock_formset,})

    else:
        low_stock_products = make_init_data(vendor_slug, from_range, to_range)

        stock_range_form = StockRangeForm(initial={'from_range':from_range, 'to_range':to_range})

        productstock_formset = ProductStockFormset(initial=low_stock_products, prefix="p_stock")
        context.update({'stock_range_form':stock_range_form,'productstock_formset':productstock_formset,})

    return render(request, template_name, context)



def make_init_data(vendor_slug, from_range,to_range):
    low_stock_products_qs = ProductStockSummary.objects\
        .select_related('vendor_product')\
        .select_related('vendor_product__product')\
        .select_related('vendor_product__vendor')\
        .filter(vendor_product__vendor__slug=vendor_slug, quantity__range=[from_range,to_range])

    low_stock_products  = []
    for low_stock_product in low_stock_products_qs[:50]:
        init_dict={
        'vendor_product_id' : low_stock_product.vendor_product.id,
        'product_name':low_stock_product.vendor_product.product.title,
        'old_stock':low_stock_product.quantity,
        'new_stock':0,
        }
        low_stock_products.append(init_dict)
    return low_stock_products


@attr.s
class NewStockRecord(object):
    vp_id = attr.ib()
    new_stock = attr.ib()


def update_stock_records(productstock_form_cleaned_data_list):
    newstockrecord_list = []
    for productstock_form_cleaned_data in productstock_form_cleaned_data_list:
        new_stock = productstock_form_cleaned_data.get('new_stock')
        vp_id = productstock_form_cleaned_data.get('vendor_product_id')

        if new_stock and int(new_stock) > 0:
            newstockrecord = NewStockRecord(
                vp_id = int(vp_id),
                new_stock = int(new_stock)
                )
            newstockrecord_list.append(newstockrecord)
    with transaction.atomic():
        for newstockrecord in newstockrecord_list:
            try:
                pss = ProductStockSummary.objects.get(vendor_product__id=newstockrecord.vp_id)
                pss.quantity = newstockrecord.new_stock
                pss.save()
            except ProductStockSummary.DoesNotExist as e:
                raise e

def vendor_dashboard_queries(request, vendor_slug=None, template_name='dashboard/vendor_dashboard_queries.html'):

    if not (request.user.is_authenticated and request.user.is_staff == True):
        return render(request, '404.html')

    vendor_slug, vendor_title, _ = get_vendor_slug_and_title(
        request, vendor_slug)

    query_summ = Query.objects.filter(order__vendor__slug=vendor_slug).values(
        'status').annotate(status_count=Count('id'))

    for summ in query_summ:

        if summ.get('status', None) == Query.OPEN:
            summ['status_name'] = 'OPEN'
        if summ.get('status', None) == Query.CLOSED:
            summ['status_name'] = 'CLOSED'
        if summ.get('status', None) == Query.CANCELLED:
            summ['status_name'] = 'CANCELLED'

    all_queries = Query.objects.filter(order__vendor__slug=vendor_slug ).select_related('customer')\
        .values(
        'id',
        'customer__username',
        'order_id',
        'subject',
        'created',
        'modified',
        'status',
    )

    queries_dict = collections.defaultdict(list)
    for q in all_queries:
        queries_dict[str(q.get('status'))].append(q)

    open_queries = queries_dict.get(str(Query.OPEN), [])
    closed_queries = queries_dict.get(str(Query.CLOSED), [])
    cancelled_queries = queries_dict.get(str(Query.CANCELLED), [])

    return render(request, template_name, locals())


def vendor_dashboard_returns(request, vendor_slug=None, template_name='dashboard/vendor_dashboard_returns.html'):

    if not (request.user.is_authenticated and request.user.is_staff == True):
        return render(request, '404.html')

    vendor_slug, vendor_title, _ = get_vendor_slug_and_title(
        request, vendor_slug)

    return_summary = OrderReturn.objects.filter(vendor__slug=vendor_slug).values(
        'status').annotate(order_count=Count('id'))

    for summ in return_summary:
        if summ.get('status') == OrderReturn.SUBMITTED:
            summ['status_name'] = 'SUBMITTED'

        if summ.get('status') == OrderReturn.APPROVED:
            summ['status_name'] = 'APPROVED'

        if summ.get('status') == OrderReturn.DECLINED:
            summ['status_name'] = 'DECLINED'
        if summ.get('status') == OrderReturn.REQUEST_FOR_ITEM:
                summ['status_name'] = 'Requested For Item'
        if summ.get('status') == OrderReturn.ITEM_COLLECTED:
                summ['status_name'] = 'Item Collected'
        if summ.get('status') == OrderReturn.PROCESSED:
                summ['status_name'] = 'Processed'

    returns = OrderReturn.objects.filter(vendor__slug=vendor_slug).select_related('user').values(
        'id', 'customer__username', 'order_id', 'status', 'comments', 'created', 'modified',)

    return render(request, template_name, locals())

# *****************************************
# I. Order Details:

# Please change the sequence of tabs similar to below + some changes in
# Airway bill no.

# 1. Order Details.
# 2. Pickup Request.
# 3. Airway Bill No.
#     - Shipping document including Upload & AWB  -- restrict edit to super admin
#     - Download Option for Vendor
# 4. Upload Shipment Dispatch Document
# 5. Update Order Status.
# 6. Upload Invoice Document
#     - Upload Vendor Invoice
# 7. Download Invoice
# 8. Queries - Support

# II. Vendor Dashboard

# 1. Option to Select Date Range -- last n days or date range
# 2. Catalog (What come under Catalog)

# {% comment %}

# Superadmin:
#  - category presence of vendors  -- in a matrix form
# -  low stock report  -- not req

# - Total cumulative sales by day/month/data range  -- by location
# - Total orders pending/shipped/completed   --by location

# - Total open queries   -- by location

# - Total return requests  -- by location

# - Download vendor summary - products, orders, etc,
# - Changes/new product additions from vendors
# - Any change from vendors must be visible for superadmin as alerts
# - whether vendor present online/offline
# - citywise vendor list

# - Customer list : option to filter by vendor/date
# **************************************************
# {% endcomment %}


def superadmin_dashboard_vendors(request, template_name='dashboard/superadmin_dashboard_vendors.html'):

    # Superadmin: *************************************
    # - Customer list : option to filter by vendor/date
    # -  low stock report  -- not req

    # - Total cumulative sales by day/month/data range  -- by location
    # - Total orders pending/shipped/completed   --by location

    # - Total open queries   -- by location

    # - Total return requests  -- by location

    #  - category presence of vendors  -- in a matrix form
    # - Download vendor summary - products, orders, etc,

    # - Changes/new product additions from vendors
    # - Any change from vendors must be visible for superadmin as alerts
    # - whether vendor present online/offline
    # - citywise vendor list
    # **************************************************

    # permission check *********
    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    vendors = Vendor.objects.filter(
        status='approved').values('slug', 'id', 'title')
    vendors_by_location = Vendor.objects.filter(status='approved').values('slug', 'id', 'title', 'locations__name', 'addressline1', 'addressline2', 'state', 'city', 'zipcode',
                                                                          'phone_number', 'fax', 'email', 'contact_person', 'contact_person_email', 'contact_person_phone', 'exact_business_name', ).order_by('locations__name', 'title')

    vendors_by_location_dict = collections.defaultdict(list)

    for v in vendors_by_location:
        vendors_by_location_dict[v.get('locations__name')].append(v)

    vendors_by_location_list = vendors_by_location_dict.items()

    return render(request, template_name, locals())


class OrderStatusSummary(object):
    """docstring for OrderStatusSummary"""

    def __init__(self, shipping_city_name):
        super(OrderStatusSummary, self).__init__()
        self.shipping_city_name = shipping_city_name

        self.submitted_orders = 0
        self.processed_orders = 0
        self.shipped_orders = 0

        self.total_pending_orders = 0


def get_all_pending_orders():
    status_summ = Order.objects.filter(status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED] )\
        .values('status', 'shipping_city_name').annotate(order_count=Count('id'))

    # find out total pending order count
    pending_order_count = 0
    for summ in status_summ:
        pending_order_count += summ.get('order_count')

    # update status name
    for summ in status_summ:
        status = summ.get('status')

        if status == Order.SUBMITTED:
            summ['status_name'] = 'Submitted'
        if status == Order.PROCESSED:
            summ['status_name'] = 'Processed'
        if status == Order.SHIPPED:
            summ['status_name'] = 'Shipped'

    status_summ_dict = collections.OrderedDict()

    for s in status_summ:
        k = s.get('shipping_city_name')
        status = s.get('status')
        order_count = s.get('order_count')

        if k in status_summ_dict:

            obj = status_summ_dict.get(k, None)
            obj.total_pending_orders += order_count
            if status == Order.SUBMITTED:
                obj.submitted_orders = order_count
            if status == Order.PROCESSED:
                obj.processed_orders = order_count
            if status == Order.SHIPPED:
                obj.shipped_orders = order_count

        else:
            obj = OrderStatusSummary(k)
            obj.total_pending_orders += order_count

            if status == Order.SUBMITTED:
                obj.submitted_orders = order_count
            if status == Order.PROCESSED:
                obj.processed_orders = order_count
            if status == Order.SHIPPED:
                obj.shipped_orders = order_count

            status_summ_dict[k] = obj

    status_summ_list = status_summ_dict.items()

    return pending_order_count, status_summ_list, status_summ_dict.keys()


def get_all_order_summary_day_and_month_wise(from_date, thru_date, monthwise_from_date, monthwise_thru_date):

    assert from_date
    assert thru_date
    assert from_date < thru_date

    assert monthwise_from_date
    assert monthwise_thru_date
    assert monthwise_from_date < monthwise_thru_date

    monthly_summ = []

    daywise_summ_list = Order.objects.extra({'ordered_on': "date(order_date)"}).filter(vendor__status='approved', status__in=[
        Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED], order_date__gte=from_date, order_date__lte=thru_date).values('ordered_on').annotate(order_count=Count('id'), order_value=Sum('order_total'))

    daywise_summ_list_for_month = Order.objects.extra({'ordered_on': "date(order_date)"}).filter(vendor__status='approved', status__in=[
        Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED], order_date__gte=monthwise_from_date, order_date__lte=monthwise_thru_date).values('ordered_on').annotate(order_count=Count('id'), order_value=Sum('order_total'))

    # print daywise_summ_list_for_month

    # daywise_summ_list=Order.objects.extra({'ordered_on' : "date(order_date)"}).filter(vendor__status='approved', status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED], order_date__date__range=(from_date, thru_date)).values('ordered_on').annotate(order_count=Count('id'), order_value=Sum('order_total'))

    # daywise_summ_list_for_month=Order.objects.extra({'ordered_on' : "date(order_date)"}).filter(vendor__status='approved', status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED], order_date__date__range=(monthwise_from_date,monthwise_thru_date)).values('ordered_on').annotate(order_count=Count('id'), order_value=Sum('order_total'))

    if daywise_summ_list_for_month:
        # min and max order dates *******
        order_date_dict = Order.objects.filter(vendor__status='approved', status__in=[
                                               Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED],  order_date__gte=monthwise_from_date, order_date__lte=monthwise_thru_date).aggregate(Min('order_date'), Max('order_date'))
        # order_date_dict=Order.objects.filter(vendor__status='approved', status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED], order_date__date__range = (monthwise_from_date, monthwise_thru_date)).aggregate(Min('order_date'), Max('order_date'))
        min_date = order_date_dict.get('order_date__min')
        max_date = order_date_dict.get('order_date__max')

        if not min_date:
            min_date = timezone.now() + relativedelta(hour=0, minute=0)
        if not max_date:
            max_date = timezone.now() + relativedelta(hour=23, minute=59)

        # print daywise_summ_list_for_month
        # print order_date_dict

        # arrive at monthly summ from daywise summ...
        monthly_summ_dict = collections.defaultdict(
            lambda: Vector((0, decimal.Decimal(0.0))))
        for day in daywise_summ_list_for_month:

            ordered_on = day.get('ordered_on')
            ordered_on = datetime.strptime(
                str(ordered_on), "%Y-%m-%d")
            # ordered_on= parse( day.get('ordered_on') )
            order_count = day.get('order_count')
            order_value = decimal.Decimal(day.get('order_value'))
            # print ordered_on

            key = str(ordered_on + relativedelta(day=1))

            monthly_summ_dict[key] += (order_count,  order_value)

        # ordered in proper way *********
        start_date = min_date.date() + relativedelta(day=1)
        end_date = max_date.date()
        monthly_start_date_list = list(
            rrule(MONTHLY, dtstart=start_date, until=end_date, bymonthday=1))
        monthly_summ = []
        for st in monthly_start_date_list:
            end = st + relativedelta(day=31)
            c, v = monthly_summ_dict.get(
                str(st.date()), (0, decimal.Decimal(0)))
            monthly_summ.append((st, end, c, v))

    return daywise_summ_list, monthly_summ

def superadmin_dashboard_order(request, template_name='dashboard/superadmin_dashboard_order.html'):
    # permission check *********
    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    pending_order_count, status_summ_list, keys = get_all_pending_orders()
    ecomm_country = settings.ECOMM_COUNTRY

    # update user dashboard pref *********************************************
    vendors_list = Vendor.objects.filter(
        status='approved').values('slug', 'id', 'title')
    states_list = StateProvince.objects.all()
    daywise_from_date = None
    daywise_thru_date = None

    monthwise_from_date = None
    monthwise_thru_date = None

    user_pref = None
    user_pref_qs = SuperAdminDashboardPref.objects.all()
    if user_pref_qs:
        user_pref = user_pref_qs.first()

        if daywise_from_date:

            daywise_from_date = user_pref.daywise_from_date + \
                relativedelta(hour=0, minute=0)

        if daywise_thru_date:
            daywise_thru_date = user_pref.daywise_thru_date + \
                relativedelta(hour=23, minute=59)

        if monthwise_from_date:

            monthwise_from_date = user_pref.monthwise_from_date + \
                relativedelta(hour=0, minute=0)

        if monthwise_thru_date:
            monthwise_thru_date = user_pref.monthwise_thru_date + \
                relativedelta(hour=23, minute=59)

    if not daywise_from_date:
        daywise_thru_date = timezone.now() + relativedelta(hour=23, minute=59)
        daywise_from_date = daywise_thru_date + \
            relativedelta(days=- 365, hour=0, minute=0)

    if not monthwise_from_date:

        monthwise_thru_date = timezone.now() + relativedelta(hour=23, minute=59)
        monthwise_from_date = monthwise_thru_date + \
            relativedelta(days=- 365, hour=0, minute=0)

    if request.method == 'POST' and request.POST.get('filter_type') == "datewise":

        # create a form instance and populate it with data from the request:
        # daywise_form = SuperAdminDaywiseFilterForm(
        #     request.POST, instance=user_pref)
        order_value_form = OrderValueForm(request.POST)
        # check whether it's valid:
        if order_value_form.is_valid():
            # process the data in download_form.cleaned_data as required
            f_date = order_value_form.cleaned_data.get('from_datewise')
            t_date = order_value_form.cleaned_data.get('thru_datewise')
            order_status = order_value_form.cleaned_data.get('order_status')
            d_from_date = f_date + relativedelta(hour=0, minute=0)
            d_thru_date = t_date + relativedelta(hour=23, minute=59)
            if order_status == 'all':
                order_qs = Order.objects.filter(order_date__gte=d_from_date, order_date__lte=d_thru_date)
            else:
                order_qs = Order.objects.filter(order_date__gte=d_from_date, order_date__lte=d_thru_date,status=order_status)
            total_value = decimal.Decimal(0)
            total_orders = 0
            cod_total_value = decimal.Decimal(0)
            net_banking_total_value = decimal.Decimal(0)
            total_coupon_value = decimal.Decimal(0)
            credit_or_debit_card_total_value = decimal.Decimal(0)
            paypal_checkout = decimal.Decimal(0)
            redeemed_reward_points_total_value = decimal.Decimal(0)
            for ordr in order_qs:
                total_value+=ordr.order_total
                total_orders += 1
                if ordr.coupon:
                    total_coupon_value+=ordr.coupon_discount_amount
                if ordr.payment_method == 'cod':
                    cod_total_value+=ordr.order_total
                if ordr.payment_method == 'net_banking':
                    net_banking_total_value+=ordr.order_total
                if ordr.payment_method == 'credit_or_debit_card':
                    credit_or_debit_card_total_value+=ordr.order_total
                if ordr.payment_method == 'paypal_checkout':
                    paypal_checkout+=ordr.order_total
                if ordr.redeemed_reward_points:
                    redeemed_reward_points_total_value+=ordr.redeemed_reward_points
        else:
            # print daywise_form.errors
            pass
            # return render(request, template_name, locals() )

    # if a GET (or any other method) we'll create a blank daywise_form
    else:
        # daywise_form = SuperAdminDaywiseFilterForm(initial={'daywise_from_date': daywise_from_date.date(
        # ), 'daywise_thru_date': daywise_thru_date.date()}, instance=user_pref)
        order_value_form = OrderValueForm()

    # download by from date to thru date
    if request.method == 'POST' and request.POST.get('filter_type') == "orders_download":

        # create a form instance and populate it with data from the request:
        download_form = NewDownloadOrdersForm(request.POST)
        # order_value_form = OrderValueForm(request.POST)
        # check whether it's valid:
        if download_form.is_valid():
            # process the data in download_form.cleaned_data as required
            list_of_states = request.POST.getlist('states')
            vendors_list = request.POST.getlist('vendors')
            f_date = download_form.cleaned_data.get('from_date')
            t_date = download_form.cleaned_data.get('thru_date')
            order_s = download_form.cleaned_data.get('order_status')
            order_detailed_admin = download_form.cleaned_data.get('detailed_orders')


            # d_from_date = f_date + relativedelta(hour=0, minute=0)
            # d_thru_date = t_date + relativedelta(hour=23, minute=59)

            return download_all_vendor_orders(request, f_date, t_date, vendors_list, list_of_states,order_s, order_detailed_admin)
        else:
            # print daywise_form.errors
            pass
            # return render(request, template_name, locals() )
    # if a GET (or any other method) we'll create a blank daywise_form
    else:
        d_thru_date = timezone.now()
        d_from_date = timezone.now() + relativedelta(years=-1)
        download_form = NewDownloadOrdersForm()
        # order_value_form = OrderValueForm()


    # if this is a POST request we need to process the form data


    # monthwise filter *********************************

    # if request.method == 'POST' and request.POST.get('filter_type') == "monthwise":

    #     # create a form instance and populate it with data from the request:
    #     monthwise_form = SuperAdminMonthwiseFilterForm(
    #         request.POST, instance=user_pref)
    #     # check whether it's valid:
    #     if monthwise_form.is_valid():
    #         # process the data in monthwise_form.cleaned_data as required
    #         # ...
    #         user_pref = monthwise_form.save()

    #         monthwise_from_date = user_pref.monthwise_from_date + \
    #             relativedelta(hour=0, minute=0)
    #         monthwise_thru_date = user_pref.monthwise_thru_date + \
    #             relativedelta(hour=23, minute=59)

    #     else:
    #         # print monthwise_form.errors
    #         pass
    #         # return render(request, template_name, locals() )

    # # if a GET (or any other method) we'll create a blank monthwise_form
    # else:
    #     monthwise_form = SuperAdminMonthwiseFilterForm(initial={'monthwise_from_date': monthwise_from_date.date(
    #     ), 'monthwise_thru_date': monthwise_thru_date.date()}, instance=user_pref)

    # ************************************************************
    # daywise_summ, month_summ = get_all_order_summary_day_and_month_wise(
    #     daywise_from_date, daywise_thru_date, monthwise_from_date, monthwise_thru_date)

    return render(request, template_name, locals())


def get_all_customers_by_vendor():

    customer_order_summ = Order.objects.filter(status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED]).values(
        'vendor__title', 'user__username').annotate(first_order_date=Min('order_date'), order_count=Count('id'), order_value=Sum('order_total')).order_by('vendor__title')

    order_summ_dict = collections.defaultdict(list)
    for summ in customer_order_summ:
        order_summ_dict[summ.get('vendor__title')].append(summ)

    order_summ_by_vendors = order_summ_dict.items()

    return order_summ_by_vendors


def superadmin_dashboard_customer(request, template_name='dashboard/superadmin_dashboard_customer.html'):
    # permission check *********
    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    # - Customer list : option to filter by vendor/date
    order_summ_by_vendors = get_all_customers_by_vendor()

    return render(request, template_name, locals())


def get_all_queries_by_location():
    query_summ = Query.objects.all().values('status' , 'order__shipping_city_name').annotate(status_count=Count('id'))\
        .order_by('order__shipping_city_name', 'status')

    for summ in query_summ:
        if summ.get('status', None) == Query.OPEN:
            summ['status_name'] = 'OPEN'
        if summ.get('status', None) == Query.CLOSED:
            summ['status_name'] = 'CLOSED'
        if summ.get('status', None) == Query.CANCELLED:
            summ['status_name'] = 'CANCELLED'

    query_summ_dict = collections.defaultdict(list)

    for q in query_summ:
        query_summ_dict[q.get('order__shipping_city_name')].append(q)

    query_summ_list = query_summ_dict.items()

    return query_summ_list


def get_all_open_queries():
    open_queries = Query.objects.filter( status=Query.OPEN).select_related('customer')\
        .values(
        'customer__username',
        'order__shipping_city_name',
        'order__vendor__title',
        'order_id',
        'subject',
        'created',
        'modified',
    ).order_by('order__shipping_city_name', 'order__vendor__title')

    open_queries_dict = collections.defaultdict(list)
    for q in open_queries:
        open_queries_dict[q.get('order__shipping_city_name')].append(q)

    open_queries_list = open_queries_dict.items()

    return open_queries_list


def superadmin_dashboard_queries(request, template_name='dashboard/superadmin_dashboard_queries.html'):
    # permission check *********
    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    # - Total open queries   -- by location
    query_summ_list = get_all_queries_by_location()
    open_queries_list = get_all_open_queries()

    return render(request, template_name, locals())


def get_all_returns_summary():
    return_summary = OrderReturn.objects.filter(vendor__status='approved').values(
        'status', 'order__shipping_city_name').annotate(order_count=Count('id')).order_by('order__shipping_city_name')

    for summ in return_summary:
        if summ.get('status') == OrderReturn.SUBMITTED:
            summ['status_name'] = 'SUBMITTED'

        if summ.get('status') == OrderReturn.APPROVED:
            summ['status_name'] = 'APPROVED'

        if summ.get('status') == OrderReturn.DECLINED:
            summ['status_name'] = 'DECLINED'

        if summ.get('status') == OrderReturn.REQUEST_FOR_ITEM:
            summ['status_name'] = 'Requested For Item'
        if summ.get('status') == OrderReturn.ITEM_COLLECTED:
            summ['status_name'] = 'Item Collected'
        if summ.get('status') == OrderReturn.PROCESSED:
            summ['status_name'] = 'Processed'

    return_summ_dict = collections.defaultdict(list)

    for q in return_summary:
        return_summ_dict[q.get('order__shipping_city_name')].append(q)

    return_summ_list = return_summ_dict.items()

    return return_summ_list


def get_all_returns():
    returns = OrderReturn.objects.filter(vendor__status='approved').select_related('user').values('id','customer__username', 'order_id', 'status', 'comments',
                                                                                                  'created', 'modified', 'order__shipping_city_name', 'order__vendor__title').order_by('order__shipping_city_name', 'order__vendor__title')

    for r in returns:
        if r.get('status') == OrderReturn.SUBMITTED:
            r['status_name'] = 'SUBMITTED'

        if r.get('status') == OrderReturn.APPROVED:
            r['status_name'] = 'APPROVED'

        if r.get('status') == OrderReturn.DECLINED:
            r['status_name'] = 'DECLINED'

        if r.get('status') == OrderReturn.REQUEST_FOR_ITEM:
            r['status_name'] = 'Requested For Item'
            
        if r.get('status') == OrderReturn.ITEM_COLLECTED:
            r['status_name'] = 'Item Collected'
            
        if r.get('status') == OrderReturn.PROCESSED:
            r['status_name'] = 'Processed'

    returns_dict = collections.defaultdict(list)
    for q in returns:
        returns_dict[q.get('order__shipping_city_name')].append(q)

    returns_list = returns_dict.items()

    return returns_list


def superadmin_dashboard_returns(request, template_name='dashboard/superadmin_dashboard_returns.html'):

    # permission check *********
    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    # - Total return requests  -- by location

    return_summ_list = get_all_returns_summary()
    returns_list = get_all_returns()

    return render(request, template_name, locals())


def get_vendor_category_matrix():
    vendors = Vendor.objects.filter(
        status='approved').values('slug', 'id', 'title')

    vendor_category_summ = VendorProduct.objects.filter(vendor__status='approved').values(
        'vendor__id', 'vendor__title', 'product__categories__name', 'product__categories__slug').order_by('vendor__title')

    vendor_category_summ_dict = dict(
        [("%s-%s" % (s.get('vendor__id'), s.get('product__categories__slug')), s) for s in vendor_category_summ])

    category_summ = VendorProduct.objects.filter(vendor__status='approved').values(
        'product__categories__name', 'product__categories__slug').annotate(Count('id')).order_by('product__categories__slug')

    vendor_category_matrix = []

    for c in category_summ:
        vendor_tuple = []
        for v in vendors:
            k = "%s-%s" % (v.get('id'), c.get('product__categories__slug'))
            summ = vendor_category_summ_dict.get(k, None)
            if summ:
                vendor_tuple.append(True)
            else:
                vendor_tuple.append(False)
        vendor_category_matrix.append(
            (c.get('product__categories__name'), vendor_tuple))

    return vendors, category_summ, vendor_category_matrix


def superadmin_dashboard_catalog(request, template_name='dashboard/superadmin_dashboard_catalog.html'):

    # permission check *********
    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    #  - category presence of vendors  -- in a matrix form
    # - Download vendor summary - products, orders, etc,
    vendors, category_summ, vendor_category_matrix = get_vendor_category_matrix()

    return render(request, template_name, locals())

# I. Order Details:   -- pending

# Please change the sequence of tabs similar to below + some changes in
# Airway bill no.

# 1. Order Details.
# 2. Pickup Request.
# 3. Airway Bill No.
#     - Shipping document including Upload & AWB
#     - Download Option for Vendor
# 4. Upload Shipment Dispatch Document
# 5. Update Order Status.
# 6. Upload Invoice Document
#     - Upload Vendor Invoice
# 7. Download Invoice
# 8. Queries - Support


def vendor_dashboard_redirect(request):
    if not (request.user.is_authenticated and request.user.is_superuser == False and request.user.is_staff == True):
        return render(request, '404.html')

    try:

        vendor_admin = VendorAdminUser.objects.select_related(
            'vendor').get(user=request.user,  vendor__status='approved')
        vendor_slug = vendor_admin.vendor.slug
        user_profile = None
        try:
            user_profile =  UserProfile.objects.get(user=request.user, is_store_emp=True)
        except UserProfile.DoesNotExist:
            # raise e
            pass
        if user_profile:
            return HttpResponseRedirect(reverse('store_purchased_orders', args=[vendor_slug, ]))
        else:
            return HttpResponseRedirect(reverse('vendor_dashboard_order', args=[vendor_slug, ]))
        # return redirect('vendor_dashboard_order', vendor_slug=vendor_slug)

    except VendorAdminUser.DoesNotExist:
        raise Http404("")

def add_query(request, vendor_slug, query_id, template_name='dashboard/query_form.html'):

    # check for permission
    allow_admin_users_only(request)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(
        request, vendor_slug)

    query = Query.objects.get(pk=query_id, order__vendor__slug=vendor_slug)

    conversations = Conversation.objects.filter(
        query=query).order_by('created')

    OPEN_STATUS = Query.OPEN

    # if this is a POST request we need to process the form data
    if request.method == 'POST':

        if request.POST.get('action_type') == 'change-query-status':

            q_form = QueryForm(request.POST, instance=query)
            if q_form.is_valid():
                query = q_form.save()

                q_form = QueryForm(instance=query)
                form = ConversationForm()
                conversations = Conversation.objects.filter(
                    query=query).order_by('created')

                messages.add_message(
                    request, messages.SUCCESS, 'Query status has been changed successfully.')
        else:

            # create a form instance and populate it with data from the
            # request:
            form = ConversationForm(request.POST)
            # check whether it's valid:
            if form.is_valid():
                # process the data in form.cleaned_data as required
                # ...
                # redirect to a new URL:
                # return HttpResponseRedirect('/thanks/')
                conv = form.save(commit=False)
                conv.query = query
                conv.vendoradmin = request.user
                conv.save()

                messages.add_message(
                    request, messages.SUCCESS, 'Message has been added successfully.')

                q_form = QueryForm(instance=query)
                form = ConversationForm()
                conversations = Conversation.objects.filter(
                    query=query).order_by('created')

    # if a GET (or any other method) we'll create a blank form
    else:
        q_form = QueryForm(instance=query)
        form = ConversationForm()

    return render(request, template_name, locals())



def send_item_order_return_notification(request,order,order_item,order_return_items,comments,status,refund_amt_total):
    email_list = []
    today = timezone.now().date()
    order_id = order.id
    data = []
    data.append({'order': order, 'order_items': order_return_items})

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
    if order.user and order.user.first_name:
        user_name += order.user.first_name
    if user_name and order.user.first_name:
        user_name += " " + order.user.last_name

    user_email = order.email
    try:
        logger.error("order return notification to customer")
        send_mail_util('mailers_inline_css/customer-order-return-confirmation.html',
                       "Order Return Notification for order# %s" % (order.id),
                       [user_email],
                       request, {'order_id': order_id,'data': data,'today':today,'refund_amt_total':refund_amt_total,'items':order_return_items,'status':status,'comments':comments, 'username': user_name, 'SITE_URL': SITE_URL}, email_list)
    except Exception as e:
        # log errrors to log file
        logger.exception("error while sending order return notification email to customer.")
        # raise e

    try:
        logger.error("order notification to admin")
        send_mail_util('mailers_inline_css/order-return-notification.html', "Order Return Notification", email_list,
                       request, {'order_id': order_id, 'username': user_name,'items':order_return_items,'status':status,'refund_amt_total':refund_amt_total, 'comments' : comments, 'SITE_URL': SITE_URL})
    except Exception as e:
        # log errors to log file
        logger.exception("error while sending order notification email to admins.")


def update_order_return_items(request,order_ret,order_return_item_formset,order,order_items,form_status):
    return_item = None
    for item_dict in order_return_item_formset:
        form_item_returned = item_dict.get("item_returned")
        form_request_item_return = item_dict.get("request_item_return")
        # print(item_dict.get('vendor_product', None),'ll')
        # print(item_dict.get('order_item_id', None),'ll')
        orderitem=None
        for oi in order_items:
            if oi.id == item_dict.get('order_item_id', None):
                orderitem = oi
        assert orderitem
        if form_status == OrderReturn.ITEM_COLLECTED:
            return_item = OrderReturnItem.objects.filter(order_return=order_ret,order_line=orderitem,).update(item_returned=form_item_returned)
        else:
            return_item = OrderReturnItem.objects.filter(order_return=order_ret,order_line=orderitem,).update(request_item_return=form_request_item_return)
    # messages.add_message(request, messages.SUCCESS,'Status Updated Successfully.')
    return return_item




def edit_order_return(request, vendor_slug, return_id, template_name='dashboard/return_form.html'):

    allow_admin_users_only(request)
    SUBMITTED_STATUS =OrderReturn.SUBMITTED
    APPROVED=OrderReturn.APPROVED
    DECLINED=OrderReturn.DECLINED
    REQUEST_FOR_ITEM=OrderReturn.REQUEST_FOR_ITEM
    ITEM_COLLECTED=OrderReturn.ITEM_COLLECTED
    PROCESSED=OrderReturn.PROCESSED

    order_return = OrderReturn.objects.select_related(
        'customer').get(pk=return_id, vendor__slug=vendor_slug)

    order_return_items = OrderReturnItem.objects.filter(order_return=order_return).select_related(
        'vendor_product').select_related('vendor_product__product')

    order = Order.objects.get(pk=order_return.order_id)
    order_items = OrderItem.objects.filter(order=order).select_related(
        'vendor_product').select_related('vendor_product__product')
    initial_return_items = []
    for oi in order_return_items:
        initial_return_items.append(
            {'vendor_product': oi.vendor_product,
             'quantity': oi.quantity,
             'vendor_product_name': oi.vendor_product.product.title,
             'order_item_id': oi.order_line.id,
             'refund_amt': oi.refund_amt,
             'item_returned': oi.item_returned,
             'request_item_return': oi.request_item_return,
             })

    item_sum=0
    for item in order_items:
        item_sum+=item.discounted_price
    refund = Refund.objects.filter(order_return__order__vendor__slug=vendor_slug,order_return__id=order_return.id)

    # if this is a POST request we need to process the form data
    if request.method == 'POST':
        # create a form instance and populate it with data from the request:
        form = OrderReturnUpdateForm(request.POST, instance=order_return)
        order_return_item_formset = OrderReturnItemUpdateFormSet(request.POST,request.FILES)
        order_return_item_formset.extra = len(initial_return_items)

        # check whether it's valid:
        if form.is_valid() and order_return_item_formset.is_valid():
            order_ret = form.save()
            form_status = form.cleaned_data.get("status")
            
            form_return_comments= form.cleaned_data.get("return_comments")

            if form_status == REQUEST_FOR_ITEM:
                return_item = update_order_return_items(request,order_ret,order_return_item_formset.cleaned_data,order,order_items,form_status)
                # send_item_order_return_notification(request,order,order_items,order_return_items,form_return_comments,form_status,order_ret.refund_amt_total)
                
            if form_status == ITEM_COLLECTED:
                return_item = update_order_return_items(request,order_ret,order_return_item_formset.cleaned_data,order,order_items,form_status)
                # send_item_order_return_notification(request,order,order_items,order_return_items,form_return_comments,form_status,order_ret.refund_amt_total)
                
            elif form_status == PROCESSED:
                if settings.ECOMM_COUNTRY == "UK" :
                    # if r.return_opt == 'return':
                    order_id = order.id
                    refund_amt_total = order_ret.refund_amt_total
                    # print(refund_amt_total,'refund_amt_total')
                    refund = paypal_refund_amount(request,order_id,refund_amt_total)
                    if refund and refund.status_code == 201:
                        print('amount:',refund_amt_total,' Order Item Retutn Amount Refunded Successfully')
                        refund = refund.json()
                        status = refund.get('status','')
                        refund_id = refund.get('id','')
                        link = refund.get('links',[])
                        today = timezone.now()
                        refund_ins = Refund.objects.create(order_return=order_ret,payment_txnid=refund_id,refund_amt=refund_amt_total,refund_response=refund,refund_date=today)
                        order_ret.refund = refund_ins
                        order_ret.save()
                        for r in order_return_items:
                            r.is_refunded = True
                            r.save()
                        messages.add_message(request, messages.SUCCESS,'Amount Refunded Successfully.')
                        # send_item_order_return_notification(request,order,order_items,order_return_items,form_return_comments,form_status,order_ret.refund_amt_total)
                      
                    else:
                        messages.add_message(request, messages.ERROR,'Unable to refund at this time.Try again after some time.')
                
                    # else:
                    #     pass
                else:
                    pass

            # elif form_status == DECLINED:
            #     pass
                # messages.add_message(request, messages.SUCCESS,'Status Updated Successfully.')
                # send_item_order_return_notification(request,order,order_items,order_return_items,form_return_comments,form_status,order_ret.refund_amt_total)
                
            elif form_status == APPROVED:
                if settings.ECOMM_COUNTRY =="UK":
                    pass
                else:
                    for r in order_return_items:
                        if r.return_opt == 'return':
                            refund_admin_form=RRefundAdminForm(request.POST)
                            if refund_admin_form.is_valid():
                                # comment=refund_admin_form.cleaned_data.get("comment")
                                # return_title=refund_admin_form.cleaned_data.get("cancel_title")
                                # order_return.return_comments=comment
                                # order_return.return_title=return_title
                                # order_return.save()
                                # temp_dict={
                                # "refund_date":refund_admin_form.cleaned_data.get("refund_date"),
                                # "payment_txnid":refund_admin_form.cleaned_data.get("payment_txnid"),
                                # "refund_amt":refund_admin_form.cleaned_data.get("refund_amt"),
                                # }
                                # temp_dict.update(order_return=order_ret)
                                try:
                                    refund_c = Refund.objects.get(order_return=order_ret)

                                except Exception as e:
                                    pass
                                    # refund_c = Refund.objects.create(order_return=order_ret)

                                messages.add_message(request, messages.SUCCESS,'Transfered To Bank Account.')
                                refund_c.refund_date= refund_admin_form.cleaned_data.get("refund_date")
                                refund_c.payment_txnid= refund_admin_form.cleaned_data.get("payment_txnid")
                                refund_c.refund_amt= refund_admin_form.cleaned_data.get("refund_amt")
                                refund_c.save()
                        else:
                            pass


                    # if order_return.refund_opt == 'cust_credit':
                    #     vendor=Vendor.objects.filter(slug=vendor_slug)
                    #     cust=CustomerCredit.objects.create(status='2',customer=order.user,amount=item_sum,given_by_user=request.user)
                    #     cust.vendors=vendor
                    #     cust.save()
                    #     messages.add_message(request, messages.SUCCESS,
                    #                  'Credited To Customer Account.')


            send_item_order_return_notification(request,order,order_items,order_return_items,form_return_comments,form_status,order_ret.refund_amt_total)
            if form_status != PROCESSED:
                messages.add_message(request, messages.SUCCESS,'Status Updated Successfully.')

        else:
            print(form.errors)
            print(order_return_item_formset.errors)
    # if a GET (or any other method) we'll create a blank form
    else:
        form = OrderReturnUpdateForm(instance=order_return)
        order_return_item_formset = OrderReturnItemUpdateFormSet(initial=initial_return_items,
                                                           queryset=OrderReturnItem.objects.none())
        order_return_item_formset.extra = len(initial_return_items)

        refund_admin_form = RRefundAdminForm()

    return render(request, template_name, locals())



def super_admin_edit_order_return(request, return_id, template_name='dashboard/super_admin_return_form.html'):

    allow_admin_users_only(request)
    SUBMITTED_STATUS = OrderReturn.SUBMITTED
    APPROVED=OrderReturn.APPROVED
    DECLINED=OrderReturn.DECLINED
    REQUEST_FOR_ITEM=OrderReturn.REQUEST_FOR_ITEM
    ITEM_COLLECTED=OrderReturn.ITEM_COLLECTED
    PROCESSED=OrderReturn.PROCESSED

    order_return = OrderReturn.objects.select_related(
        'customer').get(pk=return_id )

    order_return_items = OrderReturnItem.objects.filter(order_return=order_return).select_related(
        'vendor_product').select_related('vendor_product__product')

    order = Order.objects.get(pk=order_return.order_id)
    order_items = OrderItem.objects.filter(order=order).select_related(
        'vendor_product').select_related('vendor_product__product')

    initial_return_items = []
    for oi in order_return_items:
        initial_return_items.append(
            {'vendor_product': oi.vendor_product,
             'quantity': oi.quantity,
             'vendor_product_name': oi.vendor_product.product.title,
             'order_item_id': oi.order_line.id,
             'refund_amt': oi.refund_amt,
             'item_returned': oi.item_returned,
             'request_item_return': oi.request_item_return,
             })

    item_sum=0
    for item in order_items:
        item_sum+=item.discounted_price
    refund = Refund.objects.filter(order_return__id=order_return.id)

    # if this is a POST request we need to process the form data
    if request.method == 'POST':
        # create a form instance and populate it with data from the request:
        form = OrderReturnUpdateForm(request.POST, instance=order_return)
        order_return_item_formset = OrderReturnItemUpdateFormSet(request.POST,request.FILES)
        order_return_item_formset.extra = len(initial_return_items)

        # check whether it's valid:
        if form.is_valid() and order_return_item_formset.is_valid():
            order_ret = form.save()
            form_status = form.cleaned_data.get("status")
            # form_item_returned = form.cleaned_data.get("item_returned")
            # form_request_item_return = form.cleaned_data.get("request_item_return")
            form_return_comments= form.cleaned_data.get("return_comments")

            if form_status == REQUEST_FOR_ITEM:
                return_item = update_order_return_items(request,order_ret,order_return_item_formset.cleaned_data,order,order_items,form_status)
                # send_item_order_return_notification(request,order,order_items,order_return_items,form_return_comments,form_status,order_ret.refund_amt_total)
            if form_status == ITEM_COLLECTED:
                return_item = update_order_return_items(request,order_ret,order_return_item_formset.cleaned_data,order,order_items,form_status)
                # send_item_order_return_notification(request,order,order_items,order_return_items,form_return_comments,form_status,order_ret.refund_amt_total)
            elif form_status == PROCESSED:
                if settings.ECOMM_COUNTRY == "UK" :
                    # if r.return_opt == 'return':
                        order_id = order.id
                        refund_amt_total = order_ret.refund_amt_total
                        # print(refund_amt_total,'refund_amt_total')
                        refund = paypal_refund_amount(request,order_id,refund_amt_total)
                        if refund and refund.status_code == 201:
                            messages.add_message(request, messages.SUCCESS,'Amount Refunded Successfully.')
                            print('amount:',refund_amt_total,' Order Item Retutn Amount Refunded Successfully')
                            refund = refund.json()
                            status = refund.get('status','')
                            refund_id = refund.get('id','')
                            link = refund.get('links',[])
                            today = timezone.now()
                            refund_ins = Refund.objects.create(order_return=order_ret,payment_txnid=refund_id,refund_amt=refund_amt_total,refund_response=refund,refund_date=today)
                            order_ret.refund = refund_ins
                            order_ret.save()
                            for r in order_return_items:
                                r.is_refunded = True
                                r.save()
                            # send_item_order_return_notification(request,order,order_items,order_return_items,form_return_comments,form_status,order_ret.refund_amt_total)
                          
                        else:
                            messages.add_message(request, messages.ERROR,'Unable to refund at this time.Try again after some time.')
                    
                    # else:
                    #     pass
                else:
                    pass

            # elif form_status == DECLINED:
            #     send_item_order_return_notification(request,order,order_items,order_return_items,form_return_comments,form_status,order_ret.refund_amt_total)
            
            elif form_status == APPROVED:
                if settings.ECOMM_COUNTRY =="UK":
                    pass
                else:
                    for r in order_return_items:
                        if r.return_opt == 'return':
                            refund_admin_form=RRefundAdminForm(request.POST)
                            if refund_admin_form.is_valid():
                                # comment=refund_admin_form.cleaned_data.get("comment")
                                # return_title=refund_admin_form.cleaned_data.get("cancel_title")
                                # order_return.return_comments=comment
                                # order_return.return_title=return_title
                                # order_return.save()
                                # temp_dict={
                                # "refund_date":refund_admin_form.cleaned_data.get("refund_date"),
                                # "payment_txnid":refund_admin_form.cleaned_data.get("payment_txnid"),
                                # "refund_amt":refund_admin_form.cleaned_data.get("refund_amt"),
                                # }
                                # temp_dict.update(order_return=order_ret)
                                try:
                                    refund_c = Refund.objects.get(order_return=order_ret)

                                except Exception as e:
                                    pass
                                    # refund_c = Refund.objects.create(order_return=order_ret)

                                messages.add_message(request, messages.SUCCESS,'Transfered To Bank Account.')
                                refund_c.refund_date= refund_admin_form.cleaned_data.get("refund_date")
                                refund_c.payment_txnid= refund_admin_form.cleaned_data.get("payment_txnid")
                                refund_c.refund_amt= refund_admin_form.cleaned_data.get("refund_amt")
                                refund_c.save()
                        else:
                            pass


                    # if order_return.refund_opt == 'cust_credit':
                    #     vendor=Vendor.objects.filter(slug=vendor_slug)
                    #     cust=CustomerCredit.objects.create(status='2',customer=order.user,amount=item_sum,given_by_user=request.user)
                    #     cust.vendors=vendor
                    #     cust.save()
                    #     messages.add_message(request, messages.SUCCESS,
                    #                  'Credited To Customer Account.')


            send_item_order_return_notification(request,order,order_items,order_return_items,form_return_comments,form_status,order_ret.refund_amt_total)
            if form_status != PROCESSED:
                messages.add_message(request, messages.SUCCESS,'Status Updated Successfully.')

        else:
            print(form.errors)
    # if a GET (or any other method) we'll create a blank form
    else:
        form = OrderReturnUpdateForm(instance=order_return)
        order_return_item_formset = OrderReturnItemUpdateFormSet(initial=initial_return_items,
                                                           queryset=OrderReturnItem.objects.none())
        order_return_item_formset.extra = len(initial_return_items)

        refund_admin_form = RRefundAdminForm()

    return render(request, template_name, locals())



def edit_shipping_charges_reconciliation(request, shipping_id, template_name='dashboard/edit_shipping_charges_reconciliation.html'):

    allow_admin_users_only(request)
    SUBMITTED_STATUS = ShippingChargeReconciliation.SUBMITTED
    COMPLETED=ShippingChargeReconciliation.COMPLETED
    shipping_charge_recon = ShippingChargeReconciliation.objects.select_related(
        'courierpartner').get(pk=shipping_id)

    if request.method == 'POST':
        form = ShippingChargeReconUpdateForm(request.POST, instance=shipping_charge_recon)
        # check whether it's valid:
        if form.is_valid():
            form_status = form.cleaned_data.get("status")
            if form_status == COMPLETED:
                form.save()

                messages.add_message(request, messages.SUCCESS,
                                     'Data Updated Successfully.')
            else:
                messages.add_message(request, messages.ERROR,
                                     'Changes Payment Status To Complete.')
    else:
        form = ShippingChargeReconUpdateForm(instance=shipping_charge_recon)

    return render(request, template_name, locals())


def superadmin_dashboard_catalog_download(request, template_name='dashboard/superadmin_dashboard_catalog_download.html'):
        # permission check *********
    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    #  - category presence of vendors  -- in a matrix form
    # - Download vendor summary - products, orders, etc,

    vendor_prod_summ = VendorProduct.objects.all().count()
    vendors_list = Vendor.objects.filter(
        status='approved').values('slug', 'id', 'title')

    vendors, category_summ, vendor_category_matrix = get_vendor_category_matrix()
    if request.method == 'POST':

        radio_button = request.POST.getlist('radio')
        list_of_vendors = request.POST.getlist('vendors')
        return download_all_filtered_catalog(request,radio_button, list_of_vendors)
    context = {
        'vendor_prod_summ':vendor_prod_summ,
        'vendors_list':vendors_list,
        'vendors':vendors,
        'category_summ':category_summ,
        'vendor_category_matrix':vendor_category_matrix,
    }
    return render(request, template_name, context)

# ---------------finance paybale to vendor start----------------------------------------------
def payable_detail(request, v_paid_id, template_name='dashboard/payable_details.html'):
    # def courier_order_detail(request, courier_id, template_name='dashboard/courier_order_detail.html'):

    allow_admin_users_only(request)
    payable_details = PayableToVendorDetail.objects.filter(payable_to_vendor__id=v_paid_id).select_related('payable_to_vendor').select_related('payable_to_vendor__vendor').select_related('item_line')
    vendor = None
    if payable_details:
        vendor = payable_details[0].payable_to_vendor.vendor
    context={
        'vendor':vendor,
        'payable_details':payable_details,
    }
    return render(request, template_name, context)

def update_venodr_paid_data(request, v_paid_id, template_name='dashboard/update_venodr_paid_data.html'):

    allow_admin_users_only(request)
    SUBMITTED = PayableToVendor.SUBMITTED
    COMPLETED=PayableToVendor.COMPLETED
    paid_vendor_instance = PayableToVendor.objects.select_related(
        'vendor').get(pk=v_paid_id)
    context = {
    'SUBMITTED':SUBMITTED,
    'COMPLETED':COMPLETED,
    'paid_vendor_instance':paid_vendor_instance,
    }
    if request.method == 'POST':
        form = PaidToVendorForm(request.POST, instance=paid_vendor_instance)
        # check whether it's valid:
        if form.is_valid():
            form_status = form.cleaned_data.get("status")
            if form_status == COMPLETED:
                form.save()

                messages.add_message(request, messages.SUCCESS,
                                     'Data Updated Successfully.')
            else:
                messages.add_message(request, messages.ERROR,
                                     'Changes Payment Status To Complete.')
            context.update({'form':form,})
    else:
        form = PaidToVendorForm(instance=paid_vendor_instance)
        context.update({'form':form,})

    return render(request, template_name, context)


@attr.s
class VendorPayableData(object):
    vendor = attr.ib()
    all_order_total = attr.ib(default=decimal.Decimal(0))
    commission = attr.ib(default=decimal.Decimal(0))
    tax_amount = attr.ib(default=decimal.Decimal(0))
    no_of_orders = attr.ib(default=decimal.Decimal(0))
    payable_amount = attr.ib(default=decimal.Decimal(0))
    order_item_line_list = attr.ib(default=decimal.Decimal(0))

@attr.s
class OrderItemLine(object):
    item_line = attr.ib()
    item_line_total = attr.ib(default=decimal.Decimal(0))
    amount_incl_tax = attr.ib(default=decimal.Decimal(0))
    tax_amount = attr.ib(default=decimal.Decimal(0))
    commission = attr.ib(default=decimal.Decimal(0))
    payable_amt = attr.ib(default=decimal.Decimal(0))


def calculate_total_payable_amount(all_order_items):
    order_item_line_list =[]
    for o_item in all_order_items:
        vp = o_item.vendor_product
        cmsn_amt_per_piece = 0
        # brand_id = vp.product.brand_info.id
        # vendor_id = vp.vendor.id
        # cat_id = vp.product.get_first_category().id
        cmsn_amt_for_ord_item = 0
        if settings.COMM_STRATEGY == 'Catalog':
            cmsn_amt_per_piece = vp.get_commission_amount()
            if cmsn_amt_per_piece:
                cmsn_amt_for_ord_item = o_item.quantity * cmsn_amt_per_piece
    
        elif settings.COMM_STRATEGY == 'Order':
            try:
                vendor_ord_comm = VendorOrderComm.objects.get(vendor__id=vp.vendor.id)
                cmsn_amt_per_piece = vendor_ord_comm.commission
            except VendorOrderComm.DoesNotExist:
                cmsn_amt_per_piece = 0

            if cmsn_amt_per_piece:
                cmsn_amt_for_ord_item = round_decimal(o_item.item_total * (cmsn_amt_per_piece/ decimal.Decimal(100)))

        amount_incl_tax = o_item.price_excl_tax
        tax_amount = o_item.tax_amount
        item_line_total = o_item.item_total
        payable_amount = item_line_total - tax_amount - cmsn_amt_for_ord_item
        order_item_line = OrderItemLine(
                item_line = o_item,
                item_line_total = item_line_total,
                amount_incl_tax = amount_incl_tax,
                tax_amount = tax_amount,
                commission = cmsn_amt_for_ord_item,
                payable_amt = payable_amount,
            )
        order_item_line_list.append(order_item_line)
    return order_item_line_list


def get_item_payable_data(order_vendor_dict, from_date, thru_date, paid_orders_list):

    item_payable_list = []
    vendor_payable_data_list= []
    for vendor, order_list in order_vendor_dict.items():
        all_order_items = []
        order_item_line_list = []
        ordr_count = 0
        for order in order_list :
            if int(order.id) not in paid_orders_list:
                ordr_count += 1
                order_items = order.order_items.all().select_related('vendor_product').select_related('vendor_product__vendor').select_related('vendor_product__product').select_related('vendor_product__product__brand_info').prefetch_related('vendor_product__product__categories')#.select_related('vendor_product__product__categories')
                for ord_item in order_items:
                    all_order_items.append(ord_item)

        order_item_line_list = calculate_total_payable_amount(all_order_items)
        all_order_total = 0
        commission = 0
        payable_amt = 0
        tax_amount = 0
        for order_item_data in order_item_line_list:
            all_order_total +=  order_item_data.item_line_total
            tax_amount  += order_item_data.tax_amount
            commission  += order_item_data.commission
            payable_amt += order_item_data.payable_amt

        vendor_payable_data = VendorPayableData(
            vendor = vendor,
            no_of_orders = ordr_count,
            all_order_total = all_order_total,
            commission = commission,
            tax_amount = tax_amount,
            payable_amount = payable_amt,
            order_item_line_list = order_item_line_list,
            )
        vendor_payable_data_list.append(vendor_payable_data)

    return vendor_payable_data_list


def create_detail_records(ptv, order_item_line_list):
     for order_item in order_item_line_list:
        try:
            PayableToVendorDetail.objects.get(payable_to_vendor = ptv, item_line = order_item.item_line)
        except PayableToVendorDetail.DoesNotExist:
            PayableToVendorDetail.objects.create(
                payable_to_vendor = ptv,
                item_line = order_item.item_line,
                item_line_total = order_item.item_line_total,
                amount_incl_tax = order_item.amount_incl_tax,
                tax_amount = order_item.tax_amount,
                commission = order_item.commission,
                payable_amt = order_item.payable_amt
                )

def superadmin_dashboard_finance(request, template_name='dashboard/superadmin_dashboard_finance.html'):

    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    payable_to_vendors=PayableToVendor.objects.all().order_by('-created').select_related('vendor')
    paid_orders_list = []
    for paid_order in payable_to_vendors:
        paid_details= paid_order.payable_details.all().select_related('item_line').select_related('item_line__order')
        for paid_detail in paid_details:
            paid_orders_list.append(paid_detail.item_line.order.id)
    paid_orders_list = list(set(paid_orders_list))


    payable_list = []

    if request.method == 'POST' and request.POST.get('filter_type') == "datewise":
        finance_form = FinanceFromToThruForm(request.POST)

        if finance_form.is_valid():
            f_date = finance_form.cleaned_data.get('from_datewise')
            t_date = finance_form.cleaned_data.get('thru_datewise')
            dt_from_date = f_date + relativedelta(hour=0, minute=0)
            dt_thru_date = t_date + relativedelta(hour=23, minute=59)
            order_qs = Order.objects.filter(order_date__gte=dt_from_date, order_date__lte=dt_thru_date,status__in=[Order.COMPLETED,Order.SHIPPED]).select_related('vendor')
            order_vendor_dict = collections.defaultdict(list)
            for ordr in order_qs:
                # if ordr.vendor:
                order_vendor_dict[ordr.vendor].append(ordr)
            payable_list = get_item_payable_data(order_vendor_dict,dt_from_date, dt_thru_date, paid_orders_list)

            from_date=str(f_date)
            thru_date=str(t_date)
            context = {
                'form':finance_form,
                'd_from_date':from_date,
                'd_thru_date':thru_date,
                'just_paid_vendor_id':None,
                'payable_to_vendors':payable_to_vendors,
                'payable_list':payable_list,
            }
        else:
             context = {
                'form':finance_form,
                'just_paid_vendor_id':None,
                'payable_to_vendors':payable_to_vendors,
                'payable_list':payable_list,
            }
        return render(request, template_name, context)
    elif request.method == 'POST' and request.POST.get('filter_type') == "vendor":
        from_date = request.POST.get('d_from_date')
        thru_date = request.POST.get('d_thru_date')
        vendor_id = request.POST.get('vendor_name')
        commission = request.POST.get('commission')
        vendor_total = request.POST.get('vendor_total')
        initial={'from_datewise':from_date,'thru_datewise':thru_date}
        d_from_date = datetime.strptime(from_date,'%Y-%m-%d') + relativedelta(hour=0, minute=0)
        d_thru_date = datetime.strptime(thru_date,'%Y-%m-%d') + relativedelta(hour=23, minute=59)
        order_qs = Order.objects.filter(order_date__gte=d_from_date, order_date__lte=d_thru_date, status__in=[Order.COMPLETED,Order.SHIPPED])
        order_vendor_dict = collections.defaultdict(list)
        vendor_id_dict = {}
        vendor_qs = Vendor.objects.all()
        for vndr in vendor_qs:
            vendor_id_dict[vndr.id]=vndr
        vendor=vendor_id_dict[int(vendor_id)]
        ptv = PayableToVendor.objects.create(from_date=d_from_date.date(), thru_date=d_thru_date.date(), status=PayableToVendor.SUBMITTED, commission=commission, vendor=vendor, payable_amt=vendor_total)
        for ordr in order_qs:
            order_vendor_dict[ordr.vendor].append(ordr)

        just_paid_vendor_id = ptv.vendor.id
        payable_list = get_item_payable_data(order_vendor_dict,d_from_date, d_thru_date, paid_orders_list)

        payable_dict = {}

        for payable in payable_list:
            payable_dict[payable.vendor.id] = payable.order_item_line_list

        order_item_line_list = payable_dict.get(int(vendor_id))
        create_detail_records(ptv, order_item_line_list)

        finance_form = FinanceFromToThruForm(initial=initial)
        payable_to_vendor_list = list(payable_to_vendors)
        payable_to_vendor_list.append(ptv)
        context = {
            'form':finance_form,
            'd_from_date':from_date,
            'd_thru_date':thru_date,
            'just_paid_vendor_id':just_paid_vendor_id,
            'payable_to_vendors':payable_to_vendor_list,
            'payable_list':payable_list,
        }
        return render(request, template_name, context)
    else:
        finance_form = FinanceFromToThruForm()
        context = {
            'form':finance_form,
            'just_paid_vendor_id':None,
            'payable_to_vendors':payable_to_vendors,
        }
    return render(request, template_name, context)


# ---------------finance paybale to vendor end----------------------------------------------

def courier_order_detail(request, courier_id, template_name='dashboard/courier_order_detail.html'):

    allow_admin_users_only(request)
    from_date = request.GET.get("from_date")
    thru_date = request.GET.get("thru_date")
    order_list = Order.objects.filter(order_date__gte=from_date, order_date__lte=thru_date,status=Order.COMPLETED,courier_partner__id=courier_id)
    context={
        'order_list':order_list,
    }
    return render(request, template_name, context)

@attr.s
class OrderShippingChargeTotal(object):
    courier = attr.ib()
    shipping_charges_total = attr.ib()
    action = attr.ib()
    no_orders = attr.ib(default=attr.Factory(list))

def shipping_charges(order_qs,criteria):
    courier_list=[]
    sh_ch = ShippingChargeReconciliation.objects.filter(criteria)
    for cr in sh_ch:
        courier_list.append(cr.courierpartner)
    shipping_charges_list=[]
    order_courier_partner_dict = collections.defaultdict(list)
    for ordr in order_qs:
        if ordr.courier_partner:
            order_courier_partner_dict[ordr.courier_partner].append(ordr)
    for courier, ordr in order_courier_partner_dict.items():
        shipping_charges_total=0
        for ordrn in ordr:
            shipping_charges_total+=ordrn.shipping_charges
        if courier in courier_list:
            ordershippingchargetotal=OrderShippingChargeTotal(
                courier = courier,
                shipping_charges_total = shipping_charges_total,
                no_orders = len(ordr),
                action = False,
                )
            shipping_charges_list.append(ordershippingchargetotal)
        else:
            ordershippingchargetotal=OrderShippingChargeTotal(
                courier = courier,
                shipping_charges_total = shipping_charges_total,
                no_orders = len(ordr),
                action = True,
                )
            shipping_charges_list.append(ordershippingchargetotal)
    return shipping_charges_list

def shipping_charges_reconciliation(request, template_name='dashboard/shipping_charges_reconciliation.html'):
        # permission check *********
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    shippingchargereconciliation=ShippingChargeReconciliation.objects.all().order_by('-created')
    shipping_charges_list = []
    if request.method == 'POST' and request.POST.get('filter_type') == "datewise":
        shipping_form = FinanceFromToThruForm(request.POST)
        if shipping_form.is_valid():
            f_date = shipping_form.cleaned_data.get('from_datewise')
            t_date = shipping_form.cleaned_data.get('thru_datewise')
            dt_from_date = f_date + relativedelta(hour=0, minute=0)
            dt_thru_date = t_date + relativedelta(hour=23, minute=59)
            order_qs = Order.objects.filter(order_date__gte=dt_from_date, order_date__lte=dt_thru_date,status=Order.COMPLETED)
            f = dt_from_date
            t = dt_thru_date
            criteria = (Q(from_date__lte=f) & Q(thru_date__gte=f))
            criteria = criteria | (Q(from_date__lte=t) & Q(thru_date__gte=t))
            criteria = criteria | (Q(from_date__gte=f) & Q(thru_date__lte=t))
            criteria = criteria | (Q(from_date__lte=f) & Q(thru_date__gte=t))
            shipping_charges_list = shipping_charges(order_qs,criteria)
            from_date=str(f_date)
            thru_date=str(t_date)
            context = {
                'form':shipping_form,
                'd_from_date':from_date,
                'd_thru_date':thru_date,
                'shippingchargereconciliation':shippingchargereconciliation,
                'shipping_charges_list':shipping_charges_list,
            }
        else:
             context = {
                'form':shipping_form,
                'shippingchargereconciliation':shippingchargereconciliation,
                'shipping_charges_list':shipping_charges_list,
            }
        return render(request, template_name, context)
    elif request.method == 'POST' and request.POST.get('filter_type') == "courier_partner":
        from_date = request.POST.get('d_from_date')
        thru_date = request.POST.get('d_thru_date')
        courier_name = request.POST.get('courier_name')
        courier_total = request.POST.get('courier_total')
        initial={'from_datewise':from_date,'thru_datewise':thru_date}
        d_from_date = datetime.strptime(from_date,'%Y-%m-%d') + relativedelta(hour=0, minute=0)
        d_thru_date = datetime.strptime(thru_date,'%Y-%m-%d') + relativedelta(hour=23, minute=59)
        order_qs = Order.objects.filter(order_date__gte=d_from_date, order_date__lte=d_thru_date,status=Order.COMPLETED)
        f = d_from_date
        t = d_thru_date
        criteria = (Q(from_date__lte=f) & Q(thru_date__gte=f))
        criteria = criteria | (Q(from_date__lte=t) & Q(thru_date__gte=t))
        criteria = criteria | (Q(from_date__gte=f) & Q(thru_date__lte=t))
        criteria = criteria | (Q(from_date__lte=f) & Q(thru_date__gte=t))
        ShippingChargeReconciliation.objects.create(from_date=d_from_date, thru_date=d_thru_date, status=ShippingChargeReconciliation.SUBMITTED, courierpartner_id=courier_name, amount=courier_total)
        shipping_charges_list = shipping_charges(order_qs,criteria)
        shipping_form = FinanceFromToThruForm(initial=initial)
        context = {
            'form':shipping_form,
            'd_from_date':from_date,
            'd_thru_date':thru_date,
            'shippingchargereconciliation':shippingchargereconciliation,
            'shipping_charges_list':shipping_charges_list,
        }
        return render(request, template_name, context)
    else:
        shipping_form = FinanceFromToThruForm()
        context = {
            'form':shipping_form,
            'shippingchargereconciliation':shippingchargereconciliation,
        }
    return render(request, template_name, context)

def download_all_filtered_catalog(request, radio_button, list_of_vendors):
    cust_category=None
    if not (request.user.is_authenticated and (request.user.is_staff == True or request.user.is_superuser == True)):
        cust=UserProfile.objects.select_related('customer_cat').get(user=request.user)
        cust_category=cust.customer_cat


    # Create the HttpResponse object with the appropriate CSV header.
    filename = "products%s.csv" % (str(datetime.now()))
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="%s"' % (filename)

    writer = csv.writer(response, encoding='utf-8')
    vp_qs_dict = collections.defaultdict(list)
    vp_qs=[]

    if 'unique_vendor_product' in radio_button:
        vp_qs1 = VendorProduct.objects.filter(vendor__slug__in=list_of_vendors)\
            .select_related('vendor')\
            .select_related('product')\
            .select_related('product__hsn_code')
        for vp in vp_qs1:
            vp_qs_dict[vp.product].append(vp)
        for product,vps in vp_qs_dict.items():
            if len(vps)==1:
                vp_qs.append(vps[0])

    if 'multiple_vendor_product' in radio_button:
        vp_qs1 = VendorProduct.objects.filter(vendor__slug__in=list_of_vendors)\
            .select_related('vendor')\
            .select_related('product')\
            .select_related('product__hsn_code')
        for vp in vp_qs1:
            vp_qs_dict[vp.product].append(vp)
        for product,vps in vp_qs_dict.items():
            if len(vps)==2:
                vp_qs.extend(vps)
    if "vendors_all" in radio_button:
        vp_qs = VendorProduct.objects.all()\
            .select_related('vendor')\
            .select_related('product')\
            .select_related('product__hsn_code')
    if not radio_button:
        vp_qs = VendorProduct.objects.filter(vendor__slug__in=list_of_vendors)\
                .select_related('vendor')\
                .select_related('product')\
                .select_related('product__hsn_code')


    stock_qs = ProductStockSummary.objects.select_related('vendor_product__product').select_related('vendor_product__vendor').filter(quantity__gt=0)
    stock_dict = dict([(stock.vendor_product_id, stock.quantity) for stock in stock_qs])
    stock_vp_list =list([int(stock.vendor_product_id) for stock in stock_qs])
    vp_qs_best_price =[]
    if 'best_prices' in radio_button:
        vp_qs1 = VendorProduct.objects.filter(vendor__slug__in=list_of_vendors,product__is_base_product=False)\
            .select_related('vendor')\
            .select_related('product')\
            .select_related('product__hsn_code')
        for vp in vp_qs1:
            vp_qs_dict[vp.product].append(vp)
        for product,vps in vp_qs_dict.items():
            vp_price_dict = collections.defaultdict(list)
            for vp in vps:
                if int(vp.id) in stock_vp_list:
                    vp_price_dict[vp.get_price()].append(vp)
            if vp_price_dict:
                price_min = min(vp_price_dict.keys())
                vp_qs_best_price.extend(vp_price_dict[price_min])
            # vp_qs.append(list(vp_price_dict.keys())[list(vp_price_dict.values()).index(price_min)])

    prod_cats_qs = ProductCategories.objects.select_related('category').all()
    prod_cat_dict = collections.defaultdict(list)
    for prod_cat in prod_cats_qs:
        prod_cat_dict[prod_cat.product_id].append(prod_cat.category.name)

    intra_state_taxes = IntraStateTax.objects.prefetch_related('tax_class').all()
    intra_state_tax_dict = collections.defaultdict(list)
    intra_state_tax_obj_dict = collections.defaultdict(list)
    for tax in intra_state_taxes:
        intra_state_tax_dict[tax.product_id].append(tax.tax_class.title)
        intra_state_tax_obj_dict[tax.product_id].append(tax.tax_class)

    inter_state_taxes = InterStateTax.objects.prefetch_related('tax_class').all()
    inter_state_tax_dict = collections.defaultdict(list)
    for tax in inter_state_taxes:
        inter_state_tax_dict[tax.product_id].append(tax.tax_class.title)

    prod_tax_dict = collections.defaultdict(list)
    if vp_qs:
        for vp in vp_qs:
            vp.set_tax_classes(intra_state_tax_obj_dict.get(vp.product_id, []))

        vp_ids=[vp.id for vp in vp_qs]

        # update cust category *****
        if cust_category:
            cust_cat_pricing_qs=CustomerCategoryPricing.objects.filter(vendor_product_id__in=vp_ids, customer_cat=cust_category)
            cust_cat_pricing_dict={}

            for pricing in cust_cat_pricing_qs:
                cust_cat_pricing_dict[pricing.vendor_product_id]=pricing.discount_percent

            for vp in vp_qs:
                vp.set_customer_category( cust_cat_pricing_dict.get(vp.id,None) )
    if vp_qs_best_price:
        for vp in vp_qs_best_price:
            vp.set_tax_classes(intra_state_tax_obj_dict.get(vp.product_id, []))

        vp_ids=[vp.id for vp in vp_qs_best_price]

        # update cust category *****
        if cust_category:
            cust_cat_pricing_qs=CustomerCategoryPricing.objects.filter(vendor_product_id__in=vp_ids, customer_cat=cust_category)
            cust_cat_pricing_dict={}

            for pricing in cust_cat_pricing_qs:
                cust_cat_pricing_dict[pricing.vendor_product_id]=pricing.discount_percent

            for vp in vp_qs_best_price:
                vp.set_customer_category( cust_cat_pricing_dict.get(vp.id,None) )

    writer.writerow([
        u'id',
        'product_id',
        'created',
        'modified',
        'Vendors',
        'title',
        'is_base_product',
        'is_a_product_variant',
        'base_product',
        'slug',
        'manufacturer',
        'brand',
        'brand_info',
        'sku',
        'hsn_code',
        'categories',
        'inter_state_taxes',
        'intra_state_taxes',
        'is_active',
        'is_bestseller',
        'is_featured',
        'quantity',
        'meta_keywords',
        'meta_description',
        'image',
        'image2',
        'image3',
        'image4',
        'image_thumbnail',
        'image_thumbnail2',
        'image_thumbnail3',
        'image_thumbnail4',
        'image_caption',
        'weight_in_grams',
        'tax_class',
        'technical_sheet_filepath',
        'brochure_url',
        'directions_for_use_url',
        'stock_alert_threshold_qty',
        # 'vendor',
        'price_excl_tax',
        'price_incl_tax',
        'discounted_price',
        'discounted_price_incl_tax',
        'discount_percent',
        'vendor_sku',
        'inventory',
        'url',
        'ranking',
        'vendor_page_rank',
        'cat_page_rank',
        'brand_page_rank',
        'home_cat_page_rank',
        'home_brand_page_rank',
        'visible_to_custom_cat',
    ])
    if vp_qs_best_price:
        quantity = 0
        for vp in vp_qs_best_price:
            quantity = stock_dict.get(vp.id,0)
            if quantity:
                hsn_code = ""
                if vp.product.hsn_code:
                    hsn_code = vp.product.hsn_code.title

                cats = ' ,'.join(prod_cat_dict.get(vp.product.id, []))
                inter_state_tax = ' ,'.join(inter_state_tax_dict.get(vp.product.id, []))
                intra_state_tax = ' ,'.join(intra_state_tax_dict.get(vp.product.id, []))

                writer.writerow([
                    vp.id,
                    vp.product.id,
                    vp.product.created,
                    vp.product.modified,
                    vp.vendor.title,
                    vp.product.title,
                    vp.product.is_base_product,
                    vp.product.is_a_product_variant,
                    vp.product.base_product,
                    vp.product.slug,
                    vp.product.manufacturer,
                    vp.product.brand,
                    vp.product.brand_info_id,
                    vp.product.sku,
                    hsn_code,  # vp.product.hsn_code.title,
                    cats,
                    inter_state_tax,
                    intra_state_tax,
                    vp.product.is_active,
                    vp.product.is_bestseller,
                    vp.product.is_featured,
                    vp.product.quantity,
                    vp.product.meta_keywords,
                    vp.product.meta_description,
                    vp.get_full_image_url(),
                    vp.get_full_image2_url(),
                    vp.get_full_image3_url(),
                    vp.get_full_image4_url(),
                    vp.get_full_image_thumbnail_url(),
                    vp.get_full_image_thumbnail2_url(),
                    vp.get_full_image_thumbnail3_url(),
                    vp.get_full_image_thumbnail4_url(),
                    vp.product.image_caption,
                    vp.product.weight_in_grams,
                    vp.product.tax_class,
                    vp.product.technical_sheet_filepath,
                    vp.product.brochure_url,
                    vp.product.directions_for_use_url,
                    vp.product.stock_alert_threshold_qty,
                    #vp.vendor.title,
                    vp.price_excl_tax,
                    vp.price_incl_tax,
                    vp.get_discounted_price_excl_tax(),
                    vp.get_discounted_price_incl_tax(),
                    vp.get_discount_percent(),
                    vp.sku,
                    quantity,
                    vp.get_full_absolute_url(),
                    vp.ranking,
                    vp.vendor_page_rank,
                    vp.cat_page_rank,
                    vp.brand_page_rank,
                    vp.home_cat_page_rank,
                    vp.home_brand_page_rank,
                    vp.visible_to_custom_cat,
                ])
        else:
            print("out off stock")
    if vp_qs:
        quantity = 0
        for vp in vp_qs:
            quantity = stock_dict.get(vp.id,0)
            hsn_code = ""
            if vp.product.hsn_code:
                hsn_code = vp.product.hsn_code.title

            cats = ' ,'.join(prod_cat_dict.get(vp.product.id, []))
            inter_state_tax = ' ,'.join(inter_state_tax_dict.get(vp.product.id, []))
            intra_state_tax = ' ,'.join(intra_state_tax_dict.get(vp.product.id, []))

            writer.writerow([
                vp.id,
                vp.product.id,
                vp.product.created,
                vp.product.modified,
                vp.vendor.title,
                vp.product.title,
                vp.product.is_base_product,
                vp.product.is_a_product_variant,
                vp.product.base_product,
                vp.product.slug,
                vp.product.manufacturer,
                vp.product.brand,
                vp.product.brand_info_id,
                vp.product.sku,
                hsn_code,  # vp.product.hsn_code.title,
                cats,
                inter_state_tax,
                intra_state_tax,
                vp.product.is_active,
                vp.product.is_bestseller,
                vp.product.is_featured,
                vp.product.quantity,
                vp.product.meta_keywords,
                vp.product.meta_description,
                vp.get_full_image_url(),
                vp.get_full_image2_url(),
                vp.get_full_image3_url(),
                vp.get_full_image4_url(),
                vp.get_full_image_thumbnail_url(),
                vp.get_full_image_thumbnail2_url(),
                vp.get_full_image_thumbnail3_url(),
                vp.get_full_image_thumbnail4_url(),
                vp.product.image_caption,
                vp.product.weight_in_grams,
                vp.product.tax_class,
                vp.product.technical_sheet_filepath,
                vp.product.brochure_url,
                vp.product.directions_for_use_url,
                vp.product.stock_alert_threshold_qty,
                #vp.vendor.title,
                vp.price_excl_tax,
                vp.price_incl_tax,
                vp.get_discounted_price_excl_tax(),
                vp.get_discounted_price_incl_tax(),
                vp.get_discount_percent(),
                vp.sku,
                quantity,
                vp.get_full_absolute_url(),
                vp.ranking,
                vp.vendor_page_rank,
                vp.cat_page_rank,
                vp.brand_page_rank,
                vp.home_cat_page_rank,
                vp.home_brand_page_rank,
                vp.visible_to_custom_cat,
            ])

    return response

def download_all_vendor_orders(request, from_date, thru_date, vendors_list, list_of_states,order_s, order_detailed_admin):
    # print vendor_slug

    # assert from_date
    # assert thru_date
    # permission check *********
    if not (request.user.is_authenticated and (request.user.is_staff == True or request.user.is_superuser == True)):
        raise Http404("")

    # if not vendor_slug:
    #     raise Http404("")

    # vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    # Create the HttpResponse object with the appropriate CSV header.
    filename = "Orders_%s.csv" % (
         str(datetime.now()))
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="%s"' % (filename)

    writer = csv.writer(response, encoding='utf-8')
    o_items = []
    # orders_qs=Order.objects.filter(vendor__slug=vendor_slug)

    if order_detailed_admin:
        if order_s == "all":
            # print('this is all')
            if from_date and thru_date:
                d_from_date = from_date + relativedelta(hour=0, minute=0)
                d_thru_date = thru_date + relativedelta(hour=23, minute=59)
                if vendors_list and not list_of_states :
                    o_items = OrderItem.objects.filter(order__order_date__gte=d_from_date, order__order_date__lte=d_thru_date,order__vendor__slug__in=vendors_list).select_related('order').select_related(
                    'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
                if list_of_states and not vendors_list:
                    o_items = OrderItem.objects.filter(order__order_date__gte=d_from_date, order__order_date__lte=d_thru_date,order__shipping_state__iso_code__in=list_of_states).select_related('order').select_related(
                    'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
                if vendors_list and list_of_states:
                    o_items = OrderItem.objects.filter(order__order_date__gte=d_from_date, order__order_date__lte=d_thru_date,order__shipping_state__iso_code__in=list_of_states,order__vendor__slug__in=vendors_list).select_related('order').select_related(
                    'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
                if not vendors_list and not list_of_states:
                    o_items = OrderItem.objects.filter(order__order_date__gte=d_from_date, order__order_date__lte=d_thru_date).select_related('order').select_related(
                    'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')

            if not from_date and not thru_date:
                if vendors_list and list_of_states:
                    o_items = OrderItem.objects.filter(order__vendor__slug__in=vendors_list,order__shipping_state__iso_code__in=list_of_states).select_related('order').select_related(
                        'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
                if vendors_list:
                     o_items = OrderItem.objects.filter(order__vendor__slug__in=vendors_list).select_related('order').select_related(
                        'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
                if list_of_states:
                    o_items = OrderItem.objects.filter(order__shipping_state__iso_code__in=list_of_states).select_related('order').select_related(
                        'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
            if not from_date and not thru_date and not vendors_list and not list_of_states:
                o_items = OrderItem.objects.all().select_related('order').select_related(
                    'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
        else:
            if from_date and thru_date:
                d_from_date = from_date + relativedelta(hour=0, minute=0)
                d_thru_date = thru_date + relativedelta(hour=23, minute=59)
                if vendors_list and not list_of_states :
                    o_items = OrderItem.objects.filter(order__order_date__gte=d_from_date, order__order_date__lte=d_thru_date,order__vendor__slug__in=vendors_list, order__status=order_s).select_related('order').select_related(
                    'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
                if list_of_states and not vendors_list:
                    o_items = OrderItem.objects.filter(order__order_date__gte=d_from_date, order__order_date__lte=d_thru_date,order__shipping_state__iso_code__in=list_of_states, order__status=order_s).select_related('order').select_related(
                    'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
                if vendors_list and list_of_states:
                    o_items = OrderItem.objects.filter(order__order_date__gte=d_from_date, order__order_date__lte=d_thru_date,order__shipping_state__iso_code__in=list_of_states,order__vendor__slug__in=vendors_list, order__status=order_s).select_related('order').select_related(
                    'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
                if not vendors_list and not list_of_states:
                    o_items = OrderItem.objects.filter(order__order_date__gte=d_from_date, order__order_date__lte=d_thru_date, order__status=order_s).select_related('order').select_related(
                    'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')

            if not from_date and not thru_date:
                if vendors_list and list_of_states:
                    o_items = OrderItem.objects.filter(order__vendor__slug__in=vendors_list,order__shipping_state__iso_code__in=list_of_states, order__status=order_s).select_related('order').select_related(
                        'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
                if vendors_list:
                     o_items = OrderItem.objects.filter(order__vendor__slug__in=vendors_list, order__status=order_s).select_related('order').select_related(
                        'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
                if list_of_states:
                    o_items = OrderItem.objects.filter(order__shipping_state__iso_code__in=list_of_states, order__status=order_s).select_related('order').select_related(
                        'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
            if not from_date and not thru_date and not vendors_list and not list_of_states:
                o_items = OrderItem.objects.all().select_related('order').select_related(
                    'order__vendor').select_related('vendor_product').select_related('vendor_product__product').select_related('order__user')
        writer.writerow([

            'Order Id',

            'Order Date',
            'Status',
            'Ip Address',
            'User',
            'Transaction Id',
            'Vendor Title',
            'Vendor State Id',
            'Payment Method',
            'Delivery Instructions',
            'Cash On Delivery Percent',
            'Cash On Delivery Charges',
            'Shipping Charges Slab From Gms',
            'Shipping Charges Slab To Gms',
            'Delivery Option Title',
            'Delivery Option Percent',
            'Delivery Option Charges',
            'Avail Credit',
            'Availed Credit Amount',
            'Entry Tax Percent',
            'Entry Tax Title',
            'Entry Tax Amount',
            'Balance Payable By Payment Method',
            'Order Total',
            'Comments',
            'Airway Bill No',
            'Is Payment Done',
            'Mihpayid',
            'Payment Gateway Mode',
            'Payment Gateway Status',
            'Payment Gateway Type',
            'Bank Ref Num',
            'Payu Money Id',
            'Error Code',
            'Error Message',
            'Coupon Code',
            'Coupon Discount Percent',
            'Coupon Discount Amount',
            'Coupon Discount Type',
            'Coupon Applicable Total',
            'Airway Bill No Document',
            'Airway Bill No Doc Upload By',
            'Shipment Dispatch Document',
            'Ship Doc Upload By',
            'Invoice Document',
            'Inv Doc Upload By',
            'Super User Comments',

            'Product',
            'Quantity',
            'Price Excl Tax',
            'Discount Percent',
            'Discounted Price',
            'Tax Class Title',
            'Tax Class Percent',
            'Price',
            'Weight In Grams',
            'Total Weight In Grams',
            'Tax Amount',
            'Item Total',
            'Universal Product Sku',
            'Vendor Sku',
        ])

        for item in o_items:

            writer.writerow([
                item.order_id,

                item.order.order_date,
                item.order.get_status_display(),
                item.order.ip_address,
                item.order.user,
                item.order.transaction_id,
                item.order.vendor_title,
                item.order.vendor_state_id,
                item.order.payment_method,
                item.order.delivery_instructions,
                item.order.cash_on_delivery_percent,
                item.order.cash_on_delivery_charges,
                item.order.shipping_charges_slab_from_gms,
                item.order.shipping_charges_slab_to_gms,
                item.order.delivery_option_title,
                item.order.delivery_option_percent,
                item.order.delivery_option_charges,
                item.order.avail_credit,
                item.order.availed_credit_amount,
                item.order.entry_tax_percent,
                item.order.entry_tax_title,
                item.order.entry_tax_amount,
                item.order.balance_payable_by_payment_method,
                item.order.order_total,
                item.order.comments,
                item.order.airway_bill_no,
                item.order.is_payment_done,
                item.order.mihpayid,
                item.order.payment_gateway_mode,
                item.order.payment_gateway_status,
                item.order.payment_gateway_type,
                item.order.bank_ref_num,
                item.order.payu_money_id,
                item.order.error_code,
                item.order.error_message,
                item.order.coupon_code,
                item.order.coupon_discount_percent,
                item.order.coupon_discount_amount,
                item.order.coupon_discount_type,
                item.order.coupon_applicable_total,
                item.order.airway_bill_no_document,
                item.order.airway_bill_no_doc_upload_by,
                item.order.shipment_dispatch_document,
                item.order.ship_doc_upload_by,
                item.order.invoice_document,
                item.order.inv_doc_upload_by,
                item.order.super_user_comments,

                item.title,
                item.quantity,
                item.price_excl_tax,
                item.discount_percent,
                item.discounted_price,
                item.tax_class_title,
                item.tax_class_percent,
                item.price,
                item.weight_in_grams,
                item.total_weight_in_grams,
                item.tax_amount,
                item.item_total,
                item.universal_product_sku,
                item.vendor_sku,
            ])
    else:
        if order_s == "all":
            # print('this is all')
            if from_date and thru_date:
                d_from_date = from_date + relativedelta(hour=0, minute=0)
                d_thru_date = thru_date + relativedelta(hour=23, minute=59)
                if vendors_list and not list_of_states :
                    o_items = Order.objects.filter(order_date__gte=d_from_date, order_date__lte=d_thru_date,vendor__slug__in=vendors_list).select_related('user')
                if list_of_states and not vendors_list:
                    o_items = Order.objects.filter(order_date__gte=d_from_date, order_date__lte=d_thru_date,shipping_state__iso_code__in=list_of_states).select_related('user')
                if vendors_list and list_of_states:
                    o_items = Order.objects.filter(order_date__gte=d_from_date, order_date__lte=d_thru_date,shipping_state__iso_code__in=list_of_states,vendor__slug__in=vendors_list).select_related('user')
                if not vendors_list and not list_of_states:
                    o_items = Order.objects.filter(order_date__gte=d_from_date, order_date__lte=d_thru_date).select_related('user')

            if not from_date and not thru_date:
                if vendors_list and list_of_states:
                    o_items = Order.objects.filter(vendor__slug__in=vendors_list,shipping_state__iso_code__in=list_of_states).select_related('user')
                if vendors_list:
                     o_items = Order.objects.filter(vendor__slug__in=vendors_list).select_related('user')
                if list_of_states:
                    o_items = Order.objects.filter(shipping_state__iso_code__in=list_of_states).select_related('user')
            if not from_date and not thru_date and not vendors_list and not list_of_states:
                o_items = Order.objects.all().select_related('user')
        else:
            if from_date and thru_date:
                d_from_date = from_date + relativedelta(hour=0, minute=0)
                d_thru_date = thru_date + relativedelta(hour=23, minute=59)
                if vendors_list and not list_of_states :
                    o_items = Order.objects.filter(order_date__gte=d_from_date, order_date__lte=d_thru_date,vendor__slug__in=vendors_list, status=order_s).select_related('user')
                if list_of_states and not vendors_list:
                    o_items = Order.objects.filter(order_date__gte=d_from_date, order_date__lte=d_thru_date,shipping_state__iso_code__in=list_of_states, status=order_s).select_related('user')
                if vendors_list and list_of_states:
                    o_items = Order.objects.filter(order_date__gte=d_from_date, order_date__lte=d_thru_date,shipping_state__iso_code__in=list_of_states,vendor__slug__in=vendors_list, status=order_s).select_related('user')
                if not vendors_list and not list_of_states:
                    o_items = Order.objects.filter(order_date__gte=d_from_date, order_date__lte=d_thru_date, status=order_s).select_related('user')

            if not from_date and not thru_date:
                if vendors_list and list_of_states:
                    o_items = Order.objects.filter(vendor__slug__in=vendors_list,shipping_state__iso_code__in=list_of_states, status=order_s).select_related('user')
                if vendors_list:
                     o_items = Order.objects.filter(vendor__slug__in=vendors_list, status=order_s).select_related('user')
                if list_of_states:
                    o_items = Order.objects.filter(shipping_state__iso_code__in=list_of_states, status=order_s).select_related('user')
            if not from_date and not thru_date and not vendors_list and not list_of_states:
                o_items = Order.objects.all().select_related('order__user')

        writer.writerow([

            'Order Id',
            'Order Date',
            'Status',
            'User',
            'Email',
            'Number of items',
            'Transaction Id',
            'Vendor Title',
            'Payment Method',
            'Delivery Option Title',
            'shipping Charges', 
            'order Total',

        ])

        for order in o_items:

            writer.writerow([
                order.id,
                order.order_date,
                order.get_status_display(),
                order.user.first_name if order.user else None ,
                order.email,
                len(order.order_items.all()),
                order.transaction_id,
                order.vendor_title,
                order.payment_method,
                order.delivery_option_title,
                order.shipping_charges,
                order.order_total,

            ])


    return response

# @attr.s
# class DeliveryOption(object):
#     delivery_option = attr.ib(default=None)
#     title = attr.ib(default=None)
#     percent = attr.ib(default=0.0)
#     charges = attr.ib(default=0.0)
# def make_order_object(formset):
#     order_list = []
#     order_detail = collections.defaultdict(list)
#     order_items_list = []
#     for f in formset:
#         data_dict = f.cleaned_data
#         print(data_dict.get('vendor_product_id'), data_dict.get('vendor_product_name'))
#         if not data_dict.get('delete_item'):
#             order_detail[data_dict.get('vendor_name')].append(
#                 {
#                  'vendor_product_name' : data_dict.get('vendor_product_name'),
#                  'vendor_product_id' : data_dict.get('vendor_product_id'),
#                  'quantity' : data_dict.get('quantity'),
#                  'delete_item' : data_dict.get('delete_item'),
#                 })

#     # for vendor_name, order_item in order_detail.items():
#     #     for item in order_item:
#     #         if item:
#     #             if item.get('delete_item') == True:
#     #                 order_item.remove(item)

#     return order_list

# @attr.s
# class OrderEdit(object):
#     original_order_id=attr.ib()
#     original_order_value = attr.ib(default=0.0)
#     grand_total_amount = attr.ib(default=0.0)
#     new_order_value = attr.ib(default=0.0)
#     diff_amount = attr.ib(default=0.0)

# # OrderItem
# @attr.s
# class OrderItemPOPO(object):
#     vendor_product_name = attr.ib()
#     vendor_product_id = attr.ib()
#     product_item = attr.ib()
#     amount = attr.ib()
#     quantity = attr.ib()
#     price = attr.ib()
#     dicount_percent = attr.ib()
#     discount_price = attr.ib()
#     total_tax_amount = attr.ib()
#     total_price = attr.ib()
#     delete_item = attr.ib(default=False)
#     vendor_name = attr.ib(default=None)
#     vendor_id = attr.ib(default=None)
#     tax_class_list = attr.ib(default=attr.Factory(list))

# # Order
# @attr.s
# class OrderPOPO(object):
#     order_id = attr.ib()
#     vendor_id = attr.ib()
#     vendor_name = attr.ib()
#     shipping_charges = attr.ib(default=0.0)
#     coupon_discount_amount = attr.ib(default=0.0)
#     entry_tax_amount = attr.ib(default=0.0)
#     cash_on_delivery_charges = attr.ib(default=0.0)
#     availed_credit_amount = attr.ib(default=0.0)
#     balance_payable_by_payment_method = attr.ib(default=0.0)
#     order_total = attr.ib(default=0.0)
#     order_edit = attr.ib(default=None)#refers OrderEdit class
#     order_items = attr.ib(default=attr.Factory(list))#refers OrderItem class

# #TaxClass

# @attr.s
# class TaxClass(object):
#     # tax_percent = attr.ib()
#     tax_class_title = attr.ib()
#     tax_amount = attr.ib()

# @attr.s
# class DeliveryOption(object):
#     delivery_option = attr.ib(default=None)
#     title = attr.ib(default=None)
#     percent = attr.ib(default=0.0)
#     charges = attr.ib(default=0.0)

# # order_edit.py
# def edit_order(request, order_id, template_name='vendor_order_edit.html'):
#     if not (request.user.is_authenticated and request.user.is_superuser == True):
#         return render(request, '404.html')

#     order = get_object_or_404(Order.objects.select_related(), pk=order_id)

#     original_order_value = order.order_total

#     delivery_option_data = None
#     if order.delivery_option:
#         delivery_option_data  = DeliveryOption(
#             delivery_option = order.delivery_option,
#             title = order.delivery_option_title,
#             percent = order.delivery_option_percent,
#             charges = order.delivery_option_charges,
#             )

#     if request.method == 'POST':

#         # if request.method == 'POST' and request.is_ajax:

#         #     print("asdf", "y ajax",request.is_ajax)

#         # else:
#         #     print("just post")


# # order_edit.py
# def edit_order(request, order_id, template_name='vendor_order_edit.html'):
#     if not (request.user.is_authenticated and request.user.is_superuser == True):
#         return render(request, '404.html')

#     order = get_object_or_404(Order.objects.select_related(), pk=order_id)

#     original_order_value = order.order_total

#     order_items_qs = OrderItem.objects.filter(order= order)

#     delivery_option_data = None
#     if order.delivery_option:
#         delivery_option_data  = DeliveryOption(
#             delivery_option = order.delivery_option,
#             title = order.delivery_option_title,
#             percent = order.delivery_option_percent,
#             charges = order.delivery_option_charges,
#             )


#     if request.method == 'POST':

#         # if request.method == 'POST' and request.is_ajax:

#         #     print("asdf", "y ajax",request.is_ajax)


#         # else:
#         #     print("just post")

#         print("request.is_ajax()",request.is_ajax())

#         if request.is_ajax():
#             print("cvbn")
#             try:
#                 form = OrderForm(request.POST)
#                 formset = OrderItemFormset(request.POST)
#                 order_detail = collections.defaultdict(list)
#                 order_items_list = []
#                 # check whether it's valid:

#                 if form.is_valid() and formset.is_valid():
#                     initial_order = {
#                         'email' : form.cleaned_data.get('email'),
#                         'phone' : form.cleaned_data.get('phone'),
#                         'shipping_name' : form.cleaned_data.get('shipping_name'),
#                         'shipping_address_1' : form.cleaned_data.get('shipping_address_1'),
#                         'shipping_address_2' : form.cleaned_data.get('shipping_address_2'),
#                         'shipping_city_name' : form.cleaned_data.get('shipping_city_name'),
#                         'shipping_state' : form.cleaned_data.get('shipping_state'),
#                         'shipping_country' : form.cleaned_data.get('shipping_country'),
#                         'shipping_zip' : form.cleaned_data.get('shipping_zip'),
#                         'billing_name' : form.cleaned_data.get('billing_name'),
#                         'billing_address_1' : form.cleaned_data.get('billing_address_1'),
#                         'billing_address_2' : form.cleaned_data.get('billing_address_2'),
#                         'billing_city_name' : form.cleaned_data.get('billing_city_name'),
#                         'billing_state' : form.cleaned_data.get('billing_state'),
#                         'billing_country' : form.cleaned_data.get('billing_country'),
#                         'billing_zip' : form.cleaned_data.get('billing_zip'),
#                         'billing_address_same_as_shipping_address' : form.cleaned_data.get('billing_address_same_as_shipping_address') ,
#                         }

#                     for f in formset:
#                         data_dict = f.cleaned_data
#                         if not data_dict.get('delete_item'):
#                             vendor_product_id =  data_dict.get('vendor_product_id')
#                             if vendor_product_id :
#                                 vendor_product  = VendorProduct.objects.get(id=vendor_product_id, )
#                                 order_detail[vendor_product.vendor.title].append(
#                                     {
#                                      'vendor_product_name' : data_dict.get('vendor_product_name'),
#                                      'vendor_product_id' : data_dict.get('vendor_product_id'),
#                                      'quantity' : data_dict.get('quantity'),
#                                      'delete_item' : data_dict.get('delete_item'),
#                                     })

#                     initial_order_items = []

#                     for vendor_name, order_item in order_detail.items():

#                         for item in order_item:
#                             o_id = item.get('vendor_product_id')

#                             vendor_product = VendorProduct.objects.get(id=o_id)

#                             tmp_dict = {'vendor_product_name' : item.get('vendor_product_name'),
#                             'vendor_product_id' :vendor_product.id,
#                             'quantity' : item.get('quantity'),
#                             'delete_iteme' : item.get('delete_item'),

#                             }
#                             initial_order_items.append(tmp_dict)

#                     order_edit = make_updated_order_edit_object(order_detail, order, delivery_option_data)


#                     form = OrderForm(initial=initial_order)
#                     formset = OrderItemFormset(initial=initial_order_items ,)
#                     formset.extra = 1
#                     context = {'form': form, 'formset': formset, 'order':order, 'order_edit_data':order_edit, }
#                     tmpl_name = 'dashboard/order_edit_partial_form.html'
#                     return render(request, tmpl_name, context)
#                 else:
#                     print(form.errors)
#                     print(formset.non_form_errors())
#                     print(formset.errors)
#                     context = {'form': form, 'formset': formset, 'order':order, 'order_edit_data':None, }
#                     tmpl_name = 'dashboard/order_edit_partial_form.html'
#                     return render(request, tmpl_name, context)
#             except Exception as e:
#                 import traceback; traceback.print_exc();
#                 print(e)
#         else:
#             order_detail = collections.defaultdict(list)

#             form = OrderForm(request.POST)


#             formset = OrderItemFormset(request.POST)

#             if form.is_valid() and formset.is_valid():
#                 address_data={
#                 'email':  form.cleaned_data.get('email'),
#                 'phone':  form.cleaned_data.get('phone'),
#                 'shipping_name':  form.cleaned_data.get('shipping_name'),
#                 'shipping_address_1':  form.cleaned_data.get('shipping_address_1'),
#                 'shipping_address_2':  form.cleaned_data.get('shipping_address_2'),
#                 'shipping_city_name':  form.cleaned_data.get('shipping_city_name'),
#                 'shipping_state':  form.cleaned_data.get('shipping_state'),
#                 'shipping_country':  form.cleaned_data.get('shipping_country'),
#                 'shipping_zip':  form.cleaned_data.get('shipping_zip'),
#                 'billing_name':  form.cleaned_data.get('billing_name'),
#                 'billing_address_1':  form.cleaned_data.get('billing_address_1'),
#                 'billing_address_2':  form.cleaned_data.get('billing_address_2'),
#                 'billing_city_name':  form.cleaned_data.get('billing_city_name'),
#                 'billing_state':  form.cleaned_data.get('billing_state'),
#                 'billing_country':  form.cleaned_data.get('billing_country'),
#                 'billing_zip':  form.cleaned_data.get('billing_zip'),
#                 'billing_address_same_as_shipping_address':  form.cleaned_data.get('billing_address_same_as_shipping_address'),
#                 }
#                 coupon_code = form.cleaned_data.get('coupon_code')
#                 comments  = form.cleaned_data.get('comments')

#                 comments_data= {
#                 'comments' : comments if comments else None,
#                 'coupon_code' : coupon_code if coupon_code else None,
#                 }
#                 for f in formset:
#                     data_dict = f.cleaned_data
#                     # if not data_dict.get('delete_item'):
#                     vendor_product_id =  data_dict.get('vendor_product_id')
#                     if vendor_product_id:
#                         vendor_product = VendorProduct.objects.get(id=vendor_product_id)
#                         order_detail[vendor_product.vendor.title].append(
#                             {
#                              'vendor_product_name' : data_dict.get('vendor_product_name'),
#                              'vendor_product_id' : data_dict.get('vendor_product_id'),
#                              'quantity' : data_dict.get('quantity'),
#                              'delete_item' : data_dict.get('delete_item'),
#                             })
#                 order_edit_data = make_updated_order_edit_object(order_detail, order, delivery_option_data)

#                 persist_data(request, order_edit_data, order, address_data, comments_data)

#                 # form.save()
#                 # print("Not Ajax")
#                 success_url = reverse('admin_order_detail', kwargs={'vendor_slug': order.vendor.slug, 'order_id' : order.id})

#                 return HttpResponseRedirect(success_url)

#     #if GET or other methods
#     else:

#         initial_order_items = []
#         for oi in  order_items_qs:
#             sgst_title = None
#             tmp_dict = {'vendor_product_name' : oi.vendor_product.get_title(),
#                         'vendor_product_id' : oi.vendor_product.id,
#                         'quantity' : oi.quantity,
#                         }
#             initial_order_items.append(tmp_dict)

#         initial_order = {
#         'email' : order.email,
#         'phone' : order.phone,
#         'shipping_name' : order.shipping_name,
#         'shipping_address_1' : order.shipping_address_1,
#         'shipping_address_2' : order.shipping_address_2,
#         'shipping_city_name' : order.shipping_city_name,
#         'shipping_state' : order.shipping_state,
#         'shipping_country' : order.shipping_country,
#         'shipping_zip' : order.shipping_zip,
#         'billing_name' : order.billing_name,
#         'billing_address_1' : order.billing_address_1,
#         'billing_address_2' : order.billing_address_2,
#         'billing_city_name' : order.billing_city_name,
#         'billing_state' : order.billing_state,
#         'billing_country' : order.billing_country,
#         'billing_zip' : order.billing_zip,
#         'billing_address_same_as_shipping_address' : True if order.shipping_name==order.billing_name else False,
#         }

#         form = OrderForm(initial=initial_order)
#         formset = OrderItemFormset(initial=initial_order_items, )
#         formset.extra = 1

#         order_edit_data = make_initial_order_edit_obj(order, order_items_qs)
#         context ={'form': form, 'formset': formset, 'order':order, 'order_edit_data':order_edit_data, }
#         return render(request, template_name, context)

#     form = OrderForm()
#     formset = OrderItemFormset()
#     context= {'form': form, 'formset': formset, 'order':order, }
#     return render(request, template_name, context)


# def autocomplete(request):
#     if request.is_ajax():
#         q=request.GET.get('search')
#         # print(request.GET.get('search'))
#         queryset = VendorProduct.objects.filter(vendor__status='approved',product__title__icontains=q).select_related('product').select_related('vendor')
#         vps = list(queryset[:100])
#         vp_ids=[]
#         for vp in vps:
#             vp_ids.append(vp.id)
#         stock_qs=ProductStockSummary.objects.filter(vendor_product_id__in=vp_ids, quantity__gt=0)
#         stock_dict={}
#         for st in stock_qs:
#             stock_dict[st.vendor_product_id]=True
#         result_list = []
#         for vp in vps:
#             if stock_dict.get(vp.id,None):
#                 result_list.append({"label":vp.get_title(), "id":vp.id})
#         data = {
#             'result_list': result_list,
#         }
#         # print("data is",data)
#         return JsonResponse(data)

# def persist_data(request, order_edit_data, order, address_data, comments_data):
#     original_order = order
#     # order = None
#     order_list = []
#     order_items =[]
#     # for ordr in order_edit_data.orders:
#     #     print(ordr.vendor.id)
#     #     for ordit in  ordr.order_items:
#     #         print(ordit.vendor_product.product.title)

#     # print()
#     with transaction.atomic():

#         for ordr in order_edit_data.orders:
#             # print(ordr.vendor.id, original_order.vendor.id)
#             if ordr.vendor.id == original_order.vendor.id:
#                 original_order.email = address_data.get('email')
#                 original_order.phone = address_data.get('phone')
#                 original_order.shipping_name = address_data.get('shipping_name')
#                 original_order.shipping_address_1 = address_data.get('shipping_address_1')
#                 original_order.shipping_address_2 = address_data.get('shipping_address_2')
#                 original_order.shipping_city = address_data.get('shipping_city')
#                 original_order.shipping_city_name = address_data.get('shipping_city_name')
#                 # original_order.shipping_state_name = address_data.get('shipping_state_name')
#                 shipping_state = StateProvince.objects.get(iso_code=address_data.get('shipping_state'))

#                 original_order.shipping_state = shipping_state

#                 original_order.shipping_state_name = address_data.get('shipping_state')
#                 original_order.shipping_country = address_data.get('shipping_country')
#                 original_order.shipping_zip = address_data.get('shipping_zip')
#                 original_order.billing_name = address_data.get('billing_name')
#                 original_order.billing_address_1 = address_data.get('billing_address_1')
#                 original_order.billing_address_2 = address_data.get('billing_address_2')
#                 original_order.billing_city = address_data.get('billing_city')
#                 original_order.billing_city_name = address_data.get('billing_city_name')
#                 billing_state = StateProvince.objects.get(iso_code=address_data.get('billing_state'))
#                 address_data.get('billing_state')
#                 original_order.billing_state = billing_state


#                 original_order.billing_state_name = address_data.get('billing_state')
#                 original_order.billing_country = address_data.get('billing_country')
#                 original_order.billing_zip = address_data.get('billing_zip')
#                 # order.order_date

#                 original_order.shipping_charges = ordr.shipping_charges
#                 # order.shipping_charges = cart.shipping_charges
#                 original_order.shipping_charges_slab_to_gms = ordr.shipping_charge.to_grams
#                 original_order.shipping_charges_slab_from_gms = ordr.shipping_charge.from_grams
#                 original_order.shipping_charges_slab_from_price = ordr.shipping_charge.from_price
#                 original_order.shipping_charges_slab_to_price = ordr.shipping_charge.to_price
#                 original_order.shipping_charge_type = ordr.shipping_charge.shipping_charge_type


#                 # balance amt if any paid by one for the payment methods
#                 original_order.balance_payable_by_payment_method = ordr.balance_payable_by_payment_method

#                 # final total
#                 original_order.order_total = ordr.order_total

#                 # update cash on delivery details , if payment method  chosen is cash_on_delivery
#                 if original_order.order_total < ordr.order_total:
#                     original_order.payment_method = Order.CASH_ON_DELIVERY

#                 if original_order.payment_method == Order.CASH_ON_DELIVERY and ordr.balance_payable_by_payment_method > 0:
#                     # order.cash_on_delivery_percent = ordr.cash_on_delivery_percent
#                     original_order.cash_on_delivery_charges = ordr.cash_on_delivery_charges
#                 else:
#                     original_order.cash_on_delivery_charges = decimal.Decimal(0)
#                     original_order.cash_on_delivery_percent = decimal.Decimal(0)

#                 # attach order to vendor
#                 # update vendor info*******************
#                 original_order.vendor_id = ordr.vendor_id
#                 original_order.vendor_title = ordr.vendor.title
#                 original_order.vendor_state_id = ordr.vendor.state_id

#                 original_order.vendor_addressline1 = ordr.vendor.addressline1
#                 original_order.vendor_addressline2 = ordr.vendor.addressline2
#                 original_order.vendor_city = ordr.vendor.city
#                 original_order.vendor_zipcode = ordr.vendor.zipcode
#                 original_order.vendor_tin = ordr.vendor.tin
#                 original_order.vendor_tan = ordr.vendor.tan
#                 original_order.vendor_cst = ordr.vendor.cst
#                 original_order.vendor_gst_registration_no = ordr.vendor.gst_registration_no
#                 # *****************************************

#                 # update delivery option
#                 # delivery_option = form_dict.get('delivery_option', None)
#                 if original_order.delivery_option:
#                     original_order.delivery_option = original_order.delivery_option

#                 else:
#                     original_order.delivery_option = None

#                 # update coupon details ****
#                 if ordr.coupon:
#                     original_order.coupon_code = ordr.coupon.coupon_code
#                     original_order.coupon = ordr.coupon
#                     original_order.coupon_discount_percent = ordr.coupon.discount_percent
#                     original_order.coupon_discount_amount = ordr.coupon_discount_amount
#                     original_order.coupon_discount_type = ordr.coupon.discount_type
#                     original_order.coupon_applicable_total = ordr.coupon_applicable_total

#                 # original_order.transaction_id = transaction_id
#                 # order.ip_address = request.META.get('REMOTE_ADDR')
#                 original_order.user = None
#                 if request.user.is_authenticated:
#                     original_order.user = request.user

#                 original_order.status = original_order.SUBMITTED

#                 original_order.save()
#                 order_list.append(original_order)

#                 if ordr.coupon:
#                     CouponUser.objects.create(coupon=ordr.coupon,
# user=request.user, redeemed_on=timezone.now(),
# order_id=original_order.id)


#                 if original_order.pk:

#                     oi_list_qs = OrderItem.objects.filter(order=original_order)
#                     oi_list = list(oi_list_qs)
#                     oi_prod_list = [oi.vendor_product for oi in ordr.order_items]

#                     for ovp in oi_list:
#                         if ovp.vendor_product not in oi_prod_list:
#                             ovp.delete()


#                     for ord_it in ordr.order_items:

#                         try:
#                             oi = OrderItem.objects.get(order=original_order, vendor_product=ord_it.vendor_product)
#                             if ord_it.delete_item:
#                                 oi.delete()
#                             else:
#                                 oi.title =ord_it.vendor_product.product.title
#                                 oi.vendor_product =ord_it.vendor_product
#                                 oi.quantity =ord_it.quantity
#                                 oi.price_excl_tax =ord_it.vendor_product.get_price_incl_tax()
#                                 oi.discount_percent =ord_it.discount_percent
#                                 oi.discounted_price =ord_it.discount_price
#                                 # oi.order = original_order
#                                 # for tx in ord_it.tax_class_list:
#                                 #     oi.tax_class = None
#                                 #     oi.tax_class_title = None
#                                 #     oi.tax_class_percent = decimal.Decimal(0)

#                                 oi.price =ord_it.price

#                                 oi.tax_amount =ord_it.total_tax_amount
#                                 oi.item_total =ord_it.total_price

#                                 # print( oi.title)
#                                 oi.save()

#                         except OrderItem.DoesNotExist:
#                             oi = OrderItem()
#                             oi.title =ord_it.vendor_product.product.title
#                             oi.vendor_product =ord_it.vendor_product
#                             oi.quantity =ord_it.quantity
#                             oi.price_excl_tax =ord_it.vendor_product.get_price_incl_tax()
#                             oi.discount_percent =ord_it.discount_percent
#                             oi.discounted_price =ord_it.discount_price
#                             oi.order = original_order

#                             oi.tax_class = None
#                             oi.tax_class_title = None
#                             oi.tax_class_percent = decimal.Decimal(0)

#                             oi.price =ord_it.price
#                             oi.tax_amount =ord_it.total_tax_amount
#                             oi.item_total =ord_it.total_price
#                             oi.save()

#                         order_item_taxes = oi.order_item_taxes.all()


#                         for oit in order_item_taxes:
#                             # if oit.tax_class not in eoit:
#                             oit.delete()
#                         if not ord_it.delete_item:
#                             for tx in  ord_it.tax_class_list:
#                                 OrderItemTax.objects.create(order_item=oi, tax_class=tx.tax_class, tax_amount=tx.tax_amount,
#                                                                       tax_class_title=tx.tax_class.get_tax_class_title(),
#                                                           tax_class_percent=tx.tax_class.get_tax_percent())


#             else:
#             # import pdb; pdb.set_trace()
#             # create a order instance and update from cart
#                 order = Order()

#                 order.email = address_data.get('email')
#                 order.phone = address_data.get('phone')
#                 order.shipping_name = address_data.get('shipping_name')
#                 order.shipping_address_1 = address_data.get('shipping_address_1')
#                 order.shipping_address_2 = address_data.get('shipping_address_2')
#                 order.shipping_city = address_data.get('shipping_city')
#                 order.shipping_city_name = address_data.get('shipping_city_name')
#                 # order.shipping_state_name = address_data.get('shipping_state_name')
#                 shipping_state = StateProvince.objects.get(iso_code=address_data.get('shipping_state'))

#                 order.shipping_state = shipping_state

#                 order.shipping_state_name = address_data.get('shipping_state')
#                 order.shipping_country = address_data.get('shipping_country')
#                 order.shipping_zip = address_data.get('shipping_zip')
#                 order.billing_name = address_data.get('billing_name')
#                 order.billing_address_1 = address_data.get('billing_address_1')
#                 order.billing_address_2 = address_data.get('billing_address_2')
#                 order.billing_city = address_data.get('billing_city')
#                 order.billing_city_name = address_data.get('billing_city_name')
#                 billing_state = StateProvince.objects.get(iso_code=address_data.get('billing_state'))
#                 order.billing_state = billing_state

#                 order.billing_state_name = address_data.get('billing_state')
#                 order.billing_country = address_data.get('billing_country')
#                 order.billing_zip = address_data.get('billing_zip')

#                 # print form_dict

#                 # checkout_form = CheckoutForm(form_dict, instance=order)

#                 # if not checkout_form.is_valid():
#                     # logger.error(checkout_form.errors)
#                     # raise Exception("error")
#                 # order = checkout_form.save(commit=False)

#                 # update shipping charges
#                 order.shipping_charges = ordr.shipping_charges
#                 order.shipping_charges_slab_to_gms = ordr.shipping_charge.to_grams
#                 order.shipping_charges_slab_from_gms = ordr.shipping_charge.from_grams
#                 order.shipping_charges_slab_from_price = ordr.shipping_charge.from_price
#                 order.shipping_charges_slab_to_price = ordr.shipping_charge.to_price
#                 order.shipping_charge_type = ordr.shipping_charge.shipping_charge_type


#                 # balance amt if any paid by one for the payment methods
#                 order.balance_payable_by_payment_method = ordr.balance_payable_by_payment_method

#                 # final total
#                 order.order_total = ordr.order_total

#                 # update cash on delivery details , if payment method  chosen is cash_on_delivery
#                 order.payment_method = Order.CASH_ON_DELIVERY
#                 if original_order.payment_method == Order.CASH_ON_DELIVERY and ordr.balance_payable_by_payment_method > 0:
#                     # order.cash_on_delivery_percent = ordr.cash_on_delivery_percent
#                     order.cash_on_delivery_charges = ordr.cash_on_delivery_charges
#                 else:
#                     order.cash_on_delivery_charges = decimal.Decimal(0)
#                     order.cash_on_delivery_percent = decimal.Decimal(0)

#                 # attach order to vendor
#                 # update vendor info*******************
#                 order.vendor_id = ordr.vendor_id
#                 order.vendor_title = ordr.vendor.title
#                 order.vendor_state_id = ordr.vendor.state_id

#                 order.vendor_addressline1 = ordr.vendor.addressline1
#                 order.vendor_addressline2 = ordr.vendor.addressline2
#                 order.vendor_city = ordr.vendor.city
#                 order.vendor_zipcode = ordr.vendor.zipcode
#                 order.vendor_tin = ordr.vendor.tin
#                 order.vendor_tan = ordr.vendor.tan
#                 order.vendor_cst = ordr.vendor.cst
#                 order.vendor_gst_registration_no = ordr.vendor.gst_registration_no
#                 # *****************************************

#                 # update delivery option
#                 # delivery_option = form_dict.get('delivery_option', None)
#                 if original_order.delivery_option:
#                     order.delivery_option = original_order.delivery_option
#                     # order.delivery_option_percent = original_order.delivery_option.percent
#                     # order.delivery_option_title = original_order.delivery_option.title
#                     # order.delivery_option_charges = decimal.Decimal(0)
#                 else:
#                     # elif delivery_option == '-1':
#                     order.delivery_option = None
#                     order.delivery_option_percent = decimal.Decimal(0)
#                     order.delivery_option_title = None
#                     order.delivery_option_charges = decimal.Decimal(0)


#                 # update coupon details ****
#                 if ordr.coupon:
#                     order.coupon_code = ordr.coupon.coupon_code
#                     order.coupon = ordr.coupon
#                     order.coupon_discount_percent = ordr.coupon.discount_percent
#                     order.coupon_discount_amount = ordr.coupon_discount_amount
#                     order.coupon_discount_type = ordr.coupon.discount_type
#                     order.coupon_applicable_total = ordr.coupon_applicable_total

#                 # order.transaction_id = transaction_id
#                 order.ip_address = request.META.get('REMOTE_ADDR')
#                 order.user = None
#                 if request.user.is_authenticated:
#                     order.user = request.user

#                 order.status = Order.SUBMITTED


#                 # # attach order to vendor
#                 order.vendor_id = ordr.vendor_id
#                 order.save()
#                 order_list.append(order)

#                 if ordr.coupon:
#                     CouponUser.objects.create(coupon=ordr.coupon,
# user=request.user, redeemed_on=timezone.now(), order_id=order.id)

#                 # order item fields ************
#                 # =============
#                 # u'id',
#                 # 'created',
#                 # 'modified',
#                 # 'title',
#                 # 'vendor_product',
#                 # 'quantity',
#                 # 'price_excl_tax',
#                 # 'discount_percent',
#                 # 'discounted_price',
#                 # 'order',
#                 # 'tax_class',
#                 # 'tax_class_title',
#                 # 'tax_class_percent',
#                 # 'weight_in_grams',
#                 # 'tax_amount',
#                 # 'item_total',

#                 # if the order save succeeded
#                 if order.pk:

#                     for ord_it in ordr.order_items:
#                         if not ord_it.delete_item:

#                             # create order item for each cart item
#                             oi = OrderItem()
#                             oi.title = ord_it.vendor_product.product.title
#                             oi.vendor_product = ord_it.vendor_product
#                             oi.quantity = ord_it.quantity
#                             oi.price_excl_tax = ord_it.vendor_product.get_price_incl_tax()
#                             oi.discount_percent = ord_it.discount_percent
#                             oi.discounted_price = ord_it.discount_price
#                             oi.order = order

#                             oi.tax_class = None
#                             oi.tax_class_title = None
#                             oi.tax_class_percent = decimal.Decimal(0)
#                             # oi.tax_class = ord_it.get_tax_class()
#                             # oi.tax_class_title = ord_it.get_tax_class_title()
#                             # oi.tax_class_percent = ord_it.get_tax_percent()
#                             oi.price = ord_it.price

#                             oi.tax_amount = ord_it.total_tax_amount
#                             oi.item_total = ord_it.total_price


#                             # oi.weight_in_grams = ord_it.get_weight_in_grams()
#                             # oi.total_weight_in_grams = ord_it.get_total_weight_in_grams()

#                             # oi.universal_product_sku = ord_it.get_universal_product_sku()
#                             # oi.vendor_sku = ord_it.get_vendor_sku()

#                             # oi.hsn_code = ord_it.get_hsn_code()
#                             # oi.hsn_code_title = ord_it.get_hsn_code_title()

#                             oi.save()


#                             for tx in  ord_it.tax_class_list:
#                                 OrderItemTax.objects.create(order_item=oi, tax_class=tx.tax_class, tax_amount=tx.tax_amount,
#                                                                       tax_class_title=tx.tax_class.get_tax_class_title(),
#                                                               tax_class_percent=tx.tax_class.get_tax_percent())

#         order_edit_insta  = OrderEdit.objects.create(order=original_order,
#                                 comments=comments_data.get('comments'),
#                                 coupon_code=comments_data.get('coupon_code'),
#                                 original_order_value=order_edit_data.order_edit.original_order_value,
#                                 new_order_value = order_edit_data.order_edit.new_order_value,
#                                 diff_amount = order_edit_data.order_edit.diff_amount,
#                                 )

#         for order in order_list:
#             OrderEditDetail.objects.create(order_edit=order_edit_insta,
#                                 order=order,
#                                 order_value =order.order_total )

# def updated_order_list(request, vendor_slug,
# template_name='updated_order_list.html'):

#     object_list = None
#     object_list = OrderEdit.objects.filter(order__vendor__slug=vendor_slug).select_related('order').order_by('modified')
#     context = {
#         'vendor_slug': vendor_slug,
#         'object_list': object_list,
#         'object_name': 'Order',
#     }
#     return render(request, template_name, context)

# def updated_order_detail(request, order_edit_id, template_name='updated_order_detail.html'):
#     object_list = None
#     object_list = OrderEditDetail.objects.filter(order_edit__id=order_edit_id).select_related('order')
#     context = {
#         'order_edit_id': order_edit_id,
#         'object_list': object_list,
#         'object_name': 'Order Details',
#     }
#     return render(request, template_name, context)

#         if request.is_ajax():
#             print("cvbn")
#             try:
#                 form = OrderForm(request.POST)
#                 formset = OrderItemFormset(request.POST)
#                 order_detail = collections.defaultdict(list)
#                 order_items_list = []
#                 # check whether it's valid:

#                 if form.is_valid() and formset.is_valid():
#                     initial_order = {
#                         'email' : form.cleaned_data.get('email'),
#                         'phone' : form.cleaned_data.get('phone'),
#                         'shipping_name' : form.cleaned_data.get('shipping_name'),
#                         'shipping_address_1' : form.cleaned_data.get('shipping_address_1'),
#                         'shipping_address_2' : form.cleaned_data.get('shipping_address_2'),
#                         'shipping_city_name' : form.cleaned_data.get('shipping_city_name'),
#                         'shipping_state' : form.cleaned_data.get('shipping_state'),
#                         'shipping_country' : form.cleaned_data.get('shipping_country'),
#                         'shipping_zip' : form.cleaned_data.get('shipping_zip'),
#                         'billing_name' : form.cleaned_data.get('billing_name'),
#                         'billing_address_1' : form.cleaned_data.get('billing_address_1'),
#                         'billing_address_2' : form.cleaned_data.get('billing_address_2'),
#                         'billing_city_name' : form.cleaned_data.get('billing_city_name'),
#                         'billing_state' : form.cleaned_data.get('billing_state'),
#                         'billing_country' : form.cleaned_data.get('billing_country'),
#                         'billing_zip' : form.cleaned_data.get('billing_zip'),
#                         'billing_address_same_as_shipping_address' : form.cleaned_data.get('billing_address_same_as_shipping_address') ,
#                         }

#                     for f in formset:
#                         data_dict = f.cleaned_data
#                         if not data_dict.get('delete_item'):
#                             vendor_product_id =  data_dict.get('vendor_product_id')
#                             if vendor_product_id :
#                                 vendor_product  = VendorProduct.objects.get(id=vendor_product_id, )
#                                 order_detail[vendor_product.vendor.title].append(
#                                     {
#                                      'vendor_product_name' : data_dict.get('vendor_product_name'),
#                                      'vendor_product_id' : data_dict.get('vendor_product_id'),
#                                      'quantity' : data_dict.get('quantity'),
#                                      'delete_item' : data_dict.get('delete_item'),
#                                     })

#                     initial_order_items = []

#                     for vendor_name, order_item in order_detail.items():

#                         for item in order_item:
#                             o_id = item.get('vendor_product_id')

#                             vendor_product = VendorProduct.objects.get(id=o_id)

#                             tmp_dict = {'vendor_product_name' : item.get('vendor_product_name'),
#                             'vendor_product_id' :vendor_product.id,
#                             'quantity' : item.get('quantity'),
#                             'delete_iteme' : item.get('delete_item'),

#                             }
#                             initial_order_items.append(tmp_dict)

#                     order_edit = make_updated_order_edit_object(order_detail, order, delivery_option_data)

#                     form = OrderForm(initial=initial_order)
#                     formset = OrderItemFormset(initial=initial_order_items ,)
#                     formset.extra = 1
#                     context = {'form': form, 'formset': formset, 'order':order, 'order_edit_data':order_edit, }
#                     tmpl_name = 'dashboard/order_edit_partial_form.html'
#                     return render(request, tmpl_name, context)
#                 else:
#                     print(form.errors)
#                     print(formset.non_form_errors())
#                     print(formset.errors)
#                     context = {'form': form, 'formset': formset, 'order':order, 'order_edit_data':None, }
#                     tmpl_name = 'dashboard/order_edit_partial_form.html'
#                     return render(request, tmpl_name, context)
#             except Exception as e:
#                 import traceback; traceback.print_exc();
#                 print(e)
#         else:
#             order_detail = collections.defaultdict(list)

#             form = OrderForm(request.POST)

#             formset = OrderItemFormset(request.POST)

#             if form.is_valid() and formset.is_valid():
#                 address_data={
#                 'email':  form.cleaned_data.get('email'),
#                 'phone':  form.cleaned_data.get('phone'),
#                 'shipping_name':  form.cleaned_data.get('shipping_name'),
#                 'shipping_address_1':  form.cleaned_data.get('shipping_address_1'),
#                 'shipping_address_2':  form.cleaned_data.get('shipping_address_2'),
#                 'shipping_city_name':  form.cleaned_data.get('shipping_city_name'),
#                 'shipping_state':  form.cleaned_data.get('shipping_state'),
#                 'shipping_country':  form.cleaned_data.get('shipping_country'),
#                 'shipping_zip':  form.cleaned_data.get('shipping_zip'),
#                 'billing_name':  form.cleaned_data.get('billing_name'),
#                 'billing_address_1':  form.cleaned_data.get('billing_address_1'),
#                 'billing_address_2':  form.cleaned_data.get('billing_address_2'),
#                 'billing_city_name':  form.cleaned_data.get('billing_city_name'),
#                 'billing_state':  form.cleaned_data.get('billing_state'),
#                 'billing_country':  form.cleaned_data.get('billing_country'),
#                 'billing_zip':  form.cleaned_data.get('billing_zip'),
#                 'billing_address_same_as_shipping_address':  form.cleaned_data.get('billing_address_same_as_shipping_address'),
#                 }
#                 coupon_code = form.cleaned_data.get('coupon_code')
#                 comments  = form.cleaned_data.get('comments')

#                 comments_data= {
#                 'comments' : comments if comments else None,
#                 'coupon_code' : coupon_code if coupon_code else None,
#                 }
#                 for f in formset:
#                     data_dict = f.cleaned_data
#                     # if not data_dict.get('delete_item'):
#                     vendor_product_id =  data_dict.get('vendor_product_id')
#                     if vendor_product_id:
#                         vendor_product = VendorProduct.objects.get(id=vendor_product_id)
#                         order_detail[vendor_product.vendor.title].append(
#                             {
#                              'vendor_product_name' : data_dict.get('vendor_product_name'),
#                              'vendor_product_id' : data_dict.get('vendor_product_id'),
#                              'quantity' : data_dict.get('quantity'),
#                              'delete_item' : data_dict.get('delete_item'),
#                             })
#                 order_edit_data = make_updated_order_edit_object(order_detail, order, delivery_option_data)

#                 ord_edt_instance=persist_data(request, order_edit_data, order, address_data, comments_data)

#                 # form.save()
#                 # print("Not Ajax")
#                 # success_url = reverse('admin_order_detail', kwargs={'vendor_slug': order.vendor.slug, 'order_id' : order.id})
#                 success_url = reverse('updated_order_detail', kwargs={ 'order_edit_id' : ord_edt_instance.id})

#                 return HttpResponseRedirect(success_url)

#     #if GET or other methods
#     else:

#         initial_order_items = []
#         for oi in  order_items_qs:
#             sgst_title = None
#             tmp_dict = {'vendor_product_name' : oi.vendor_product.get_title(),
#                         'vendor_product_id' : oi.vendor_product.id,
#                         'quantity' : oi.quantity,
#                         }
#             initial_order_items.append(tmp_dict)

#         initial_order = {
#         'email' : order.email,
#         'phone' : order.phone,
#         'shipping_name' : order.shipping_name,
#         'shipping_address_1' : order.shipping_address_1,
#         'shipping_address_2' : order.shipping_address_2,
#         'shipping_city_name' : order.shipping_city_name,
#         'shipping_state' : order.shipping_state,
#         'shipping_country' : order.shipping_country,
#         'shipping_zip' : order.shipping_zip,
#         'billing_name' : order.billing_name,
#         'billing_address_1' : order.billing_address_1,
#         'billing_address_2' : order.billing_address_2,
#         'billing_city_name' : order.billing_city_name,
#         'billing_state' : order.billing_state,
#         'billing_country' : order.billing_country,
#         'billing_zip' : order.billing_zip,
#         'billing_address_same_as_shipping_address' : True if order.shipping_name==order.billing_name else False,
#         }

#         form = OrderForm(initial=initial_order)
#         formset = OrderItemFormset(initial=initial_order_items, )
#         formset.extra = 1

#         order_edit_data = make_initial_order_edit_obj(order, order_items_qs)
#         context ={'form': form, 'formset': formset, 'order':order, 'order_edit_data':order_edit_data, }
#         return render(request, template_name, context)

#     form = OrderForm()
#     formset = OrderItemFormset()
#     context= {'form': form, 'formset': formset, 'order':order, }
#     return render(request, template_name, context)

# def autocomplete(request):
#     if request.is_ajax():
#         q=request.GET.get('search')
#         # print(request.GET.get('search'))
#         queryset = VendorProduct.objects.filter(vendor__status='approved',product__title__icontains=q, price_incl_tax__gt=0).select_related('product').select_related('vendor')
#         vps = list(queryset[:100])
#         vp_ids=[]
#         for vp in vps:
#             vp_ids.append(vp.id)
#         stock_qs=ProductStockSummary.objects.filter(vendor_product_id__in=vp_ids, quantity__gt=0)
#         stock_dict={}
#         for st in stock_qs:
#             stock_dict[st.vendor_product_id]=True
#         result_list = []
#         for vp in vps:
#             if stock_dict.get(vp.id,None):
#                 result_list.append({"label":vp.get_title(), "id":vp.id})
#         data = {
#             'result_list': result_list,
#         }
#         # print("data is",data)
#         return JsonResponse(data)

# def persist_data(request, order_edit_data, order, address_data, comments_data):
#     original_order = order
#     # order = None
#     order_list = []
#     order_items =[]
#     # for ordr in order_edit_data.orders:
#     #     print(ordr.vendor.id)
#     #     for ordit in  ordr.order_items:
#     #         print(ordit.vendor_product.product.title)

#     # print()
#     with transaction.atomic():

#         for ordr in order_edit_data.orders:
#             # print(ordr.vendor.id, original_order.vendor.id)
#             if ordr.vendor.id == original_order.vendor.id:
#                 original_order.email = address_data.get('email')
#                 original_order.phone = address_data.get('phone')
#                 original_order.shipping_name = address_data.get('shipping_name')
#                 original_order.shipping_address_1 = address_data.get('shipping_address_1')
#                 original_order.shipping_address_2 = address_data.get('shipping_address_2')
#                 original_order.shipping_city = address_data.get('shipping_city')
#                 original_order.shipping_city_name = address_data.get('shipping_city_name')
#                 # original_order.shipping_state_name = address_data.get('shipping_state_name')
#                 shipping_state = StateProvince.objects.get(iso_code=address_data.get('shipping_state'))

#                 original_order.shipping_state = shipping_state

#                 original_order.shipping_state_name = address_data.get('shipping_state')
#                 original_order.shipping_country = address_data.get('shipping_country')
#                 original_order.shipping_zip = address_data.get('shipping_zip')
#                 original_order.billing_name = address_data.get('billing_name')
#                 original_order.billing_address_1 = address_data.get('billing_address_1')
#                 original_order.billing_address_2 = address_data.get('billing_address_2')
#                 original_order.billing_city = address_data.get('billing_city')
#                 original_order.billing_city_name = address_data.get('billing_city_name')
#                 billing_state = StateProvince.objects.get(iso_code=address_data.get('billing_state'))
#                 address_data.get('billing_state')
#                 original_order.billing_state = billing_state

#                 original_order.billing_state_name = address_data.get('billing_state')
#                 original_order.billing_country = address_data.get('billing_country')
#                 original_order.billing_zip = address_data.get('billing_zip')
#                 # order.order_date

#                 original_order.shipping_charges = ordr.shipping_charges
#                 # order.shipping_charges = cart.shipping_charges
#                 original_order.shipping_charges_slab_to_gms = ordr.shipping_charge.to_grams
#                 original_order.shipping_charges_slab_from_gms = ordr.shipping_charge.from_grams
#                 original_order.shipping_charges_slab_from_price = ordr.shipping_charge.from_price
#                 original_order.shipping_charges_slab_to_price = ordr.shipping_charge.to_price
#                 original_order.shipping_charge_type = ordr.shipping_charge.shipping_charge_type

#                 # balance amt if any paid by one for the payment methods
#                 original_order.balance_payable_by_payment_method = ordr.balance_payable_by_payment_method

#                 # final total
#                 original_order.order_total = ordr.order_total

#                 # update cash on delivery details , if payment method  chosen is cash_on_delivery
#                 if original_order.order_total < ordr.order_total:
#                     original_order.payment_method = Order.CASH_ON_DELIVERY

#                 if original_order.payment_method == Order.CASH_ON_DELIVERY and ordr.balance_payable_by_payment_method > 0:
#                     # order.cash_on_delivery_percent = ordr.cash_on_delivery_percent
#                     original_order.cash_on_delivery_charges = ordr.cash_on_delivery_charges
#                 else:
#                     original_order.cash_on_delivery_charges = decimal.Decimal(0)
#                     original_order.cash_on_delivery_percent = decimal.Decimal(0)

#                 # attach order to vendor
#                 # update vendor info*******************
#                 original_order.vendor_id = ordr.vendor_id
#                 original_order.vendor_title = ordr.vendor.title
#                 original_order.vendor_state_id = ordr.vendor.state_id

#                 original_order.vendor_addressline1 = ordr.vendor.addressline1
#                 original_order.vendor_addressline2 = ordr.vendor.addressline2
#                 original_order.vendor_city = ordr.vendor.city
#                 original_order.vendor_zipcode = ordr.vendor.zipcode
#                 original_order.vendor_tin = ordr.vendor.tin
#                 original_order.vendor_tan = ordr.vendor.tan
#                 original_order.vendor_cst = ordr.vendor.cst
#                 original_order.vendor_gst_registration_no = ordr.vendor.gst_registration_no
#                 # *****************************************

#                 # update delivery option
#                 # delivery_option = form_dict.get('delivery_option', None)
#                 if original_order.delivery_option:
#                     original_order.delivery_option = original_order.delivery_option

#                 else:
#                     original_order.delivery_option = None

#                 # update coupon details ****
#                 if ordr.coupon:
#                     original_order.coupon_code = ordr.coupon.coupon_code
#                     original_order.coupon = ordr.coupon
#                     original_order.coupon_discount_percent = ordr.coupon.discount_percent
#                     original_order.coupon_discount_amount = ordr.coupon_discount_amount
#                     original_order.coupon_discount_type = ordr.coupon.discount_type
#                     original_order.coupon_applicable_total = ordr.coupon_applicable_total

#                 # original_order.transaction_id = transaction_id
#                 # order.ip_address = request.META.get('REMOTE_ADDR')
#                 original_order.user = None
#                 if request.user.is_authenticated:
#                     original_order.user = request.user

#                 original_order.status = original_order.SUBMITTED

#                 original_order.save()
#                 order_list.append(original_order)

#                 if ordr.coupon:
#                     CouponUser.objects.create(coupon=ordr.coupon,
# user=request.user, redeemed_on=timezone.now(),
# order_id=original_order.id)

#                 if original_order.pk:

#                     oi_list_qs = OrderItem.objects.filter(order=original_order)
#                     oi_list = list(oi_list_qs)
#                     oi_prod_list = [oi.vendor_product for oi in ordr.order_items]

#                     for ovp in oi_list:
#                         if ovp.vendor_product not in oi_prod_list:
#                             ovp.delete()

#                     for ord_it in ordr.order_items:

#                         try:
#                             oi = OrderItem.objects.get(order=original_order, vendor_product=ord_it.vendor_product)
#                             if ord_it.delete_item:
#                                 oi.delete()
#                             else:
#                                 oi.title =ord_it.vendor_product.product.title
#                                 oi.vendor_product =ord_it.vendor_product
#                                 oi.quantity =ord_it.quantity
#                                 oi.price_excl_tax =ord_it.vendor_product.get_price_incl_tax()
#                                 oi.discount_percent =ord_it.discount_percent
#                                 oi.discounted_price =ord_it.discount_price
#                                 # oi.order = original_order
#                                 # for tx in ord_it.tax_class_list:
#                                 #     oi.tax_class = None
#                                 #     oi.tax_class_title = None
#                                 #     oi.tax_class_percent = decimal.Decimal(0)

#                                 oi.price =ord_it.price

#                                 oi.tax_amount =ord_it.total_tax_amount
#                                 oi.item_total =ord_it.total_price

#                                 # print( oi.title)
#                                 oi.save()

#                         except OrderItem.DoesNotExist:
#                             oi = OrderItem()
#                             oi.title =ord_it.vendor_product.product.title
#                             oi.vendor_product =ord_it.vendor_product
#                             oi.quantity =ord_it.quantity
#                             oi.price_excl_tax =ord_it.vendor_product.get_price_incl_tax()
#                             oi.discount_percent =ord_it.discount_percent
#                             oi.discounted_price =ord_it.discount_price
#                             oi.order = original_order

#                             oi.tax_class = None
#                             oi.tax_class_title = None
#                             oi.tax_class_percent = decimal.Decimal(0)

#                             oi.price =ord_it.price
#                             oi.tax_amount =ord_it.total_tax_amount
#                             oi.item_total =ord_it.total_price
#                             oi.save()

#                         order_item_taxes = oi.order_item_taxes.all()

#                         for oit in order_item_taxes:
#                             # if oit.tax_class not in eoit:
#                             oit.delete()
#                         if not ord_it.delete_item:
#                             for tx in  ord_it.tax_class_list:
#                                 OrderItemTax.objects.create(order_item=oi, tax_class=tx.tax_class, tax_amount=tx.tax_amount,
#                                                                       tax_class_title=tx.tax_class.get_tax_class_title(),
#                                                           tax_class_percent=tx.tax_class.get_tax_percent())

#             else:
#             # import pdb; pdb.set_trace()
#             # create a order instance and update from cart
#                 order = Order()

#                 order.email = address_data.get('email')
#                 order.phone = address_data.get('phone')
#                 order.shipping_name = address_data.get('shipping_name')
#                 order.shipping_address_1 = address_data.get('shipping_address_1')
#                 order.shipping_address_2 = address_data.get('shipping_address_2')
#                 order.shipping_city = address_data.get('shipping_city')
#                 order.shipping_city_name = address_data.get('shipping_city_name')
#                 # order.shipping_state_name = address_data.get('shipping_state_name')
#                 shipping_state = StateProvince.objects.get(iso_code=address_data.get('shipping_state'))

#                 order.shipping_state = shipping_state

#                 order.shipping_state_name = address_data.get('shipping_state')
#                 order.shipping_country = address_data.get('shipping_country')
#                 order.shipping_zip = address_data.get('shipping_zip')
#                 order.billing_name = address_data.get('billing_name')
#                 order.billing_address_1 = address_data.get('billing_address_1')
#                 order.billing_address_2 = address_data.get('billing_address_2')
#                 order.billing_city = address_data.get('billing_city')
#                 order.billing_city_name = address_data.get('billing_city_name')
#                 billing_state = StateProvince.objects.get(iso_code=address_data.get('billing_state'))
#                 order.billing_state = billing_state

#                 order.billing_state_name = address_data.get('billing_state')
#                 order.billing_country = address_data.get('billing_country')
#                 order.billing_zip = address_data.get('billing_zip')

#                 # print form_dict

#                 # checkout_form = CheckoutForm(form_dict, instance=order)

#                 # if not checkout_form.is_valid():
#                     # logger.error(checkout_form.errors)
#                     # raise Exception("error")
#                 # order = checkout_form.save(commit=False)

#                 # update shipping charges
#                 order.shipping_charges = ordr.shipping_charges
#                 order.shipping_charges_slab_to_gms = ordr.shipping_charge.to_grams
#                 order.shipping_charges_slab_from_gms = ordr.shipping_charge.from_grams
#                 order.shipping_charges_slab_from_price = ordr.shipping_charge.from_price
#                 order.shipping_charges_slab_to_price = ordr.shipping_charge.to_price
#                 order.shipping_charge_type = ordr.shipping_charge.shipping_charge_type

#                 # balance amt if any paid by one for the payment methods
#                 order.balance_payable_by_payment_method = ordr.balance_payable_by_payment_method

#                 # final total
#                 order.order_total = ordr.order_total

#                 # update cash on delivery details , if payment method  chosen is cash_on_delivery
#                 order.payment_method = Order.CASH_ON_DELIVERY
#                 if original_order.payment_method == Order.CASH_ON_DELIVERY and ordr.balance_payable_by_payment_method > 0:
#                     # order.cash_on_delivery_percent = ordr.cash_on_delivery_percent
#                     order.cash_on_delivery_charges = ordr.cash_on_delivery_charges
#                 else:
#                     order.cash_on_delivery_charges = decimal.Decimal(0)
#                     order.cash_on_delivery_percent = decimal.Decimal(0)

#                 # attach order to vendor
#                 # update vendor info*******************
#                 order.vendor_id = ordr.vendor_id
#                 order.vendor_title = ordr.vendor.title
#                 order.vendor_state_id = ordr.vendor.state_id

#                 order.vendor_addressline1 = ordr.vendor.addressline1
#                 order.vendor_addressline2 = ordr.vendor.addressline2
#                 order.vendor_city = ordr.vendor.city
#                 order.vendor_zipcode = ordr.vendor.zipcode
#                 order.vendor_tin = ordr.vendor.tin
#                 order.vendor_tan = ordr.vendor.tan
#                 order.vendor_cst = ordr.vendor.cst
#                 order.vendor_gst_registration_no = ordr.vendor.gst_registration_no
#                 # *****************************************

#                 # update delivery option
#                 # delivery_option = form_dict.get('delivery_option', None)
#                 if original_order.delivery_option:
#                     order.delivery_option = original_order.delivery_option
#                     # order.delivery_option_percent = original_order.delivery_option.percent
#                     # order.delivery_option_title = original_order.delivery_option.title
#                     # order.delivery_option_charges = decimal.Decimal(0)
#                 else:
#                     # elif delivery_option == '-1':
#                     order.delivery_option = None
#                     order.delivery_option_percent = decimal.Decimal(0)
#                     order.delivery_option_title = None
#                     order.delivery_option_charges = decimal.Decimal(0)

#                 # update coupon details ****
#                 if ordr.coupon:
#                     order.coupon_code = ordr.coupon.coupon_code
#                     order.coupon = ordr.coupon
#                     order.coupon_discount_percent = ordr.coupon.discount_percent
#                     order.coupon_discount_amount = ordr.coupon_discount_amount
#                     order.coupon_discount_type = ordr.coupon.discount_type
#                     order.coupon_applicable_total = ordr.coupon_applicable_total

#                 # order.transaction_id = transaction_id
#                 order.ip_address = request.META.get('REMOTE_ADDR')
#                 order.user = None
#                 if request.user.is_authenticated:
#                     order.user = request.user

#                 order.status = Order.SUBMITTED

#                 # # attach order to vendor
#                 order.vendor_id = ordr.vendor_id
#                 order.save()
#                 order_list.append(order)

#                 if ordr.coupon:
#                     CouponUser.objects.create(coupon=ordr.coupon,
# user=request.user, redeemed_on=timezone.now(), order_id=order.id)

#                 # order item fields ************
#                 # =============
#                 # u'id',
#                 # 'created',
#                 # 'modified',
#                 # 'title',
#                 # 'vendor_product',
#                 # 'quantity',
#                 # 'price_excl_tax',
#                 # 'discount_percent',
#                 # 'discounted_price',
#                 # 'order',
#                 # 'tax_class',
#                 # 'tax_class_title',
#                 # 'tax_class_percent',
#                 # 'weight_in_grams',
#                 # 'tax_amount',
#                 # 'item_total',

#                 # if the order save succeeded
#                 if order.pk:

#                     for ord_it in ordr.order_items:
#                         if not ord_it.delete_item:

#                             # create order item for each cart item
#                             oi = OrderItem()
#                             oi.title = ord_it.vendor_product.product.title
#                             oi.vendor_product = ord_it.vendor_product
#                             oi.quantity = ord_it.quantity
#                             oi.price_excl_tax = ord_it.vendor_product.get_price_incl_tax()
#                             oi.discount_percent = ord_it.discount_percent
#                             oi.discounted_price = ord_it.discount_price
#                             oi.order = order

#                             oi.tax_class = None
#                             oi.tax_class_title = None
#                             oi.tax_class_percent = decimal.Decimal(0)
#                             # oi.tax_class = ord_it.get_tax_class()
#                             # oi.tax_class_title = ord_it.get_tax_class_title()
#                             # oi.tax_class_percent = ord_it.get_tax_percent()
#                             oi.price = ord_it.price

#                             oi.tax_amount = ord_it.total_tax_amount
#                             oi.item_total = ord_it.total_price

#                             # oi.weight_in_grams = ord_it.get_weight_in_grams()
#                             # oi.total_weight_in_grams = ord_it.get_total_weight_in_grams()

#                             # oi.universal_product_sku = ord_it.get_universal_product_sku()
#                             # oi.vendor_sku = ord_it.get_vendor_sku()

#                             # oi.hsn_code = ord_it.get_hsn_code()
#                             # oi.hsn_code_title = ord_it.get_hsn_code_title()

#                             oi.save()

#                             for tx in  ord_it.tax_class_list:
#                                 OrderItemTax.objects.create(order_item=oi, tax_class=tx.tax_class, tax_amount=tx.tax_amount,
#                                                                       tax_class_title=tx.tax_class.get_tax_class_title(),
#                                                               tax_class_percent=tx.tax_class.get_tax_percent())

#         order_edit_insta  = OrderEdit.objects.create(order=original_order,
#                                 comments=comments_data.get('comments'),
#                                 coupon_code=comments_data.get('coupon_code'),
#                                 original_order_value=order_edit_data.order_edit.original_order_value,
#                                 new_order_value = order_edit_data.order_edit.new_order_value,
#                                 diff_amount = order_edit_data.order_edit.diff_amount,
#                                 )

#         for order in order_list:
#             OrderEditDetail.objects.create(order_edit=order_edit_insta,
#                                 order=order,
#                                 order_value =order.order_total )

#         return order_edit_insta

# def updated_order_list(request, vendor_slug,
# template_name='updated_order_list.html'):

#     object_list = None
#     object_list = OrderEdit.objects.filter(order__vendor__slug=vendor_slug).select_related('order').order_by('modified')
#     context = {
#         'vendor_slug': vendor_slug,
#         'object_list': object_list,
#         'object_name': 'Order',
#     }
#     return render(request, template_name, context)

# def updated_order_detail(request, order_edit_id, template_name='updated_order_detail.html'):
#     object_list = None
#     object_list = OrderEditDetail.objects.filter(order_edit__id=order_edit_id).select_related('order')
#     context = {
#         'order_edit_id': order_edit_id,
#         'object_list': object_list,
#         'object_name': 'Order Details',
#     }
#     return render(request, template_name, context)

def vendor_dashboard_order_cancel(request, vendor_slug=None, template_name='dashboard/vendor_dashboard_order_cancel.html'):

    if not (request.user.is_authenticated and request.user.is_staff == True):
        return render(request, '404.html')

    vendor_slug, vendor_title, _ = get_vendor_slug_and_title(
        request, vendor_slug)

    cancel_summary_dict=collections.defaultdict(list)
    cancel_qs = OrderCancel.objects.filter(order__vendor__slug=vendor_slug)
    for st in cancel_qs:
        cancel_summary_dict[st.cancel_status].append(st)
    cancel_summary={}
    for st,i in cancel_summary_dict.items():
        cancel_summary[st]=len(i)
    cancels = OrderCancel.objects.filter(order__vendor__slug=vendor_slug)

    return render(request, template_name, locals())



def send_order_cancel_notification(request,order_id):
    email_list = []
    status = 'Processed'
    order=Order.objects.get(id=order_id)
    # vendor_admin = VendorAdminUser.objects.select_related().filter(vendor_id=order.vendor_id).first()
    # if EMAIL_SUPERADMIN_USER:

    #     email_list = EMAIL_SUPERADMIN_USER.split(',')

    # if settings.ECOMM_COUNTRY == "UK":
    #     if vendor_admin:
    #         email_list.append(vendor_admin.user.email)
    # else:
    #     if vendor_admin and order.visible_to_vendor==True:
    #         email_list.append(vendor_admin.user.email)
    #     else:
    #         pass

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
                       request, {'order_id': order_id,'status':status, 'username': user_name, 'SITE_URL': SITE_URL}, email_list)
    except Exception as e:
        # log errrors to log file
        logger.exception("error while sending order cancel notification email to customer.")
        # raise e

    # try:
    #     logger.error("order notification to admin")
    #     send_mail_util('mailers_inline_css/order-cancel-notification.html', "Order Cancel Notification", email_list,
    #                    request, {'order_id': order_id, 'username': user_name, 'reason' : reason, 'SITE_URL': SITE_URL})
    # except Exception as e:
    #     # log errors to log file
    #     logger.exception("error while sending order notification email to admins.")



def edit_order_cancel(request, vendor_slug, cancel_id, action, template_name='dashboard/cancel_form.html'):

    allow_admin_users_only(request)
    # SUBMITTED_STATUS = OrderReturn.SUBMITTED
    order, order_items = get_order_and_order_items(request, cancel_id)
    # cancel = OrderCancel.objects.get(order=order)
    # action = request.GET.get('action')
    order_cancel = OrderCancel.objects.select_related(
        'order').get(order=cancel_id, order__vendor__slug=vendor_slug)
    item_sum=0
    for item in order_items:
        item_sum+=item.discounted_price
    refund = Refund.objects.filter(order_cancel__order__vendor__slug=vendor_slug,order_cancel__order=cancel_id)
    if order_cancel.comment:
        if request.method == 'POST':
            cancel_admin_form=CancelAdminForm(request.POST)
            if cancel_admin_form.is_valid():
                order_cancel.comment= cancel_admin_form.cleaned_data.get("comment")
                order_cancel.cancel_title= cancel_admin_form.cleaned_data.get("cancel_title")
                order_cancel.save()
                order.cancel_title=cancel_admin_form.cleaned_data.get("cancel_title")
                order.save()
        else:
            cancel_admin_form=CancelAdminForm(initial={'comment':order_cancel.comment,'cancel_title':order_cancel.cancel_title})

    # if this is a POST request we need to process the form data
    if request.method == 'POST':
        # create a form instance and populate it with data from the request:
        form = OrderCancelStatusUpdateForm(request.POST, instance=order_cancel)
        # check whether it's valid:
        if form.is_valid():
            # process the data in form.cleaned_data as required
            # ...
            # redirect to a new URL:
            # return HttpResponseRedirect('/thanks/')
            order_can=form.save()
            cancel_status = form.cleaned_data.get('cancel_status')
            if cancel_status == 'processed' and order_cancel.refund_opt == 'bank_transfer':
                if settings.ECOMM_COUNTRY == "UK":
                    send_order_cancel_notification(request,order.id)

                refund_admin_form=RefundAdminForm()
                show_form=True
            if cancel_status == 'processed' and not order_cancel.refund_opt == 'bank_transfer':
                if settings.ECOMM_COUNTRY == "UK":
                    send_order_cancel_notification(request,order.id)
                    
                refund_admin_form=CancelAdminForm()
                show_form=True

            if cancel_status == 'cancelled' and order_cancel.refund_opt == 'bank_transfer':
                refund_admin_form=RefundAdminForm(request.POST)
                show_form=False
                if refund_admin_form.is_valid():
                    comment = refund_admin_form.cleaned_data.get("comment")
                    payment_txnid = refund_admin_form.cleaned_data.get("payment_txnid")
                    cancel_title = refund_admin_form.cleaned_data.get("cancel_title")
                    order.cancel_payment_txnid=payment_txnid
                    order.cancel_title=cancel_title
                    order.save()
                    order_cancel.comment=comment
                    order_cancel.cancel_title=cancel_title
                    order_cancel.save()
                    try:
                        refund_c = Refund.objects.get(order_cancel=order_can)
                        messages.add_message(request, messages.SUCCESS,
                                 'Transfered To Bank Account.')

                    except Exception as e:
                        pass

                    refund_c.refund_date= refund_admin_form.cleaned_data.get("refund_date")
                    refund_c.payment_txnid= refund_admin_form.cleaned_data.get("payment_txnid")
                    refund_c.refund_amt= refund_admin_form.cleaned_data.get("refund_amt")
                    refund_c.save()

                # if order_cancel.refund_opt == 'cust_credit':
                #     vendor=Vendor.objects.filter(slug=vendor_slug)
                #     cust=CustomerCredit.objects.create(status='2',customer=order.user,amount=item_sum,given_by_user=request.user)
                #     cust.vendors=vendor
                #     cust.save()
                #     messages.add_message(request, messages.SUCCESS,
                #                  'Credited To Customer Account.')

            if cancel_status == 'cancelled' and not order_cancel.refund_opt == 'bank_transfer':
                cancel_admin_form=CancelAdminForm(request.POST)
                show_form=False
                if cancel_admin_form.is_valid():
                    order_cancel.comment= cancel_admin_form.cleaned_data.get("comment")
                    order_cancel.cancel_title= cancel_admin_form.cleaned_data.get("cancel_title")
                    order_cancel.save()
                    cancel_title= cancel_admin_form.cleaned_data.get("cancel_title")
                    order.cancel_title=cancel_title
                    order.save()

            messages.add_message(request, messages.SUCCESS,
                             'Data Updated Successfully.')

    # if a GET (or any other method) we'll create a blank form
    else:
        form = OrderCancelStatusUpdateForm(instance=order_cancel)


    return render(request, template_name, locals())

def superadmin_dashboard_order_cancel(request, template_name='dashboard/superadmin_dashboard_order_cancel.html'):
    
    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_staff == True):
        return render(request, '404.html')

    cancel_summary_dict=collections.defaultdict(list)
    cancel_qs = OrderCancel.objects.all()
    for st in cancel_qs:
        cancel_summary_dict[st.cancel_status].append(st)
    cancel_summary={}
    for st,i in cancel_summary_dict.items():
        cancel_summary[st]=len(i)
    context = {
        'cancel_summary':cancel_summary,
        'cancel_qs':cancel_qs,
    }
    return render(request, template_name, context)

def update_reward_points(order):
    user_category = None
    order_items = order.order_items.all().select_related('vendor_product')
    try:
        print(order.user)
        prof=UserProfile.objects.get(user=order.user)
    except Exception as e:
        raise AssertionError("user does not found")

    user_category=prof.customer_cat
    products_in_cust_cat_reward_dict = {}
    total_reward_points = 0
    if user_category:
        products_in_cust_cat = CustomerCategoryRewardPoint.objects.filter(customer_category=user_category).select_related('vendor_product')
        for prd in products_in_cust_cat:
            products_in_cust_cat_reward_dict[prd.vendor_product.id]=prd.reward_points
    with transaction.atomic():
        for order_item in order_items:
            vp_id = int(order_item.vendor_product.id)
            p_reward_point = get_product_reward_points(order.user, order_item.vendor_product)
            # p_reward_point = order_item.vendor_product.get_product_reward_point()
            # # print("-----------",p_reward_point)
            if vp_id in products_in_cust_cat_reward_dict.keys():
                p_reward_point = products_in_cust_cat_reward_dict[vp_id]

            earned_reward_points = p_reward_point * order_item.quantity
            order_item.reward_points = earned_reward_points
            order_item.save()





# Create your views here.



def vendor_dashboard_catalog_setup(request,vendor_slug, template_name='dashboard/vendor_dashboard_catalog_setup.html'):

    # if not (request.user.is_authenticated and request.user.is_superuser == True):
    #     return render(request, '404.html')
    use_shared_catalog = USE_SHARED_CATALOG
    assert vendor_slug
    vendor = None
    try:
        vendor = get_object_or_404(Vendor, slug=vendor_slug)
    except:
        print('vendor not found')
    allow_admin_users_only(request)

    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)
    if USE_SHARED_CATALOG == True:
        category_qs = Category.objects.all()
    else:
        category_qs = Category.objects.filter(vendor=vendor)
    if request.method == 'POST' and request.is_ajax():
        if USE_SHARED_CATALOG == True:
            return JsonResponse({'message':messages.success(request,'not allowed to make changes')})
        else:
            form = CsvImportForm(request.POST,request.FILES)
            if form.is_valid():
                csvfile = form.cleaned_data.get("csv_file")
                # app = mascat_models
                errors, message =myutils.import_categories(csvfile,catalog_models,vendor)
                success_url = reverse('vendor_dashboard_catalog_setup',kwargs={"vendor_slug":vendor_slug})
                # messages.success(request,message)
                data ={
                'message':None
                }
                if errors:
                    # messages.error(request,errors)
                    data.update({'message':messages.error(request,errors)})
                else:
                    # messages.success(request,message)
                    data.update({'message':messages.success(request,message)})

                return JsonResponse(data)

    else:
        form = CsvImportForm()
        context = {'form':form,'USE_SHARED_CATALOG':use_shared_catalog}
        return render(request, template_name,locals() )

    return render(request, template_name, locals())


def add_category(request,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_category_form.html'):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup',kwargs={"vendor_slug":vendor_slug})
        vendor = get_object_or_404(Vendor, slug=vendor_slug)
        if USE_SHARED_CATALOG == True:
            category_qs = Category.objects.all()
        else:
            category_qs = Category.objects.filter(vendor=vendor)
       
        if request.method == 'POST':
            form = CategoryForm(request.POST,request.FILES,vendor_slug=vendor_slug)
            if form.is_valid():
                with transaction.atomic():
                    slug = slugify(form.cleaned_data.get('name'))
                    obj = form.save(commit=False)
                    obj.vendor=vendor
                    obj.slug=slug
                    obj.save()
                return HttpResponseRedirect(success_url)

        else:
            form = CategoryForm(vendor_slug=vendor_slug)
        context = {'category_qs':category_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add Category"}
        return render(request, template_name,context )



def edit_category(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_category_form.html'):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup',kwargs={"vendor_slug":vendor_slug})
        vendor = get_object_or_404(Vendor, slug=vendor_slug)
        if USE_SHARED_CATALOG == True:
            instance = Category.objects.get(pk=pk)
        else:
            instance = Category.objects.get(pk=pk,vendor=vendor)
        if request.method == "POST":
            form = CategoryForm(request.POST,request.FILES, instance=instance,vendor_slug=vendor_slug)
            if form.is_valid():
                with transaction.atomic():
                    slug = slugify(form.cleaned_data.get('name'))
                    obj = form.save(commit=False)
                    obj.slug=slug
                    obj.save()
                return HttpResponseRedirect(success_url)
        else:
            form = CategoryForm(instance=instance,vendor_slug=vendor_slug)
        context = {'form':form,'vendor_slug':vendor_slug,'title':"Update Category"}
        return render(request, template_name,context )



def delete_category(request, pk,vendor_slug=None):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup',kwargs={"vendor_slug":vendor_slug})
        try:
            cat = Category.objects.get(pk=pk)
            cat.delete()
            messages.error(request,"Successfully Deleted Category ")
        except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
        except Exception as e:
            logger.exception("Unable to delete Record. Unexpected Error occurred.")
            messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
        return HttpResponseRedirect(success_url)


def vendor_dashboard_catalog_setup_taxclass(request,vendor_slug, template_name='dashboard/vendor_dashboard_catalog_setup_taxclass.html'):
    use_shared_catalog = USE_SHARED_CATALOG
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)

    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    tax_qs = Taxclass.objects.all()
    return render(request, template_name, locals())


def add_taxclass(request,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_taxclass_form.html'):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_taxclass',kwargs={"vendor_slug":vendor_slug})
        tax_qs = Taxclass.objects.all()

        if request.method == 'POST':
            form = TaxclassForm(request.POST)
            if form.is_valid():
                with transaction.atomic():
                    form.save()
                return HttpResponseRedirect(success_url)

        else:
            form = TaxclassForm()
        context = {'tax_qs':tax_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add Taxclass"}
        return render(request, template_name,context )



def edit_taxclass(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_taxclass_form.html'):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_taxclass',kwargs={"vendor_slug":vendor_slug})
        instance = Taxclass.objects.get(pk=pk)
        if request.method == "POST":
            form = TaxclassForm(request.POST, instance=instance)
            if form.is_valid():
                with transaction.atomic():
                    form.save()
                return HttpResponseRedirect(success_url)
        else:
            form = TaxclassForm(instance=instance)
        context = {'form':form,'vendor_slug':vendor_slug,'title':"Update Taxclass"}
        return render(request, template_name,context )



def delete_taxclass(request, pk,vendor_slug=None):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_taxclass',kwargs={"vendor_slug":vendor_slug})
        try:
            tax = Taxclass.objects.get(pk=pk)
            tax.delete()
            messages.error(request,"Successfully Deleted Taxclass ")
        except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
        except Exception as e:
            logger.exception("Unable to delete Record. Unexpected Error occurred.")
            messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
        return HttpResponseRedirect(success_url)




def vendor_dashboard_catalog_setup_attributeoption(request,vendor_slug, template_name='dashboard/vendor_dashboard_catalog_setup_attributeoption.html'):
    use_shared_catalog = USE_SHARED_CATALOG
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)

    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)
    if USE_SHARED_CATALOG == True:
        att_opt = AttributeOption.objects.all()
    else:
        att_opt =AttributeOption.objects.filter(vendor=vendor)
    return render(request, template_name, locals())


def add_attributeoption(request,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_attributeoption_form.html'):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_attributeoption',kwargs={"vendor_slug":vendor_slug})
        vendor = get_object_or_404(Vendor, slug=vendor_slug)
        if USE_SHARED_CATALOG == True:
            att_opt = AttributeOption.objects.all()
        else:
            att_opt =AttributeOption.objects.filter(vendor=vendor)

        if request.method == 'POST':
            form = AttributeoptionForm(request.POST,vendor_slug=vendor_slug)
            if form.is_valid():
                with transaction.atomic():
                    slug = slugify(form.cleaned_data.get('title'))
                    obj = form.save(commit=False)
                    obj.vendor=vendor
                    obj.slug=slug
                    obj.save()
                return HttpResponseRedirect(success_url)

        else:
            form = AttributeoptionForm(vendor_slug=vendor_slug)
        context = {'att_opt':att_opt,'form':form,'vendor_slug':vendor_slug,'title':"Add AttributeOption"}
        return render(request, template_name,context )



def edit_attributeoption(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_attributeoption_form.html'):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_attributeoption',kwargs={"vendor_slug":vendor_slug})
        vendor = get_object_or_404(Vendor, slug=vendor_slug)
        instance =AttributeOption.objects.get(pk=pk)
        if request.method == "POST":
            form = AttributeoptionForm(request.POST, instance=instance,vendor_slug=vendor_slug)
            if form.is_valid():
                with transaction.atomic():
                    slug = slugify(form.cleaned_data.get('title'))
                    obj = form.save(commit=False)
                    obj.slug=slug
                    obj.save()
                return HttpResponseRedirect(success_url)
        else:
            form = AttributeoptionForm(instance=instance,vendor_slug=vendor_slug)
        context = {'form':form,'vendor_slug':vendor_slug,'title':"Update AttributeOption"}
        return render(request, template_name,context )



def delete_attributeoption(request, pk,vendor_slug=None):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_attributeoption',kwargs={"vendor_slug":vendor_slug})
        try:
            attrop =AttributeOption.objects.get(pk=pk)
            attrop.delete()
            messages.error(request,"Successfully Deleted AttributeOption ")
        except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
        except Exception as e:
            logger.exception("Unable to delete Record. Unexpected Error occurred.")
            messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
        return HttpResponseRedirect(success_url)




def vendor_dashboard_catalog_setup_brand(request, vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_brand.html'):

    use_shared_catalog = USE_SHARED_CATALOG
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)

    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)
    if USE_SHARED_CATALOG == True:
        brand_qs = Brand.objects.all()
    else:
        brand_qs =Brand.objects.filter(vendor=vendor)
    if request.method == 'POST' and request.is_ajax() :
        if USE_SHARED_CATALOG == True:
            return JsonResponse({'message':messages.success(request,'not allowed to make changes')})
        else:
            form = CsvImportForm(request.POST,request.FILES)
            if form.is_valid():
                csvfile = form.cleaned_data.get("csv_file")
                # app = mascat_models
                errors, message = myutils.import_brands(csvfile,catalog_models,vendor)
                # print(errors,'akkk')
                success_url = reverse('vendor_dashboard_catalog_setup_brand',kwargs={"vendor_slug":vendor_slug})
                # messages.success(request,message)
                data ={
                'message':None
                }
                if errors:
                    # messages.error(request,errors)
                    data.update({'message':messages.error(request,errors)})
                else:
                    # messages.success(request,message)
                    data.update({'message':messages.success(request,message)})

                return JsonResponse(data)

    else:
        form = CsvImportForm()
        context = {'form':form,}
        return render(request, template_name,locals() )
    return render(request, template_name, locals())


def add_brand(request,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_brand_form.html'):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_brand',kwargs={"vendor_slug":vendor_slug})
        vendor = get_object_or_404(Vendor, slug=vendor_slug)
        if USE_SHARED_CATALOG == True:
            brand_qs = Brand.objects.all()
        else: 
            brand_qs =Brand.objects.filter(vendor=vendor)

        if request.method == 'POST':
            form = BrandForm(request.POST,request.FILES,vendor_slug=vendor_slug)
            if form.is_valid():
                with transaction.atomic():
                    slug = slugify(form.cleaned_data.get('title'))
                    obj = form.save(commit=False)
                    obj.vendor=vendor
                    obj.slug=slug
                    obj.save()
                    form.save_m2m()
                return HttpResponseRedirect(success_url)

        else:
            form = BrandForm(vendor_slug=vendor_slug)
        context = {'brand_qs':brand_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add Brand"}
        return render(request, template_name,context )



def edit_brand(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_brand_form.html'):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_brand',kwargs={"vendor_slug":vendor_slug})
        vendor = get_object_or_404(Vendor, slug=vendor_slug)
        instance =Brand.objects.get(pk=pk)
        if request.method == "POST":
            form = BrandForm(request.POST,request.FILES, instance=instance,vendor_slug=vendor_slug)
            if form.is_valid():
                with transaction.atomic():
                    slug = slugify(form.cleaned_data.get('title'))
                    obj = form.save(commit=False)
                    obj.slug=slug
                    obj.save()
                    form.save_m2m()
                return HttpResponseRedirect(success_url)
        else:
            form = BrandForm(instance=instance,vendor_slug=vendor_slug)
        context = {'form':form,'vendor_slug':vendor_slug,'title':"Update Brand"}
        return render(request, template_name,context )



def delete_brand(request, pk,vendor_slug=None):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_brand',kwargs={"vendor_slug":vendor_slug})
        try:
            brand =Brand.objects.get(pk=pk)
            brand.delete()
            messages.error(request,"Successfully Deleted Brand ")
        except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
        except Exception as e:
            logger.exception("Unable to delete Record. Unexpected Error occurred.")
            messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
        return HttpResponseRedirect(success_url)



def vendor_dashboard_catalog_setup_hsncode(request,vendor_slug, template_name='dashboard/vendor_dashboard_catalog_setup_hsncode.html'):

    use_shared_catalog = USE_SHARED_CATALOG
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)

    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    hsncode_qs = HsnCode.objects.all()
    if request.method == 'POST' and request.is_ajax() :
        if USE_SHARED_CATALOG == True:
            return JsonResponse({'message':messages.success(request,'not allowed to make changes')})
        else:
            form = CsvImportForm(request.POST,request.FILES)
            if form.is_valid():
                csvfile = form.cleaned_data.get("csv_file")
                # app = mascat_models
                errors, message = myutils.import_hsn_codes(csvfile,catalog_models)
                # print(errors,'akkk')
                success_url = reverse('vendor_dashboard_catalog_setup_hsncode',kwargs={"vendor_slug":vendor_slug})
                # messages.success(request,message)
                data ={
                'message':None
                }
                if errors:
                    # messages.error(request,errors)
                    data.update({'message':messages.error(request,errors)})
                else:
                    # messages.success(request,message)
                    data.update({'message':messages.success(request,message)})

                return JsonResponse(data)

    else:
        form = CsvImportForm()
        context = {'form':form,}
        return render(request, template_name,locals() )
    return render(request, template_name, locals())


def add_hsncode(request,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_hsncode_form.html'):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_hsncode',kwargs={"vendor_slug":vendor_slug})
        vendor = get_object_or_404(Vendor, slug=vendor_slug)
        hsncode_qs = HsnCode.objects.all()

        if request.method == 'POST':
            form = HsnCodeForm(request.POST)
            if form.is_valid():
                with transaction.atomic():
                    form.save()
                return HttpResponseRedirect(success_url)

        else:
            form = HsnCodeForm()
        context = {'hsncode_qs':hsncode_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add Hsncode"}
        return render(request, template_name,context )



def edit_hsncode(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_hsncode_form.html'):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_hsncode',kwargs={"vendor_slug":vendor_slug})
        instance = HsnCode.objects.get(pk=pk)
        if request.method == "POST":
            form = HsnCodeForm(request.POST, instance=instance)
            if form.is_valid():
                with transaction.atomic():
                    form.save()
                return HttpResponseRedirect(success_url)
        else:
            form = HsnCodeForm(instance=instance)
        context = {'form':form,'vendor_slug':vendor_slug,'title':"Update Hsncode"}
        return render(request, template_name,context )



def delete_hsncode(request, pk,vendor_slug=None):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_hsncode',kwargs={"vendor_slug":vendor_slug})
        try:
            hsncode = HsnCode.objects.get(pk=pk)
            hsncode.delete()
            messages.error(request,"Successfully Deleted Hsncode ")
        except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
        except Exception as e:
            logger.exception("Unable to delete Record. Unexpected Error occurred.")
            messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
        return HttpResponseRedirect(success_url)


class ProductFilter(django_filters.FilterSet):

    class Meta:
        model = Product
        fields = ('title',)
        form = ProductFilterForm
        filter_overrides = {
            django_models.CharField: {
                'filter_class': django_filters.CharFilter,
                'extra': lambda f: {
                    'lookup_expr': 'icontains',
                },
            },
            django_models.BooleanField: {
                'filter_class': django_filters.BooleanFilter,
                'extra': lambda f: {
                    'widget': forms.CheckboxInput,
                },
            },
        }

# def ajax_upload_product(request):
#     if request.method == 'POST':
#         form = CsvImportForm(request.POST,request.FILES)
#         print(form)
#         if form.is_valid():
#             csvfile = form.cleaned_data.get("csv_file")
#             vendor = form.cleaned_data.get("vendor_slug")
#             # app = mascat_models
#             errors, message = myutils.vendor_import_products(csvfile,vendor)
#             print(errors,'akkk',message)
#             # success_url = reverse('vendor_dashboard_catalog_setup_product',kwargs={"vendor_slug":vendor_slug})
#             return JsonResponse({'error': False, 'message': 'Uploaded Successfully'})
#         else:
#             return JsonResponse({'error': True, 'errors': form.errors})

#     else:
#         form = CsvImportForm()
#         print(form.errors,'ffff')
#         context = {'form':form,}
#         return render(request, 'dashboard/vendor_dashboard_catalog_setup_product.html',locals() )

def vendor_dashboard_catalog_setup_product(request,vendor_slug, template_name='dashboard/vendor_dashboard_catalog_setup_product.html'):
    
    use_shared_catalog = USE_SHARED_CATALOG
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)

    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)
    no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_250x250
    if USE_SHARED_CATALOG == True:
        product_qs = Product.objects.all()
    else:
        product_qs = Product.objects.filter(vendor=vendor)
    filter_qs = ProductFilter(request.GET, queryset=product_qs)
    if request.method == 'POST' and request.is_ajax():
        if USE_SHARED_CATALOG == True:
            return JsonResponse({'message':messages.success(request,'not allowed to make changes')})
        else:
            form = CsvImportForm(request.POST,request.FILES)
            if form.is_valid():
                csvfile = form.cleaned_data.get("csv_file")
                errors, message = myutils.vendor_import_products(csvfile,vendor)
                # print(errors,'akkk',message)
                # success_url = reverse('vendor_dashboard_catalog_setup_product',kwargs={"vendor_slug":vendor_slug})
                data ={
                'message':None
                }
                if errors:
                    # messages.error(request,errors)
                    data.update({'message':messages.error(request,errors)})
                else:
                    # messages.success(request,message)
                    data.update({'message':messages.success(request,message)})

                return JsonResponse(data)

    else:
        form = CsvImportForm()
        print(form.errors)
        context = {'form':form,}
        return render(request, template_name,locals() )
    # context ={'filter':filter_qs,'vendor_slug':vendor_slug,'vendor_title':vendor_title,}
    return render(request, template_name, locals())



ProductAttributeFormset= modelformset_factory(ProductAttribute,form=forms.ProductAttributeForm,can_delete=True, extra=1)
ProductVariationAttributeFormset= modelformset_factory(ProductVariationAttribute,form=forms.ProductVariationAttributeForm,can_delete=True, extra=1)
ProductCategoriesFormset = modelformset_factory(ProductCategories,form=forms.ProductCategoriesForm, can_delete=True, extra=1)
IntraStateTaxFormset = modelformset_factory(IntraStateTax,form=forms.IntraStateTaxForm,can_delete=True,  extra=1)
InterStateTaxFormset = modelformset_factory(InterStateTax,form=forms.InterStateTaxForm,can_delete=True,  extra=1)

def add_product(request,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_product_form.html'):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_product',kwargs={"vendor_slug":vendor_slug})
        vendor = get_object_or_404(Vendor, slug=vendor_slug)
        if USE_SHARED_CATALOG == True:
            product_qs = Product.objects.all()
        else:
            product_qs = Product.objects.filter(vendor=vendor)

        if request.method == 'POST':
            form = ProductForm(request.POST,request.FILES,vendor_slug=vendor_slug)
            attr_formset =ProductAttributeFormset(request.POST,prefix='attr')
            variation_att_formset =ProductVariationAttributeFormset(request.POST,prefix='varattr')
            categories_formset =ProductCategoriesFormset(request.POST,prefix='cat')
            intra_formset =IntraStateTaxFormset(request.POST,prefix='intra')
            inter_formset =InterStateTaxFormset(request.POST,prefix='inter')

            if form.is_valid() and attr_formset.is_valid() and variation_att_formset.is_valid() and categories_formset.is_valid() and intra_formset.is_valid() and inter_formset.is_valid():
                with transaction.atomic():
                    product = form.save(commit=False)
                    product.vendor=vendor
                    product.save()
                    for attr_form in attr_formset:
                        attr = attr_form.cleaned_data
                        if attr:
                            attribute = attr_form.save(commit=False)
                            attribute.product = product
                            attribute.save()

                    for var_form in variation_att_formset:
                        var = var_form.cleaned_data
                        if var:
                            var_attribute = var_form.save(commit=False)
                            var_attribute.product = product
                            var_attribute.save()

                    for cat_form in categories_formset:
                        cat = cat_form.cleaned_data
                        if cat:
                            categories = cat_form.save(commit=False)
                            categories.product = product
                            categories.save()

                    for intra_form in intra_formset:
                        intra = intra_form.cleaned_data
                        if intra:
                            intra = intra_form.save(commit=False)
                            intra.product = product
                            intra.save()

                    for inter_form in inter_formset:
                        inter = inter_form.cleaned_data
                        if inter:
                            inter = inter_form.save(commit=False)
                            inter.product = product
                            inter.save()

                return HttpResponseRedirect(success_url)

        else:
            form = ProductForm(vendor_slug=vendor_slug)
            attr_formset =ProductAttributeFormset(prefix='attr',queryset=ProductAttribute.objects.none())
            variation_att_formset =ProductVariationAttributeFormset(prefix='varattr',queryset=ProductVariationAttribute.objects.none())
            categories_formset =ProductCategoriesFormset(prefix='cat',queryset=ProductCategories.objects.none())
            intra_formset =IntraStateTaxFormset(prefix='intra',queryset=IntraStateTax.objects.none())
            inter_formset =InterStateTaxFormset(prefix='inter',queryset=InterStateTax.objects.none())
        context = {'product_qs':product_qs,'vendor_slug':vendor_slug,'form':form,'attr_formset':attr_formset,'intra_formset':intra_formset,'inter_formset':inter_formset,'variation_att_formset':variation_att_formset,'categories_formset':categories_formset,'title':"Add Product"}
        return render(request, template_name,context )


def edit_product(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_product_form.html'):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_product',kwargs={"vendor_slug":vendor_slug})
        instance = Product.objects.get(pk=pk)
        vendor = get_object_or_404(Vendor, slug=vendor_slug)
        att_insance = ProductAttribute.objects.filter(product=instance)
        var_instance= ProductVariationAttribute.objects.filter(product=instance)
        cat_instance=ProductCategories.objects.filter(product=instance)
        intra_instance=IntraStateTax.objects.filter(product=instance)
        inter_instance=InterStateTax.objects.filter(product=instance)

        if request.method == 'POST':
            form = ProductForm(request.POST,request.FILES,instance=instance,vendor_slug=vendor_slug)
            attr_formset =ProductAttributeFormset(request.POST,prefix='attr')
            variation_att_formset =ProductVariationAttributeFormset(request.POST,prefix='varattr')
            categories_formset =ProductCategoriesFormset(request.POST,prefix='cat')
            intra_formset =IntraStateTaxFormset(request.POST,prefix='intra')
            inter_formset =InterStateTaxFormset(request.POST,prefix='inter')

            if form.is_valid() and attr_formset.is_valid() and variation_att_formset.is_valid() and categories_formset.is_valid() and intra_formset.is_valid() and inter_formset.is_valid():
                with transaction.atomic():
                    product = form.save(commit=False)
                    product.vendor=vendor
                    product.save()

                    for attr_form in attr_formset:
                        attr = attr_form.cleaned_data
                        if attr.get('id'):
                            if not attr.get('DELETE'):
                                attr_up_dict= attr.copy()
                                attr_up_dict['id']=attr.get('id').id
                                attr_up_dict.pop('DELETE')
                                ProductAttribute.objects.filter(id=attr.get('id').id).update(**attr_up_dict)
                            else:
                                ProductAttribute.objects.filter(id=attr.get('id').id).delete()
                        else:
                            if attr.get('attribute'):
                                attribute = attr_form.save(commit=False)
                                attribute.product = product
                                attribute.save()

                    for var_form in variation_att_formset:
                        var = var_form.cleaned_data
                        if var.get('id'):
                            if not var.get('DELETE'):
                                var_up_dict= var.copy()
                                var_up_dict['id']=var.get('id').id
                                var_up_dict.pop('DELETE')
                                ProductVariationAttribute.objects.filter(id=var.get('id').id).update(**var_up_dict)
                            else:
                                ProductVariationAttribute.objects.filter(id=var.get('id').id).delete()
                        
                        else:
                            if var.get('attribute'):
                                var_attribute = var_form.save(commit=False)
                                var_attribute.product = product
                                var_attribute.save()

                    for cat_form in categories_formset:
                        cat = cat_form.cleaned_data
                        if cat.get('id'):
                            if not cat.get('DELETE'):
                                cat_up_dict= cat.copy()
                                cat_up_dict['id']=cat.get('id').id
                                cat_up_dict.pop('DELETE')
                                ProductCategories.objects.filter(id=cat.get('id').id).update(**cat_up_dict)
                            else:
                                ProductCategories.objects.filter(id=cat.get('id').id).delete()
                        
                        else:
                            if cat.get('category'):
                                categories = cat_form.save(commit=False)
                                categories.product = product
                                categories.save()

                    for intra_form in intra_formset:
                        intra = intra_form.cleaned_data
                        if intra.get('id'):
                            if not intra.get('DELETE'):
                                intra_up_dict= intra.copy()
                                intra_up_dict['id']=intra.get('id').id
                                intra_up_dict.pop('DELETE')
                                IntraStateTax.objects.filter(id=intra.get('id').id).update(**intra_up_dict)
                            else:
                                IntraStateTax.objects.filter(id=intra.get('id').id).delete()
                        
                        else:
                            if intra.get('tax_class'):
                                intra = intra_form.save(commit=False)
                                intra.product = product
                                intra.save()

                    for inter_form in inter_formset:
                        inter = inter_form.cleaned_data
                        if inter.get('id'):
                            if not inter.get('DELETE'):
                                inter_up_dict= inter.copy()
                                inter_up_dict['id']=inter.get('id').id
                                inter_up_dict.pop('DELETE')
                                InterStateTax.objects.filter(id=inter.get('id').id).update(**inter_up_dict)
                            else:
                                InterStateTax.objects.filter(id=inter.get('id').id).delete()
                        
                        else:
                            if inter.get('tax_class'):
                                inter = inter_form.save(commit=False)
                                inter.product = product
                                inter.save()

                return HttpResponseRedirect(success_url)

        else:
            form = ProductForm(instance=instance,vendor_slug=vendor_slug)
            attr_formset =ProductAttributeFormset(prefix='attr',queryset=att_insance)
            variation_att_formset =ProductVariationAttributeFormset(prefix='varattr',queryset=var_instance)
            categories_formset =ProductCategoriesFormset(prefix='cat',queryset=cat_instance)
            intra_formset =IntraStateTaxFormset(prefix='intra',queryset=intra_instance)
            inter_formset =InterStateTaxFormset(prefix='inter',queryset=inter_instance)
        context = {'instance':instance,'vendor_slug':vendor_slug,'form':form,'attr_formset':attr_formset,'intra_formset':intra_formset,'inter_formset':inter_formset,'variation_att_formset':variation_att_formset,'categories_formset':categories_formset,'title':"Update Product"}
        return render(request, template_name,context )



def delete_product(request, pk,vendor_slug=None):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_product',kwargs={"vendor_slug":vendor_slug})
        try:
            product = Product.objects.get(pk=pk)
            product.delete()
            messages.error(request,"Successfully Deleted Product ")
        except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
        except Exception as e:
            logger.exception("Unable to delete Record. Unexpected Error occurred.")
            messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
        return HttpResponseRedirect(success_url)



def vendor_dashboard_catalog_setup_vendor_product(request,vendor_slug, template_name='dashboard/vendor_dashboard_catalog_setup_vendor_product.html'):
     
    use_shared_catalog = USE_SHARED_CATALOG
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)

    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    vendor_product_qs = VendorProduct.objects.filter(vendor=vendor).select_related('product')
    if request.method == 'POST' and request.is_ajax() :
        # if USE_SHARED_CATALOG == True:
        #     return JsonResponse({'message':messages.success(request,'not allowed to make changes')})
        # else:
        form = CsvImportForm(request.POST,request.FILES)
        if form.is_valid():
            csvfile = form.cleaned_data.get("csv_file")
            errors, message = import_vendor_price(csvfile,vendor)
            # success_url = reverse('vendor_dashboard_catalog_setup_vendor_product',kwargs={"vendor_slug":vendor_slug})
            # print(message,errors,'msssssssss')
            data ={
            'message':None
            }
            if errors:
                # messages.error(request,errors)
                data.update({'message':messages.error(request,errors)})
            else:
                # messages.success(request,message)
                data.update({'message':messages.success(request,message)})

            return JsonResponse(data)

    else:
        form = CsvImportForm()
        context = {'form':form,}
        return render(request, template_name,locals() )

    # return render(request, template_name,context )
    return render(request, template_name, locals())


def add_vendor_product(request,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_vendor_product_form.html'):
    allow_admin_users_only(request)

    success_url = reverse('vendor_dashboard_catalog_setup_vendor_product',kwargs={"vendor_slug":vendor_slug})
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_product_qs = VendorProduct.objects.filter(vendor=vendor).select_related('product')

    if request.method == 'POST':
        form = VendorProductForm(request.POST,vendor_slug=vendor_slug)
        if form.is_valid():
            with transaction.atomic():
                obj = form.save(commit=False)
                obj.vendor=vendor
                obj.save()
            return HttpResponseRedirect(success_url)

    else:
        form = VendorProductForm(vendor_slug=vendor_slug)
    context = {'vendor_product_qs':vendor_product_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add VendorProduct"}
    return render(request, template_name,context )



def edit_vendor_product(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_vendor_product_form.html'):
    allow_admin_users_only(request)


    success_url = reverse('vendor_dashboard_catalog_setup_vendor_product',kwargs={"vendor_slug":vendor_slug})
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    
    instance = VendorProduct.objects.get(pk=pk,vendor=vendor)
    if request.method == "POST":
        form = VendorProductForm(request.POST,vendor_slug=vendor_slug, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = VendorProductForm(vendor_slug=vendor_slug,instance=instance)
    context = {'form':form,'vendor_slug':vendor_slug,'title':"Update VendorProduct"}
    return render(request, template_name,context )



def delete_vendor_product(request, pk,vendor_slug=None):
    allow_admin_users_only(request)


    success_url = reverse('vendor_dashboard_catalog_setup_vendor_product',kwargs={"vendor_slug":vendor_slug})
    try:
        vendor_product = VendorProduct.objects.get(pk=pk)
        vendor_product.delete()
        messages.error(request,"Successfully Deleted VendorProduct ")
    except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
    except Exception as e:
        logger.exception("Unable to delete Record. Unexpected Error occurred.")
        messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
    return HttpResponseRedirect(success_url)



def make_init_data_inital(vendor_slug):
    low_stock_products_qs = ProductStockSummary.objects\
        .select_related('vendor_product')\
        .select_related('vendor_product__product')\
        .select_related('vendor_product__vendor')\
        .filter(vendor_product__vendor__slug=vendor_slug)

    low_stock_products  = []
    for low_stock_product in low_stock_products_qs:
        init_dict={
        'vendor_product_id' : low_stock_product.vendor_product.id,
        'product_name':low_stock_product.vendor_product.product.title,
        'old_stock':low_stock_product.quantity,
        'new_stock':0,
        }
        low_stock_products.append(init_dict)
    return low_stock_products



def vendor_dashboard_catalog_setup_vendor_product_stock(request,vendor_slug, template_name='dashboard/vendor_dashboard_catalog_setup_vendor_product_stock.html'):

    
    use_shared_catalog = USE_SHARED_CATALOG
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)

    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    from_range = 0
    to_range = 0
    vp_brand_dict = collections.defaultdict(list)
    vendor_product_brand_qs = VendorProduct.objects.filter(vendor__slug=vendor_slug).select_related(
        'product').select_related('product__brand_info')

    for vp in vendor_product_brand_qs:
        if vp.product.brand_info:
            vp_brand_dict[vp.product.brand_info.title].append(vp.product.title)

    context = {
    'vendor_slug':vendor_slug,
    'vendor_title':vendor_title,
    'USE_SHARED_CATALOG':use_shared_catalog
    }

    if request.method == 'POST':
        # if USE_SHARED_CATALOG == True:
        #     return JsonResponse({'message':messages.success(request,'not allowed to make changes')})
        # else:
        stock_range_form = StockRangeForm(request.POST)
        productstock_formset = ProductStockFormset(request.POST,prefix="p_stock")
        csv_form = CsvImportForm(request.POST,request.FILES)

        if 'search' in request.POST:
            if stock_range_form.is_valid():
                from_range = stock_range_form.cleaned_data['from_range']
                to_range = stock_range_form.cleaned_data['to_range']
                low_stock_products = make_init_data(vendor_slug, from_range, to_range)

                productstock_formset = ProductStockFormset(initial=low_stock_products, prefix="p_stock")
                context.update({'stock_range_form':stock_range_form,'productstock_formset':productstock_formset,'csv_form':csv_form})
            else:
                print(stock_range_form.errors)
        elif 'update' in request.POST:
            if productstock_formset.is_valid():
                productstock_form_cleaned_data_list = []
                for productstock_form in productstock_formset:
                    productstock_form_cleaned_data_dict = productstock_form.cleaned_data
                    productstock_form_cleaned_data_list.append(productstock_form_cleaned_data_dict)
                update_stock_records(productstock_form_cleaned_data_list)
                if stock_range_form.is_valid():
                    from_range = stock_range_form.cleaned_data['from_range']
                    to_range = stock_range_form.cleaned_data['to_range']

                low_stock_products = make_init_data_inital(vendor_slug)
                productstock_formset = ProductStockFormset(initial=low_stock_products, prefix="p_stock")

                context.update({'stock_range_form':stock_range_form,'productstock_formset':productstock_formset,'csv_form':csv_form})
            else:
                print(productstock_formset.errors)

        elif 'csv' in request.POST and request.is_ajax():
            if csv_form.is_valid():
                    csvfile = csv_form.cleaned_data.get("csv_file")
                    errors, message = import_inventory(csvfile,vendor)
                    # success_url = reverse('vendor_dashboard_catalog_setup_vendor_product_stock',kwargs={"vendor_slug":vendor_slug})
                    data ={
                    'message':None
                    }
                    if errors:
                        data.update({'message':messages.error(request,errors)})
                    else:
                        data.update({'message':messages.success(request,message)})

                    return JsonResponse(data)

            else:
                print(csv_form.errors)
        else:
            if stock_range_form.is_valid():
                    from_range = stock_range_form.cleaned_data['from_range']
                    to_range = stock_range_form.cleaned_data['to_range']

            low_stock_products = make_init_data(vendor_slug, from_range, to_range)
            productstock_formset = ProductStockFormset(initial=low_stock_products, prefix="p_stock")
            csv_form = CsvImportForm()

            context.update({'stock_range_form':stock_range_form,'productstock_formset':productstock_formset,'csv_form':csv_form,})

 
    else:
        low_stock_products = make_init_data_inital(vendor_slug)

        stock_range_form = StockRangeForm(initial={'from_range':from_range, 'to_range':to_range})

        productstock_formset = ProductStockFormset(initial=low_stock_products, prefix="p_stock")
        csv_form = CsvImportForm()
        context.update({'stock_range_form':stock_range_form,'productstock_formset':productstock_formset,'csv_form':csv_form,})
        # context = {'USE_SHARED_CATALOG':use_shared_catalog,'vendor_slug':vendor_slug}
    return render(request, template_name, context)




def vendor_dashboard_price_download_data(request,vendor_slug):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="vendor_price.csv"'  
    vp_qs = VendorProduct.objects.all().select_related('product')  
    writer = csv.writer(response)  
    print(vp_qs)

    writer.writerow(['header_row','product','price_incl_tax','discount_percent','threshold_qty'])  
    for vp in vp_qs:
        if not vp.product.is_base_product:
            if settings.PRODUCT_UNIQUE == "PROD_ID":
                writer.writerow(['',vp.product.prod_id,vp.price_incl_tax,vp.discount_percent,vp.threshold_qty])  
            else:
                writer.writerow(['',vp.product.title,vp.price_incl_tax,vp.discount_percent,vp.threshold_qty])  
    return response  

def vendor_dashboard_price_download_csvfile(request,vendor_slug):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="vendor_price.csv"'  
    vp_qs = VendorProduct.objects.filter(vendor__slug=vendor_slug).select_related('product').order_by('product__title') 
    writer = csv.writer(response)  
    writer.writerow(['header_row','product','price_incl_tax','discount_percent','threshold_qty', 'dealer_price', 'cost_price'])  
    for vp in vp_qs:
        if not vp.product.is_base_product:
            if settings.PRODUCT_UNIQUE == "PROD_ID":
                writer.writerow(['',vp.product.prod_id,vp.price_incl_tax,vp.discount_percent,vp.threshold_qty,vp.dealer_price,vp.cost_price])  
            else:
                writer.writerow(['',vp.product.title,vp.price_incl_tax,vp.discount_percent,vp.threshold_qty,vp.dealer_price,vp.cost_price])  
    return response  

def vendor_dashboard_stock_download_data(request,vendor_slug):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="inventory.csv"'  
    product_qs = Product.objects.all() 
    writer = csv.writer(response) 
    # print(product_qs) 
    writer.writerow(['header_row','product','qty'])  
    for prod in product_qs:
        if not prod.is_base_product:
            writer.writerow(['',prod.title,''])  
    return response 

def vendor_dashboard_stock_download_csvfile(request,vendor_slug):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="inventory.csv"'  
    # product_qs = Product.objects.filter(vendor__slug=vendor_slug).order_by('title')
    writer = csv.writer(response) 
    low_stock_products_qs = ProductStockSummary.objects\
        .select_related('vendor_product')\
        .select_related('vendor_product__product')\
        .select_related('vendor_product__vendor')\
        .filter(vendor_product__vendor__slug=vendor_slug)

    writer.writerow(['header_row','product','qty'])  
    for lsp in low_stock_products_qs:
        if not lsp.vendor_product.product.is_base_product:
            if settings.PRODUCT_UNIQUE == "PROD_ID":
                writer.writerow(['',lsp.vendor_product.product.prod_id,lsp.quantity])
            else:  
                writer.writerow(['',lsp.vendor_product.product.title,lsp.quantity])  
    return response 

def vendor_dashboard_category_download_csvfile(request,vendor_slug):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="category.csv"'  
    cat_qs = Category.objects.filter(vendor__slug=vendor_slug) 
    writer = csv.writer(response)  
    writer.writerow(['header_row','category1','category2','category3'])  
   
    return response 

def vendor_dashboard_category_download_data(request,vendor_slug):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="vendor_category.csv"'  
    cat_qs = Category.objects.filter(vendor__slug=vendor_slug,parent__isnull=True) 
    writer = csv.writer(response)  
    cat_list = []
    for cat in cat_qs:
        
        cat2_qs = cat.children.all()
        if cat2_qs:
            for cat2 in cat2_qs:
                cat3_qs = cat2.children.all()
                if cat3_qs:
                    for  cat3 in cat3_qs:
                        cat_list.append([cat.name, cat2.name, cat3.name])
                else:
                    cat_list.append([cat.name, cat2.name, ''])
        else:
            cat_list.append([cat.name, '', ''])

    print(cat_list)
    # if settings.ECOMM_COUNTRY == "UK":
    writer.writerow(['header_row','category1','category2','category3'])  
    # else:
    #     writer.writerow(['header_row','category1','category2','category3'])  
    for cat in cat_list:
        writer.writerow(['',cat[0],cat[1],cat[2]])    
    return response  


def vendor_dashboard_hsncode_download_data(request,vendor_slug):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="hsncode.csv"'  
    hsn_qs = HsnCode.objects.all() 
    writer = csv.writer(response)  
    writer.writerow(['header_row','chapter','title','description'])  
    for hsn in hsn_qs:
            writer.writerow(['',hsn.chapter,hsn.title,hsn.description]) 
   
    return response 

def vendor_dashboard_hsncode_download_csvfile(request,vendor_slug):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="hsncode.csv"'  
    hsn_qs = HsnCode.objects.all() 
    writer = csv.writer(response)  
    writer.writerow(['header_row','chapter','title','description'])  
    
    return response

def vendor_dashboard_brand_download_csvfile(request,vendor_slug):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="brand.csv"'  
    cat_qs = Brand.objects.filter(vendor__slug=vendor_slug) 
    writer = csv.writer(response)  
    writer.writerow(['header_row','title','description','image','is_top_brand','category'])  
    return response 

def vendor_dashboard_brand_download_data(request,vendor_slug):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="brand.csv"'  
    cat_qs = Brand.objects.all() 
    writer = csv.writer(response)  
    print(cat_qs)
    writer.writerow(['header_row','title','description','image','is_top_brand','category'])  
    for br in cat_qs:
        writer.writerow(['',br.title,br.description,br.image,
            1 if br.is_top_brand else 0,''])
    return response  


def vendor_dashboard_product_download_csvfile(request,vendor_slug):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="product.csv"'  
    product_qs = Product.objects.filter(vendor__slug=vendor_slug) 
    writer = csv.writer(response)  
    writer.writerow([
        'header_row',
        'sku',
        'category',
        'title',
        'bar_code',
        'description',
        'detail_description',
        'image_url',
        'image_url2',
        'image_url3',
        'image_url4',
        'manufacturer',
        'brand_info',
        'tax_class',
        'weight_in_grams',
        'cod_not_applicable',
        'is_a_product_variant',
        'is_base_product',
        'base_product',
        'intra_state_taxes',
        'hsn_code'
        ])  
        # 'inter_state_taxes',
        # 'sku'
    # for prod in product_qs:
    #     writer.writerow([
    #     '',
    #     prod.categories,
    #     prod.title,  
    #     prod.description,  
    #     '',  
    #     '',
    #     '',
    #     '',
    #     '',
    #     prod.manufacturer,
    #     prod.brand_info,
    #     prod.tax_class,
    #     prod.weight_in_grams,
    #     prod.cod_not_applicable,
    #     prod.is_a_product_variant,
    #     prod.is_base_product,
    #     prod.base_product
    #     ])  
    return response  

def vendor_dashboard_product_download_data(request,vendor_slug):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="product.csv"'  
    product_qs = Product.objects.all() 
    attr_opts=AttributeOption.objects.all()
    writer = csv.writer(response)  
    column_head = [
        'header_row',
        'sku',
        'category',
        'title',
        'description',
        'detail_description',
        'image_url',
        'image_url2',
        'image_url3',
        'image_url4',
        'manufacturer',
        'brand_info',
        'tax_class',
        'weight_in_grams',
        'cod_not_applicable',
        'is_a_product_variant',
        'is_base_product',
        'base_product',
        'intra_state_taxes',
        'hsn_code'
        ] 
    for attr in attr_opts:
        column_head.append(attr.title)
    writer.writerow(column_head)
    for prod in product_qs:
        writer.writerow([
        '',
        prod.sku,
        prod.categories.first(),
        prod.title,  
        prod.description,  
        '',  
        '',
        '',
        '',
        '',
        prod.manufacturer,
        prod.brand_info,
        prod.tax_class,
        prod.weight_in_grams,
        prod.cod_not_applicable,
        prod.is_a_product_variant,
        prod.is_base_product,
        prod.base_product
        ])  
    return response  






def clone_catalog_data(request,vendor_slug):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = None
    try:
        vendor = get_object_or_404(Vendor, slug=vendor_slug)
    except:
        print('vendor not found')
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    # atr_optn = AttributeOption.objects.filter(vendor=vendor)

    mascat_cat = mascat_models.Category.objects.all()
    mascat_attributes = mascat_models.AttributeOption.objects.all()
    mascat_brands = mascat_models.Brand.objects.all()
    mascat_products = mascat_models.Product.objects.all().select_related('brand_info').select_related('tax_class').prefetch_related('categories')
    mascat_tax = mascat_models.Taxclass.objects.all()
    mascat_hsncode = mascat_models.HsnCode.objects.all()

    cat =Category.objects.filter(vendor__slug=vendor_slug)
    attributes =AttributeOption.objects.filter(vendor__slug=vendor_slug)
    brands =Brand.objects.filter(vendor__slug=vendor_slug).prefetch_related('categories')    
    products =Product.objects.filter(vendor__slug=vendor_slug).select_related('brand_info').select_related('tax_class').prefetch_related('categories')    
    tax_qs =Taxclass.objects.all()
    hsncode_qs =HsnCode.objects.all()

    cat_dict = {}
    for c in cat:
        cat_dict.update({c.slug:c})
    cat_list = [c.slug for c in cat]
    brand_list = [b.slug for b in brands]
    attributes_list = [a.slug for a in attributes]
    tax_list = [a.slug for a in tax_qs]
    hasncode_list = [a.slug for a in hsncode_qs]
    product_list = [a.slug for a in products]
    products_dict = {}
    for c in products:
        products_dict.update({c.slug:c})

    tax_dict = {}
    for c in tax_qs:
        tax_dict.update({c.slug:c})

    attr_dict = {}
    for c in attributes:
        attr_dict.update({c.slug:c})

    if request.is_ajax():
        try:
            attr_recs_to_add = []
            for attr in mascat_attributes:
                slug_str = "%s %s " % (attr.title,vendor_slug)
                attr_slug = slugify(force_text(slug_str))
                if attr_slug not in attributes_list:
                    attr_rec = AttributeOption(
                                    vendor=vendor,
                                    title=attr.title,
                                    slug=attr_slug,
                                    description=attr.description,
                                    show_in_filter=attr.show_in_filter,
                                    show_in_right_nav=attr.show_in_right_nav,
                                    sort_order=attr.sort_order,
                                )

                    attr_recs_to_add.append(attr_rec)

                # elif attr_slug in attributes_list:
                #     attr_updte = AttributeOption.objects.get(vendor__slug=vendor_slug,slug=attr_slug)
                #     # attr_updte.title=attr.title,
                #     # attr_updte.slug=attr_slug,
                #     attr_updte.description=attr.description,
                #     # attr_updte.show_in_filter=attr.show_in_filter,
                #     # attr_updte.show_in_right_nav=attr.show_in_right_nav,
                #     attr_updte.sort_order=attr.sort_order
                #     attr_updte.save()

            AttributeOption.objects.bulk_create(attr_recs_to_add,100)

            #----TAX CLASS------
            tax_recs_to_add = []
            for tax in mascat_tax:
                if tax.slug not in tax_list:
                    tax_rec = Taxclass(
                                    title=tax.title,
                                    slug=tax.slug,
                                    description=tax.description,
                                    tax_percent=tax.tax_percent,
                                   
                                )
                    tax_recs_to_add.append(tax_rec)
                elif tax.slug in tax_list:
                    tax_updte = Taxclass.objects.get(slug=tax.slug)
                    # tax_updte.title=tax.title
                    # tax_updte.slug=tax.slug
                    tax_updte.description=tax.description
                    tax_updte.tax_percent=tax.tax_percent
                    tax_updte.save()

            Taxclass.objects.bulk_create(tax_recs_to_add,100)
            
            #----HSNCODE------
            hsn_recs_to_add = []
            for hsn in mascat_hsncode:
                if hsn.slug not in hasncode_list:
                    hsn_rec = HsnCode(
                                    title=hsn.title,
                                    slug=hsn.slug,
                                    description=hsn.description,
                                    chapter=hsn.chapter,
                                )
                    hsn_recs_to_add.append(hsn_rec)

                elif hsn.slug in hasncode_list:
                    hsn_updte = HsnCode.objects.get(slug=hsn.slug)
                    # hsn_updte.title=hsn.title
                    # hsn_updte.slug=hsn.slug
                    hsn_updte.description=hsn.description
                    hsn_updte.hsn_percent=hsn.chapter
                    hsn_updte.save()

            HsnCode.objects.bulk_create(hsn_recs_to_add,100)
            
          
            #----CATEGORY------
            cat_recs_to_add = []
            for cat in mascat_cat:
                slug_str = "%s %s " % (cat.name,vendor_slug)
                c_slug = slugify(force_text(slug_str))
                if c_slug not in cat_list:
                    parent = None
                    if cat.parent:
                        try:
                            slug_str = "%s %s " % (cat.parent.name,vendor_slug)
                            cp_slug = slugify(force_text(slug_str))
                            parent = Category.objects.get(vendor__slug=vendor_slug,slug=cp_slug)
                        except Category.DoesNotExist:
                            chld_cat = Category(
                                vendor=vendor,
                                name=cat.parent.name,
                                slug=cp_slug,
                                description=cat.parent.description,
                                is_active=cat.parent.is_active,
                                meta_keywords=cat.parent.meta_keywords,
                                meta_description=cat.parent.meta_description,
                                commission_percent=cat.parent.commission_percent,
                                show_in_main_menu=cat.parent.show_in_main_menu,
                                menu_order=cat.parent.menu_order,
                                show_in_faceted_nav=cat.parent.show_in_faceted_nav,
                                parent=None,
                                image=cat.parent.image,
                                )
                            parent = chld_cat.save()
                    cat_rec= Category(
                                vendor=vendor,
                                name=cat.name,
                                slug=c_slug,
                                description=cat.description,
                                is_active=cat.is_active,
                                meta_keywords=cat.meta_keywords,
                                meta_description=cat.meta_description,
                                commission_percent=cat.commission_percent,
                                show_in_main_menu=cat.show_in_main_menu,
                                menu_order=cat.menu_order,
                                show_in_faceted_nav=cat.show_in_faceted_nav,
                                parent=parent,
                                image=cat.image,
                                )
                    cat_rec.save()
                    # cat_recs_to_add.append(cat_rec)

                elif c_slug in cat_list:
                    parent = None
                    if cat.parent:
                        try:
                            slug_str = "%s %s " % (cat.parent.name,vendor_slug)
                            cp_slug = slugify(force_text(slug_str))
                            parent = Category.objects.get(vendor__slug=vendor_slug,slug=cp_slug)
                        except Category.DoesNotExist:
                            chld_cat = Category(
                                vendor=vendor,
                                name=cat.parent.name,
                                slug=cp_slug,
                                description=cat.parent.description,
                                is_active=cat.parent.is_active,
                                meta_keywords=cat.parent.meta_keywords,
                                meta_description=cat.parent.meta_description,
                                commission_percent=cat.parent.commission_percent,
                                show_in_main_menu=cat.parent.show_in_main_menu,
                                menu_order=cat.parent.menu_order,
                                show_in_faceted_nav=cat.parent.show_in_faceted_nav,
                                parent=None,
                                image=cat.parent.image,
                                )
                            parent = chld_cat.save()

                    cat_updt = Category.objects.get(slug=c_slug,vendor__slug=vendor_slug)
                    cat_updt.meta_keywords=cat.meta_keywords
                    cat_updt.meta_description=cat.meta_description
                    cat_updt.commission_percent=cat.commission_percent
                    cat_updt.show_in_main_menu=cat.show_in_main_menu
                    cat_updt.menu_order=cat.menu_order
                    cat_updt.show_in_faceted_nav=cat.show_in_faceted_nav
                    cat_updt.parent=parent
                    cat_updt.image=cat.image
                    cat_updt.save()

            # Category.objects.bulk_create(cat_recs_to_add,100)
          
            #---BRAND-----
            brand_recs_to_add = []
            for brand in mascat_brands:
                slug_str = "%s %s " % (brand.title,vendor_slug)
                b_slug = slugify(force_text(slug_str))
                if b_slug not in brand_list:
                    brand_rec = Brand(
                                    vendor=vendor,
                                    title=brand.title,
                                    slug=brand.slug,
                                    description=brand.description,
                                    image=brand.image,
                                    is_top_brand=brand.is_top_brand,
                                )
                    brand_rec.save()
                    for m_cat in brand.categories.all():
                        slug_str = "%s %s " % (m_cat.name,vendor_slug)
                        c_slug = slugify(force_text(slug_str))
                        catgry = Category.objects.get(vendor__slug=vendor_slug,slug=c_slug)
                        if catgry:
                            brand_rec.categories.add(catgry)
                elif b_slug in brand_list:
                    brand_updte = Brand.objects.get(slug=b_slug,vendor__slug=vendor_slug)
                    brand_updte.description=brand.description
                    brand_updte.image=brand.image
                    brand_updte.is_top_brand=brand.is_top_brand
                    brand_updte.save()
                    for m_cat in brand.categories.all():
                        slug_str = "%s %s " % (m_cat.name,vendor_slug)
                        c_slug = slugify(force_text(slug_str))
                        catgry = Category.objects.get(vendor__slug=vendor_slug,slug=c_slug)
                        if catgry:
                            brand_updte.categories.add(catgry)

            #---PRODUCT-----
            prod_recs_to_add = []
            for prod in mascat_products:
                prod_base_product = None
                brand = None
                tax_class = None
                prod_hsn_code = None
                if prod.brand_info:
                    slug_str = "%s %s " % (prod.brand_info.title,vendor_slug)
                    b_slug = slugify(force_text(slug_str))
                    try:
                        brand = Brand.objects.get(vendor__slug=vendor_slug,slug=b_slug)
                    except:
                        pass

                if prod.tax_class:
                    try:
                        tax_class = Taxclass.objects.get(slug=prod.tax_class.slug)
                    except:
                        pass

                if prod.hsn_code:
                    try:
                        prod_hsn_code = HsnCode.objects.get(slug=prod.hsn_code.slug)
                    except:
                        pass
                  
                products_dict = {
                            'title':prod.title,
                            'description':prod.description,
                            'manufacturer':prod.manufacturer,
                            'brand_info':brand,
                            'sku':prod.sku,
                            'is_active':prod.is_active,
                            'is_bestseller':prod.is_bestseller,
                            'is_featured':prod.is_featured,
                            'quantity':prod.quantity,
                            'detail_description':prod.detail_description,
                            'meta_keywords':prod.meta_keywords,
                            'meta_description':prod.meta_description,
                            'image':prod.image,
                            'image2':prod.image2,
                            'image3':prod.image3,
                            'image4':prod.image4,
                            'image_thumbnail':prod.image_thumbnail,
                            'image_thumbnail2':prod.image_thumbnail2,
                            'image_thumbnail3':prod.image_thumbnail3,
                            'image_thumbnail4':prod.image_thumbnail4,
                            'image_caption':prod.image_caption,
                            'weight_in_grams':prod.weight_in_grams,
                            'tax_class':tax_class,
                            'technical_sheet_filepath':prod.technical_sheet_filepath,
                            'brochure_url':prod.brochure_url,
                            'directions_for_use_url':prod.directions_for_use_url,
                            'stock_alert_threshold_qty':prod.stock_alert_threshold_qty,
                            'is_base_product':prod.is_base_product,
                            'cod_not_applicable':prod.cod_not_applicable,
                            'is_a_product_variant':prod.is_a_product_variant,
                            'base_product':prod_base_product,
                            'hsn_code':prod_hsn_code,
                            'reward_points':prod.reward_points,
                            
                    }

                if prod.base_product:
                    slug_str = "%s %s " % (prod.base_product.title,vendor_slug)
                    slug = slugify(force_text(slug_str))
                    try:
                        prod_base_product = Product.objects.get(vendor__slug=vendor_slug,slug=slug)
                        products_dict.update({'base_product':prod_base_product})
                        
                    except:
                        base_brand = None
                        base_tax_class = None
                        base_hsn_code = None
                        if prod.base_product.brand_info:
                            slug_str = "%s %s " % (prod.base_product.brand_info.title,vendor_slug)
                            b_slug = slugify(force_text(slug_str))
                            try:
                                base_brand = Brand.objects.get(vendor__slug=vendor_slug,slug=b_slug)
                            except:
                                base_brand = None
                                
                        if prod.base_product.tax_class:
                            base_tax_class = Taxclass.objects.get(slug=prod.base_product.tax_class.slug)
                        if prod.base_product.hsn_code:
                            base_hsn_code = HsnCode.objects.get(slug=prod.base_product.hsn_code.slug)
                       
                        prod_base_product = Product.objects.create(
                        vendor=vendor,
                        title=prod.base_product.title,
                        slug=slug,
                        description=prod.base_product.description,
                        manufacturer=prod.base_product.manufacturer,
                        brand_info=base_brand,
                        sku=prod.base_product.sku,
                        is_active=prod.base_product.is_active,
                        is_bestseller=prod.base_product.is_bestseller,
                        is_featured=prod.base_product.is_featured,
                        quantity=prod.base_product.quantity,
                        detail_description=prod.base_product.detail_description,
                        meta_keywords=prod.base_product.meta_keywords,
                        meta_description=prod.base_product.meta_description,
                        image=prod.base_product.image,
                        image2=prod.base_product.image2,
                        image3=prod.base_product.image3,
                        image4=prod.base_product.image4,
                        image_thumbnail=prod.base_product.image_thumbnail,
                        image_thumbnail2=prod.base_product.image_thumbnail2,
                        image_thumbnail3=prod.base_product.image_thumbnail3,
                        image_thumbnail4=prod.base_product.image_thumbnail4,
                        image_caption=prod.base_product.image_caption,
                        weight_in_grams=prod.base_product.weight_in_grams,
                        tax_class=base_tax_class,
                        # intra_state_taxes=prod.base_product.intra_state_taxes,
                        # inter_state_taxes=prod.base_product.inter_state_taxes,
                        technical_sheet_filepath=prod.base_product.technical_sheet_filepath,
                        brochure_url=prod.base_product.brochure_url,
                        directions_for_use_url=prod.base_product.directions_for_use_url,
                        stock_alert_threshold_qty=prod.base_product.stock_alert_threshold_qty,
                        is_base_product=prod.base_product.is_base_product,
                        cod_not_applicable=prod.base_product.cod_not_applicable,
                        is_a_product_variant=prod.base_product.is_a_product_variant,
                        base_product=prod.base_product.base_product,
                        hsn_code=base_hsn_code,
                        reward_points=prod.base_product.reward_points,
                        )
                        products_dict.update({'base_product':prod_base_product})
                        vp = VendorProduct.objects.create(vendor=vendor,product=prod_base_product)

                slug_str = "%s %s " % (prod.title,vendor_slug)
                slug = slugify(force_text(slug_str))
                if Product.objects.filter(vendor__slug=vendor_slug,slug=slug).exists():
                    Product.objects.filter(vendor__slug=vendor_slug,slug=slug).update(**products_dict)
                else:
                    with transaction.atomic():
                        product = Product.objects.create(vendor=vendor,slug=prod.slug,**products_dict)
                        vp = VendorProduct.objects.create(vendor=vendor,product=product)


            cat =Category.objects.filter(vendor__slug=vendor_slug)
            attributes =AttributeOption.objects.filter(vendor__slug=vendor_slug)
            products =Product.objects.filter(vendor__slug=vendor_slug).select_related('brand_info').select_related('tax_class').prefetch_related('categories')
            tax_qs =Taxclass.objects.all()
            hsncode_qs =HsnCode.objects.all()

            cat_dict = {}
            for c in cat:
                cat_dict.update({c.slug:c})
            
            products_dict = {}
            for c in products:
                products_dict.update({c.slug:c})

            tax_dict = {}
            for c in tax_qs:
                tax_dict.update({c.slug:c})

            attr_dict = {}
            for c in attributes:
                attr_dict.update({c.slug:c})


            mascat_intra_tax = mascat_models.IntraStateTax.objects.all().select_related('product').select_related('tax_class')
            intra_tax = IntraStateTax.objects.filter(product__vendor__slug=vendor_slug).select_related('product').select_related('tax_class')
            intra_tax_list = ["%s-%s"%(i.product.slug,i.tax_class.slug) for i in intra_tax]
            intra_recs_to_add = []
            intra_recs_to_update = []
            for intra in mascat_intra_tax:
                slug_str = "%s %s " % (intra.product.title,vendor_slug)
                slug = slugify(force_text(slug_str))
                product = products_dict.get(slug,None)
                taxclass = tax_dict.get(intra.tax_class.slug,None)
                intra_slug = "%s-%s"%(slug,intra.tax_class.slug)
                if intra_slug not in intra_tax_list:
                    intra_rec = IntraStateTax(
                                    product=product,
                                    tax_class=taxclass,
                                )
                    intra_recs_to_add.append(intra_rec)
                else:
                    pass
                    # IntraStateTax.objects.update(
                    #             product=product,
                    #             tax_class=taxclass,
                    #         )

            IntraStateTax.objects.bulk_create(intra_recs_to_add,100)

            mascat_inter_tax = mascat_models.InterStateTax.objects.all().select_related('product').select_related('tax_class')
            inter_tax = InterStateTax.objects.filter(product__vendor__slug=vendor_slug).select_related('product').select_related('tax_class')
            inter_tax_list = ["%s-%s"%(i.product.slug,i.tax_class.slug) for i in inter_tax]
            inter_recs_to_add = []
            inter_recs_to_update = []
            for inter in mascat_inter_tax:
                slug_str = "%s %s " % (inter.product.title,vendor_slug)
                slug = slugify(force_text(slug_str))
                product = products_dict.get(slug,None)
                taxclass = tax_dict.get(inter.tax_class.slug,None)
                inter_slug = "%s-%s"%(slug,inter.tax_class.slug)
                if inter_slug not in inter_tax_list:
                    inter_rec = InterStateTax(
                                    product=product,
                                    tax_class=taxclass,
                                )
                    inter_recs_to_add.append(inter_rec)
                else:
                    pass
                    # InterStateTax.objects.update(
                    #             product=product,
                    #             tax_class=taxclass,
                    #         )

            InterStateTax.objects.bulk_create(inter_recs_to_add,100)

            mascat_product_cat = mascat_models.ProductCategories.objects.all().select_related('product').select_related('category')
            product_cat = ProductCategories.objects.filter(product__vendor__slug=vendor_slug).select_related('product').select_related('category')
            product_cat_list = ["%s-%s"%(i.product.slug,i.category.slug) for i in product_cat]
            cat_recs_to_add = []
            cat_recs_to_update = []
            for cat in mascat_product_cat:
                slug_str = "%s %s " % (cat.product.title,vendor_slug)
                slug = slugify(force_text(slug_str))
                product = products_dict.get(slug,None)
                slug_str = "%s %s " % (cat.category.name,vendor_slug)
                c_slug = slugify(force_text(slug_str))
                category = cat_dict.get(c_slug,None)
                cat_slug = "%s-%s"%(slug,c_slug)
                if cat_slug not in product_cat_list:
                    cat_rec = ProductCategories(
                                    product=product,
                                    category=category,
                                )
                    cat_recs_to_add.append(cat_rec)
                else:
                    pass
                    # ProductCategories.objects.update(
                    #             product=product,
                    #             category=category,
                    #         )

            ProductCategories.objects.bulk_create(cat_recs_to_add,100)

            mascat_product_attr = mascat_models.ProductAttribute.objects.all().select_related('product').select_related('attribute')
            product_attr = ProductAttribute.objects.filter(product__vendor__slug=vendor_slug).select_related('product').select_related('attribute')
            product_attr_list = ["%s-%s"%(i.product.slug,i.attribute.slug) for i in product_attr]
            attr_recs_to_add = []
            attr_recs_to_update = []
            for attr in mascat_product_attr:
                slug_str = "%s %s " % (attr.product.title,vendor_slug)
                p_slug = slugify(force_text(slug_str))
                product = products_dict.get(p_slug,None)

                slug_str = "%s %s " % (attr.attribute.title,vendor_slug)
                a_slug = slugify(force_text(slug_str))
                attribute = attr_dict.get(a_slug,None)

                attr_slug = "%s-%s"%(p_slug,a_slug)
                if attr_slug not in product_attr_list:
                    attr_rec = ProductAttribute(
                                    product=product,
                                    attribute=attribute,
                                    value=attr.value,
                                )
                    attr_recs_to_add.append(attr_rec)
                else:
                    ProductAttribute.objects.filter(
                                product=product,
                                attribute=attribute).update(
                                value=attr.value,
                            )

            ProductAttribute.objects.bulk_create(attr_recs_to_add,100)

            mascat_product_var_attr = mascat_models.ProductVariationAttribute.objects.all().select_related('product').select_related('attribute')
            product_var_attr = ProductVariationAttribute.objects.filter(product__vendor__slug=vendor_slug).select_related('product').select_related('attribute')
            product_var_attr_list = ["%s-%s"%(i.product.slug,i.attribute.slug) for i in product_var_attr]
            varattr_recs_to_add = []
            for varattr in mascat_product_var_attr:
                slug_str = "%s %s " % (varattr.product.title,vendor_slug)
                p_slug = slugify(force_text(slug_str))
                product = products_dict.get(p_slug,None)

                slug_str = "%s %s " % (varattr.attribute.title,vendor_slug)
                va_slug = slugify(force_text(slug_str))
                attribute = attr_dict.get(va_slug,None)

                varattr_slug = "%s-%s"%(p_slug,va_slug)
                if varattr_slug not in product_var_attr_list:
                    varattr_rec = ProductVariationAttribute(
                                    product=product,
                                    attribute=attribute,
                                )
                    varattr_recs_to_add.append(varattr_rec)
                

            ProductVariationAttribute.objects.bulk_create(varattr_recs_to_add,100)
            data ={
                'message':None
                }
            data.update({'message':messages.success(request,"Successfully Copied All Catalog Data")})

            return JsonResponse(data)
        except Exception as e:
            logger.error('Unable to clone Catalog',e)
            data = {'message':messages.error(request,"Sorry! Some error occurred, Unable to copy all the catalog data")}
            return JsonResponse(data)
    # success_url = reverse('vendor_dashboard_catalog_setup',kwargs={"vendor_slug":vendor_slug})

    # return HttpResponseRedirect(success_url)
    return redirect('vendor_dashboard_catalog_setup', vendor_slug=vendor_slug)


#--------super admin delivery opt------
def super_admin_dashboard_delivery_option(request, template_name='dashboard/super_admin_dashboard_delivery_option.html'):

    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')


    delivery_qs =DeliveryOption.objects.all()
    return render(request, template_name, locals())


def add_delivery_option(request,template_name='dashboard/super_admin_dashboard_delivery_option_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('super_admin_dashboard_delivery_option')
    delivery_qs =DeliveryOption.objects.all()
    
    if request.method == 'POST':
        form = DeliveryOptionForm(request.POST,request.FILES)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = DeliveryOptionForm()
    context = {'delivery_qs':delivery_qs,'form':form,'title':"Add Delivery Option"}
    return render(request, template_name,context )


def edit_delivery_option(request,pk,template_name='dashboard/super_admin_dashboard_delivery_option_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('super_admin_dashboard_delivery_option')
    instance =DeliveryOption.objects.get(pk=pk)
    if request.method == "POST":
        form = DeliveryOptionForm(request.POST,request.FILES, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = DeliveryOptionForm(instance=instance)
    context = {'form':form,'title':"Update Delivery Option"}
    return render(request, template_name,context )


def delete_delivery_option(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('super_admin_dashboard_delivery_option')
    try:
        dl =DeliveryOption.objects.get(pk=pk)
        dl.delete()
        messages.error(request,"Successfully Deleted Delivery ")
    except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
    except Exception as e:
        logger.exception("Unable to delete Record. Unexpected Error occurred.")
        messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
    return HttpResponseRedirect(success_url)



#--------vendor Delivery opt-------
def vendor_dashboard_delivery_option(request,vendor_slug, template_name='dashboard/vendor_dashboard_delivery_option.html'):
    assert vendor_slug
    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    delivery_qs =VendorDelOpt.objects.filter(vendor=vendor)
    return render(request, template_name, locals())


def add_vendor_delivery_option(request,vendor_slug,template_name='dashboard/vendor_dashboard_delivery_option_form.html'):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_delivery_option',kwargs={"vendor_slug":vendor_slug})
    delivery_qs =VendorDelOpt.objects.filter(vendor=vendor)
    
    if request.method == 'POST':
        form = VendorDelOptForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                # form.save()
                obj = form.save(commit=False)
                obj.vendor = vendor
                obj.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = VendorDelOptForm()
    context = {'delivery_qs':delivery_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add Vendor Delivery Option"}
    return render(request, template_name,context )


def edit_vendor_delivery_option(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_delivery_option_form.html'):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_delivery_option',kwargs={"vendor_slug":vendor_slug})
    instance =VendorDelOpt.objects.get(pk=pk)
    if request.method == "POST":
        form = VendorDelOptForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = VendorDelOptForm(instance=instance)
    context = {'form':form,'vendor_slug':vendor_slug,'title':"Update Vendor Delivery Option"}
    return render(request, template_name,context )


def delete_vendor_delivery_option(request,pk,vendor_slug):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_delivery_option',kwargs={"vendor_slug":vendor_slug})
    try:
        dl =VendorDelOpt.objects.get(pk=pk)
        dl.delete()
        messages.error(request,"Successfully Deleted Vendor Delivery ")
    except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
    except Exception as e:
        logger.exception("Unable to delete Record. Unexpected Error occurred.")
        messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
    return HttpResponseRedirect(success_url)



#--------vendor payment opt-------
def vendor_dashboard_payment_option(request,vendor_slug, template_name='dashboard/vendor_dashboard_payment_option.html'):
    assert vendor_slug
    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    payment_qs =VendorPayOpt.objects.filter(vendor=vendor)
    return render(request, template_name, locals())


def add_vendor_payment_option(request,vendor_slug,template_name='dashboard/vendor_dashboard_payment_option_form.html'):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_payment_option',kwargs={"vendor_slug":vendor_slug})
    payment_qs =VendorPayOpt.objects.filter(vendor=vendor)
    instance = None
    if request.method == 'POST':
        form = VendorPayOptForm(request.POST,instance=instance,vendor_slug=vendor_slug)
        if form.is_valid():
            with transaction.atomic():
                payment_method = form.cleaned_data.get('payment_method')
                # form.save()
                # obj = form.save(commit=False)
                # obj.vendor = vendor
                # obj.save()
                VendorPayOpt.objects.create(vendor=vendor,pay_opt=payment_method)
            return HttpResponseRedirect(success_url)
      
    else:
        form = VendorPayOptForm(instance=instance,vendor_slug=vendor_slug)
    context = {'payment_qs':payment_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add Vendor Payment Option"}
    return render(request, template_name,context )


def edit_vendor_payment_option(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_payment_option_form.html'):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_payment_option',kwargs={"vendor_slug":vendor_slug})
    instance =VendorPayOpt.objects.get(pk=pk)
    initial={'payment_method':instance.pay_opt}
    if request.method == "POST":
        form = VendorPayOptForm(request.POST,initial=initial, instance=instance,vendor_slug=vendor_slug)
        if form.is_valid():
            with transaction.atomic():
                # form.save()
                payment_method = form.cleaned_data.get('payment_method')
                
                instance.pay_opt=payment_method
                instance.save()

            return HttpResponseRedirect(success_url)
    else:
        form = VendorPayOptForm(initial=initial,instance=instance,vendor_slug=vendor_slug)
    context = {'form':form,'vendor_slug':vendor_slug,'title':"Update Vendor Payment Option"}
    return render(request, template_name,context )


def delete_vendor_payment_option(request,pk,vendor_slug):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_payment_option',kwargs={"vendor_slug":vendor_slug})
    dl =VendorPayOpt.objects.get(pk=pk)
    dl.delete()
    messages.error(request,"Successfully Deleted Vendor Payment ")
    return HttpResponseRedirect(success_url)



#--------super admin delivery opt------
def super_admin_dashboard_free_shipping_ord_value(request, template_name='dashboard/super_admin_dashboard_free_shipping_ord_value.html'):

    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    freeshpord_qs =FreeShippingOrderValue.objects.all()
    return render(request, template_name, locals())


def add_free_shipping_ord_value(request,template_name='dashboard/super_admin_dashboard_free_shipping_ord_value_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('super_admin_dashboard_free_shipping_ord_value')
    freeshpord_qs =FreeShippingOrderValue.objects.all()
    
    if request.method == 'POST':
        form = FreeShippingOrderValueForm(request.POST,request.FILES)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = FreeShippingOrderValueForm()
    context = {'freeshpord_qs':freeshpord_qs,'form':form,'title':"Add Free Shipping Order Value"}
    return render(request, template_name,context )


def edit_free_shipping_ord_value(request,pk,template_name='dashboard/super_admin_dashboard_free_shipping_ord_value_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('super_admin_dashboard_free_shipping_ord_value')
    instance =FreeShippingOrderValue.objects.get(pk=pk)
    if request.method == "POST":
        form = FreeShippingOrderValueForm(request.POST,request.FILES, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = FreeShippingOrderValueForm(instance=instance)
    context = {'form':form,'title':"Update Free Shipping Order Value"}
    return render(request, template_name,context )


def delete_free_shipping_ord_value(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('super_admin_dashboard_free_shipping_ord_value')
    dl =FreeShippingOrderValue.objects.get(pk=pk)
    dl.delete()
    messages.error(request,"Successfully Deleted Free Shipping Order Value ")
    return HttpResponseRedirect(success_url)



# venfreeshpordval
# free_shipping_order_value
#--------Vendor FreeShippingOrderValue-------
def vendor_dashboard_freeshpordval(request,vendor_slug, template_name='dashboard/vendor_dashboard_freeshpordval.html'):
    assert vendor_slug
    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    venfreeshp_qs =VenFreeShpOrdVal.objects.filter(vendor=vendor)
    return render(request, template_name, locals())


def add_vendor_freeshpordval(request,vendor_slug,template_name='dashboard/vendor_dashboard_freeshpordval_form.html'):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_freeshpordval',kwargs={"vendor_slug":vendor_slug})
    venfreeshp_qs =VenFreeShpOrdVal.objects.filter(vendor=vendor)
    
    if request.method == 'POST':
        form = VenFreeShpOrdValForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                # form.save()
                obj = form.save(commit=False)
                obj.vendor = vendor
                obj.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = VenFreeShpOrdValForm()
    context = {'venfreeshp_qs':venfreeshp_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add Free Shipping Order value"}
    return render(request, template_name,context )


def edit_vendor_freeshpordval(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_freeshpordval_form.html'):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_freeshpordval',kwargs={"vendor_slug":vendor_slug})
    instance =VenFreeShpOrdVal.objects.get(pk=pk)
    if request.method == "POST":
        form = VenFreeShpOrdValForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = VenFreeShpOrdValForm(instance=instance)
    context = {'form':form,'vendor_slug':vendor_slug,'title':"Update Free Shipping Order value"}
    return render(request, template_name,context )


def delete_vendor_freeshpordval(request,pk,vendor_slug):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_freeshpordval',kwargs={"vendor_slug":vendor_slug})
    dl =VenFreeShpOrdVal.objects.get(pk=pk)
    dl.delete()
    messages.error(request,"Successfully Deleted Free Shipping Order Value ")
    return HttpResponseRedirect(success_url)



from django.core.management import call_command
from django.core.management.base import BaseCommand


def vendor_dashboard_update_index(request,vendor_slug):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)
    # call_command("clear_index", **clear_options)
    if request.is_ajax():
        call_command("update_index")
        data ={
        'msg':messages.success(request,"Successfully Updated index ")
        }
        return JsonResponse(data)

    # success_url = reverse('vendor_dashboard_catalog_setup',kwargs={"vendor_slug":vendor_slug})
    # messages.success(request,"Successfully Updated index ")
    return redirect('vendor_dashboard_catalog_setup', vendor_slug=vendor_slug)


from django.conf import settings

#------VendorZipCode Crud ---------

def vendor_dashboard_zipcode_download_data(request,vendor_slug):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="vendor_zipcodes.csv"'  
    zipcode_qs = VendorZipCode.objects.filter(vendor__slug=vendor_slug) 
    writer = csv.writer(response) 
    print(zipcode_qs) 
    if settings.ECOMM_COUNTRY == "UK":
        writer.writerow(['header_row','outward_code','radius','delivery_within_days'])  
    else:
        writer.writerow(['header_row','zipcode','delivery_within_days'])  
    for zp in zipcode_qs:
        if settings.ECOMM_COUNTRY == "UK":
            writer.writerow(['',zp.outward_code,zp.radius,zp.delivery_within_days])  
        else:
            writer.writerow(['',zp.zipcode,zp.delivery_within_days])  
    return response  

def vendor_dashboard_zipcode_download_csvfile(request,vendor_slug):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="vendor_zipcodes.csv"'  
    zipcode_qs = VendorZipCode.objects.filter(vendor__slug=vendor_slug) 
    writer = csv.writer(response)  
    if settings.ECOMM_COUNTRY == "UK":
        writer.writerow(['header_row','outward_code','radius','delivery_within_days'])  
    else:
        writer.writerow(['header_row','zipcode','delivery_within_days'])
    return response

def vendor_dashboard_zipcodes(request,vendor_slug, template_name='dashboard/vendor_dashboard_zipcodes.html'):
    
    use_shared_catalog = USE_SHARED_CATALOG
    assert vendor_slug
    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)
    ecomm_country= settings.ECOMM_COUNTRY
    zipcodes_qs =VendorZipCode.objects.filter(vendor=vendor)
    if request.method == 'POST' and request.is_ajax() :
        # if USE_SHARED_CATALOG == True:
        #     return JsonResponse({'message':messages.success(request,'not allowed to make changes')})
        # else:
        form = CsvImportForm(request.POST,request.FILES)
        if form.is_valid():
            csvfile = form.cleaned_data.get("csv_file")
            errors, message = import_vendor_zipcodes(csvfile,vendor)
            # success_url = reverse('vendor_dashboard_zipcodes',kwargs={"vendor_slug":vendor_slug})
            # print(message,errors,'msssssssss')
            data ={
            'message':None
            }
            if errors:
                # messages.error(request,errors)
                data.update({'message':messages.error(request,errors)})
            else:
                # messages.success(request,message)
                data.update({'message':messages.success(request,message)})

            return JsonResponse(data)

    else:
        form = CsvImportForm()
        context = {'form':form,}
        return render(request, template_name,locals() )

    return render(request, template_name, locals())


def add_vendor_zipcodes(request,vendor_slug,template_name='dashboard/vendor_dashboard_zipcodes_form.html'):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_zipcodes',kwargs={"vendor_slug":vendor_slug})
    zipcodes_qs =VendorZipCode.objects.filter(vendor=vendor)
    
    if request.method == 'POST':
        form = VendorZipCodeForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                # form.save()
                obj = form.save(commit=False)
                obj.vendor = vendor
                obj.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = VendorZipCodeForm()
    context = {'zipcodes_qs':zipcodes_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add Vendor Zipcode"}
    return render(request, template_name,context )


def edit_vendor_zipcodes(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_zipcodes_form.html'):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_zipcodes',kwargs={"vendor_slug":vendor_slug})
    instance =VendorZipCode.objects.get(pk=pk)
    if request.method == "POST":
        form = VendorZipCodeForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = VendorZipCodeForm(instance=instance)
    context = {'form':form,'vendor_slug':vendor_slug,'title':"Update Vendor Zipcode"}
    return render(request, template_name,context )


def delete_vendor_zipcodes(request,pk,vendor_slug):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_zipcodes',kwargs={"vendor_slug":vendor_slug})
    dl =VendorZipCode.objects.get(pk=pk)
    dl.delete()
    messages.error(request,"Successfully Deleted Free Shipping Order Value ")
    return HttpResponseRedirect(success_url)


import os
import json

def vendor_dashboard_upload_image(request,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_image_upload.html'):
    use_shared_catalog = USE_SHARED_CATALOG
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)
    success_url = reverse('vendor_dashboard_upload_image',kwargs={"vendor_slug":vendor_slug})
    msg = request.GET.get('msg',None)
    if msg:
        message = "Image Uploaded Successfully"
        messages.success(request,message)

    if request.method == 'POST':
        response = {'files': []}
        # Loop through our files in the files list uploaded
        with transaction.atomic():
            for image in request.FILES.getlist('file'):
                # Create a new entry in our database
                new_image = Picture(title=image.name,vendor=vendor)
                # Save the image using the model's ImageField settings
                # print image.name, image.file, image.size

                filename, ext = os.path.splitext(image.name)
                new_image.file.save(
                    "%s-%s%s" % (image.name, datetime.now(), ext), image)
                new_image.save()
                # Save output for return as JSON
                picture_qs =Picture.objects.filter(vendor=vendor)
                # message = "Image Uploaded Successfully"
                response['files'].append({
                    'name': '%s' % image.name,
                    'size': '%d' % image.size,
                    'url': '%s' % new_image.file.url,
                    'thumbnailUrl': '%s' % new_image.file.url,
                    'deleteUrl': '\/image\/delete\/%s' % image.name,
                    "deleteType": 'DELETE',
                    "picture_qs": list(picture_qs.values()),
                    # 'message':messages.success(request,message),
                })
            # response['files'].append({'message':messages.success(request,message),
            #     })
            # return render(request, template_name,locals() )
        return HttpResponse(json.dumps(response), content_type='application/json')
    if USE_SHARED_CATALOG == True:
        picture_qs =Picture.objects.all()
    else:
        picture_qs =Picture.objects.filter(vendor=vendor)

    return render(request, template_name,locals() )


def delete_vendor_dashboard_upload_image(request,pk,vendor_slug):
    if USE_SHARED_CATALOG == True:
        return render(request,'404.html')
    else:
        assert vendor_slug

        allow_admin_users_only(request)
        vendor = get_object_or_404(Vendor, slug=vendor_slug)
        vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

        success_url = reverse('vendor_dashboard_upload_image',kwargs={"vendor_slug":vendor_slug})
        dl =Picture.objects.get(pk=pk)
        dl.delete()
        messages.error(request,"Successfully Deleted Picture")
        return HttpResponseRedirect(success_url)


def super_admin_dashboard_upload_image(request,template_name='dashboard/super_admin_dashboard_catalog_setup_image_upload.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('super_admin_dashboard_upload_image')
    picture_qs =Picture.objects.all()
    msg = request.GET.get('msg',None)
    if msg:
        message = "Image Uploaded Successfully"
        messages.success(request,message)

    if request.method == 'POST':
        response = {'files': []}
        # Loop through our files in the files list uploaded

        if USE_SHARED_CATALOG == True:
            # pass
            prod_records = Product.objects.all()
            prod_record_dict = {}
            for prod_record in prod_records:
                prod_record_dict[prod_record.prod_id] = prod_record

        with transaction.atomic():

            for image in request.FILES.getlist('file'):

                if USE_SHARED_CATALOG == True:
                    image_name_str = image.name
                    image_name_parts = image_name_str.split(".")
                    image_name_with_idx = image_name_parts[0]
                    file_extension = image_name_parts[1]
                    image_names = image_name_with_idx.split("_")
                    image_name = image_names[0]
                    image_idx = None
                    if len(image_names)>1:
                        image_idx = image_names[1]
                    if image_name in prod_record_dict.keys():
                        # print(image_name, file_extension,"name and extensions split", image_idx)
                        product_rec = prod_record_dict.get(image_name)
                        if product_rec:
                            if not image_idx:
                                product_rec.image = image
                            else:
                                if int(image_idx) == 1:
                                    product_rec.image = image
                                elif int(image_idx) == 2:
                                    product_rec.image2 = image
                                elif int(image_idx) == 3:
                                    product_rec.image3 = image
                                else:
                                    product_rec.image4 = image
                        product_rec.save()
                # Create a new entry in our database

                new_image = Picture(title=image.name)
                # Save the image using the model's ImageField settings
                # print image.name, image.file, image.size

                filename, ext = os.path.splitext(image.name)
                new_image.file.save(
                    "%s-%s%s" % (image.name, datetime.now(), ext), image)
                new_image.save()
                # Save output for return as JSON
                # message = "Image Uploaded Successfully"
                
                response['files'].append({
                    'name': '%s' % image.name,
                    'size': '%d' % image.size,
                    'url': '%s' % new_image.file.url,
                    'thumbnailUrl': '%s' % new_image.file.url,
                    'deleteUrl': '\/image\/delete\/%s' % image.name,
                    "deleteType": 'DELETE',
                    "picture_qs": list(picture_qs.values()),
                    # 'message':messages.success(request,message),

                })

            # return render(request, template_name,locals() )
        return HttpResponse(json.dumps(response), content_type='application/json')

    return render(request, template_name,locals() )


def delete_super_admin_dashboard_upload_image(request,pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('super_admin_dashboard_upload_image')
    dl =Picture.objects.get(pk=pk)
    dl.delete()
    messages.error(request,"Successfully Deleted Picture")
    return HttpResponseRedirect(success_url)

def vendor_dashboard_image_csvfile(request,vendor_slug):
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="image_slug-{}.csv"'.format(vendor_title)  
    image_qs = Picture.objects.filter(vendor__slug=vendor_slug).order_by('title')
    writer = csv.writer(response)  
    writer.writerow(['Title','Slug',])  
    for image in image_qs:
        writer.writerow([image.title,image.slug,])  
    return response

def superadmin_dashboard_image_csvfile(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="image_slug.csv"'  
    image_qs = Picture.objects.all().order_by('title')
    writer = csv.writer(response)  
    writer.writerow(['Title','Slug','Store'])  
    for image in image_qs:
        if image.vendor:
            writer.writerow([image.title,image.slug,image.vendor.title])  
        else:
            writer.writerow([image.title,image.slug,''])  
    return response



from .forms import VendorShippingChargesGroupForm,ShippingChargesSlabForm,SuperVendorShippingChargesGroupForm

def vendor_dashboard_catalog_setup_shipping_charges(request,vendor_slug, template_name='dashboard/vendor_dashboard_catalog_setup_shipping_charges.html'):
    use_shared_catalog = USE_SHARED_CATALOG
    assert vendor_slug
    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    ven_shipping_charges = VendorShippingChargesGroup.objects.filter(vendor=vendor)
    return render(request, template_name, locals())



# ShippingChargesSlabFormset= inlineformset_factory(VendorShippingChargesGroup,ShippingChargesSlab,form=ShippingChargesSlabForm,can_delete=True,fields='__all__', extra=1)
ShippingChargesSlabFormset= modelformset_factory(ShippingChargesSlab,form=ShippingChargesSlabForm,can_delete=True, extra=1)


def vendor_dashboard_catalog_setup_add_shipping_charges(request,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_shipping_charges_form.html'):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request, '404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_shipping_charges',kwargs={"vendor_slug":vendor_slug})
        vendor = get_object_or_404(Vendor, slug=vendor_slug)
        ven_shipping_charges = VendorShippingChargesGroup.objects.filter(vendor=vendor)

        if request.method == 'POST':
            form = VendorShippingChargesGroupForm(request.POST,vendor_slug=vendor_slug)
            slab_formset =ShippingChargesSlabFormset(request.POST,prefix='slab')
            
            if form.is_valid() and slab_formset.is_valid():
                with transaction.atomic():
                    shp_chrg_group = form.save(commit=False)
                    shp_chrg_group.vendor=vendor
                    shp_chrg_group.save()
                    for slab_form in slab_formset:
                        slab = slab_form.cleaned_data
                        if slab:
                            shp_chrg_slab = slab_form.save(commit=False)
                            shp_chrg_slab.vendor_shipping_charges_group = shp_chrg_group
                            shp_chrg_slab.save()

                return HttpResponseRedirect(success_url)

        else:
            form = VendorShippingChargesGroupForm(vendor_slug=vendor_slug)
            slab_formset =ShippingChargesSlabFormset(prefix='slab',queryset=ShippingChargesSlab.objects.none())
        
        context = {'ven_shipping_charges':ven_shipping_charges,'vendor_slug':vendor_slug,'form':form,'slab_formset':slab_formset,'title':"Add Shipping Charges Group"}
        return render(request, template_name,context )



def vendor_dashboard_catalog_setup_edit_shipping_charges(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_shipping_charges_form.html'):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request,'404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_shipping_charges',kwargs={"vendor_slug":vendor_slug})
        instance = VendorShippingChargesGroup.objects.get(pk=pk)
        vendor = get_object_or_404(Vendor, slug=vendor_slug)
        slab_insance = ShippingChargesSlab.objects.filter(vendor_shipping_charges_group=instance)
        # print(slab_insance.count())
        
        if request.method == 'POST':
            form = VendorShippingChargesGroupForm(request.POST,vendor_slug=vendor_slug,instance=instance)
            slab_formset =ShippingChargesSlabFormset(request.POST,prefix='slab')
       
            if form.is_valid() and slab_formset.is_valid():
                with transaction.atomic():
                    shp_chrg_group = VendorShippingChargesGroup.objects.filter(id=pk).update(vendor=vendor,**form.cleaned_data)
                    for s_form in slab_formset:
                        if s_form.cleaned_data.get('id'):
                            if not s_form.cleaned_data.get('DELETE'):
                                s_up_dict= s_form.cleaned_data.copy()
                                s_up_dict['id']=s_form.cleaned_data.get('id').id
                                s_up_dict.pop('DELETE')
                                ShippingChargesSlab.objects.filter(id=s_form.cleaned_data.get('id').id).update(**s_up_dict)
                            else:
                                ShippingChargesSlab.objects.filter(id=s_form.cleaned_data.get('id').id).delete()
                        else:
                            # pass
                            if s_form.cleaned_data.get('shipping_charge_type'):
                                # print(s_form.cleaned_data, instance)
                                s_insta = s_form.save(commit=False)
                                s_insta.vendor_shipping_charges_group_id = instance.id 
                                s_insta.save()
                return HttpResponseRedirect(success_url)
            else:
                print(form.errors)
                print(slab_formset.errors)

        else:
            form = VendorShippingChargesGroupForm(vendor_slug=vendor_slug,instance=instance)
            slab_formset =ShippingChargesSlabFormset(prefix='slab',queryset=slab_insance)
        context = {'instance':instance,'vendor_slug':vendor_slug,'form':form,'slab_formset':slab_formset,'title':"Update Shipping Charges Group"}
        return render(request, template_name,context )



def delete_vendor_dashboard_catalog_setup_shipping_charges(request,pk,vendor_slug):
    allow_admin_users_only(request)

    if USE_SHARED_CATALOG == True:
        return render(request,'404.html')
    else:
        success_url = reverse('vendor_dashboard_catalog_setup_shipping_charges',kwargs={"vendor_slug":vendor_slug})
        instance = VendorShippingChargesGroup.objects.get(pk=pk)
        vendor = get_object_or_404(Vendor, slug=vendor_slug)

        dl =VendorShippingChargesGroup.objects.get(pk=pk)
        dl.delete()
        messages.success(request,"Successfully Deleted Shipping Charges Group")
        return HttpResponseRedirect(success_url)



def super_admin_catalog_setup_shipping_charges(request, template_name='dashboard/super_admin_catalog_setup_shipping_charges.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    ven_shipping_charges = VendorShippingChargesGroup.objects.all()
    return render(request, template_name, locals())

ShippingChargesSlabFormset= modelformset_factory(ShippingChargesSlab,form=ShippingChargesSlabForm,can_delete=True, extra=1)

def super_admin_catalog_setup_add_shipping_charges(request,template_name='dashboard/super_admin_catalog_setup_shipping_charges_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('super_admin_catalog_setup_shipping_charges')
    ven_shipping_charges = VendorShippingChargesGroup.objects.all()
    if request.method == 'POST':
        form = SuperVendorShippingChargesGroupForm(request.POST)
        slab_formset =ShippingChargesSlabFormset(request.POST,prefix='slab')
        
        if form.is_valid() and slab_formset.is_valid():
            with transaction.atomic():
                shp_chrg_group = form.save()
                for slab_form in slab_formset:
                    slab = slab_form.cleaned_data
                    if slab:
                        shp_chrg_slab = slab_form.save(commit=False)
                        shp_chrg_slab.vendor_shipping_charges_group = shp_chrg_group
                        shp_chrg_slab.save()

            return HttpResponseRedirect(success_url)

    else:
        form = SuperVendorShippingChargesGroupForm()
        slab_formset =ShippingChargesSlabFormset(prefix='slab',queryset=ShippingChargesSlab.objects.none())
    
    context = {'ven_shipping_charges':ven_shipping_charges,'form':form,'slab_formset':slab_formset,'title':"Add Shipping Charges Group"}
    return render(request, template_name,context )



def super_admin_catalog_setup_edit_shipping_charges(request,pk,template_name='dashboard/super_admin_catalog_setup_shipping_charges_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('super_admin_catalog_setup_shipping_charges')
    instance = VendorShippingChargesGroup.objects.get(pk=pk)
    slab_insance = ShippingChargesSlab.objects.filter(vendor_shipping_charges_group=instance)
    
    if request.method == 'POST':
        form = SuperVendorShippingChargesGroupForm(request.POST,instance=instance)
        slab_formset =ShippingChargesSlabFormset(request.POST,prefix='slab')
   
        if form.is_valid() and slab_formset.is_valid():
            with transaction.atomic():
                shp_chrg_group = VendorShippingChargesGroup.objects.filter(id=pk).update(**form.cleaned_data)
                for s_form in slab_formset:
                    if s_form.cleaned_data.get('id'):
                        if not s_form.cleaned_data.get('DELETE'):
                            s_up_dict= s_form.cleaned_data.copy()
                            s_up_dict['id']=s_form.cleaned_data.get('id').id
                            s_up_dict.pop('DELETE')
                            ShippingChargesSlab.objects.filter(id=s_form.cleaned_data.get('id').id).update(**s_up_dict)
                        else:
                            ShippingChargesSlab.objects.filter(id=s_form.cleaned_data.get('id').id).delete()
                    else:
                        # pass
                        if s_form.cleaned_data.get('shipping_charge_type'):
                            # print(s_form.cleaned_data, instance)
                            s_insta = s_form.save(commit=False)
                            s_insta.vendor_shipping_charges_group_id = instance.id
                            s_insta.save()
            return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
            print(slab_formset.errors)

    else:
        form = SuperVendorShippingChargesGroupForm(instance=instance)
        slab_formset =ShippingChargesSlabFormset(prefix='slab',queryset=slab_insance)
        
    context = {'instance':instance,'form':form,'slab_formset':slab_formset,'title':"Update Shipping Charges Group"}
    return render(request, template_name,context )


def delete_super_admin_catalog_setup_shipping_charges(request,pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('super_admin_catalog_setup_shipping_charges')
    dl =VendorShippingChargesGroup.objects.get(pk=pk)
    dl.delete()
    messages.success(request,"Successfully Deleted Shipping Charges Group")
    return HttpResponseRedirect(success_url)




def vendor_dashboard_mng_shipment(request, vendor_slug=None, template_name='dashboard/vendor_dashboard_mng_shipment.html'):
    allow_admin_users_only(request)

    # vendor_slug = None
    vendor_admin = None
    order_list = None
    vendor_title = Vendor.objects.get(slug=vendor_slug).title
    order_status = None

    # if this is a POST request we need to process the form data
    if request.method == 'POST':
        # create a form instance and populate it with data from the request:
        form = OrderFilterForm(request.POST)
        # check whether it's valid:
        if form.is_valid():
            # process the data in form.cleaned_data as required
            # ...
            # redirect to a new URL:
            # return HttpResponseRedirect('/thanks/')
            order_status = form.cleaned_data.get(
                'order_status', Order.SUBMITTED)

    # if a GET (or any other method) we'll create a blank form
    else:
        initial = {'order_status': Order.SUBMITTED, }
        order_status = Order.SUBMITTED
        form = OrderFilterForm(initial=initial)

    orders = Order.objects.filter(status__in=[order_status],del_api_enum="self",).select_related('vendor').select_related('vendor_city').select_related('coupon')

    for ords in orders:
        if request.user.is_staff == True and request.user.is_superuser == False and ords.visible_to_vendor==True:

            vendor_admin = get_object_or_404(
                VendorAdminUser.objects.select_related(), user=request.user)
            vendor_slug = vendor_admin.vendor.slug

            if settings.ECOMM_COUNTRY == "UK":
                order_list = Order.objects.filter(status__in=[order_status],del_api_enum="self", vendor__slug=vendor_slug).select_related('vendor')
            else:
                order_list = Order.objects.filter(status__in=[order_status],del_api_enum="self", vendor__slug=vendor_slug,visible_to_vendor=True).select_related('vendor')
            # pending_orders = Order.objects.filter( status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.CANCELLED], vendor__slug=vendor_slug)

        if request.user.is_superuser == True:
            if vendor_slug :
                order_list = Order.objects.filter(
                    status__in=[order_status],del_api_enum="self", vendor__slug=vendor_slug).select_related('vendor')
            else:
                order_list = Order.objects.filter(
                    status__in=[order_status],del_api_enum="self",).select_related('vendor')

        # pending_orders = Order.objects.filter( status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.CANCELLED])

    return render(request, template_name, locals())


from checkout.models import Consignment, DelAddress, DelContactInfo, DelChoiceSvcCodeMap
from django.core.files import File

@attr.s
class ConsignOrder(object):
   order = attr.ib()
   consign_num = attr.ib(default=None)
        
def vendor_dashboard_mng_dhl_shipment(request, vendor_slug=None, template_name='dashboard/vendor_dashboard_mng_dhl_shipment.html'):

    allow_admin_users_only(request)

    context = {'vendor_slug':vendor_slug,}
    vendor = Vendor.objects.get(slug=vendor_slug)
    order_qs=Order.objects.filter(vendor__slug = vendor_slug, del_api_enum="dhl_uk", status=Order.SUBMITTED)
    order_dict = {}
    for order in order_qs :
        order_dict[order.id] = order
    if request.method == "POST":
        postdata = request.POST.copy()
        order_id = postdata.get('order_id', None)
        # print("order id is", order_id, order_dict.keys())
        order = order_dict.get(int(order_id))
        # print(order,"is order")
        collectrequests = CollectionRequest.objects.filter(vendor__slug=vendor_slug).order_by('-collection_date')
        collectrequest_instance  = collectrequests[0]
        # print(collectrequest_instance.collection_date)

        items_count = order.order_items.all().count()
        vendor_del_api_config_qs  = VendorDelApiParam.objects.filter(vendor_del_api__vendor_id=vendor.id)
        del_choice = order.del_choice
        svc_code = order.svc_code

        service_key_inst = DelChoiceSvcCodeMap.objects.get(del_choice=del_choice, svc_code=svc_code)
        service_key = service_key_inst.code 

        vd_dict = {}
        for vd in vendor_del_api_config_qs:
            vd_dict[vd.key.name] = vd.val

        try:
            dhlauthtoken = DhlAuthToken.objects.get(vendor_id=vendor.id)
            account_no =dhlauthtoken.account_no
            auth_token =dhlauthtoken.auth_token
        except Exception as e:
            print(e,"auth token record error")
            auth_dict = get_authtoken(request, vd_dict)
            auth_token = auth_dict.get('auth_token',None)
            account_no = auth_dict.get('account_no',None)
            dhlauthtoken = DhlAuthToken.objects.create(vendor_id=vendor.id, auth_token=auth_token,account_no=account_no)
        if dhlauthtoken:
            if not dhlauthtoken.is_valid:
                auth_dict = get_authtoken(request, vd_dict)
                auth_token = auth_dict.get('auth_token',None)
                account_no = auth_dict.get('account_no',None)
                dhlauthtoken.auth_token = auth_token
                dhlauthtoken.account_no = account_no
                dhlauthtoken.is_valid = True
                dhlauthtoken.save()


            # dhlauthtoken = DhlAuthToken.objects.get(vendor_id=vendor_id)
            # now = datetime.now(timezone.utc)
            # if now-timedelta(hours=24) <= dhlauthtoken.modified <= now:
            #     print("ok")
            # else:
        # print(dhlauthtoken.auth_token)
        collection_job_number  = collectrequest_instance.collection_job_number
        total_weight = int(ceil(order.get_total_weight())/1000)
        if not total_weight:
            total_weight = 1
        domesticconsignment = DomesticConsignment(user_name=vd_dict.get('username',None), 
            # authentication_token="dhlauthtoken.auth_token", 
            authentication_token=dhlauthtoken.auth_token, 
            account_number=dhlauthtoken.account_no, 
            service_key=service_key, 
            items=items_count, 
            total_weight=total_weight, 
            customer_reference=order.id, 
            alternative_reference="PO 45678", 
            extended_cover_units=1, 
            exchange_on_delivery=False, 
            bookin=False, 
            in_box_return=False,
            label_format="PDF200dpi6x4"
            )
        collectioninfo = CollectionInfo(col_job_num=collection_job_number)
        domesticconsignment.set_collection_info(collectioninfo)

        delivery = Delivery(local_contact_name=order.shipping_name, 
              # local_contact_number= "7541972757", 
              local_contact_number=order.phone, 
              contact_number_type="mobile", 
              local_contact_email=order.email, 
              special_instructions1="special instructions", 
              secure_location=None)
        del_address = Address(address_type="doorstep", business_name=order.shipping_name, address1=order.shipping_address_1, address2=order.shipping_address_2, address3="", postal_town=order.shipping_county, county=order.shipping_county, postcode=order.shipping_zip, country_code="GBR",service_point_id="")

        delivery.add_delivery_addresses(del_address)

        domesticconsignment.set_delivery(delivery)

        parcel = Parcel(length = 10, width = 11, height = 12)

        domesticconsignment.add_parcels(parcel)

        recipient = Recipient(contact_name=order.billing_name, contact_email=order.email, contact_number=order.phone, pre_delivery_notification_type="email")


        rec_address = Address(address_type="residential", business_name=order.shipping_name, address1=order.shipping_address_1, address2=order.shipping_address_2, address3= "", postal_town=order.shipping_county, county=order.shipping_county, postcode=order.shipping_zip, country_code="GBR")

        recipient.set_recipient_address(rec_address)

        # inboxreturndetail  = InboxReturnDetail(return_account_number="R123456", return_customer_reference="RMA 9876", label_format="PDF200dpi6x4")
            
        #   returncustomsdeclaration = ReturnCustomsDeclaration(description_of_goods="vegetables", total_value="27.99", currency_code="GBP")

        #   inboxreturndetail.set_return_customs_declaration(returncustomsdeclaration)

        #   domesticconsignment.set_inbox_return_detail(inboxreturndetail)

        domesticconsignment.set_recipient(recipient)
        r3 = domesticconsignment.post(vd_dict.get('secret',None))
        # print(r3.__dict__,"assfsfg")
        if r3.status_code == 401:
            dhlauthtoken.is_valid =  False
            dhlauthtoken.save()
            print("invalid authtoken")
        else:
            r3_dict = r3.json()
            identifiers = r3_dict.get("identifiers")
            if identifiers:
                for identifier in identifiers:
                    if identifier.get('identifierType') and identifier.get('identifierType') == 'consignmentNumber':

                        consignment_number = identifier.get('identifierValue')
                # label_base64  = 
                label_strs = r3_dict.get("labels")
                for label_str in label_strs:
                    # print(len(label_str))
                    label_file = domesticconsignment.get_pdf_file(label_str)
                    # print(label_file.name, type(label_file), label_file.__dict__)
                with transaction.atomic():
                    consignment_instance  = Consignment.objects.create(collection_req=collectrequest_instance, consignment_number=consignment_number, service_key=service_key, order=order , total_weight=total_weight)
                    consignment_instance.label_file = File(label_file)
                    consignment_instance.save()


    context.update({'order_list':order_qs, 'vendor_title':vendor.title})
    return render(request, template_name, context)

def collection_requests(request, vendor_slug=None, template_name='dashboard/collection_requests.html'):

    allow_admin_users_only(request)

    # if not (request.user.is_authenticated and request.user.is_staff == True):
    #     return render(request, '404.html')

    context = {'vendor_slug':vendor_slug,}
    vendor_title = Vendor.objects.get(slug=vendor_slug).title
    # order_qs=Order.objects.filter(vendor__slug = vendor_slug, del_api_enum="dhl_uk", status=Order.SUBMITTED)
    context.update({'order_list':[], 'vendor_title':vendor_title})
    return render(request, template_name, context)

def vendor_dashboard_mng_shipment_shipped(request, vendor_slug=None, template_name='dashboard/vendor_dashboard_mng_shipment_shipped.html'):
    allow_admin_users_only(request)

    context = {'vendor_slug':vendor_slug,}
    vendor_title = Vendor.objects.get(slug=vendor_slug).title
    order_qs=Order.objects.filter(vendor__slug = vendor_slug)
    context.update({'order_list':order_qs, 'vendor_title':vendor_title})
    return render(request, template_name, context)

def vendor_dashboard_mng_shipment_cancelled(request, vendor_slug=None, template_name='dashboard/vendor_dashboard_mng_shipment_cancelled.html'):
    allow_admin_users_only(request)

    # if not (request.user.is_authenticated and request.user.is_staff == True):
    #     return render(request, '404.html')

    context = {'vendor_slug':vendor_slug,}
    vendor_title = Vendor.objects.get(slug=vendor_slug).title
    order_qs=Order.objects.filter(vendor__slug = vendor_slug)
    context.update({'order_list':order_qs, 'vendor_title':vendor_title})
    return render(request, template_name, context)

def vendor_dashboard_mng_shipment_onhold(request, vendor_slug=None, template_name='dashboard/vendor_dashboard_mng_shipment_onhold.html'):

    allow_admin_users_only(request)
    # if not (request.user.is_authenticated and request.user.is_staff == True):
    #     return render(request, '404.html')

    context = {'vendor_slug':vendor_slug,}
    vendor_title = Vendor.objects.get(slug=vendor_slug).title
    order_qs=Order.objects.filter(vendor__slug = vendor_slug)
    context.update({'order_list':order_qs, 'vendor_title':vendor_title})
    return render(request, template_name, context)




def download_shipment_label(request, vendor_slug=None, order_id=None, template_name='dashboard/delivery_label.html'):

    allow_admin_users_only(request)

    context = {'vendor_slug':vendor_slug,}
    order=Order.objects.get(vendor__slug = vendor_slug, id=order_id)
    ship_address = ShipStationAddress(
                name=order.shipping_name,
                company=None,
                street1=order.shipping_address_1,
                street2=order.shipping_address_2,
                street3=None,
                city=order.shipping_city_name,
                state=order.shipping_county,
                postal_code=order.shipping_zip,
                country=order.shipping_country,
                phone=order.phone,
                residential=None,

                )

    ship_from_address = ShipStationAddress(
                name=order.vendor_title,
                company=order.vendor_exact_business_name,
                street1=order.vendor_addressline1,
                street2=order.vendor_addressline2,
                street3=None,
                city=order.vendor_city,
                state=order.billing_county,
                postal_code=order.vendor_zipcode,
                country=order.billing_country,
                phone=order.phone,
                residential=None,

                )
    '''
    GET THE DELIVERY RELATED PARAMAS AND DOWNLOAD THE LABEL
    '''
    # shipmentlabel = ShipmentLabel(order_id=order.id, carrier_code=order.carrier_code, service_code=order.service_code,  test_label=True,confirmation="none")
    # shipstationorder = ShipmentLabel(order_key=None, order_number=order.id, carrier_code=order.carrier_code, service_code=order.service_code, package_code=order.package_code,)
    # order_items = order.order_items.all()
    # total_weight = 0
    # for order_item in order_items:
    #     total_weight += order_item.total_weight_in_grams
    # print(total_weight, "total_weight")
    # shipstationweight = ShipStationWeight(units="grams",value=total_weight)
               
    # shipmentlabel.set_weight(shipstationweight)
               


    # # shipmentlabel.set_customer_details(order.user.username, order.email)
    # shipmentlabel.set_ship_to_address(ship_address)
    # shipmentlabel.set_ship_from_address(ship_from_address)


    # r = shipmentlabel.create_label('c87c1deac55a46d4bd82be8c48f8d20e', 'aafc37acdca845a8b6b3291101313ca5')
    # print(r, "r")
    # print(r.labelData)
    # assert False
    # context.update({'order_list':order_qs})
    return render(request, template_name, context)


# def vendor_dashboard_zipcode_download_csvfile(request,vendor_slug):
#     response = HttpResponse(content_type='text/csv')  
#     response['Content-Disposition'] = 'attachment;filename="vendor_zipcodes.csv"'  
#     zipcode_qs = VendorZipCode.objects.filter(vendor__slug=vendor_slug) 
#     writer = csv.writer(response)  
#     if settings.ECOMM_COUNTRY == "UK":
#         writer.writerow(['header_row','outward_code','radius','delivery_within_days'])  
#     else:
#         writer.writerow(['header_row','zipcode','delivery_within_days'])  
#     for zp in zipcode_qs:
#         if settings.ECOMM_COUNTRY == "UK":
#             writer.writerow(['',zp.outward_code,zp.radius,zp.delivery_within_days])  
#         else:
#             writer.writerow(['',zp.zipcode,zp.delivery_within_days])  
#     return response  

def dashboard_mng_shipment(request, template_name='dashboard/dashboard_mng_shipment.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    context = {}
    order_qs=Order.objects.filter()
    context.update({'order_list':order_qs, })
    return render(request, template_name, context)

def dashboard_mng_shipment_shipped(request, template_name='dashboard/dashboard_mng_shipment_shipped.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    context = {}
    
    order_qs=Order.objects.filter()
    context.update({'order_list':order_qs, })
    return render(request, template_name, context)

def dashboard_mng_shipment_cancelled(request, template_name='dashboard/dashboard_mng_shipment_cancelled.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    context = {}
    
    order_qs=Order.objects.filter()
    context.update({'order_list':order_qs, })
    return render(request, template_name, context)

def dashboard_mng_shipment_onhold(request, template_name='dashboard/dashboard_mng_shipment_onhold.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    context = {}
    
    order_qs=Order.objects.filter()
    context.update({'order_list':order_qs, })
    return render(request, template_name, context)


def super_admin_catalog_setup_paymentgateway(request, template_name='dashboard/super_admin_catalog_setup_paymentgateway.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    pay = PaymentGateway.objects.all()
    return render(request, template_name, locals())



PaymentGatewayParamFormset = modelformset_factory(PaymentGatewayParam,form=PaymentGatewayParamForm,can_delete=True, extra=1)


def super_admin_catalog_setup_add_paymentgateway(request,template_name='dashboard/super_admin_catalog_setup_paymentgateway_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('super_admin_catalog_setup_paymentgateway')
    # pay = PaymentGateway.objects.all()
    if request.method == 'POST':
        form=PaymentGatewayForm(request.POST)
        formset = PaymentGatewayParamFormset(request.POST,prefix='param')
        
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                pay_method = form.cleaned_data.get('payment_method')
                payment = form.save(commit=False)
                payment.payment_method =pay_method
                payment.save()
                for param_form in formset:
                    param = param_form.cleaned_data
                    if param:
                        payment_param = param_form.save(commit=False)
                        payment_param.payment_gateway = payment
                        payment_param.save()

            return HttpResponseRedirect(success_url)

    else:
        form=PaymentGatewayForm()
        formset = PaymentGatewayParamFormset(prefix='param', queryset=PaymentGatewayParam.objects.none())
    
    context = {'form':form,'slab_formset':formset,'title':"Add PaymentGateway"}
    return render(request, template_name,context )


def super_admin_catalog_setup_edit_paymentgateway(request,pk,template_name='dashboard/super_admin_catalog_setup_paymentgateway_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
   
    success_url = reverse('super_admin_catalog_setup_paymentgateway')
    instance = PaymentGateway.objects.get(pk=pk)
    param_insance = PaymentGatewayParam.objects.filter(payment_gateway=instance)
    
    if request.method == 'POST':
        form = PaymentGatewayForm(request.POST,instance=instance)
        param_formset =PaymentGatewayParamFormset(request.POST,prefix='param')
   
        if form.is_valid() and param_formset.is_valid():
            with transaction.atomic():
                pay_method = form.cleaned_data.pop('payment_method')
                py = PaymentGateway.objects.filter(id=pk).update(payment_method=pay_method,**form.cleaned_data)

                for p_form in param_formset:
                    if p_form.cleaned_data.get('id'):
                        if not p_form.cleaned_data.get('DELETE'):
                            s_up_dict= p_form.cleaned_data.copy()
                            s_up_dict['id']=p_form.cleaned_data.get('id').id
                            s_up_dict.pop('DELETE')
                            PaymentGatewayParam.objects.filter(id=p_form.cleaned_data.get('id').id).update(**s_up_dict)
                        else:
                            PaymentGatewayParam.objects.filter(id=p_form.cleaned_data.get('id').id).delete()
                    else:
                        s_insta = p_form.save(commit=False)
                        s_insta.payment_gateway = instance
                        s_insta.save()

            return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
            print(param_formset.errors)

    else:
        form = PaymentGatewayForm(instance=instance)
        param_formset =PaymentGatewayParamFormset(prefix='param',queryset=param_insance)
    context = {'instance':instance,'form':form,'slab_formset':param_formset,'title':"Update Payment gate way"}
    return render(request, template_name,context )




def delete_super_admin_catalog_setup_paymentgateway(request,pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('super_admin_catalog_setup_paymentgateway')
    dl =PaymentGateway.objects.get(pk=pk)
    dl.delete()
    messages.success(request,"Successfully Deleted Payment Gate Way")
    return HttpResponseRedirect(success_url)




def vendor_dashboard_payment_gateway(request,vendor_slug, template_name='dashboard/vendor_dashboard_paymentgateway.html'):
    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    pay = PaymentGateway.objects.filter(vendor=vendor)
    return render(request, template_name, locals())



PaymentGatewayParamFormset = modelformset_factory(PaymentGatewayParam,form=PaymentGatewayParamForm,can_delete=True, extra=1)


def vendor_dashboard_add_paymentgateway(request,vendor_slug,template_name='dashboard/vendor_dashboard_paymentgateway_form.html'):

    allow_admin_users_only(request)

    success_url = reverse('vendor_dashboard_payment_gateway',kwargs={"vendor_slug":vendor_slug})
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    pay = PaymentGateway.objects.filter(vendor=vendor)

    if request.method == 'POST':
        form = VendorPaymentGatewayForm(request.POST,vendor_slug=vendor_slug)
        param_formset =PaymentGatewayParamFormset(request.POST,prefix='param')
        
        if form.is_valid() and param_formset.is_valid():
            with transaction.atomic():
                pay_method = form.cleaned_data.get('payment_method')
                payment = form.save(commit=False)
                payment.vendor=vendor
                payment.payment_method=pay_method
                payment.save()
                for param_form in param_formset:
                    param = param_form.cleaned_data
                    if param:
                        payparam = param_form.save(commit=False)
                        payparam.payment_gateway = payment
                        payparam.save()

            return HttpResponseRedirect(success_url)

    else:
        form = VendorPaymentGatewayForm(vendor_slug=vendor_slug)
        param_formset =PaymentGatewayParamFormset(prefix='param',queryset=PaymentGatewayParam.objects.none())
    
    context = {'instance':pay,'vendor_slug':vendor_slug,'form':form,'slab_formset':param_formset,'title':"Add Payment Gateway"}
    return render(request, template_name,context )



def vendor_dashboard_edit_paymentgateway(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_paymentgateway_form.html'):
    allow_admin_users_only(request)
    success_url = reverse('vendor_dashboard_payment_gateway',kwargs={"vendor_slug":vendor_slug})
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    instance = PaymentGateway.objects.get(pk=pk)
    param_insance = PaymentGatewayParam.objects.filter(payment_gateway=instance)
    
    if request.method == 'POST':
        form = VendorPaymentGatewayForm(request.POST,vendor_slug=vendor_slug,instance=instance)
        param_formset =PaymentGatewayParamFormset(request.POST,prefix='param')
   
        if form.is_valid() and param_formset.is_valid():
            with transaction.atomic():
                pay_method = form.cleaned_data.pop('payment_method')
                p = PaymentGateway.objects.filter(id=pk).update(vendor=vendor,payment_method=pay_method,**form.cleaned_data)
                for p_form in param_formset:
                    if p_form.cleaned_data.get('id'):
                        if not p_form.cleaned_data.get('DELETE'):
                            p_up_dict= p_form.cleaned_data.copy()
                            p_up_dict['id']=p_form.cleaned_data.get('id').id
                            p_up_dict.pop('DELETE')
                            PaymentGatewayParam.objects.filter(id=p_form.cleaned_data.get('id').id).update(**p_up_dict)
                        else:
                            PaymentGatewayParam.objects.filter(id=p_form.cleaned_data.get('id').id).delete()
                    else:
                        s_insta = p_form.save(commit=False)
                        s_insta.payment_gateway = instance
                        s_insta.save()
            return HttpResponseRedirect(success_url)
        else:
            print(param_formset.errors)

    else:
        form = VendorPaymentGatewayForm(vendor_slug=vendor_slug,instance=instance)
        param_formset =PaymentGatewayParamFormset(prefix='param',queryset=param_insance)
    context = {'instance':instance,'vendor_slug':vendor_slug,'form':form,'slab_formset':param_formset,'title':"Update Payment Gateway"}
    return render(request, template_name,context )


def delete_vendor_dashboard_paymentgateway(request,pk,vendor_slug):

    allow_admin_users_only(request)
    
    success_url = reverse('vendor_dashboard_payment_gateway',kwargs={"vendor_slug":vendor_slug})
    instance = PaymentGateway.objects.get(pk=pk)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)

    dl =PaymentGateway.objects.get(pk=pk)
    dl.delete()
    messages.success(request,"Successfully Deleted Payment Gateway")
    return HttpResponseRedirect(success_url)


#---------payment option super admin-----

def super_admin_dashboard_payment_option(request, template_name='dashboard/super_admin_dashboard_payment_option.html'):
    allow_admin_users_only(request)
    payment_qs =VendorPayOpt.objects.all()
    return render(request, template_name, locals())


def super_admin_dashboard_add_payment_option(request,template_name='dashboard/super_admin_dashboard_payment_option_form.html'):
    
    allow_admin_users_only(request)
    success_url = reverse('super_admin_dashboard_payment_option')
    payment_qs =VendorPayOpt.objects.all()
    
    if request.method == 'POST':
        form = SuperAdminVendorPayOptForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                # form.save()
                payment_method = form.cleaned_data.get('payment_method')
                vendor = form.cleaned_data.get('vendor')
                is_platform = form.cleaned_data.get('is_platform')
                VendorPayOpt.objects.create(vendor=vendor,pay_opt=payment_method,is_platform=is_platform)
            return HttpResponseRedirect(success_url)
      
    else:
        form = SuperAdminVendorPayOptForm()
    context = {'payment_qs':payment_qs,'form':form,'title':"Add Payment Option"}
    return render(request, template_name,context )


def super_admin_dashboard_edit_payment_option(request,pk,template_name='dashboard/super_admin_dashboard_payment_option_form.html'):
    allow_admin_users_only(request)
    success_url = reverse('super_admin_dashboard_payment_option')
    instance =VendorPayOpt.objects.get(pk=pk)
    initial={'payment_method':instance.pay_opt,'vendor':instance.vendor,'is_platform':instance.is_platform}
    if request.method == "POST":
        form = SuperAdminVendorPayOptForm(request.POST,initial=initial, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                # form.save()
                payment_method = form.cleaned_data.get('payment_method')
                vendor = form.cleaned_data.get('vendor')
                is_platform = form.cleaned_data.get('is_platform')
                instance.pay_opt=payment_method
                instance.vendor=vendor
                instance.is_platform=is_platform
                instance.save()

            return HttpResponseRedirect(success_url)
    else:
        form = SuperAdminVendorPayOptForm(initial=initial,instance=instance)
    context = {'form':form,'title':"Update Payment Option"}
    return render(request, template_name,context )


def super_admin_dashboard_delete_payment_option(request,pk):

    allow_admin_users_only(request)

    success_url = reverse('super_admin_dashboard_payment_option')
    dl =VendorPayOpt.objects.get(pk=pk)
    dl.delete()
    messages.error(request,"Successfully Deleted Payment Option ")
    return HttpResponseRedirect(success_url)

def dhl_collection_request(request,vendor_slug, template_name='dashboard/dhl_collection_request.html'):
    assert vendor_slug
    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)


    payment_qs = CollectionRequest.objects.filter(vendor=vendor)
    return render(request, template_name, locals())

def get_authtoken(request,vd_dict):
    
    username  = vd_dict.get('username')
    password  = vd_dict.get('password')
    secret  = vd_dict.get('secret')
    authtoken_req = AuthToken(username=username, password=password)
    r = authtoken_req.get(secret)
    print("authtoken req", r.json())
    accounts = r.json()[0].get("accounts")
    account  = accounts[0]
    account_no = account.get("accountNumber")
    auth_token = r.json()[0].get("authenticationToken")

    return {
    'account_no':account_no,
    'auth_token':auth_token,
    }

def get_collection_job_number(request, col_req_obj,vd_dict):
    vendor_id = col_req_obj.vendor_id
    # print("vendior id", vendor_id)
    dhlauthtoken = None
    account_no = None
    auth_token = None
    earliest_time = col_req_obj.earliest_time.strftime('%H:%M')
    latest_time = col_req_obj.latest_time.strftime('%H:%M')
    # print(earliest_time, latest_time , type(earliest_time))

    # print(col_req_obj.earliest_time,col_req_obj.latest_time )
    try:
        dhlauthtoken = DhlAuthToken.objects.get(vendor_id=vendor_id)
        account_no =dhlauthtoken.account_no
        auth_token =dhlauthtoken.auth_token
    except Exception as e:
        print(e,"auth token record error")
        auth_dict = get_authtoken(request, vd_dict)
        auth_token = auth_dict.get('auth_token',None)
        account_no = auth_dict.get('account_no',None)
        dhlauthtoken = DhlAuthToken.objects.create(vendor_id=vendor_id, auth_token=auth_token,account_no=account_no)
    if dhlauthtoken:
        if not dhlauthtoken.is_valid:
            auth_dict = get_authtoken(request, vd_dict)
            auth_token = auth_dict.get('auth_token',None)
            account_no = auth_dict.get('account_no',None)
            dhlauthtoken.auth_token = auth_token
            dhlauthtoken.account_no = account_no
            dhlauthtoken.is_valid = True
            dhlauthtoken.save()
        # now = datetime.now(timezone.utc)
        # if now-timedelta(hours=24) <= dhlauthtoken.modified <= now:
        #     print("ok")
        # else:
        #     auth_dict = get_authtoken(request, vd_dict)
        #     auth_token = auth_dict.get('auth_token',None)
        #     account_no = auth_dict.get('account_no',None)
        #     # dhlauthtoken = DhlAuthToken.objects.get(vendor_id=vendor_id)
        #     dhlauthtoken.auth_token = auth_token
        #     dhlauthtoken.account_no = account_no
        #     dhlauthtoken.save()
        


    username  = vd_dict.get('username')
    secret  = vd_dict.get('secret')
    collectrequest = CollectRequest(
                          user_name = username,
                          authentication_token = auth_token,
                          account_number = account_no, 
                          collection_date = str(col_req_obj.collection_date),
                          closed_for_lunch = col_req_obj.closed_for_lunch,
                          earliest_time = earliest_time,
                          latest_time = latest_time,
                          special_instructions = col_req_obj.special_instructions,
                          )

    try:
        r2 = collectrequest.post(secret)
    except requests.exceptions.ConnectionError as e2:
        print(e2,"aaash")
        r2 = None

    # except Exception as e:
    #     r2 = None
        # print(type(e).__name__)
        # print(e,"r2 collect req")
        
    response = r2
    print(r2.__dict__,"ashshh",response.status_code)
    # assert False
    # if r2:
    # if response:
    print(response.status_code)
    if response.status_code == 401:
        # try:
        auth_dict = get_authtoken(request, vd_dict)
        auth_token = auth_dict.get('auth_token',None)
        account_no = auth_dict.get('account_no',None)
        dhlauthtoken = DhlAuthToken.objects.get(vendor_id=vendor_id)
        dhlauthtoken.auth_token = auth_token
        dhlauthtoken.account_no = account_no
        dhlauthtoken.is_valid = True
        dhlauthtoken.save()
        collectrequest.authentication_token = auth_token
        collectrequest.account_number = account_no
        # print(collectrequest.__dict__)
        
        r2 = collectrequest.post(secret)
        collectionjobnumber = r2.json().get("collectionJobNumber")
        booking_message = r2.json().get("bookingMessage")
        # print(collectionjobnumber)
        return {
            'collectionjobnumber':collectionjobnumber,
            'booking_message':booking_message,

        }
        # print(r2.status_code,"asagasgg")
        # except Exception as e:
            # raise e
            # print(e,"aasasasja")
    elif response.status_code == 200:
        # print("collection req", r2.json())
        collectionjobnumber = r2.json().get("collectionJobNumber")
        booking_message = r2.json().get("bookingMessage")
        # print(collectionjobnumber)
        return {
            'collectionjobnumber':collectionjobnumber,
            'booking_message':booking_message,

        }
    else:
        error_values = r2.json().get("Errors").values()
        text_errors = []
        for error in error_values:
            text_errors.append(error)
        print(text_errors)
        # assert False
        return {
        'errors':text_errors
        }
    # else:
    #     return {}


    # if dhlauthtoken:
    #     if dhlauthtoken.auth_token != auth_token:
    #         dhlauthtoken.auth_token = auth_token
    #         dhlauthtoken.account_no = account_no
    #         dhlauthtoken.save()
    #     else:
    #         pass

    # else:
    #     dhlauthtoken = DhlAuthToken.objects.create(vendor_id=vendor_id, auth_token=auth_token,account_no=account_no)
     
    # return dhlauthtoken.auth_token, dhlauthtoken.account_no


def add_dhl_collection_request(request,vendor_slug,template_name='dashboard/dhl_collection_request_form.html'):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('dhl_collection_request',kwargs={"vendor_slug":vendor_slug})
    payment_qs = CollectionRequest.objects.filter(vendor=vendor)
    instance = None
    if request.method == 'POST':
        form = CollectionRequestForm(request.POST,instance=instance, vendor_slug=vendor_slug)
        if form.is_valid():
            with transaction.atomic():
                # payment_method = form.cleaned_data.get('payment_method')
                obj = form.save(commit=False)
                obj.vendor = vendor
                # obj.save()
                # form.save(commit=False)

                vendor_del_api_config_qs  = VendorDelApiParam.objects.filter(vendor_del_api__vendor_id=vendor.id)
                vd_dict = {}
                for vd in vendor_del_api_config_qs:
                    vd_dict[vd.key.name] = vd.val
                
                collect_dict = {}
                try:
                    collect_dict = get_collection_job_number(request, obj, vd_dict)
                except Exception as e:
                    logger.exception('Unable to add collection request. %s'%e)
                    messages.error(request,"Unable to add collect request. %s" %e)

                collectionjobnumber = collect_dict.get('collectionjobnumber')
                booking_message = collect_dict.get('booking_message')
                if "errors" in collect_dict.keys():
                    form = CollectionRequestForm(request.POST,instance=instance, vendor_slug=vendor_slug)
                    context = {'payment_qs':payment_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add DHL Collection request","msgs":collect_dict.get("errors")[0]}
                    return render(request, template_name, context )
                if collectionjobnumber:
                    if obj.collection_job_number != collectionjobnumber:
                        obj.collection_job_number = collectionjobnumber
                        obj.booking_message = booking_message
                        obj.save()
                else:
                    form = CollectionRequestForm(request.POST,instance=instance, vendor_slug=vendor_slug)
                    context = {'payment_qs':payment_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add DHL Collection request","msgs":['Can not create collection request! ',' Please try after some times']}
                    return render(request, template_name, context )


            return HttpResponseRedirect(success_url)
      
    else:
        form = CollectionRequestForm(instance=instance, vendor_slug=vendor_slug)
    context = {'payment_qs':payment_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add DHL Collection request"}
    return render(request, template_name,context )


def edit_dhl_collection_request(request,pk,vendor_slug,template_name='dashboard/dhl_collection_request_form.html'):
    # assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('dhl_collection_request',kwargs={"vendor_slug":vendor_slug})
    instance = CollectionRequest.objects.get(pk=pk)

    if request.method == "POST":
        form = CollectionRequestForm(request.POST, instance=instance, vendor_slug=vendor_slug)
        if form.is_valid():
            with transaction.atomic():
                form.save()


                return HttpResponseRedirect(success_url)
    else:
        form = CollectionRequestForm(instance=instance, vendor_slug=vendor_slug)
    context = {'form':form,'vendor_slug':vendor_slug,'title':"Update DHL Collection request"}
    return render(request, template_name,context )


def delete_dhl_collection_request(request,pk,vendor_slug):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('dhl_collection_request',kwargs={"vendor_slug":vendor_slug})
    dl = CollectionRequest.objects.get(pk=pk)
    dl.delete()
    messages.error(request,"Successfully Deleted DHL Collection request ")
    return HttpResponseRedirect(success_url)

# def add_dhl_consignment_request(request,vendor_slug,template_name='dashboard/dhl_consignment_request_form.html'):
#     assert vendor_slug

#     allow_admin_users_only(request)
#     vendor = get_object_or_404(Vendor, slug=vendor_slug)
#     vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

#     success_url = reverse('dhl_consignment_request',kwargs={"vendor_slug":vendor_slug})
#     payment_qs = CollectionRequest.objects.filter(vendor=vendor)
#     instance = None
#     if request.method == 'POST':
#         form = CollectionRequestForm(request.POST,instance=instance)
#         if form.is_valid():
#             with transaction.atomic():
#                 # payment_method = form.cleaned_data.get('payment_method')
#                 obj = form.save(commit=False)
#                 obj.vendor = vendor
#                 # obj.save()
#                 # form.save(commit=False)

#                 vendor_del_api_config_qs  = VendorDelApiParam.objects.filter(vendor_del_api__vendor_id=vendor.id)
#                 vd_dict = {}
#                 for vd in vendor_del_api_config_qs:
#                     vd_dict[vd.key.name] = vd.val
              
#                 collect_dict = get_collection_job_number(request, obj, vd_dict)
#                 collectionjobnumber = collect_dict.get('collectionjobnumber')
#                 booking_message = collect_dict.get('booking_message')
#                 if "errors" in collect_dict.keys():
#                     form = CollectionRequestForm(request.POST,instance=instance)
#                     context = {'payment_qs':payment_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add DHL Collection request","msgs":collect_dict.get("errors")[0]}
#                     return render(request, template_name, context )
#                 if collectionjobnumber:
#                     obj.collection_job_number = collectionjobnumber
#                     obj.booking_message = booking_message
#                     obj.save()
#                 else:
#                     form = CollectionRequestForm(request.POST,instance=instance)
#                     context = {'payment_qs':payment_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add DHL Collection request","msgs":['Can not create collection request! ',' Please try after some times']}
#                     return render(request, template_name,context )


#             return HttpResponseRedirect(success_url)
      
#     else:
#         form = CollectionRequestForm(instance=instance)
#     context = {'payment_qs':payment_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add DHL Collection request"}
#     return render(request, template_name,context )

from django.shortcuts import render
from django.http import FileResponse, Http404
def label_pdf(request,vendor_slug, order_id):
    order = Order.objects.get(id=order_id)
    consgn_order_file = order.order_consign_number.last().label_file

    try:
        return FileResponse(open(consgn_order_file.path, 'rb'), content_type='application/pdf')
    except FileNotFoundError:
        raise Http404('not found')
# 

def label_pdf_view(request,vendor_slug, order_id,template_name='dashboard/label_pdf.html'):
    vendor = Vendor.objects.get(slug=vendor_slug)
    context={"vendor_slug":vendor_slug, "order_id":order_id, "vendor_title": vendor.title}
    return render(request,template_name, context)

def superadmin_dashboard_franchisee_approval(request, template_name='dashboard/super_admin_franchisee_approval.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    vendor_qs = Vendor.objects.all()
    return render(request, template_name, locals())

VendoruserFormset = modelformset_factory(User,form=VendorAdminUserForm,can_delete=True, extra=1)

def edit_franchisee(request,pk,template_name='dashboard/super_admin_franchisee_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('super_admin_franchisee_approval')
    instance = Vendor.objects.get(pk=pk)
    vendor = instance
    vendor_admin_qs = VendorAdminUser.objects.filter(vendor=instance)

    if request.method == "POST":
        form = FranchiseForm(request.POST,request.FILES, instance=instance)
        vendor_admin_formset =VendoruserFormset(request.POST,prefix='param')

        if form.is_valid() and vendor_admin_formset.is_valid():
            with transaction.atomic():
                # pay_method = form.cleaned_data.pop('del_api_enum')
                # py = DelApi.objects.filter(id=pk).update(del_api_enum=pay_method,**form.cleaned_data)

                for v_form in vendor_admin_formset:
                    if v_form.cleaned_data.get('id'):
                        if not v_form.cleaned_data.get('DELETE'):
                            v_up_dict= v_form.cleaned_data.copy()
                            v_up_dict['id']=v_form.cleaned_data.get('id').id
                            key=v_form.cleaned_data.get('key')
                            v_up_dict.pop('DELETE')
                            if key:
                                User.objects.filter(id=v_form.cleaned_data.get('id').id).update(**v_up_dict)
                        else:
                            User.objects.filter(id=v_form.cleaned_data.get('id').id).delete()
                    else:
                        key=v_form.cleaned_data.get('key')
                        if key:
                            v_insta=v_form.save(commit=False)
                            v_insta.vendor=instance
                            v_insta.save()  
                form.save()  
                # form.save_m2m()
            return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
            print(vendor_admin_formset.errors)
    else:
        form = FranchiseForm(instance=instance)
        vendor_admin_formset =VendoruserFormset(prefix='param',queryset=vendor_admin_qs)

    context = {'form':form,'slab_formset':vendor_admin_formset,'title':"Update Franchisee"}
    return render(request, template_name,context )


def super_admin_dashboard_servpoint(request, template_name='dashboard/super_admin_dashboard_servpoint.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    serv = ServPoint.objects.all()
    return render(request, template_name, locals())

ServePointParamFormset = modelformset_factory(ServPointZipCode,form=ServicePointParamForm,can_delete=True, extra=1)

def add_servicepoint(request,template_name='dashboard/super_admin_dashboard_servicepoint_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
            return render(request, '404.html')

    success_url = reverse('servicepoint_list')
    service_qs = ServPoint.objects.all()

    if request.method == 'POST':
        form = ServicePointForm(request.POST)
        servpoint_formset = ServePointParamFormset(request.POST,prefix='servpoint')

        if form.is_valid() and servpoint_formset.is_valid():
             with transaction.atomic():
                service = form.save(commit=False)
                service.save()
                for svc_point in servpoint_formset:
                    svc = svc_point.cleaned_data
                    if svc:
                        servpoint = svc_point.save(commit=False)
                        servpoint.serv_point = service
                        servpoint.save()

             return HttpResponseRedirect(success_url)
    else:
        form = ServicePointForm()
        servpoint_formset = ServePointParamFormset(prefix='servpoint',queryset=ServPointZipCode.objects.none())
    context = {'service_qs':service_qs,'form':form,'service_formset':servpoint_formset,'title':"Add Serviece Point"}
    return render(request, template_name,context )

def edit_servicepoint(request,pk,template_name='dashboard/super_admin_dashboard_servicepoint_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('servicepoint_list')
    instance = ServPoint.objects.get(pk=pk)

    serv_insance = ServPointZipCode.objects.filter(serv_point=instance)

    if request.method == 'POST':
        form = ServicePointForm(request.POST, instance=instance)
        servpoint_formset =ServePointParamFormset(request.POST,prefix='servpoint')

        if form.is_valid() and servpoint_formset.is_valid():
            with transaction.atomic():
                service = form.save(commit=False)
                service.save()
                for svc_point in servpoint_formset:
                    svc = svc_point.cleaned_data
                    if svc.get('id'):
                        if not svc.get('DELETE'):                        
                            svr_up_dict= svc.copy()
                            svr_up_dict['id']=svc.get('id').id
                            svr_up_dict.pop('DELETE')
                            ServPointZipCode.objects.filter(id=svc.get('id').id).update(**svr_up_dict)
                        else:
                            ServPointZipCode.objects.filter(id=svc.get('id').id).delete()
                    else:
                        if svc.get('code'):
                            servpoint = svc_point.save(commit=False)
                            servpoint.serv_point = service
                            servpoint.save()

            return HttpResponseRedirect(success_url)

    else:
        form = ServicePointForm(instance=instance)
        servpoint_formset =ServePointParamFormset(prefix='servpoint', queryset=serv_insance)

    context = {'instance':instance,'form':form,'service_formset':servpoint_formset,'title':"Update Service Point"}
    return render(request, template_name,context )

def delete_servicepoint(request, pk,vendor_slug=None):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    else:
        success_url = reverse('servicepoint_list')
        service = ServPoint.objects.get(pk=pk)
        service.delete()
        messages.error(request,"Successfully Deleted Service Point ")
        return HttpResponseRedirect(success_url)

def assign_to_dunzo(request, template_name='dashboard/assign_to_dunzo_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('pending_order_list_all')
    form = AsgnDunzoForm()
    if request.method == "POST":
        form = AsgnDunzoForm(request.POST)

        if form.is_valid():
            return HttpResponseRedirect(success_url)


    context = {'form':form,'title':"Dunzo Task"}
    return render(request, template_name,context )

def vendor_dashboard_catalog_setup_package(request,vendor_slug, template_name='dashboard/vendor_dashboard_catalog_setup_package.html'):
    use_shared_catalog = USE_SHARED_CATALOG
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)

    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    pack_qs = Package.objects.filter(vendor__slug = vendor_slug)
    return render(request, template_name, locals())

def add_vendor_package(request,vendor_slug,template_name='dashboard/vendor_dashboard_package_form.html'):
    allow_admin_users_only(request)

    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    # vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_catalog_setup_package',kwargs={"vendor_slug":vendor_slug})
    pack_qs =Package.objects.all()

    if request.method == "POST":
        form = PackageAdminForm(request.POST,request.FILES)
        if form.is_valid():
            with transaction.atomic():
                pkg = form.save(commit=False)
                pkg.vendor = vendor
                pkg.save()
            return HttpResponseRedirect(success_url)
    else:
        form = PackageAdminForm()
    context = {'pack_qs':pack_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add Package"}
    return render(request, template_name,context )

def edit_vendor_package(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_package_form.html'):
    allow_admin_users_only(request)

    success_url = reverse('vendor_dashboard_catalog_setup_package',kwargs={"vendor_slug":vendor_slug})
    instance =Package.objects.get(pk=pk)

    if request.method == "POST":
        form = PackageAdminForm(request.POST,request.FILES, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = PackageAdminForm(instance=instance)
    context = {'form':form,'vendor_slug':vendor_slug,'title':"Update Package"}
    return render(request, template_name,context )

def delete_vendor_package(request,pk,vendor_slug):
    allow_admin_users_only(request)
    success_url = reverse('vendor_dashboard_catalog_setup_package',kwargs={"vendor_slug":vendor_slug})

    dl =Package.objects.get(pk=pk)
    dl.delete()
    messages.error(request,"Successfully Deleted Package ")
    return HttpResponseRedirect(success_url)

def super_admin_dashboard_subscribe(request, template_name='dashboard/super_admin_dashboard_subscribe.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    sub_qs = Subscription.objects.all()
    return render(request, template_name, locals())

def add_subscription(request,template_name='dashboard/super_admin_dashboard_subscription_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
            return render(request, '404.html')
    success_url = reverse('subscription_list')
    subscribe_qs = Subscription.objects.all()

    if request.method == 'POST':
        form = SubscriptionForm(request.POST)

        if form.is_valid():
            with transaction.atomic():

                subscribe = form.save(commit = False)
                subscribe.save()
            return HttpResponseRedirect(success_url)
    else:
        form = SubscriptionForm()
    context = {'form':form,'subscribe_qs':subscribe_qs,'title':"Add Subscription"}
    return render(request,template_name,context)

def edit_subscription(request,pk,template_name='dashboard/super_admin_dashboard_subscription_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('subscription_list')
    instance =Subscription.objects.get(pk=pk)

    if request.method == "POST":
        form = SubscriptionForm(request.POST,instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = SubscriptionForm(instance=instance)
    context = {'form':form,'instance':instance,'title':"Update Subscription"}
    return render(request,template_name,context)

def delete_subscription(request, pk,vendor_slug=None):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    else:
        success_url = reverse('subscription_list')
        subscribe_qs = Subscription.objects.get(pk=pk)
        subscribe_qs.delete()
        messages.error(request,"Successfully Deleted Subscription ")
        return HttpResponseRedirect(success_url)


@attr.s
class OrderData(object):
    product_name = attr.ib()
    items_required = attr.ib()
    brand_name = attr.ib()
    vendor_name = attr.ib()
    product_id = attr.ib()

def admin_dashboard_ordersummary(request,template_name='dashboard/admin_dashboard_ordersummary.html'):
    # if not (request.user.is_authenticated and request.user.is_staff == True):
    #     return render(request, '404.html')

    
    brand_list = None
    brand_id = None
    title = []
    ven_title_list = []
    order_item_qs = []
    if request.method == 'POST':
        form = ProductFilterForm(request.POST)
        if form.is_valid():
            # brand_list = form.cleaned_data.get('brand_list')
            brand_id = form.cleaned_data.get("brand_list")
            print(brand_id,"brand id")
            order_item_qs = OrderItem.objects.filter(vendor_product__product__brand_info_id=brand_id).select_related('vendor_product').select_related('vendor_product__product')

    else:
        initial = {'brand_list': Brand.title}
        brand_list = Brand.title
        form = ProductFilterForm(initial=initial)
    

    order_item_dict = collections.defaultdict(list)
    # order_item_c
    for order_item in order_item_qs:
        order_item_dict[order_item.vendor_product].append(order_item.quantity)
    orderdata_list = []
    for vp, oi_datas in order_item_dict.items():
        total_count = 0
        for oi_data in oi_datas:
            total_count =+ oi_data
        brand_name = vp.product.brand_info
        vendor_name = vp.vendor
        product_name = vp.product.title
        product_id = vp.product.id
        orderdata = OrderData(
            product_name = product_name,
            items_required = total_count,
            brand_name = brand_name,
            vendor_name = vendor_name,
            product_id=product_id,
            )
        orderdata_list.append(orderdata)


    # product_brand_qs = OrderItem.objects.filter(vendor_product_brand_info_id=brand_id).select_related('vendor_product').select_related('vendor_product__product')
    # order_qs = Order.objects.all()

    # for pb in product_brand_qs:
    #     if pb.vendor_product:
    #         product_brand_dict[pb.vendor_product.product].append(pb.vendor_product.product)

    # vendor_product_list = []
    # for product,ven_product in  product_brand_dict.items():
    #     ven_product_count = len(ven_product)
    #     venprod = VenProd(
    #         products = product.title,
    #         brand_name = product.brand_info.title,
    #         ven_product_count = ven_product_count,
    #         ven_prod_list = ven_product,)
    #     vendor_product_list.append(venprod)
        # print(vendor_product_list)
    print(orderdata_list, "orderdata_list")
    context = {'form':form,'orderdata_list':orderdata_list,}

    return render(request,template_name,context)

def order_summ_service(request):
    if request.is_ajax():
       
        data=request.POST.get('data')

        vp_avails = json.loads(data)

        for k in vp_avails:
            print(k.get("key"), k.get("value"))
       
        data = {
            'success': 'success',
        }
        return JsonResponse(data)



# def vendor_dashboard_catalog_setup_custcredlimit(request, vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_custcredlimit.html'):

#     use_shared_catalog = USE_SHARED_CATALOG
#     assert vendor_slug

#     allow_admin_users_only(request)
#     vendor = get_object_or_404(Vendor, slug=vendor_slug)

#     vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)
#     # if USE_SHARED_CATALOG == True:
#     #     CustCredLimit_qs = CustCredLimit.objects.all()
#     # else:
#     custcredlimit_qs =CustCredLimit.objects.filter(vendor=vendor)
#     # if request.method == 'POST' and request.is_ajax() :
#     #     if USE_SHARED_CATALOG == True:
#     #         return JsonResponse({'message':messages.success(request,'not allowed to make changes')})
#     #     else:
#     #         form = CsvImportForm(request.POST,request.FILES)
#     #         if form.is_valid():
#     #             csvfile = form.cleaned_data.get("csv_file")
#     #             # app = mascat_models
#     #             errors, message = myutils.import_CustCredLimits(csvfile,catalog_models,vendor)
#     #             # print(errors,'akkk')
#     #             success_url = reverse('vendor_dashboard_catalog_setup_custcredlimit',kwargs={"vendor_slug":vendor_slug})
#     #             # messages.success(request,message)
#     #             data ={
#     #             'message':None
#     #             }
#     #             if errors:
#     #                 # messages.error(request,errors)
#     #                 data.update({'message':messages.error(request,errors)})
#     #             else:
#     #                 # messages.success(request,message)
#     #                 data.update({'message':messages.success(request,message)})

#     #             return JsonResponse(data)

#     # else:
#     #     form = CsvImportForm()
#     #     context = {'form':form,}
#     #     return render(request, template_name,locals() )
#     return render(request, template_name, locals())


# def add_custcredlimit(request,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_custcredlimit_form.html'):
#     allow_admin_users_only(request)

   
#     success_url = reverse('vendor_dashboard_catalog_setup_custcredlimit',kwargs={"vendor_slug":vendor_slug})
#     vendor = get_object_or_404(Vendor, slug=vendor_slug)
    
#     custcredlimit_qs =CustCredLimit.objects.filter(vendor=vendor)

#     if request.method == 'POST':
#         form = CustCredLimitForm(request.POST,vendor_slug=vendor_slug)
#         if form.is_valid():
#             with transaction.atomic():
#                 # slug = slugify(form.cleaned_data.get('title'))
#                 obj = form.save(commit=False)
#                 obj.vendor=vendor
#                 # obj.slug=slug
#                 obj.save()
#                 form.save_m2m()
#             return HttpResponseRedirect(success_url)

#     else:
#         form = CustCredLimitForm(vendor_slug=vendor_slug)
#     context = {'custcredlimit_qs':custcredlimit_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add CustCredLimit"}
#     return render(request, template_name,context )



# def edit_custcredlimit(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_catalog_setup_custcredlimit_form.html'):
#     allow_admin_users_only(request)

#     # if USE_SHARED_CATALOG == True:
#     #     return render(request, '404.html')
#     # else:
#     success_url = reverse('vendor_dashboard_catalog_setup_custcredlimit',kwargs={"vendor_slug":vendor_slug})
#     vendor = get_object_or_404(Vendor, slug=vendor_slug)
#     instance =CustCredLimit.objects.get(pk=pk)
#     if request.method == "POST":
#         form = CustCredLimitForm(request.POST,request.FILES, instance=instance,vendor_slug=vendor_slug)
#         if form.is_valid():
#             with transaction.atomic():
#                 slug = slugify(form.cleaned_data.get('title'))
#                 obj = form.save(commit=False)
#                 obj.slug=slug
#                 obj.save()
#                 form.save_m2m()
#             return HttpResponseRedirect(success_url)
#     else:
#         form = CustCredLimitForm(instance=instance,vendor_slug=vendor_slug)
#     context = {'form':form,'vendor_slug':vendor_slug,'title':"Update CustCredLimit"}
#     return render(request, template_name,context )



# def delete_custcredlimit(request, pk,vendor_slug=None):
#     allow_admin_users_only(request)

    
#     success_url = reverse('vendor_dashboard_catalog_setup_custcredlimit',kwargs={"vendor_slug":vendor_slug})
#     try:
#         custcredlimit =CustCredLimit.objects.get(pk=pk)
#         custcredlimit.delete()
#         messages.error(request,"Successfully Deleted CustCredLimit ")
#     except ProtectedError as e2:
#         messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
#     except Exception as e:
#         logger.exception("Unable to delete Record. Unexpected Error occurred.")
#         messages.error(request, "Unable to delete Record. Unexpected Error occurred.")

#     return HttpResponseRedirect(success_url)




