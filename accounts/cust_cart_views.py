from django.core.mail import mail_managers
import unicodecsv as csv
from django.db import connection
from django.db.models import Count , Sum , Min, Max
import collections
from dateutil.rrule import *
from dateutil.parser import *
from datetime import *
# from checkout.models import FinancialYear
import attr
import decimal
from myutils.decimal_utils import round_decimal
#
from django import forms
from cart.cart2 import _cart_id
from cart.views import show_cart

from datetime import *
from dateutil.relativedelta import *
import calendar
from django.contrib import messages
from django.http import Http404
# from jsonview.decorators import json_view
from crispy_forms.utils import render_crispy_form
from django.db import transaction
from django.contrib import messages
from django.shortcuts import  render, get_object_or_404 , render , redirect
from django.template import RequestContext
from django.http import HttpResponseRedirect, HttpResponse
# from django.core.context_processors import csrf
from django.db.models import Sum
from django.forms import modelformset_factory
from django.shortcuts import redirect
from django.http import JsonResponse
import logging
logger = logging.getLogger(__name__)
import attr

from django.urls import reverse
from django.contrib.auth.models import User

import calendar
from django.utils import timezone
from datetime import timedelta
import datetime
import collections
from checkout.models import Order, ProductStockSummary , OrderItem, \
    Invoice, InvoiceLineItem, InvoiceSetupException, OrderItemTax
from support.models import Query , Conversation


from catalog.models import VendorAdminUser, VendorProduct, Category, Product, Brand, ProductCategories, StateProvince
# from facetednav.models import CategorySummary
# from wkhtmltopdf.views import PDFTemplateView
# from checkout.models import
from catalog.models import Vendor, ProductStockSummary
from myecommshop.settings import SITE_URL,USE_SHARED_CATALOG
from cart import cart2

from cart.cart2 import _generate_cart_id, NotEnoughProductStockWithVendorError
# import the logging library
from .models import CustomerCartDesc , CustomerCartItem , CustomerCart
from cart.models import CartItem
from accounts.models import UserProfile,CustomerCategoryPricing

# Get an instance of a logger

# Create your views here.
from .forms import CustCartFormset, CustCartUser


def autocomplete(request):
    if request.is_ajax():
        q=request.GET.get('search')
        # print(request.GET.get('search'))
        queryset = VendorProduct.objects.filter(vendor__status='approved',product__title__icontains=q).select_related('product').select_related('vendor')
        vps = list(queryset[:500])
        vp_ids=[]
        for vp in vps:
            vp_ids.append(vp.id)
        stock_qs=ProductStockSummary.objects.filter(vendor_product_id__in=vp_ids, quantity__gt=0)
        stock_dict={}
        for st in stock_qs:
            stock_dict[st.vendor_product_id]=True
        result_list = []
        for vp in vps:
            if stock_dict.get(vp.id,None):
                result_list.append({"label":vp.get_title(), "id":vp.id})
        data = {
            'result_list': result_list,
        }

        return JsonResponse(data)



