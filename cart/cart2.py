import collections
import decimal
import random

from accounts.models import CustomerCategoryPricing, UserProfile
from cart.models import CartItem
from catalog.models import (DeliveryOption, EntryTax, FreeShippingOrderValue,VenFreeShpOrdVal,
                            Product, ProductStockSummary, ShippingChargesSlab,
                            Taxclass, Vendor, VendorProduct,
                            VendorShippingChargesGroup)
from checkout.models import Cash_On_Delivery_Charges, OrderItem, VendorDelApi, DelApiParam
from coupon.models import Coupon
from customercredit.models import CreditReconciliationSummary, CustomerCredit
from customercredit.views import get_available_credit_for_order
from django.db.models import Q
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from myutils.decimal_utils import round_decimal
from wishlist.models import Wishlist, WishlistItem

from datetime import timedelta,datetime
from django.db.models import Q
from django.utils import timezone
import pytz
import attr
from django.conf import settings
from myutils.geo_code import ShipAddr, get_address_lat_lng


import requests
from checkout import checkout2
import json
# not needed yet but we will later
CART_ID_SESSION_KEY = 'cart_id'
# get the current user's cart id, sets new one if blank

def _set_cart_id(request, cart_id):
    request.session[CART_ID_SESSION_KEY] = cart_id
    # if request.session.get(CART_ID_SESSION_KEY, '') == '':
    #     request.session[CART_ID_SESSION_KEY] = _generate_cart_id()
    # return request.session[CART_ID_SESSION_KEY]

def _cart_id(request):
    if request.session.get(CART_ID_SESSION_KEY, '') == '':
        request.session[CART_ID_SESSION_KEY] = _generate_cart_id()

    # print CART_ID_SESSION_KEY, request.session[CART_ID_SESSION_KEY]

    return request.session[CART_ID_SESSION_KEY]

def _system_cart_id(request, vendor_id):
    SYSTEM_CART_ID_SESSION_KEY= "system_cart_id_for_vendorid#%s" % vendor_id
    if request.session.get(SYSTEM_CART_ID_SESSION_KEY, '') == '':
        request.session[SYSTEM_CART_ID_SESSION_KEY] = _generate_cart_id()

    # print SYSTEM_CART_ID_SESSION_KEY , request.session[SYSTEM_CART_ID_SESSION_KEY]

    return request.session[SYSTEM_CART_ID_SESSION_KEY]

def _generate_cart_id():
    cart_id = ''
    characters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz1234567890!@$^&*()'
    cart_id_length = 50
    for y in range(cart_id_length):
        cart_id += characters[random.randint(0, len(characters) - 1)]
    return cart_id

# return all items from the current user's cart
def get_cart_items(request,cart_id=None):

    if settings.ECOMM_COUNTRY == "UK":
        if cart_id:
            cart_items= CartItem.objects.prefetch_related('vendor_product__vendor').select_related('vendor_product__product').filter(cart_id=cart_id)
        else:
            cart_items= CartItem.objects.prefetch_related('vendor_product__vendor').select_related('vendor_product__product').filter(cart_id=_cart_id(request))
    else:
        if cart_id:
            cart_items= CartItem.objects.prefetch_related('vendor_product__vendor').select_related('vendor_product__product').filter(cart_id=cart_id)
        elif request.user.is_authenticated and not (request.user.is_superuser) and not (request.user.is_staff):
            cart_items= CartItem.objects.prefetch_related('vendor_product__vendor').select_related('vendor_product__product').filter(user=request.user)
        else:
            cart_items= CartItem.objects.prefetch_related('vendor_product__vendor').select_related('vendor_product__product').filter(cart_id=_cart_id(request))

    # update cust category *****
    if request.user.is_authenticated and not (request.user.is_superuser) and not (request.user.is_staff):
        prof=UserProfile.objects.get(user=request.user)
        cust_category=prof.customer_cat
        if cust_category:
            vp_ids=[ci.vendor_product_id for ci in cart_items]
            cust_cat_pricing_qs=CustomerCategoryPricing.objects.filter(vendor_product_id__in=vp_ids, customer_cat=cust_category)
            cust_cat_pricing_dict={}
            for pricing in cust_cat_pricing_qs:
                cust_cat_pricing_dict[pricing.vendor_product_id]=pricing.discount_percent
            for ci in cart_items:
                ci.set_customer_category( cust_cat_pricing_dict.get(ci.vendor_product_id,None) )

    return cart_items

def get_cart_items_by_cartid(cart_id):
    cart_items= CartItem.objects.prefetch_related('vendor_product__vendor').select_related('vendor_product__product').filter(cart_id= cart_id)

    return cart_items

def update_cart_with_user(request, cart_id):
    if not request.user.is_authenticated:
        raise Exception("you need to be logged in to checkout !")
    if cart_id:
        cart_items= CartItem.objects.filter(cart_id=cart_id).update(user=request.user)
    else:
        cart_items= CartItem.objects.filter(cart_id=_cart_id(request)).update(user=request.user)

def get_system_cart_items(request, vendor_id):
    cart_items= CartItem.objects.prefetch_related('vendor_product__vendor').select_related('vendor_product__product').filter(cart_id=_system_cart_id(request, vendor_id))

    return cart_items

class ProductNotSoldByVendorError(Exception):

    def __init__(self, product, vendor):
        self.product = product
        self.vendor = vendor

    def __str__(self):
        return "This product - %s is not sold by vendor -%s" % (self.product.title, self.vendor.title)

class NotEnoughProductStockWithVendorError(Exception):

    def __init__(self, product, vendor ):
        self.product = product
        self.vendor = vendor

    def __str__(self):
        if settings.ECOMM_COUNTRY == "UK":
            return str("Store -%s does not have enough stock of product -%s" % (self.vendor.title, self.product.title))
        else:
            return str("Franchise -%s does not have enough stock of product -%s" % (self.vendor.title, self.product.title))

# add an item to the cart*
def add_to_cart(request, product_slug, vendor_id, quantity, package_id=None, subscription_id=None):
    postdata = request.POST.copy()

    # product_slug = postdata.get('product_slug', '')
    # quantity = postdata.get('quantity', 1)
    # vendor_id = postdata.get('vendor_id', 0)
    if vendor_id == 0:
        raise Exception("error: invalid vendor id")

    # fetch the product or return a missing page error
    # p = get_object_or_404(Product, slug=product_slug, vendor_id=vendor_id)

    # check if vendor product exits *************************
    vendor_product=None
    # p=None
    # vendor_slug=None
    try:

        vendor_product = VendorProduct.objects.\
            select_related('product').select_related('vendor').\
            get(product__slug=product_slug, vendor_id=vendor_id, product__is_active=True, is_active=True)
        # p = vendor_product.product
        # vendor_slug = vendor_product.vendor.slug
    except Exception as e:
        raise e

    # get products in cart **************
    cart_products = get_cart_items(request)

    # validate if enough stock exists for prod to add to cart***
    qty_to_add = int(quantity)
    for cart_item in cart_products:
        if cart_item.vendor_product_id == vendor_product.id :
            qty_to_add += cart_item.quantity

    stock_qs=ProductStockSummary.objects.filter(vendor_product = vendor_product)
    if stock_qs:
        if stock_qs.first().quantity < qty_to_add:
            raise NotEnoughProductStockWithVendorError(vendor_product.product, vendor_product.vendor)
    # check to see if item is already in cart *************
    # if present augument the qty
    product_in_cart = False
    for cart_item in cart_products:
            if cart_item.vendor_product_id == vendor_product.id :
                if not package_id:
                        cart_item.augment_quantity(quantity)
                else:
                    cart_item.quantity = quantity
                    cart_item.package_id = package_id
                    cart_item.subscription_id = subscription_id
                    cart_item.save()
                product_in_cart = True

    # else add the item to cart ***************************
    if not product_in_cart:
        # create and save a new cart item
        ci = CartItem()
        ci.vendor_product= vendor_product
        ci.quantity = quantity
        ci.cart_id = _cart_id(request)
        ci.package_id = package_id
        ci.subscription_id = subscription_id
        if request.user.is_authenticated:
            ci.user= request.user

        ci.save()

