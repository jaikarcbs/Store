# from checkout.models import FinancialYear
from coupon.models import  Coupon, CouponUser
import attr
import decimal
from myutils.decimal_utils import round_decimal
#

from datetime import *
# from jsonview.decorators import json_view
# from django.core.context_processors import csrf

from django.db import transaction
import datetime
from checkout.models import Order, OrderItem, \
    OrderItemTax
from catalog.models import VendorProduct, StateProvince, IntraStateTax

from django.utils import timezone

import collections
from checkout.models import OrderEdit, OrderEditDetail
from catalog.models import Vendor
# import the logging library
import logging

# Get an instance of a logger
logger = logging.getLogger(__name__)

# Create your views here.

from catalog.models import ShippingChargesSlab, VendorShippingChargesGroup
from checkout.models import Cash_On_Delivery_Charges

@attr.s
class OrderEditTx(object):
    grand_total = attr.ib(default=decimal.Decimal(0.00))
    original_order_value = attr.ib(default=decimal.Decimal(0.00))
    new_order_value = attr.ib(default=decimal.Decimal(0.00))
    diff_amount = attr.ib(default=decimal.Decimal(0.00))

@attr.s
class OrderObj(object):
    order_id = attr.ib(default=None)
    contact_data = attr.ib(default=None)
    shipping_address_data = attr.ib(default=None)
    billing_address_data = attr.ib(default=None)
    payment_method_data = attr.ib(default=None)
    coupon_data = attr.ib(default=None)
    delivery_option_data = attr.ib(default=None)#include cash on delivery here
    shipping_charge_data = attr.ib(default=None)
    vendor_detail_data = attr.ib(default=None)
    entry_tax_data = attr.ib(default=None)
    avail_credit_data = attr.ib(default=None)
    customer_data = attr.ib(default=None)
    comments = attr.ib(default=None)
    order_total = attr.ib(default=decimal.Decimal(0.0))
    order_items_data = attr.ib(default=attr.Factory(list))


@attr.s
class ContactInfo(object):
    email = attr.ib()
    phone = attr.ib()

@attr.s
class ShippingAddress(object):
    shipping_name = attr.ib()
    shipping_address_1 = attr.ib()
    shipping_state = attr.ib()
    shipping_country = attr.ib()
    shipping_zip = attr.ib()
    shipping_address_2 = attr.ib(default=None)
    # shipping_city = attr.ib(default=None)
    shipping_city_name = attr.ib(default=None)
    shipping_state_name = attr.ib(default=None)

@attr.s
class BillingAddress(object):
    billing_name = attr.ib()
    billing_address_1 = attr.ib()
    billing_state = attr.ib()
    billing_country = attr.ib()
    billing_zip = attr.ib()
    billing_address_2 = attr.ib(default=None)
    # billing_city = attr.ib(default=None)
    billing_city_name = attr.ib(default=None)
    billing_state_name = attr.ib(default=None)

@attr.s
class PaymentMethod(object):
    payment_method = attr.ib()
    cash_on_delivery_percent = attr.ib(default=decimal.Decimal(0.0))
    cash_on_delivery_charges = attr.ib(default=decimal.Decimal(0.0))

@attr.s
class CouponObj(object):
    coupon_code = attr.ib(default=None)
    coupon = attr.ib(default=None)
    coupon_discount_percent = attr.ib(default=decimal.Decimal(0.0))
    coupon_discount_amount = attr.ib(default=decimal.Decimal(0.0))
    coupon_discount_type = attr.ib(default=None)
    coupon_applicable_total = attr.ib(default=decimal.Decimal(0.0))

@attr.s
class DeliveryOption(object):
    delivery_option = attr.ib(default=None)
    delivery_option_title = attr.ib(default=None)
    delivery_option_percent = attr.ib(default=decimal.Decimal(0.0))
    delivery_option_charges = attr.ib(default=decimal.Decimal(0.0))


@attr.s
class ShippingCharges(object):
    shipping_charge_type = attr.ib(default=None)
    shipping_charges_slab_from_gms = attr.ib(default=decimal.Decimal(0.0))
    shipping_charges_slab_to_gms = attr.ib(default=decimal.Decimal(0.0))
    shipping_charges_slab_from_price = attr.ib(default=decimal.Decimal(0.0))
    shipping_charges_slab_to_price = attr.ib(default=decimal.Decimal(0.0))
    shipping_charges = attr.ib(default=decimal.Decimal(0.0))