def edit_cart_option_2(request, user_profile=None, cust_cart_id=None,template_name="cust_cart_form.html"):
    cust_category = None
    if request.user.is_superuser:
        cust=UserProfile.objects.select_related('customer_cat').get(id=user_profile)
        cust_category=cust.customer_cat
    cart_user = user_profile
    if request.method == 'POST':
        if request.is_ajax():
            formset = CustCartFormset(request.POST, prefix="cust_cat")
            if formset.is_valid():
                initial_cart_items = []
                cart_text_qs = CustomerCartItem.objects.filter(cust_cart__user_profile=cart_user, cust_cart__id=cust_cart_id).select_related('cust_cart')
                cart_items_list = []
                if cart_text_qs:
                    for cart_txt in cart_text_qs:
                        cart_item_obj = CartRequestItemData(
                            cart_item =  cart_txt.item,
                            cart_quantity = cart_txt.quantity,
                            )
                        cart_items_list.append(cart_item_obj)
                    cart_req_data = CartRequestData(
                            cart_user = cart_text_qs[0].cust_cart.user_profile,
                            cart_user_name = cart_text_qs[0].cust_cart.user_profile.user.username,
                            cart_item_list = cart_items_list,
                            )
                error_message = None
                for f in formset:
                    data_dict = f.cleaned_data
                    if data_dict.get('vendor_product_id'):
                        vp_id = data_dict.get('vendor_product_id')
                        qty = data_dict.get('quantity')
                        try:
                            vendor_product = VendorProduct.objects.get(id=vp_id)
                        except VendorProduct.DoesNotExist:
                            vendor_product =None
                        stock_qs=ProductStockSummary.objects.filter(vendor_product_id = vp_id)
                        if stock_qs.first().quantity < int(qty):
                            error_message = "Vendor -%s does not have enough stock of product -%s" % (vendor_product.vendor.title, vendor_product.product.title)
                        if vendor_product:
                            if cust_category:
                                cust_cat_pricing_qs=CustomerCategoryPricing.objects.filter(vendor_product_id=vendor_product.id, customer_cat=cust_category)
                                cust_cat_pricing_dict={}

                                for pricing in cust_cat_pricing_qs:
                                    cust_cat_pricing_dict[pricing.vendor_product_id]=pricing.discount_percent

                                vendor_product.set_customer_category( cust_cat_pricing_dict.get(vendor_product.id,None) )

                                price = vendor_product.get_discounted_price_incl_tax() * decimal.Decimal(qty)
                                tmp_dict = {
                                'vendor_product_name':data_dict.get('vendor_product_name'),
                                'vendor_product_id':data_dict.get('vendor_product_id'),
                                'quantity':data_dict.get('quantity'),
                                'cart_item_id':data_dict.get('cart_item_id'),
                                'price':price,
                                }
                                initial_cart_items.append(tmp_dict)
                formset = CustCartFormset(initial=initial_cart_items, prefix="cust_cat")
                formset.extra = 1
                context = {'error':error_message,'formset': formset, 'cart_req_data':cart_req_data }
                tmpl_name = 'accounts/cust_cart_partial_form.html'
                return render(request, tmpl_name, context)
            else:
                print(formset.errors)
        else:
            formset = CustCartFormset(request.POST, prefix="cust_cat")
            if formset.is_valid():
                initial_cart_items = []
                cart_item_list = []
                for f in formset:
                    data_dict = f.cleaned_data
                    vp_id = data_dict.get('vendor_product_id')
                    vendor_product_name = data_dict.get('vendor_product_name')
                    quantity = data_dict.get('quantity')
                    if vp_id:
                        try:
                            vendor_product = VendorProduct.objects.get(id=vp_id)
                        except VendorProduct.DoesNotExist:
                            vendor_product = None
                        if vendor_product:
                            cart_item_quantity_data  = VendorProductItem(
                                product_slug = vendor_product.product.slug,
                                vendor_id = vendor_product.vendor.id,
                                quantity = quantity,
                                )
                            cart_item_list.append(cart_item_quantity_data)

                present_cart_id = get_existing_cart_item_id(cart_user, cust_cart_id)
                cart_id = create_cart_for_customer(cart_user, present_cart_id, cart_item_list )
                persist_data_item(cart_id, cart_user, cust_cart_id)
                success_url = reverse('custom_cart_view')
                return HttpResponseRedirect(success_url)
            else:
                print(formset.errors)
    else:
        cart_id=request.GET.get('cart_id')
        customercartitem_qs=CartItem.objects.filter(cart_id=cart_id)
        initial_data=list()
        for p in customercartitem_qs:
            if cust_category:
                cust_cat_pricing_qs=CustomerCategoryPricing.objects.filter(vendor_product_id=p.vendor_product.id, customer_cat=cust_category)
                cust_cat_pricing_dict={}

                for pricing in cust_cat_pricing_qs:
                    cust_cat_pricing_dict[pricing.vendor_product_id]=pricing.discount_percent

                p.vendor_product.set_customer_category( cust_cat_pricing_dict.get(p.vendor_product.id,None) )

                price = p.vendor_product.get_discounted_price_incl_tax() * decimal.Decimal(p.quantity)

                tmp_dict={'price':price,'quantity':p.quantity,'cart_item_id':p.id, 'cart_item':p.id,'vendor_product_id':p.vendor_product.id,'vendor_product_name':p.vendor_product}
                initial_data.append(tmp_dict)
        cart_text_qs = CustomerCartItem.objects.filter(cust_cart__user_profile=cart_user, cust_cart__id=cust_cart_id).select_related('cust_cart')
        cart_items_list = []
        if cart_text_qs:
            for cart_txt in cart_text_qs:
                cart_item_obj = CartRequestItemData(
                    cart_item =  cart_txt.item,
                    cart_quantity = cart_txt.quantity,
                    )
                cart_items_list.append(cart_item_obj)

            cart_req_data = CartRequestData(
                    cart_user = cart_text_qs[0].cust_cart.user_profile,
                    cart_user_name = cart_text_qs[0].cust_cart.user_profile.user.username,
                    cart_item_list = cart_items_list,
                    )
        formset = CustCartFormset(prefix="cust_cat",initial=initial_data)
        context = {'formset': formset , 'cart_req_data':cart_req_data }
        return render(request, template_name, context)
    formset = CustCartFormset(prefix="cust_cat")
    context ={ 'formset': formset }
    return render(request, template_name, context)