# add an item to the cart*
# def system_add_to_cart(request, product_id, quantity, vendor_id, product, vendor):
def system_add_to_cart(request,  vendor, cart_item_summary_dict):

    # check weather all products in cart are present with this vendor***
    # for product_id, item_tuple in cart_item_summary_dict.items():

        # qty , product, vendor =item_tuple
        #

    product_ids = [product_id for product_id, item_tuple in cart_item_summary_dict.items()]

    # fetch the product or return a missing page error
    # p = get_object_or_404(Product, slug=product_slug, vendor_id=vendor_id)

    # check if vendor product exits *************************
    vendor_products=None

    vendor_products = VendorProduct.objects.filter(product_id__in=product_ids, \
        vendor_id=vendor.id, product__is_active=True, is_active=True)

    product_present_dict = {}
    if vendor_products:
        product_present_dict = dict([(vp.product_id , vp) for vp in vendor_products])

    errors =[]
    for product_id, item_tuple in cart_item_summary_dict.items():
        qty, product = item_tuple
        if product_id in product_present_dict:
            pass
        else:
            errors.append("This product - %s is not sold by vendor -%s" % (product.title, vendor.title))

    # check if enough stock is present ************
    if  len(errors) == 0:

        # check if item is in stock
        product_stock_qs=ProductStockSummary.objects.filter(vendor_product__in=vendor_products).select_related('vendor_product').select_related('vendor_product__product')

        product_stock_present_dict = {}
        if product_stock_qs:
            product_stock_present_dict = dict([(ps.vendor_product.product_id, ps.quantity) for ps in product_stock_qs])

        for product_id, item_tuple in cart_item_summary_dict.items():
            qty, product = item_tuple

            if product_id in product_stock_present_dict:
                qty_present = product_stock_present_dict[product_id]

                if qty > qty_present :
                    errors.append("This vendor -%s does not have enough stock of this product -%s" % (vendor.title, product.title))
            else:
                errors.append("This vendor -%s does not have enough stock of this product -%s" % (vendor.title, product.title))

    if len(errors) == 0:

        # get products in cart **************
        cart_products = get_system_cart_items(request,vendor.id)

        system_cart_id = _system_cart_id(request, vendor.id)
        for cart_item in cart_products:
            if cart_item.vendor_product.product_id in cart_item_summary_dict:
                pass
            else:
                # remove from cart*********

                ci_qs=CartItem.objects.filter( cart_id= system_cart_id, vendor_product = cart_item.vendor_product )
                if ci_qs:
                    ci_qs.delete()

        for product_id, item_tuple in cart_item_summary_dict.items():
            qty, product = item_tuple

            vendor_product = None
            if product_id in product_present_dict:
                vendor_product = product_present_dict[product_id]

                # check to see if item is already in cart *************
                # if present augument the qty
                product_in_cart = False
                for cart_item in cart_products:
                    if cart_item.vendor_product_id == vendor_product.id :
                        product_in_cart = True
                        if cart_item.quantity != qty:
                            cart_item.update_quantity(qty)

                # else add the item to cart ***************************
                if not product_in_cart:
                    # create and save a new cart item
                    ci = CartItem()
                    ci.vendor_product= vendor_product
                    ci.quantity = qty
                    ci.cart_id = _system_cart_id(request, vendor.id)
                    ci.save()
            else:
                pass
                # raise excpetion
                # this shd never occur****
                #
    #print "errors", errors
    return errors

def remove_from_cart2(request):
    postdata = request.POST.copy()

    product_slug = postdata.get('product_slug', '')
    vendor_id = postdata.get('vendor_id', 0)

    if vendor_id == 0:
        raise Exception("error: invalid vendor id")

    # fetch the product or return a missing page error
    # p = get_object_or_404(Product, slug=product_slug, vendor_id=vendor_id)

    # check if vendor product exits *************************
    vendor_product=None
    try:

        vendor_product = VendorProduct.objects.get(product__slug=product_slug, \
            vendor_id=vendor_id, product__is_active=True, is_active=True)
    except Exception as e:
        raise e

    CartItem.objects.filter(cart_id=_cart_id(request), vendor_product = vendor_product).delete()

def cart_distinct_item_count(cart_items):
    return cart_items.count()

def get_single_item(request, item_id, cust_cart_id=None):
    item=None
    if not cust_cart_id:
        try:
            item=CartItem.objects.\
                select_related('vendor_product').\
                select_related('vendor_product__product').\
                select_related('vendor_product__vendor').get(id = item_id, cart_id= _cart_id(request))
        except CartItem.DoesNotExist:
            pass
    else:
        try:
            item=CartItem.objects.\
                select_related('vendor_product').\
                select_related('vendor_product__product').\
                select_related('vendor_product__vendor').get(id = item_id, cart_id= cust_cart_id)
        except CartItem.DoesNotExist:
            pass

    return item

    # return get_object_or_404(CartItem, id=item_id, cart_id=_cart_id(request))

def get_single_item_from_system_cart(request, item_id, vendor_id):
    item=None
    try:
        item=CartItem.objects.\
            select_related('vendor_product').\
            select_related('vendor_product__product').\
            select_related('vendor_product__vendor').\
            get(id = item_id, cart_id= _system_cart_id(request, vendor_id))
    except CartItem.DoesNotExist:
        pass

    return item
    # return get_object_or_404(CartItem, id=item_id, cart_id=_system_cart_id(request, vendor_id))

# update quantity for single item
def update_cart(request, cust_cart_id=None):
    postdata = request.POST.copy()

    item_id = postdata['item_id']
    quantity = postdata['quantity']

    # handle system cart as well ******************
    cart_type=None
    vendor_id=None
    if 'cart_type' in postdata:
        cart_type = postdata['cart_type']
        vendor_id = postdata['vendor_id']

    cart_item=None
    if cart_type and cart_type=="system":
        cart_item = get_single_item_from_system_cart(request, item_id, vendor_id)
    else:
        if not cust_cart_id:
            cart_item = get_single_item(request, item_id)
        else:
            cart_item = get_single_item(request, item_id, cust_cart_id)
    # *****************************

    if cart_item:
        if int(quantity) > 0:
            qty_to_add = int(quantity)
            stock_qs=ProductStockSummary.objects.filter(vendor_product = cart_item.vendor_product)
            if stock_qs:
                if stock_qs.first().quantity < qty_to_add:
                    raise NotEnoughProductStockWithVendorError(cart_item.vendor_product.product, cart_item.vendor_product.vendor)

            cart_item.quantity = int(quantity)
            cart_item.save()
        else:
            remove_from_cart(request)

# remove a single item from cart
def remove_from_cart(request, cart_id=None):
    postdata = request.POST.copy()
    cart_item=None
    item_id = postdata['item_id']
    # handle system cart **************
    cart_type=None
    vendor_id=None
    if 'cart_type' in postdata:
        cart_type = postdata['cart_type']
        vendor_id = postdata['vendor_id']
    if cart_type and cart_type=="system":
        cart_item = get_single_item_from_system_cart(request, item_id, vendor_id)
    else:
        if not cart_id:
            cart_item = get_single_item(request, item_id)
        else:
            cart_item = get_single_item(request, item_id, cart_id)

    # *****************************

    if cart_item:
        cart_item.delete()

def move_to_wishlist(request, cart_id=None):
    postdata = request.POST.copy()
    cart_item=None
    item_id = postdata['item_id']
    # handle system cart **************
    cart_type=None
    vendor_id=None
    vendor_product_slug=None
    if 'cart_type' in postdata:
        cart_type = postdata['cart_type']
        vendor_id = postdata['vendor_id']
    else:
        vendor_id = postdata['vendor_id']
        vendor_product_slug = postdata['vendor_product_slug']

    if cart_type and cart_type=="system":
        cart_item = get_single_item_from_system_cart(request, item_id, vendor_id)
    else:
        if not cart_id:
            cart_item = get_single_item(request, item_id)
        else:
            cart_item = get_single_item(request, item_id, cart_id)

    #move to wishlist
    # profile = request.user.userprofile
    # profile = UserProfile(user=request.user)
    # print(profile,"+++++++++++++++++++")
    # print(request.user)
    try:
        vendor_product = VendorProduct.objects.get(
            product__slug=vendor_product_slug, vendor_id=vendor_id, product__is_active=True, is_active=True)
        wishlist, created = Wishlist.objects.get_or_create(
            customer=request.user)

        msg = None
        if wishlist:
            if created:
                WishlistItem.objects.create(
                    wishlist=wishlist, vendor_product=vendor_product)
                msg="Product added to Wishlist."
            else:
                try:

                    WishlistItem.objects.get(
                        wishlist=wishlist, vendor_product=vendor_product)
                    msg = "This Product already exists in your wishlist !"
                except  WishlistItem.DoesNotExist:
                    WishlistItem.objects.create(
                        wishlist=wishlist, vendor_product=vendor_product)
                    msg="Product added to Wishlist."
                except WishlistItem.MultipleObjectsReturned:
                    msg = "This Product already exists in your wishlist !"

            html = ''
            messages.add_message(request, messages.INFO, msg)

    except Exception as e:
        pass

    # *****************************
    if cart_item:
        cart_item.delete()