@attr.s
class VendorInfo(object):
    vendor = attr.ib(default=None)
    vendor_title = attr.ib(default=None)
    vendor_exact_business_name = attr.ib(default=None)
    vendor_state_id = attr.ib(default=None)
    vendor_addressline1 = attr.ib(default=None)
    vendor_addressline2 = attr.ib(default=None)
    vendor_state = attr.ib(default=None)
    vendor_city = attr.ib(default=None)
    vendor_zipcode = attr.ib(default=None)
    vendor_tin = attr.ib(default=None)
    vendor_tan = attr.ib(default=None)
    vendor_cst = attr.ib(default=None)
    vendor_gst_registration_no = attr.ib(default=None)


@attr.s
class OrderItemObj(object):
    vendor_product_name = attr.ib()
    vendor_product_id = attr.ib()
    title = attr.ib()
    vendor_product = attr.ib()
    quantity = attr.ib()
    # price_excl_tax = attr.ib()
    price = attr.ib()
    weight_in_grams = attr.ib()
    total_weight_in_grams = attr.ib()
    item_total = attr.ib()
    hsn_code = attr.ib(default=None)
    hsn_code_title = attr.ib(default=None)
    vendor_sku = attr.ib(default=None)
    universal_product_sku = attr.ib(default=None)
    discount_percent = attr.ib(default=decimal.Decimal(0.0))
    discounted_price = attr.ib(default=decimal.Decimal(0.0))
    tax_amount_sum = attr.ib(default=decimal.Decimal(0.0))
    tax_class_data = attr.ib(default=attr.Factory(list))
    delete_item = attr.ib(default=False)

@attr.s
class TaxClass(object):
    tax_class = attr.ib(default=None)
    tax_class_title = attr.ib(default=None)
    tax_class_percent = attr.ib(default=decimal.Decimal(0.0))
    tax_amount = attr.ib(default=decimal.Decimal(0.0))

def make_contact_info(initial_order):
    contact_data = ContactInfo(
        email = initial_order.get('email'),
        phone = initial_order.get('phone'),
        )
    return contact_data

def make_ship_addr(initial_order):
    shipping_address = ShippingAddress(
        shipping_name = initial_order.get('shipping_name'),
        shipping_address_1 = initial_order.get('shipping_address_1'),
        shipping_state = initial_order.get('shipping_state'),
        shipping_country = initial_order.get('shipping_country'),
        shipping_zip = initial_order.get('shipping_zip'),
        shipping_address_2 = initial_order.get('shipping_address_2'),
        # shipping_city = initial_order.get('shipping_city'),
        shipping_city_name = initial_order.get('shipping_city_name'),
        shipping_state_name = initial_order.get('shipping_state_name'),
        )
    return shipping_address

def make_bill_addr(initial_order):
    billing_address = BillingAddress(
        billing_name = initial_order.get('billing_name'),
        billing_address_1 = initial_order.get('billing_address_1'),
        billing_state = initial_order.get('billing_state'),
        billing_country = initial_order.get('billing_country'),
        billing_zip = initial_order.get('billing_zip'),
        billing_address_2 = initial_order.get('billing_address_2'),
        # billing_city = initial_order.get('billing_city'),
        billing_city_name = initial_order.get('billing_city_name'),
        billing_state_name = initial_order.get('billing_state_name'),
        )
    return billing_address

def make_vendor_detail(vendor_id):
    vendor = Vendor.objects.get(id=vendor_id)
    vendor_detail = VendorInfo(
        vendor = vendor ,
        vendor_title = vendor.title ,
        vendor_state_id = vendor.state.iso_code ,
        vendor_addressline1 = vendor.addressline1 ,
        vendor_addressline2 = vendor.addressline2 ,
        vendor_state = vendor.state ,
        vendor_city = vendor.city ,
        vendor_zipcode = vendor.zipcode ,
        vendor_tin = vendor.tin ,
        vendor_tan = vendor.tan ,
        vendor_cst = vendor.cst ,
        vendor_gst_registration_no = vendor.gst_registration_no ,
        )
    return vendor_detail

