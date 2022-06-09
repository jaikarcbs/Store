from django.shortcuts import render
from .models import CustomerCredit, CreditReconciliation, CustCredLimit
from checkout.models import Order
from catalog.models import Vendor
import collections
import decimal
# Create your views here.
from django.conf import settings
from .forms import CustCredLimitForm
from django.urls import reverse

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

def cust_cred_limit_list(request, vendor_slug, template_name='customercredit/cust_cred_limit.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    custcred_limit_qs = CustCredLimit.objects.filter(vendor__slug=vendor_slug)
    # if request.method == 'POST' and request.is_ajax():
    #     form = CsvImportForm(request.POST,request.FILES)
    #     if form.is_valid():
    #         csvfile = form.cleaned_data.get("csv_file")
    #         errors, message = myutils.import_cust_cred_limits(csvfile,catalog_models,vendor=None)
    #         # print(errors,'akkk')
    #         data ={
    #             'message':None
    #             }
    #         if errors:
    #             data.update({'message':messages.error(request,errors)})
    #         else:
    #             data.update({'message':messages.success(request,message)})

    #         return JsonResponse(data)

    # else:
    #     form = CsvImportForm()
    #     context = {'form':form,}
    #     return render(request, template_name,locals() )
    return render(request, template_name, locals())


def add_cust_cred_limit(request, vendor_slug, template_name='customercredit/cust_cred_limit_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('cust_cred_limit_list', kwargs={'vendor_slug': vendor_slug, })
    custcred_limit_qs = CustCredLimit.objects.filter(vendor__slug=vendor_slug)
   
    if request.method == 'POST':
        form = CustCredLimitForm(request.POST, vendor_slug=vendor_slug)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                # form.save_m2m()
            return HttpResponseRedirect(success_url)
      
    else:
        form = CustCredLimitForm(vendor_slug=vendor_slug)
    context = {'custcred_limit_qs':custcred_limit_qs,'form':form,'title':"Add Credit Limit", 'vendor_slug':vendor_slug}
    return render(request, template_name, context )



def edit_cust_cred_limit(request,vendor_slug, pk,template_name='customercredit/cust_cred_limit_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('cust_cred_limit_list', kwargs={'vendor_slug': vendor_slug, })
    instance = CustCredLimit.objects.get(pk=pk)
    if request.method == "POST":
        form = CustCredLimitForm(request.POST,vendor_slug=vendor_slug, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                # form.save_m2m()
            return HttpResponseRedirect(success_url)
    else:
        form = CustCredLimitForm(instance=instance, vendor_slug=vendor_slug)
    context = {'form':form,'title':"Update Credit Limit", 'vendor_slug':vendor_slug}
    return render(request, template_name,context )



def delete_cust_cred_limit(request,vendor_slug, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('cust_cred_limit_list', kwargs={'vendor_slug': vendor_slug, })
    custcredlimit = CustCredLimit.objects.get(pk=pk)
    custcredlimit.delete()
    messages.error(request,"Successfully Deleted CustCredLimit ")
    return HttpResponseRedirect(success_url)
