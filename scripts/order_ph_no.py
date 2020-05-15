from checkout.models import Order
import collections
import decimal

from django.db.models import F


def run():
    # order_dict = {}
    # order_qs = Order.objects.all()

    # for o in order_qs:

    #     o.shipping_phone_no = o.phone
    #     o.billing_phone_no = o.phone

    #     o.save()

    Order.objects.all().update(shipping_phone_no=F('phone'), billing_phone_no=F('phone'))

    # for ordr in order_qs:
    #     order_dict[ordr.id] = ordr
    # for ordr_id, ordr_d in order_dict.items():
    #     Order.objects.filter(id=ordr_id).update(shipping_phone_no=ordr_d.phone, billing_phone_no=ordr_d.phone)