def make_delivery_option_obj(base_order, total_items_price):
    delivery_option = None
    delivery_option_title = None
    delivery_option_percent = decimal.Decimal(0.0)
    delivery_option_charges = decimal.Decimal(0.0)

    delivery_option = base_order.delivery_option
    if delivery_option:
        delivery_option_title = delivery_option.title
        delivery_option_percent = delivery_option.percent

        delivery_option_charges = total_items_price * delivery_option.percent/100
    delivery_option_obj = DeliveryOption(
        delivery_option = delivery_option,
        delivery_option_title = delivery_option_title,
        delivery_option_percent = delivery_option_percent,
        delivery_option_charges = delivery_option_charges,
    )
    return delivery_option_obj


def make_order_edit_obj(base_order,order_detail, order_summary, initial_order):
    """
        contact=make_contact_info()
        shp_addr = make_shp_addr()
        blg_addr = make_blg_addr()
        items=make_order_items()
        order = make_order_obj()
    """

    order_data_list = []
    vendor_ids = order_detail.keys()

    grand_total = decimal.Decimal(0.00)
    shipping_charge_slab_qs = ShippingChargesSlab.objects.filter(vendor_shipping_charges_group__vendor__id__in=vendor_ids, vendor_shipping_charges_group__is_active=True).select_related('vendor_shipping_charges_group__vendor')
    ship_charge_dict = collections.defaultdict(list)
    for ship_charge in shipping_charge_slab_qs:
        ship_charge_dict[ship_charge.vendor_shipping_charges_group.vendor.id].append(ship_charge)
    # same for all orders**********************
    contact = make_contact_info(initial_order)

    shipping_address = make_ship_addr(initial_order)

    billing_address = make_bill_addr(initial_order)

    # differs for different orders
    for vendor_id, order_items in order_detail.items():
        order_summ_data = order_summary.get(vendor_id)

        total_items_price = decimal.Decimal(0.0)
        total_order_weight = decimal.Decimal(0.0)
        order_total = decimal.Decimal(0.0)
        coupon_applicable_amount = decimal.Decimal(0.0)
        order_items_data_list = []
        for order_item in order_items:
            order_item_obj = make_order_item_obj(order_item)


            order_items_data_list.append(order_item_obj)

            if not order_item_obj.delete_item:
                total_items_price += order_item_obj.item_total
                total_order_weight += order_item_obj.total_weight_in_grams
                order_total += order_item_obj.item_total
            coupon_applicable_amount += order_item_obj.item_total

        vendor_detail = make_vendor_detail(vendor_id)

        shipping_charges = make_shipping_charges(vendor_id, total_items_price, total_order_weight, ship_charge_dict)
        order_total += shipping_charges.shipping_charges

        delivery_option_obj = make_delivery_option_obj(base_order, total_items_price)
        order_total += delivery_option_obj.delivery_option_charges

        coupon_obj = make_coupon_obj(vendor_id, order_summ_data, coupon_applicable_amount)
        order_total -= coupon_obj.coupon_discount_amount

        payment_method_obj = make_payment_method_obj(order_summ_data,total_items_price)
        order_total += payment_method_obj.cash_on_delivery_charges

        comments = None
        if order_summ_data:
            comments = order_summ_data.get('comments')
        if not comments:
            comments = None

        order_data_obj  = OrderObj(
            # order_id =
            contact_data = contact,
            shipping_address_data = shipping_address,
            billing_address_data = billing_address,
            payment_method_data = payment_method_obj,
            coupon_data = coupon_obj,
            delivery_option_data = delivery_option_obj,#include cash on delivery here
            shipping_charge_data = shipping_charges,
            vendor_detail_data = vendor_detail,
            order_total = round_decimal(order_total),
            order_items_data = order_items_data_list,
            comments = comments,
            )
        order_data_list.append(order_data_obj)
        grand_total += order_total
    diff_amount = abs(base_order.order_total - grand_total)
    overall_data = OrderEditTx(
        grand_total = round_decimal(grand_total),
        original_order_value = round_decimal(base_order.order_total),
        new_order_value = round_decimal(grand_total),
        diff_amount = round_decimal(diff_amount),
        )

    return order_data_list, overall_data