# gets the total cost for the current cart
def cart_subtotal(request):
    cart_total = decimal.Decimal('0.00')
    cart_products = get_cart_items(request)
    for cart_item in cart_products:
        cart_total += cart_item.price() * cart_item.quantity
    return round_decimal(cart_total)

def is_empty(request):
    return cart_distinct_item_count(request) == 0

def empty_cart(request):
    user_cart = get_cart_items(request)
    user_cart.delete()

def empty_cart_payumoney_success(request,user):
    user_cart = CartItem.objects.filter(user=user)
    user_cart.delete()

def get_total_weight_in_grams(request):
    total_weight_in_grams = decimal.Decimal('0.00')
    cart_products = get_cart_items(request)
    for cart_item in cart_products:
        total_weight_in_grams += cart_item.total_weight_in_grams()

    return total_weight_in_grams

class VendorCart(object):

    """VendorCart"""

    def __init__(self, shipping_option, vendor, vendor_id, cart_items, subtotal,
                 shipping_charges, shipping_charges_slab_from_gms,
                 shipping_charges_slab_to_gms, shipping_charges_slab_from_price,
                 shipping_charges_slab_to_price, shipping_charge_type, coupon_discount_amount=0.0):

        super(VendorCart, self).__init__()
        self.vendor = vendor
        self.vendor_id = vendor_id
        self.cart_items = cart_items
        self.subtotal = subtotal
        self.shipping_option = shipping_option
        self.shipping_charges_slab_to_gms = shipping_charges_slab_to_gms
        self.shipping_charges_slab_from_gms = shipping_charges_slab_from_gms
        self.shipping_charges_slab_from_price = shipping_charges_slab_from_price
        self.shipping_charges_slab_to_price = shipping_charges_slab_to_price
        self.shipping_charge_type = shipping_charge_type
        self.coupon_discount_amount= coupon_discount_amount

        if self.shipping_option == 'free':
            self.shipping_charges = decimal.Decimal('0.00')
            self.total = self.subtotal
        else:
            self.shipping_charges = shipping_charges
            self.total = self.subtotal + self.shipping_charges

        if self.coupon_discount_amount > 0.0:
            self.total = self.total - self.coupon_discount_amount

class Carts(object):

    """docstring for Cart"""

    def __init__(self, vendor_carts, items, total):
        super(Carts, self).__init__()
        self.vendor_carts = vendor_carts
        self.items = items
        self.total = total

def calc_coupon_disc(coupon, is_coupon_applied,vend_id,c_items, cart_total):
    """calculate coupon discount

    [description]

    Arguments:
        coupon {[type]} -- [description]
        is_coupon_applied {bool} -- [description]
        vend_id {[type]} -- [description]
        c_items {[type]} -- [description]
        cart_total {[type]} -- [description]

    Returns:
        [type] -- [description]
    """
    # coupon discount ***********
    disc_amt = decimal.Decimal(0)
    if coupon and is_coupon_applied == False and coupon.applicable_to_vendor(vend_id) \
        and coupon.applicable_to_categories_products(c_items):

        is_coupon_applied = True

        disc_type = None
        appl_tot_amt = decimal.Decimal(0)
        appl_prods = coupon.products.all()
        appl_cats = coupon.categories.all()
        if appl_prods or appl_cats:
            for cart_item in c_items:
                # product applicable
                is_product_applicable  = False
                for prod in appl_prods:
                    if cart_item.get_product().id == prod.id:
                        appl_tot_amt += cart_item.get_item_total()
                        is_product_applicable =True
                        break
                # category is applicable
                if is_product_applicable == False:
                    for cat in appl_cats:
                        prod_cats = cart_item.get_product_categories()
                        for prod_cat in prod_cats:
                            if cat.id == prod_cat.id:
                                appl_tot_amt += cart_item.get_item_total()
                                break
        else:
            appl_tot_amt = cart_total
        disc_type = coupon.discount_type
        if coupon.discount_type == "percentage":
            disc_amt = (appl_tot_amt * coupon.discount_percent/ decimal.Decimal(100))
        elif coupon.discount_type == "amount":
            disc_amt = coupon.discount_amount

    return disc_amt, is_coupon_applied

def get_free_shp_opt(shp_chrgs):
    """ free shp option

    [description]

    Arguments:
        cart_total {[type]} -- [description]
    """
    if shp_chrgs:
        return 'no'
    else:
        return 'free'

    # qs = FreeShippingOrderValue.objects.all()
    # if not qs:
    #     return 'no'

    # # assert qs , "free shipping order value needs to be setup !"
    # free_shipping = qs.first()
    # return 'free' if free_shipping and (cart_total >= free_shipping.free_shipping_ordervalue) else  'no'

def get_free_shp_charges_by_order_date(vendor,tot_amt,shp_chrgs,order_date):
    shipping_charges = shp_chrgs
    # today = timezone.now()
    ven_shp_val = VenFreeShpOrdVal.objects.filter(Q(end__gte=order_date) & Q(start__lte=order_date),vendor=vendor,active=True).first()
   
    free_shipping = FreeShippingOrderValue.objects.filter(Q(end__gte=order_date) & Q(start__lte=order_date),active=True).first()
   
    if ven_shp_val:
        # for ven_shp in ven_shp_val:
        if ven_shp_val and tot_amt >= ven_shp_val.ord_val:
            shipping_charges=decimal.Decimal('0.00')
    else:
        # for free_shp in free_shipping:
        if free_shipping and (tot_amt >= free_shipping.free_shipping_ordervalue):
            shipping_charges=decimal.Decimal('0.00')

    return shipping_charges


def get_free_shp_charges(vendor,tot_amt,shp_chrgs):
    shipping_charges = shp_chrgs
    today = timezone.now()
    ven_shp_val = VenFreeShpOrdVal.objects.filter(Q(end__gte=today) & Q(start__lte=today),vendor=vendor,active=True).first()
   
    free_shipping = FreeShippingOrderValue.objects.filter(Q(end__gte=today) & Q(start__lte=today),active=True).first()
   
    if ven_shp_val:
        # for ven_shp in ven_shp_val:
        if ven_shp_val and tot_amt >= ven_shp_val.ord_val:
            shipping_charges=decimal.Decimal('0.00')
    else:
        # for free_shp in free_shipping:
        if free_shipping and (tot_amt >= free_shipping.free_shipping_ordervalue):
            shipping_charges=decimal.Decimal('0.00')

    return shipping_charges

def calc_shp_chargs(vendor,tot_amt,tot_wt_gms):
    """calculate shp charges

    [description]

    Arguments:
        vendor {[type]} -- [description]
        tot_amt {[type]} -- [description]
        tot_wt_gms {[type]} -- [description]

    Returns:
        [type] -- [description]
    """
    shp_chrgs = decimal.Decimal('0.00')
    shp_chrgs_slab_from_gms = 0
    shp_chrgs_slab_to_gms = 0
    shp_chrgs_slab_from_price = 0
    shp_chrgs_slab_to_price = 0
    shp_chrgs_type = None
    shp_chrgs = 0

    # get vendor specific shp grp
    vendor_ship_charge_groups = VendorShippingChargesGroup.objects.filter(vendor=vendor, is_active=True)
    # if not --get shp grp across all vendors
    if not vendor_ship_charge_groups:
        vendor_ship_charge_groups = VendorShippingChargesGroup.objects.filter(vendor__isnull=True, is_active=True)
    assert vendor_ship_charge_groups, "shipping charges need to be setup !"
    vendor_ship_charge_group = vendor_ship_charge_groups.first()
    # calculate shp charges
    shipping_charges_slabs = ShippingChargesSlab.objects.filter(vendor_shipping_charges_group=vendor_ship_charge_group)
    
    if vendor_ship_charge_group.charges_apply_type == VendorShippingChargesGroup.PRICE:
        for slab in shipping_charges_slabs:
            if slab.from_price <= tot_amt <= slab.to_price:
                shp_chrgs_slab_from_price = slab.from_price
                shp_chrgs_slab_to_price = slab.to_price
                shp_chrgs_type = slab.shipping_charge_type
                shp_chrgs = slab.amount
                break
    if vendor_ship_charge_group.charges_apply_type == VendorShippingChargesGroup.WEIGHT:
        for slab in shipping_charges_slabs:
            if slab.from_grams <= tot_wt_gms <= slab.to_grams:
                shp_chrgs_slab_from_gms = slab.from_grams
                shp_chrgs_slab_to_gms = slab.to_grams
                shp_chrgs_type = slab.shipping_charge_type
                shp_chrgs = slab.amount
                break
    if vendor_ship_charge_group.charges_apply_type == VendorShippingChargesGroup.PRICE_WEIGHT:
        for slab in shipping_charges_slabs:
            if slab.from_grams <= tot_wt_gms <= slab.to_grams \
                    and slab.from_price <= tot_amt <= slab.to_price:
                shp_chrgs_slab_from_gms = slab.from_grams
                shp_chrgs_slab_to_gms = slab.to_grams
                shp_chrgs_slab_from_price = slab.from_price
                shp_chrgs_slab_to_price = slab.to_price
                shp_chrgs_type = slab.shipping_charge_type
                shp_chrgs = slab.amount
                break

    shp_chrgs = get_free_shp_charges(vendor,tot_amt,shp_chrgs)
    return shp_chrgs, shp_chrgs_slab_from_gms, shp_chrgs_slab_to_gms, shp_chrgs_slab_from_price, shp_chrgs_slab_to_price, shp_chrgs_type

