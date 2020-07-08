import decimal
from django.forms.models import model_to_dict
import json
from django.shortcuts import render
from django.template import RequestContext
from . import cart2 as cart

from django.utils.http import urlencode
from django.urls import reverse
from .cart2 import NotEnoughProductStockWithVendorError

from django.http import HttpResponseRedirect, HttpResponse, HttpResponseBadRequest
from checkout import checkout2
from django.conf import settings
from myecommshop.settings import DEFAULT_FALLBACK_CITY
import json as simplejson
from catalog.models import Vendor, FreeShippingOrderValue
from accounts.models import UserPreferredVendor

from company.models import CompanyProfile
from .models import CartItem

from coupon.models import Coupon, CouponUser
from catalog.templatetags import catalog_filters
from checkout.forms import CheckoutAddressForm
from coupon.forms import CouponForm
from myutils.preffered_vendors import get_pref_vendors
import urllib
from .forms import CartDeliveryOptionForm
# from catalog.views import normalize_city


import logging
logger = logging.getLogger(__name__)


def show_cart(request, template_name="cart/cart.html"):
    # city = None
    # default_fallback_city = DEFAULT_FALLBACK_CITY
    # if 'user_pref_city' in request.session:
    #     city = request.session['user_pref_city']
    # elif 'user_city_by_ipaddress' in request.session:
    #     city = request.session['user_city_by_ipaddress']

    # if not city:
    #     city = default_fallback_city
    #     request.session['user_pref_city'] = default_fallback_city

    # if city:
    #     city = normalize_city(city)

    # pref_vendors = None
    # url encoding
    ecomm_country = settings.ECOMM_COUNTRY
    currency = settings.PAYPAL_CURRENCY
    cart_id = None
    shipping_charges = 0
    cart_total = 0
    cust_cart_id = None
    if request.GET.get('cart_id'):
        cart_id = request.GET.get('cart_id')
    cust_cart_id = cart_id
    # print(cart_id)
    vendor_qs = Vendor.objects.filter(status='approved')
    vendor_dict = dict([(str(v.id), v) for v in vendor_qs])
    cart_update_errors = []
    #company_profile = CompanyProfile.objects.first()
    print(request.POST,'request.POST')
    if request.method == 'POST':
        postdata = request.POST.copy()
        delivery_form = CartDeliveryOptionForm()

        # print(postdata,'postdata')
        if postdata['submit_cart'] == 'Remove':
            cust_cart_id = postdata['cust_cart_id']
            if not cust_cart_id:
                cart.remove_from_cart(request)
            else:
                cart.remove_from_cart(request, cart_id)

        if postdata['submit_cart'] == 'Move to wishlist':
            cust_cart_id = postdata['cust_cart_id']
            if not cust_cart_id:
                cart.move_to_wishlist(request)
            else:
                cart.move_to_wishlist(request, cart_id)

        if postdata['submit_cart'] == 'Update':
            cust_cart_id = postdata['cust_cart_id']

            if not cust_cart_id:
                try:
                    cart.update_cart(request)
                except NotEnoughProductStockWithVendorError as e1:
                    logger.exception("Unable to update cart item.")
                    cart_update_errors.append(e1)
                except Exception as e2:
                    logger.exception("Unable to update cart item.")
                    cart_update_errors.append("Unable to update cart item due to some internal error.")
                    # raise
                else:
                    pass
                finally:
                    pass
            else:
                try:
                    cart.update_cart(request, cust_cart_id)
                except NotEnoughProductStockWithVendorError as e1:
                    logger.exception("Unable to update cart item.")
                    cart_update_errors.append(e1)
                except Exception as e2:
                    logger.exception("Unable to update cart item.")
                    cart_update_errors.append("Unable to update cart item due to some internal error.")
                    # raise
                else:
                    pass
                finally:
                    pass

        if postdata['submit_cart'] == 'Checkout':
            # handle system cart as well ******************
            cart_type = None
            vendor_id = None
            if 'cart_type' in postdata:
                cart_type = postdata['cart_type']
                vendor_id = postdata['vendor_id']

                # print "cart_type", cart_type
                # print "vendor_id",vendor_id

                if request.user.is_authenticated and request.user.is_staff == False:
                    # if city:
                    #         pref_vendors = Vendor.objects.filter(
                    #             locations__name__iexact=city, status='approved')
                    # pref_vendors = UserPreferredVendor.objects.select_related('vendor').filter(user_profile__user=request.user)
                    pref_vendors = get_pref_vendors(request)
                    # print(pref_vendors)
                    # delete user cart
                    if cart_id:
                        user_cart_id = cart_id
                    else:
                        user_cart_id = cart._cart_id(request)

                    # print("cart_id", user_cart_id)

                    # print "user_cart_id", user_cart_id

                    # checkout selected system cart
                    selected_system_cart_id = cart._system_cart_id(request, vendor_id)

                    # print "selected_system_cart_id",selected_system_cart_id
                    # delete other system carts
                    sys_carts_to_delete = []
                    system_cart_id = None
                    if pref_vendors:
                        for pref_vendor in pref_vendors:
                            system_cart_id = cart._system_cart_id(request, pref_vendor.vendor_id)
                            if system_cart_id != selected_system_cart_id:
                                sys_carts_to_delete.append(system_cart_id)

                    # print "sys_carts_to_delete", sys_carts_to_delete

                    # make selected system cart as user cart
                    cart._set_cart_id(request, selected_system_cart_id)

                    # delete other carts
                    sys_carts_to_delete.append(user_cart_id)
                    # print "sys_carts_to_delete", sys_carts_to_delete
                    try:
                        CartItem.objects.filter(cart_id__in=sys_carts_to_delete).delete()
                    except Exception as e:
                        # pass
                        raise e
            else:
                # handle user cart ********************
                pass

            checkout_url = checkout2.get_checkout_url(request)
            coupon_code = postdata.get('coupon_code', '')
            # print checkout_url
            if request.GET.get('cart_id'):
                return HttpResponseRedirect("%s&coupon_code=%s" % (checkout_url, coupon_code))
            else:
                return HttpResponseRedirect("%s?coupon_code=%s" % (checkout_url, coupon_code))
            # return HttpResponseRedirect("%s&coupon_code=%s" % (checkout_url, coupon_code))

        if postdata['submit_cart'] == 'delivery_option' and settings.ECOMM_COUNTRY == "UK":
            postdata = request.POST.copy()
            delivery_form = CartDeliveryOptionForm(request.POST)
            coupon_code = postdata.get('coupon_code', '')
            currency = settings.CURRENCY_SYMBOL
            if delivery_form.is_valid():
                delivery_option = delivery_form.cleaned_data['delivery_option']
                carts = cart.get_carts_for_checkout(request, shipping_state=None,
                                                    payment_method=None,delivery_option_id=delivery_option,
                                                     avail_credit=None, coupon_code=coupon_code, redeem_reward_points=None)
                cart_info = {'currency':currency}
                for c in carts.vendor_carts:
                    cart_info.update({'grand_total':float(c.grand_total),'shipping_charges':float(c.shipping_charges)})
                   
                print(cart_info,'cart_info')
                return HttpResponse(json.dumps(cart_info))

            else:
                errors_dict = {}
                print(delivery_form.errors)
                if delivery_form.errors:
                    for error in delivery_form.errors:
                        e = delivery_form.errors[error]
                        errors_dict[error] = str(striptags(e))

                return HttpResponseBadRequest(json.dumps(errors_dict))
    else:
        delivery_form = CartDeliveryOptionForm()

    page_title = 'Shopping Cart'
    # user cart ******************************
    # shipping_charges = 0
    cart_items = cart.get_cart_items(request, cart_id)
    cart_summary = 0
    for i in cart_items:
        cart_summary += i.quantity
    vendor_carts = cart.group_cart_by_vendor(cart_items, vendor_dict)
    total_price = 0
    for i in vendor_carts:
        total_price += i.subtotal
        if settings.ECOMM_COUNTRY != "UK":
            shipping_charges += i.shipping_charges
        # free_shipping = FreeShippingOrderValue.objects.first()
        # if free_shipping and (total_price >= free_shipping.free_shipping_ordervalue):
        #     shipping_charges = 0

    if settings.ECOMM_COUNTRY != "UK":
        cart_total = cart.get_vendor_carts_total(vendor_carts)
    cart_item_count = cart.cart_distinct_item_count(cart_items)

   

    print(cart_total,shipping_charges,'shipping_charges cart')

    system_cart_errors = []
    system_carts = []
    if vendor_carts:

        is_single_vendor_cart = None
        current_vendor = None
        if len(vendor_carts) == 1:
            is_single_vendor_cart = True
            current_vendor = vendor_carts[0].vendor_id
        elif len(vendor_carts) > 1:
            is_single_vendor_cart = False

        # create cart with same items, qty as user from all the preferred vendors
        # for comparison *******************
        item_qty = 0
        cart_item_summary_dict = {}

        if request.user.is_authenticated and request.user.is_staff == False:
            pref_vendors = []
            # print request.user

            # only give system carts for pref vendors excluding current  vendor
            if is_single_vendor_cart and is_single_vendor_cart == True:
                # if city:
                #     pref_vendors = Vendor.objects.filter(
                #         locations__name__iexact=city, status='approved').exclude(id=current_vendor)
                # pref_vendors = UserPreferredVendor.objects.select_related('vendor').filter(user_profile__user=request.user).exclude(vendor_id=current_vendor)
                pref_vendors = get_pref_vendors(request)
                pref_vendors = pref_vendors.exclude(id=current_vendor)

                # for vendor in preferred_vendors:
                #     if not vendor.id == current_vendor:
                #         pref_vendors.append(vendor)

            else:
                # # pref_vendors = get_preferred_vendors(request)
                pref_vendors = get_pref_vendors(request)
                # if city:
                #     pref_vendors = Vendor.objects.filter(
                #         locations__name__iexact=city, status='approved')
                # # pref_vendors = UserPreferredVendor.objects.select_related('vendor').filter(user_profile__user=request.user)

            if len(pref_vendors) > 0:
                for item in cart_items:
                    # print "item", item.vendor_product
                    if item.vendor_product.product_id in cart_item_summary_dict:
                        item_tuple = cart_item_summary_dict[item.vendor_product.product_id]
                        item_qty = item_tuple[0]
                        item_qty += item.quantity

                        cart_item_summary_dict[item.vendor_product.product_id] = (item_qty, item.vendor_product.product)
                    else:
                        cart_item_summary_dict[item.vendor_product.product_id] = (item.quantity, item.vendor_product.product)

                # print "cart_item_summary_dict", cart_item_summary_dict

                # cart compare option commented in both template and view
                # for pref_vendor in pref_vendors:
                #     # build a cart for each vendor with items from cart_item_summary
                #     # try:
                #     system_cart, errors = cart.build_system_cart(request, pref_vendor.vendor,
                #                                                  cart_item_summary_dict, vendor_dict)
                #     # print "build_system_cart",system_cart, errors
                #     if len(errors) == 0:
                #         system_carts.append(system_cart)
                #
                #     if len(errors) > 0:
                #         system_cart_errors.extend(errors)
                #
                #     # except Exception as e:
                #     #     raise e

    # *****************************************************
    # print "sys carts" , system_carts
    if cust_cart_id:
        if not request.GET._mutable:
            request.GET._mutable = True
        request.GET['cart_id'] = urllib.quote_plus(cust_cart_id)
        request.GET._mutable = False
        cart_id = cust_cart_id

    return render(request, template_name, locals())