def make_payment_method_obj(order_summ_data, total_items_price):
    cash_on_delivery = None
    payment_method = None
    cash_on_delivery_percent = decimal.Decimal(0.0)
    cash_on_delivery_charges = decimal.Decimal(0.0)
    if order_summ_data:
        payment_method = order_summ_data.get('payment_method')


    if not payment_method:
        payment_method = Order.CASH_ON_DELIVERY

    if payment_method == Order.CASH_ON_DELIVERY:
        cash_on_delivery = Cash_On_Delivery_Charges.objects.first()
        cash_on_delivery_percent = cash_on_delivery.charge_percent

        # cash_on_delivery_charges = total_items_price*cash_on_delivery.charge_percent/100
        # print(total_items_price, cash_on_delivery_percent)
        cash_on_delivery_charges = total_items_price*cash_on_delivery_percent/100
        if cash_on_delivery_charges < decimal.Decimal(50):
            cash_on_delivery_charges = decimal.Decimal(50)
        # print(cash_on_delivery_charges)

    payment_method_obj = PaymentMethod(
        payment_method = payment_method,
        cash_on_delivery_percent = cash_on_delivery_percent,
        cash_on_delivery_charges = round_decimal(cash_on_delivery_charges),
        )
    return payment_method_obj


def make_coupon_obj(vendor_id, order_summ_data, coupon_applicable_amount):
    coupon_code = None
    coupon = None
    coupon_discount_percent = decimal.Decimal(0.00)
    coupon_discount_amount = decimal.Decimal(0.00)
    coupon_discount_type = None
    coupon_applicable_total = decimal.Decimal(0.00)

    if order_summ_data:
        coupon_code = order_summ_data.get('coupon_code')

    if coupon_code:
        try:
            coupon = Coupon.objects.get(coupon_code= coupon_code)
            coupon_vendor_ids = [v.id for v in coupon.applicable_vendors.all()]
            if vendor_id in coupon_vendor_ids:
                coupon_discount_type = coupon.discount_type
                if coupon_discount_type == 'percentage':
                    coupon_discount_amount = coupon_applicable_amount * coupon.discount_percent / decimal.Decimal(100.0)
                else:
                    coupon_discount_amount = coupon.discount_amount
                coupon_code = coupon.coupon_code
                coupon = coupon
                coupon_discount_percent = coupon.discount_percent
                coupon_discount_amount = coupon_discount_amount
                coupon_applicable_total = coupon_applicable_amount
            else:
                coupon = None
        except Coupon.DoesNotExist:
            pass
    else:
        coupon_code = None
         # update coupon details ****
    coupon_data = CouponObj(
        coupon_code = coupon_code,
        coupon = coupon,
        coupon_discount_percent = coupon_discount_percent,
        # coupon_discount_amount = coupon_discount_amount,
        coupon_discount_amount = round_decimal(coupon_discount_amount),
        coupon_discount_type = coupon_discount_type,
        coupon_applicable_total = coupon_applicable_total,
        )

    return coupon_data