def make_vendor_cart(vend_id,c_items,coupon,vendor, is_coupon_applied):

    # vendor cart subtotal
    #
    is_coupon_applied=False
    cart_total = decimal.Decimal('0.00')
    for cart_item in c_items:
        cart_total += cart_item.get_item_total()
    cart_total = round_decimal(cart_total)

    # shp charges ************************
    # weight
    total_weight_in_grams = decimal.Decimal('0.00')
    total_product_price = decimal.Decimal('0.00')
    for cart_item in c_items:
        total_weight_in_grams += cart_item.get_total_weight_in_grams()
        total_product_price += cart_item.get_item_total()

    # # free shp opt
    # #
    # shipping_option = get_free_shp_opt(cart_total)

    # calculate shipping charges
    #
    # tup=calc_shp_chargs(vendor, total_product_price, total_weight_in_grams)
    # shp_chrgs, shp_chrgs_slab_from_gms, shp_chrgs_slab_to_gms, shp_chrgs_slab_from_price, shp_chrgs_slab_to_price, shp_chrgs_type = tup

    # shipping_option = get_free_shp_opt(shp_chrgs)

    shipping_charges = 0
    shipping_option = get_free_shp_opt(shipping_charges)
    shp_chrgs = decimal.Decimal('0.00')
    shp_chrgs_slab_from_gms = 0
    shp_chrgs_slab_to_gms = 0
    shp_chrgs_slab_from_price = 0
    shp_chrgs_slab_to_price = 0
    shp_chrgs_type = None
    shp_chrgs = 0
    # coupon discount ***********
    #
    coupon_discount_amount, is_coupon_applied = calc_coupon_disc(coupon, is_coupon_applied,vend_id,c_items, cart_total)

    vendor_cart = VendorCart(shipping_option,vendor, vend_id, c_items, cart_total, shp_chrgs, shp_chrgs_slab_from_gms, shp_chrgs_slab_to_gms, shp_chrgs_slab_from_price, shp_chrgs_slab_to_price, shp_chrgs_type, coupon_discount_amount)

    return vendor_cart, is_coupon_applied

def group_cart_by_vendor(cart_items, vendor_dict, coupon=None):
    """[summary]

    [description]

    Arguments:
        cart_items {[type]} -- [description]
        vendor_dict {[type]} -- [description]

    Keyword Arguments:
        coupon {[type]} -- [description] (default: {None})

    Returns:
        [type] -- [description]
    """

    # grp items by vendor dict
    #
    cart_items_by_vendor = collections.defaultdict(list)
    for item in cart_items:
        # print(item.__dict__)
        if item.vendor_product:
            cart_items_by_vendor[str(item.vendor_product.vendor_id)].append(item)

    vendor_carts = []
    is_coupon_applied = False
    for vend_id, c_items in cart_items_by_vendor.items():
        vendor_cart, is_coupon_applied= make_vendor_cart(vend_id,c_items,coupon, vendor_dict.get(vend_id), is_coupon_applied)
        vendor_carts.append(vendor_cart)

    return vendor_carts

def get_vendor_carts_total(vendor_carts):
    # total = decimal.Decimal('0.00')
    # if vendor_carts and len(vendor_carts) > 0:
    #     for cart in vendor_carts:
    #         total += cart.total
    #     return total
    # else:
    #     return decimal.Decimal('0.00')
    return sum(map(lambda c: c.total, vendor_carts) , decimal.Decimal(0))

