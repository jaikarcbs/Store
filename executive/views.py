# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from executive.models import (CommissionAgainstOrder, CommissionSlab,
                              CommissionSlabApplicableItem, Executive,
                              ExecutiveCollectedOffer, ExecutiveCustomer)

# Create your views here.


def register_confirm(request, activation_key):
    if request.user.is_authenticated:
        url = reverse('your_account')
        HttpResponseRedirect(url)

    user_profile = get_object_or_404(Executive, activation_key=activation_key)

    # if user_profile.key_expires < timezone.now():
    #     return render(request, 'registration/confirm_expired.html')

    user = user_profile.user
    if not user.is_active:
        user.is_active = True
        user.save()

    return render(request, 'registration/confirm.html')


def calculate_commission(value, slab):
    commission = 0

    if slab.commission_type == CommissionSlab.PERCENTAGE:
        commission = (value * slab.percent) / 100

    elif slab.commission_type == CommissionSlab.AMOUNT:
        commission = slab.amount

    elif slab.commission_type == CommissionSlab.PERCENTAGE_WITH_LIMIT_AMOUNT:
        per_amount = (value * slab.percent) / 100

        if per_amount > slab.max_amount_limit:
            commission = slab.max_amount_limit
        else:
            commission = per_amount

    return commission


def get_product_commission(vendor_product, vp_price, slabs):
    slab = None
    slabs_item = None
    commission = 0

    slabs_items = CommissionSlabApplicableItem.objects.select_related().filter(
        commission_slab__in=slabs.order_by('percent', 'amount'), vendor_product=vendor_product
    ).order_by('total_value')

    if slabs_items:
        slabs_item = slabs_items.first()
        slab = slabs_item.commission_slab

        commission = calculate_commission(vp_price, slab)

    return slab, slabs_item, commission


def get_brand_commission(brand, vp_price, slabs):
    slab = None
    slabs_item = None
    commission = 0

    slabs_items = CommissionSlabApplicableItem.objects.select_related().filter(
        commission_slab=slabs.order_by('percent', 'amount'), brand__title__exact=brand
    ).order_by('total_value')

    if slabs_items:
        slabs_item = slabs_items.first()
        slab = slabs_item.commission_slab

        commission = calculate_commission(vp_price, slab)

    return slab, slabs_item, commission


def get_category_commission(categories, vp_price, slabs):
    slab = None
    slabs_item = None
    commission = 0

    slabs_items = CommissionSlabApplicableItem.objects.select_related().filter(
        commission_slab=slabs.order_by('percent', 'amount'), category__in=categories
    ).order_by('total_value')

    if slabs_items:
        slabs_item = slabs_items.first()
        slab = slabs_item.commission_slab

        commission = calculate_commission(vp_price, slab)

    return slab, slabs_item, commission


def get_order_total_value_commission(order, slabs):
    slab = None
    slabs_item = None
    commission = 0

    discounted_excl_tax_order_value = 0
    for item in order.order_items.all():
        discounted_excl_tax_order_value += item.get_item_total_excl_tax()

    slabs_items = CommissionSlabApplicableItem.objects.select_related().filter(
        commission_slab__in=slabs, total_value__lte=discounted_excl_tax_order_value
    ).order_by('total_value')

    if slabs_items:
        slabs_item = slabs_items.first()
        slab = slabs_item.commission_slab

        commission = calculate_commission(discounted_excl_tax_order_value, slab)

    return slab, slabs_item, commission


def save_commission_against_order(executive, order, order_item, slab, slab_item, commission):
    obj, created = CommissionAgainstOrder.objects.get_or_create(
        status=CommissionAgainstOrder.PENDING, executive=executive, order=order, order_item=order_item,
        commission_slab=slab, slab_item=slab_item, defaults={'commission_amount': commission})
    # commission_order = CommissionAgainstOrder()
    # commission_order.executive = executive
    # commission_order.order = order
    # commission_order.order_item = order_item
    # commission_order.commission_slab = slab
    # commission_order.slab_item = slab_item
    # commission_order.commission_amount = commission
    # commission_order.save()


def calculate_commission_for_executive(request, order):
    """
    :param request: request
    :param order: order
    :return: None

    Commission calculation is only for excluding tax and discounted price.

    """

    # user = request.user
    user = order.user

    executive_customers = ExecutiveCustomer.objects.filter(customer=user, is_linked=True)

    if executive_customers.count() > 0:
        executive_customer = executive_customers.first()

        executive = executive_customer.executive

        customer_commission_slabs = ExecutiveCollectedOffer.objects.filter(executive=executive, is_collected=True)

        order_items = order.order_items.all()

        commission_slabs_ids = customer_commission_slabs.values_list('commission_slab__id', flat=True)

        commission_slabs = CommissionSlab.timeframed.filter(id__in=commission_slabs_ids)

        if commission_slabs.count() > 0:

            product_slabs = commission_slabs.filter(commission_apply_for=CommissionSlab.PRODUCT)  # priority 1
            brand_slabs = commission_slabs.filter(commission_apply_for=CommissionSlab.BRAND)  # priority 2
            category_slabs = commission_slabs.filter(commission_apply_for=CommissionSlab.CATEGORY)  # priority 3

            total_value_slabs = commission_slabs.filter(commission_apply_for=CommissionSlab.TOTAL_VALUE)  # Add on

            for oi in order_items:
                vendor_product = oi.vendor_product

                brand = vendor_product.product.brand

                categories = vendor_product.product.categories.all()

                vp_price = oi.discounted_price

                if product_slabs:
                    product_slab, product_slab_item, product_commission = get_product_commission(
                        vendor_product, vp_price, product_slabs)

                    if product_commission > 0:
                        save_commission_against_order(executive=executive, order=order, order_item=oi,
                                                      slab=product_slab, slab_item=product_slab_item,
                                                      commission=product_commission)

                elif brand_slabs:
                    brand_slab, brand_slab_item, brand_commission = get_brand_commission(brand, vp_price, brand_slabs)

                    if brand_commission > 0:
                        save_commission_against_order(executive=executive, order=order, order_item=oi,
                                                      slab=brand_slab, slab_item=brand_slab_item,
                                                      commission=brand_commission)

                elif category_slabs:
                    category_slab, category_slab_item, category_commission = get_category_commission(
                        categories, vp_price, category_slabs)

                    if category_commission > 0:
                        save_commission_against_order(executive=executive, order=order, order_item=oi,
                                                      slab=category_slab, slab_item=category_slab_item,
                                                      commission=category_commission)

            if total_value_slabs:
                total_value_slab, total_value_slab_item, total_value_commission = get_order_total_value_commission(
                    order, total_value_slabs)
                if total_value_commission > 0:
                    save_commission_against_order(executive=executive, order=order, order_item=None,
                                                  slab=total_value_slab, slab_item=total_value_slab_item,
                                                  commission=total_value_commission)