def make_order_item_obj(order_item):
    vendor_product = VendorProduct.objects.select_related('vendor').select_related('product').get(id=order_item.get('vendor_product_id'))
    price = vendor_product.get_price()
    quantity = order_item.get('quantity')
    weight_in_grams = vendor_product.get_product_weight_in_grams()

    tax_class_list = []
    tax_amount_sum = decimal.Decimal(0.0)
    if not order_item.get('delete_item'):
        total_weight_in_grams = vendor_product.get_total_weight_in_grams(quantity)
        item_total = vendor_product.get_price()*quantity
        for tx in vendor_product.product.intra_state_taxes.all():
            tax_amount = round_decimal(item_total *  tx.get_tax_percent() / 100)
            tax_amount_sum += tax_amount
            tax_class_data_obj = TaxClass(
                tax_class = tx,
                tax_class_title = tx.get_tax_class_title(),
                tax_class_percent = tx.get_tax_percent(),
                tax_amount = tax_amount,
            )
            tax_class_list.append(tax_class_data_obj)

    else:
        quantity = decimal.Decimal(0)
        total_weight_in_grams = vendor_product.get_total_weight_in_grams(quantity)
        item_total = vendor_product.get_price()*quantity
    hsn_code_title = None
    if vendor_product.product.get_hsn_code():
        hsn_code_title = vendor_product.product.get_hsn_code().title
    intra_state_taxes = IntraStateTax.objects.filter(product_id=vendor_product.product_id) \
                .select_related('tax_class')
    tax_classes = []
    if intra_state_taxes:
        tax_classes = [t.tax_class for t in intra_state_taxes]
    vendor_product.set_tax_classes(tax_classes)
    discounted_price = vendor_product.get_discounted_price_excl_tax()
    order_item_obj = OrderItemObj(
        vendor_product_name = vendor_product.get_title(),
        vendor_product_id = vendor_product.id,
        title = vendor_product.product.title,
        vendor_product = vendor_product,
        quantity = quantity,
        price = price,
        weight_in_grams = weight_in_grams,
        total_weight_in_grams = total_weight_in_grams,
        item_total = item_total,
        tax_amount_sum = tax_amount_sum,
        universal_product_sku = vendor_product.product.get_universal_product_sku(),
        vendor_sku = vendor_product.get_vendor_sku(),
        hsn_code = vendor_product.product.get_hsn_code(),
        hsn_code_title = hsn_code_title,
        discount_percent = vendor_product.get_discount_percent(),
        discounted_price = discounted_price,
        tax_class_data = tax_class_list,
        delete_item = order_item.get('delete_item'),
        )
    return order_item_obj


def make_shipping_charges(vendor_id, total_items_price, total_order_weight, ship_charge_dict):
    shipping_charge_type = None
    shipping_charges_slab_from_gms = decimal.Decimal('0.00')
    shipping_charges_slab_to_gms = decimal.Decimal('0.00')
    shipping_charges_slab_from_price = decimal.Decimal(0.0)
    shipping_charges_slab_to_price = decimal.Decimal(0.0)
    shipping_charges = decimal.Decimal(0.0)
    if total_items_price and total_order_weight:
        ship_charge_slabs = ship_charge_dict.get(vendor_id)
        if ship_charge_slabs:
            ship_charges_apply_type = ship_charge_slabs[0].vendor_shipping_charges_group.charges_apply_type
            if ship_charges_apply_type == VendorShippingChargesGroup.PRICE:
                for slab in ship_charge_slabs:
                    if slab.from_price <= total_items_price <= slab.to_price:
                        shipping_charges_slab_from_price = slab.from_price
                        shipping_charges_slab_to_price = slab.to_price
                        shipping_charge_type = slab.shipping_charge_type
                        shipping_charges = slab.amount
                        break

            if ship_charges_apply_type == VendorShippingChargesGroup.WEIGHT:
                for slab in ship_charge_slabs:
                    if slab.from_grams <= total_order_weight <= slab.to_grams:
                        shipping_charges_slab_from_gms = slab.from_grams
                        shipping_charges_slab_to_gms = slab.to_grams
                        shipping_charge_type = slab.shipping_charge_type
                        shipping_charges = slab.amount
                        break

            if ship_charges_apply_type == VendorShippingChargesGroup.PRICE_WEIGHT:
                for slab in ship_charge_slabs:
                    if slab.from_grams <= total_order_weight <= slab.to_grams \
                                and slab.from_price <= total_items_price <= slab.to_price:
                            shipping_charges_slab_from_gms = slab.from_grams
                            shipping_charges_slab_to_gms = slab.to_grams
                            shipping_charges_slab_from_price = slab.from_price
                            shipping_charges_slab_to_price = slab.to_price
                            shipping_charge_type = slab.shipping_charge_type
                            shipping_charges = slab.amount
                            break
    # order_total += shipping_charges
    shipping_charge_data = ShippingCharges(
        shipping_charge_type = shipping_charge_type  ,
        shipping_charges_slab_from_gms = shipping_charges_slab_from_gms ,
        shipping_charges_slab_to_gms = shipping_charges_slab_to_gms ,
        shipping_charges_slab_from_price = shipping_charges_slab_from_price ,
        shipping_charges_slab_to_price = shipping_charges_slab_to_price ,
        shipping_charges = round_decimal(shipping_charges) ,
        )
    return shipping_charge_data