class VendorCartForCheckout(object):

    """VendorCart for checkout"""

    def __init__(self, shipping_option, vendor_id,  vendor, vendor_stateprovince_id, vendor_cart_items, shipping_charges_slabs, vendor_ship_charge_group, cash_on_delivery_percent, credit_summary, avilable_wallet_amout, entry_tax_dict, delivery_option=None, shipping_state=None, payment_method=None, avail_credit=None, coupon=None, tax_class_dict=None, customer_cat=None, available_reward_points=None, redeem_reward_points=None, cod_applicable=None,delivery_args={}):
        super(VendorCartForCheckout, self).__init__()

        self.vendor_id = vendor_id
        self.vendor = vendor
        self.vendor_stateprovince_id = vendor_stateprovince_id
        self.cart_items = vendor_cart_items
        self.credit_summary = credit_summary
        self.coupon = coupon
        self.available_reward_points = available_reward_points
        self.redeem_reward_points = redeem_reward_points
        self.redeemed_reward_points = decimal.Decimal(0)

        self.coupon_applicable_total = decimal.Decimal(0)

        self.balance_payable_by_payment_method = decimal.Decimal(0)

        self.avail_credit = avail_credit
        self.availed_credit_amount = decimal.Decimal(0)
        self.can_avail_credit = False
        self.can_redeem_reward_points = False
        self.cod_applicable = cod_applicable
        self.shipping_option = shipping_option
        self.delivery_args = delivery_args
        self.error_line = ""

        # print("vendor carts for checkout",self.delivery_args)
        # print avail_credit

        # print credit_summary.__dict__
        # if credit_summary and credit_summary.amount > 0 and \
        #     credit_summary.status == CreditReconciliationSummary.APPROVED:
        #     self.can_avail_credit=True
        # print("to avail_credit",avilable_wallet_amout )
        if avilable_wallet_amout > 0:
            self.can_avail_credit=True
        if available_reward_points >0:
            self.can_redeem_reward_points = True
        self.payment_method=None
        # print(self.can_redeem_reward_points)
        if payment_method:
            self.payment_method = payment_method

        self.shipping_state=None
        if shipping_state:
            self.shipping_state =shipping_state

        self.entry_tax=None
        self.entry_tax_percent=decimal.Decimal(0)
        self.entry_tax_amount = decimal.Decimal(0)

        self.intra_state_tax_strategy = True

        for cart_item in vendor_cart_items:
            cart_item.set_intra_state_tax_strategy(True)

        # import pdb; pdb.set_trace()
        if self.shipping_state != self.vendor_stateprovince_id:
            self.intra_state_tax_strategy = False
            for cart_item in vendor_cart_items:
                cart_item.set_intra_state_tax_strategy(False)

        # set customer category for cust cat pricing ***

        vp_ids=[]
        for cart_item in vendor_cart_items:
            vp_ids.append(cart_item.vendor_product_id)

        # update cust category *****
        if customer_cat:
            cust_cat_pricing_qs=CustomerCategoryPricing.objects.filter(vendor_product_id__in=vp_ids, customer_cat=cust_category)
            cust_cat_pricing_dict={}

            for pricing in cust_cat_pricing_qs:
                cust_cat_pricing_dict[pricing.vendor_product_id]=pricing.discount_percent
            cart_item.set_customer_category( cust_cat_pricing_dict.get(cart_item.id,None) )

        # cart_item.set_customer_category(customer_cat)

            # if shipping_state in entry_tax_dict:
            #     self.entry_tax =  entry_tax_dict[self.shipping_state]
            #     self.entry_tax_percent = self.entry_tax.tax_percent
            # else:
            #     pass
            #     # log saying no entry tax present in db for this state.

        self.cash_on_delivery_percent= decimal.Decimal(0)
        self.cash_on_delivery_charges = decimal.Decimal(0)

        if cash_on_delivery_percent > 0:
            self.cash_on_delivery_percent = cash_on_delivery_percent

        # print self.cash_on_delivery_percent

        self.delivery_option=None
        self.delivery_option_title = None
        self.delivery_option_percent = decimal.Decimal(0)
        if delivery_option:
            self.delivery_option = delivery_option
            self.delivery_option_title = delivery_option.title
            self.delivery_option_percent = delivery_option.percent

        # vendor cart subtotal *************************
        cart_total = decimal.Decimal('0.00')
        for cart_item in vendor_cart_items:
            cart_total += cart_item.get_item_total()

        self.subtotal = round_decimal(cart_total)
        #**************************************************

        self.coupon_discount_amount = decimal.Decimal(0)
        self.coupon_discount_type = None
        # print "before coupon discout", self.subtotal

        self.coupon_applicable_total= decimal.Decimal(0)
        # print self.coupon
        if self.coupon:

            applicable_products = self.coupon.products.all()
            applicable_cats = self.coupon.categories.all()

            if applicable_products or applicable_cats:
                for cart_item in vendor_cart_items:
                    # product applicable
                    is_product_applicable  = False
                    for prod in applicable_products:
                        if cart_item.get_product().id == prod.id:
                            self.coupon_applicable_total += cart_item.get_item_total()
                            is_product_applicable =True
                            break

                    # category is applicable
                    if is_product_applicable == False:
                        for cat in applicable_cats:

                            prod_cats = cart_item.get_product_categories()

                            for prod_cat in prod_cats:
                                if cat.id == prod_cat.id:
                                    self.coupon_applicable_total += cart_item.get_item_total()
                                    break
            else:
                self.coupon_applicable_total = self.subtotal

            self.coupon_discount_type = self.coupon.discount_type

            if self.coupon.discount_type == "percentage":
                self.coupon_discount_amount = (self.coupon_applicable_total * self.coupon.discount_percent/ decimal.Decimal(100))
                self.subtotal = round_decimal( self.subtotal -  self.coupon_discount_amount )
            elif self.coupon.discount_type == "amount":
                self.coupon_discount_amount = self.coupon.discount_amount
                self.subtotal = round_decimal( self.subtotal -  self.coupon_discount_amount )

        # print "coupon discout",self.coupon_discount_amount
        # print self.subtotal

        # entry tax ****************************************
        if self.entry_tax:
            self.entry_tax_amount = round_decimal( self.entry_tax_percent * self.subtotal /decimal.Decimal(100))

        self.subtotal = round_decimal(self.subtotal + self.entry_tax_amount)

        # total weight ***********
        total_weight_in_grams = decimal.Decimal('0.00')

        # total product price ************
        total_product_price = decimal.Decimal('0.00')

        for cart_item in vendor_cart_items:
            total_weight_in_grams += cart_item.get_total_weight_in_grams()
            # print("cart_item.get_total_weight_in_grams()", cart_item.get_total_weight_in_grams())
            total_product_price +=cart_item.get_item_total()

        self.total_weight_in_grams = total_weight_in_grams
        #**************************************************

        # vendor cart shipping charges ****************************************
        shipping_charges_slab_from_gms = decimal.Decimal('0.00')
        shipping_charges_slab_to_gms = decimal.Decimal('0.00')
        shipping_charges_slab_from_price = 0
        shipping_charges_slab_to_price = 0
        shipping_charge_type = None
        shipping_charges = 0
        self.svc_code_id = delivery_args.get("svc_code_id")
        self.del_choice_id = delivery_args.get("del_choice_id")
        self.del_slot_id = delivery_args.get("del_slot_id")

        
        # for c_item in self.cart_items:
        #     c_item.del_choice_id = self.del_choice_id
        #     c_item.del_slot_id = self.del_slot_id
        #     c_item.save()

        # UDATED DELIVERY METHOD CODE PART
        # try:
        #     # pass
        #     vendor_del_api = VendorDelApi.objects.get(is_active=True, vendor_id=self.vendor_id)
        # except VendorDelApi.DoesNotExist:
        #     print("delivery api for vendor Does not defined ")
        #     raise Exception("delivery api for vendor Does not defined ")
        # if self.svc_code_id and self.svc_code_id not in ['-1', '-2']:
        del_api_enum = None
        svc_code_instance = None
        if settings.USE_SVC_CODE and self.svc_code_id and self.svc_code_id not in ["-1", "-2"]:
            svc_code_instance = ServiceCode.objects.get(id=self.svc_code_id)
            del_api_enum = svc_code_instance.del_api_enum
        # if settings.ECOMM_COUNTRY == "UK":# and vendor_del_api.del_api_enum != "self" :
        if settings.USE_SVC_CODE:
            delivery_data = get_delivery_data(delivery_args, self.vendor_id, del_api_enum, self.total_weight_in_grams)
            # print(delivery_data, "delivery_data")


            if delivery_data:
                shipping_charges = delivery_data.sum_ship_charge
        error_line = None
        if svc_code_instance and svc_code_instance.del_api_enum == "dunzo":
            if 'shipaddr_data' in delivery_args.keys():
                shipping_charges, error_line = get_dunzo_charges(self.vendor_id, delivery_args.get("shipaddr_data",None))

            # shipping_charges = get_dunzo_charges(store_address_id, ship_address_id)

        if error_line :
            self.error_line = error_line
        shipping_charges = get_free_shp_charges(vendor,total_product_price,shipping_charges)
               
        # else:
        #     tup=calc_shp_chargs(vendor, total_product_price, total_weight_in_grams)
        #     shipping_charges, shipping_charges_slab_from_gms, shipping_charges_slab_to_gms, shipping_charges_slab_from_price, shipping_charges_slab_to_price, shipping_charge_type = tup


        #     if self.delivery_option:
        #         shipping_charges = round_decimal( shipping_charges + (shipping_charges * self.delivery_option.percent / decimal.Decimal(100)) )


        self.shipping_charges = shipping_charges
        self.shipping_charges_slab_to_gms = shipping_charges_slab_to_gms
        self.shipping_charges_slab_from_gms = shipping_charges_slab_from_gms
        self.shipping_charges_slab_from_price = shipping_charges_slab_from_price
        self.shipping_charges_slab_to_price = shipping_charges_slab_to_price
        self.shipping_charge_type = shipping_charge_type
        #**************************************************

        # shp_charges = None
        # shipping_charges = get_free_shp_charges(vendor,total,shp_charges)
        shipping_option = get_free_shp_opt(self.shipping_charges)
        self.shipping_option = shipping_option
        if self.shipping_option == 'free':
            self.grand_total = self.subtotal
            self.shipping_charges = decimal.Decimal('0.00')
        else:
            self.grand_total = self.subtotal + self.shipping_charges


        # customer credit ****************************
        # availed_credit_amount = decimal.Decimal('0.00')
        #-----------------------------------------------


        


        if redeem_reward_points and available_reward_points > 0:

            if available_reward_points >= self.grand_total:

                self.redeemed_reward_points = self.grand_total
                self.balance_payable_by_payment_method = round_decimal( self.grand_total - self.redeemed_reward_points)
            else:
                self.redeemed_reward_points = available_reward_points
                # balance payable by payment method
                self.balance_payable_by_payment_method = round_decimal( self.grand_total - self.redeemed_reward_points)

        else:
            self.balance_payable_by_payment_method = round_decimal( self.grand_total - self.redeemed_reward_points)

        if self.grand_total==self.balance_payable_by_payment_method:

            if avail_credit and avilable_wallet_amout  > 0 :

                if avilable_wallet_amout >= self.grand_total:
                    self.availed_credit_amount = self.grand_total
                    self.balance_payable_by_payment_method = round_decimal( self.grand_total - self.availed_credit_amount)
                else:
                    self.availed_credit_amount = avilable_wallet_amout
                    # balance payable by payment method
                    self.balance_payable_by_payment_method = round_decimal( self.grand_total - self.availed_credit_amount)

            else:
                self.balance_payable_by_payment_method = round_decimal( self.grand_total - self.availed_credit_amount)
        else:
            if avail_credit and avilable_wallet_amout  > 0 :

                if avilable_wallet_amout >= self.grand_total:
                    self.availed_credit_amount = self.balance_payable_by_payment_method
                    self.balance_payable_by_payment_method = round_decimal( self.balance_payable_by_payment_method - self.availed_credit_amount)
                else:
                    self.availed_credit_amount = avilable_wallet_amout
                    # balance payable by payment method
                    self.balance_payable_by_payment_method = round_decimal( self.balance_payable_by_payment_method - self.availed_credit_amount)

            else:
                self.balance_payable_by_payment_method = round_decimal(self.balance_payable_by_payment_method - self.availed_credit_amount)

        # if avail_credit and credit_summary and credit_summary.amount > 0 and \
        #         credit_summary.status == CreditReconciliationSummary.APPROVED:

        #     if credit_summary.amount >= self.grand_total:
        #         self.availed_credit_amount = self.grand_total
        #         self.balance_payable_by_payment_method = round_decimal( self.grand_total - self.availed_credit_amount)
        #     else:
        #         self.availed_credit_amount = credit_summary.amount
        #         # balance payable by payment method
        #         self.balance_payable_by_payment_method = round_decimal( self.grand_total - self.availed_credit_amount)

        # else:
        #     self.balance_payable_by_payment_method = round_decimal( self.grand_total - self.availed_credit_amount)

        # print avail_credit
        # print self.availed_credit_amount
        # print self.grand_total
        # print self.balance_payable_by_payment_method

        # print self.payment_method

        self.cash_on_delivery_charges = decimal.Decimal(0)
        # if avail_credit and credit_summary and credit_summary.amount > 0 and \
        #         credit_summary.status == CreditReconciliationSummary.APPROVED:
        if (avail_credit and avilable_wallet_amout >0) or (redeem_reward_points and available_reward_points >0):

            if self.payment_method == "cod" and self.balance_payable_by_payment_method > 0:
                # self.cash_on_delivery_percent= decimal.Decimal(0)

                if self.cash_on_delivery_percent > 0:
                    # print "here"

                    self.cash_on_delivery_charges =round_decimal(self.balance_payable_by_payment_method * \
                        self.cash_on_delivery_percent / decimal.Decimal(100))

                    if self.cash_on_delivery_charges < decimal.Decimal(50):
                        self.cash_on_delivery_charges = decimal.Decimal(50)

                    self.balance_payable_by_payment_method = round_decimal( self.balance_payable_by_payment_method \
                        + self.cash_on_delivery_charges)
                    self.grand_total = round_decimal( self.grand_total + self.cash_on_delivery_charges)

                    # print self.cash_on_delivery_percent
                    # print self.cash_on_delivery_charges
                    # print self.balance_payable_by_payment_method
                    # print self.grand_total
        else:
            # cash on delivery charges*********************************************

            # self.cash_on_delivery_percent= decimal.Decimal(0)
            # self.cash_on_delivery_charges = decimal.Decimal(0)

            if self.payment_method == "cod" :
                self.cash_on_delivery_charges = round_decimal(self.balance_payable_by_payment_method * \
                    self.cash_on_delivery_percent / decimal.Decimal(100))

                if self.cash_on_delivery_charges < decimal.Decimal(50):
                    self.cash_on_delivery_charges = decimal.Decimal(settings.DEFAULT_COD_CHARGES)

                self.balance_payable_by_payment_method = round_decimal( self.balance_payable_by_payment_method \
                    + self.cash_on_delivery_charges)
                self.grand_total = round_decimal( self.grand_total + self.cash_on_delivery_charges)

            #**************************************************
        # print self.cash_on_delivery_percent
        # print self.cash_on_delivery_charges
        # print self.balance_payable_by_payment_method
        # print self.grand_total

    def get_total(self):
        return self.grand_total

    def get_subtotal(self):
        return self.subtotal