def build_cart_option_2(request, user_profile=None, cust_cart_id=None,  template_name="cust_cart_form.html"):
    cust_category = None
    if request.user.is_superuser:
        cust=UserProfile.objects.select_related('customer_cat').get(id=user_profile)
        cust_category=cust.customer_cat
    cart_user = user_profile
    if request.method == 'POST':
        if request.is_ajax():
            formset = CustCartFormset(request.POST, prefix="cust_cat")
            if formset.is_valid():
                initial_cart_items = []
                cart_text_qs = CustomerCartItem.objects.filter(cust_cart__user_profile=cart_user, cust_cart__id=cust_cart_id).select_related('cust_cart')
                cart_items_list = []
                if cart_text_qs:
                    for cart_txt in cart_text_qs:
                        cart_item_obj = CartRequestItemData(
                            cart_item =  cart_txt.item,
                            cart_quantity = cart_txt.quantity,
                            )
                        cart_items_list.append(cart_item_obj)
                    cart_req_data = CartRequestData(
                            cart_user = cart_text_qs[0].cust_cart.user_profile,
                            cart_user_name = cart_text_qs[0].cust_cart.user_profile.user.username,
                            cart_item_list = cart_items_list,
                            )
                error_message = None
                for f in formset:
                    data_dict = f.cleaned_data
                    if data_dict.get('vendor_product_id'):
                        vp_id = data_dict.get('vendor_product_id')
                        qty = data_dict.get('quantity')
                        vendor_product = VendorProduct.objects.get(id=vp_id)
                        stock_qs=ProductStockSummary.objects.filter(vendor_product_id = vp_id)
                        if stock_qs.first().quantity < int(qty):
                            error_message = "Vendor -%s does not have enough stock of product -%s" % (vendor_product.vendor.title, vendor_product.product.title)

                        if cust_category:
                            cust_cat_pricing_qs=CustomerCategoryPricing.objects.filter(vendor_product_id=vendor_product.id, customer_cat=cust_category)
                            cust_cat_pricing_dict={}

                            for pricing in cust_cat_pricing_qs:
                                cust_cat_pricing_dict[pricing.vendor_product_id]=pricing.discount_percent

                            vendor_product.set_customer_category( cust_cat_pricing_dict.get(vendor_product.id,None) )

                            price = vendor_product.get_discounted_price_incl_tax() * decimal.Decimal(qty)
                            # price = vendor_product.get_price_incl_tax() * decimal.Decimal(qty)
                            tmp_dict = {
                            'vendor_product_name':data_dict.get('vendor_product_name'),
                            'vendor_product_id':data_dict.get('vendor_product_id'),
                            'quantity':data_dict.get('quantity'),
                            'price':price,
                            }
                            initial_cart_items.append(tmp_dict)
                formset = CustCartFormset(initial=initial_cart_items, prefix="cust_cat")
                formset.extra = 1
                context = {'error':error_message,'formset': formset, 'cart_req_data':cart_req_data }
                tmpl_name = 'accounts/cust_cart_partial_form.html'
                return render(request, tmpl_name, context)
            else:
                print(formset.errors)
        else:
            formset = CustCartFormset(request.POST, prefix="cust_cat")
            if formset.is_valid():
                initial_cart_items = []
                cart_item_list = []
                for f in formset:
                    data_dict = f.cleaned_data
                    vendor_product_id = data_dict.get('vendor_product_id')
                    vendor_product_name = data_dict.get('vendor_product_name')
                    quantity = data_dict.get('quantity')
                    if vendor_product_id:
                        vendor_product = VendorProduct.objects.get(id=vendor_product_id)
                        cart_item_quantity_data  = VendorProductItem(
                            product_slug = vendor_product.product.slug,
                            vendor_id = vendor_product.vendor.id,
                            quantity = quantity,
                            )
                        cart_item_list.append(cart_item_quantity_data)

                present_cart_id = get_existing_cart_item_id(cart_user, cust_cart_id)
                cart_id = create_cart_for_customer(cart_user, present_cart_id, cart_item_list )
                persist_data_item(cart_id, cart_user, cust_cart_id)
                success_url = reverse('custom_cart_view')
                return HttpResponseRedirect(success_url)
            else:
                print(formset.errors)
    else:
        cart_text_qs = CustomerCartItem.objects.filter(cust_cart__user_profile=cart_user, cust_cart__id=cust_cart_id).select_related('cust_cart')
        cart_items_list = []
        if cart_text_qs:
            for cart_txt in cart_text_qs:
                cart_item_obj = CartRequestItemData(
                    cart_item =  cart_txt.item,
                    cart_quantity = cart_txt.quantity,
                    )
                cart_items_list.append(cart_item_obj)

            cart_req_data = CartRequestData(
                    cart_user = cart_text_qs[0].cust_cart.user_profile,
                    cart_user_name = cart_text_qs[0].cust_cart.user_profile.user.username,
                    cart_item_list = cart_items_list,
                    )
        formset = CustCartFormset(prefix="cust_cat")
        context = {'formset': formset , 'cart_req_data':cart_req_data }
        return render(request, template_name, context)
    formset = CustCartFormset(prefix="cust_cat")
    context ={ 'formset': formset }
    return render(request, template_name, context)