def get_cart(request):
    vendor_qs = Vendor.objects.filter(status='approved')
    vendor_dict = dict([(str(v.id), v) for v in vendor_qs])

    cart_items = cart.get_cart_items(request)
    vendor_carts = cart.group_cart_by_vendor(cart_items, vendor_dict)
    cart_total = cart.get_vendor_carts_total(vendor_carts)
    cart_item_count = cart.cart_distinct_item_count(cart_items)

    template_name = "cart/cart2.html"
    from django.template.loader import render_to_string
    html = render_to_string(template_name, locals())

    data = {}
    data['html'] = html
    data['cart_item_count'] = cart_item_count
    data['success'] = True
    response = simplejson.dumps(data)

    return HttpResponse(response, content_type="application/json; charset=utf-8")


def validate_coupon_code(request):
    cart_id = request.GET.get('cart_id', '')
    if request.method == "POST":

        vendor_qs = Vendor.objects.filter(status='approved')
        vendor_dict = dict([(str(v.id), v) for v in vendor_qs])
        if cart_id:
            cart_items = cart.get_cart_items(request, cart_id)
        else:
            cart_items = cart.get_cart_items(request)
        vendor_carts = cart.group_cart_by_vendor(cart_items, vendor_dict)
        # cart_total = cart.get_vendor_carts_total(vendor_carts)

        form = CouponForm(request.POST, user=request.user, request=request, vendor_carts=vendor_carts)
        form_checkout = CheckoutAddressForm(request.POST)
        if form.is_valid() or form_checkout.is_valid():
            cart_info = {}
            if form:
                coupon_code = form.cleaned_data.get('coupon_code', None)
            else:
                coupon_code = form_checkout.cleaned_data.get('coupon_code', None)
            if coupon_code:
                try:
                    coupon = Coupon.objects.get(coupon_code=coupon_code)
                    vendor_carts = cart.group_cart_by_vendor(cart_items, vendor_dict, coupon)

                    cart_total = decimal.Decimal(0)
                    coupon_discount = decimal.Decimal(0)
                    for v_cart in vendor_carts:
                        cart_total += v_cart.total
                        coupon_discount += v_cart.coupon_discount_amount
                    cart_info['cart_total'] = catalog_filters.currency(cart_total)
                    cart_info['coupon_discount'] = catalog_filters.currency(coupon_discount)

                except Coupon.DoesNotExist:
                    # print "coupon_code does not exist-%s" % coupon_code
                    pass
                    # raise
                else:
                    pass
                finally:
                    pass

            return HttpResponse(json.dumps(cart_info))
        else:
            # print form.errors
            error_dict = {}
            for error in form.errors:
                error_dict[error] = form.errors[error]
            # print error_dict
            return HttpResponseBadRequest(json.dumps(error_dict))