class CartsForCheckout(object):

    """carts for checkout"""

    @property
    def total(self):
        total = decimal.Decimal('0.00')
        for cart in self.vendor_carts:
            total += cart.get_total()

        total = round_decimal(total)
        return total

    @property
    def subtotal(self):
        total = decimal.Decimal('0.00')
        for cart in self.vendor_carts:
            total += cart.get_subtotal()

        total = round_decimal(total)
        return total

    # @property
    # def total_incl_cod_charges(self):

    #     total_incl_cod_charges = decimal.Decimal('0.00')
    #     for cart in self.vendor_carts:
    #         total_incl_cod_charges += cart.total_incl_cod_charges

    #     total_incl_cod_charges = round_decimal(total_incl_cod_charges)
    #     return total_incl_cod_charges

    @property
    def total_cash_on_delivery_charges(self):

        cash_on_delivery_charges = decimal.Decimal('0.00')
        for cart in self.vendor_carts:
            cash_on_delivery_charges += cart.cash_on_delivery_charges

        cash_on_delivery_charges = round_decimal(cash_on_delivery_charges)
        return cash_on_delivery_charges

    @property
    def total_shipping_charges(self):

        shipping_charges = decimal.Decimal('0.00')
        total = decimal.Decimal('0.00')
        for cart in self.vendor_carts:
            shipping_charges += cart.shipping_charges
            total += cart.subtotal
        # print(self,'lllll')
            shipping_charges = get_free_shp_charges(cart.vendor,total,shipping_charges)
        # free_shipping = FreeShippingOrderValue.objects.filter(is_active=True)
        # ven_shp_val = VenFreeShpOrdVal.objects.filter(vendor=self.vendor,is_active=True)
        # if ven_shp_val:
        #     for ven_shp in ven_shp_val:
        #         if total >= ven_shp.ord_val:
        #             shipping_charges=decimal.Decimal('0.00')
        # else:
        #     for free_shp in free_shipping:
        #         if free_shp and (total >= free_shp.free_shipping_ordervalue):
        #             shipping_charges=decimal.Decimal('0.00')

        shipping_charges = round_decimal(shipping_charges)
        return shipping_charges

    @property
    def total_coupon_discount_amount(self):

        coupon_discount_amount = decimal.Decimal('0.00')
        for cart in self.vendor_carts:
            coupon_discount_amount += cart.coupon_discount_amount

        coupon_discount_amount = round_decimal(coupon_discount_amount)
        return coupon_discount_amount

    @property
    def total_availed_credit_amount(self):

        availed_credit_amount = decimal.Decimal('0.00')
        for cart in self.vendor_carts:
            availed_credit_amount += cart.availed_credit_amount

        availed_credit_amount = round_decimal(availed_credit_amount)
        return availed_credit_amount

    @property
    def total_balance_payable(self):

        balance_payable = decimal.Decimal('0.00')
        for cart in self.vendor_carts:
            balance_payable += cart.balance_payable_by_payment_method

        balance_payable = round_decimal(balance_payable)
        return balance_payable

    @property
    def can_avail_credit(self):
        if settings.USE_ONLY_STORE_CREDIT:
            can_avail_credit = True 
        else:
            can_avail_credit=False
        for cart in self.vendor_carts:
            if cart.can_avail_credit and cart.can_avail_credit==True:
                can_avail_credit=True
                break

        return can_avail_credit

    @property
    def total_redeemed_reward_points(self):

        redeemed_reward_point = decimal.Decimal('0.00')
        for cart in self.vendor_carts:
            redeemed_reward_point += cart.redeemed_reward_points

        redeemed_reward_point = round_decimal(redeemed_reward_point)
        return redeemed_reward_point

    @property
    def can_redeem_reward_points(self):

        can_redeem_reward_points=False
        for cart in self.vendor_carts:
            if cart.can_redeem_reward_points and cart.can_redeem_reward_points==True:
                can_redeem_reward_points=True
                break

        return can_redeem_reward_points

    @property
    def error_line(self):
        error_line = None
        for cart in self.vendor_carts:
            if cart.error_line:
                error_line = cart.error_line
                return error_line


        return error_line

    def __init__(self, shipping_option, cart_items, cash_on_delivery_percent, credit_summaries, vendorwise_wallet_balance_dict, entry_tax_dict, delivery_option=None , shipping_state=None, payment_method=None, avail_credit=None , coupon = None , tax_class_dict=None, customer_cat=None, available_reward_points=None, redeem_reward_points=None, cod_applicable=None,delivery_args={}):

        super(CartsForCheckout, self).__init__()

        self.cart_items = cart_items
        self.cash_on_delivery_percent = cash_on_delivery_percent

        self.payment_method = payment_method

        self.coupon = coupon
        self.redeem_reward_points = redeem_reward_points
        self.available_reward_points = available_reward_points
        self.cod_applicable = cod_applicable
        self.shipping_option = shipping_option
        self.delivery_args = delivery_args
        

        # print("self.delivery_args", self.delivery_args)
        # if available_reward_points > 0 :
        #     redeem_reward_points = True

        # group cart items by vendor ******************************************
        cart_items_by_vendor = {}
        for item in cart_items:
            if str(item.vendor_product.vendor_id) in cart_items_by_vendor:
                cart_items_by_vendor[str(item.vendor_product.vendor_id)].append(item)
            else:
                item_list = []
                item_list.append(item)
                cart_items_by_vendor[str(item.vendor_product.vendor_id)] = item_list
        #**************************************************

        # group customer credit by vendor ****************
        # credit_by_vendor = {}
        # general_vendor_credit = None
        # # print(credit_summaries)
        # for credit_summary in credit_summaries:
        #     if credit_summary.vendors.all():
        #         for vendor in credit_summary.vendors.all():
        #             credit_by_vendor[str(vendor.id)] = credit_summary
        #     else:
        #         # print(credit_summary.vendors)
        #         general_vendor_credit = credit_summary
        #         #assume a customer having only a single credit summary
        #         break

        # print(credit_summary, general_vendor_credit)

        #***************************************

        # make vendor carts **********************************
        self.vendor_carts = []

        coupon2= None
        is_coupon_applied =False
        for vendor_id, vendor_cart_items in cart_items_by_vendor.items():
            coupon2=None
            if self.coupon and is_coupon_applied==False \
                and self.coupon.applicable_to_vendor(vendor_id) \
                and self.coupon.applicable_to_categories_products(vendor_cart_items):
                coupon2 = self.coupon
                is_coupon_applied=True

            credit_summary = None

            # print(str(vendor_id), credit_by_vendor)
            # if credit_by_vendor:

            #     if str(vendor_id) in credit_by_vendor:
            #         credit_summary = credit_by_vendor[str(vendor_id)]
            # else:
            #    credit_summary = general_vendor_credit

            avilable_wallet_amout = 0
            # print(vendor_id, vendorwise_wallet_balance_dict.keys(), ">>>>>>>>>>>>>>>>>>>")
            if int(vendor_id) in vendorwise_wallet_balance_dict.keys():
                avilable_wallet_amout = vendorwise_wallet_balance_dict[int(vendor_id)]
            # print('avilable_wallet_amout', avilable_wallet_amout)

            vendor_stateprovince_id= vendor_cart_items[0].vendor_product.vendor.state_id
            vendor = vendor_cart_items[0].vendor_product.vendor

            try:
                vendor_ship_charge_groups = VendorShippingChargesGroup.objects.filter(vendor=vendor, is_active=True)

                if vendor_ship_charge_groups.count() > 0:
                    pass
                else:
                    vendor_ship_charge_groups = VendorShippingChargesGroup.objects.filter(vendor__isnull=True, is_active=True)

                vendor_ship_charge_group = None
                if vendor_ship_charge_groups.count() > 0:
                    for vsg in vendor_ship_charge_groups:
                        vendor_ship_charge_group = vsg
                        break

                shipping_charges_slabs = ShippingChargesSlab.objects.filter(vendor_shipping_charges_group=vendor_ship_charge_group)
            except Exception as e:
                raise e

            vendor_cart = VendorCartForCheckout(shipping_option,vendor_id, vendor, vendor_stateprovince_id, vendor_cart_items, shipping_charges_slabs, vendor_ship_charge_group, cash_on_delivery_percent, credit_summary,avilable_wallet_amout, entry_tax_dict, delivery_option=delivery_option, shipping_state=shipping_state, payment_method=payment_method, avail_credit=avail_credit, coupon = coupon2, tax_class_dict=tax_class_dict, customer_cat=customer_cat, available_reward_points=available_reward_points, redeem_reward_points=redeem_reward_points, cod_applicable=cod_applicable,delivery_args=delivery_args)

            self.vendor_carts.append(vendor_cart)
        #******************************************