@attr.s
class VendorProductItem(object):
    product_slug = attr.ib()
    vendor_id = attr.ib()
    quantity = attr.ib()

@attr.s
class CartRequestData(object):
    cart_user = attr.ib(default=None)
    cart_user_name = attr.ib(default=None)
    cart_item_text = attr.ib(default=None)
    cart_item_list = attr.ib(default=attr.Factory(list))

@attr.s
class CartRequestItemData(object):
    cart_item = attr.ib(default=None)
    cart_quantity = attr.ib(default=decimal.Decimal(0.0))

def edit_cart_option_1(request, user_profile=None, cust_cart_id=None,template_name="cust_cart_form.html"):
    cust_category = None
    if request.user.is_superuser:
        cust=UserProfile.objects.select_related('customer_cat').get(id=user_profile)
        cust_category=cust.customer_cat
    cart_user = user_profile
    if request.method == 'POST':
        if request.is_ajax():
            formset = CustCartFormset(request.POST, prefix="cust_cat")
            if formset.is_valid():
                initial_cart_items = []
                cart_text = CustomerCartDesc.objects.get(user_profile=cart_user, pk=cust_cart_id)
                if cart_text:
                    cart_req_data = CartRequestData(
                        cart_user = cart_text.user_profile,
                        cart_user_name = cart_text.user_profile.user.username,
                        cart_item_text = cart_text.cart_text,
                        cart_item_list = [],
                        )
                error_message = None
                for f in formset:
                    data_dict = f.cleaned_data
                    if data_dict.get('vendor_product_id'):
                        qty = data_dict.get('quantity')
                        vendor_p_id = data_dict.get('vendor_product_id')
                        try:
                            vendor_product = VendorProduct.objects.get(id=vendor_p_id)
                        except VendorProduct.DoesNotExist:
                            vendor_product = None
                        stock_qs=ProductStockSummary.objects.filter(vendor_product_id = vendor_p_id)
                        if stock_qs.first().quantity < int(qty):
                            error_message = "Vendor -%s does not have enough stock of product -%s" % (vendor_product.vendor.title, vendor_product.product.title)
                        if vendor_product:
                            if cust_category:
                                cust_cat_pricing_qs=CustomerCategoryPricing.objects.filter(vendor_product_id=vendor_product.id, customer_cat=cust_category)
                            cust_cat_pricing_dict={}

                            for pricing in cust_cat_pricing_qs:
                                cust_cat_pricing_dict[pricing.vendor_product_id]=pricing.discount_percent

                            vendor_product.set_customer_category( cust_cat_pricing_dict.get(vendor_product.id,None) )

                            price = vendor_product.get_discounted_price_incl_tax() * decimal.Decimal(qty)
                            tmp_dict = {
                            'vendor_product_name':data_dict.get('vendor_product_name'),
                            'vendor_product_id':data_dict.get('vendor_product_id'),
                            'quantity':data_dict.get('quantity'),
                            'cart_item_id':data_dict.get('cart_item_id'),
                            'price':price,
                            }
                            initial_cart_items.append(tmp_dict)
                    # tmp_dict = {
                    # 'vendor_product_name':data_dict.get('vendor_product_name'),
                    # 'vendor_product_id':data_dict.get('vendor_product_id'),
                    # 'quantity':data_dict.get('quantity'),
                    # }
                    # initial_cart_items.append(tmp_dict)
                formset = CustCartFormset(initial=initial_cart_items, prefix="cust_cat")
                formset.extra = 1
                context = { 'error':error_message, 'formset': formset, 'cart_req_data':cart_req_data}
                tmpl_name = 'accounts/cust_cart_partial_form.html'
                return render(request, tmpl_name, context)
            else:
                print(formset.errors)

        else:
            formset = CustCartFormset(request.POST, prefix="cust_cat")
            if formset.is_valid():
                initial_cart_items = []
                cart_item_list = []
                for f in formset:
                    data_dict = f.cleaned_data
                    vp_id = data_dict.get('vendor_product_id')
                    vendor_product_name = data_dict.get('vendor_product_name')
                    quantity = data_dict.get('quantity')
                    cart_item_id = data_dict.get('cart_item_id')
                    price = data_dict.get('price')
                    if vp_id:
                        vendor_product = VendorProduct.objects.get(id=vp_id)
                        cart_item_quantity_data  = VendorProductItem(
                            product_slug = vendor_product.product.slug,
                            vendor_id = vendor_product.vendor.id,
                            quantity = quantity,
                            )
                        cart_item_list.append(cart_item_quantity_data)

                present_cart_id = get_existing_cart_desc_id(cart_user, cust_cart_id)
                cart_id = create_cart_for_customer(cart_user, present_cart_id, cart_item_list )
                persist_data_desc(cart_id, cart_user, cust_cart_id)
                success_url = reverse('custom_cart_view')
                return HttpResponseRedirect(success_url)
            else:
                print(formset.errors)
    else:
        cart_id=request.GET.get('cart_id')
        customercartitem_qs=CartItem.objects.filter(cart_id=cart_id)
        initial_data=list()
        for p in customercartitem_qs:
            if cust_category:
                cust_cat_pricing_qs=CustomerCategoryPricing.objects.filter(vendor_product_id=p.vendor_product.id, customer_cat=cust_category)
                cust_cat_pricing_dict={}

                for pricing in cust_cat_pricing_qs:
                    cust_cat_pricing_dict[pricing.vendor_product_id]=pricing.discount_percent

                p.vendor_product.set_customer_category( cust_cat_pricing_dict.get(p.vendor_product.id,None) )

                price = p.vendor_product.get_discounted_price_incl_tax() * decimal.Decimal(p.quantity)

                tmp_dict={'price':price,'quantity':p.quantity,'cart_item_id':p.id, 'vendor_product_id':p.vendor_product.id,'vendor_product_name':p.vendor_product}
                initial_data.append(tmp_dict)

        cart_text = CustomerCartDesc.objects.get(user_profile=cart_user, id=cust_cart_id)
        if cart_text:
            cart_req_data = CartRequestData(
                cart_user = cart_text.user_profile,
                cart_user_name = cart_text.user_profile.user.username,
                cart_item_text = cart_text.cart_text,
                cart_item_list = [],
                )
            formset = CustCartFormset(prefix="cust_cat",initial=initial_data)
            context = {'formset': formset , 'cart_req_data':cart_req_data }
            return render(request, template_name, context)
    formset = CustCartFormset(prefix="cust_cat")
    context ={'formset': formset }
    return render(request, template_name, context)