def persist_data_to_db(request, order_data_list, base_order, overall_data):
    orders_list = {}
    with transaction.atomic():
        cancel_base_order = True
        for order_data_obj in order_data_list:
            if base_order.vendor_id == order_data_obj.vendor_detail_data.vendor.id :
                cancel_base_order = False
                base_order = update_order_record(request, base_order, order_data_obj, base_order)
                # if the order save succeeded
                if base_order.pk:
                    orders_list[base_order]={
                    'coupon_code' : order_data_obj.coupon_data.coupon,
                    'comments' : order_data_obj.comments,
                    }
                    original_order_items_qs = OrderItem.objects.filter(order=base_order)
                    orginal_order_item_dict = {}
                    for original_order_item in original_order_items_qs:
                        orginal_order_item_dict[original_order_item.vendor_product.id] = original_order_item

                    current_order_item_list =[]
                    for ord_item in order_data_obj.order_items_data:
                        current_order_item_list.append(ord_item.vendor_product.id)

                    for old_item_id, old_item_value in orginal_order_item_dict.items():
                        if old_item_id not in current_order_item_list:
                            # removable_item = orginal_order_item_dict[old_item_id]
                            old_item_value.delete()

                    for ord_item in order_data_obj.order_items_data:
                        if ord_item.vendor_product.id in orginal_order_item_dict.keys():
                            oi = orginal_order_item_dict[ord_item.vendor_product.id]
                            if ord_item.delete_item:
                                oi.delete()
                                continue
                        else:
                            oi = OrderItem()

                        oi.title = ord_item.title
                        oi.vendor_product = ord_item.vendor_product
                        oi.quantity = ord_item.quantity
                        oi.price_excl_tax = ord_item.price
                        oi.discount_percent = ord_item.discount_percent
                        oi.discounted_price = ord_item.discounted_price
                        oi.order = base_order
                        oi.price = ord_item.price
                        oi.tax_amount = ord_item.tax_amount_sum
                        oi.item_total = ord_item.item_total
                        oi.weight_in_grams = ord_item.weight_in_grams
                        oi.total_weight_in_grams = ord_item.total_weight_in_grams
                        oi.universal_product_sku = ord_item.universal_product_sku
                        oi.vendor_sku = ord_item.vendor_sku
                        oi.hsn_code = ord_item.hsn_code
                        oi.hsn_code_title = ord_item.hsn_code_title
                        oi.save()
                        OrderItemTax.objects.filter(order_item = oi).delete()
                        for tx in ord_item.tax_class_data:
                            OrderItemTax.objects.create(order_item = oi , tax_class = tx.tax_class, tax_class_title = tx.tax_class_title , tax_class_percent = tx.tax_class_percent , tax_amount = tx.tax_amount)
            else:
                new_order = Order()
                new_order = update_order_record(request, new_order, order_data_obj, base_order)
                # if the order save succeeded
                if new_order.pk:
                    orders_list[new_order]={
                    'coupon_code' : order_data_obj.coupon_data.coupon,
                    'comments' : order_data_obj.comments,
                    }
                    for ord_item in order_data_obj.order_items_data:
                        if not ord_item.delete_item:
                            oi = OrderItem()
                            oi.title = ord_item.title
                            oi.vendor_product = ord_item.vendor_product
                            oi.quantity = ord_item.quantity
                            oi.price_excl_tax = ord_item.price
                            oi.discount_percent = ord_item.discount_percent
                            oi.discounted_price = ord_item.discounted_price
                            oi.order = new_order
                            oi.price = ord_item.price
                            oi.tax_amount = ord_item.tax_amount_sum
                            oi.item_total = ord_item.item_total
                            oi.weight_in_grams = ord_item.weight_in_grams
                            oi.total_weight_in_grams = ord_item.total_weight_in_grams
                            oi.universal_product_sku = ord_item.universal_product_sku
                            oi.vendor_sku = ord_item.vendor_sku
                            oi.hsn_code = ord_item.hsn_code
                            oi.hsn_code_title = ord_item.hsn_code_title
                            oi.save()
                            OrderItemTax.objects.filter(order_item = oi).delete()
                            for tx in ord_item.tax_class_data:
                                OrderItemTax.objects.create(order_item = oi , tax_class = tx.tax_class, tax_class_title = tx.tax_class_title , tax_class_percent = tx.tax_class_percent , tax_amount = tx.tax_amount)
        order_edit_insta  = OrderEdit.objects.create(order=base_order,
                                    original_order_value = overall_data.original_order_value,
                                    new_order_value = overall_data.new_order_value ,
                                    diff_amount = overall_data.diff_amount ,
                                    )

        for order_inst, sum_dict in orders_list.items():

            OrderEditDetail.objects.create(
                comments = sum_dict.get('comments'),
                coupon_code = sum_dict.get('coupon_code'),
                order_edit=order_edit_insta,
                order=order_inst,
                order_value =order_inst.order_total
            )
        if cancel_base_order:
            print("cancelling the original order")
            base_order.status = Order.CANCELLED
            base_order.save()
    return order_edit_insta.id