# @attr.s
# class DeliveryOption(object):
#     id = attr.ib(default=None)
#     title = attr.ib(default=None)
#     percent = attr.ib(default=None)



def get_carts_for_checkout(request, shipping_state=None, delivery_option_id=None, payment_method=None, avail_credit=None, coupon_code=None, cart_id=None, redeem_reward_points=None,delivery_args={}):
    # print(delivery_args,"delivery_args")
    # cust cat ***
    customer_cat = None
    vendorwise_wallet_balance_dict = {}
    available_reward_points = 0
    if request.user.is_authenticated:
        cust=UserProfile.objects.select_related('customer_cat').get(user=request.user)
        customer_cat=cust.customer_cat
        vendorwise_wallet_balance_dict  = get_available_credit_for_order(request.user)
        available_reward_points = get_customer_available_reward_point(request.user)
    # fetch delivery option

    delivery_option=None
    # if delivery_option_id and delivery_option_id !='-1' and delivery_option_id !='-2':
    #     # if settings.ECOMM_COUNTRY != "UK":
    #     delivery_option = DeliveryOption.objects.get(pk=delivery_option_id)

        # else:
        #     dp = delivery_option_id.split("-")
        #     dp_percent = int(dp[2])
        #     title = dp[1]
        #     # print(delivery_option_id,'delivery_option_id',dp,dp_percent)
        #     delivery_option = DeliveryOption(id=delivery_option_id,title=title,percent=dp_percent)

    tax_classes=Taxclass.objects.all()
    tax_class_dict = dict([ (t.id , t) for t in tax_classes])

    # fetch entry taxes
    entry_taxes=EntryTax.objects.all()
    entry_tax_dict=dict([ (tax.state_province_id, tax) for tax in entry_taxes])


    # cod charges
    cash_on_delivery_charges= decimal.Decimal(0)
    cash_on_delivery_percent = decimal.Decimal(0)
    if settings.ECOMM_COUNTRY != "UK":
        if not settings.PAYMENT_METHODS or 'cod' in settings.PAYMENT_METHODS:
            try:
                cash_on_delivery_percent = Cash_On_Delivery_Charges.objects.first().charge_percent
            except Exception as e:
                raise Exception("COD charges not setup !")

    # fetch customer credits
    credit_summaries = None

    # fetch customer's cart
    cart_items = None
    if not cart_id:
        cart_id =request.GET.get('cart_id',None)

    if cart_id:
        cart_items = get_cart_items_by_cartid(cart_id)
    else:
        cart_items = get_cart_items(request)

    # ashwin updates
    # ashwin updates end
    cod_applicable = check_cod_applicablity(cart_items)
    # print("cod_applicable", cod_applicable)

    # print(available_reward_points,"---------------")
    coupon=None
    if coupon_code:
        try:
            coupon = Coupon.objects.get(coupon_code= coupon_code)
        except Coupon.DoesNotExist:
            #print "coupon_code does not exist-%s" % coupon_code
            pass

    customer_cat=None

    # print coupon
    # build carts ********************
    cart_total = 0
    for vp in cart_items:
        cart_total += vp.vendor_product.get_price()

    shipping_option = None
    shp_charges = None
    # shipping_charges = get_free_shp_charges(vendor,total,shp_charges)
    # shipping_option = get_free_shp_opt(shipping_charges)
    # free_shipping = FreeShippingOrderValue.objects.first()
    # if free_shipping and (cart_total >= free_shipping.free_shipping_ordervalue):
    #     shipping_option = 'free'
    # else:
    #     shipping_option = 'no'
    carts = CartsForCheckout(shipping_option,cart_items, cash_on_delivery_percent, credit_summaries,vendorwise_wallet_balance_dict, entry_tax_dict, delivery_option= delivery_option, shipping_state=shipping_state, payment_method=payment_method, avail_credit=avail_credit, coupon = coupon, tax_class_dict=tax_class_dict, customer_cat=customer_cat, available_reward_points=available_reward_points, redeem_reward_points=redeem_reward_points, cod_applicable=cod_applicable, delivery_args=delivery_args)

    return carts

#not used
# def build_system_cart(request,vendor, cart_item_summary_dict, vendor_dict):
#     # vendor_qs = Vendor.objects.filter(status='approved')
#     # vendor_dict = dict( [ (v.id, v) for v in vendor_qs])

#     # for product_id, item_tuple in cart_item_summary_dict.items():

#     #     qty , product, vendor =item_tuple
#     #     system_add_to_cart(request, product_id,qty, vendor.id, product, vendor)

#     errors = system_add_to_cart( request, vendor,  cart_item_summary_dict)

#     vendor_carts=[]
#     if len(errors) == 0 :
#         cart_items = get_system_cart_items(request, vendor.id )
#         vendor_carts= group_cart_by_vendor(cart_items, vendor_dict)

#     return (vendor_carts, errors )

def check_cod_applicablity(cart_items):
    for cart_item in cart_items:
        if not cart_item.is_item_cod_applicable():
            return False
    return True