def build_cart_option_1(request, user_profile=None, cust_cart_id=None, template_name="cust_cart_form.html"):
    cust_category = None
    if request.user.is_superuser:
        cust=UserProfile.objects.select_related('customer_cat').get(id=user_profile)
        cust_category=cust.customer_cat
    cart_user = user_profile
    if request.method == 'POST':
        if request.is_ajax():
            formset = CustCartFormset(request.POST, prefix="cust_cat")
            if formset.is_valid():
                initial_cart_items = []
                cart_text = CustomerCartDesc.objects.get(user_profile=cart_user, pk=cust_cart_id)
                if cart_text:
                    cart_req_data = CartRequestData(
                        cart_user = cart_text.user_profile,
                        cart_user_name = cart_text.user_profile.user.username,
                        cart_item_text = cart_text.cart_text,
                        cart_item_list = [],
                        )
                error_message=None
                for f in formset:
                    data_dict = f.cleaned_data
                    if data_dict.get('vendor_product_id'):
                        vp_id = data_dict.get('vendor_product_id')
                        qty = data_dict.get('quantity')
                        vendor_product = VendorProduct.objects.get(id=vp_id)
                        stock_qs=ProductStockSummary.objects.filter(vendor_product_id = vp_id)
                        if stock_qs.first().quantity < int(qty):
                            error_message = "Vendor -%s does not have enough stock of product -%s" % (vendor_product.vendor.title, vendor_product.product.title)
                        if cust_category:
                            cust_cat_pricing_qs=CustomerCategoryPricing.objects.filter(vendor_product_id=vendor_product.id, customer_cat=cust_category)
                            cust_cat_pricing_dict={}

                            for pricing in cust_cat_pricing_qs:
                                cust_cat_pricing_dict[pricing.vendor_product_id]=pricing.discount_percent

                            vendor_product.set_customer_category( cust_cat_pricing_dict.get(vendor_product.id,None) )

                            price = vendor_product.get_discounted_price_incl_tax() * decimal.Decimal(qty)
                            # price = vendor_product.get_price_incl_tax() * decimal.Decimal(qty)
                            tmp_dict = {
                            'vendor_product_name':data_dict.get('vendor_product_name'),
                            'vendor_product_id':data_dict.get('vendor_product_id'),
                            'quantity':data_dict.get('quantity'),
                            'price':price,
                            }
                            initial_cart_items.append(tmp_dict)
                    # tmp_dict = {
                    # 'vendor_product_name':data_dict.get('vendor_product_name'),
                    # 'vendor_product_id':data_dict.get('vendor_product_id'),
                    # 'quantity':data_dict.get('quantity'),
                    # }
                    # initial_cart_items.append(tmp_dict)
                formset = CustCartFormset(initial=initial_cart_items, prefix="cust_cat")
                formset.extra = 1
                context = { 'error':error_message,'formset': formset, 'cart_req_data':cart_req_data }
                tmpl_name = 'accounts/cust_cart_partial_form.html'
                return render(request, tmpl_name, context)
            else:
                print(formset.errors)
        else:
            formset = CustCartFormset(request.POST, prefix="cust_cat")
            if formset.is_valid():
                initial_cart_items = []
                cart_item_list = []
                for f in formset:
                    data_dict = f.cleaned_data
                    vendor_product_id = data_dict.get('vendor_product_id')
                    vendor_product_name = data_dict.get('vendor_product_name')
                    quantity = data_dict.get('quantity')
                    if vendor_product_id:
                        vendor_product = VendorProduct.objects.get(id=vendor_product_id)
                        cart_item_quantity_data  = VendorProductItem(
                            product_slug = vendor_product.product.slug,
                            vendor_id = vendor_product.vendor.id,
                            quantity = quantity,
                            )
                        cart_item_list.append(cart_item_quantity_data)

                present_cart_id = get_existing_cart_desc_id(cart_user, cust_cart_id)
                cart_id = create_cart_for_customer(cart_user, present_cart_id, cart_item_list )
                persist_data_desc(cart_id, cart_user, cust_cart_id)
                success_url = reverse('custom_cart_view')
                return HttpResponseRedirect(success_url)
            else:
                print(formset.errors)
    else:

        cart_text = CustomerCartDesc.objects.get(user_profile=cart_user, id=cust_cart_id)
        if cart_text:
            cart_req_data = CartRequestData(
                cart_user = cart_text.user_profile,
                cart_user_name = cart_text.user_profile.user.username,
                cart_item_text = cart_text.cart_text,
                cart_item_list = [],
                )
            formset = CustCartFormset(prefix="cust_cat")
            context = {'formset': formset , 'cart_req_data':cart_req_data }
            return render(request, template_name, context)
    formset = CustCartFormset(prefix="cust_cat")
    context ={'formset': formset }
    return render(request, template_name, context)