def update_order_record(request, given_order, order_data_obj, base_order):
    given_order.email = order_data_obj.contact_data.email
    given_order.phone = order_data_obj.contact_data.phone
    given_order.shipping_name =  order_data_obj.shipping_address_data.shipping_name
    given_order.shipping_address_1 =  order_data_obj.shipping_address_data.shipping_address_1
    given_order.shipping_state =   order_data_obj.shipping_address_data.shipping_state
    given_order.shipping_country =  order_data_obj.shipping_address_data.shipping_country
    given_order.shipping_zip =  order_data_obj.shipping_address_data.shipping_zip
    given_order.shipping_address_2 =   order_data_obj.shipping_address_data.shipping_address_2
    # given_order.shipping_city =   order_data_obj.shipping_address_data.shipping_city
    given_order.shipping_city_name =  order_data_obj.shipping_address_data.shipping_city_name
    given_order.shipping_state_name =   order_data_obj.shipping_address_data.shipping_state_name
    given_order.billing_name = order_data_obj.billing_address_data.billing_name
    given_order.billing_address_1 = order_data_obj.billing_address_data.billing_address_1
    given_order.billing_state = order_data_obj.billing_address_data.billing_state
    given_order.billing_country = order_data_obj.billing_address_data.billing_country
    given_order.billing_zip = order_data_obj.billing_address_data.billing_zip
    given_order.billing_address_2 = order_data_obj.billing_address_data.billing_address_2
    # given_order.billing_city = order_data_obj.billing_address_data.billing_city
    given_order.billing_city_name = order_data_obj.billing_address_data.billing_city_name
    given_order.billing_state_name = order_data_obj.billing_address_data.billing_state_name
    # order.order_date
    # update shipping charges
    given_order.shipping_charges = order_data_obj.shipping_charge_data.shipping_charges
    given_order.shipping_charges_slab_to_gms = order_data_obj.shipping_charge_data.shipping_charges_slab_to_gms
    given_order.shipping_charges_slab_from_gms = order_data_obj.shipping_charge_data.shipping_charges_slab_from_gms
    given_order.shipping_charges_slab_from_price = order_data_obj.shipping_charge_data.shipping_charges_slab_from_price
    given_order.shipping_charges_slab_to_price = order_data_obj.shipping_charge_data.shipping_charges_slab_to_price
    given_order.shipping_charge_type = order_data_obj.shipping_charge_data.shipping_charge_type
    # given_order.avail_credit = cart.can_avail_credit and cart.avail_credit
    # # update custommer availed credit amount
    # given_order.availed_credit_amount = cart.availed_credit_amount
    # balance amt if any paid by one for the payment methods
    given_order.balance_payable_by_payment_method = order_data_obj.order_total
    # final total
    given_order.order_total = order_data_obj.order_total
    # update cash on delivery details , if payment method  chosen is cash_on_delivery
    # payment_method = form_dict['payment_method']
    # if cart.payment_method == Order.CASH_ON_DELIVERY and cart.balance_payable_by_payment_method > 0:
    given_order.payment_method = order_data_obj.payment_method_data.payment_method
    given_order.cash_on_delivery_percent = order_data_obj.payment_method_data.cash_on_delivery_percent
    given_order.cash_on_delivery_charges = order_data_obj.payment_method_data.cash_on_delivery_charges
    # attach order to vendor
    # update vendor info*******************
    given_order.vendor_id = order_data_obj.vendor_detail_data.vendor.id
    given_order.vendor_title = order_data_obj.vendor_detail_data.vendor_title
    given_order.vendor_exact_business_name = order_data_obj.vendor_detail_data.vendor_exact_business_name
    given_order.vendor_state_id = order_data_obj.vendor_detail_data.vendor_state_id
    given_order.vendor_addressline1 = order_data_obj.vendor_detail_data.vendor_addressline1
    given_order.vendor_addressline2 = order_data_obj.vendor_detail_data.vendor_addressline2
    given_order.vendor_city = order_data_obj.vendor_detail_data.vendor_city
    given_order.vendor_zipcode = order_data_obj.vendor_detail_data.vendor_zipcode
    given_order.vendor_tin = order_data_obj.vendor_detail_data.vendor_tin
    given_order.vendor_tan = order_data_obj.vendor_detail_data.vendor_tan
    given_order.vendor_cst = order_data_obj.vendor_detail_data.vendor_cst
    given_order.vendor_gst_registration_no = order_data_obj.vendor_detail_data.vendor_gst_registration_no
    # *****************************************
    # update delivery option
    if order_data_obj.delivery_option_data.delivery_option:
        given_order.delivery_option = order_data_obj.delivery_option_data.delivery_option
        given_order.delivery_option_percent = order_data_obj.delivery_option_data.delivery_option.percent
        given_order.delivery_option_title = order_data_obj.delivery_option_data.delivery_option.title
        given_order.delivery_option_charges = order_data_obj.delivery_option_data.delivery_option_charges
    # given_order.shipping_state_name = order_data_obj.shipping_address_data.shipping_state_name
    # given_order.billing_state_name = order_data_obj.billing_address_data.billing_state_name
    if order_data_obj.entry_tax_data and order_data_obj.entry_tax_data.entry_tax:
        given_order.entry_tax = order_data_obj.entry_tax_data.entry_tax
        given_order.entry_tax_amount = order_data_obj.entry_tax_data.entry_tax_amount
        given_order.entry_tax_title = order_data_obj.entry_tax_data.entry_tax_title
        given_order.entry_tax_percent = order_data_obj.entry_tax_data.entry_tax_percent
    # update coupon details ****
    if order_data_obj.coupon_data.coupon_code:
        given_order.coupon_code = order_data_obj.coupon_data.coupon_code
        given_order.coupon = order_data_obj.coupon_data.coupon
        given_order.coupon_discount_percent = order_data_obj.coupon_data.coupon_discount_percent
        given_order.coupon_discount_amount = order_data_obj.coupon_data.coupon_discount_amount
        given_order.coupon_discount_type = order_data_obj.coupon_data.coupon_discount_type
        given_order.coupon_applicable_total = order_data_obj.coupon_data.coupon_applicable_total
    given_order.transaction_id = base_order.transaction_id
    given_order.ip_address = request.META.get('REMOTE_ADDR')
    given_order.user = base_order.user
    given_order.status = Order.SUBMITTED
    given_order.order_edit_comments = order_data_obj.comments
    '''remove this while pushing > @@@@@@@@@@'''
    # given_order.delivery_date = datetime.datetime.now()
    # order.avail_credit = form_dict['avail_credit']
    #changesssssss goes here------------------
    # if cart.can_avail_credit:
    #     # reduce from credit summary
    #     affected_rows = CreditReconciliationSummary.objects.filter(
    #                                                                customer=request.user, status=CreditReconciliationSummary.APPROVED,
    #                                                                amount__gte=round_decimal(order.availed_credit_amount)).update(
    #         amount=F('amount') - round_decimal(order.availed_credit_amount))
    #     if affected_rows == decimal.Decimal(0.0):
    #         # todo: pass enough context here
    #         raise NotEnoughCreditError()
    given_order.save()
    '''handle this neatly'''
    if order_data_obj.coupon_data.coupon:
        CouponUser.objects.create(coupon=order_data_obj.coupon_data.coupon,
                                  user=given_order.user, redeemed_on=timezone.now(), order_id=given_order.id)
    return given_order
