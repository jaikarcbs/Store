from django.shortcuts import render
from .models import CustomerCredit, CreditReconciliation
from checkout.models import Order
from catalog.models import Vendor
import collections
import decimal
# Create your views here.
from django.conf import settings

def get_available_credit_for_order(user):
   
    # get all credit records
    vendor_available_credit_dict = collections.defaultdict(list)
    credit_qs = CustomerCredit.objects.filter(customer=user, status=CustomerCredit.APPROVED).select_related('customer')
    credit_recons_qs = []
    if settings.USE_ONLY_STORE_CREDIT:
        credit_recons_qs = CreditReconciliation.objects.filter(customer=user).select_related('customer')
    # related_vendor_list = []
    wallet_sum = 0
    for credit in credit_qs:
        wallet_sum += credit.amount
        all_vendors = credit.vendors.all()
        if not all_vendors:
            all_vendors = Vendor.objects.filter(status='approved')
        for vendor in  all_vendors:
            # related_vendor_list.append(vendor.id)
            vendor_available_credit_dict[vendor.id].append(credit.amount)   

    for credit in credit_recons_qs:
        wallet_sum += credit.amount
        all_vendors = credit.vendors.all()
        if not all_vendors:
            all_vendors = Vendor.objects.filter(status='approved')
        for vendor in  all_vendors:
            # related_vendor_list.append(vendor.id)
            vendor_available_credit_dict[vendor.id].append(credit.amount) 

    given_wallet_sum_dict = {}
    for vendor_id, amounts in vendor_available_credit_dict.items():
        given_wallet_sum_dict[vendor_id]=sum(amounts)

    #availed wallet amount
    order_qs = Order.objects.filter(user=user, avail_credit=True)
    vendor_availed_credit_dict = collections.defaultdict(list)
    availed_sum = 0
    for order in order_qs:
        availed_sum += order.availed_credit_amount

        vendor_availed_credit_dict[order.vendor_id].append(order.availed_credit_amount)

    #sum of availed walet amount for each vendorwise
    order_availed_wallet_total_dict = {}
    for vendor_id, amounts in vendor_availed_credit_dict.items():
        order_availed_wallet_total_dict.update({vendor_id:sum(amounts)})


    current_wallet_amount = wallet_sum - availed_sum
    if current_wallet_amount < 0:
        current_wallet_amount = 0

    #calculate available wallet amount
    vendorwise_wallet_balance_dict = {}
    for vndr, amt in given_wallet_sum_dict.items():
        if vndr in order_availed_wallet_total_dict.keys():
            used_amt = order_availed_wallet_total_dict[vndr]
        else:
            used_amt = 0

        available_amt = amt - used_amt
        vendorwise_wallet_balance_dict[vndr]=min(available_amt, current_wallet_amount)
    # print(vendorwise_wallet_balance_dict)
    # assert False
    return vendorwise_wallet_balance_dict