def get_existing_cart_desc_id(cart_user, cust_cart_id):
    try:
        cart_id = CustomerCartDesc.objects.get(user_profile=cart_user, id=cust_cart_id).cart_id
    except CustomerCartDesc.DoesNotExist:

        cart_id = None
    if cart_id:
        cart_item_qs = CartItem.objects.filter(cart_id=cart_id)
        if cart_item_qs:
            cart_id = cart_item_qs[0].cart_id
        else:
            cart_id = None
    return cart_id


def get_existing_cart_item_id(cart_user, cust_cart_id):
    try:
        cart_id = CustomerCart.objects.get(user_profile=cart_user, id=cust_cart_id).cart_id
    except CustomerCart.DoesNotExist:
        cart_id = None
    if cart_id:
        cart_item_qs = CartItem.objects.filter(cart_id=cart_id)
        if cart_item_qs:
            cart_id = cart_item_qs[0].cart_id
        else:
            cart_id = None
    return cart_id

def persist_data_item(cart_id, cart_user, cust_cart_id):
    with transaction.atomic():
        try:
            inst = CustomerCart.objects.get(user_profile=cart_user, id=cust_cart_id)
            inst.cart_id = cart_id
            inst.save()
        except CustomerCart.DoesNotExist:
            raise Exception("not able to find")