from django.template.defaultfilters import striptags

def validate_del_opt(request):
    currency = settings.CURRENCY_SYMBOL
    print(request.POST,'request.POST')
    if request.method == "POST" and request.is_ajax():
        postdata = request.POST.copy()
        delivery_form = CartDeliveryOptionForm(request.POST)
        coupon_code = postdata.get('coupon_code', '')
        if delivery_form.is_valid():
            delivery_option = delivery_form.cleaned_data['delivery_option']
            carts = cart.get_carts_for_checkout(request, shipping_state=None,
                                                payment_method=None,delivery_option_id=delivery_option,
                                                 avail_credit=None, coupon_code=coupon_code, redeem_reward_points=None)
            # print(carts,'carts--------')
            cart_info = {'currency':currency}
            for c in carts.vendor_carts:
                cart_info.update({'grand_total':float(c.grand_total),'shipping_charges':float(c.shipping_charges)})
               
            print(cart_info,'cart_info')
            return HttpResponse(json.dumps(cart_info))

        else:
            errors_dict = {}
            # print payment_method_form.errors
            print(delivery_form.errors)
            if delivery_form.errors:
                for error in delivery_form.errors:
                    e = delivery_form.errors[error]
                    errors_dict[error] = str(striptags(e))

            return HttpResponseBadRequest(json.dumps(errors_dict))