def get_customer_available_reward_point(user):
    earned_reward_points = 0
    redeemed_reward_points = 0
    available_reward_points = 0
    criteria = Q(reward_points__gt=0) | Q(order__redeem_reward_points=True)
    reward_points_qs = OrderItem.objects.filter(criteria, order__user=user).select_related('order')

    id_order_dict = {}
    order_reward_dict = collections.defaultdict(list)
    if reward_points_qs:
        for reward_point in reward_points_qs:
            id_order_dict[reward_point.order.id]= reward_point.order
            order_reward_dict[reward_point.order.id].append(reward_point)

    reward_list = []
    for order_id, item_rewards in order_reward_dict.items():
        for item_reward in item_rewards:
            earned_reward_points += item_reward.reward_points
        order = id_order_dict[order_id]

        redeemed_reward_points += order.redeemed_reward_points

    available_reward_points = earned_reward_points - redeemed_reward_points

    return available_reward_points


import attr
from checkout.models import DelChoiceSvcCodeMap, SvcCodeDelSlotMap, ServiceCode, VendorSvcCodeChrg,VendorDelApi

@attr.s
class DeliveryData(object):
    svc_code_id = attr.ib()
    del_slot_id = attr.ib()
    del_choice_id = attr.ib()
    # vnd_del_api_id = attr.ib() #0 if no del api or self delivery

    sum_ship_charge = attr.ib(default=decimal.Decimal(0.0))
    api_svc_chrgs = attr.ib(default=decimal.Decimal(0.0))
    api_svc_max_wt_in_grams = attr.ib(default=decimal.Decimal(0.0))
    api_svc_add_chrgs_per_kg = attr.ib(default=decimal.Decimal(0.0))
    api_svc_override_max_wt = attr.ib(default=decimal.Decimal(0.0))
    api_svc_chrg_type = attr.ib(default="weight")
    api_svc_del_api_enum = attr.ib(default="self")
    api_svc_is_weekday = attr.ib(default=False)
    api_svc_is_sat = attr.ib(default=False)
    api_svc_is_sunday = attr.ib(default=False)
    api_svc_is_priority_svc = attr.ib(default=False)
    vnd_svc_chrgs = attr.ib(default=decimal.Decimal(0.0))
    vnd_svc_add_chrgs_per_kg = attr.ib(default=decimal.Decimal(0.0))


def get_delivery_data(delivery_args, vendor_id, del_api_enum, total_weight_in_grams):
    # print(delivery_args, vendor_id)
    svc_code_id = delivery_args.get('svc_code_id')
    del_choice_id = delivery_args.get('del_choice_id')
    del_slot_id = delivery_args.get('del_slot_id')

    if svc_code_id and svc_code_id not in ["-1", "-2"]:
        pass
    else:
        return None


    svc_code_instance = None
    vendorsvccodechrg_instance = None
    add_ship_charge = decimal.Decimal(0.0) 
    vendor_ship_charge = decimal.Decimal(0.0)
    api_ship_charge = decimal.Decimal(0.0)
    max_wt_in_grams = decimal.Decimal(0.0)
    vendor_add_chrg_per_kg = decimal.Decimal(0.0)
    api_add_chrg_per_kg = decimal.Decimal(0.0)
    # del_api_enum = vendor_del_api.del_api_enum
    try:
        vendorsvccodechrg_instance = VendorSvcCodeChrg.objects.select_related('svc_code').get(svc_code_id=svc_code_id, vendor_id=vendor_id)
    except VendorSvcCodeChrg.DoesNotExist:
        # print("vendor service code is not defined")
        try:
            svc_code_instance = ServiceCode.objects.get(id=svc_code_id)
        except ServiceCode.DoesNotExist:
            # raise e
            print("service code is not defined")
            raise Exception("service code is not defined")
            
        # raise e
    if vendorsvccodechrg_instance:
        svc_code_instance = vendorsvccodechrg_instance.svc_code
        vendor_ship_charge = vendorsvccodechrg_instance.chrgs
        vendor_add_chrg_per_kg = vendorsvccodechrg_instance.add_chrgs_per_kg

    if svc_code_instance:
        del_api_enum = svc_code_instance.del_api_enum
        max_wt_in_grams = svc_code_instance.max_wt_in_grams
        api_ship_charge = svc_code_instance.chrgs
        api_add_chrg_per_kg = svc_code_instance.add_chrgs_per_kg

    # we may change the below logic ???
    sum_basic_ship_charge = vendor_ship_charge + api_ship_charge
    sum_add_chrgs_per_kg = vendor_add_chrg_per_kg + api_add_chrg_per_kg


    if total_weight_in_grams > max_wt_in_grams:
        # print("weight exceeds max weight")
        excess_weight_in_grams = total_weight_in_grams - max_wt_in_grams
        excess_weight_in_kg = excess_weight_in_grams/decimal.Decimal(1000.0)
        add_ship_charge = excess_weight_in_kg * sum_add_chrgs_per_kg
        
   

    sum_ship_charge = sum_basic_ship_charge + add_ship_charge
    # print(sum_basic_ship_charge, add_ship_charge, total_weight_in_grams, max_wt_in_grams)
    deliverydata = DeliveryData(
        svc_code_id = svc_code_id,
        del_choice_id = del_choice_id,
        del_slot_id = del_slot_id,
        # vnd_del_api_id = vnd_del_api_instance.id,
        sum_ship_charge = sum_ship_charge,
        api_svc_chrgs = api_ship_charge,
        api_svc_max_wt_in_grams = max_wt_in_grams,
        api_svc_add_chrgs_per_kg = api_add_chrg_per_kg,
        api_svc_override_max_wt = svc_code_instance.override_max_wt,
        api_svc_chrg_type = svc_code_instance.chrg_type, 
        api_svc_del_api_enum = svc_code_instance.del_api_enum, 
        api_svc_is_weekday = svc_code_instance.is_weekday, 
        api_svc_is_sat = svc_code_instance.is_sat, 
        api_svc_is_sunday = svc_code_instance.is_sunday, 
        api_svc_is_priority_svc = svc_code_instance.is_priority_svc, 
        vnd_svc_chrgs = vendor_ship_charge,
        vnd_svc_add_chrgs_per_kg = vendor_add_chrg_per_kg,
        )
    return deliverydata


def get_dunzo_charges(vendor_id, shipaddr_data):
   
    dunzo_credentials = get_dunzo_credentials()
    client_id = dunzo_credentials.get('client-id')
    client_secret = dunzo_credentials.get('client-secret')
    staging_link = dunzo_credentials.get('staging-link')
    # print(dunzo_credentials,"dunzo_credentials")
    vendor_instance = Vendor.objects.get(id = vendor_id)
    if vendor_instance.lat and vendor_instance.lng:
        vendor_addr_lat = vendor_instance.lat
        vendor_addr_lng = vendor_instance.lng
    else:
        shipaddr = ShipAddr(
            shipping_address_1 = vendor_instance.addressline1,
            shipping_city_name = vendor_instance.city_name,
            shipping_state = vendor_instance.state,
            shipping_zip = vendor_instance.zipcode,
            shipping_address_id = vendor_instance.id,
            )


        vendor_addr_lat, vendor_addr_lng = get_address_lat_lng(shipaddr)
   
    headers = {"Content-Type": "application/json", "client-id":client_id, "Accept-Language":'en_US',"client-secret":client_secret}
    # print(staging_link)
    token_api_url = "{0}/api/v1/token".format(staging_link)
    token_response = requests.get(token_api_url, headers=headers, verify=False)

    print('token response',token_response.json())
    token = token_response.json().get('token')

    headers = {"Content-Type": "application/json", "client-id":client_id, 'Authorization':token}

    quote_api_url = "{0}/api/v1/quote?pickup_lat={1}&pickup_lng={2}&drop_lat=1{3}&drop_lng={4}&category_id=pickup_drop&delivery_type=SCHEDULED&schedule_time=1609849533".format(staging_link, vendor_addr_lat, vendor_addr_lng, shipaddr_data.shipping_address_lat, shipaddr_data.shipping_address_lng)
    quote_response = requests.get(quote_api_url, headers=headers, verify=False)
    quote_response_json = quote_response.json()
    print('quote response',quote_response_json)
    estimated_price = 0
    error_line = None
    if quote_response.status_code == 200:
        estimated_price = quote_response_json.get('estimated_price')
    # if quote_response.status_code == 200:
    else:
        estimated_price = 0
        error_line = quote_response_json.get('message')


     
    
    return estimated_price, error_line

def get_dunzo_credentials():
    delapiparam_qs = DelApiParam.objects.filter(del_api__del_api_enum="dunzo").select_related('key')
    dunzo_creds_dict = {}
    for del_api_param in delapiparam_qs:
        dunzo_creds_dict[del_api_param.key.name]= del_api_param.val
    return dunzo_creds_dict