def persist_data_desc( cart_id, cart_user, cust_cart_id):
    with transaction.atomic():
        try:
            inst = CustomerCartDesc.objects.get(user_profile=cart_user, id=cust_cart_id)
            inst.cart_id = cart_id
            inst.save()
        except CustomerCartDesc.DoesNotExist:
            raise Exception("not able to find")

def create_cart_for_customer(cart_user, present_cart_id, cart_item_list):
    try:
        cart_user = User.objects.get(userprofile__id=cart_user)
    except User.DoesNotExist:
        raise Exception("User Does not exist")
    if present_cart_id:
        cart_id = present_cart_id
        cart_products= CartItem.objects.prefetch_related('vendor_product__vendor').select_related('vendor_product__product').filter(cart_id=cart_id)
    else:
        cart_id = _generate_cart_id()
        cart_products = []
    # with transaction.atomic:
    ls_list=[]
    for an_item in cart_item_list:
        ls_list.append(an_item.product_slug)
    for cart_item in cart_products:
        if cart_item.vendor_product.product.slug in ls_list:
            pass
        else:
            cart_item.delete()

    with transaction.atomic():
        for an_item in cart_item_list:

            quantity = int(an_item.quantity)
            if an_item.vendor_id == 0:
                raise Exception("error: invalid vendor id")
            # fetch the product or return a missing page error
            # check if vendor product exits *************************
            vendor_product=None
            try:
                vendor_product = VendorProduct.objects.\
                    select_related('product').select_related('vendor').\
                    get(product__slug=an_item.product_slug, vendor_id=an_item.vendor_id, product__is_active=True, is_active=True)
            except Exception as e:
                raise e
            # validate if enough stock exists for prod to add to cart***
            # qty_to_add = quantity
            # for cart_item in cart_products:
            #     if cart_item.vendor_product_id == vendor_product.id :
            #         qty_to_add += cart_item.quantity
            # stock_qs=ProductStockSummary.objects.filter(vendor_product = vendor_product)
            # if stock_qs:
            #     if stock_qs.first().quantity < int(quantity):
            #         raise NotEnoughProductStockWithVendorError(vendor_product.product, vendor_product.vendor)
            # # check to see if item is already in cart *************
            # if present augument the qty
            product_in_cart = False
            for cart_item in cart_products:
                if cart_item.vendor_product_id == vendor_product.id :
                    cart_item.update_quantity(quantity)
                    product_in_cart = True


            # else add the item to cart ***************************
            if not product_in_cart:
                # create and save a new cart item

                ci = CartItem()
                ci.vendor_product= vendor_product
                ci.quantity = quantity
                ci.cart_id =  cart_id
                ci.user= cart_user
                ci.save()
    return cart_id

@attr.s
class CartTextData(object):
    user = attr.ib(default=None)
    cart_text_id = attr.ib(default=None)
    cart_text = attr.ib(default=None)
    cart_id = attr.ib(default=None)
    order_date = attr.ib(default=None)

@attr.s
class CartItemData(object):
    user = attr.ib(default=None)
    cart_item_rec_id = attr.ib(default=None)
    cart_id = attr.ib(default=None)
    order_date = attr.ib(default=None)
    item_list = attr.ib(default=attr.Factory(list))

@attr.s
class ItemData(object):
    item = attr.ib(default=None)
    quantity = attr.ib(default=None)

def view_custom_cart(request, template_name="superadmin_dashboard_custom_cart_list.html"):
    # custom_cart_data_list = []
    use_shared_catalog = USE_SHARED_CATALOG
    cart_text_data_list = []
    cart_items_data_list = []
    cust_cart_desc_data_dict = collections.defaultdict(list)
    cust_cart_desc_data_qs = CustomerCartDesc.objects.all().order_by('created')
    for cust in cust_cart_desc_data_qs:
        cart_text_data = CartTextData(
                    user = cust.user_profile,
                    cart_id = cust.cart_id,
                    cart_text_id = cust.id,
                    order_date = cust.order_date,
                    cart_text = cust.cart_text,
                )
        cart_text_data_list.append(cart_text_data)

    cust_cart_item_data_qs = CustomerCart.objects.all().order_by('created')
    for cust2 in cust_cart_item_data_qs:
            items_qs = CustomerCartItem.objects.filter(cust_cart=cust2).select_related('cust_cart')
            item_list = []
            for itm in items_qs[:4]:
                itm_obj = ItemData(
                    item=itm.item,
                    quantity = itm.quantity,
                    )
                item_list.append(itm_obj)
            cart_text_data = CartItemData(
                user = cust2.user_profile,
                cart_id = cust2.cart_id,
                cart_item_rec_id = cust2.id,
                order_date = cust2.order_date,
                item_list = item_list,
            )
            cart_items_data_list.append(cart_text_data)

    context = {
            'request': request,
            'cart_text_data_list':cart_text_data_list,
            'cart_items_data_list':cart_items_data_list,
        }
    return render(request, template_name, context)

